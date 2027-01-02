#!/usr/bin/env node
/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 TinyASR Android contributors
 *
 * Offline Node probe for the minimal lvdou TTS engine bundled with the app.
 * Reads the same four local assets from disk; no network or Android device is used.
 */
'use strict';
const fs = require('fs');
const path = require('path');

function arg(name, fallback) {
  const i = process.argv.indexOf(name);
  return i >= 0 && i + 1 < process.argv.length ? process.argv[i + 1] : fallback;
}

const root = path.resolve(__dirname, '..');
const enginePath = path.resolve(arg('--engine', path.join(root, 'app', 'src', 'main', 'assets', 'web', 'tts', 'engine.js')));
const webDir = path.resolve(arg('--web-dir', path.join(root, 'app', 'src', 'main', 'assets', 'web')));
const engine = require(enginePath);

const reads = [];
engine.configure({
  reader: async (url) => {
    const rel = String(url).replace(/^\.?\//, '');
    const file = path.join(webDir, rel);
    reads.push(rel);
    return new Uint8Array(fs.readFileSync(file));
  }
});

function equalBytes(a, b) {
  if (a.length !== b.length) return false;
  for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return false;
  return true;
}

function hashPcm(pcm) {
  let h = 2166136261 >>> 0;
  for (let i = 0; i < pcm.length; i++) {
    const v = Math.round(Math.max(-1, Math.min(1, pcm[i])) * 32767);
    h ^= (v & 0xff); h = Math.imul(h, 16777619) >>> 0;
    h ^= ((v >> 8) & 0xff); h = Math.imul(h, 16777619) >>> 0;
  }
  return h.toString(16).padStart(8, '0');
}

(async () => {
  const sample = '你好，这是一个离线语音识别测试。';
  await engine.load();
  const reading = await engine.toReading(sample);
  const first = await engine.synthesize(sample);
  const second = await engine.synthesize(sample);
  if (!first || !second) throw new Error('synthesis returned null');
  if (first.sampleRate !== 24000) throw new Error('unexpected sample rate: ' + first.sampleRate);
  if (first.pcm.length !== second.pcm.length || !equalBytes(first.pcm, second.pcm)) {
    throw new Error('synthesis is not deterministic');
  }
  if (!first.sentenceCount || first.sentenceCount < 1) throw new Error('no sentences synthesized');
  if (!(first.durationSec >= 1 && first.durationSec <= 10)) throw new Error('unexpected duration: ' + first.durationSec);
  if (!(first.rms > 0.005 && first.peak > 0.05)) throw new Error('output is silent/too quiet');
  if (first.peak > 1.0001) throw new Error('output clips: peak=' + first.peak);
  if (!(first.activeRatio > 0.2)) throw new Error('too few active samples');
  if (!reading || !/[a-z][1-5]/.test(reading)) throw new Error('G2P reading is empty/invalid');
  if (!engine.hasChinese(sample) || engine.hasChinese('hello world')) throw new Error('Chinese text guard failed');
  const expected = ['tts/lvdou.wasm', 'tts/lvdou.lvd', 'tts/g2p.wasm', 'tts/g2p-dict.zg2u'];
  const loaded = Array.from(new Set(reads)).sort();
  if (JSON.stringify(loaded) !== JSON.stringify(expected.slice().sort())) {
    throw new Error('unexpected asset reads: ' + JSON.stringify(loaded));
  }
  const summary = engine.stats(first);
  summary.reading = reading;
  summary.pcmHash = hashPcm(first.pcm);
  summary.deterministic = true;
  summary.localAssetsLoaded = loaded;
  summary.offline = true;
  console.log('NODE_TTS_OK ' + JSON.stringify(summary));
})().catch((e) => {
  console.error('NODE_TTS_FAILED', e && e.stack || e);
  process.exit(1);
});
