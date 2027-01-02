/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 TinyASR Android contributors
 *
 * Browser adapter for the bundled Kanti Tiny 1.0.4 English voice.
 * The upstream code, weights and documentation are Apache-2.0
 * (Copyright 2026 Kanti AI); see assets/licenses/kanti-LICENSE.txt,
 * kanti-NOTICE.txt and kanti-CMUDICT-LICENSE.txt. The three files in
 * ./kanti are unmodified npm package assets. All synthesis is local;
 * the official module runs its embedded WASM worker without network access.
 */
(function () {
  'use strict';

  var sampleRate = 24000;
  var modulePromise = null;

  function load() {
    if (!modulePromise) {
      modulePromise = import('./kanti/index.js').catch(function (e) {
        modulePromise = null;
        throw e;
      });
    }
    return modulePromise;
  }

  function hasEnglish(text) {
    return /[A-Za-z]/.test(String(text || ''));
  }

  function nowMs() {
    try {
      if (window.performance && typeof window.performance.now === 'function') {
        return window.performance.now();
      }
    } catch (e) {}
    return Date.now();
  }

  function makeResult(samples, ms, withPcm) {
    if (!samples || !samples.length) throw new Error('TTS produced no audio');
    var n = samples.length;
    var pcm = withPcm ? new Float32Array(n) : null;
    var sum = 0, peak = 0, active = 0, s, x, a, i;
    for (i = 0; i < n; i++) {
      x = samples[i] / 32768;
      if (pcm) pcm[i] = x;
      sum += x * x;
      a = Math.abs(x);
      if (a > peak) peak = a;
      if (a > 0.01) active++;
    }
    var result = {
      engine: 'kanti',
      sampleRate: sampleRate,
      samples: n,
      durationSec: n / sampleRate,
      rms: Math.sqrt(sum / n),
      peak: peak,
      activeRatio: active / n,
      synthMs: Math.round(ms)
    };
    if (withPcm) result.pcm = pcm;
    return result;
  }

  async function synthesizeLine(text) {
    var s = String(text == null ? '' : text).trim();
    if (!s) throw new Error('Enter non-empty English text.');
    var mod = await load();
    var sr = Number(mod.sampleRate) || 24000;
    var started = nowMs();
    var samples = await mod.say(s);
    var elapsed = nowMs() - started;
    if (sr !== sampleRate) sampleRate = sr;
    return makeResult(samples, elapsed, true);
  }

  async function synthesize(text) {
    var s = String(text == null ? '' : text).trim();
    if (!s) throw new Error('Enter non-empty English text.');
    var mod = await load();
    var sr = Number(mod.sampleRate) || 24000;
    var started = nowMs();
    var samples = await mod.say(s);
    var elapsed = nowMs() - started;
    if (sr !== sampleRate) sampleRate = sr;
    return makeResult(samples, elapsed, false);
  }

  window.KantiTTS = {
    name: 'kanti',
    version: '1.0.4',
    SR: 24000,
    hasEnglish: hasEnglish,
    load: load,
    synthesize: synthesize,
    synthesizeLine: synthesizeLine
  };
})();
