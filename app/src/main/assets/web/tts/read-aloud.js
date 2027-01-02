/*
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright (C) 2026 TinyASR Android contributors
 *
 * Experimental offline read-aloud UI for TinyASR Android.
 * Chinese uses the bundled minimal lvdou-tts engine (MIT-licensed code;
 * bundled voice/G2P weights are non-commercial, see
 * assets/licenses/lvdou-MODEL-LICENSE.md). English uses the bundled
 * Kanti Tiny 1.0.4 engine (Apache-2.0, see assets/licenses/kanti-*).
 * The read-aloud control shows an experimental tag and the active model short
 * name; Kanti controls are English, while lvdou follows the page language.
 * No network access: all engine/model reads are same-origin local app assets.
 */
(function () {
  'use strict';

  var EN = /^en\b/i.test(document.documentElement.lang || '');

  // TTS control language follows the selected engine as well as the page UI:
  // Kanti Tiny is English-only, so its button, status and tooltip stay English
  // even in the Chinese UI; lvdou follows the page language. Both engines show
  // an "experimental" tag and their model short name on the button, while the
  // full model/license wording stays in the tooltip and accessible name.
  var TTS_STR = {
    en: {
      read: 'Read aloud',
      stop: 'Stop',
      experiment: 'experimental',
      unsupported: 'Chinese or English transcripts only (experimental offline read-aloud)',
      loading: 'Offline read-aloud: loading local voice assets…',
      synth: 'Offline read-aloud: synthesizing sentence {i}/{n}…',
      playing: 'Offline read-aloud: playing sentence {i}/{n}…',
      done: 'Offline read-aloud complete ({n} sentences, {ms} ms)',
      stopped: 'Offline read-aloud stopped',
      noText: 'No Chinese or English transcript to read',
      noReading: 'No readable text',
      error: 'Offline read-aloud failed: ',
      audioUnavailable: 'WebAudio is unavailable',
      audioSuspended: 'Audio output is not running: ',
      emptySynthesis: 'TTS produced no audio',
      noEngine: 'Offline TTS engine script is missing'
    },
    zh: {
      read: '朗读',
      stop: '停止',
      experiment: '实验',
      unsupported: '仅支持中文或英文转写（实验性离线朗读）',
      loading: '离线朗读：正在加载本机语音模型…',
      synth: '离线朗读：正在合成第 {i}/{n} 句…',
      playing: '离线朗读：正在播放第 {i}/{n} 句…',
      done: '离线朗读完成（{n} 句，用时 {ms} ms）',
      stopped: '已停止离线朗读',
      noText: '没有可朗读的中文或英文转写',
      noReading: '没有可朗读内容',
      error: '离线朗读失败：',
      audioUnavailable: 'WebAudio 不可用',
      audioSuspended: '音频输出未启动：',
      emptySynthesis: 'TTS 未生成音频',
      noEngine: '离线 TTS 引擎脚本缺失'
    }
  };
  var UI_STR = EN ? TTS_STR.en : TTS_STR.zh;

  function modelFor(engine) {
    return engine === 'kanti' ? 'Kanti Tiny' : (engine === 'lvdou' ? 'lvdou' : '');
  }

  function controlLangFor(engine) {
    return engine === 'kanti' || EN ? 'en' : 'zh';
  }

  function stringsFor(engine) {
    return TTS_STR[controlLangFor(engine)];
  }

  function readName(engine) {
    var S = stringsFor(engine), model = modelFor(engine);
    if (!model) return UI_STR.unsupported;
    return controlLangFor(engine) === 'en'
      ? S.read + ' (' + S.experiment + ' · ' + model + ')'
      : S.read + '（' + S.experiment + ' · ' + model + '）';
  }

  function stopName(engine) {
    var S = stringsFor(engine), model = modelFor(engine);
    if (!model) return UI_STR.unsupported;
    return controlLangFor(engine) === 'en'
      ? S.stop + ' ' + S.experiment + ' read-aloud (' + model + ')'
      : S.stop + '离线朗读（' + S.experiment + ' · ' + model + '）';
  }

  function tooltipFor(engine) {
    if (engine === 'kanti') {
      return 'Read the English transcript offline with Kanti Tiny (experimental, Apache-2.0)';
    }
    if (engine === 'lvdou') {
      return EN
        ? 'Read the Chinese transcript offline with lvdou (experimental; lvdou-tts weights are for non-commercial use only)'
        : '离线朗读当前中文转写（实验 · lvdou；lvdou-tts 权重仅限非商业使用）';
    }
    return UI_STR.unsupported;
  }
  var state = {
    status: 'idle',
    gen: 0,
    engine: '',
    text: '',
    reading: '',
    index: 0,
    total: 0,
    source: null,
    playResolve: null,
    ctx: null,
    error: '',
    statusTimer: 0
  };
  var readBtn = null, statusEl = null, labelEl = null, modelEl = null, iconEl = null, infoEl = null;
  var playIcon = '<svg class="tts-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 9v6h4l5 4V5L8 9H4z"></path><path d="M16.5 8.5a5 5 0 0 1 0 7"></path><path d="M19 6a8.5 8.5 0 0 1 0 12"></path></svg>';
  var stopIcon = '<svg class="tts-ico" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><rect x="7" y="7" width="10" height="10" rx="2"></rect></svg>';

  function log(level, msg) {
    try { if (typeof window.__tinyasrLog === 'function') window.__tinyasrLog(level, 'tts', String(msg).slice(0, 3500)); } catch (e) {}
  }

  function fmt(template, values) {
    return template.replace(/\{(\w+)\}/g, function (m, k) { return values[k] == null ? m : values[k]; });
  }

  function delay(ms) {
    return new Promise(function (resolve) { setTimeout(resolve, ms); });
  }

  function active() {
    return state.status === 'loading' || state.status === 'playing';
  }

  function plainText() {
    var text = '';
    try {
      if (typeof window.__tinyasrGetPlainText === 'function') text = window.__tinyasrGetPlainText() || '';
    } catch (e) {}
    if (!text) {
      try {
        var out = document.getElementById('out');
        if (out && !out.querySelector('.empty')) text = (out.innerText || out.textContent || '');
      } catch (e) {}
    }
    return String(text || '').trim();
  }

  function hasChinese(text) {
    return !!(window.LvdouTTS && typeof window.LvdouTTS.hasChinese === 'function' && window.LvdouTTS.hasChinese(text));
  }

  function languageHint(text) {
    var l = '';
    try {
      var lt = window.__tinyasrLastTranscription;
      if (lt && lt.lang && String(lt.text || '').trim() === String(text || '').trim()) l = String(lt.lang);
    } catch (e) {}
    if (!l) {
      try { if (typeof theLang === 'function') l = theLang() || ''; } catch (e) {}
    }
    if (!l) {
      try { if (typeof lastLang === 'function') l = lastLang() || ''; } catch (e) {}
    }
    return String(l || '').toLowerCase();
  }

  function engineFor(text) {
    if (!text) return '';
    if (hasChinese(text)) return 'lvdou';
    if (window.KantiTTS && typeof window.KantiTTS.hasEnglish === 'function' && window.KantiTTS.hasEnglish(text)) {
      var l = languageHint(text);
      if (!l || /^en(?:[-_]|$)/.test(l)) return 'kanti';
    }
    return '';
  }

  function supports(text) {
    return !!engineFor(text);
  }

  function setStatus(message, sticky) {
    if (!statusEl) return;
    if (state.statusTimer) { clearTimeout(state.statusTimer); state.statusTimer = 0; }
    if (!message) {
      statusEl.hidden = true;
      statusEl.textContent = '';
      return;
    }
    statusEl.textContent = message;
    statusEl.hidden = false;
    if (!sticky) {
      state.statusTimer = setTimeout(function () {
        state.statusTimer = 0;
        if (!active() && statusEl) { statusEl.hidden = true; statusEl.textContent = ''; }
      }, 8000);
    }
  }

  function updateUI() {
    if (!readBtn) return;
    var text = plainText();
    var engine = engineFor(text);
    if (active() && state.text && text !== state.text) {
      stopReading(true);
      text = plainText();
      engine = engineFor(text);
    }
    // A status belongs to one transcript/engine. Clear a stale completion or
    // error message as soon as either changes, so a Chinese lvdou message can
    // never remain next to an English Kanti button (or vice versa).
    var uiKey = (engine || '') + '\n' + text;
    if (state.uiKey !== uiKey) {
      state.uiKey = uiKey;
      setStatus('', false);
    }
    var isActive = active();
    if (!isActive) state.engine = engine;
    var model = modelFor(engine);
    var S = stringsFor(engine);
    readBtn.hidden = !engine && !isActive;
    readBtn.disabled = !isActive && !engine;
    readBtn.classList.toggle('active', isActive);
    readBtn.setAttribute('aria-pressed', isActive ? 'true' : 'false');
    readBtn.setAttribute('aria-label', isActive ? stopName(engine) : (engine ? readName(engine) : UI_STR.unsupported));
    readBtn.title = isActive ? stopName(engine) : tooltipFor(engine);
    if (labelEl) labelEl.textContent = isActive ? S.stop : S.read;
    if (modelEl) {
      modelEl.textContent = model ? S.experiment + ' · ' + model : '';
      modelEl.hidden = !model;
    }
    if (iconEl) iconEl.innerHTML = isActive ? stopIcon : playIcon;
  }

  function suspendContext() {
    if (state.ctx && state.ctx.state === 'running') {
      try { var p = state.ctx.suspend(); if (p && p.catch) p.catch(function () {}); } catch (e) {}
    }
  }

  function stopReading(silent) {
    var wasActive = active();
    var engine = state.engine || engineFor(plainText());
    var S = stringsFor(engine);
    state.gen++;
    if (state.source) {
      try { state.source.onended = null; state.source.stop(); } catch (e) {}
      state.source = null;
    }
    if (state.playResolve) {
      var done = state.playResolve;
      state.playResolve = null;
      try { done(); } catch (e) {}
    }
    state.status = 'idle';
    state.engine = '';
    state.text = '';
    state.reading = '';
    state.index = 0;
    state.total = 0;
    state.error = '';
    suspendContext();
    updateUI();
    if (wasActive && !silent) {
      setStatus(S.stopped, false);
      log('INFO', 'read-aloud stopped by user');
    }
    return wasActive;
  }

  function ensureAudio() {
    var S = stringsFor(state.engine);
    var C = window.AudioContext || window.webkitAudioContext;
    if (!C) return Promise.reject(new Error(S.audioUnavailable));
    if (!state.ctx) state.ctx = new C();
    var ctx = state.ctx;
    var p = ctx.state === 'suspended' ? ctx.resume() : Promise.resolve();
    return p.then(function () {
      if (ctx.state !== 'running') throw new Error(S.audioSuspended + ctx.state);
      return ctx;
    });
  }

  function playPcm(pcm, rate) {
    return new Promise(function (resolve, reject) {
      try {
        var S = stringsFor(state.engine);
        var ctx = state.ctx;
        if (!ctx || ctx.state !== 'running') throw new Error(S.audioSuspended + (ctx ? ctx.state : 'none'));
        var buffer = ctx.createBuffer(1, pcm.length, Number(rate) || 24000);
        if (buffer.copyToChannel) buffer.copyToChannel(pcm, 0);
        else buffer.getChannelData(0).set(pcm);
        var src = ctx.createBufferSource();
        src.buffer = buffer;
        src.connect(ctx.destination);
        var settled = false;
        var finish = function () {
          if (settled) return;
          settled = true;
          if (state.source === src) state.source = null;
          if (state.playResolve === finish) state.playResolve = null;
          resolve();
        };
        state.source = src;
        state.playResolve = finish;
        src.onended = finish;
        src.start(0);
      } catch (e) {
        reject(e);
      }
    });
  }

  function splitEnglishSentences(text) {
    var s = String(text || '').replace(/\r/g, '');
    var chunks = null;
    try {
      if (typeof Intl !== 'undefined' && Intl.Segmenter) {
        chunks = [];
        var seg = new Intl.Segmenter('en', { granularity: 'sentence' });
        var iter = seg.segment(s);
        for (var item of iter) chunks.push(item.segment);
      }
    } catch (e) { chunks = null; }
    if (!chunks) {
      chunks = [];
      s.split(/\n+/).forEach(function (para) {
        para = para.trim();
        if (!para) return;
        var parts = para.match(/[^.!?]+[.!?]*/g) || [para];
        for (var j = 0; j < parts.length; j++) chunks.push(parts[j]);
      });
    }
    var out = [];
    for (var k = 0; k < chunks.length; k++) {
      var t = String(chunks[k] || '').replace(/\s+/g, ' ').trim();
      if (t && /[A-Za-z0-9]/.test(t)) out.push(t);
    }
    return out;
  }

  async function startReading() {
    if (active()) { stopReading(false); return; }
    var text = plainText();
    var engine = engineFor(text);
    var S = stringsFor(engine);
    if (!engine) {
      setStatus(text ? UI_STR.unsupported : UI_STR.noText, false);
      updateUI();
      return;
    }
    var engineApi = engine === 'lvdou' ? window.LvdouTTS : window.KantiTTS;
    if (!engineApi) {
      setStatus(S.error + S.noEngine, false);
      updateUI();
      return;
    }
    var gen = ++state.gen;
    state.status = 'loading';
    state.engine = engine;
    state.text = text;
    state.reading = '';
    state.index = 0;
    state.total = 0;
    state.error = '';
    updateUI();
    setStatus(S.loading, true);
    var started = Date.now();
    try {
      await ensureAudio();
      if (gen !== state.gen) return;
      await engineApi.load();
      if (gen !== state.gen) return;
      var lines;
      if (engine === 'lvdou') {
        var reading = await window.LvdouTTS.toReading(text);
        if (gen !== state.gen) return;
        lines = reading.split('\n').map(function (s) { return s.trim(); }).filter(Boolean);
        if (!lines.length) throw new Error(S.noReading);
        state.reading = reading;
      } else {
        lines = splitEnglishSentences(text);
        if (!lines.length) throw new Error(S.noReading);
      }
      state.total = lines.length;
      state.status = 'playing';
      updateUI();
      for (var i = 0; i < lines.length; i++) {
        if (gen !== state.gen) return;
        state.index = i + 1;
        setStatus(fmt(S.synth, { i: i + 1, n: lines.length }), true);
        var one = engine === 'lvdou'
          ? await window.LvdouTTS.synthesizeLine(lines[i])
          : await window.KantiTTS.synthesizeLine(lines[i]);
        if (gen !== state.gen) return;
        if (!one || !one.pcm || !one.pcm.length) throw new Error(S.emptySynthesis);
        setStatus(fmt(S.playing, { i: i + 1, n: lines.length }), true);
        await playPcm(one.pcm, one.sampleRate || 24000);
        if (gen !== state.gen) return;
        if (i < lines.length - 1) await delay(180);
      }
      if (gen !== state.gen) return;
      var ms = Date.now() - started;
      state.status = 'idle';
      state.text = '';
      state.source = null;
      state.index = state.total;
      suspendContext();
      updateUI();
      setStatus(fmt(S.done, { n: lines.length, ms: ms }), false);
      log('INFO', 'offline read-aloud done; engine=' + engine + ', sentences=' + lines.length + ', chars=' + text.length + ', ms=' + ms);
    } catch (e) {
      if (gen !== state.gen) return;
      state.status = 'error';
      state.error = String(e && e.message || e);
      state.source = null;
      state.text = '';
      state.playResolve = null;
      suspendContext();
      updateUI();
      setStatus(S.error + state.error, false);
      log('WARN', 'offline read-aloud failed; engine=' + engine + ': ' + state.error);
    }
  }

  function init() {
    if (!window.LvdouTTS && !window.KantiTTS) {
      log('WARN', 'TTS scripts loaded without LvdouTTS or KantiTTS engine');
      return;
    }
    infoEl = document.getElementById('resultInfo');
    if (!infoEl) {
      // The helper script creates resultInfo synchronously before us; retry once on load.
      if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init, { once: true });
      }
      return;
    }
    var style = document.createElement('style');
    style.id = 'ttsStyle';
    style.textContent = [
      '#resultInfo #transcriptRead { order: 2; display: inline-flex; align-items: center; justify-content: center; gap: 6px; width: auto; min-width: 48px; max-width: 100%; min-height: 48px; height: auto; padding: 6px 12px; border: 0; border-radius: 24px; background: var(--accent-soft); color: var(--accent); font-size: 12px; font-weight: 600; line-height: 1.15; text-align: left; white-space: normal; flex: none; }',
      '#resultInfo #transcriptRead .tts-text { display: flex; flex-direction: column; align-items: flex-start; justify-content: center; min-width: 0; text-align: left; line-height: 1.15; }',
      '#resultInfo #transcriptRead .tts-label { white-space: normal; overflow-wrap: anywhere; }',
      '#resultInfo #transcriptRead .tts-model { font-size: 10px; font-weight: 500; line-height: 1.25; opacity: .82; white-space: normal; overflow-wrap: anywhere; }',
      '#resultInfo #transcriptRead .tts-model[hidden] { display: none !important; }',
      '#resultInfo #transcriptRead[hidden] { display: none !important; }',
      '#resultInfo #transcriptRead .tts-ico { width: 18px; height: 18px; flex: none; }',
      '#resultInfo #transcriptRead.active { background: var(--live); color: #fff; }',
      '#resultInfo #transcriptRead:disabled { opacity: .5; }',
      '#resultInfo #transcriptCopy { order: 3; }',
      '#resultInfo #charCount { order: 4; }',
      '#resultInfo .tl-hint { order: 5; }',
      '#resultInfo #ttsStatus { order: 6; flex: 1 1 100%; min-width: 0; margin: 0; font-size: 11px; line-height: 1.45; color: var(--muted); white-space: normal; overflow-wrap: anywhere; }',
      '#resultInfo #ttsStatus[hidden] { display: none !important; }'
    ].join('\n');
    (document.head || document.documentElement).appendChild(style);
    readBtn = document.createElement('button');
    readBtn.id = 'transcriptRead';
    readBtn.type = 'button';
    readBtn.className = 'result-tool result-read';
    readBtn.innerHTML = '<span class="tts-icon"></span><span class="tts-text"><span class="tts-label"></span><span class="tts-model"></span></span>';
    iconEl = readBtn.querySelector('.tts-icon');
    labelEl = readBtn.querySelector('.tts-label');
    modelEl = readBtn.querySelector('.tts-model');
    statusEl = document.createElement('div');
    statusEl.id = 'ttsStatus';
    statusEl.setAttribute('role', 'status');
    statusEl.setAttribute('aria-live', 'polite');
    statusEl.hidden = true;
    var copyBtn = document.getElementById('transcriptCopy');
    if (copyBtn && copyBtn.parentNode === infoEl) infoEl.insertBefore(readBtn, copyBtn);
    else infoEl.appendChild(readBtn);
    infoEl.appendChild(statusEl);
    readBtn.addEventListener('click', function () { startReading(); });
    window.addEventListener('visibilitychange', function () { if (document.hidden && active()) stopReading(true); });
    var outEl = document.getElementById('out');
    if (outEl && window.MutationObserver) {
      new MutationObserver(updateUI).observe(outEl, { childList: true, subtree: true, characterData: true });
    }
    updateUI();
    window.__tinyasrTTS = {
      isAvailable: function () { return !!(window.LvdouTTS || window.KantiTTS); },
      hasChinese: function (text) { return hasChinese(text); },
      hasEnglish: function (text) {
        return !!(window.KantiTTS && typeof window.KantiTTS.hasEnglish === 'function' && window.KantiTTS.hasEnglish(text));
      },
      engineFor: function (text) { return engineFor(text); },
      state: function () {
        return {
          status: state.status,
          active: active(),
          engine: state.engine || '',
          model: modelFor(state.engine || ''),
          experimental: true,
          sentenceIndex: state.index,
          sentenceTotal: state.total,
          textChars: state.text.length,
          audioContextState: state.ctx ? state.ctx.state : 'none',
          buttonHidden: readBtn ? !!readBtn.hidden : true,
          buttonDisabled: readBtn ? !!readBtn.disabled : true,
          buttonLabel: labelEl ? labelEl.textContent : '',
          buttonSublabel: modelEl ? modelEl.textContent : '',
          error: state.error || ''
        };
      },
      synthesize: async function (text) {
        var engine = engineFor(text);
        if (!engine) throw new Error(UI_STR.unsupported);
        var S = stringsFor(engine);
        if (engine === 'lvdou') {
          if (!window.LvdouTTS) throw new Error(S.noEngine);
          var result = await window.LvdouTTS.synthesize(text);
          var stats = window.LvdouTTS.stats(result);
          stats.engine = 'lvdou';
          return stats;
        }
        if (!window.KantiTTS) throw new Error(S.noEngine);
        return await window.KantiTTS.synthesize(text);
      },
      play: function () { if (readBtn && !readBtn.disabled) readBtn.click(); },
      stop: function () { stopReading(false); },
      refresh: updateUI
    };
    log('INFO', 'offline read-aloud UI ready; engines=' +
      (window.LvdouTTS ? 'lvdou-tts' : '') + (window.LvdouTTS && window.KantiTTS ? ',' : '') +
      (window.KantiTTS ? 'kanti-tts' : ''));
  }

  init();
})();
