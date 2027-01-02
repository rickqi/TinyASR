#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 TinyASR Android contributors
"""CSP-active Chrome regression test for engine-aware read-aloud labels (v1.8.34).

Serves the checked-in app assets on localhost, leaves the page CSP enabled
(no bypass_csp), blocks and reports every non-local request, and verifies:

  * Chinese UI + lvdou -> 朗读 / 实验 · lvdou, Chinese status, Stop/停止;
  * Chinese UI + Kanti -> Read aloud / experimental · Kanti Tiny, English status;
  * English UI + lvdou -> Read aloud / experimental · lvdou, English status;
  * English UI + Kanti -> Read aloud / experimental · Kanti Tiny, English status;
  * a French transcript still hides the button on both pages;
  * playback, completion and one stop path, plus 412px layout (no overflow/overlap);
  * switching transcript/engine clears a stale status message.

Outputs screenshots and results.json to TINYASR_TTS_LABEL_OUT or
%TEMP%/tinyasr-tts-label-verification. Requires Python Playwright and Chrome.
"""
import json
import os
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from e2e_web_test import Server, make_handler  # noqa: E402

CHROME = os.environ.get("TINYASR_CHROME", r"C:\Program Files\Google\Chrome\Application\chrome.exe")
OUT_DIR = Path(os.environ.get("TINYASR_TTS_LABEL_OUT",
                              os.path.join(tempfile.gettempdir(), "tinyasr-tts-label-verification")))
WEB_DIR = ROOT / "app" / "src" / "main" / "assets" / "web"
MODELS_DIR = ROOT.parent / "tinyasr" / "models"
if not MODELS_DIR.is_dir():
    MODELS_DIR = ROOT / "models"
ZH_SAMPLE = "你好，这是一个离线语音识别测试。今天天气很好，我们一起来测试语音转文字功能。"
EN_SAMPLE = "Hello, this is an offline English speech test. Today the weather is very good."
FR_SAMPLE = "Bonjour, ceci est un texte francais."


def expected(page_lang, engine, active=False):
    """Kanti controls always stay English; lvdou follows the page UI language."""
    english = engine == "kanti" or page_lang == "en"
    model = "Kanti Tiny" if engine == "kanti" else "lvdou"
    if english:
        return {
            "label": "Stop" if active else "Read aloud",
            "sublabel": "experimental · " + model,
            "done": "Offline read-aloud complete",
            "stopped": "Offline read-aloud stopped",
            "playing": "playing sentence",
        }
    return {
        "label": "停止" if active else "朗读",
        "sublabel": "实验 · lvdou",
        "done": "离线朗读完成",
        "stopped": "已停止离线朗读",
        "playing": "正在播放第",
    }


def dom_snapshot(page):
    return page.evaluate("""() => {
      const btn = document.getElementById('transcriptRead');
      const label = btn ? btn.querySelector('.tts-label') : null;
      const model = btn ? btn.querySelector('.tts-model') : null;
      const status = document.getElementById('ttsStatus');
      return {
        label: label ? label.textContent : null,
        sublabel: model ? model.textContent : null,
        modelHidden: model ? model.hidden : null,
        ariaLabel: btn ? btn.getAttribute('aria-label') : null,
        title: btn ? btn.title : null,
        hidden: btn ? !!btn.hidden : null,
        disabled: btn ? !!btn.disabled : null,
        activeClass: btn ? btn.classList.contains('active') : null,
        statusText: status ? status.textContent : null,
        statusHidden: status ? status.hidden : null,
        state: window.__tinyasrTTS.state(),
        plain: typeof window.__tinyasrGetPlainText === 'function' ? window.__tinyasrGetPlainText() : null,
        scriptLang: document.documentElement.lang,
      };
    }""")


def layout_metrics(page):
    return page.evaluate("""() => {
      const rectOf = (e) => { if (!e) return null; const r = e.getBoundingClientRect();
        return {x:r.x,y:r.y,w:r.width,h:r.height,right:r.right,bottom:r.bottom}; };
      const info = document.getElementById('resultInfo');
      const btn = document.getElementById('transcriptRead');
      const copy = document.getElementById('transcriptCopy');
      const count = document.getElementById('charCount');
      const status = document.getElementById('ttsStatus');
      const label = btn.querySelector('.tts-label');
      const model = btn.querySelector('.tts-model');
      const r = {btn:rectOf(btn), copy:rectOf(copy), count:rectOf(count), info:rectOf(info),
                 status:rectOf(status), label:rectOf(label), model:rectOf(model)};
      const overlap = (a,b) => a && b && a.w>0 && b.w>0 && a.x < b.right-1 && b.x < a.right-1 && a.y < b.bottom-1 && b.y < a.bottom-1;
      const cs = getComputedStyle(btn);
      return {
        rects:r, viewport:{w:innerWidth,h:innerHeight},
        btnOverflow:btn.scrollWidth-btn.clientWidth, infoOverflow:info.scrollWidth-info.clientWidth,
        docOverflow:document.documentElement.scrollWidth-innerWidth,
        overlapCopy:overlap(r.btn,r.copy), overlapCount:overlap(r.btn,r.count),
        button:{display:cs.display,whiteSpace:cs.whiteSpace,lineHeight:cs.lineHeight,fontSize:cs.fontSize,minHeight:cs.minHeight,padding:cs.padding},
        label:{display:getComputedStyle(label).display,whiteSpace:getComputedStyle(label).whiteSpace,text:label.textContent},
        model:{display:getComputedStyle(model).display,hidden:model.hidden,whiteSpace:getComputedStyle(model).whiteSpace,text:model.textContent},
        btnInsideInfo: r.btn.x >= r.info.x - 1 && r.btn.right <= r.info.right + 1,
        btnInsideViewport: r.btn.x >= -1 && r.btn.right <= innerWidth + 1,
        labelInsideBtn: r.label.x >= r.btn.x - 1 && r.label.right <= r.btn.right + 1 && r.label.y >= r.btn.y - 1 && r.label.bottom <= r.btn.bottom + 1,
        modelInsideBtn: r.model.x >= r.btn.x - 1 && r.model.right <= r.btn.right + 1 && r.model.y >= r.btn.y - 1 && r.model.bottom <= r.btn.bottom + 1,
        infoInsideViewport: r.info.x >= -1 && r.info.right <= innerWidth + 1,
      };
    }""")


def install_transcript(page, text, lang_hint):
    return page.evaluate("""([text, langHint]) => {
      const out = document.getElementById('out');
      out.classList.remove('empty');
      out.textContent = text;
      window.__tinyasrLastTranscription = langHint === null ? null : {lang: langHint, text: text};
      window.__tinyasrTTS.refresh();
      return {plain: typeof window.__tinyasrGetPlainText === 'function' ? window.__tinyasrGetPlainText() : null};
    }""", [text, lang_hint])


def assert_idle(snap, page_lang, engine, where):
    want = expected(page_lang, engine)
    st = snap["state"]
    model = "Kanti Tiny" if engine == "kanti" else "lvdou"
    assert snap["label"] == want["label"], (where, "label", snap["label"], want["label"])
    assert snap["sublabel"] == want["sublabel"], (where, "sublabel", snap["sublabel"], want["sublabel"])
    assert snap["hidden"] is False and snap["disabled"] is False and snap["modelHidden"] is False, (where, snap)
    assert st.get("engine") == engine and st.get("model") == model and st.get("experimental") is True, (where, st)
    assert st.get("buttonLabel") == want["label"] and st.get("buttonSublabel") == want["sublabel"], (where, st)
    assert want["label"] in snap["ariaLabel"] and model in snap["ariaLabel"], (where, "aria-label", snap["ariaLabel"])
    assert model in snap["title"], (where, "title", snap["title"])
    assert snap["activeClass"] is False, (where, snap)
    if engine == "lvdou":
        assert ("non-commercial" if page_lang == "en" else "非商业") in snap["title"], (where, snap["title"])
    else:
        assert "Apache-2.0" in snap["title"], (where, snap["title"])


def assert_layout(page, where):
    m = layout_metrics(page)
    assert m["btnInsideInfo"] and m["btnInsideViewport"] and m["infoInsideViewport"], (where, m)
    assert m["labelInsideBtn"] and m["modelInsideBtn"], (where, m)
    assert not m["overlapCopy"] and not m["overlapCount"], (where, m)
    assert m["btnOverflow"] <= 1 and m["infoOverflow"] <= 1 and m["docOverflow"] <= 1, (where, m)
    assert m["model"]["hidden"] is False and m["model"]["display"] != "none", (where, m)
    return m


def assert_active(snap, page_lang, engine, where):
    want = expected(page_lang, engine, active=True)
    st = snap["state"]
    model = "Kanti Tiny" if engine == "kanti" else "lvdou"
    assert snap["label"] == want["label"] and snap["sublabel"] == want["sublabel"], (where, snap)
    assert st.get("engine") == engine and st.get("model") == model and st.get("experimental") is True, (where, st)
    assert st.get("buttonLabel") == want["label"] and st.get("buttonSublabel") == want["sublabel"], (where, st)
    assert snap["ariaLabel"].startswith(want["label"]) and model in snap["ariaLabel"], (where, snap["ariaLabel"])
    assert st.get("status") in ("loading", "playing"), (where, st)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    httpd = Server(("127.0.0.1", 0), make_handler(str(WEB_DIR), str(MODELS_DIR)))
    base = "http://127.0.0.1:%d" % httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    from playwright.sync_api import sync_playwright

    results = {"ok": False, "cases": {}, "network": {}, "csp_bypass": False,
               "chrome": CHROME, "viewport": {"width": 412, "height": 915}}
    all_errors, all_blocked, all_requests = [], [], []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=CHROME, headless=True,
                                      args=["--disable-gpu", "--autoplay-policy=no-user-gesture-required"])
        try:
            for page_lang, page_name in [("zh", "index.html"), ("en", "index_en.html")]:
                context = browser.new_context(viewport={"width": 412, "height": 915}, device_scale_factor=1,
                                              bypass_csp=False, locale="zh-CN" if page_lang == "zh" else "en-US")
                page = context.new_page()
                errors, page_errors, blocked_here, requests_here = [], [], [], []

                def handle_route(route, request=None):
                    url = (request.url if request is not None else route.request.url)
                    if url.startswith(base) or url.startswith("blob:") or url.startswith("data:"):
                        route.continue_()
                    else:
                        blocked_here.append(url)
                        route.abort()

                context.route("**/*", handle_route)
                page.on("pageerror", lambda e, arr=page_errors: arr.append(str(e)))
                page.on("console", lambda m, arr=errors: arr.append(m.type + ": " + m.text) if m.type == "error" else None)
                page.on("request", lambda r, arr=requests_here: arr.append(r.url))
                page.goto(base + "/web/" + page_name, wait_until="load", timeout=30000)
                deadline = time.time() + 15
                while time.time() < deadline and not page.evaluate(
                        "!!(window.__tinyasrTTS && document.getElementById('transcriptRead') "
                        "&& document.querySelector('#transcriptRead .tts-model'))"):
                    time.sleep(0.05)
                boot = dom_snapshot(page)
                assert boot["state"]["buttonHidden"] is True, (page_lang, "initial hidden", boot)
                assert boot["state"]["model"] == "" and boot["state"]["buttonSublabel"] == "", (page_lang, boot)
                assert boot["state"]["experimental"] is True, (page_lang, boot)
                assert boot["scriptLang"].lower().startswith(page_lang), (page_lang, boot["scriptLang"])

                key = page_lang + "-page"
                results["cases"][key] = {"page": page_name, "lang": boot["scriptLang"], "boot": boot, "combos": {}}

                # A non-Chinese/non-English language must stay hidden and show the unsupported tooltip.
                install_transcript(page, FR_SAMPLE, "fr")
                time.sleep(0.05)
                fr = dom_snapshot(page)
                assert fr["hidden"] is True and fr["sublabel"] == "" and fr["state"].get("engine") == "", (key, fr)
                wanted_unsupported = "Chinese or English" if page_lang == "en" else "仅支持中文或英文"
                assert wanted_unsupported in fr["title"], (key, fr["title"])
                results["cases"][key]["french"] = {"hidden": fr["hidden"], "engine": fr["state"].get("engine"), "title": fr["title"]}

                for text_lang, engine, text, lang_hint in [
                    ("zh", "lvdou", ZH_SAMPLE, "zh"),
                    ("en", "kanti", EN_SAMPLE, "en"),
                ]:
                    combo_key = page_lang + "-page/" + text_lang + "-transcript"
                    install_transcript(page, text, lang_hint)
                    time.sleep(0.1)
                    snap = dom_snapshot(page)
                    assert snap["plain"] and snap["plain"].strip() == text, (combo_key, snap["plain"])
                    # Switching engine/transcript must clear the previous engine's completion message.
                    assert snap["statusText"] == "" and snap["statusHidden"] is True, (combo_key, "stale status", snap["statusText"])
                    assert_idle(snap, page_lang, engine, combo_key)
                    layout = assert_layout(page, combo_key)
                    page.screenshot(path=str(OUT_DIR / ("%s-%s-%s-idle.png" % (page_lang, text_lang, engine))), full_page=True)
                    results["cases"][key]["combos"][combo_key] = {
                        "idle": {"label": snap["label"], "sublabel": snap["sublabel"], "engine": snap["state"]["engine"],
                                 "model": snap["state"]["model"], "experimental": snap["state"]["experimental"],
                                 "ariaLabel": snap["ariaLabel"], "title": snap["title"]},
                        "layout": {"button": layout["rects"]["btn"], "label": layout["rects"]["label"],
                                   "model": layout["rects"]["model"], "btnOverflow": layout["btnOverflow"],
                                   "infoOverflow": layout["infoOverflow"], "docOverflow": layout["docOverflow"],
                                   "overlapCopy": layout["overlapCopy"], "overlapCount": layout["overlapCount"]},
                    }

                    # Single-sentence playback: collect every status message and the active/done labels.
                    page.locator("#transcriptRead").click()
                    started = time.time()
                    deadline = started + 75
                    statuses, active_snap, playing_snap, done_snap = [], None, None, None
                    while time.time() < deadline:
                        snap = dom_snapshot(page)
                        st = snap["state"]
                        text_status = snap["statusText"] or ""
                        if text_status and (not statuses or statuses[-1] != text_status):
                            statuses.append(text_status)
                        if st["active"]:
                            if active_snap is None:
                                assert_active(snap, page_lang, engine, combo_key)
                                active_snap = snap
                            if expected(page_lang, engine)["playing"] in text_status and playing_snap is None:
                                playing_snap = snap
                                assert_active(snap, page_lang, engine, combo_key + " playing")
                                page.screenshot(path=str(OUT_DIR / ("%s-%s-%s-active.png" % (page_lang, text_lang, engine))), full_page=True)
                        elif st.get("sentenceTotal", 0) > 0 and st.get("status") == "idle" and statuses:
                            done_snap = snap
                            break
                        time.sleep(0.05)
                    assert active_snap is not None, (combo_key, "never active", statuses)
                    assert playing_snap is not None, (combo_key, "never saw playing status", statuses)
                    assert done_snap is not None, (combo_key, "did not complete", statuses)
                    want = expected(page_lang, engine)
                    assert want["done"] in done_snap["statusText"], (combo_key, done_snap["statusText"])
                    assert done_snap["label"] == want["label"] and done_snap["sublabel"] == want["sublabel"], (combo_key, done_snap)
                    assert done_snap["state"]["status"] == "idle" and done_snap["state"]["active"] is False, (combo_key, done_snap["state"])
                    if page_lang == "en" or engine == "kanti":
                        assert all(not any("\u4e00" <= ch <= "\u9fff" for ch in s) for s in statuses), (combo_key, "expected English status", statuses)
                    else:
                        assert all(any("\u4e00" <= ch <= "\u9fff" for ch in s) for s in statuses), (combo_key, "expected Chinese status", statuses)
                    results["cases"][key]["combos"][combo_key]["playback"] = {
                        "elapsed_sec": round(time.time() - started, 3), "statuses": statuses,
                        "activeLabel": active_snap["label"], "activeSublabel": active_snap["sublabel"],
                        "doneLabel": done_snap["label"], "doneSublabel": done_snap["sublabel"],
                        "doneStatus": done_snap["statusText"], "sentences": done_snap["state"]["sentenceTotal"],
                    }

                    # Stop path on the key case (Chinese UI + English Kanti) must report English.
                    if page_lang == "zh" and engine == "kanti":
                        page.locator("#transcriptRead").click()
                        deadline = time.time() + 30
                        while time.time() < deadline:
                            st = page.evaluate("window.__tinyasrTTS.state()")
                            if st.get("active") is True and st.get("audioContextState") == "running":
                                break
                            time.sleep(0.05)
                        else:
                            raise AssertionError((combo_key, "stop path never active"))
                        ns = dom_snapshot(page)
                        assert_active(ns, page_lang, engine, combo_key + " stop-path active")
                        page.locator("#transcriptRead").click()
                        deadline = time.time() + 15
                        while time.time() < deadline:
                            st = page.evaluate("window.__tinyasrTTS.state()")
                            if st.get("active") is False and st.get("status") == "idle":
                                break
                            time.sleep(0.05)
                        else:
                            raise AssertionError((combo_key, "stop path never stopped"))
                        time.sleep(0.05)
                        ns = dom_snapshot(page)
                        assert want["stopped"] in ns["statusText"], (combo_key, "stopped status", ns["statusText"])
                        assert_idle(ns, page_lang, engine, combo_key + " stopped")
                        results["cases"][key]["combos"][combo_key]["stop"] = {
                            "status": ns["statusText"], "label": ns["label"], "sublabel": ns["sublabel"],
                            "engine": ns["state"]["engine"], "model": ns["state"]["model"],
                        }

                assert not blocked_here, (page_lang, "external requests attempted", blocked_here)
                assert not page_errors, (page_lang, "page errors", page_errors)
                results["cases"][key]["console_errors"] = errors
                results["cases"][key]["request_count"] = len(requests_here)
                results["cases"][key]["blocked"] = blocked_here
                all_errors.extend(page_errors)
                all_blocked.extend(blocked_here)
                all_requests.extend(requests_here)
                context.close()
            results["network"] = {"requests": len(all_requests), "blocked": all_blocked, "page_errors": all_errors}
            results["ok"] = True
        finally:
            browser.close()
            httpd.shutdown()
            httpd.server_close()

    (OUT_DIR / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    for key, case in results["cases"].items():
        for combo, data in case["combos"].items():
            print("%-30s idle=%s / %s | done=%s | %s" % (
                combo, data["idle"]["label"], data["idle"]["sublabel"], data["playback"]["doneLabel"],
                data["playback"]["doneStatus"]))
    print("network requests=%d blocked=%d page_errors=%d console_errors=%d" % (
        len(all_requests), len(all_blocked), len(all_errors),
        sum(len(v["console_errors"]) for v in results["cases"].values())))
    print("BROWSER_TTS_LABELS_OK cases=4 languages=zh/en engines=lvdou/kanti network_requests=%d output=%s"
          % (len(all_requests), OUT_DIR))
    return 0


if __name__ == "__main__":
    sys.exit(main())
