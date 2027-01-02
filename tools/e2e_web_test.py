#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 TinyASR Android contributors
"""Host-side end-to-end test of the app's patched web page in desktop Chrome (Playwright).

Serves app/src/main/assets/web as /web and the official models as /models, transcribes two
TTS WAV files (English + Chinese) through the official WASM engine, and reads the result with
the same window.__tinyasrGetPlainText() used by the Android copy button.

No third-party TTS audio is stored in the repository. If WAV fixtures are not supplied with
--en-wav/--zh-wav, they are synthesized on the fly into a temp directory that is never part of
the app or source release: Windows uses SAPI voices (with Piper as fallback), while Linux/macOS
use Piper TTS voices prepared by tools/fetch_tts_assets.py (default ~/tinyasr-tts or
TINYASR_TTS_DIR).

Usage: python tools/e2e_web_test.py [--models DIR] [--en-wav FILE] [--zh-wav FILE]
                                   [--piper-dir DIR] [--chrome PATH]
"""
import argparse, http.server, json, os, re, shutil, socketserver, subprocess, sys, tempfile, threading, time, urllib.parse, wave

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLE_DIR = os.path.join(tempfile.gettempdir(), "tinyasr-e2e-samples")

def make_tts(out_path, voice, text):
    """Synthesize a 16 kHz mono 16-bit PCM WAV with Windows SAPI (local test only, not redistributed)."""
    ps = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        f"$s.SelectVoice('{voice}'); "
        "$fmt = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(16000, "
        "[System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen, "
        "[System.Speech.AudioFormat.AudioChannel]::Mono); "
        f"$s.SetOutputToWaveFile('{out_path}', $fmt); "
        f"$s.Speak([System.Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('{__import__('base64').b64encode(text.encode('utf-8')).decode()}'))); "
        "$s.SetOutputToNull(); $s.Dispose()"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True, timeout=60)

def convert_to_16k_mono(src, dst):
    """Convert a Piper WAV to 16 kHz mono 16-bit PCM for the page's file input.

    Prefer ffmpeg when available: Piper voices are 22050 Hz, and its
    high-quality resampler keeps sentence boundaries clear enough for the
    server-side punctuation model to produce multiple timeline segments. On a
    host without ffmpeg, fall back to audioop so the fixture is still generated.
    """
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        subprocess.run([ffmpeg, "-nostdin", "-y", "-loglevel", "error", "-i", src,
                        "-ar", "16000", "-ac", "1", "-sample_fmt", "s16", dst],
                       check=True, timeout=120)
        return
    try:
        import audioop
    except Exception:
        audioop = None
    if audioop is None:
        raise RuntimeError("ffmpeg or Python audioop is required to convert Piper WAV output")
    with wave.open(src, "rb") as inp:
        channels, width, rate = inp.getnchannels(), inp.getsampwidth(), inp.getframerate()
        data = inp.readframes(inp.getnframes())
    if width != 2:
        raise RuntimeError("unexpected Piper sample width: %d" % width)
    if channels == 2:
        data = audioop.tomono(data, 2, 0.5, 0.5)
    elif channels != 1:
        raise RuntimeError("unexpected Piper channel count: %d" % channels)
    if rate != 16000:
        data, _ = audioop.ratecv(data, 2, 1, rate, 16000, None)
    with wave.open(dst, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(16000)
        out.writeframes(data)

def make_tts_piper(out_path, model_path, text, piper_dir):
    """Synthesize a 16 kHz mono WAV with a locally prepared Piper voice (test fixture only)."""
    piper = shutil.which("piper") or shutil.which("piper-tts")
    if not piper:
        raise RuntimeError("piper executable not found (pip install piper-tts)")
    if not model_path or not os.path.isfile(model_path):
        raise RuntimeError("Piper voice not found: %s" % model_path)
    if not piper_dir or not os.path.isdir(piper_dir):
        raise RuntimeError("Piper asset directory not found: %s" % piper_dir)
    raw = out_path + ".raw.wav"
    if os.path.exists(raw):
        os.remove(raw)
    try:
        proc = subprocess.run(
            [piper, "-m", os.path.abspath(model_path), "-f", raw],
            input=text.encode("utf-8"), cwd=piper_dir,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=300)
        if proc.returncode != 0:
            detail = (proc.stderr or proc.stdout or b"").decode("utf-8", "replace").strip()[-600:]
            raise RuntimeError("piper exited %d: %s" % (proc.returncode, detail))
        convert_to_16k_mono(raw, out_path)
    finally:
        if os.path.exists(raw):
            try:
                os.remove(raw)
            except OSError:
                pass

def ensure_sample(path, voice, text, piper_model=None, piper_dir=None):
    if path:
        if not os.path.isfile(path):
            raise SystemExit(f"WAV fixture not found: {path}")
        return path
    os.makedirs(SAMPLE_DIR, exist_ok=True)
    if os.name == "nt" and voice:
        key = voice
    else:
        key = os.path.splitext(os.path.basename(piper_model))[0] if piper_model else voice
    out = os.path.join(SAMPLE_DIR, f"{key}.wav")
    if not os.path.isfile(out) or os.path.getsize(out) < 1000:
        errors = []
        if os.name == "nt" and voice:
            try:
                make_tts(out, voice, text)
                return out
            except Exception as e:
                errors.append("SAPI: " + str(e))
        if piper_model:
            try:
                make_tts_piper(out, piper_model, text, piper_dir)
                return out
            except Exception as e:
                errors.append("Piper: " + str(e))
        raise SystemExit(
            "No WAV fixture supplied and on-the-fly TTS synthesis failed (" + "; ".join(errors) + "). "
            "Install Piper and run tools/fetch_tts_assets.py, or pass --en-wav and --zh-wav with your own test recordings instead.")
    return out

def make_handler(web_dir, models_dir):
    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass
        def do_GET(self):
            p = urllib.parse.urlparse(self.path).path
            if p.startswith('/web/'):
                rel = p[len('/web/'):]
                if rel in ('index.html', 'index_en.html', 'tinyasr.wasm', 'tinyasr-relaxed.wasm',
                           'tts/engine.js', 'tts/kanti-client.js', 'tts/read-aloud.js', 'tts/lvdou.wasm',
                           'tts/g2p.wasm', 'tts/lvdou.lvd', 'tts/g2p-dict.zg2u', 'tts/kanti/index.js',
                           'tts/kanti/core.js', 'tts/kanti/voice.js'):
                    fp = os.path.join(web_dir, rel)
                    if rel.endswith('.html'):
                        ctype = 'text/html; charset=utf-8'
                    elif rel.endswith('.wasm'):
                        ctype = 'application/wasm'
                    elif rel.endswith('.js'):
                        ctype = 'text/javascript; charset=utf-8'
                    else:
                        ctype = 'application/octet-stream'
                else:
                    self.send_error(404); return
            elif p.startswith('/models/'):
                name = p[len('/models/'):]
                if '/' in name or '..' in name:
                    self.send_error(404); return
                fp = os.path.join(models_dir, name)
                ctype = 'application/gzip'
            else:
                self.send_error(404); return
            if not os.path.isfile(fp):
                self.send_error(404); return
            data = open(fp, 'rb').read()
            self.send_response(200)
            self.send_header('Content-Type', ctype)
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            try:
                self.wfile.write(data)
            except Exception:
                pass
    return H

class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

def run_live_detect_tests(pw, args, en_wav, zh_wav):
    """v1.6.5: real-time auto-detect through Chrome's fake microphone (O-03).

    Fresh profile, auto mode: a wrong default language must not be downloaded before tinylid
    has detected the spoken language. With a remembered language the previous preload fast
    path must still fetch that pack immediately.
    """
    cases = [
        # label, wav, locale, expected language pack, CJK expected, saved language (None = fresh)
        ('live-zh-in-en-locale', zh_wav, 'en-US', 'zh.tzf.gz', True, None),
        ('live-en-in-zh-locale', en_wav, 'zh-CN', 'en-ru-uk.tzf.gz', False, None),
        ('live-saved-en-preload', en_wav, 'en-US', 'en-ru-uk.tzf.gz', False, 'en'),
    ]
    all_ok = True
    for label, wav, locale, expect_pack, want_cjk, saved_lang in cases:
        browser = None
        try:
            browser = pw.chromium.launch(
                executable_path=args.chrome, headless=True,
                args=['--disable-gpu', '--autoplay-policy=no-user-gesture-required',
                      '--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream',
                      '--use-file-for-fake-audio-capture=' + os.path.abspath(wav)])
            ctx = browser.new_context(bypass_csp=True, permissions=['microphone'], locale=locale)
            page = ctx.new_page()
            pack_reqs = []
            errors = []
            page.on('request', lambda r: pack_reqs.append(r.url.split('/')[-1])
                    if ('/models/' in r.url and r.url.endswith('.tzf.gz')) else None)
            page.on('pageerror', lambda e: errors.append(str(e)))
            page.goto(f'http://127.0.0.1:{args.port}/web/index.html')
            page.wait_for_function("document.getElementById('status').textContent.includes('准备就绪')", timeout=90000)
            if saved_lang is not None:
                page.evaluate("(v) => localStorage.setItem('tinyasr.lang', v)", saved_lang)
                page.reload()
                page.wait_for_function("document.getElementById('status').textContent.includes('准备就绪')", timeout=90000)
            page.evaluate('window.__tinyasrSetPageHistoryEnabled(true)')
            ui_lang = page.evaluate('navigator.language')
            saved = page.evaluate("localStorage.getItem('tinyasr.lang')")
            started = time.time()
            page.click('#mic')
            first_pack_sec = None
            plain = ''
            # Stopping as soon as the draft shows 8 characters can save only a clipped
            # partial ("Hello..." -> short ellipsized history) on a fast machine.  Let the
            # English live cases accumulate a little more before stopping; Chinese test
            # audio is shorter, so keep its original threshold.
            min_chars = 8 if want_cjk else 20
            for _ in range(90):
                time.sleep(1)
                if first_pack_sec is None and pack_reqs:
                    first_pack_sec = time.time() - started
                plain = page.evaluate('window.__tinyasrGetPlainText ? window.__tinyasrGetPlainText() : ""')
                if len(plain.strip()) >= min_chars:
                    break
            if first_pack_sec is None and pack_reqs:
                first_pack_sec = time.time() - started
            if page.evaluate("!!(typeof recording !== 'undefined' && recording)"):
                try:
                    page.click('#mic')
                except Exception:
                    pass
            page.wait_for_timeout(1600)
            packs = sorted(set(pack_reqs))
            cjk = bool(re.search(r'[\u4e00-\u9fff]', plain))
            status = page.locator('#status').inner_text()
            hist_count = page.evaluate('window.__tinyasrPageHistoryCount()')
            hist_text = page.evaluate("""() => {
                try {
                    const a = JSON.parse(decodeURIComponent(window.__tinyasrGetPageHistoryEncoded()));
                    return (a[0] && a[0].text) || '';
                } catch (e) { return ''; }
            }""")
            hist_cjk = bool(re.search(r'[\u4e00-\u9fff]', hist_text))
            print(f'[{label}] locale={ui_lang} saved={saved} packs={packs} first_pack_sec='
                  f'{first_pack_sec if first_pack_sec is None else round(first_pack_sec, 2)} '
                  f'chars={len(plain.strip())} cjk={cjk} live_history={hist_count}/{len(hist_text.strip())}/{hist_cjk} status={status[:90]}')
            case_ok = (ui_lang == locale and saved == saved_lang and packs == [expect_pack]
                       and len(plain.strip()) >= 8 and cjk == want_cjk and not errors
                       and hist_count == 1 and len(hist_text.strip()) >= 8 and hist_cjk == want_cjk)
            if saved_lang is not None and (first_pack_sec is None or first_pack_sec > 4.0):
                print(f'[{label}] saved-language preload was not immediate', file=sys.stderr)
                case_ok = False
            if not case_ok:
                all_ok = False
                print(f'[{label}] FAILED plain={plain[:120]!r} errors={errors[:2]}', file=sys.stderr)
        except Exception as e:
            all_ok = False
            print(f'[{label}] EXCEPTION: {e}', file=sys.stderr)
        finally:
            if browser is not None:
                browser.close()
    return all_ok

def make_long_zh_sample(zh_wav, min_seconds=60.0):
    """Repeat the supplied Chinese fixture into a continuous >=60 s 16 kHz mono WAV for the live-commit test."""
    # With --en-wav/--zh-wav, ensure_sample() returns without creating SAMPLE_DIR; create it here
    # so external fixtures also work in a clean directory (e.g. Linux CI checkouts).
    os.makedirs(SAMPLE_DIR, exist_ok=True)
    out = os.path.join(SAMPLE_DIR, 'long-zh-live.wav')
    with wave.open(zh_wav, 'rb') as src:
        if (src.getnchannels(), src.getsampwidth(), src.getframerate()) != (1, 2, 16000):
            raise RuntimeError('live-commit test needs a 16 kHz mono 16-bit PCM WAV fixture')
        nframes = src.getnframes()
        raw = src.readframes(nframes)
    if nframes <= 0:
        raise RuntimeError('empty Chinese WAV fixture')
    chunks, total = [], 0
    while total < int(min_seconds * 16000):
        chunks.append(raw)
        total += nframes
    with wave.open(out, 'wb') as dst:
        dst.setnchannels(1)
        dst.setsampwidth(2)
        dst.setframerate(16000)
        dst.writeframes(b''.join(chunks))
    return out

def run_live_continuous_commit_test(pw, args, zh_wav):
    """v1.6.6 regression: long continuous Chinese speech must commit (not only show a partial draft).

    Chinese full-context output is one single word piece for a long turn. Before v1.6.6 commit() required
    ws.len() > 1 for its CAP cut, so the open region never shrank: no commits, timeline 0 segments, and the
    worker fell behind real time until the backlog swallowed the rest of the recording.
    """
    label = 'live-long-zh-commit'
    browser = None
    try:
        wav = make_long_zh_sample(zh_wav)
        browser = pw.chromium.launch(
            executable_path=args.chrome, headless=True,
            args=['--disable-gpu', '--autoplay-policy=no-user-gesture-required',
                  '--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream',
                  '--use-file-for-fake-audio-capture=' + os.path.abspath(wav)])
        ctx = browser.new_context(bypass_csp=True, permissions=['microphone'], locale='zh-CN')
        page = ctx.new_page()
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.goto(f'http://127.0.0.1:{args.port}/web/index.html')
        page.wait_for_function("document.getElementById('status').textContent.includes('准备就绪')", timeout=90000)
        page.evaluate("localStorage.setItem('tinyasr.lang', 'zh')")
        page.reload()
        page.wait_for_function("document.getElementById('status').textContent.includes('准备就绪')", timeout=90000)
        page.click('#mic')
        started = time.time()
        snap, tr, eng = {}, {}, {}
        for _ in range(80):
            time.sleep(1)
            snap = json.loads(page.evaluate("window.__tinyasrDiagnosticSnapshot ? window.__tinyasrDiagnosticSnapshot() : '{}'"))
            tr = snap.get('transcript') or {}
            eng = snap.get('engine') or {}
            if tr.get('paragraphs', 0) > 0 and tr.get('timelineSegments', 0) > 0:
                break
        elapsed = time.time() - started
        rec = snap.get('recording') or {}
        active = bool(rec.get('active'))
        audio_s = int(rec.get('audioSeconds') or 0)
        if active:
            page.click('#mic')
            page.wait_for_timeout(1200)
        print(f'[{label}] audio_s={audio_s} chars={tr.get("chars", 0)} paragraphs={tr.get("paragraphs", 0)} '
              f'segments={tr.get("timelineSegments", 0)} elapsed={elapsed:.1f}s active={active} '
              f'error={str(eng.get("lastError", ""))[:50]!r}')
        ok = (active and audio_s >= 21 and tr.get('paragraphs', 0) > 0
              and tr.get('timelineSegments', 0) > 0 and not errors)
        if not ok:
            print(f'[{label}] FAILED errors={errors[:2]}', file=sys.stderr)
        return ok
    except Exception as e:
        print(f'[{label}] EXCEPTION: {e}', file=sys.stderr)
        return False
    finally:
        if browser is not None:
            browser.close()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--web', default=os.path.join(ROOT, 'app', 'src', 'main', 'assets', 'web'))
    ap.add_argument('--models', default=os.path.join(os.path.dirname(ROOT), 'tinyasr', 'models'))
    default_chrome = (os.environ.get('CHROME_PATH') or shutil.which('google-chrome') or shutil.which('chromium') or shutil.which('chromium-browser') or r'C:\Program Files\Google\Chrome\Application\chrome.exe')
    ap.add_argument('--chrome', default=default_chrome)
    ap.add_argument('--en-wav', default=None, help='English test WAV (16 kHz mono)')
    ap.add_argument('--zh-wav', default=None, help='Chinese test WAV (16 kHz mono)')
    default_piper = os.environ.get('TINYASR_TTS_DIR') or os.path.join(os.path.expanduser('~'), 'tinyasr-tts')
    ap.add_argument('--piper-dir', default=default_piper,
                    help='Piper TTS asset directory from tools/fetch_tts_assets.py (default: %(default)s)')
    ap.add_argument('--port', type=int, default=8771)
    args = ap.parse_args()

    en_piper = os.path.join(args.piper_dir, 'en_US-lessac-medium.onnx')
    zh_piper = os.path.join(args.piper_dir, 'zh_CN-huayan-medium.onnx')
    en_wav = ensure_sample(args.en_wav, 'Microsoft Zira Desktop',
                           'Hello. This is a test of offline speech recognition. The quick brown fox jumps over the lazy dog.',
                           en_piper, args.piper_dir)
    zh_wav = ensure_sample(args.zh_wav, 'Microsoft Huihui Desktop',
                           '你好，这是一个离线语音识别测试。今天天气很好，我们一起来测试语音转文字功能。',
                           zh_piper, args.piper_dir)

    httpd = Server(('127.0.0.1', args.port), make_handler(args.web, args.models))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    from playwright.sync_api import sync_playwright
    tests = [
        ('English', en_wav, '英语 / 俄语 / 乌克兰语'),
        ('Chinese', zh_wav, '中文（简体 / 繁体）'),
    ]
    ok = True
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.chrome, headless=True,
                                     args=['--disable-gpu', '--autoplay-policy=no-user-gesture-required'])
        # The page ships a CSP without 'unsafe-eval'; Playwright's own wait_for_function/evaluate helpers need
        # eval, so bypass CSP only for the test harness. CSP-active boot is verified separately with
        # headless Chrome --dump-dom (see TEST-REPORT.md).
        context = browser.new_context(bypass_csp=True)
        page = context.new_page()
        page.on('pageerror', lambda e: print('PAGEERROR:', e, file=sys.stderr))
        page.goto(f'http://127.0.0.1:{args.port}/web/index.html')
        page.wait_for_function("document.getElementById('status').textContent.includes('准备就绪')", timeout=90000)
        print('boot:', page.locator('#status').inner_text())
        # v1.8.7: page-level history is local only and off by default
        hist0 = page.evaluate("""() => {
            const p = document.getElementById('tinyasrHistory');
            return { enabled: window.__tinyasrIsPageHistoryEnabled(), count: window.__tinyasrPageHistoryCount(),
                     stored: localStorage.getItem('tinyasr.pageHistory.v1'), hidden: p ? p.hidden : null };
        }""")
        print('[history] initial:', hist0)
        if not (not hist0['enabled'] and hist0['count'] == 0 and hist0['stored'] is None and hist0['hidden'] is True):
            ok = False
        page.evaluate('window.__tinyasrSetPageHistoryEnabled(true)')
        # v1.5.1: recognition context (hotwords/terms) set for this test run via the page hook
        page.evaluate("window.__tinyasrSetContext({title: 'TinyASR 热词', description: '离线语音识别测试', caption: 'Hello 测试', score: 2.0})")
        # v1.1.1/v1.2 UI checks: duplicate web headings hidden, Chinese model names, CSP meta,
        # v1.2 recording state strip + result character counter + share-import hook.
        checks = page.evaluate("""() => ({
            h1Display: getComputedStyle(document.querySelector('main > h1')).display,
            subDisplay: getComputedStyle(document.querySelector('main > .sub')).display,
            csp: !!document.querySelector('meta[http-equiv="Content-Security-Policy"]'),
            option0: document.querySelector('#model option[value="0"]')?.textContent || '',
            optionZh: Array.from(document.querySelectorAll('#model option')).find(o => o.textContent.includes('中文'))?.textContent || '',
            recState: !!document.getElementById('recState'),
            recTime: document.getElementById('recTime')?.textContent || '',
            recLevel: !!document.querySelector('#recLevel > i'),
            charCount: document.getElementById('charCount')?.textContent || '',
            shareHook: typeof window.__tinyasrImportSharedFile === 'function',
            timelineHook: typeof window.__tinyasrGetTimelineEncoded === 'function'
                && typeof window.__tinyasrRecordingTimelineEncoded === 'function'
                && typeof window.__tinyasrTimelineData === 'function',
            contextHook: typeof window.__tinyasrGetContext === 'function' && typeof window.__tinyasrSetContext === 'function',
            contextValue: window.__tinyasrGetContext(),
            micHeight: Math.round(document.getElementById('mic').getBoundingClientRect().height),
            barColumns: getComputedStyle(document.querySelector('.bar')).gridTemplateColumns,
            topPills: !!document.querySelector('#tinyasrTopRow #model') && !!document.querySelector('#tinyasrTopRow #status'),
            recStage: !!document.querySelector('#recStage .bar'),
            ring: !!document.getElementById('recRingFill'),
            moreBtn: !!document.getElementById('moreBtn'),
            moreClear: !!document.getElementById('moreClear'),
            oldClearHidden: getComputedStyle(document.getElementById('clear')).display === 'none',
            copyBtn: !!document.getElementById('transcriptCopy'),
            copyDisabled: document.getElementById('transcriptCopy')?.disabled === true
        })""")
        print('ui-checks:', checks)
        if (checks.get('h1Display') != 'none' or checks.get('subDisplay') != 'none' or not checks.get('csp')
                or '英语' not in checks.get('option0', '')
                or not checks.get('recState') or not checks.get('recLevel') or not checks.get('shareHook')
                or not checks.get('timelineHook')
                or not checks.get('contextHook') or (checks.get('contextValue') or {}).get('title') != 'TinyASR 热词'
                or abs((checks.get('contextValue') or {}).get('score', 0) - 2.0) > 1e-6
                or '字' not in checks.get('charCount', '') or checks.get('micHeight', 0) < 48
                or not checks.get('topPills') or not checks.get('recStage') or not checks.get('ring')
                or not checks.get('moreBtn') or not checks.get('moreClear') or not checks.get('oldClearHidden')
                or not checks.get('copyBtn') or not checks.get('copyDisabled') or checks.get('recTime') != '00:00'):
            ok = False
        multi_seg_seen = False
        for label, wav, model_label in tests:
            prev = page.locator('#status').inner_text()
            page.select_option('#model', label=model_label)
            page.set_input_files('#file', wav)
            try:
                page.wait_for_function(
                    "(prev) => { const s = document.getElementById('status').textContent; return s.startsWith('完成') && s !== prev; }",
                    arg=prev, timeout=180000)
            except Exception as e:
                print(f'[{label}] TIMEOUT: {e}', file=sys.stderr)
                print('  status:', page.locator('#status').inner_text(), file=sys.stderr)
                ok = False
                continue
            status = page.locator('#status').inner_text()
            plain = page.evaluate('window.__tinyasrGetPlainText()')
            encoded = page.evaluate('window.__tinyasrGetTextEncoded()')
            print(f'[{label}] status: {status}')
            print(f'[{label}] transcript ({len(plain)} chars): {plain}')
            print(f'[{label}] encoded-length: {len(encoded)}')
            try:
                page.wait_for_function(
                    "n => (document.getElementById('charCount')?.textContent || '') === n + ' 字'",
                    arg=len(plain), timeout=5000)
            except Exception as e:
                print(f'[{label}] char count did not settle: {e}', file=sys.stderr)
            shown = page.evaluate("document.getElementById('charCount')?.textContent || ''")
            print(f'[{label}] result char count: {shown}')
            if shown != f'{len(plain)} 字':
                ok = False
            if not plain.strip():
                ok = False
            # v1.4.1: the result is a timeline (one row per sentence, start/end labels), not raw text.
            tl = page.evaluate(r"""() => {
                const segs = Array.from(document.querySelectorAll('#out .tl-seg[data-p]'));
                const data = window.__tinyasrTimelineData ? window.__tinyasrTimelineData() : null;
                return {
                    segs: segs.length,
                    firstLabel: segs[0] ? (segs[0].querySelector('.tl-ts')?.innerText || '').replace(/\s+/g, ' ') : '',
                    firstText: segs[0] ? (segs[0].querySelector('.tl-text')?.textContent || '') : '',
                    clickable: !!document.querySelector('#out .tl-seg .tl-ts.click'),
                    header: document.querySelector('#out .tl-para .tl-head')?.innerText || '',
                    paragraphs: data ? data.paragraphs.length : -1,
                    segmentCount: data ? data.segmentCount : -1,
                    hint: document.querySelector('#resultInfo .tl-hint')?.textContent || '',
                    empty: !!document.querySelector('#out .empty')
                };
            }""")
            print(f'[{label}] timeline: {tl}')
            # TTS audio is stochastic: Piper's English output can be recognized with a single
            # sentence.  Timeline interaction checks below need at least two segments, so run
            # them whenever available and require at least one language to exercise them.
            t_ok = (tl['segs'] >= 1 and tl['paragraphs'] == 1 and tl['segmentCount'] == tl['segs']
                    and not tl['empty'] and tl['clickable'] and tl['firstText'].strip() != ''
                    and re.match(r'^\d{2}:\d{2}\s*→\s*\d{2}:\d{2}$', tl['firstLabel']) is not None
                    and tl['firstText'].strip() in plain
                    and re.search(r'\d{2}:\d{2}', tl['header']) is not None
                    and '时间轴' in tl['hint'])
            if not t_ok:
                ok = False
            # clicking the second row's time label seeks the player to that row; the row highlights while playing
            if tl['segs'] >= 2:
                multi_seg_seen = True
                second = page.locator('#out .tl-seg').nth(1)
                second_start = float(second.get_attribute('data-s'))
                second_end = float(second.get_attribute('data-e'))
                second.click(position={'x': 20, 'y': 20})
                page.wait_for_timeout(500)
                pb = page.evaluate("""() => {
                    const pl = document.getElementById('player');
                    const act = document.querySelector('#out .tl-seg.active');
                    return { t: pl.currentTime, playing: !pl.paused,
                             active: act ? act.dataset.s : '', now: document.querySelectorAll('#out .w.now').length };
                }""")
                print(f'[{label}] timeline playback: {pb}')
                if not (pb['t'] >= second_start - 0.05 and pb['t'] <= second_end + 0.6
                        and pb['active'] != '' and abs(float(pb['active']) - second_start) < 0.01):
                    ok = False
                # v1.4.2: when the selected sentence is outside the visible result area, it is scrolled into view
                page.evaluate("""() => { const o = document.getElementById('out'); o.style.minHeight = '60px'; o.style.maxHeight = '120px'; o.scrollTop = 0; }""")
                page.locator('#out .tl-seg .tl-ts.click').nth(tl['segs'] - 1).click()
                page.wait_for_timeout(600)
                vis = page.evaluate("""() => {
                    const o = document.getElementById('out');
                    const a = document.querySelector('#out .tl-seg.active');
                    if (!a) return { active: false };
                    const or = o.getBoundingClientRect(), ar = a.getBoundingClientRect();
                    return { active: true, top: ar.top - or.top, bottom: ar.bottom - or.top, h: or.height, scrollTop: o.scrollTop };
                }""")
                print(f'[{label}] timeline auto-scroll: {vis}')
                if not (vis.get('active') and vis.get('top', -99) >= -1
                        and vis.get('bottom', 9999) <= vis.get('h', 0) + 1 and vis.get('scrollTop', 0) > 0):
                    ok = False
                page.evaluate("""() => { const o = document.getElementById('out'); o.style.minHeight = ''; o.style.maxHeight = '';
                    const pl = document.getElementById('player'); pl.pause(); pl.currentTime = 0; }""")
            # live (uncommitted) words render as a distinct "识别中" row and disappear when committed/empty
            live = page.evaluate("""() => {
                openW = [{text: '实时', start: 20.0, end: 20.3, join: true}, {text: '预览', start: 20.3, end: 20.6, join: true}];
                tail = [];
                show();
                const el = document.querySelector('#out .tl-live');
                const txt = el ? el.textContent : '';
                openW = []; tail = []; show();
                return { txt: txt, gone: !document.querySelector('#out .tl-live') };
            }""")
            print(f'[{label}] timeline live: {live}')
            if '识别中' not in live['txt'] or '实时预览' not in live['txt'] or not live['gone']:
                ok = False
            # the saved-recording timeline helper returns the same cues as a JSON array when audio is present
            rec_tl = page.evaluate("""() => {
                recAudio = [new Float32Array(1600)];
                let s = '';
                try { s = decodeURIComponent(window.__tinyasrRecordingTimelineEncoded()); } finally { recAudio = []; }
                return s;
            }""")
            try:
                rl = json.loads(rec_tl)
            except Exception:
                rl = []
            print(f'[{label}] recording-timeline cues: {len(rl)}')
            if not (isinstance(rl, list) and len(rl) == tl['segs'] and all('startMs' in x and 'endMs' in x and x.get('text') for x in rl)):
                ok = False
            # v1.5.0: the last file-transcription result (used by native "重新转写") matches the visible result
            lr = page.evaluate("JSON.parse(decodeURIComponent(window.__tinyasrGetLastTranscriptionEncoded()))")
            lr_segs = len(((lr.get('timeline') or {}).get('paragraphs') or [{}])[0].get('segments') or [])
            print(f'[{label}] last-transcription: state={lr.get("state")} lang={lr.get("lang")} chars={len(lr.get("text") or "")} timeline_segs={lr_segs}')
            if not (lr.get('state') == 'done' and (lr.get('text') or '').strip() == plain.strip()
                    and (lr.get('timeline') or {}).get('segmentCount') == tl['segs'] and lr_segs == tl['segs']):
                ok = False
            # v1.5.1: the worker applied the context to the file-transcription engine call
            ctx = page.evaluate("window.__tinyasrLastContext")
            print(f'[{label}] context applied: {ctx}')
        if not multi_seg_seen:
            print('[timeline] no multi-segment transcription; playback/auto-scroll checks were not exercised', file=sys.stderr)
            ok = False
        if not (isinstance(ctx, dict) and ctx.get('kind') == 'file' and ctx.get('titleChars') == 10
                    and ctx.get('descriptionChars') == 8 and ctx.get('captionChars') == 8
                    and abs(ctx.get('score', 0) - 2.0) < 1e-6):
            ok = False
        # v1.8.7: both file transcriptions were saved locally, newest first, with timeline metadata only
        hist = page.evaluate(r"""() => {
            const items = JSON.parse(decodeURIComponent(window.__tinyasrGetPageHistoryEncoded()));
            const p = document.getElementById('tinyasrHistory');
            return { enabled: window.__tinyasrIsPageHistoryEnabled(), count: items.length, items,
                     stored: localStorage.getItem('tinyasr.pageHistory.v1'),
                     hidden: p ? p.hidden : null, rows: p ? p.querySelectorAll('.th-item').length : -1,
                     title: p ? (p.querySelector('.th-title')?.textContent || '') : '',
                     countLabel: p ? (p.querySelector('.th-count')?.textContent || '') : '' };
        }""")
        print(f'[history] after 2 file transcriptions: enabled={hist["enabled"]} count={hist["count"]} rows={hist["rows"]} title={hist["title"]!r}')
        hist_items = hist['items']
        if not (hist['enabled'] and hist['count'] == 2 and len(hist_items) == 2 and hist['stored']
                and not hist['hidden'] and hist['rows'] == 2 and hist['title'] == '转写历史（本机）'
                and hist['countLabel'] == '2 / 5'
                and all(set(x.keys()) >= {'time', 'lang', 'text', 'timeline'} for x in hist_items)
                and all(isinstance(x.get('timeline', {}).get('paragraphs'), list)
                        and x.get('timeline', {}).get('segmentCount', 0) >= 1 for x in hist_items)
                and hist_items[0].get('text', '').strip() and hist_items[1].get('text', '').strip()):
            ok = False
        # copy via the panel button (uses the native bridge when present; here a stub captures the text)
        page.evaluate("""() => {
            window.__historyCopied = '';
            window.tinyasrAndroid = {
                copyHistoryText: function (t) { window.__historyCopied = t; },
                isPageHistoryEnabled: function () { return true; }
            };
        }""")
        page.locator('#tinyasrHistory .th-item .th-copy').first.click()
        hist_copied = page.evaluate('window.__historyCopied')
        print(f'[history] copy button: {len(hist_copied or "")} chars')
        if hist_copied != hist_items[0].get('text'):
            ok = False
        # fill an older entry into the current result and verify the visible transcript matches it
        page.locator('#tinyasrHistory .th-item .th-fill').nth(1).click()
        filled_text = page.evaluate('window.__tinyasrGetPlainText()')
        norm = lambda s: re.sub(r'\s+', ' ', s or '').strip()
        expected_old = norm(hist_items[1].get('text'))
        print(f'[history] fill older entry: chars={len(filled_text or "")} matches={norm(filled_text) == expected_old}')
        if not (filled_text.strip() and norm(filled_text) == expected_old):
            ok = False
        # turning history off keeps existing entries visible and blocks new saves
        off_state = page.evaluate("""() => {
            window.__tinyasrSetPageHistoryEnabled(false);
            const p = document.getElementById('tinyasrHistory');
            return { enabled: window.__tinyasrIsPageHistoryEnabled(), count: window.__tinyasrPageHistoryCount(),
                     hidden: p.hidden, rows: p.querySelectorAll('.th-item').length,
                     emptyHidden: p.querySelector('.th-empty')?.hidden };
        }""")
        print(f'[history] disabled with records: {off_state}')
        if not (not off_state['enabled'] and off_state['count'] == 2 and not off_state['hidden']
                and off_state['rows'] == 2 and off_state['emptyHidden']):
            ok = False
        # v1.6.2: the diagnostic snapshot collects state/counts/errors but never transcript text.
        snap = page.evaluate("JSON.parse(window.__tinyasrDiagnosticSnapshot())")
        snap_text = page.evaluate("window.__tinyasrDiagnosticSnapshot()")
        print(f'[diagnostics] schema={snap.get("schema")} ready={snap.get("page", {}).get("ready")} '
              f'chars={snap.get("transcript", {}).get("chars")} segments={snap.get("transcript", {}).get("timelineSegments")}')
        if not (snap.get('schema') == 1 and snap.get('page', {}).get('ready')
                and snap.get('transcript', {}).get('chars', 0) > 0
                and 'text' not in snap.get('transcript', {})
                and 'text' not in (snap.get('lastTranscription') or {})
                and 'text' not in (snap.get('engine') or {})):
            ok = False
        # a file that cannot be decoded must end in state=error (so re-transcription can report failure)
        bad = os.path.join(tempfile.gettempdir(), 'tinyasr-bad-audio.wav')
        with open(bad, 'wb') as f:
            f.write(b'this is not an audio file')
        page.set_input_files('#file', bad)
        page.wait_for_function(
            "() => { try { return JSON.parse(decodeURIComponent(window.__tinyasrGetLastTranscriptionEncoded())).state === 'error'; } catch (e) { return false; } }",
            timeout=30000)
        er = page.evaluate("JSON.parse(decodeURIComponent(window.__tinyasrGetLastTranscriptionEncoded()))")
        print(f'[error-state] state={er.get("state")} error={str(er.get("error"))[:80]}')
        if not (er.get('state') == 'error' and er.get('error')):
            ok = False
        # v1.5.1: the worker applies context for live start and replay too (real WASM set_context)
        page.evaluate("""() => {
            window.__tinyasrLastContext = null;
            const m = MODELS.find(x => x.file === 'en-ru-uk.tzf');
            worker.postMessage({ type: 'start', file: m.file, lang: 'en', context: window.__tinyasrGetContext() });
        }""")
        try:
            page.wait_for_function("() => window.__tinyasrLastContext && window.__tinyasrLastContext.kind === 'session'", timeout=15000)
            sctx = page.evaluate("window.__tinyasrLastContext")
            print('[worker] start context:', sctx)
            if not (sctx.get('kind') == 'session' and sctx.get('titleChars') == 10 and sctx.get('descriptionChars') == 8
                    and sctx.get('captionChars') == 8 and abs(sctx.get('score', 0) - 2.0) < 1e-6):
                ok = False
        except Exception as e:
            print('[worker] start context timeout:', e, file=sys.stderr)
            ok = False
        page.evaluate("""() => {
            window.__tinyasrLastContext = null;
            const m = MODELS.find(x => x.file === 'en-ru-uk.tzf');
            worker.postMessage({ type: 'replay', file: m.file, lang: 'en', chunks: [], finish: true, context: window.__tinyasrGetContext() });
        }""")
        try:
            page.wait_for_function("() => window.__tinyasrLastContext && window.__tinyasrLastContext.kind === 'session' && window.__tinyasrLastContext.titleChars === 10", timeout=15000)
            rctx = page.evaluate("window.__tinyasrLastContext")
            print('[worker] replay context:', rctx)
            if not (rctx.get('kind') == 'session' and rctx.get('titleChars') == 10 and rctx.get('descriptionChars') == 8
                    and rctx.get('captionChars') == 8 and abs(rctx.get('score', 0) - 2.0) < 1e-6):
                ok = False
        except Exception as e:
            print('[worker] replay context timeout:', e, file=sys.stderr)
            ok = False
        cleared = page.evaluate("() => { window.__tinyasrSetContext(null); return window.__tinyasrGetContext(); }")
        print('[context] cleared default:', cleared)
        if not (isinstance(cleared, dict) and cleared.get('title') == '' and cleared.get('description') == ''
                and cleared.get('caption') == '' and cleared.get('score') == 0):
            ok = False
        # v1.6.2: simulate an engine failure; the page must stop the session, rebuild the worker and recover.
        page.evaluate("window.__tinyasrSimulateEngineError('RuntimeError: unreachable at simulated capacity_overflow')")
        page.wait_for_function(
            "() => { try { const s = JSON.parse(window.__tinyasrDiagnosticSnapshot()); "
            "return s.page.ready && !s.page.engineDead && !s.page.engineRecovering && s.page.recoveryCount >= 1; } "
            "catch (e) { return false; } }", timeout=30000)
        rs = page.evaluate("JSON.parse(window.__tinyasrDiagnosticSnapshot())")
        rstatus = page.inner_text('#status')
        print(f'[recovery] ready={rs["page"]["ready"]} recoveryCount={rs["page"]["recoveryCount"]} '
              f'lastError={str(rs["engine"]["lastError"])[:70]} status={rstatus[:60]}')
        if not (rs['page']['workerPresent'] and rs['page']['recoveryCount'] >= 1
                and 'simulated capacity_overflow' in str(rs['engine']['lastError'])
                and ('恢复' in rstatus or 'recovered' in rstatus.lower())
                and 'text' not in (rs.get('lastTranscription') or {})):
            ok = False
        # after recovery a normal file transcription must work again with the rebuilt worker (model reloads)
        page.set_input_files('#file', en_wav)
        page.wait_for_function(
            "() => { try { const s = JSON.parse(decodeURIComponent(window.__tinyasrGetLastTranscriptionEncoded())); "
            "return s.state === 'done' && (s.text || '').trim().length > 0; } catch (e) { return false; } }",
            timeout=90000)
        after = page.evaluate("JSON.parse(decodeURIComponent(window.__tinyasrGetLastTranscriptionEncoded()))")
        print(f'[recovery] file transcription after recovery: state={after.get("state")} chars={len(after.get("text") or "")}')
        if not (after.get('state') == 'done' and (after.get('text') or '').strip()):
            ok = False
        # v1.8.7: disabled history did not record the recovery transcription; reload keeps existing history
        print('[history] after recovery with history off: count=%d' % page.evaluate('window.__tinyasrPageHistoryCount()'))
        if page.evaluate('window.__tinyasrPageHistoryCount()') != 2:
            ok = False
        page.reload()
        page.wait_for_function("document.getElementById('status').textContent.includes('准备就绪')", timeout=90000)
        persisted = page.evaluate("""() => {
            const p = document.getElementById('tinyasrHistory');
            return { enabled: window.__tinyasrIsPageHistoryEnabled(), count: window.__tinyasrPageHistoryCount(),
                     hidden: p ? p.hidden : null, rows: p ? p.querySelectorAll('.th-item').length : -1,
                     title: p ? (p.querySelector('.th-title')?.textContent || '') : '' };
        }""")
        print('[history] after reload:', persisted)
        if not (not persisted['enabled'] and persisted['count'] == 2 and persisted['hidden'] is False
                and persisted['rows'] == 2 and persisted['title'] == '转写历史（本机）'):
            ok = False
        cleared = page.evaluate("""() => {
            window.__tinyasrClearPageHistory();
            const p = document.getElementById('tinyasrHistory');
            return { count: window.__tinyasrPageHistoryCount(), stored: localStorage.getItem('tinyasr.pageHistory.v1'),
                     hidden: p ? p.hidden : null, rows: p ? p.querySelectorAll('.th-item').length : -1 };
        }""")
        print('[history] cleared:', cleared)
        if not (cleared['count'] == 0 and cleared['stored'] is None and cleared['hidden'] is True
                and cleared['rows'] == 0):
            ok = False
        # native bridge semantics: enabled from settings, empty state visible; also applies on the English page
        page.evaluate("""() => {
            window.tinyasrAndroid = {
                isPageHistoryEnabled: function () { return true; },
                copyHistoryText: function (t) { window.__historyCopied = t; }
            };
            window.__tinyasrRefreshPageHistory();
        }""")
        native_on = page.evaluate("""() => {
            const p = document.getElementById('tinyasrHistory');
            return { enabled: window.__tinyasrIsPageHistoryEnabled(), hidden: p.hidden,
                     title: p.querySelector('.th-title')?.textContent || '',
                     empty: p.querySelector('.th-empty')?.textContent || '',
                     emptyHidden: p.querySelector('.th-empty')?.hidden };
        }""")
        print('[history] native bridge enabled empty state:', native_on)
        if not (native_on['enabled'] and not native_on['hidden'] and native_on['title'] == '转写历史（本机）'
                and native_on['empty'] == '暂无历史' and not native_on['emptyHidden']):
            ok = False
        context.add_init_script("window.tinyasrAndroid = { isPageHistoryEnabled: function () { return true; }, copyHistoryText: function (t) { window.__historyCopied = t; } };")
        # v1.6.3: English page automated E2E (previously only contract-tested and device-tested manually).
        page.goto(f'http://127.0.0.1:{args.port}/web/index_en.html')
        page.wait_for_function("document.getElementById('status').textContent.startsWith('Ready')", timeout=90000)
        en_checks = page.evaluate("""() => ({
            title: document.title,
            mic: (document.getElementById('mic')?.textContent || '').trim(),
      autoOption: Array.from(document.querySelectorAll('#model option')).some(o => (o.textContent || '').includes('Auto-detect language')),
            charCount: document.getElementById('charCount')?.textContent || '',
            hooks: typeof window.__tinyasrDiagnosticSnapshot === 'function'
                && typeof window.__tinyasrSimulateEngineError === 'function'
                && typeof window.__tinyasrGetTimelineEncoded === 'function',
            historyTitle: document.querySelector('#tinyasrHistory .th-title')?.textContent || '',
            historyEmpty: document.querySelector('#tinyasrHistory .th-empty')?.textContent || '',
            historyVisible: !(document.getElementById('tinyasrHistory')?.hidden),
            cjk: /[\\u4e00-\\u9fff]/.test(document.body.innerText || '')
        })""")
        print('[English-page] ui:', en_checks)
        if not (en_checks.get('title') == 'TinyASR Offline Transcription'
                and 'Start recording' in en_checks.get('mic', '')
                and en_checks.get('autoOption') and en_checks.get('hooks')
                and en_checks.get('historyVisible')
                and en_checks.get('historyTitle') == 'Transcript history (on this device)'
                and en_checks.get('historyEmpty') == 'No history yet'
                and en_checks.get('charCount') == '0 chars'):
            ok = False
        page.set_input_files('#file', en_wav)
        page.wait_for_function(
            "() => { const s = document.getElementById('status').textContent; "
            "return s.startsWith('Done') && /transcribed|faster/.test(s); }", timeout=180000)
        en_plain = page.evaluate('window.__tinyasrGetPlainText()')
        en_tl = page.evaluate('window.__tinyasrTimelineData()')
        en_status = page.locator('#status').inner_text()
        en_snap = page.evaluate("JSON.parse(window.__tinyasrDiagnosticSnapshot())")
        print(f'[English-page] status: {en_status}')
        print(f'[English-page] transcript ({len(en_plain)} chars), segments={en_tl.get("segmentCount")}')
        if not (len(en_plain.strip()) >= 30 and 'hello' in en_plain.lower()
                and en_tl.get('segmentCount', 0) >= 1
                and en_snap.get('transcript', {}).get('chars') == len(en_plain)
                and 'text' not in en_snap.get('transcript', {})):
            ok = False
        # English page recovery: simulate an engine failure, wait for the rebuilt worker, then transcribe again.
        page.evaluate("window.__tinyasrSimulateEngineError('RuntimeError: unreachable at simulated capacity_overflow')")
        page.wait_for_function(
            "() => { try { const s = JSON.parse(window.__tinyasrDiagnosticSnapshot()); "
            "return s.page.ready && !s.page.engineDead && !s.page.engineRecovering && s.page.recoveryCount >= 1; } "
            "catch (e) { return false; } }", timeout=30000)
        en_recovered = page.locator('#status').inner_text()
        print(f'[English-page] recovery status: {en_recovered[:90]}')
        if 'recovered' not in en_recovered.lower():
            ok = False
        # Re-selecting the same fixture must still fire change: clear the file input first.
        page.evaluate("() => { const f = document.getElementById('file'); if (f) f.value = ''; }")
        page.set_input_files('#file', en_wav)
        page.wait_for_function(
            "() => { try { const s = JSON.parse(decodeURIComponent(window.__tinyasrGetLastTranscriptionEncoded())); "
            "return s.state === 'done' && (s.text || '').trim().length >= 30; } catch (e) { return false; } }",
            timeout=90000)
        en_after = page.evaluate("JSON.parse(decodeURIComponent(window.__tinyasrGetLastTranscriptionEncoded()))")
        print(f'[English-page] after recovery: state={en_after.get("state")} chars={len(en_after.get("text") or "")}')
        if not (en_after.get('state') == 'done' and (en_after.get('text') or '').strip()):
            ok = False
        browser.close()
        ok = run_live_detect_tests(pw, args, en_wav, zh_wav) and ok
        ok = run_live_continuous_commit_test(pw, args, zh_wav) and ok
    httpd.shutdown()
    print('E2E_OK' if ok else 'E2E_FAILED')
    return 0 if ok else 1

if __name__ == '__main__':
    sys.exit(main())
