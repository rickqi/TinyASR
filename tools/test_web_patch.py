#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 TinyASR Android contributors
"""Contract tests for the generated Android web page (v1.4.3 release gate).

Two layers:
  1. Regenerate the patched page from the upstream source (if available) into a temp directory
     twice, verify the two generations are byte-identical, and compare with the checked-in
     app/src/main/assets/web/index.html (so a stale page or a changed patch is caught).
  2. Assert that every hook/HTML marker the native shell and the E2E tests rely on is present,
     and that known upstream English placeholders were replaced.

Exit code 0 and "PATCH_TEST_OK" on success; non-zero with "PATCH_TEST_FAILED" otherwise.
"""
import argparse
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT_DEFAULT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REQUIRED_MARKERS = [
    # CSP and localization
    '<meta http-equiv="Content-Security-Policy"',
    '<html lang="zh-CN">',
    '<title>TinyASR 离线语音转写</title>',
    '● 开始录音',
    '■ 停止',
    '转写文字会显示在这里',
    # embedded bridge / helpers
    'window.__tinyasrGetPlainText',
    'window.__tinyasrGetTextEncoded',
    'window.__tinyasrOnNativeMicChunk',
    'window.__tinyasrNativeStopRecording',
    'window.__tinyasrImportSharedFile',
    'window.__tinyasrRecordingMeta',
    'window.__tinyasrStartWavPrep',
    'window.__tinyasrWavStatus',
    'window.__tinyasrWavChunk',
    'window.__tinyasrClearWav',
    'window.__tinyasrTimelineData',
    'window.__tinyasrGetTimelineEncoded',
    'window.__tinyasrRecordingTimelineEncoded',
    'window.__tinyasrLastTranscription',
    'window.__tinyasrGetLastTranscriptionEncoded',
    'window.__tinyasrGetContext',
    'window.__tinyasrSetContext',
    'window.__tinyasrOnWorker',
    'window.__tinyasrEngineError',
    'window.__tinyasrRecoverEngine',
    'window.__tinyasrDiagnosticSnapshot',
    'window.__tinyasrGetDiagnosticEncoded',
    'window.__tinyasrSimulateEngineError',
    'window.__tinyasrEngineError(m.text, m.diag)',
    'worker.onmessage = (window.__tinyasrOnWorker || onWorker)',
    'tinyasrAndroid.onEngineError',
    'window.__tinyasrDiagEvent',
    'tinyasrAndroid.event',
    'startedAt: Date.now()',
    'rec._firstTextAt',
    'phase: "first_text"',
    'phase: "model_loaded"',
    # v1.6.5: detect-first auto mode on first use
    'const detectFirst = auto() && !saved;',
    'waiting: detectFirst',
    'if (!rec.waiting) worker.postMessage({ type: "audio", x }, [x.buffer]);',
    'if (rec.waiting && !rec.confirmed)',
    'const firstModel = !!rec.waiting;',
    'if (rec.switching || rec.done) return;',
    '__diag = { wasmMemoryBytes:',
    'tinyasr_file_set_context',
    'tinyasr_session_set_context',
    'await plain.text()',
    'tinyasrAndroid.onRecordingStopped',
    # timeline rendering + playback follow (v1.4.1 / v1.4.2)
    'window.renderFrozen = function',
    'window.show = function',
    'tlSegments',
    'tlLiveHtml',
    'also after resizes or manual scrolls',
    # DOM / CSS hooks
    'id="out"',
    'id="player"',
    'id="status"',
    'recEl.id = "recState"',
    'infoEl.id = "resultInfo"',
    'id="charCount"',
    'id="save" hidden style="display:none"',
    '#save { display: none !important; }',
    # v1.8.26 quiet voice workspace: top pills, radial recorder, overflow menu, result toolbar
    'topRow.id = "tinyasrTopRow"',
    'stage.id = "recStage"',
    'id="recRingFill"',
    'moreClear.id = "moreClear"',
    'copyBtn.id = "transcriptCopy"',
    'tinyasrAndroid.copyTranscriptFromPage',
    'copyBtn.classList.add("copied")',
    'window.showLid = function',
    # v1.8.31 experimental offline lvdou read-aloud
    'src="tts/engine.js"',
    'src="tts/kanti-client.js"',
    'src="tts/read-aloud.js"',
]
FORBIDDEN_MARKERS = [
    # untouched upstream English UI strings / dead download button label
    '<button id="mic" class="primary" disabled>● Record</button>',
    '>Transcribe a file…<',
    '<button id="save" hidden>Save audio</button>',
    'Auto-detect language',
    'Transcript appears here. Record, or drop an audio or video file on the page.',
    'navigator.serviceWorker.register("sw.js")',
    '>Clear</button>',
    '■ Stop',
    '● Record',
    'postMessage({ type: "error", text: String(err && err.stack || err) })',
    'const mi = auto() ? MODEL_OF[startLang] : +$("model").value;',
]
SHOULD_BE_ABSENT_EXACT = [
    'navigator.serviceWorker.register("sw.js")',
]
ENGLISH_MARKERS = [
    '<html lang="en">',
    '<title>TinyASR Offline Transcription</title>',
    'Auto-detect language',
    '● Start recording',
    '■ Stop',
    'The transcript will appear here.',
    'window.__tinyasrGetPlainText',
    'window.__tinyasrImportSharedFile',
    'window.__tinyasrGetContext',
    'tinyasr_session_set_context',
    'tinyasr_file_set_context',
    'await plain.text()',
    'Model download failed (',
    'Startup failed: ',
    'Recognition engine error',
    'window.__tinyasrDiagnosticSnapshot',
    'window.__tinyasrOnWorker',
    'window.__tinyasrRecoverEngine',
    'window.__tinyasrDiagEvent',
    'phase: "first_text"',
    'src="tts/engine.js"',
    'src="tts/kanti-client.js"',
    'src="tts/read-aloud.js"',
    'phase: "model_loaded"',
    'const firstModel = !!rec.waiting;',
    'if (rec.waiting && !rec.confirmed)',
]
CJK_RE = re.compile(r"[\u4e00-\u9fff]")
FMT_RE = re.compile(r"%(?:\d+\$)?[-+ #0,(]*\d*(?:\.\d+)?[a-zA-Z%]")


def java_cjk_literals(path):
    """Yield (raw_literal_start, decoded_value) for double-quoted Java literals containing CJK,
    skipping comments and char literals. Mirrors the wrapping done by the i18n migration."""
    src = open(path, encoding="utf-8").read()
    i, n = 0, len(src)
    out = []
    def decode(raw):
        def repl(m):
            e = m.group(1)
            mp = {"n": "\n", "t": "\t", "r": "\r", '"': '"', "'": "'", "\\": "\\"}
            if e in mp:
                return mp[e]
            if e.startswith("u"):
                return chr(int(e[1:], 16))
            return e
        return re.sub(r"\\(u[0-9a-fA-F]{4}|.)", repl, raw)
    while i < n:
        if src.startswith("//", i):
            j = src.find("\n", i)
            i = n if j < 0 else j + 1
            continue
        if src.startswith("/*", i):
            j = src.find("*/", i + 2)
            i = n if j < 0 else j + 2
            continue
        c = src[i]
        if c == '"':
            j = i + 1
            while j < n:
                if src[j] == "\\":
                    j += 2
                    continue
                if src[j] == '"':
                    break
                j += 1
            raw = src[i + 1:j]
            if CJK_RE.search(raw):
                out.append((i, decode(raw)))
            i = j + 1
            continue
        if c == "'":
            j = i + 1
            while j < n:
                if src[j] == "\\":
                    j += 2
                    continue
                if src[j] == "'":
                    break
                j += 1
            i = j + 1
            continue
        i += 1
    return src, out


def check_i18n(root, check):
    """v1.6.1: every Chinese UI literal is wrapped with UiText.t() and has an English entry."""
    java_dir = os.path.join(root, "app", "src", "main", "java", "com", "tinyasr", "mobile")
    mapping = json.load(open(os.path.join(root, "tools", "ui_i18n_en.json"), encoding="utf-8"))
    unwrapped, missing = [], []
    values = set()
    for fn in sorted(os.listdir(java_dir)):
        if not fn.endswith(".java") or fn == "UiText.java":
            continue
        src, lits = java_cjk_literals(os.path.join(java_dir, fn))
        for start, val in lits:
            values.add(val)
            if not src[:start].rstrip().endswith("t("):
                unwrapped.append(fn + ": " + val[:40])
            if val not in mapping or not str(mapping[val]).strip():
                missing.append(fn + ": " + val[:40])
    # Punctuation-only helper keys (e.g. "（", "。") are not Han literals; ignore them here.
    extra = sorted(k for k in (set(mapping) - values) if CJK_RE.search(k))
    bad_en = [k[:36] for k, v in mapping.items() if not str(v).strip() or CJK_RE.search(str(v))]
    ph_bad = []
    for k, v in mapping.items():
        if sorted(FMT_RE.findall(k)) != sorted(FMT_RE.findall(str(v))):
            ph_bad.append(k[:40])
    check("i18n: every Chinese Java literal is wrapped with UiText.t()", not unwrapped, "; ".join(unwrapped[:5]))
    check("i18n: English dictionary covers all Chinese Java literals (%d keys)" % len(mapping),
          not missing and not extra,
          ("missing=" + "; ".join(missing[:4]) if missing else "") + (" extra=" + "; ".join(extra[:4]) if extra else ""))
    check("i18n: English translations are non-empty and contain no CJK", not bad_en, "; ".join(bad_en[:6]))
    check("i18n: format placeholders preserved in translations", not ph_bad, "; ".join(ph_bad[:6]))
    return len(mapping), len(values)


def check_web_generator_contract(root, check):
    """v1.8.6/v1.8.19: named hooks, English mapping schema and exact occurrence counts are contract-checked."""
    path = os.path.join(root, "tools", "prepare_web_assets.py")
    spec = importlib.util.spec_from_file_location("tinyasr_web_assets_contract", path)
    if spec is None or spec.loader is None:
        check("web generator module loads for contract checks", False, "importlib spec unavailable")
        return
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    hooks = list(getattr(mod, "PATCH_HOOKS", ()))
    check("web patch hooks are unique (71 named hooks)",
          len(hooks) == 71 and len(set(hooks)) == 71,
          "count=%d unique=%d" % (len(hooks), len(set(hooks))))
    pairs = None
    try:
        pairs = mod.load_web_i18n_pairs()
        check("web i18n mapping schema valid (103 [zh,en] pairs)", len(pairs) == 103,
              "count=%d" % len(pairs))
    except SystemExit as e:
        check("web i18n mapping schema valid (103 [zh,en] pairs)", False, str(e)[:200])
    counts = None
    if pairs is not None:
        try:
            counts = mod.load_web_i18n_occurrence_counts()
            known = {old for old, _ in pairs}
            check("web i18n exact occurrence counts valid (8 multi-match; others exactly once)",
                  len(counts) == 8 and all(old in known for old in counts)
                  and all(isinstance(v, int) and not isinstance(v, bool) and v >= 2
                          for v in counts.values()),
                  "multi=%d" % len(counts))
        except SystemExit as e:
            check("web i18n exact occurrence counts valid (8 multi-match; others exactly once)",
                  False, str(e)[:200])
    if pairs is not None and counts is not None:
        try:
            page_path = os.path.join(root, "app", "src", "main", "assets", "web", "index.html")
            page = open(page_path, encoding="utf-8").read()
            try:
                mod.make_english_page(page + "\nTinyASR 离线语音转写")
                check("web i18n count guard rejects a duplicated source", False, "no SystemExit")
            except SystemExit as e:
                message = str(e)
                check("web i18n count guard rejects a duplicated source",
                      "expected 2 occurrence(s), found 3" in message, message[:160])
        except OSError as e:
            check("web i18n count guard rejects a duplicated source", False, str(e)[:200])


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run_generator(root, src_web, out_dir):
    gen = os.path.join(root, "tools", "prepare_web_assets.py")
    cmd = [sys.executable, gen, "--src", src_web, "--out", out_dir]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r


def node_check_scripts(html):
    node = shutil.which("node")
    if not node:
        return "node not found; script syntax check skipped", True
    scripts = re.findall(r"<script([^>]*)>(.*?)</script>", html, flags=re.S)
    tmp = tempfile.mkdtemp(prefix="tinyasr-js-")
    bad = []
    try:
        for i, (attrs, code) in enumerate(scripts):
            if re.search(r"\bsrc\s*=", attrs):
                continue
            fn = os.path.join(tmp, "s%d.js" % i)
            with open(fn, "w", encoding="utf-8") as f:
                f.write(code)
            r = subprocess.run([node, "--check", fn], capture_output=True, text=True, errors="replace")
            if r.returncode != 0:
                bad.append("script #%d: %s" % (i, (r.stderr or "").strip()[:300]))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return ("%d script blocks checked" % len(scripts)), not bad, bad


TTS_ASSET_HASHES = {
    "app/src/main/assets/web/tts/lvdou.wasm": "3da94d0723a08aeb4fa9cb026f9c6d62a7b48ef4d90d1aca4026a8ae74461c09",
    "app/src/main/assets/web/tts/g2p.wasm": "74d14ec443d1bcd4110215a97cb2314e38d0ea3eec78699fb66ad38fa8d49c0a",
    "app/src/main/assets/web/tts/lvdou.lvd": "b7d9b5d5dad1d80b877dc22a794da64b4a0d1b809b554a6d5dfd866049e1a018",
    "app/src/main/assets/web/tts/g2p-dict.zg2u": "16d18fe36fa0d3519f41d596acf977b7fb35c74778653dac99576b38c3e8600c",
    "app/src/main/assets/licenses/lvdou-MIT-LICENSE.txt": "5ef55a9f18f2cf85a17bd51e123c828d17c5bf7e19853d933d235c79fea73c14",
    "app/src/main/assets/licenses/lvdou-MODEL-LICENSE.md": "04522d6477b1d4d4417cf1d0a3ca539bf03595dfc84139626a727b62c0a094d8",
    # v1.8.32: Kanti Tiny 1.0.4 English voice, unmodified npm files + licenses; read-aloud.js labels updated in v1.8.34
    "app/src/main/assets/web/tts/read-aloud.js": "48851a6b0fa73f3796dd92906bb49a6de9ddbf65462eb1a347e16998a55b0eaa",
    "app/src/main/assets/web/tts/kanti-client.js": "a2ab2aa0dd6aa5bcea6b88f0a4afc3df589607f58d5e918bac1086182594af8d",
    "app/src/main/assets/web/tts/kanti/index.js": "e7ccf03e9e0bdea8887ea6f6fce7f95bd16567241485df0f30bc3984cdf27024",
    "app/src/main/assets/web/tts/kanti/core.js": "53559a13f39f331b54f747179f3cb7dfd2ee188809bdd41f1b1d70f9b4b76862",
    "app/src/main/assets/web/tts/kanti/voice.js": "05973330092cfd24a0b063287cc0cdd7b1875a59360e4b64b0a0468cd4a3bd99",
    "app/src/main/assets/licenses/kanti-LICENSE.txt": "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30",
    "app/src/main/assets/licenses/kanti-NOTICE.txt": "86e0c168e297ec2ed20704822aecebd9dab6dcd96857e6c763ff5d331c9a08ea",
    "app/src/main/assets/licenses/kanti-CMUDICT-LICENSE.txt": "67428bd3c982dc97b729f424c3a86e9addf87a2c26623c39a4af70e1f0223bd8",
}


def check_tts_contract(root, check, notes):
    """v1.8.32: verify minimal offline Chinese/English TTS assets, notices and real Node synthesis."""
    for rel, digest in TTS_ASSET_HASHES.items():
        p = os.path.join(root, *rel.split("/"))
        ok = os.path.isfile(p) and sha256(p) == digest
        check("TTS asset hash: " + rel.rsplit("/", 1)[-1], ok, rel if not ok else "")
    ra = open(os.path.join(root, "app", "src", "main", "assets", "web", "tts", "read-aloud.js"),
              encoding="utf-8").read()
    check("TTS button labels show experimental tag + model short name",
          all(x in ra for x in ("'experimental'", "'实验'", "Kanti Tiny", "'lvdou'", " · ")),
          "read-aloud.js lacks model/experimental label vocabulary")
    check("TTS controls are engine-aware and expose model/sublabel state",
          all(x in ra for x in ("engine === 'kanti' || EN ? 'en' : 'zh'", "buttonSublabel",
                                "model: modelFor(state.engine", "experimental: true", "state.uiKey"))
          and "Read aloud (beta)" not in ra and "朗读（实验）" not in ra,
          "read-aloud.js should use English for Kanti and expose model/experimental state")
    lic_dir = os.path.join(root, "app", "src", "main", "assets", "licenses")

    def read_license(name):
        p = os.path.join(lic_dir, name)
        return open(p, encoding="utf-8").read() if os.path.isfile(p) else ""

    notice = read_license("lvdou-NOTICE.md")
    check("lvdou NOTICE present with attribution/non-commercial terms",
          "di404" in notice and "lvdou-tts" in notice and "non-commercial" in notice
          and "DataBaker" in notice and "173706" in notice, notice[:120])
    knotice = read_license("kanti-NOTICE.txt")
    klicense = read_license("kanti-LICENSE.txt")
    kcmu = read_license("kanti-CMUDICT-LICENSE.txt")
    check("Kanti NOTICE present with Kanti/CMU/Ming/Kokoro/Warp attribution",
          all(x in knotice for x in ("Kanti Tiny", "Kanti AI", "CMU Pronouncing Dictionary",
                                     "Ming-3.0", "Kokoro", "Warp")), knotice[:120])
    check("Kanti Apache-2.0 license text present",
          "Apache License" in klicense and "Version 2.0" in klicense
          and "TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION" in klicense, klicense[:120])
    check("Kanti CMUdict license present",
          "Carnegie Mellon University" in kcmu and "CMUdict" in kcmu, kcmu[:120])
    tts_scripts = ("app/src/main/assets/web/tts/engine.js",
                   "app/src/main/assets/web/tts/kanti-client.js",
                   "app/src/main/assets/web/tts/read-aloud.js",
                   "app/src/main/assets/web/tts/kanti/index.js",
                   "app/src/main/assets/web/tts/kanti/core.js",
                   "app/src/main/assets/web/tts/kanti/voice.js")
    for rel in tts_scripts:
        check("TTS script present: " + rel.rsplit("/", 1)[-1], os.path.isfile(os.path.join(root, *rel.split("/"))))
    node = shutil.which("node")
    if not node:
        notes.append("offline TTS Node probe skipped (node not found)")
        return
    for rel in ("app/src/main/assets/web/tts/engine.js",
                "app/src/main/assets/web/tts/kanti-client.js",
                "app/src/main/assets/web/tts/read-aloud.js",
                "tools/tts_node_probe.js",
                "tools/kanti_node_probe.js"):
        r = subprocess.run([node, "--check", os.path.join(root, *rel.split("/"))],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        check("node --check TTS script: " + rel.rsplit("/", 1)[-1], r.returncode == 0,
              (r.stderr or "")[:300])
    for rel in ("app/src/main/assets/web/tts/kanti/index.js",
                "app/src/main/assets/web/tts/kanti/core.js",
                "app/src/main/assets/web/tts/kanti/voice.js"):
        code = open(os.path.join(root, *rel.split("/")), encoding="utf-8").read()
        r = subprocess.run([node, "--input-type=module", "--check"], input=code,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        check("node --check ESM TTS script: " + rel.rsplit("/", 1)[-1], r.returncode == 0,
              (r.stderr or "")[:300])
    r = subprocess.run([node, "tools/tts_node_probe.js"], cwd=root,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    check("offline Node TTS probe exits 0 (no network/device)", r.returncode == 0,
          (r.stderr or r.stdout or "")[-400:])
    if r.returncode == 0:
        line = next((ln for ln in r.stdout.splitlines() if ln.startswith("NODE_TTS_OK ")), "")
        try:
            data = json.loads(line[len("NODE_TTS_OK "):]) if line else {}
        except Exception:
            data = {}
        check("offline TTS probe synthesized non-silent 24kHz PCM deterministically",
              data.get("sampleRate") == 24000 and data.get("deterministic") is True
              and 0.005 < data.get("rms", 0) < 1 and data.get("peak", 0) > 0.05
              and data.get("activeRatio", 0) > 0.2 and data.get("count", 1) != 0
              and bool(data.get("pcmHash")) and data.get("offline") is True
              and sorted(data.get("localAssetsLoaded", [])) == [
                  "tts/g2p-dict.zg2u", "tts/g2p.wasm", "tts/lvdou.lvd", "tts/lvdou.wasm"],
              line[:240] or (r.stderr or "")[-240:])
        notes.append("offline TTS probe: %s samples, %.3fs, rms=%.4f peak=%.4f pcm=%s" % (
            data.get("samples"), data.get("durationSec", 0), data.get("rms", 0),
            data.get("peak", 0), data.get("pcmHash")))
    r = subprocess.run([node, "tools/kanti_node_probe.js"], cwd=root,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    check("offline Node Kanti TTS probe exits 0 (bundled voice.js, no network/device)", r.returncode == 0,
          (r.stderr or r.stdout or "")[-400:])
    if r.returncode == 0:
        line = next((ln for ln in r.stdout.splitlines() if ln.startswith("NODE_KANTI_TTS_OK ")), "")
        try:
            kdata = json.loads(line[len("NODE_KANTI_TTS_OK "):]) if line else {}
        except Exception:
            kdata = {}
        check("offline Kanti probe synthesized deterministic non-silent 24kHz PCM",
              kdata.get("engine") == "kanti" and kdata.get("sampleRate") == 24000
              and kdata.get("deterministic") is True and kdata.get("samples") == 116736
              and kdata.get("pcmHash") == "e2d727c9"
              and 0.005 < kdata.get("rms", 0) < 1 and kdata.get("peak", 0) > 0.05
              and kdata.get("activeRatio", 0) > 0.2 and kdata.get("offline") is True
              and kdata.get("localAssetsLoaded") == ["tts/kanti/voice.js"],
              line[:240] or (r.stderr or "")[-240:])
        notes.append("offline Kanti TTS probe: %s samples, %.3fs, rms=%.4f peak=%.4f pcm=%s" % (
            kdata.get("samples"), kdata.get("durationSec", 0), kdata.get("rms", 0),
            kdata.get("peak", 0), kdata.get("pcmHash")))

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=ROOT_DEFAULT)
    ap.add_argument("--src-web", default=None, help="upstream web directory (default: <parent>/tinyasr/web)")
    ap.add_argument("--skip-node", action="store_true")
    args = ap.parse_args()
    root = os.path.abspath(args.root)
    src_web = args.src_web or os.path.join(os.path.dirname(root), "tinyasr", "web")
    repo_page = os.path.join(root, "app", "src", "main", "assets", "web", "index.html")
    repo_page_en = os.path.join(root, "app", "src", "main", "assets", "web", "index_en.html")
    failures = []
    notes = []

    def check(name, ok, detail=""):
        print(("  PASS  " if ok else "  FAIL  ") + name + ((" — " + detail) if detail and not ok else ""))
        if not ok:
            failures.append(name)

    # ---- 1) regeneration determinism + freshness ----
    have_src = os.path.isfile(os.path.join(src_web, "index.html"))
    if have_src:
        t1 = tempfile.mkdtemp(prefix="tinyasr-web-a-")
        t2 = tempfile.mkdtemp(prefix="tinyasr-web-b-")
        try:
            r1 = run_generator(root, src_web, t1)
            r2 = run_generator(root, src_web, t2)
            check("prepare_web_assets.py exits 0 (run 1)", r1.returncode == 0, (r1.stderr or "")[:300])
            check("prepare_web_assets.py exits 0 (run 2)", r2.returncode == 0, (r2.stderr or "")[:300])
            if r1.returncode == 0 and r2.returncode == 0:
                p1 = os.path.join(t1, "index.html")
                p2 = os.path.join(t2, "index.html")
                check("regeneration is deterministic (two runs byte-identical)", sha256(p1) == sha256(p2))
                check("checked-in page matches regenerated page", sha256(p1) == sha256(repo_page),
                      "run: python tools/prepare_web_assets.py")
                p1e = os.path.join(t1, "index_en.html")
                p2e = os.path.join(t2, "index_en.html")
                check("English page regeneration is deterministic (two runs byte-identical)", sha256(p1e) == sha256(p2e))
                check("checked-in English page matches regenerated page", sha256(p1e) == sha256(repo_page_en),
                      "run: python tools/prepare_web_assets.py")
                for w in ("tinyasr.wasm", "tinyasr-relaxed.wasm"):
                    check("generated %s matches upstream" % w,
                          sha256(os.path.join(t1, w)) == sha256(os.path.join(src_web, w)))
                html = open(p1, encoding="utf-8").read()
                html_en = open(p1e, encoding="utf-8").read()
                gen_page = p1
            else:
                html = open(repo_page, encoding="utf-8").read()
                gen_page = None
        finally:
            shutil.rmtree(t1, ignore_errors=True)
            shutil.rmtree(t2, ignore_errors=True)
        notes.append("upstream source found: " + src_web)
    else:
        html = open(repo_page, encoding="utf-8").read()
        gen_page = None
        notes.append("upstream source not found (%s); regeneration compare skipped, checked-in page tested" % src_web)

    if not os.path.isfile(repo_page_en):
        failures.append("missing English page: " + repo_page_en)
        html_en = ""
    elif not have_src:
        html_en = open(repo_page_en, encoding="utf-8").read()

    # ---- 2) contract markers ----
    for m in REQUIRED_MARKERS:
        check("requires marker: " + (m[:70] + ("…" if len(m) > 70 else "")), m in html)
    for m in FORBIDDEN_MARKERS:
        check("forbids upstream/English marker: " + (m[:60] + ("…" if len(m) > 60 else "")), m not in html)
    for m in SHOULD_BE_ABSENT_EXACT:
        check("service worker branch removed", m not in html)
    for m in ENGLISH_MARKERS:
        check("English page requires marker: " + (m[:70] + ("…" if len(m) > 70 else "")), m in html_en)
    check("English page contains no CJK characters", bool(html_en) and not CJK_RE.search(html_en))

    # ---- 2b) native UI dictionary / literal wrapping coverage ----
    try:
        n_keys, n_lits = check_i18n(root, check)
        notes.append("native i18n: %d dictionary entries cover %d wrapped distinctive literals" % (n_keys, n_lits))
    except Exception as e:
        check("i18n checks run", False, str(e)[:300])
    try:
        check_web_generator_contract(root, check)
    except Exception as e:
        check("web generator contract checks run", False, str(e)[:300])
    try:
        check_tts_contract(root, check, notes)
    except Exception as e:
        check("offline TTS contract checks run", False, str(e)[:300])

    # ---- 3) JS syntax ----
    if not args.skip_node:
        if gen_page:
            res = node_check_scripts(html)
            if len(res) == 2:
                notes.append(res[0])
            else:
                msg, ok, bad = res
                check("node --check generated Chinese scripts (" + msg + ")", ok, "; ".join(bad)[:500])
            if html_en:
                res_en = node_check_scripts(html_en)
                if len(res_en) == 3:
                    msg_en, ok_en, bad_en = res_en
                    check("node --check generated English scripts (" + msg_en + ")", ok_en, "; ".join(bad_en)[:500])
        else:
            notes.append("node --check skipped (no regenerated page)")

    print("")
    for n in notes:
        print("  note:", n)
    if failures:
        print("PATCH_TEST_FAILED (%d): %s" % (len(failures), "; ".join(failures[:8])))
        return 1
    en_sha = sha256(repo_page_en) if os.path.isfile(repo_page_en) else "-"
    en_len = os.path.getsize(repo_page_en) if os.path.isfile(repo_page_en) else 0
    print("PATCH_TEST_OK page_sha256=%s bytes=%d en_page_sha256=%s en_bytes=%d" % (
        sha256(repo_page), os.path.getsize(repo_page), en_sha, en_len))
    return 0


if __name__ == "__main__":
    sys.exit(main())
