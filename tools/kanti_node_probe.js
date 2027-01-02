#!/usr/bin/env node
/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 TinyASR Android contributors
 *
 * Offline Node probe for the bundled Kanti Tiny 1.0.4 English worker source.
 * Reads only app/src/main/assets/web/tts/kanti/voice.js from disk; no network,
 * Android device or installed npm package is used.
 */
'use strict';
const fs = require('fs');
const path = require('path');
const { Worker } = require('node:worker_threads');

const root = path.resolve(__dirname, '..');
const voicePath = path.join(root, 'app', 'src', 'main', 'assets', 'web', 'tts', 'kanti', 'voice.js');
const SAMPLE = 'Hello, this is an offline English speech test. Today the weather is very good.';
const SEED = 0x5eed1234;

function hashPcm(pcm) {
  let h = 2166136261 >>> 0;
  for (let i = 0; i < pcm.length; i++) {
    const v = pcm[i] & 0xffff;
    h ^= (v & 0xff); h = Math.imul(h, 16777619) >>> 0;
    h ^= ((v >> 8) & 0xff); h = Math.imul(h, 16777619) >>> 0;
  }
  return (h >>> 0).toString(16).padStart(8, '0');
}

function stats(pcm) {
  let sum = 0, peak = 0, active = 0;
  for (let i = 0; i < pcm.length; i++) {
    const x = pcm[i] / 32768;
    sum += x * x;
    const a = Math.abs(x);
    if (a > peak) peak = a;
    if (a > 0.01) active++;
  }
  return {
    engine: 'kanti',
    sampleRate: 24000,
    samples: pcm.length,
    durationSec: pcm.length / 24000,
    rms: Math.sqrt(sum / pcm.length),
    peak,
    activeRatio: active / pcm.length,
    pcmHash: hashPcm(pcm)
  };
}

async function main() {
  const voiceSource = fs.readFileSync(voicePath, 'utf8');
  const voiceModule = await import('data:text/javascript;base64,' +
    Buffer.from(voiceSource, 'utf8').toString('base64'));
  const workerSource = voiceModule.default;
  if (typeof workerSource !== 'string' || workerSource.length < 10000) {
    throw new Error('voice.js did not export the expected worker source');
  }
  const wrapper = `
    const { parentPort } = require("node:worker_threads");
    const ready = new Promise(resolve => run(resolve, (v, t) => parentPort.postMessage(v, t))
      .catch(e => resolve(() => parentPort.postMessage(String(e.message)))));
    parentPort.on("message", e => ready.then(fn => fn(e)));
  `;
  const worker = new Worker(workerSource + wrapper, { eval: true });
  let done = false;
  const timeout = setTimeout(() => { if (!done) worker.terminate(); }, 120000);
  const say = (text) => new Promise((resolve, reject) => {
    const parts = [];
    let length = 0;
    const onMessage = (data) => {
      if (data === null) {
        cleanup();
        const out = new Int16Array(length);
        let offset = 0;
        for (const part of parts) { out.set(part, offset); offset += part.length; }
        resolve(out);
      } else if (typeof data === 'string') {
        cleanup();
        reject(new Error(data));
      } else {
        parts.push(data);
        length += data.length;
      }
    };
    const onError = (e) => { cleanup(); reject(e); };
    const cleanup = () => {
      worker.off('message', onMessage);
      worker.off('error', onError);
    };
    worker.on('message', onMessage);
    worker.on('error', onError);
    worker.postMessage({ text, seed: SEED, speed: 1 });
  });
  try {
    const first = await say(SAMPLE);
    const second = await say(SAMPLE);
    done = true;
    clearTimeout(timeout);
    await worker.terminate();
    if (first.length === 0 || first.length !== second.length) {
      throw new Error('empty or non-deterministic length');
    }
    for (let i = 0; i < first.length; i++) {
      if (first[i] !== second[i]) throw new Error('synthesis is not deterministic');
    }
    const out = stats(first);
    if (out.samples !== 116736 || out.pcmHash !== 'e2d727c9') {
      throw new Error('unexpected PCM: ' + out.samples + ' samples, hash ' + out.pcmHash);
    }
    if (!(out.rms > 0.005 && out.peak > 0.05 && out.peak <= 1.0001 && out.activeRatio > 0.2)) {
      throw new Error('output is silent or invalid');
    }
    out.deterministic = true;
    out.localAssetsLoaded = ['tts/kanti/voice.js'];
    out.offline = true;
    out.seed = SEED;
    console.log('NODE_KANTI_TTS_OK ' + JSON.stringify(out));
  } finally {
    clearTimeout(timeout);
    if (!done) await worker.terminate().catch(() => {});
  }
}

main().catch((e) => {
  console.error('NODE_KANTI_TTS_FAILED', e && e.stack || e);
  process.exit(1);
});
