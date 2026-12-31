#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 TinyASR Android contributors
"""Build the Android app's web assets from the official TinyASR web demo.

Source: D:\\codes\\tinyasr\\web (commit 39021c5 of dkaraush/tinyasr, GPL-3.0-or-later).
Only the single-threaded WASM builds are bundled (the Android shell does not
enable cross-origin isolation, so the demo runs with threads = 1 and never
requests the *-mt.wasm files).  No model files are copied here.
"""
import os, re, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_WEB = os.path.join(os.path.dirname(ROOT), "tinyasr", "web")
DST_WEB = os.path.join(ROOT, "app", "src", "main", "assets", "web")

PATCH_HOOKS = (
    "html-lang", "viewport", "csp", "title", "h1", "subtitle", "mic-label", "file-label",
    "save-label", "clear-label", "status-loading", "transcript-placeholder", "recording-stopped",
    "last-transcription-busy", "last-transcription-done", "last-transcription-error",
    "file-decode-error", "context-api", "context-session-start", "context-replay-start",
    "context-file-start", "context-worker-event", "context-start-message", "context-replay-message",
    "context-file-message", "engine-error-diag", "worker-recovery", "model-fetch-error",
    "recording-start-time", "detect-first-start", "detect-first-record", "detect-first-audio",
    "detect-first-onstart", "detect-first-autostep", "detect-first-verdict",
    "detect-first-unknown-lang", "final-check", "switch-to", "mobile-css", "native-helper",
    "label-auto-detect", "label-downloading-model", "label-loading-model", "label-download-failed",
    "label-ready", "label-error-status", "label-done", "label-transcribing", "label-detected",
    "label-language-unclear-likeliest", "label-no-model-sounds-like", "label-language-unclear",
    "label-listening-sounds-like-unknown", "label-listening-detected", "label-listening-switching",
    "label-language-result", "label-listening", "label-done-what", "label-listening-detecting",
    "label-status-downloading", "label-mic-stop", "label-mic-record", "label-status-stopped",
    "label-microphone", "label-status-decoding", "label-status-decode-error", "label-status-start-failed",
    "label-tinylid-speech", "label-not-sure-threshold", "label-mic-no-sound", "label-listening-plain",
)
assert len(PATCH_HOOKS) == len(set(PATCH_HOOKS)) == 71

def must_replace(text, old, new, count=1, hook=None):
    found = text.count(old)
    if found != count:
        prefix = f"[{hook}] " if hook else ""
        raise SystemExit(f"{prefix}replacement mismatch ({found} != {count}): {old[:80]!r}")
    return text.replace(old, new)

def apply_hook(text, hook, old, new, count=1):
    """Apply one named web patch at a stable anchor. Every hook requires an exact occurrence count."""
    if hook not in PATCH_HOOKS:
        raise SystemExit(f"unknown web patch hook: {hook!r}")
    return must_replace(text, old, new, count, hook)

def load_web_i18n_pairs():
    """Load and validate tools/web_i18n_en.json (ordered [Chinese, English] pairs)."""
    import json
    path = os.path.join(ROOT, "tools", "web_i18n_en.json")
    raw = json.load(open(path, encoding="utf-8"))
    if not isinstance(raw, list) or not raw:
        raise SystemExit("web_i18n_en.json must be a non-empty list of [zh, en] pairs")
    pairs = []
    seen = set()
    for idx, entry in enumerate(raw, 1):
        if not isinstance(entry, list) or len(entry) != 2:
            raise SystemExit(f"web i18n entry #{idx} must be [zh, en]")
        old, new = entry
        if not isinstance(old, str) or not isinstance(new, str) or not old:
            raise SystemExit(f"web i18n entry #{idx} has an invalid string")
        if old in seen:
            raise SystemExit(f"web i18n duplicate source #{idx}: {old[:80]!r}")
        seen.add(old)
        pairs.append((old, new))
    return pairs

def make_english_page(html):
    """v1.6.1: produce the English UI variant from the generated Chinese page.

    tools/web_i18n_en.json is an ordered list of [old, new] replacements covering every visible
    Chinese string (static HTML, JS status templates, model display names). The result must contain
    no CJK characters; code comments and the Chinese sentence-end regex keep their punctuation.
    """
    pairs = load_web_i18n_pairs()
    out = html
    for idx, (old, new) in enumerate(pairs, 1):
        if old not in out:
            raise SystemExit(f"English page replacement #{idx} not found: {old[:80]!r}")
        out = out.replace(old, new)
    rem = [line for line in out.splitlines() if re.search(r"[\u4e00-\u9fff]", line)]
    if rem:
        raise SystemExit("English page still contains CJK text: " + rem[0][:120])
    return out

def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="Generate the Android app web assets from the upstream TinyASR page.")
    ap.add_argument("--src", default=SRC_WEB, help="upstream web directory (default: %(default)s)")
    ap.add_argument("--out", default=DST_WEB, help="output web directory (default: %(default)s)")
    args = ap.parse_args(argv)
    src_web, dst_web = args.src, args.out
    os.makedirs(dst_web, exist_ok=True)
    html = open(os.path.join(src_web, "index.html"), encoding="utf-8").read()

    # ---- static HTML ----
    html = apply_hook(html, "html-lang", '<html lang="en">', '<html lang="zh-CN">')
    html = apply_hook(html, "viewport", '<meta name="viewport" content="width=device-width, initial-scale=1">',
                        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">')
    # Content Security Policy: the page only needs its own assets, inline scripts/styles, blob: workers/audio.
    csp = ("default-src 'self'; script-src 'self' 'unsafe-inline' 'wasm-unsafe-eval' blob:; "
           "worker-src 'self' blob:; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
           "media-src 'self' blob:; connect-src 'self' blob:; font-src 'self' data:; object-src 'none'; "
           "base-uri 'none'; form-action 'none'")
    html = apply_hook(html, "csp", '<meta charset="utf-8">',
                        '<meta charset="utf-8">\n<meta http-equiv="Content-Security-Policy" content="' + csp + '">')
    html = apply_hook(html, "title", '<title>tinyasr on device</title>', '<title>TinyASR 离线语音转写</title>')
    html = apply_hook(html, "h1", '<h1>tinyasr on device</h1>', '<h1>TinyASR 离线语音转写</h1>')
    html = apply_hook(html, "subtitle",
        '  <div class="sub">Speech recognition running in this page (WebAssembly): no audio leaves the device.\n'
        '    <a href="https://github.com/dkaraush/tinyasr">tinyasr</a></div>',
        '  <div class="sub">语音识别在本机运行（WebAssembly），音频不离开设备。模型不随应用打包，首次使用自动检测并下载。\n'
        '    <a href="https://github.com/dkaraush/tinyasr">tinyasr</a></div>')
    html = apply_hook(html, "mic-label", '<button id="mic" class="primary" disabled>● Record</button>',
                        '<button id="mic" class="primary" disabled>● 开始录音</button>')
    html = apply_hook(html, "file-label", '<label class="file" id="filebtn">Transcribe a file…<input type="file" id="file" accept="audio/*,video/*" disabled></label>',
                        '<label class="file" id="filebtn">选择音频/视频…<input type="file" id="file" accept="audio/*,video/*" disabled></label>')
    # "Save audio" downloads via a blob: <a download> anchor, which WebView does not handle; keep it hidden
    # (the inline display:none wins over the page's `hidden = false`) instead of offering a dead button.
    html = apply_hook(html, "save-label", '<button id="save" hidden>Save audio</button>',
                        '<button id="save" hidden style="display:none">保存录音</button>')
    html = apply_hook(html, "clear-label", '<button id="clear" disabled>Clear</button>', '<button id="clear" disabled>清空</button>')
    html = apply_hook(html, "status-loading", '<div id="status">Loading…</div>', '<div id="status">正在加载基础组件…</div>')
    html = apply_hook(html, "transcript-placeholder", 'Transcript appears here. Record, or drop an audio or video file on the page.',
                        '转写文字会显示在这里。点击“开始录音”，或选择音频/视频文件。', 2)

    # v1.4.0: notify the native recording library when a user-stopped recording finishes.
    # Must run before the generic label replacements below (it matches the upstream English label).
    html = apply_hook(
        html, "recording-stopped",
        'worker.postMessage({ type: "stop" });\n  $("mic").textContent = "\u25cf Record";',
        'worker.postMessage({ type: "stop" });\n'
        '  try { if (window.tinyasrAndroid && tinyasrAndroid.onRecordingStopped) tinyasrAndroid.onRecordingStopped(); } catch (e) {}\n'
        '  setTimeout(function () { try { if (window.__tinyasrMaybeSaveHistory) window.__tinyasrMaybeSaveHistory("live"); } catch (e) {} }, 1200);\n'
        '  $("mic").textContent = "\u25cf Record";')

    # v1.5.0: expose the last file-transcription result for the native "重新转写" flow.
    html = apply_hook(html, "last-transcription-busy",
        '  fileMode = true; clearText(); $("save").hidden = true;\n',
        '  fileMode = true; clearText(); $("save").hidden = true;\n'
        '  try { window.__tinyasrLastTranscription = { state: "busy", lang: "", text: "", timeline: null, error: "" }; } catch (e) {}\n')
    html = apply_hook(html, "last-transcription-done",
        '    busy(false);\n  }\n}\nfunction busy(b)',
        '    busy(false);\n'
        '    try { window.__tinyasrLastTranscription = { state: "done", lang: m.lang || "", text: (window.__tinyasrGetPlainText ? window.__tinyasrGetPlainText() : ""), timeline: (window.__tinyasrTimelineData ? window.__tinyasrTimelineData() : null), error: "" }; } catch (e) {}\n'
        '    try { if (window.__tinyasrMaybeSaveHistory) window.__tinyasrMaybeSaveHistory("file"); } catch (e) {}\n'
        '  }\n}\nfunction busy(b)')
    html = apply_hook(html, "last-transcription-error",
        '    status("Error: " + esc(m.text));\n',
        '    status("Error: " + esc(m.text));\n'
        '    try { window.__tinyasrLastTranscription = { state: "error", lang: "", text: "", timeline: null, error: String(m.text || "") }; } catch (e) {}\n'
        '    try { if (window.__tinyasrEngineError) window.__tinyasrEngineError(m.text, m.diag); } catch (e) {}\n')
    html = apply_hook(html, "file-decode-error",
        '  } catch (err) { busy(false); status("Could not decode the file: " + esc(err.message)); }\n}\n$("file").onchange',
        '  } catch (err) { busy(false); status("Could not decode the file: " + esc(err.message)); try { window.__tinyasrLastTranscription = { state: "error", lang: "", text: "", timeline: null, error: String(err && err.message || err) }; } catch (e) {} }\n}\n$("file").onchange')

    # v1.5.1: recognition context (hotwords / terms) passed to the WASM engine on all three paths.
    html = apply_hook(html, "context-api",
        r'''function cstr(s) { return put(new TextEncoder().encode(s + "\0")); }''',
        r'''function cstr(s) { return put(new TextEncoder().encode(s + "\0")); }
function contextPtr(s) {
  s = (s == null) ? "" : String(s);
  return s ? cstr(s) : null;
}
function applyContext(kind, target, ctx) {
  if (!target) return;
  ctx = ctx || {};
  const t = contextPtr(ctx.title), d = contextPtr(ctx.description), c = contextPtr(ctx.caption);
  let sc = Number(ctx.score);
  if (!isFinite(sc) || sc <= 0) sc = 0;
  try {
    if (kind === "file") x.tinyasr_file_set_context(target, t ? t[0] : 0, d ? d[0] : 0, c ? c[0] : 0, sc);
    else x.tinyasr_session_set_context(target, t ? t[0] : 0, d ? d[0] : 0, c ? c[0] : 0, sc);
    const title = (ctx.title == null) ? "" : String(ctx.title), desc = (ctx.description == null) ? "" : String(ctx.description), cap = (ctx.caption == null) ? "" : String(ctx.caption);
    postMessage({ type: "context", kind: kind, titleChars: title.length, descriptionChars: desc.length, captionChars: cap.length, score: sc });
  } finally {
    if (t) free(t);
    if (d) free(d);
    if (c) free(c);
  }
}''')
    html = apply_hook(html, "context-session-start",
        r'''      S = newSession(m.lang);
    } else if (m.type === "replay") {''',
        r'''      S = newSession(m.lang);
      applyContext("session", S, m.context);
    } else if (m.type === "replay") {''')
    html = apply_hook(html, "context-replay-start",
        r'''      M = models[m.file];
      S = newSession(m.lang);
      const ev = [];''',
        r'''      M = models[m.file];
      S = newSession(m.lang);
      applyContext("session", S, m.context);
      const ev = [];''')
    html = apply_hook(html, "context-file-start",
        r'''      const f = create((l, err, n) => x.tinyasr_file_new(models[m.file], l, BEAM, err, n), m.lang);
      const drain = () => {''',
        r'''      const f = create((l, err, n) => x.tinyasr_file_new(models[m.file], l, BEAM, err, n), m.lang);
      applyContext("file", f, m.context);
      const drain = () => {''')
    html = apply_hook(html, "context-worker-event",
        'function onWorker(ev) {\n  const m = ev.data;\n  if (m.type === "ready") {',
        'function onWorker(ev) {\n  const m = ev.data;\n  if (m.type === "context") {\n'
        '    try { window.__tinyasrLastContext = { kind: m.kind, titleChars: m.titleChars, descriptionChars: m.descriptionChars, captionChars: m.captionChars, score: m.score }; } catch (e) {}\n'
        '    try { if (typeof window.__tinyasrLog === "function") window.__tinyasrLog("INFO", "context", "engine applied; kind=" + m.kind + ", titleChars=" + m.titleChars + ", descriptionChars=" + m.descriptionChars + ", captionChars=" + m.captionChars + ", score=" + m.score); } catch (e) {}\n'
        '  } else if (m.type === "ready") {')
    html = apply_hook(html, "context-start-message",
        'worker.postMessage({ type: "start", file: MODELS[mi].file, lang: code(MODELS[mi].file, startLang || theLang()) });',
        'worker.postMessage({ type: "start", file: MODELS[mi].file, lang: code(MODELS[mi].file, startLang || theLang()), context: window.__tinyasrGetContext() });')
    html = apply_hook(html, "context-replay-message",
        'worker.postMessage({ type: "replay", file: rec.file, lang: code(rec.file, r.lang), chunks: recAudio.map(c => c.slice()), finish: !live });',
        'worker.postMessage({ type: "replay", file: rec.file, lang: code(rec.file, r.lang), chunks: recAudio.map(c => c.slice()), finish: !live, context: window.__tinyasrGetContext() });')
    html = apply_hook(html, "context-file-message",
        'worker.postMessage({ type: "file", file, x, lang: code(file, L) }, [x.buffer]);',
        'worker.postMessage({ type: "file", file, x, lang: code(file, L), context: window.__tinyasrGetContext() }, [x.buffer]);')

    # v1.6.2: attach engine diagnostics (WASM memory size, session/model counts) to worker errors.
    html = apply_hook(html, "engine-error-diag",
        '  } catch (err) { postMessage({ type: "error", text: String(err && err.stack || err) }); }\n',
        '  } catch (err) {\n'
        '    var __diag = null;\n'
        '    try { __diag = { wasmMemoryBytes: (typeof MEM !== "undefined" && MEM && MEM.buffer) ? MEM.buffer.byteLength : 0, sessionActive: !!S, modelCount: Object.keys(models).length }; } catch (e) {}\n'
        '    postMessage({ type: "error", text: String(err && err.stack || err), diag: __diag });\n'
        '  }\n')

    # v1.6.2: route the page's worker error/ready handling through the recovery wrapper when present.
    html = apply_hook(html, "worker-recovery",
        '  worker = engineWorker("worker-src");\n  worker.onmessage = onWorker;\n',
        '  worker = engineWorker("worker-src");\n  worker.onmessage = (window.__tinyasrOnWorker || onWorker);\n')

    # v1.6.0: surface the server's readable error body (e.g. storage precheck) in the page.
    html = apply_hook(html, "model-fetch-error",
        'async function fetchModelFile(name) {\n'
        '  const r = await fetch(name + ".gz");\n'
        '  if (r.ok) return r;\n'
        '  const plain = await fetch(name);\n'
        '  if (!plain.ok) throw new Error(`${name}: ${plain.status} ${plain.statusText}`);\n'
        '  return plain;\n'
        '}\n',
        'async function fetchModelFile(name) {\n'
        '  const r = await fetch(name + ".gz");\n'
        '  if (r.ok) return r;\n'
        '  let gzDetail = "";\n'
        '  try { gzDetail = (await r.text()).trim(); } catch (e) {}\n'
        '  if (r.status !== 404) throw new Error(gzDetail || `${name}.gz: ${r.status} ${r.statusText}`);\n'
        '  const plain = await fetch(name);\n'
        '  if (plain.ok) return plain;\n'
        '  let plainDetail = "";\n'
        '  try { plainDetail = (await plain.text()).trim(); } catch (e) {}\n'
        '  throw new Error(plainDetail || gzDetail || `${name}: ${plain.status} ${plain.statusText}`);\n'
        '}\n')

    # ---- visible JS strings ----
    label_hooks = [
        ('label-auto-detect', 'Auto-detect language', '自动检测语言（推荐）', 1),
        ('label-downloading-model', 'Downloading the ${esc(M.name)} model…', '正在下载 ${esc(M.name)} 模型…', 1),
        ('label-loading-model', 'Loading the ${esc(M.name)} model…', '正在加载 ${esc(M.name)} 模型…', 1),
        ('label-download-failed', 'Could not download ${esc(BASE + M.file)}: ${esc(err.message)}', '模型下载失败（${esc(M.file)}）：${esc(err.message)}${/存储|空间|storage|Wi‑Fi|wifi|取消|cancel|无网络|no network/i.test(String(err.message)) ? "" : "。请检查网络后重试"}', 1),
        ('label-ready', 'Ready${m.threads > 1 ? ` (${m.threads} threads)` : ""}. The speech model downloads when you first use it (about 31 MB).', '准备就绪${m.threads > 1 ? `（${m.threads} 线程）` : ""}。模型不随应用打包；点击录音或选择语言后会自动检测并按需下载（约 30–38 MB）。', 1),
        ('label-error-status', 'status("Error: " + esc(m.text));', 'status("出错：" + esc(m.text));', 1),
        ('label-done', 'Done (${esc(langName(m.lang))}): ${(1 / m.rtf).toFixed(1)}× faster than real time on this device. Click a word to play from it.', '完成（${esc(langName(m.lang))}）：本机速度约为实时的 ${(1 / m.rtf).toFixed(1)} 倍。点击文字可从该处播放录音。', 1),
        ('label-transcribing', 'Transcribing…', '正在转写…', 2),
        ('label-detected', 'Detected ${esc(langName(L))} (${Math.round(100 * r.p)}%)…', '检测到 ${esc(langName(L))}（${Math.round(100 * r.p)}%）…', 1),
        ('label-language-unclear-likeliest', 'Language not clear; using the likeliest, ${esc(langName(L))} (${Math.round(100 * t.p)}%)…', '语言不确定，使用最可能的 ${esc(langName(L))}（${Math.round(100 * t.p)}%）…', 1),
        ('label-no-model-sounds-like', 'This sounds like ${esc(langName(r.lang))}, which no model recognizes yet; using ${esc(langName(L))}…', '听起来像 ${esc(langName(r.lang))}，但暂无对应模型；改用 ${esc(langName(L))}…', 1),
        ('label-language-unclear', 'Language not clear; using ${esc(langName(L))}…', '语言不确定，改用 ${esc(langName(L))}…', 1),
        ('label-listening-sounds-like-unknown', 'Listening… this sounds like ${esc(langName(r.lang))} (${Math.round(100 * r.p)}%), which no model recognizes yet; staying with ${esc(langName(rec.lang))}', '正在聆听…听起来像 ${esc(langName(r.lang))}（${Math.round(100 * r.p)}%），但暂无对应模型；继续使用 ${esc(langName(rec.lang))}', 1),
        ('label-listening-detected', 'Listening… ${esc(langName(r.lang))} (detected, ${Math.round(100 * r.p)}%)', '正在聆听…${esc(langName(r.lang))}（已检测，${Math.round(100 * r.p)}%）', 1),
        ('label-listening-switching', 'Listening… switching to ${esc(langName(r.lang))} (${Math.round(100 * r.p)}%)${loaded[MODELS[mi].file] ? "" : ", downloading its model"}', '正在聆听…切换到 ${esc(langName(r.lang))}（${Math.round(100 * r.p)}%）${loaded[MODELS[mi].file] ? "" : "，正在下载模型"}', 1),
        ('label-language-result', '${esc(langName(r.lang))} (${sure ? "detected" : "likeliest, not sure"}, ${Math.round(100 * r.p)}%)', '${esc(langName(r.lang))}（${sure ? "已检测" : "最可能，不确定"}，${Math.round(100 * r.p)}%）', 1),
        ('label-listening', 'Listening… ${what}', '正在聆听…${what}', 1),
        ('label-done-what', 'Done: ${what}', '完成：${what}', 1),
        ('label-listening-detecting', 'Listening… (${esc(langName(startLang))}, detecting the language)', '正在聆听…（${esc(langName(startLang))}，正在检测语言）', 1),
        ('label-status-downloading', 'status("Downloading the model…");', 'status("正在下载模型…");', 1),
        ('label-mic-stop', '$("mic").textContent = "■ Stop";', '$("mic").textContent = "■ 停止";', 1),
        ('label-mic-record', '$("mic").textContent = "● Record";', '$("mic").textContent = "● 开始录音";', 1),
        ('label-status-stopped', 'status("Stopped.");', 'status("已停止。");', 1),
        ('label-microphone', '"Microphone: "', '"麦克风："', 2),
        ('label-status-decoding', 'status(`Decoding ${esc(f.name)}…`);', 'status(`正在解码 ${esc(f.name)}…`);', 1),
        ('label-status-decode-error', 'status("Could not decode the file: " + esc(err.message));', 'status("无法解码该文件：" + esc(err.message));', 1),
        ('label-status-start-failed', 'boot().catch(err => status("Failed to start: " + esc(err.message)));', 'boot().catch(err => status("启动失败：" + esc(err.message) + "。请检查网络连接后重新打开应用。"));', 1),
        ('label-tinylid-speech', '`tinylid, ${sec.toFixed(1)} s of speech: `', '`语种检测（tinylid）：${sec.toFixed(1)} 秒语音：`', 1),
        ('label-not-sure-threshold', '`  (not sure: needs ${Math.round(100 * minP)}%)`', '`（不确定：置信度需达到 ${Math.round(100 * minP)}%）`', 1),
        ('label-mic-no-sound', 'No sound from the microphone "${esc(t?.label || "default")}" (${st.sampleRate || recording.ctx.sampleRate} Hz, peak ${peak ? (20 * Math.log10(peak)).toFixed(0) + " dBFS" : "exactly 0"}): it may be muted, or not the input you speak into.', '麦克风“${esc(t?.label || "default")}”没有声音（${st.sampleRate || recording.ctx.sampleRate} Hz，峰值 ${peak ? (20 * Math.log10(peak)).toFixed(0) + " dBFS" : "0"}）：可能被静音，或未选择到正确的输入设备。', 1),
        ('label-listening-plain', 'Listening…', '正在聆听…', 1),
    ]
    for hook, old, new, count in label_hooks:
        html = apply_hook(html, hook, old, new, count)

    # v1.6.4: record when the live recording started so the page can report first-text latency.
    html = apply_hook(html, "recording-start-time",
        '    recording = { stream, ctx, rec };\n',
        '    recording = { stream, ctx, rec, startedAt: Date.now() };\n')

    # v1.6.5: O-03 detect-first auto mode on first use (no remembered language): record first, detect with tinylid,
    # then download/load only the detected language model; the saved-language and manual-model paths keep preloading.
    html = apply_hook(html, "detect-first-start",
        '  const startLang = auto() ? lastLang() : null;\n  const mi = auto() ? MODEL_OF[startLang] : +$("model").value;\n',
        '  const saved = auto() ? savedLang() : null;\n  const startLang = auto() ? lastLang() : null;\n  const mi = auto() ? (saved ? MODEL_OF[saved] : -1) : +$("model").value;\n  const detectFirst = auto() && !saved;\n')
    html = apply_hook(html, "detect-first-record",
        '    if (!loaded[MODELS[mi].file]) status("正在下载模型…");\n    await getModel(mi);\n    recAudio = [];\n    newPara();  // a new recording, a new paragraph\n    const rec = { lang: startLang, file: MODELS[mi].file, step: 0, busy: false, done: false, para: paras[paras.length - 1] };\n',
        '    if (!detectFirst) {\n      if (!loaded[MODELS[mi].file]) status("正在下载模型…");\n      await getModel(mi);\n    }\n    recAudio = [];\n    newPara();  // a new recording, a new paragraph\n    const rec = { lang: detectFirst ? null : startLang, file: detectFirst ? null : MODELS[mi].file, step: 0, busy: false, waiting: detectFirst, done: false, para: paras[paras.length - 1] };\n')
    html = apply_hook(html, "detect-first-audio",
        '      recAudio.push(x.slice()); worker.postMessage({ type: "audio", x }, [x.buffer]);\n      if (auto()) autoStep(rec);\n',
        '      recAudio.push(x.slice());\n      if (!rec.waiting) worker.postMessage({ type: "audio", x }, [x.buffer]);\n      if (auto()) autoStep(rec);\n')
    html = apply_hook(html, "detect-first-onstart",
        '    worker.postMessage({ type: "start", file: MODELS[mi].file, lang: code(MODELS[mi].file, startLang || theLang()), context: window.__tinyasrGetContext() });\n    recording = { stream, ctx, rec, startedAt: Date.now() };\n    $("mic").disabled = false; $("mic").textContent = "■ 停止"; $("mic").classList.add("on");\n    status(auto() ? `正在聆听…（${esc(langName(startLang))}，正在检测语言）` : "正在聆听…");\n',
        '    if (!detectFirst) worker.postMessage({ type: "start", file: MODELS[mi].file, lang: code(MODELS[mi].file, startLang || theLang()), context: window.__tinyasrGetContext() });\n    recording = { stream, ctx, rec, startedAt: Date.now() };\n    $("mic").disabled = false; $("mic").textContent = "■ 停止"; $("mic").classList.add("on");\n    if (detectFirst) status("正在聆听…");\n    else status(auto() ? `正在聆听…（${esc(langName(startLang))}，正在检测语言）` : "正在聆听…");\n')
    html = apply_hook(html, "detect-first-autostep",
        'function autoStep(rec) {\n  if (rec.busy || rec.done || rec.step >= LID_AT.length) return;\n',
        'function autoStep(rec) {\n  if (rec.busy || rec.switching || rec.done || rec.step >= LID_AT.length) return;\n')
    html = apply_hook(html, "detect-first-verdict",
        '  verdict(x, sec, minP).then(r => {\n    rec.busy = false;\n    if (r !== undefined) rec.step++;  // that much speech heard: the next check waits for more\n    if (!r) return;\n',
        '  verdict(x, sec, minP).then(r => {\n    rec.busy = false;\n    if (r !== undefined) rec.step++;  // that much speech heard: the next check waits for more\n    if (rec.switching || rec.done) return;  // another switch or Stop is already handling this recording\n    if (!r) return;\n')
    html = apply_hook(html, "detect-first-unknown-lang",
        '    if (!(r.lang in MODEL_OF)) {\n      if (recording?.rec === rec) status(`正在聆听…听起来像 ${esc(langName(r.lang))}（${Math.round(100 * r.p)}%），但暂无对应模型；继续使用 ${esc(langName(rec.lang))}`);\n      return;\n    }\n',
        '    if (!(r.lang in MODEL_OF)) {\n      if (rec.lang) {\n        if (recording?.rec === rec) status(`正在聆听…听起来像 ${esc(langName(r.lang))}（${Math.round(100 * r.p)}%），但暂无对应模型；继续使用 ${esc(langName(rec.lang))}`);\n      } else if (recording?.rec === rec) status("正在聆听…");\n      return;\n    }\n')
    html = apply_hook(html, "final-check",
        "async function finalCheck(rec) {\n  if (rec.confirmed || !recAudio.length) return;\n  const n = recAudio.reduce((a, c) => a + c.length, 0), x = new Float32Array(n);\n  let k = 0; for (const c of recAudio) { x.set(c, k); k += c.length; }\n  const sec = speechOnly(x).length / 16000;\n  if (sec < 0.5 || sec > 30) return;  // long recordings: the checks while recording decided (or the language stays)\n  const r = await verdict(x, sec, 0.6);\n  if (!r) return;\n  if (r.sure) {\n    if (!(r.lang in MODEL_OF)) return;\n    saveLang(r.lang);\n    if (r.lang !== rec.lang) switchTo(rec, r);\n    return;\n  }\n  // not sure (a short phrase, or noise): tinylid's likeliest language, unless that is little more than a guess (see\n  // LID_MOVE); then the recording stays in the language it was recognized in\n  const t = likeliest(r);\n  if (t && t.p >= LID_MOVE && t.lang !== rec.lang) switchTo(rec, t, false);\n}\n",
        "async function finalCheck(rec) {\n  if (rec.confirmed || !recAudio.length) return;\n  const n = recAudio.reduce((a, c) => a + c.length, 0), x = new Float32Array(n);\n  let k = 0; for (const c of recAudio) { x.set(c, k); k += c.length; }\n  const sec = speechOnly(x).length / 16000;\n  let best = null;\n  if (sec >= 0.5 && sec <= 30) {\n    const r = await verdict(x, sec, 0.6);\n    if (rec.confirmed || rec.switching) return;\n    if (r) {\n      best = r;\n      if (r.sure) {\n        if (r.lang in MODEL_OF) {\n          saveLang(r.lang);\n          if (r.lang !== rec.lang) { rec.confirmed = true; switchTo(rec, r); return; }\n        }\n      } else {\n        // not sure (a short phrase, or noise): tinylid's likeliest language, unless that is little more than a guess (see\n        // LID_MOVE); then the recording stays in the language it was recognized in\n        const t = likeliest(r);\n        if (t && t.p >= LID_MOVE && t.lang !== rec.lang) { rec.confirmed = true; switchTo(rec, t, false); return; }\n      }\n    }\n  }\n  if (rec.waiting && !rec.confirmed) {\n    // v1.6.5: detect-first could not settle a language before Stop; use the likeliest / remembered / default one and transcribe the buffered audio.\n    let fallbackLang = null;\n    if (!savedLang() && best) {\n      const t = likeliest(best);\n      if (t) fallbackLang = t.lang;\n    }\n    if (!fallbackLang) fallbackLang = savedLang() || lastLang();\n    if (!(fallbackLang in MODEL_OF)) fallbackLang = lastLang();\n    rec.confirmed = true;\n    switchTo(rec, { lang: fallbackLang, p: 0 }, true, true);\n  }\n}\n")
    html = apply_hook(html, "switch-to",
        'async function switchTo(rec, r, sure = true) {\n  const mi = MODEL_OF[r.lang];\n  if (recording?.rec === rec) status(`正在聆听…切换到 ${esc(langName(r.lang))}（${Math.round(100 * r.p)}%）${loaded[MODELS[mi].file] ? "" : "，正在下载模型"}`);\n  await getModel(mi);\n  if ((recording && recording.rec !== rec) || fileMode || rec.cleared || (rec.done && paras[paras.length - 1] !== rec.para)) return;  // something newer started meanwhile\n  rec.lang = r.lang; rec.file = MODELS[mi].file;\n  const live = recording?.rec === rec;\n  worker.postMessage({ type: "replay", file: rec.file, lang: code(rec.file, r.lang), chunks: recAudio.map(c => c.slice()), finish: !live, context: window.__tinyasrGetContext() });\n  const what = `${esc(langName(r.lang))}（${sure ? "已检测" : "最可能，不确定"}，${Math.round(100 * r.p)}%）`;\n  status(live ? `正在聆听…${what}` : `完成：${what}`);\n}\n',
        'async function switchTo(rec, r, sure = true, fallback = false) {\n  const mi = MODEL_OF[r.lang];\n  const firstModel = !!rec.waiting;\n  rec.switching = true;\n  try {\n    if (firstModel) {\n      if (recording?.rec === rec) status("正在下载模型…");\n    }\n    else if (recording?.rec === rec) status(`正在聆听…切换到 ${esc(langName(r.lang))}（${Math.round(100 * r.p)}%）${loaded[MODELS[mi].file] ? "" : "，正在下载模型"}`);\n    await getModel(mi);\n    if ((recording && recording.rec !== rec) || fileMode || rec.cleared || (rec.done && paras[paras.length - 1] !== rec.para)) return;  // something newer started meanwhile\n    rec.lang = r.lang; rec.file = MODELS[mi].file;\n    const live = recording?.rec === rec;\n    rec.waiting = false;\n    worker.postMessage({ type: "replay", file: rec.file, lang: code(rec.file, r.lang), chunks: recAudio.map(c => c.slice()), finish: !live, context: window.__tinyasrGetContext() });\n    const what = fallback ? `${esc(langName(r.lang))}` : `${esc(langName(r.lang))}（${sure ? "已检测" : "最可能，不确定"}，${Math.round(100 * r.p)}%）`;\n    status(live ? `正在聆听…${what}` : `完成：${what}`);\n  } finally {\n    rec.switching = false;\n  }\n}\n')

    # ---- we do not ship sw.js; drop the service-worker reload branch (single-thread WASM only) ----
    html, n = re.subn(r"// threads need the page cross-origin isolated.*?\n}\nboot\(\)\.catch", "boot().catch", html, flags=re.S)
    if n != 1:
        raise SystemExit(f"service-worker block removal failed: n={n}")

    # ---- mobile CSS additions ----
    # The native theme now has a values-night variant and the page follows prefers-color-scheme,
    # so the earlier forced-light override is intentionally removed.
    css = """
/* ---- TinyASR Android app additions ---- */
#out, #out * { -webkit-user-select: text; user-select: text; }
/* The native header already shows the app title/subtitle: hide the duplicate web headings. */
main > h1, main > .sub { display: none; }
/* Primary action first: full-width large record button, then full-width language picker, then two secondary actions. */
.bar { display: grid !important; grid-template-columns: 1fr 1fr; gap: 10px !important; margin: 10px 0 !important; align-items: stretch; }
.bar > #mic { grid-column: 1 / -1; min-height: 56px; font-size: 18px; font-weight: 600; border-radius: 16px;
              box-shadow: 0 4px 14px rgba(47, 111, 222, .24); }
.bar > #model { grid-column: 1 / -1; width: 100%; min-height: 46px; border-radius: 12px; font-size: 15px; }
.bar > #lang { grid-column: 1 / -1; width: 100%; min-height: 42px; border-radius: 12px; }
.bar > #filebtn { grid-column: 1 / 2; min-height: 44px; display: flex; align-items: center; justify-content: center; border-radius: 12px; }
.bar > #clear { grid-column: 2 / 3; min-height: 44px; border-radius: 12px; }
#save { display: none !important; }
/* Recording status strip: state dot + timer + live input level. */
#recState { display: flex; align-items: center; gap: 8px; margin: 2px 0 8px; padding: 9px 12px; border: 1px solid var(--line);
            border-radius: 12px; background: var(--surface); font-size: 13px; color: var(--muted); }
#recState .dot { width: 9px; height: 9px; border-radius: 50%; background: var(--faint); flex: none; }
#recState.on { color: var(--live); border-color: rgba(194, 59, 43, .35); }
#recState.on .dot { background: var(--live); animation: tinyasrPulse 1.2s ease-in-out infinite; }
@keyframes tinyasrPulse { 0%, 100% { opacity: 1; } 50% { opacity: .35; } }
#recTime { font-variant-numeric: tabular-nums; font-weight: 600; color: var(--text); min-width: 88px; }
#recState.on #recTime { color: var(--live); }
#recLevel { flex: 1; height: 6px; border-radius: 3px; background: var(--line); overflow: hidden; }
#recLevel > i { display: block; height: 100%; width: 0; background: var(--live); border-radius: 3px; transition: width .12s linear; }
/* Status and download cards. */
#status { padding: 8px 12px; border: 1px solid var(--line); border-radius: 12px; background: var(--surface); margin: 8px 0; }
#dl { border-radius: 12px; }
/* Result card header with character count. */
#resultInfo { display: flex; justify-content: space-between; align-items: center; margin: 12px 2px 6px; font-size: 13px; color: var(--muted); }
#resultInfo b { color: var(--text); font-weight: 600; font-size: 14px; }
#out { border-radius: 14px; padding: 16px; box-shadow: 0 1px 2px rgba(0, 0, 0, .03); }
@media (max-width: 600px) {
  main { padding: 12px 12px 40px !important; }
  button, select, label.file { padding: 9px 12px; }
  #out { font-size: 19px; line-height: 1.65; min-height: 200px; max-height: 50vh; }
}
"""
    css += r"""
/* ---- v1.4.1 timeline result view ---- */
#out { white-space: normal; padding: 12px 12px; }
#out .tl-para { margin: 0 0 10px; }
#out .tl-para:last-child { margin-bottom: 0; }
#out .tl-para + .tl-para { border-top: 1px dashed var(--line); padding-top: 10px; }
#out .tl-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; margin: 0 2px 6px; font-size: 12px; line-height: 1.4; color: var(--muted); white-space: normal; }
#out .tl-badge { font-weight: 600; color: var(--accent); background: rgba(47, 111, 222, .10); padding: 2px 8px; border-radius: 999px; white-space: nowrap; }
#out .tl-range { font-variant-numeric: tabular-nums; white-space: nowrap; }
#out .tl-seg { display: grid; grid-template-columns: 60px 1fr; gap: 2px 10px; align-items: start; padding: 7px 8px 7px 6px; margin: 3px 0; border-radius: 12px; border: 1px solid transparent; transition: background .15s ease, border-color .15s ease; white-space: normal; }
#out .tl-seg.active { background: rgba(47, 111, 222, .09); border-color: rgba(47, 111, 222, .35); }
#out .tl-seg .tl-ts { display: flex; flex-direction: column; align-items: flex-start; gap: 1px; width: 100%; margin: 0; padding: 4px 6px; border: 0; border-radius: 9px; background: rgba(47, 111, 222, .09); color: var(--accent); font-family: inherit; font-size: 11px; line-height: 1.35; text-align: left; font-variant-numeric: tabular-nums; min-height: 0; white-space: nowrap; }
#out .tl-seg .tl-ts.click { cursor: pointer; }
#out .tl-seg .tl-ts.click:active { background: rgba(47, 111, 222, .22); }
#out .tl-ts .tl-start { font-weight: 700; font-size: 12px; }
#out .tl-ts .tl-end { color: var(--muted); font-size: 10px; }
#out .tl-text { min-width: 0; white-space: normal; line-height: 1.65; word-break: break-word; }
#out .tl-text .w { border-radius: 4px; }
#out .tl-live { background: rgba(47, 111, 222, .05); }
#out .tl-live .tl-ts { background: transparent; color: var(--muted); font-size: 11px; padding-top: 6px; }
#out .tl-live .tl-caret { color: var(--accent); margin-left: 2px; animation: tinyasrPulse 1.2s ease-in-out infinite; }
#resultInfo .tl-hint { flex: 1; margin-left: 8px; font-size: 12px; color: var(--muted); font-weight: 400; }
@media (max-width: 420px) {
  #out .tl-seg { grid-template-columns: 54px 1fr; gap: 2px 8px; }
  #out .tl-seg .tl-ts { padding: 4px 5px; }
}
/* ---- v1.8.7 local page history ---- */
#tinyasrHistory { margin: 14px 2px 0; border: 1px solid var(--line); border-radius: 14px; background: var(--surface); padding: 10px 12px; font-size: 13px; color: var(--text); }
#tinyasrHistory[hidden] { display: none !important; }
#tinyasrHistory .th-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-bottom: 8px; flex-wrap: wrap; }
#tinyasrHistory .th-title { font-weight: 600; font-size: 14px; color: var(--text); }
#tinyasrHistory .th-count { color: var(--muted); font-variant-numeric: tabular-nums; }
#tinyasrHistory .th-empty { color: var(--muted); padding: 6px 0; }
#tinyasrHistory .th-item { border-top: 1px dashed var(--line); padding: 9px 0; }
#tinyasrHistory .th-item:first-child { border-top: 0; padding-top: 0; }
#tinyasrHistory .th-meta { font-size: 12px; color: var(--muted); margin-bottom: 4px; overflow-wrap: anywhere; }
#tinyasrHistory .th-text { white-space: pre-wrap; overflow-wrap: anywhere; line-height: 1.55; max-height: 8.4em; overflow: hidden; }
#tinyasrHistory .th-actions { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 8px; }
#tinyasrHistory .th-btn { min-height: 36px; padding: 6px 12px; font-size: 13px; border-radius: 10px; }
"""
    html = apply_hook(html, "mobile-css", "</style>", css + "</style>")

    # ---- native bridge helpers: transcript text, diagnostics forwarding, native microphone fallback ----
    helper = r"""
<script>
/* Added by TinyASR Android shell (v1.1.0):
   - expose the transcript text to the native clipboard/edit dialog
   - forward JS errors and page status changes to the native diagnostic log
   - if WebView getUserMedia() cannot start audio (e.g. HarmonyOS / 卓易通:
     "Could not start audio source"), retry with default processing and then fall back
     to the native AudioRecord bridge (window.__tinyasrOnNativeMicChunk). */
(function () {
  function log(level, tag, msg) {
    try { if (window.tinyasrAndroid && tinyasrAndroid.log) tinyasrAndroid.log(level, tag, String(msg).slice(0, 3500)); } catch (e) {}
  }
  window.__tinyasrLog = log;
  window.__tinyasrDiagEvent = function (kind, payload) {
    try { if (window.tinyasrAndroid && tinyasrAndroid.event) tinyasrAndroid.event(String(kind), JSON.stringify(payload || {})); } catch (e) {}
  };

  window.addEventListener('error', function (ev) {
    log('ERROR', 'js-error', (ev.message || 'error') + ' @ ' + (ev.filename || '') + ':' + (ev.lineno || 0) + ':' + (ev.colno || 0));
  });
  window.addEventListener('unhandledrejection', function (ev) {
    var r = ev.reason;
    log('ERROR', 'js-rejection', (r && (r.stack || r.message)) || String(r));
  });

  try {
    log('INFO', 'page', 'helpers installed; ua=' + navigator.userAgent + '; secure=' + window.isSecureContext
      + '; isolated=' + self.crossOriginIsolated + '; cores=' + navigator.hardwareConcurrency
      + '; mediaDevices=' + !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia));
  } catch (e) {}

  function watchText(id, tag) {
    try {
      var el = document.getElementById(id);
      if (!el) return;
      var last = '';
      var report = function () {
        var s = (el.textContent || '').replace(/\s+/g, ' ').trim();
        if (id === 'dl') s = s.replace(/\s*\d+(?:\.\d+)?\s*\/\s*\d+(?:\.\d+)?\s*MB/, '');
        if (s && s !== last) { last = s; log('INFO', tag, s); }
      };
      new MutationObserver(report).observe(el, { childList: true, subtree: true, characterData: true });
      report();
    } catch (e) {}
  }
  watchText('status', 'page-status');
  watchText('dl', 'page-download');
  watchText('lid', 'page-lid');

  // Chinese display names for the model picker and page status messages (keys = official model files).
  var MODEL_ZH = {
    "en-fa.tzf": "英语 / 波斯语",
    "en-ru-uk.tzf": "英语 / 俄语 / 乌克兰语",
    "en-es-it-pt.tzf": "西班牙语 / 意大利语 / 葡萄牙语",
    "uz.tzf": "乌兹别克语",
    "fa.tzf": "波斯语",
    "en-km.tzf": "高棉语（含英语）",
    "ar.tzf": "阿拉伯语（标准语 + 11 种方言）",
    "id-ms.tzf": "印度尼西亚语 / 马来语",
    "fr-de.tzf": "法语 / 德语",
    "zh.tzf": "中文（简体 / 繁体）",
    "tr-az.tzf": "土耳其语 / 阿塞拜疆语",
    "hi-mr-ur.tzf": "印地语 / 马拉地语 / 乌尔都语",
    "pl-cs-sk.tzf": "波兰语 / 捷克语 / 斯洛伐克语",
    "bg-sr-hr-bs-sl-mk.tzf": "保加利亚语 / 塞尔维亚语 / 克罗地亚语 / 波斯尼亚语 / 斯洛文尼亚语 / 马其顿语",
    "ko.tzf": "韩语",
    "vi.tzf": "越南语",
    "nl-sv-no-da-is-af.tzf": "荷兰语 / 瑞典语 / 挪威语 / 丹麦语 / 冰岛语 / 南非荷兰语",
    "ja.tzf": "日语（标准 / 平假名 / 片假名）",
    "he.tzf": "希伯来语",
    "kk-ky.tzf": "哈萨克语 / 吉尔吉斯语",
    "th-lo.tzf": "泰语 / 老挝语",
    "my.tzf": "缅甸语",
    "gu-bn-pa-si-or-as.tzf": "古吉拉特语 / 孟加拉语 / 旁遮普语 / 僧伽罗语 / 奥里亚语 / 阿萨姆语",
    "ta-te-kn-ml.tzf": "泰米尔语 / 泰卢固语 / 卡纳达语 / 马拉雅拉姆语",
    "hu-fi-et.tzf": "匈牙利语 / 芬兰语 / 爱沙尼亚语",
    "ro-sq.tzf": "罗马尼亚语 / 阿尔巴尼亚语",
    "el.tzf": "希腊语",
    "ka-hy.tzf": "格鲁吉亚语 / 亚美尼亚语",
    "yue.tzf": "粤语",
    "lt-lv.tzf": "立陶宛语 / 拉脱维亚语",
    "ku.tzf": "库尔德语（库尔曼吉 / 索拉尼）",
    "tt-ba.tzf": "鞑靼语 / 巴什基尔语",
    "mn.tzf": "蒙古语",
    "tg.tzf": "塔吉克语",
    "tk.tzf": "土库曼语",
    "am.tzf": "阿姆哈拉语",
    "be.tzf": "白俄罗斯语",
    "bn.tzf": "孟加拉语"
  };
  try {
    if (typeof MODELS !== "undefined") {
      for (var mi = 0; mi < MODELS.length; mi++) {
        var zhName = MODEL_ZH[MODELS[mi].file];
        if (zhName) MODELS[mi].name = zhName;
      }
      var sel = document.getElementById("model");
      if (sel) {
        for (var mj = 0; mj < MODELS.length; mj++) {
          var zn = MODEL_ZH[MODELS[mj].file];
          if (!zn) continue;
          var opt = sel.querySelector('option[value="' + mj + '"]');
          if (opt) opt.textContent = zn;
        }
      }
      log('INFO', 'page', 'models localized: ' + Object.keys(MODEL_ZH).length + ' zh names');
    }
  } catch (e) { log('WARN', 'page', 'model zh mapping failed: ' + e); }

  // ---- transcript helpers for native copy / edit ----
  function joinWords(ws) {
    if (!ws || !ws.length) return "";
    var s = "";
    for (var i = 0; i < ws.length; i++) {
      var w = ws[i];
      if (!w) continue;
      if (i && !w.join) s += " ";
      s += (w.text == null ? "" : w.text);
    }
    return s;
  }
  window.__tinyasrGetPlainText = function () {
    try {
      var parts = [];
      if (typeof paras !== "undefined" && paras && paras.length) {
        for (var i = 0; i < paras.length; i++) {
          var t = joinWords(paras[i]);
          if (t) parts.push(t);
        }
      }
      if (parts.length) return parts.join("\n\n");
      var open = (typeof openW !== "undefined" && openW) ? openW : [];
      var tail = (typeof tail !== "undefined" && tail) ? tail : [];
      var s = joinWords(open);
      if (tail.length) s += (open.length && !tail[0].join ? " " : "") + joinWords(tail);
      if (s.trim()) return s;
      var out = document.getElementById("out");
      if (out) {
        var e = out.querySelector(".empty");
        if (!e) return (out.innerText || out.textContent || "").trim();
      }
    } catch (e) {}
    return "";
  };
  window.__tinyasrGetTextEncoded = function () {
    try { return encodeURIComponent(window.__tinyasrGetPlainText()); } catch (e) { return ""; }
  };

  // ---- native microphone fallback (Android AudioRecord -> PCM float32 chunks) ----
  window.__tinyasrNativeMicSink = null;
  window.__tinyasrOnNativeMicChunk = function (b64) {
    try {
      var bin = atob(b64), len = bin.length, bytes = new Uint8Array(len);
      for (var i = 0; i < len; i++) bytes[i] = bin.charCodeAt(i);
      var f = new Float32Array(bytes.buffer);
      if (window.__tinyasrNativeMicSink) window.__tinyasrNativeMicSink(f);
    } catch (e) { log('ERROR', 'mic', 'native chunk handler failed: ' + e); }
  };
  window.__tinyasrOnNativeMicError = function (msg) {
    log('ERROR', 'mic', msg);
    try { status('麦克风：' + msg + '。请点右上角“诊断”查看/导出日志'); } catch (e) {}
  };

  var origOpenMic = window.openMic;
  var origCloseMic = window.closeMic;
  if (typeof origOpenMic === 'function') {
    window.openMic = async function (raw, onChunk) {
      var errors = [];
      if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
        var tries = raw ? [true, false] : [false];
        for (var ti = 0; ti < tries.length; ti++) {
          var rawFlag = tries[ti];
          var got = null, patched = false;
          var md = navigator.mediaDevices, origGUM = md.getUserMedia;
          try {
            md.getUserMedia = async function (c) { var s = await origGUM.call(md, c); got = s; return s; };
            patched = true;
          } catch (e) { patched = false; }
          try {
            var m = await origOpenMic(rawFlag, onChunk);
            if (ti > 0) log('INFO', 'mic', 'WebView getUserMedia succeeded with default processing constraints');
            try { if (window.tinyasrAndroid && tinyasrAndroid.setRecordingActive) tinyasrAndroid.setRecordingActive(true); } catch (e) {}
            return m;
          } catch (e) {
            if (got) { try { got.getTracks().forEach(function (t) { t.stop(); }); } catch (ignore) {} }
            var msg = (e && (e.name ? e.name + ': ' : '') + (e.message || e)) || String(e);
            errors.push((rawFlag ? 'raw' : 'default') + '=' + msg);
            log('WARN', 'mic', 'WebView openMic(' + rawFlag + ') failed: ' + msg);
          } finally {
            if (patched) { try { md.getUserMedia = origGUM; } catch (e) {} }
          }
        }
      } else {
        errors.push('navigator.mediaDevices.getUserMedia unavailable');
        log('WARN', 'mic', errors[0]);
      }

      // Native AudioRecord fallback: HarmonyOS / 卓易通 WebView often cannot start audio capture.
      try {
        if (!window.tinyasrAndroid || typeof tinyasrAndroid.startNativeMic !== 'function') throw new Error('native bridge missing');
        window.__tinyasrNativeMicSink = onChunk;
        var r = String(tinyasrAndroid.startNativeMic());
        log('INFO', 'mic', 'native startNativeMic -> ' + r);
        if (r.indexOf('OK') !== 0) throw new Error(r);
        try { if (window.tinyasrAndroid && tinyasrAndroid.setRecordingActive) tinyasrAndroid.setRecordingActive(true); } catch (e) {}
        // Keep the small surface the page's generic code touches on the zero-sound path
        // (stream.getAudioTracks(), ctx.sampleRate, ctx.close()) without a real MediaStream.
        return {
          native: true,
          stream: { native: true, getAudioTracks: function () { return []; }, getTracks: function () { return []; } },
          ctx: { sampleRate: 16000, state: 'running', close: function () {} },
          info: r
        };
      } catch (e3) {
        window.__tinyasrNativeMicSink = null;
        var nativeErr = (e3 && e3.message) || String(e3);
        log('ERROR', 'mic', 'native microphone fallback failed: ' + nativeErr);
        throw new Error('WebView 录音失败（' + errors.join('；') + '）；原生录音失败（' + nativeErr + '）。请点右上角“诊断”查看/导出日志');
      }
    };

    window.closeMic = function (m) {
      try {
        if ((m && m.native) || (m && m.stream && m.stream.native)) {
          window.__tinyasrNativeMicSink = null;
          try {
            if (window.tinyasrAndroid && tinyasrAndroid.stopNativeMic) {
              var r = String(tinyasrAndroid.stopNativeMic());
              log('INFO', 'mic', 'native stopNativeMic -> ' + r);
            }
          } catch (e) { log('WARN', 'mic', 'stopNativeMic: ' + e); }
          try { if (window.tinyasrAndroid && tinyasrAndroid.setRecordingActive) tinyasrAndroid.setRecordingActive(false); } catch (e) {}
          return;
        }
      } catch (e) {}
      var res = origCloseMic(m);
      try { if (window.tinyasrAndroid && tinyasrAndroid.setRecordingActive) tinyasrAndroid.setRecordingActive(false); } catch (e) {}
      return res;
    };
    log('INFO', 'mic', 'native microphone fallback wrapper installed');
  } else {
    log('WARN', 'mic', 'openMic not found; native microphone fallback not installed');
  }

  // ---- v1.4.0: expose the current recording as a WAV file to the native recording library ----
  // The page already builds a WAV Blob for playback; native pulls it in chunks (base64) to avoid
  // transferring a multi-megabyte string through one evaluateJavascript call.
  window.__tinyasrWav = null;      // Uint8Array once prepared
  window.__tinyasrWavState = "idle";

  window.__tinyasrRecordingMeta = function () {
    try {
      var n = 0;
      if (typeof recAudio !== "undefined" && recAudio.length) {
        for (var i = 0; i < recAudio.length; i++) n += recAudio[i].length;
      }
      var lang = "";
      try {
        lang = (typeof recording !== "undefined" && recording && recording.rec && recording.rec.lang)
          ? recording.rec.lang : (typeof lastLang === "function" ? lastLang() : "");
      } catch (e) {}
      return JSON.stringify({ samples: n, seconds: Math.round(n / 16000), lang: lang || "" });
    } catch (e) { return JSON.stringify({ samples: 0, seconds: 0, lang: "" }); }
  };

  window.__tinyasrStartWavPrep = function () {
    window.__tinyasrWav = null;
    window.__tinyasrWavState = "idle";
    try {
      if (typeof recAudio === "undefined" || !recAudio.length) return "empty";
      if (typeof wav !== "function") return "unsupported";
      window.__tinyasrWavState = "preparing";
      wav(recAudio).arrayBuffer().then(function (buf) {
        window.__tinyasrWav = new Uint8Array(buf);
        window.__tinyasrWavState = "ready";
        log("INFO", "rec", "wav prepared: " + window.__tinyasrWav.length + " bytes");
      }).catch(function (e) {
        window.__tinyasrWavState = "error";
        log("ERROR", "rec", "wav prep failed: " + e);
      });
      return "preparing";
    } catch (e) {
      window.__tinyasrWavState = "error";
      log("ERROR", "rec", "wav prep exception: " + e);
      return "error";
    }
  };

  window.__tinyasrWavStatus = function () {
    var size = window.__tinyasrWav ? window.__tinyasrWav.length : 0;
    return JSON.stringify({ state: window.__tinyasrWavState, size: size });
  };

  window.__tinyasrWavChunk = function (offset, length) {
    try {
      if (!window.__tinyasrWav) return "";
      var end = Math.min(window.__tinyasrWav.length, offset + length);
      if (offset < 0 || offset >= end) return "";
      var slice = window.__tinyasrWav.subarray(offset, end);
      var s = "", CH = 0x8000;
      for (var i = 0; i < slice.length; i += CH) {
        s += String.fromCharCode.apply(null, slice.subarray(i, Math.min(slice.length, i + CH)));
      }
      return btoa(s);
    } catch (e) {
      log("ERROR", "rec", "wav chunk failed: " + e);
      return "";
    }
  };

  window.__tinyasrClearWav = function () {
    window.__tinyasrWav = null;
    window.__tinyasrWavState = "idle";
    return "ok";
  };

  // ---- v1.4.1: timeline result view (sentence segments with start/end, click to replay) ----
  (function () {
    function tlPad(n) { return (n < 10 ? "0" : "") + n; }
    function tlClock(sec) {
      if (!isFinite(sec) || sec < 0) sec = 0;
      var total = Math.floor(sec + 1e-6);
      var h = Math.floor(total / 3600), m = Math.floor((total % 3600) / 60), s = total % 60;
      return h > 0 ? (h + ":" + tlPad(m) + ":" + tlPad(s)) : (tlPad(m) + ":" + tlPad(s));
    }
    function tlEndClock(a, b) {
      var s = tlClock(b);
      if (b > a && s === tlClock(a)) s = tlClock(Math.ceil(b));
      return s;
    }
    function tlText(w) { return w && w.text != null ? String(w.text) : ""; }
    function tlIsBreak(w) { var t = tlText(w); return t === "\n" || t === "\n\n"; }
    function tlSentenceEnd(t) { return /[.?!。！？…]["'”’）)\]]*\s*$/.test(t); }
    function tlSegments(ws) {
      var out = [], cur = null;
      function flush() {
        if (!cur) return;
        var text = joinWords(cur.words).replace(/\s+/g, " ").trim();
        if (text) out.push({ start: cur.start, end: cur.end, text: text, words: cur.words });
        cur = null;
      }
      for (var i = 0; i < ws.length; i++) {
        var w = ws[i];
        if (!w) continue;
        if (tlIsBreak(w)) { flush(); continue; }
        var st = +w.start; if (!isFinite(st) || st < 0) st = 0;
        var en = +w.end; if (!isFinite(en) || en < st) en = st;
        if (cur) {
          var gap = st - cur.end;
          var dur = en - cur.start;
          var len = joinWords(cur.words).length;
          if (gap >= 0.9 || dur >= 14 || len >= 120) flush();
        }
        if (!cur) cur = { start: st, end: en, words: [] };
        cur.words.push(w);
        if (en > cur.end) cur.end = en;
        if (tlSentenceEnd(tlText(w))) flush();
      }
      flush();
      return out;
    }
    function tlWordsHtml(ws, pi, clickable) {
      var s = "";
      for (var i = 0; i < ws.length; i++) {
        var w = ws[i]; if (!w) continue;
        var t = tlText(w);
        if (t === "\n" || t === "\n\n") { s += " "; continue; }
        if (i && !w.join) s += " ";
        if (clickable) {
          var st = (+w.start || 0);
          s += '<span class="w click" data-t="' + st.toFixed(2) + '" data-p="' + pi + '">' + esc(t) + '</span>';
        } else {
          s += '<span class="w">' + esc(t) + '</span>';
        }
      }
      return s;
    }
    function tlSegHtml(seg, pi, clickable) {
      var tAttr = 'data-t="' + seg.start.toFixed(2) + '" data-p="' + pi + '"';
      var ts = clickable
        ? '<button type="button" class="tl-ts w click" ' + tAttr + ' aria-label="从 ' + tlClock(seg.start) + ' 播放">'
        : '<div class="tl-ts">';
      return '<div class="tl-seg" data-p="' + pi + '" data-s="' + seg.start.toFixed(2) + '" data-e="' + seg.end.toFixed(2) + '">'
        + ts + '<span class="tl-start">' + tlClock(seg.start) + '</span><span class="tl-end">→ ' + tlEndClock(seg.start, seg.end) + '</span>'
        + (clickable ? '</button>' : '</div>')
        + '<div class="tl-text">' + tlWordsHtml(seg.words, pi, clickable) + '</div></div>';
    }
    var tlLiveEl = document.createElement("div");
    tlLiveEl.className = "tl-live-wrap";
    var TL_EMPTY = '<span class="empty">转写文字会显示在这里。点击“开始录音”，或选择音频/视频文件。</span>';
    function tlBuildFrozen() {
      var html = "";
      for (var pi = 0; pi < paras.length; pi++) {
        var p = paras[pi]; if (!p || !p.length) continue;
        var segs = tlSegments(p); if (!segs.length) continue;
        var clickable = !!(typeof paraSrc !== "undefined" && paraSrc && paraSrc[pi]);
        var label = "片段 " + (pi + 1);
        html += '<section class="tl-para" data-p="' + pi + '"><div class="tl-head"><span class="tl-badge">' + label + '</span>'
          + '<span class="tl-range">' + tlClock(segs[0].start) + ' – ' + tlEndClock(segs[0].start, segs[segs.length - 1].end)
          + ' · ' + segs.length + ' 句</span></div>';
        for (var si = 0; si < segs.length; si++) html += tlSegHtml(segs[si], pi, clickable);
        html += '</section>';
      }
      return html;
    }
    function tlLiveHtml() {
      var open = (typeof openW !== "undefined" && openW) ? openW : [];
      var tail = (typeof tail !== "undefined" && tail) ? tail : [];
      var all = open.concat(tail), text = "";
      for (var i = 0; i < all.length; i++) {
        var w = all[i]; if (!w) continue;
        var t = tlText(w);
        if (t === "\n" || t === "\n\n") { text += " "; continue; }
        if (i && !w.join) text += " ";
        text += t;
      }
      text = text.replace(/\s+/g, " ").trim();
      if (!text) return "";
      return '<div class="tl-seg tl-live"><div class="tl-ts"><span class="tl-start">识别中</span></div><div class="tl-text">'
        + esc(text) + '<span class="tl-caret">▍</span></div></div>';
    }
    window.renderFrozen = function () {
      try { frozen = paras.flat(); } catch (e) {}
      try { frozenEl.innerHTML = tlBuildFrozen(); } catch (e) { log("WARN", "timeline", "renderFrozen: " + e); }
    };
    window.show = function () {
      try {
        var out = $("out");
        if (!out) return;
        var hasFrozen = false;
        for (var i = 0; i < paras.length; i++) if (paras[i] && paras[i].length) { hasFrozen = true; break; }
        var live = tlLiveHtml();
        if (!hasFrozen && !live) { out.innerHTML = TL_EMPTY; return; }
        if (!out.contains(frozenEl)) { out.innerHTML = ""; out.appendChild(frozenEl); out.appendChild(tlLiveEl); }
        tlLiveEl.innerHTML = live;
        if (follow) out.scrollTop = out.scrollHeight;
      } catch (e) { log("WARN", "timeline", "show: " + e); }
    };
    try {
      var tlPlayer = $("player");
      if (tlPlayer) tlPlayer.addEventListener("timeupdate", function () {
        try {
          var t = tlPlayer.currentTime || 0, p = tlPlayer.dataset.p;
          var segs = document.querySelectorAll("#out .tl-seg[data-p]"), active = null;
          for (var i = 0; i < segs.length; i++) {
            var el = segs[i];
            if (el.dataset.p !== p) { el.classList.remove("active"); continue; }
            var s = +el.dataset.s, e = +el.dataset.e;
            if (t >= s && t < e + 0.3) active = el;
          }
          for (var j = 0; j < segs.length; j++) {
            if (segs[j] === active) segs[j].classList.add("active"); else segs[j].classList.remove("active");
          }
          // v1.4.2: keep the sentence being played inside the result scroll area (also after resizes or manual scrolls)
          if (active) {
            try {
              var out = $("out");
              var or = out.getBoundingClientRect(), ar = active.getBoundingClientRect();
              if (or.height > 0 && (ar.top < or.top + 6 || ar.bottom > or.bottom - 6)) {
                out.scrollTop += (ar.top - or.top) - 10;
              }
            } catch (e) {}
          }
        } catch (e) {}
      });
    } catch (e) {}
    function tlData() {
      var parasOut = [], total = 0;
      for (var pi = 0; pi < paras.length; pi++) {
        var p = paras[pi]; if (!p || !p.length) continue;
        var segs = tlSegments(p), items = [];
        for (var si = 0; si < segs.length; si++) {
          items.push({ startMs: Math.round(segs[si].start * 1000), endMs: Math.round(segs[si].end * 1000), text: segs[si].text });
        }
        if (!items.length) continue;
        total += items.length;
        parasOut.push({ index: parasOut.length, startMs: items[0].startMs, endMs: items[items.length - 1].endMs, segments: items });
      }
      return { paragraphs: parasOut, segmentCount: total };
    }
    window.__tinyasrTimelineData = function () { try { return tlData(); } catch (e) { return { paragraphs: [], segmentCount: 0 }; } };
    window.__tinyasrGetTimelineEncoded = function () {
      try { return encodeURIComponent(JSON.stringify(tlData())); } catch (e) { return ""; }
    };
    window.__tinyasrRecordingTimelineEncoded = function () {
      try {
        if (typeof recAudio === "undefined" || !recAudio || !recAudio.length) return encodeURIComponent("[]");
        var list = [];
        for (var pi = paras.length - 1; pi >= 0; pi--) {
          if (paras[pi] && paras[pi].length) { list = tlSegments(paras[pi]); break; }
        }
        var items = [];
        for (var i = 0; i < list.length; i++) items.push({ startMs: Math.round(list[i].start * 1000), endMs: Math.round(list[i].end * 1000), text: list[i].text });
        return encodeURIComponent(JSON.stringify(items));
      } catch (e) { return encodeURIComponent("[]"); }
    };
  })();

  // ---- v1.5.0: last file-transcription result (state/text/timeline) for re-transcription ----
  window.__tinyasrLastTranscription = null;
  window.__tinyasrGetLastTranscriptionEncoded = function () {
    try { return encodeURIComponent(JSON.stringify(window.__tinyasrLastTranscription || { state: "idle" })); } catch (e) { return ""; }
  };

  // ---- v1.5.1: recognition context (hotwords / terms) from native settings ----
  window.__tinyasrContextOverride = null;
  window.__tinyasrSetContext = function (ctx) { window.__tinyasrContextOverride = ctx || null; return true; };
  window.__tinyasrGetContext = function () {
    try {
      if (window.__tinyasrContextOverride) return window.__tinyasrContextOverride;
      if (window.tinyasrAndroid && typeof tinyasrAndroid.getRecognitionContext === "function") {
        var raw = tinyasrAndroid.getRecognitionContext();
        if (raw) {
          var o = JSON.parse(raw);
          if (o && typeof o === "object") return o;
        }
      }
    } catch (e) {}
    return { title: "", description: "", caption: "", score: 0 };
  };

  // Called by the native shell when the app leaves the foreground: stop recording safely and reset the UI.
  window.__tinyasrNativeStopRecording = function (msg) {
    try {
      var was = (typeof recording !== "undefined" && recording) ? recording : null;
      if (was) {
        recording = null;
        try { closeMic(was); } catch (e) { log('WARN', 'mic', 'stopRecording closeMic: ' + e); }
        if (was.rec) was.rec.done = true;
        try { if (typeof worker !== "undefined" && worker) worker.postMessage({ type: "stop" }); } catch (e) {}
        try { $("mic").textContent = "● 开始录音"; $("mic").classList.remove("on"); } catch (e) {}
        try { if (typeof busy === "function") busy(false); } catch (e) {}
        try { $("save").hidden = true; } catch (e) {}
        try { var pl = $("player"); if (pl) pl.pause(); } catch (e) {}
        try { if (typeof status === "function") status(msg || "已停止。"); } catch (e) {}
        log('INFO', 'mic', 'native foreground-loss stop: ' + (msg || ''));
      }
    } catch (e) { log('WARN', 'mic', 'native stop recording: ' + e); }
    try { if (window.tinyasrAndroid && tinyasrAndroid.setRecordingActive) tinyasrAndroid.setRecordingActive(false); } catch (e) {}
  };

  // ---- v1.2 UI enhancements: recording state strip (timer + input level) and result card header ----
  try {
    var mainEl = document.querySelector("main");
    var barEl = document.querySelector(".bar");
    if (mainEl && barEl) {
      var recEl = document.createElement("div");
      recEl.id = "recState";
      recEl.innerHTML = '<span class="dot"></span><span id="recTime">未录音</span><span id="recLevel"><i></i></span>';
      mainEl.insertBefore(recEl, barEl);
    }
    var outEl = document.getElementById("out");
    if (outEl && outEl.parentNode) {
      var infoEl = document.createElement("div");
      infoEl.id = "resultInfo";
      infoEl.innerHTML = '<b>转写结果</b><span class="tl-hint">时间轴 · 点击时间回放</span><span id="charCount">0 字</span>';
      outEl.parentNode.insertBefore(infoEl, outEl);
    }
    // Count characters from the finalized transcript (falls back to the visible text while transcribing).
    var updateCharCount = function () {
      var cc = document.getElementById("charCount");
      if (!cc) return;
      var n = 0;
      try {
        n = (typeof window.__tinyasrGetPlainText === "function") ? window.__tinyasrGetPlainText().length : 0;
      } catch (e) { n = 0; }
      if (!n) {
        try {
          var o = document.getElementById("out");
          if (o && !o.querySelector(".empty")) n = (o.innerText || o.textContent || "").trim().length;
        } catch (e) {}
      }
      cc.textContent = n + " 字";
    };
    window.__tinyasrUpdateCharCount = updateCharCount;
    try {
      var outNode = document.getElementById("out");
      if (outNode && window.MutationObserver) {
        new MutationObserver(updateCharCount).observe(outNode, { childList: true, subtree: true, characterData: true });
      }
    } catch (e) {}
    var recStartedAt = 0, recWasActive = false;
    setInterval(function () {
      try {
        var stateEl = document.getElementById("recState");
        var timeEl = document.getElementById("recTime");
        var levelEl = document.getElementById("recLevel");
        if (!stateEl || !timeEl || !levelEl) return;
        var active = false;
        try { active = (typeof recording !== "undefined" && !!recording); } catch (e) {}
        if (active) {
          if (!recWasActive || !recStartedAt) recStartedAt = Date.now();
          stateEl.classList.add("on");
          var secs = Math.floor((Date.now() - recStartedAt) / 1000);
          var mm = String(Math.floor(secs / 60)).padStart(2, "0");
          var ss = String(secs % 60).padStart(2, "0");
          timeEl.textContent = "录音中 " + mm + ":" + ss;
          var peak = 0;
          try {
            if (typeof recAudio !== "undefined" && recAudio.length) {
              var last = recAudio[recAudio.length - 1];
              for (var li = 0; li < last.length; li += 4) { var v = Math.abs(last[li]); if (v > peak) peak = v; }
            }
          } catch (e) {}
          var pct = Math.max(2, Math.min(100, Math.round(peak * 260)));
          if (levelEl.firstChild) levelEl.firstChild.style.width = pct + "%";
        } else {
          stateEl.classList.remove("on");
          timeEl.textContent = "未录音";
          if (levelEl.firstChild) levelEl.firstChild.style.width = "0%";
          recStartedAt = 0;
        }
        recWasActive = active;
        updateCharCount();
      } catch (e) {}
    }, 250);
    log('INFO', 'page', 'v1.2 ui enhancements installed');
  } catch (e) { log('WARN', 'page', 'ui enhancement failed: ' + e); }

  // ---- v1.6.2: engine failure recovery + diagnostics snapshot ----
  var ENGINE = {
    booted: false,
    dead: false,
    recovering: false,
    recoveringPromise: null,
    recoveries: 0,
    lastError: "",
    lastErrorAt: "",
    lastWorker: null,
    errors: []
  };
  function engineDiagNow() { try { return new Date().toISOString(); } catch (e) { return ""; } }
  function engineAudioSamples() {
    var n = 0;
    try { for (var i = 0; i < recAudio.length; i++) n += recAudio[i].length; } catch (e) {}
    return n;
  }
  function engineTranscriptChars() {
    try { return window.__tinyasrGetPlainText ? window.__tinyasrGetPlainText().length : 0; } catch (e) { return 0; }
  }
  function engineIsRecording() {
    try { return !!(typeof recording !== "undefined" && recording); } catch (e) { return false; }
  }
  function engineRememberError(text, wasRecording, workerDiag) {
    var rec = { at: engineDiagNow(), wasRecording: !!wasRecording, wasFile: false, text: String(text || "").slice(0, 4000) };
    try { rec.wasFile = (typeof fileMode !== "undefined" && !!fileMode); } catch (e) {}
    if (workerDiag && typeof workerDiag === "object") rec.worker = workerDiag;
    ENGINE.lastError = String(text || "").slice(0, 4000);
    ENGINE.lastErrorAt = rec.at;
    ENGINE.lastWorker = (workerDiag && typeof workerDiag === "object") ? workerDiag : null;
    ENGINE.errors.push(rec);
    if (ENGINE.errors.length > 8) ENGINE.errors.shift();
  }
  function engineFinalizePartialText() {
    try {
      if ((openW.length || tail.length) && paras.length) {
        var p = paras[paras.length - 1];
        if (p) {
          for (var i = 0; i < openW.length; i++) p.push(openW[i]);
          for (var j = 0; j < tail.length; j++) p.push(tail[j]);
        }
      }
      openW = [];
      tail = [];
      if (typeof renderFrozen === "function") renderFrozen();
      if (typeof show === "function") show();
    } catch (e) { log("WARN", "engine", "finalize partial text: " + e); }
  }
  function engineAttachPlayback() {
    try {
      if (!recAudio.length) return;
      var pi = paras.length - 1;
      if (pi < 0 || !paras[pi] || !paras[pi].length) return;
      if (!paraSrc[pi]) paraSrc[pi] = URL.createObjectURL(wav(recAudio));
      var pl = $("player");
      pl.src = paraSrc[pi];
      pl.dataset.p = String(pi);
      pl.style.display = "block";
      pl.style.height = "54px";
      pl.style.background = "transparent";
    } catch (e) { log("WARN", "engine", "attach playback: " + e); }
  }
  window.__tinyasrEngineError = function (text, workerDiag) {
    var msg = String(text == null ? "unknown engine error" : text);
    if (ENGINE.recovering) {
      log("WARN", "engine", "engine failed while recovering; retrying: " + msg.slice(0, 300));
      ENGINE.recovering = false;
      ENGINE.recoveringPromise = null;
      try { if (typeof worker !== "undefined" && worker) { worker.onmessage = null; worker.terminate(); } } catch (e) {}
      try { setTimeout(function () { window.__tinyasrRecoverEngine(); }, 800); } catch (e) {}
      return;
    }
    if (ENGINE.dead) {
      log("WARN", "engine", "duplicate engine error ignored: " + msg.slice(0, 300));
      return;
    }
    var wasRecording = engineIsRecording();
    var wasFile = false;
    try { wasFile = !!(typeof fileMode !== "undefined" && fileMode); } catch (e) {}
    ENGINE.dead = true;
    engineRememberError(msg, wasRecording, workerDiag);
    log("ERROR", "engine", "ENGINE FAILURE wasRecording=" + wasRecording + " wasFile=" + wasFile
      + " audioSamples=" + engineAudioSamples() + " transcriptChars=" + engineTranscriptChars()
      + (workerDiag ? " worker=" + JSON.stringify(workerDiag) : "") + "\n" + msg.slice(0, 3500));
    try { if (window.tinyasrAndroid && tinyasrAndroid.onEngineError) tinyasrAndroid.onEngineError(msg.slice(0, 4000), wasRecording); } catch (e) {}
    if (wasRecording) {
      var r = recording;
      recording = null;
      try { if (r && r.rec) r.rec.done = true; } catch (e) {}
      try { if (r) closeMic(r); } catch (e) { log("WARN", "mic", "engine error closeMic: " + e); }
      engineFinalizePartialText();
      engineAttachPlayback();
      try { $("mic").textContent = "● 开始录音"; $("mic").classList.remove("on"); } catch (e) {}
      try { $("save").hidden = !recAudio.length; } catch (e) {}
      try { if (window.tinyasrAndroid && tinyasrAndroid.setRecordingActive) tinyasrAndroid.setRecordingActive(false); } catch (e) {}
      try { if (window.tinyasrAndroid && tinyasrAndroid.onRecordingStopped) tinyasrAndroid.onRecordingStopped(); } catch (e) {}
    } else {
      engineFinalizePartialText();
      try { if (window.tinyasrAndroid && tinyasrAndroid.setRecordingActive) tinyasrAndroid.setRecordingActive(false); } catch (e) {}
    }
    try {
      window.__tinyasrLastTranscription = {
        state: "error",
        lang: (wasFile && typeof theLang === "function") ? theLang() : "",
        text: (typeof window.__tinyasrGetPlainText === "function") ? window.__tinyasrGetPlainText() : "",
        timeline: (typeof window.__tinyasrTimelineData === "function") ? window.__tinyasrTimelineData() : null,
        error: msg
      };
    } catch (e) {}
    try { if (typeof worker !== "undefined" && worker) { worker.onmessage = null; worker.onerror = null; worker.terminate(); } } catch (e) {}
    try { ready = false; } catch (e) {}
    try { if (typeof busy === "function") busy(true); } catch (e) {}
    try {
      status(wasRecording ? "识别引擎出错，录音已停止，已保留已识别的文字。正在恢复引擎…" : "识别引擎出错，正在恢复引擎…");
    } catch (e) {}
    window.__tinyasrRecoverEngine();
  };
  window.__tinyasrSimulateEngineError = function (text) {
    window.__tinyasrEngineError(text || "simulated engine failure (RuntimeError: unreachable)", { kind: "simulated" });
  };
  window.__tinyasrRecoverEngine = function () {
    if (ENGINE.recoveringPromise) return ENGINE.recoveringPromise;
    ENGINE.recovering = true;
    ENGINE.dead = true;
    try { for (var k in loaded) delete loaded[k]; } catch (e) {}
    try { for (var k2 in loading) delete loading[k2]; } catch (e) {}
    var attempt = 0;
    function start() {
      attempt++;
      return Promise.all([
        pick("tinyasr"),
        fetchModelFile(BASE + "silero_vad.onnx").then(function (r) { return r.arrayBuffer(); }).then(gunzip),
        fetchModelFile(BASE + "tinypar.tpar").then(function (r) { return r.arrayBuffer(); }).then(gunzip).catch(function () { return null; }),
        threads > 1 ? pick("tinyasr-mt").catch(function () { return null; }) : null
      ]).then(function (a) {
        var wasm = a[0], vad = a[1], para = a[2], mt = a[3];
        var w = engineWorker("worker-src");
        worker = w;
        w.onmessage = window.__tinyasrOnWorker;
        w.postMessage({ type: "init", wasm: wasm, vad: vad, para: para, mt: mt, threads: threads, helper: $("helper-src").textContent },
          [wasm, vad].concat(para ? [para] : []).concat(mt ? [mt] : []));
        ENGINE.recoveries++;
        log("INFO", "engine", "recovery worker created; attempt=" + attempt + ", recoveries=" + ENGINE.recoveries);
      }).catch(function (err) {
        log("ERROR", "engine", "recovery attempt " + attempt + " failed: " + (err && err.message || err));
        if (attempt < 3) return new Promise(function (resolve) { setTimeout(resolve, 1500); }).then(start);
        ENGINE.recovering = false;
        ENGINE.recoveringPromise = null;
        try { status("引擎恢复失败，请重新打开应用。可在“菜单 → 诊断日志 → 下载诊断”导出诊断包。"); } catch (e) {}
      });
    }
    ENGINE.recoveringPromise = start();
    return ENGINE.recoveringPromise;
  };
  var origTinyasrOnWorker = window.onWorker;
  window.__tinyasrOnWorker = function (ev) {
    var m = (ev && ev.data) || {};
    if (typeof origTinyasrOnWorker === "function") origTinyasrOnWorker(ev);
    if (m.type === "ready") {
      var wasRecovering = ENGINE.recovering;
      ENGINE.booted = true;
      ENGINE.dead = false;
      ENGINE.recovering = false;
      ENGINE.recoveringPromise = null;
      if (wasRecovering) {
        log("INFO", "engine", "engine ready after recovery; recoveries=" + ENGINE.recoveries);
        try { status("识别引擎已恢复，已保留已识别的文字。请重新开始录音或选择文件。"); } catch (e) {}
      }
    } else if (m.type === "loaded") {
      try {
        window.__tinyasrDiagEvent("phase", { phase: "model_loaded", file: String(m.file || ""), ms: Math.round(Number(m.ms) || 0) });
      } catch (e) {}
    } else if (m.type === "events") {
      try {
        var live = (typeof recording !== "undefined" && recording) ? recording : null;
        var rec = live && live.rec;
        if (rec && !rec._firstTextAt) {
          var evs = m.ev || [], hasText = false;
          for (var di = 0; di < evs.length; di++) {
            var de = evs[di] || {};
            if ((de.words && de.words.length) || (de.open && de.open.length) || (de.tail && de.tail.length)) { hasText = true; break; }
          }
          if (hasText) {
            rec._firstTextAt = Date.now();
            var startedAt = (typeof live.startedAt === "number") ? live.startedAt : rec._firstTextAt;
            window.__tinyasrDiagEvent("phase", { phase: "first_text", ms: Math.max(0, rec._firstTextAt - startedAt), lang: String(rec.lang || ""), model: String(rec.file || "") });
          }
        }
      } catch (e) {}
    }
  };
  (function () {
    if (typeof window.engineWorker !== "function") return;
    var orig = window.engineWorker;
    window.engineWorker = function (id) {
      var w = orig(id);
      if (id === "worker-src") {
        w.addEventListener("error", function (ev) {
          try { ev.preventDefault(); } catch (e) {}
          log("ERROR", "worker", "uncaught worker error: " + (ev.message || ev.error || "unknown"));
          window.__tinyasrEngineError("Worker uncaught error: " + (ev.message || String(ev.error || "unknown")), { kind: "worker.onerror" });
        });
        w.addEventListener("messageerror", function () {
          window.__tinyasrEngineError("Worker messageerror", { kind: "worker.onmessageerror" });
        });
      } else if (id === "lid-src") {
        w.addEventListener("error", function (ev) {
          try { ev.preventDefault(); } catch (e) {}
          log("WARN", "tinylid", "language detector worker error: " + (ev.message || ev.error || "unknown"));
          try { lid = null; } catch (e) {}
        });
      }
      return w;
    };
  })();
  window.__tinyasrDiagnosticSnapshot = function () {
    var out = { schema: 1, generatedAt: engineDiagNow() };
    try {
      var autoMode = false, selected = "";
      try { autoMode = auto(); selected = $("model") ? $("model").value : ""; } catch (e) {}
      var curLang = "";
      try { curLang = theLang(); } catch (e) {}
      var tl = null, chars = 0;
      try { chars = window.__tinyasrGetPlainText ? window.__tinyasrGetPlainText().length : 0; } catch (e) {}
      try { tl = window.__tinyasrTimelineData ? window.__tinyasrTimelineData() : null; } catch (e) {}
      var lastT = null;
      try {
        var lt = window.__tinyasrLastTranscription;
        if (lt) lastT = { state: lt.state, lang: lt.lang || "", chars: (lt.text || "").length, error: String(lt.error || "").slice(0, 4000) };
      } catch (e) {}
      var recActive = engineIsRecording();
      var audioSamples = engineAudioSamples();
      out.page = {
        path: String(location.pathname || ""),
        ready: (typeof ready !== "undefined" && !!ready),
        engineBooted: !!ENGINE.booted,
        engineDead: !!ENGINE.dead,
        engineRecovering: !!ENGINE.recovering,
        workerPresent: !!(typeof worker !== "undefined" && worker),
        recoveryCount: ENGINE.recoveries,
        fileMode: (typeof fileMode !== "undefined" && !!fileMode)
      };
      out.model = { selectedIndex: selected, autoDetect: !!autoMode, currentLang: curLang || "" };
      out.recording = {
        active: recActive,
        seconds: (recActive && recStartedAt) ? Math.round((Date.now() - recStartedAt) / 1000) : 0,
        audioSeconds: Math.round(audioSamples / 16000),
        audioSamples: audioSamples,
        audioChunks: (typeof recAudio !== "undefined") ? recAudio.length : 0
      };
      out.transcript = { chars: chars, timelineSegments: tl && tl.segmentCount || 0, paragraphs: tl && tl.paragraphs ? tl.paragraphs.length : 0 };
      out.engine = { lastError: ENGINE.lastError, lastErrorAt: ENGINE.lastErrorAt, lastWorker: ENGINE.lastWorker, recentErrors: ENGINE.errors };
      out.lastTranscription = lastT;
      try {
        if (performance && performance.memory) out.jsHeap = { used: performance.memory.usedJSHeapSize, total: performance.memory.totalJSHeapSize };
      } catch (e) {}
      out.ua = String(navigator.userAgent || "").slice(0, 300);
    } catch (e) {
      out.error = String((e && e.message) || e);
    }
    return JSON.stringify(out, null, 2);
  };
  window.__tinyasrGetDiagnosticEncoded = function () {
    try { return encodeURIComponent(window.__tinyasrDiagnosticSnapshot()); } catch (e) { return encodeURIComponent("{}"); }
  };

  // ---- v1.2: import an audio/video file shared from another app (native copies it to /shared/import) ----
  window.__tinyasrImportSharedFile = function (url, name, mime) {
    log('INFO', 'share', 'import requested: ' + name + ' (' + mime + ')');
    var tries = 0;
    var timer = setInterval(function () {
      tries++;
      var ok = false;
      try { ok = (typeof ready !== "undefined" && ready && typeof transcribeFile === "function"); } catch (e) {}
      if (!ok) {
        if (tries > 400) { clearInterval(timer); log('WARN', 'share', 'page not ready for shared file after 120s'); }
        return;
      }
      clearInterval(timer);
      fetch(url, { cache: "no-store" }).then(function (r) {
        if (!r.ok) throw new Error("HTTP " + r.status);
        return r.blob();
      }).then(function (blob) {
        var f = new File([blob], name || "shared_audio", { type: mime || blob.type || "application/octet-stream" });
        log('INFO', 'share', 'importing shared file: ' + f.name + ' (' + f.size + ' bytes)');
        try { if (typeof status === "function") status('正在导入分享的文件…'); } catch (e) {}
        transcribeFile(f);
      }).catch(function (e) {
        log('ERROR', 'share', 'import failed: ' + e);
        try { window.__tinyasrLastTranscription = { state: "error", lang: "", text: "", timeline: null, error: String(e && e.message || e) }; } catch (x) {}
        try { if (typeof status === "function") status('导入分享文件失败：' + e.message); } catch (x) {}
      });
    }, 300);
  };

  // ---- v1.8.7: page-level multi-turn transcript history (local only, off by default) ----
  (function () {
    var KEY = "tinyasr.pageHistory.v1";
    var MAX_ITEMS = 5;
    var MAX_TEXT = 200000;
    var MAX_SEGMENTS = 1000;
    var items = [];
    var enabled = false;
    var panel = null, countEl = null, emptyEl = null, listEl = null;

    function hlog(msg) { try { log("INFO", "history", msg); } catch (e) {} }
    function hReadEnabled() {
      try {
        if (window.tinyasrAndroid && typeof tinyasrAndroid.isPageHistoryEnabled === "function") {
          return !!tinyasrAndroid.isPageHistoryEnabled();
        }
      } catch (e) {}
      return false;
    }
    function hCleanTimeline(t) {
      var out = { paragraphs: [], segmentCount: 0 };
      try {
        var ps = (t && t.paragraphs) || [], total = 0;
        for (var pi = 0; pi < ps.length && total < MAX_SEGMENTS; pi++) {
          var p = ps[pi] || {}, src = p.segments || [], segs = [];
          for (var si = 0; si < src.length && total < MAX_SEGMENTS; si++) {
            var s = src[si] || {}, tx = String(s.text == null ? "" : s.text).slice(0, MAX_TEXT);
            if (!tx.trim()) continue;
            var a = Number(s.startMs), b = Number(s.endMs);
            if (!isFinite(a) || a < 0) a = 0;
            if (!isFinite(b) || b < a) b = a;
            segs.push({ startMs: Math.round(a), endMs: Math.round(b), text: tx });
            total++;
          }
          if (segs.length) out.paragraphs.push({
            index: out.paragraphs.length,
            startMs: segs[0].startMs,
            endMs: segs[segs.length - 1].endMs,
            segments: segs
          });
        }
        out.segmentCount = total;
      } catch (e) {}
      return out;
    }
    function hLoad() {
      var out = [];
      try {
        var raw = localStorage.getItem(KEY);
        if (!raw) return out;
        var data = JSON.parse(raw);
        if (!Array.isArray(data)) return out;
        for (var i = 0; i < data.length && out.length < MAX_ITEMS; i++) {
          var r = data[i] || {};
          if (typeof r.text !== "string" || !r.text.trim()) continue;
          var t = r.timeline;
          if (!t || typeof t !== "object" || !Array.isArray(t.paragraphs)) t = { paragraphs: [], segmentCount: 0 };
          out.push({
            time: isFinite(Number(r.time)) ? Number(r.time) : 0,
            lang: typeof r.lang === "string" ? r.lang : "",
            text: r.text.length > MAX_TEXT ? r.text.slice(0, MAX_TEXT) : r.text,
            timeline: hCleanTimeline(t)
          });
        }
      } catch (e) { hlog("load failed: " + e); return []; }
      return out;
    }
    function hPersist() {
      try { localStorage.setItem(KEY, JSON.stringify(items)); return true; }
      catch (e) { hlog("save failed: " + e); return false; }
    }
    function hNowTimeline() {
      try {
        if (window.__tinyasrTimelineData) return hCleanTimeline(window.__tinyasrTimelineData());
      } catch (e) {}
      return { paragraphs: [], segmentCount: 0 };
    }
    function hCurrentLang(source) {
      try {
        if (source === "file" && window.__tinyasrLastTranscription && window.__tinyasrLastTranscription.lang) {
          return String(window.__tinyasrLastTranscription.lang);
        }
      } catch (e) {}
      try { if (typeof theLang === "function") { var l = theLang(); if (l) return String(l); } } catch (e) {}
      try { if (typeof lastLang === "function") { var l2 = lastLang(); if (l2) return String(l2); } } catch (e) {}
      try { var v = $("lang").value; if (v) return String(v); } catch (e) {}
      return "";
    }
    function hStore(text, lang, source) {
      if (!enabled) return false;
      if (typeof text !== "string" || !text.trim()) return false;
      var entry = {
        time: Date.now(),
        lang: lang || "",
        text: text.slice(0, MAX_TEXT),
        timeline: hNowTimeline()
      };
      items.unshift(entry);
      if (items.length > MAX_ITEMS) items = items.slice(0, MAX_ITEMS);
      if (!hPersist()) {
        try { items.shift(); } catch (e) {}
        render();
        return false;
      }
      hlog("saved " + source + " chars=" + entry.text.length + " timeline=" + entry.timeline.segmentCount);
      render();
      return true;
    }
    function hSave(source) {
      if (!enabled) return false;
      var text = "";
      try { text = window.__tinyasrGetPlainText ? window.__tinyasrGetPlainText() : ""; } catch (e) {}
      return hStore(text, hCurrentLang(source), source || "");
    }
    function hClear() {
      items = [];
      try { localStorage.removeItem(KEY); } catch (e) {}
      render();
      hlog("cleared");
      return true;
    }
    function hSetEnabled(value) {
      enabled = !!value;
      render();
      hlog("enabled=" + enabled);
      return enabled;
    }
    function hTime(ms) {
      var d = new Date(Number(ms) || 0);
      if (!isFinite(d.getTime())) return "";
      function p(n) { return n < 10 ? "0" + n : String(n); }
      return d.getFullYear() + "-" + p(d.getMonth() + 1) + "-" + p(d.getDate()) + " " + p(d.getHours()) + ":" + p(d.getMinutes());
    }
    function hLangName(code) {
      if (!code) return "";
      try { if (typeof langName === "function") return langName(code); } catch (e) {}
      return code;
    }
    function hParas(rec) {
      if (rec && rec.timeline && rec.timeline.paragraphs && rec.timeline.paragraphs.length) {
        var out = [];
        for (var pi = 0; pi < rec.timeline.paragraphs.length; pi++) {
          var segs = (rec.timeline.paragraphs[pi] || {}).segments || [], words = [];
          for (var si = 0; si < segs.length; si++) {
            var s = segs[si] || {}, tx = String(s.text == null ? "" : s.text).trim();
            if (!tx) continue;
            var a = Number(s.startMs) || 0, b = Number(s.endMs) || 0;
            words.push({ text: tx, start: a / 1000, end: Math.max(a, b) / 1000 });
          }
          if (words.length) out.push(words);
        }
        if (out.length) return out;
      }
      var parts = (rec && rec.text ? rec.text : "").split(/\n\s*\n/), fallback = [];
      for (var i = 0; i < parts.length; i++) {
        if (parts[i].trim()) fallback.push([{ text: parts[i], start: 0, end: 0 }]);
      }
      return fallback;
    }
    function hFill(index) {
      var rec = items[index];
      if (!rec) return false;
      try { if (typeof recording !== "undefined" && recording) { hlog("fill refused while recording"); return false; } } catch (e) {}
      var rebuilt = hParas(rec);
      if (!rebuilt.length) return false;
      try {
        if (typeof clearText === "function") clearText();
        paras = rebuilt;
        openW = [];
        tail = [];
        paraSrc = rebuilt.map(function () { return null; });
        if (typeof renderFrozen === "function") renderFrozen();
        if (typeof show === "function") show();
        if (window.__tinyasrUpdateCharCount) window.__tinyasrUpdateCharCount();
        window.__tinyasrLastTranscription = { state: "done", lang: rec.lang || "", text: rec.text || "", timeline: rec.timeline || null, error: "" };
        hlog("filled index=" + index + " chars=" + (rec.text || "").length);
        return true;
      } catch (e) { hlog("fill failed: " + e); return false; }
    }
    function hCopy(index) {
      var rec = items[index];
      if (!rec) return false;
      try {
        if (window.tinyasrAndroid && typeof tinyasrAndroid.copyHistoryText === "function") {
          tinyasrAndroid.copyHistoryText(rec.text);
          return true;
        }
      } catch (e) {}
      try {
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(rec.text).catch(function () {});
          return true;
        }
      } catch (e) {}
      try {
        var ta = document.createElement("textarea");
        ta.value = rec.text;
        ta.style.position = "fixed";
        ta.style.left = "-9999px";
        document.body.appendChild(ta);
        ta.select();
        var ok = false;
        try { ok = document.execCommand("copy"); } catch (e) {}
        document.body.removeChild(ta);
        return ok;
      } catch (e) { hlog("copy failed: " + e); return false; }
    }
    function hButton(label, cls, handler) {
      var b = document.createElement("button");
      b.type = "button";
      b.className = "th-btn " + cls;
      b.textContent = label;
      b.addEventListener("click", handler);
      return b;
    }
    function render() {
      if (!panel || !listEl || !emptyEl || !countEl) return;
      var visible = enabled || items.length > 0;
      panel.hidden = !visible;
      if (!visible) {
        countEl.textContent = "";
        emptyEl.hidden = true;
        listEl.textContent = "";
        return;
      }
      countEl.textContent = items.length + " / " + MAX_ITEMS;
      emptyEl.hidden = items.length > 0;
      listEl.textContent = "";
      for (var i = 0; i < items.length; i++) {
        (function (idx) {
          var rec = items[idx];
          var row = document.createElement("div");
          row.className = "th-item";
          var meta = document.createElement("div");
          meta.className = "th-meta";
          meta.textContent = hTime(rec.time) + (rec.lang ? " · " + hLangName(rec.lang) : "");
          var tx = document.createElement("div");
          tx.className = "th-text";
          tx.textContent = rec.text;
          var acts = document.createElement("div");
          acts.className = "th-actions";
          acts.appendChild(hButton("复制", "th-copy", function () { hCopy(idx); }));
          acts.appendChild(hButton("填入当前结果", "th-fill", function () { hFill(idx); }));
          row.appendChild(meta);
          row.appendChild(tx);
          row.appendChild(acts);
          listEl.appendChild(row);
        })(i);
      }
    }
    function buildPanel() {
      try {
        var out = document.getElementById("out");
        if (!out || !out.parentNode) return;
        var sec = document.createElement("section");
        sec.id = "tinyasrHistory";
        sec.hidden = true;
        sec.setAttribute("aria-label", "转写历史（本机）");
        var head = document.createElement("div");
        head.className = "th-head";
        var title = document.createElement("span");
        title.className = "th-title";
        title.textContent = "转写历史（本机）";
        countEl = document.createElement("span");
        countEl.className = "th-count";
        head.appendChild(title);
        head.appendChild(countEl);
        emptyEl = document.createElement("div");
        emptyEl.className = "th-empty";
        emptyEl.textContent = "暂无历史";
        listEl = document.createElement("div");
        listEl.className = "th-list";
        sec.appendChild(head);
        sec.appendChild(emptyEl);
        sec.appendChild(listEl);
        out.parentNode.insertBefore(sec, out.nextSibling);
        panel = sec;
      } catch (e) { hlog("panel build failed: " + e); }
    }

    window.__tinyasrSetPageHistoryEnabled = hSetEnabled;
    window.__tinyasrIsPageHistoryEnabled = function () { return enabled; };
    window.__tinyasrRefreshPageHistory = function () { enabled = hReadEnabled(); items = hLoad(); render(); return enabled; };
    window.__tinyasrMaybeSaveHistory = hSave;
    window.__tinyasrGetPageHistory = function () { try { return JSON.stringify(items); } catch (e) { return "[]"; } };
    window.__tinyasrGetPageHistoryEncoded = function () { try { return encodeURIComponent(JSON.stringify(items)); } catch (e) { return ""; } };
    window.__tinyasrPageHistoryCount = function () { return items.length; };
    window.__tinyasrClearPageHistory = hClear;
    window.__tinyasrFillPageHistory = hFill;
    window.__tinyasrCopyPageHistory = hCopy;

    items = hLoad();
    enabled = hReadEnabled();
    buildPanel();
    render();
    hlog("init enabled=" + enabled + " items=" + items.length);
  })();
})();
</script>
</body>"""
    html = apply_hook(html, "native-helper", "</body>", helper)

    open(os.path.join(dst_web, "index.html"), "w", encoding="utf-8", newline="\n").write(html)
    open(os.path.join(dst_web, "index_en.html"), "w", encoding="utf-8", newline="\n").write(make_english_page(html))

    for name in ("tinyasr.wasm", "tinyasr-relaxed.wasm"):
        shutil.copyfile(os.path.join(src_web, name), os.path.join(dst_web, name))

    print("web assets prepared at", dst_web)
    for f in sorted(os.listdir(dst_web)):
        print("  %-24s %8d bytes" % (f, os.path.getsize(os.path.join(dst_web, f))))

if __name__ == "__main__":
    main()
