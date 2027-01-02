/*
 * Minimal offline Chinese TTS engine for the experimental read-aloud feature.
 * Adapted from lvdou-tts web/js/engine.js (https://github.com/di404/lvdou-tts,
 * commit 2f427a5bcfcb6b857290e76d648d9ec1ae8505b8).
 * Copyright (c) 2026-2027 di404. MIT License (see assets/licenses/lvdou-MIT-LICENSE.txt).
 * The bundled model files are not MIT licensed; see assets/licenses/lvdou-MODEL-LICENSE.md.
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.LvdouTTS = factory();
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  var SR = 24000;
  var HOP = 256;
  var GAP = Math.round(SR * 0.18);
  var TTS = { wasm: 'tts/lvdou.wasm', model: 'tts/lvdou.lvd', load: 'tts_load' };
  var G2P = { wasm: 'tts/g2p.wasm', model: 'tts/g2p-dict.zg2u', load: 'g2p_load' };
  var engines = new Map();
  var encoder = new TextEncoder();
  var decoder = new TextDecoder();
  var read = async function (url) {
    var res = await fetch(url, { cache: 'no-store' });
    if (!res.ok) throw new Error('HTTP ' + res.status + ': ' + url);
    return new Uint8Array(await res.arrayBuffer());
  };

  function configure(options) {
    if (options && typeof options.reader === 'function') read = options.reader;
  }

  function engine(spec) {
    if (!engines.has(spec)) {
      var job = Promise.all([read(spec.wasm), read(spec.model)]).then(async function (pair) {
        var code = pair[0], bytes = pair[1];
        var ex = (await WebAssembly.instantiate(code, {})).instance.exports;
        ex.wasm_reset_all();
        var ptr = ex.wasm_alloc(bytes.length);
        new Uint8Array(ex.memory.buffer, ptr, bytes.length).set(bytes);
        if (!ex[spec.load](ptr, bytes.length)) throw new Error('model load failed: ' + spec.model);
        return ex;
      });
      job.catch(function () { engines.delete(spec); });
      engines.set(spec, job);
    }
    return engines.get(spec);
  }

  function load() {
    return Promise.all([engine(TTS), engine(G2P)]);
  }

  function passText(ex, text) {
    ex.wasm_reset();
    var u8 = encoder.encode(text);
    var ptr = ex.wasm_alloc(u8.length + 1);
    var mem = new Uint8Array(ex.memory.buffer);
    mem.set(u8, ptr);
    mem[ptr + u8.length] = 0;
    return ptr;
  }

  function sentences(text) {
    return text.match(/[^\n。！？!?]+[。！？!?]*/g) || [];
  }

  async function toReading(text) {
    var ex = await engine(G2P);
    return sentences(text).map(function (s) {
      var len = ex.g2p_convert(passText(ex, s));
      return len > 0 ? decoder.decode(new Uint8Array(ex.memory.buffer, ex.g2p_out_ptr(), len)).trim() : '';
    }).filter(function (s) { return /[a-z]/i.test(s); }).join('\n');
  }

  function run(ex, py, speed) {
    var L = ex.tts_plan(passText(ex, py), speed);
    if (!L) return null;
    if (!ex.tts_pitch()) return null;
    var n = ex.tts_render(1);
    if (!n) return null;
    var view = function (T, k, len) { return new T(ex.memory.buffer, ex.tts_ptr(k), len); };
    return {
      h: view(Float32Array, 7, n).slice(),
      n: view(Float32Array, 8, n).slice()
    };
  }

  function mixdown(h, n) {
    var y = new Float32Array(h.length), max = 0, i;
    for (i = 0; i < y.length; i++) y[i] = h[i] + n[i];
    var lv = [];
    for (i = 0; i + HOP <= y.length; i += HOP) {
      var s = 0;
      for (var j = i; j < i + HOP; j++) s += y[j] * y[j];
      lv.push(s / HOP);
      if (s / HOP > max) max = s / HOP;
    }
    var on = lv.filter(function (v) { return v > max * 0.01; });
    var rms = Math.sqrt(on.reduce(function (a, b) { return a + b; }, 0) / Math.max(1, on.length));
    var g = rms > 1e-5 ? 0.17 / rms : 0;
    for (i = 0; i < y.length; i++) y[i] = Math.tanh(y[i] * g);
    return y;
  }

  function now() {
    return (typeof performance !== 'undefined' && performance.now) ? performance.now() : Date.now();
  }

  function summarizePcm(pcm, sentenceCount, synthMs) {
    var peak = 0, sumSq = 0, active = 0;
    for (var i = 0; i < pcm.length; i++) {
      var v = pcm[i], a = v < 0 ? -v : v;
      if (a > peak) peak = a;
      sumSq += v * v;
      if (a > 0.001) active++;
    }
    return {
      pcm: pcm,
      sampleRate: SR,
      samples: pcm.length,
      durationSec: pcm.length / SR,
      sentenceCount: sentenceCount,
      rms: Math.sqrt(sumSq / Math.max(1, pcm.length)),
      peak: peak,
      activeRatio: active / Math.max(1, pcm.length),
      synthMs: synthMs
    };
  }

  async function synthesizeLine(py, options) {
    var ex = await engine(TTS);
    var speed = (options && typeof options.speed === 'number') ? options.speed : 1;
    var t0 = now();
    var r = run(ex, py, speed);
    if (!r) return null;
    var pcm = mixdown(r.h, r.n);
    var out = summarizePcm(pcm, 1, Math.round(now() - t0));
    out.reading = py;
    return out;
  }

  async function synthesize(text, options) {
    var started = now();
    var reading = await toReading(text);
    var lines = reading.split('\n').map(function (s) { return s.trim(); }).filter(Boolean);
    if (!lines.length) return null;
    var parts = [], total = 0, sMs = 0, i;
    for (i = 0; i < lines.length; i++) {
      var one = await synthesizeLine(lines[i], options);
      if (!one) continue;
      parts.push(one);
      sMs += one.synthMs;
      total += one.pcm.length + GAP;
    }
    if (!parts.length) return null;
    var pcm = new Float32Array(total - GAP), at = 0;
    for (i = 0; i < parts.length; i++) {
      pcm.set(parts[i].pcm, at);
      at += parts[i].pcm.length + GAP;
    }
    var out = summarizePcm(pcm, parts.length, sMs);
    out.reading = reading;
    out.readingLines = lines;
    out.textChars = text.length;
    out.synthMs = Math.round(now() - started);
    return out;
  }

  function hasChinese(text) {
    return /[\u3400-\u9fff]/.test(String(text || ''));
  }

  function stats(result) {
    if (!result) return null;
    var out = {};
    Object.keys(result).forEach(function (k) { if (k !== 'pcm') out[k] = result[k]; });
    return out;
  }

  return {
    SR: SR,
    GAP: GAP,
    assetPaths: { lvdouWasm: TTS.wasm, lvdouModel: TTS.model, g2pWasm: G2P.wasm, g2pModel: G2P.model },
    configure: configure,
    load: load,
    toReading: toReading,
    synthesizeLine: synthesizeLine,
    synthesize: synthesize,
    hasChinese: hasChinese,
    stats: stats
  };
});
