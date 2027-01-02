#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 TinyASR Android contributors
"""Repeatable offline verification of the experimental Chinese/English read-aloud.

Requires a debuggable APK (WebView DevTools) and an Android 15 emulator. The check
temporarily enables airplane mode and disables Wi-Fi/mobile data, installs the APK
without clearing app data, opens the local WebView page, and verifies:
  - the TTS assets load only from same-origin /web/tts/ local URLs;
  - Chinese lvdou-tts and English Kanti Tiny both synthesize non-silent 24 kHz PCM;
  - the read-aloud button appears for Chinese/English transcripts (and is hidden
    for another Latin-script language), with the page-language label;
  - WebAudio playback finishes a two-sentence transcript and can be stopped for
    both Chinese (lvdou) and English (Kanti) transcripts;
  - no Android permission was added (enforced by check_apk.py separately).
Network settings are restored in the finally block; an externally started emulator
is left running. This is an optional emulator check, not part of the default CI.
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from android_font_scale_check import FontScaleCheck, PACKAGE  # noqa: E402

SAMPLE = "你好，这是一个离线语音识别测试。今天天气很好，我们一起来测试语音转文字功能。"
EN_SAMPLE = "Hello, this is an offline English speech test. Today the weather is very good."
FR_SAMPLE = "Bonjour, ceci est un texte francais."
TTS_SCRIPT = "window.__tinyasrTTS"


class OfflineTtsCheck(FontScaleCheck):
    def log(self, message):
        print("[ttscheck] " + message, flush=True)

    def eval_json(self, expression, where, timeout=15, user_gesture=False):
        reply = self.devtools_evaluate(expression, timeout=timeout, user_gesture=user_gesture)
        try:
            value = reply["result"]["result"]["value"]
        except (KeyError, TypeError):
            raise RuntimeError("%s: unexpected Runtime.evaluate reply: %r" % (where, reply))
        if isinstance(value, str):
            try:
                return json.loads(value)
            except Exception:
                raise RuntimeError("%s: non-JSON probe value: %r" % (where, value[:300]))
        return value

    def read_state(self, where):
        state = self.eval_json("JSON.stringify(%s.state())" % TTS_SCRIPT, where)
        if not isinstance(state, dict):
            raise RuntimeError("%s: TTS state is not an object: %r" % (where, state))
        return state

    def wait_state(self, predicate, where, timeout=None):
        deadline = time.time() + (timeout or self.args.timeout)
        last = None
        while time.time() < deadline:
            last = self.read_state(where)
            if predicate(last):
                return last
            time.sleep(0.5)
        raise RuntimeError("%s: timed out; last state=%r" % (where, last))

    def wait_tts_api(self, timeout):
        deadline = time.time() + timeout
        last = None
        while time.time() < deadline:
            try:
                info = self.eval_json(
                    "JSON.stringify(%s && window.LvdouTTS && window.KantiTTS ? "
                    "{lang: document.documentElement.lang || '', "
                    "state: %s.state()} : null)" % (TTS_SCRIPT, TTS_SCRIPT),
                    "waiting for offline TTS UI", timeout=10)
                if isinstance(info, dict):
                    return info
            except Exception as e:
                last = str(e)
            time.sleep(1)
        raise RuntimeError("offline TTS UI did not become available: %s" % last)

    def launch_app(self):
        rc, out = self.adb_cmd("shell", "am", "force-stop", PACKAGE, timeout=20)
        if rc != 0:
            raise RuntimeError("force-stop failed: " + out[-300:])
        rc, out = self.adb_cmd("shell", "am", "start", "-W", "-n",
                               PACKAGE + "/.MainActivity", timeout=60)
        if rc != 0:
            raise RuntimeError("am start failed: " + out[-400:])
        self.log("started app offline: " + " | ".join(out.splitlines()[:4]))

    def set_transcript(self, text, where, lang=None):
        js_text = json.dumps(text, ensure_ascii=False)
        js_lang = json.dumps(lang) if lang else "null"
        expression = (
            "(function(t,l){var o=document.getElementById('out'); if(!o) throw new Error('no #out'); "
            "o.innerHTML=''; var d=document.createElement('div'); d.textContent=t; o.appendChild(d); "
            "window.__tinyasrLastTranscription = l ? {state:'done', lang:l, text:t, timeline:null, error:''} : null; "
            "window.__tinyasrTTS.refresh(); return JSON.stringify(window.__tinyasrTTS.state());})(%s,%s)"
            % (js_text, js_lang))
        state = self.eval_json(expression, where)
        self.log("%s: buttonHidden=%s buttonDisabled=%s label=%r engine=%r"
                 % (where, state.get("buttonHidden"), state.get("buttonDisabled"),
                    state.get("buttonLabel"), state.get("engine")))
        return state

    def wait_probe(self, where, timeout=30):
        deadline = time.time() + timeout
        last = None
        while time.time() < deadline:
            last = self.eval_json("JSON.stringify(window.__ttsProbe || null)", where)
            if isinstance(last, dict):
                return last
            time.sleep(0.4)
        raise RuntimeError("%s: TTS probe timed out; last=%r" % (where, last))

    def synthesize_probe(self, text, where, timeout=60):
        expression = (
            "(function(){window.__ttsProbe=null; (async function(){try{var s=await %s.synthesize(%s);"
            "window.__ttsProbe={ok:true,stats:s};}catch(e){window.__ttsProbe={ok:false,error:String(e)}}})(); "
            "return 'started';})()" % (TTS_SCRIPT, json.dumps(text, ensure_ascii=False)))
        self.eval_json("JSON.stringify(%s)" % expression, where)
        probe = self.wait_probe(where, timeout=timeout)
        if not probe.get("ok"):
            raise RuntimeError("%s synthesis failed: %r" % (where, probe))
        return probe.get("stats") or {}

    def run(self):
        if not self.device_online():
            if self.args.avd:
                self.start_emulator()
            else:
                raise RuntimeError("no emulator online; start one or pass --avd")
        self.enable_offline_isolation()
        rc, out = self.adb_cmd("install", "-r", "-d", self.args.apk, timeout=180)
        if rc != 0 or "Success" not in out:
            raise RuntimeError("adb install failed: " + out[-600:])
        self.read_version()
        self.log("installed APK offline (app data preserved; TTS assets are inside the APK)")
        self.launch_app()
        info = self.wait_tts_api(self.args.timeout)
        lang = info.get("lang", "")
        def expected_ui(engine):
            """The Kanti button/status stay English in any UI; lvdou follows the page."""
            english = engine == "kanti" or lang.lower().startswith("en")
            if english:
                return {"label": "Read aloud", "stop": "Stop",
                        "done": "Offline read-aloud complete",
                        "sub": "experimental · " + ("Kanti Tiny" if engine == "kanti" else "lvdou")}
            return {"label": "朗读", "stop": "停止", "done": "离线朗读完成", "sub": "实验 · lvdou"}

        def assert_idle_controls(state, engine, where):
            want = expected_ui(engine)
            if (state.get("buttonLabel") != want["label"] or state.get("buttonSublabel") != want["sub"]
                    or state.get("engine") != engine or state.get("model") != ("Kanti Tiny" if engine == "kanti" else "lvdou")
                    or state.get("experimental") is not True):
                raise RuntimeError("%s expected idle controls %r; got %r" % (where, want, state))

        def assert_active_controls(state, engine, where):
            want = expected_ui(engine)
            if (state.get("buttonLabel") != want["stop"] or state.get("buttonSublabel") != want["sub"]
                    or state.get("engine") != engine or state.get("model") != ("Kanti Tiny" if engine == "kanti" else "lvdou")
                    or state.get("experimental") is not True):
                raise RuntimeError("%s expected active controls %r; got %r" % (where, want, state))

        self.log("WebView page language=%r labels: lvdou=%r en-kanti=%r"
                 % (lang, expected_ui("lvdou")["label"], expected_ui("kanti")["label"]))

        initial = self.read_state("initial TTS state")
        if initial["buttonHidden"] is not True:
            raise RuntimeError("read button should be hidden without transcript: %r" % initial)
        if self.eval_json("JSON.stringify(%s.hasChinese('hello world'))" % TTS_SCRIPT,
                          "ASCII-only guard"):
            raise RuntimeError("ASCII-only text must not be treated as Chinese")
        if not self.eval_json("JSON.stringify(%s.hasChinese('你好 hello'))" % TTS_SCRIPT,
                              "Chinese guard"):
            raise RuntimeError("mixed Chinese/English text should be accepted")
        if not self.eval_json("JSON.stringify(%s.hasEnglish('Hello world'))" % TTS_SCRIPT,
                              "English guard"):
            raise RuntimeError("English text should be accepted by hasEnglish")
        if self.eval_json("JSON.stringify(%s.hasEnglish('你好'))" % TTS_SCRIPT,
                          "English guard negative"):
            raise RuntimeError("Chinese-only text must not be treated as English")

        # Chinese transcript -> lvdou button.
        state = self.set_transcript(SAMPLE, "Chinese transcript", "zh")
        if state["buttonHidden"] is not False or state["buttonDisabled"] is not False:
            raise RuntimeError("Chinese transcript did not enable read button: %r" % state)
        assert_idle_controls(state, "lvdou", "Chinese transcript")
        # English transcript -> Kanti button; Kanti controls stay English in a Chinese UI.
        state = self.set_transcript(EN_SAMPLE, "English transcript", "en")
        if state["buttonHidden"] is not False or state["buttonDisabled"] is not False:
            raise RuntimeError("English transcript did not enable read button: %r" % state)
        assert_idle_controls(state, "kanti", "English transcript")
        # Another Latin-script language must stay unsupported.
        state = self.set_transcript(FR_SAMPLE, "French transcript", "fr")
        if state["buttonHidden"] is not True or state.get("engine"):
            raise RuntimeError("non-English Latin-script transcript must hide read button: %r" % state)

        # Offline synthesis: Chinese lvdou, then English Kanti.
        cn_stats = self.synthesize_probe(SAMPLE, "offline Chinese synthesis", timeout=60)
        self.log("offline Chinese synthesis: engine=%s samples=%s duration=%.3fs rms=%.4f peak=%.4f synthMs=%s reading=%r"
                 % (cn_stats.get("engine"), cn_stats.get("samples"), cn_stats.get("durationSec", 0),
                    cn_stats.get("rms", 0), cn_stats.get("peak", 0), cn_stats.get("synthMs"),
                    (cn_stats.get("reading") or "")[:120]))
        if cn_stats.get("engine") != "lvdou" or cn_stats.get("sampleRate") != 24000 or not (cn_stats.get("samples", 0) > 48000):
            raise RuntimeError("unexpected Chinese synthesized audio format: %r" % cn_stats)
        if not (cn_stats.get("rms", 0) > 0.005 and cn_stats.get("peak", 0) > 0.05
                and cn_stats.get("peak", 0) <= 1.0001 and cn_stats.get("activeRatio", 0) > 0.2):
            raise RuntimeError("Chinese synthesized PCM is silent or invalid: %r" % cn_stats)

        en_stats = self.synthesize_probe(EN_SAMPLE, "offline English synthesis", timeout=60)
        self.log("offline English synthesis: engine=%s samples=%s duration=%.3fs rms=%.4f peak=%.4f active=%.3f synthMs=%s"
                 % (en_stats.get("engine"), en_stats.get("samples"), en_stats.get("durationSec", 0),
                    en_stats.get("rms", 0), en_stats.get("peak", 0), en_stats.get("activeRatio", 0),
                    en_stats.get("synthMs")))
        if en_stats.get("engine") != "kanti" or en_stats.get("sampleRate") != 24000:
            raise RuntimeError("unexpected English synthesized audio format: %r" % en_stats)
        if en_stats.get("samples") != 116736:
            raise RuntimeError("English Kanti sample count differs from the deterministic reference: %r" % en_stats)
        if not (en_stats.get("rms", 0) > 0.005 and en_stats.get("peak", 0) > 0.05
                and en_stats.get("peak", 0) <= 1.0001 and en_stats.get("activeRatio", 0) > 0.2):
            raise RuntimeError("English synthesized PCM is silent or invalid: %r" % en_stats)

        resources = self.eval_json(
            "JSON.stringify(performance.getEntriesByType('resource').map(function(e){return e.name;})"
            ".filter(function(n){return n.indexOf('/tts/') >= 0;}))", "TTS resource audit")
        tts_resources = sorted(set(r.split("/web/")[-1] for r in (resources or [])))
        self.log("TTS resources loaded locally: " + json.dumps(tts_resources, ensure_ascii=False))
        required = {"tts/engine.js", "tts/kanti-client.js", "tts/read-aloud.js",
                    "tts/lvdou.wasm", "tts/lvdou.lvd", "tts/g2p.wasm", "tts/g2p-dict.zg2u",
                    "tts/kanti/index.js", "tts/kanti/core.js", "tts/kanti/voice.js"}
        local_prefix = "https://appassets.androidplatform.net/web/tts/"
        if not required.issubset(set(tts_resources)) or any(not r.startswith(local_prefix)
                                                            for r in (resources or [])):
            raise RuntimeError("TTS resources are not all same-origin local: %r" % tts_resources)

        def playback_case(label, text, metadata_lang, engine):
            state = self.set_transcript(text, label + " transcript", metadata_lang)
            if state.get("engine") != engine or state.get("buttonHidden") is not False:
                raise RuntimeError("%s transcript not routed to %s: %r" % (label, engine, state))
            assert_idle_controls(state, engine, label + " transcript")
            started = time.time()
            self.eval_json("(function(){%s.play(); return JSON.stringify(%s.state());})()"
                           % (TTS_SCRIPT, TTS_SCRIPT), label + " start playback", user_gesture=True)
            active = self.wait_state(
                lambda s: s.get("active") is True and s.get("audioContextState") == "running",
                label + " playback active", timeout=20)
            self.log("%s playback active: status=%s engine=%s sentence=%s/%s audioContext=%s"
                     % (label, active.get("status"), active.get("engine"), active.get("sentenceIndex"),
                        active.get("sentenceTotal"), active.get("audioContextState")))
            if active.get("engine") != engine:
                raise RuntimeError("%s playback used unexpected engine: %r" % (label, active))
            assert_active_controls(active, engine, label + " active playback")
            done = self.wait_state(
                lambda s: s.get("status") == "idle" and s.get("sentenceTotal") == 2,
                label + " playback completion", timeout=self.args.timeout + 30)
            status_text = self.eval_json(
                "JSON.stringify((document.getElementById('ttsStatus')||{}).textContent||'')", label + " done status text")
            self.log("%s playback finished in %.2fs; engine=%s sentence=%s/%s status=%r"
                     % (label, time.time() - started, done.get("engine"), done.get("sentenceIndex"),
                        done.get("sentenceTotal"), status_text))
            if not isinstance(status_text, str) or expected_ui(engine)["done"] not in status_text:
                raise RuntimeError("%s playback did not report completion: %r" % (label, status_text))
            if done.get("sentenceTotal") != 2 or done.get("sentenceIndex") != 2:
                raise RuntimeError("%s unexpected sentence progress after playback: %r" % (label, done))
            assert_idle_controls(done, engine, label + " completed playback")
            self.log("%s labels verified idle=%r/%r active=%r/%r done=%r"
                     % (label, expected_ui(engine)["label"], expected_ui(engine)["sub"],
                        expected_ui(engine)["stop"], expected_ui(engine)["sub"], expected_ui(engine)["done"]))

            # Stop path: start again, then stop while active.
            self.eval_json("(function(){%s.play(); return JSON.stringify(%s.state());})()"
                           % (TTS_SCRIPT, TTS_SCRIPT), label + " start second playback", user_gesture=True)
            self.wait_state(lambda s: s.get("active") is True and s.get("audioContextState") == "running"
                            and s.get("engine") == engine, label + " second playback active", timeout=20)
            self.eval_json("(function(){%s.stop(); return JSON.stringify(%s.state());})()"
                           % (TTS_SCRIPT, TTS_SCRIPT), label + " stop playback")
            stopped = self.wait_state(lambda s: s.get("active") is False and s.get("status") == "idle",
                                      label + " stopped state", timeout=10)
            assert_idle_controls(stopped, engine, label + " stopped playback")
            self.log("%s stop verified: engine=%s audioContext=%s label=%r/%r"
                     % (label, stopped.get("engine"), stopped.get("audioContextState"),
                        stopped.get("buttonLabel"), stopped.get("buttonSublabel")))
            return time.time() - started

        cn_play_s = playback_case("Chinese", SAMPLE, "zh", "lvdou")
        en_play_s = playback_case("English", EN_SAMPLE, "en", "kanti")

        self.log("offline TTS check complete: version=%s(%s) lang=%s cn_play_ms=%d en_play_ms=%d"
                 % (self.version_name, self.version_code, lang, int(cn_play_s * 1000), int(en_play_s * 1000)))
        return ("ANDROID_TTS_OFFLINE_OK package=%s serial=%s version=%s(%s) sampleRate=24000 "
                "samples=%s duration=%.3f rms=%.4f peak=%.4f en_samples=%s en_duration=%.3f en_rms=%.4f en_peak=%.4f "
                "sentences=2+2 cn_play_ms=%d en_play_ms=%d "
                "resources=%s offline=airplane_mode_on=1"
                % (PACKAGE, self.serial, self.version_name, self.version_code, cn_stats.get("samples"),
                   cn_stats.get("durationSec", 0), cn_stats.get("rms", 0), cn_stats.get("peak", 0),
                   en_stats.get("samples"), en_stats.get("durationSec", 0), en_stats.get("rms", 0),
                   en_stats.get("peak", 0), int(cn_play_s * 1000), int(en_play_s * 1000),
                   ",".join(tts_resources)))

def build_parser():
    ap = argparse.ArgumentParser(description="TinyASR Android repeatable offline minimal TTS check "
                                             "(uses WebView DevTools; non-default emulator check)")
    ap.add_argument("--apk", required=True, help="debuggable test APK path")
    ap.add_argument("--avd", default="", help="AVD name; start a headless emulator if none is online")
    ap.add_argument("--serial", default="", help="existing emulator serial (for example emulator-5554)")
    ap.add_argument("--sdk", default="")
    ap.add_argument("--adb", default="")
    ap.add_argument("--emulator", default="")
    ap.add_argument("--boot-timeout", type=int, default=180)
    ap.add_argument("--timeout", type=int, default=45)
    ap.add_argument("--keep-emulator", action="store_true")
    return ap


def main():
    args = build_parser().parse_args()
    checker = OfflineTtsCheck(args)
    checker.failed = True
    try:
        result = checker.run()
        checker.failed = False
        print(result, flush=True)
        return 0
    except Exception as e:
        print("ANDROID_TTS_OFFLINE_FAILED: %s" % e, file=sys.stderr, flush=True)
        return 1
    finally:
        try:
            checker.adb_cmd("shell", "am", "force-stop", PACKAGE, timeout=20)
        except Exception:
            pass
        try:
            checker.restore_network_state()
        except Exception as e:
            print("TTS_CLEANUP_WARNING: restore network: %s" % e, file=sys.stderr, flush=True)
        try:
            checker.stop_emulator()
        except Exception as e:
            print("TTS_CLEANUP_WARNING: stop emulator: %s" % e, file=sys.stderr, flush=True)


if __name__ == "__main__":
    sys.exit(main())
