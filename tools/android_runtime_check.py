#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 TinyASR Android contributors
"""Repeatable AVD runtime check: real model download -> offline cache reuse ->
-no-audio native AudioRecord fallback.

The check is intentionally an emulator-only integration test. It reuses the native
UI helpers from android_smoke.py and performs these steps on a dedicated test AVD:

  1. starts a temporary local 204 captive-portal probe, roots adbd, connects the
     emulator's AndroidWifi and waits until the default network advertises
     INTERNET + VALIDATED + NOT_SUSPENDED;
  2. installs the APK, clears app data, grants RECORD_AUDIO and POST_NOTIFICATIONS,
     skips onboarding, and waits for the three base components to be really
     downloaded and SHA-256 verified against model-manifest.json;
  3. records once with the native fallback (silence), stops it so the page's
     fallback selects the default English model, and waits for the real
     en-ru-uk.tzf.gz download + verification;
  4. disables Wi-Fi, force-stops/relaunches the app while offline, verifies the
     three base components are cache hits, records/stops offline, and verifies
     `cache hit: en-ru-uk.tzf.gz` and `Done: English`;
  5. checks the native fallback markers (openMic NotReadableError -> AudioRecord
     started/streaming/stopped) and that the package did not crash.

The script mutates the test AVD: adb root, captive-portal settings, Wi-Fi state,
app data (pm clear) and models. It restores the original captive-portal settings
and Wi-Fi enabled state and stops an emulator it started. Do not point it at a
shared or physical device. Actual model downloads require working host network
access to hf-mirror.com/huggingface.co. The AVD must be silent (-no-audio) to
exercise the native fallback.
"""
import argparse
import http.client
import json
import os
import re
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from android_smoke import ACTIVITY, MAIN_URL, PACKAGE, Smoke  # noqa: E402


BASE_MODELS = ["tinypar.tpar.gz", "silero_vad.onnx.gz", "tinylid.bin.gz"]
LANGUAGE_MODEL = "en-ru-uk.tzf.gz"


class ProbeHandler(BaseHTTPRequestHandler):
    def _reply(self):
        self.server.hits += 1
        self.send_response(204)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        self._reply()

    def do_HEAD(self):
        self._reply()

    def log_message(self, fmt, *args):
        pass


class RuntimeCheck(Smoke):
    def __init__(self, args):
        super().__init__(args)
        self.failed = False
        self.probe_server = None
        self.probe_thread = None
        self.probe_port = None
        self.orig_portal_http = None
        self.orig_portal_https = None
        self.orig_wifi_on = None
        self.rooted = False

    def log(self, message):
        print("[runtime] " + message, flush=True)

    def raw_log(self):
        rc, out = self.adb_cmd("logcat", "-d", "-v", "time", "-s", "TinyASR:I", timeout=25)
        return out if rc == 0 else ""

    def save_log(self, name):
        if not self.args.log_dir:
            return
        d = Path(self.args.log_dir)
        d.mkdir(parents=True, exist_ok=True)
        (d / name).write_text(self.raw_log() + "\n", encoding="utf-8")

    def setting_get(self, key):
        rc, out = self.adb_cmd("shell", "settings", "get", "global", key, timeout=15)
        if rc != 0:
            return "null"
        lines = [x.strip() for x in out.splitlines() if x.strip()]
        return lines[-1] if lines else "null"

    @staticmethod
    def manifest_expected():
        root = Path(__file__).resolve().parent.parent
        data = json.loads((root / "app/src/main/assets/model-manifest.json").read_text(encoding="utf-8"))
        files = data["files"]
        out = {}
        for name in BASE_MODELS + [LANGUAGE_MODEL]:
            entry = files[name]
            out[name] = {"size": int(entry["size"]), "sha256": str(entry["sha256"])}
        return out

    def start_probe(self):
        self.probe_server = ThreadingHTTPServer(("0.0.0.0", 0), ProbeHandler)
        self.probe_server.hits = 0
        self.probe_port = self.probe_server.server_address[1]
        self.probe_thread = threading.Thread(target=self.probe_server.serve_forever, daemon=True)
        self.probe_thread.start()
        conn = http.client.HTTPConnection("127.0.0.1", self.probe_port, timeout=5)
        conn.request("GET", "/generate_204")
        resp = conn.getresponse()
        resp.read()
        conn.close()
        if resp.status != 204:
            raise RuntimeError("local 204 probe returned HTTP %s" % resp.status)
        self.log("local 204 probe ready on port %d" % self.probe_port)

    def stop_probe(self):
        if self.probe_server is not None:
            try:
                self.probe_server.shutdown()
                self.probe_server.server_close()
            except Exception:
                pass
            self.probe_server = None
        if self.probe_thread is not None:
            try:
                self.probe_thread.join(timeout=3)
            except Exception:
                pass
            self.probe_thread = None

    def wait_validated_network(self, timeout):
        deadline = time.time() + timeout
        last = ""
        while time.time() < deadline:
            rc, out = self.adb_cmd("shell", "dumpsys", "connectivity", timeout=25)
            last = out
            other = "\n".join(x for x in out.splitlines()
                              if any(k in x for k in ("Active default network:",
                                                      "NetworkAgentInfo{network{",
                                                      "partialConnectivity", "VALIDATED")))
            if rc == 0 and other:
                last = other
            for line in out.splitlines():
                if "NetworkAgentInfo{network{" not in line:
                    continue
                if all(k in line for k in ("INTERNET", "VALIDATED", "NOT_SUSPENDED")):
                    self.log("validated default network: " + line.split(" Capabilities:")[0][:120])
                    return line
            time.sleep(2)
        raise RuntimeError("timed out waiting for INTERNET+VALIDATED+NOT_SUSPENDED after %ss; probe hits=%s; %s"
                           % (timeout, getattr(self.probe_server, "hits", "?"), last[-700:]))

    def setup_network(self):
        self.orig_portal_http = self.setting_get("captive_portal_http_url")
        self.orig_portal_https = self.setting_get("captive_portal_https_url")
        self.orig_wifi_on = self.setting_get("wifi_on")
        self.log("original captive_portal_http_url=%r captive_portal_https_url=%r wifi_on=%r"
                 % (self.orig_portal_http, self.orig_portal_https, self.orig_wifi_on))
        self.start_probe()
        url = "http://10.0.2.2:%d/generate_204" % self.probe_port
        self.adb_cmd("shell", "settings", "put", "global", "captive_portal_http_url", url, timeout=20)
        self.adb_cmd("shell", "settings", "put", "global", "captive_portal_https_url", url, timeout=20)
        self.log("rooting adbd for Wi-Fi control")
        rc, out = self.adb_cmd("root", timeout=20)
        if "cannot run as root" in out.lower():
            raise RuntimeError("adb root failed: " + out[-400:])
        self.wait_device(30)
        self.rooted = True
        self.adb_cmd("shell", "cmd", "wifi", "set-wifi-enabled", "disabled", timeout=25)
        time.sleep(2)
        self.adb_cmd("shell", "cmd", "wifi", "set-wifi-enabled", "enabled", timeout=25)
        time.sleep(2)
        self.adb_cmd("shell", "cmd", "wifi", "connect-network", "AndroidWifi", "open", timeout=30)
        self.wait_validated_network(min(90, max(30, self.args.timeout + 30)))

    def restore_network(self):
        for key, value in (("captive_portal_http_url", self.orig_portal_http),
                           ("captive_portal_https_url", self.orig_portal_https)):
            if value is None:
                continue
            try:
                if value == "null":
                    self.adb_cmd("shell", "settings", "delete", "global", key, timeout=15)
                else:
                    self.adb_cmd("shell", "settings", "put", "global", key, value, timeout=15)
            except Exception as e:
                self.log("WARN could not restore %s: %s" % (key, e))
        if self.orig_wifi_on in ("0", "1"):
            try:
                enable = "enabled" if self.orig_wifi_on == "1" else "disabled"
                self.adb_cmd("shell", "cmd", "wifi", "set-wifi-enabled", enable, timeout=20)
                if enable == "enabled":
                    time.sleep(1)
                    self.adb_cmd("shell", "cmd", "wifi", "connect-network", "AndroidWifi", "open", timeout=20)
            except Exception as e:
                self.log("WARN could not restore Wi-Fi state: %s" % e)
        # SettingsProvider commits asynchronously and emulator shutdown drops unflushed
        # writes; sync and read back so a --avd run does not leak the test-only portal URL.
        time.sleep(4)
        try:
            self.adb_cmd("shell", "sync", timeout=15)
            time.sleep(1)
            readback = (self.setting_get("captive_portal_http_url"),
                        self.setting_get("captive_portal_https_url"),
                        self.setting_get("wifi_on"))
            self.log("cleanup readback: captive_portal_http_url=%r captive_portal_https_url=%r wifi_on=%r"
                     % readback)
        except Exception as e:
            self.log("WARN could not verify restored settings: %s" % e)
        self.log("restored captive-portal settings and Wi-Fi state")

    def wait_no_default_network(self, timeout):
        deadline = time.time() + timeout
        last = ""
        while time.time() < deadline:
            rc, out = self.adb_cmd("shell", "dumpsys", "connectivity", timeout=25)
            last = out
            active = [x.strip() for x in out.splitlines() if "Active default network:" in x]
            if rc == 0 and any(x.endswith("none") for x in active):
                self.log("offline confirmed: " + active[0])
                return
            time.sleep(1.5)
        raise RuntimeError("default network did not become none after disabling Wi-Fi: %s" % last[-500:])

    def model_files(self):
        rc, out = self.adb_cmd("shell", "run-as", PACKAGE, "ls", "-1", "files/models", timeout=20)
        if rc != 0:
            return set()
        return {x.strip() for x in out.splitlines() if x.strip()}

    def wait_models(self, names, timeout, label):
        deadline = time.time() + timeout
        last = set()
        while time.time() < deadline:
            last = self.model_files()
            if all((n in last and (n + ".verified") in last) for n in names):
                return last
            time.sleep(2)
        missing = [n for n in names if n not in last or (n + ".verified") not in last]
        raise RuntimeError("timed out waiting for %s models after %ss (missing=%s; present=%s)"
                           % (label, timeout, missing, sorted(last)))

    def verify_models(self, names):
        expected = self.manifest_expected()
        p = self.adb_cmd("shell", "run-as", PACKAGE, "sha256sum",
                         *["files/models/" + n for n in names], timeout=45)
        if p[0] != 0:
            raise RuntimeError("on-device sha256sum failed: " + p[1][-500:])
        got = {}
        for line in p[1].splitlines():
            parts = line.strip().split()
            if len(parts) >= 2 and re.fullmatch(r"[0-9a-f]{64}", parts[0]):
                got[Path(parts[-1]).name] = parts[0]
        for n in names:
            exp = expected[n]["sha256"]
            if got.get(n) != exp:
                raise RuntimeError("on-device hash mismatch for %s: got=%s expected=%s" % (n, got.get(n), exp))
            rc, mark = self.adb_cmd("shell", "run-as", PACKAGE, "cat", "files/models/%s.verified" % n, timeout=20)
            if rc != 0 or mark.strip() != exp:
                raise RuntimeError(".verified mismatch for %s: got=%r expected=%s" % (n, mark.strip(), exp))
            self.log("verified %s sha256=%s" % (n, exp[:16] + "..."))
        return got

    def wait_page_ready(self, label, timeout):
        self.wait_log([r"\[page-status\] (?:Ready\.|准备就绪)"], timeout, label)

    def wait_start_recording(self, timeout):
        node, _ = self.wait_ui(
            lambda n: ("start recording" in self.norm(n["text"])
                       or "开始录音" in (n["text"] or ""))
            and "not recording" not in self.norm(n["text"]),
            timeout, "Start recording control")
        return node

    def wait_stop_recording(self, timeout):
        node, _ = self.wait_ui(
            lambda n: "■" in (n["text"] or "")
            and ("stop" in self.norm(n["text"]) or "停止" in (n["text"] or "")),
            timeout, "Stop recording control")
        return node

    def start_recording_and_check_fallback(self):
        node = self.wait_start_recording(self.args.timeout)
        self.tap(node)
        self.wait_log([
            r"openMic\((?:true|false)\) failed: NotReadableError",
            r"native AudioRecord started: source=MIC\(1\) rate=16000",
            r"native mic streaming:",
        ], self.args.timeout, "native AudioRecord fallback streaming")
        self.wait_stop_recording(self.args.timeout)
        self.log("native fallback active: openMic NotReadableError -> AudioRecord 16 kHz streaming")

    def stop_recording_and_check_release(self):
        node = self.wait_stop_recording(self.args.timeout)
        self.tap(node)
        self.wait_log([
            r"native AudioRecord stopped;",
            r"stopNativeMic -> OK stopped",
        ], self.args.timeout, "native AudioRecord stop/release")
        self.log("native AudioRecord stopped and released")

    def wait_done_english(self, timeout):
        self.wait_log([r"Done:\s*English|Done \(English\)|完成：English"], timeout, "page Done: English")

    def crash_scan(self):
        rc, full_log = self.adb_cmd("logcat", "-d", "-v", "brief", timeout=25)
        for block in full_log.split("FATAL EXCEPTION")[1:]:
            if re.search(r"Process:\s*" + re.escape(PACKAGE) + r"\b", block[:3500]):
                raise RuntimeError("runtime crash in " + PACKAGE + ":\nFATAL EXCEPTION" + block[:3000])

    def run_runtime(self):
        if not os.path.isfile(self.args.apk):
            raise RuntimeError("APK not found: %s" % self.args.apk)
        self.require_device()
        if not self.serial.startswith("emulator-"):
            raise RuntimeError("runtime check only supports an Android emulator serial; got %s" % self.serial)
        self.log("device ready: " + self.serial)
        self.setup_network()

        rc, out = self.adb_cmd("install", "-r", self.args.apk, timeout=180)
        if rc != 0 or "Success" not in out:
            raise RuntimeError("adb install failed: " + out[-1000:])
        rc, out = self.adb_cmd("shell", "pm", "clear", PACKAGE, timeout=30)
        if rc != 0 or "Success" not in out:
            raise RuntimeError("pm clear failed: " + out[-500:])
        self.adb_cmd("shell", "pm", "grant", PACKAGE, "android.permission.RECORD_AUDIO", timeout=20)
        rc, sdk_out = self.adb_cmd("shell", "getprop", "ro.build.version.sdk", timeout=15)
        try:
            sdk = int(sdk_out.strip())
        except ValueError:
            sdk = 0
        if sdk >= 33:
            rc, out = self.adb_cmd("shell", "pm", "grant", PACKAGE,
                                   "android.permission.POST_NOTIFICATIONS", timeout=20)
            if rc != 0:
                raise RuntimeError("pm grant POST_NOTIFICATIONS failed: " + out[-500:])
        self.adb_cmd("logcat", "-c", timeout=20)
        rc, out = self.adb_cmd("shell", "am", "start", "-W", "-n", ACTIVITY, timeout=45)
        if rc != 0 or "Error" in out:
            raise RuntimeError("am start failed: " + out[-800:])

        self.wait_log([r"capability preflight passed", re.escape("onPageFinished " + MAIN_URL)],
                      self.args.timeout, "capability preflight + main page")
        self.log("capability preflight passed and main page finished")
        time.sleep(1.0)
        self.dismiss_dialogs(timeout=30)
        self.log("main controls visible (onboarding dismissed)")

        # Phase 1: real base-model download on the validated network.
        self.wait_models(BASE_MODELS, self.args.download_timeout, "online base")
        self.wait_page_ready("online base Ready", self.args.timeout)
        self.verify_models(BASE_MODELS)
        self.save_log("online-base.log")
        self.log("online base components downloaded, cached and verified")

        # Phase 2: native fallback while online, stop -> default language pack download.
        self.start_recording_and_check_fallback()
        time.sleep(4)
        self.stop_recording_and_check_release()
        self.wait_models([LANGUAGE_MODEL], self.args.download_timeout, "online language")
        self.wait_log([r"model cached and verified: en-ru-uk\.tzf\.gz"], self.args.timeout,
                      "language pack cached and verified")
        self.verify_models([LANGUAGE_MODEL])
        self.wait_done_english(self.args.timeout)
        self.save_log("online-language.log")
        self.log("online en-ru-uk.tzf.gz downloaded, cached and verified; page Done: English")

        # Phase 3: truly offline restart -> base model cache hits, no download path.
        self.adb_cmd("shell", "cmd", "wifi", "set-wifi-enabled", "disabled", timeout=20)
        self.wait_no_default_network(20)
        self.adb_cmd("shell", "am", "force-stop", PACKAGE, timeout=20)
        self.adb_cmd("logcat", "-c", timeout=20)
        rc, out = self.adb_cmd("shell", "am", "start", "-W", "-n", ACTIVITY, timeout=45)
        if rc != 0 or "Error" in out:
            raise RuntimeError("offline am start failed: " + out[-800:])
        self.wait_log([
            r"cache hit: tinylid\.bin\.gz",
            r"cache hit: silero_vad\.onnx\.gz",
            r"cache hit: tinypar\.tpar\.gz",
        ], self.args.timeout, "offline base cache hits")
        self.wait_page_ready("offline base Ready", self.args.timeout)
        time.sleep(1.0)
        self.dismiss_dialogs(timeout=20)
        self.wait_start_recording(self.args.timeout)
        self.save_log("offline-startup.log")
        self.log("offline restart reused all base components from cache; Ready")

        # Phase 4: offline recording -> native fallback and cached language pack.
        self.start_recording_and_check_fallback()
        time.sleep(4)
        self.stop_recording_and_check_release()
        self.wait_log([r"cache hit: en-ru-uk\.tzf\.gz"], self.args.timeout,
                      "offline language cache hit")
        self.wait_done_english(self.args.timeout)
        self.save_log("offline-language.log")
        offline_log = self.raw_log()
        self.verify_models(BASE_MODELS + [LANGUAGE_MODEL])
        if "No network connection" in offline_log or "Startup failed:" in offline_log:
            raise RuntimeError("offline phase unexpectedly reported a network/startup failure")
        self.log("offline stop used cache hit en-ru-uk.tzf.gz and reached Done: English")

        self.crash_scan()
        self.log("no TinyASR FATAL EXCEPTION in logcat")
        return ("RUNTIME_CHECK_OK package=%s serial=%s online_base=3 online_lang=en-ru-uk "
                "offline_base=3 offline_lang=en-ru-uk native_fallback=ok"
                % (PACKAGE, self.serial))


def build_parser():
    ap = argparse.ArgumentParser(
        description="TinyASR Android repeatable AVD runtime check (destructive on the test AVD): "
                    "real model download -> offline cache reuse -> -no-audio native fallback")
    ap.add_argument("--apk", required=True, help="path to the built APK")
    ap.add_argument("--avd", default="", help="AVD name; starts a silent headless emulator (serial defaults to emulator-5554)")
    ap.add_argument("--serial", default="", help="existing emulator serial (must start with emulator-; no AVD start)")
    ap.add_argument("--sdk", default="", help="Android SDK root (or use ANDROID_HOME/ANDROID_SDK_ROOT)")
    ap.add_argument("--adb", default="", help="explicit adb executable")
    ap.add_argument("--emulator", default="", help="explicit emulator executable")
    ap.add_argument("--boot-timeout", type=int, default=180)
    ap.add_argument("--timeout", type=int, default=45, help="per-UI/log wait timeout in seconds")
    ap.add_argument("--download-timeout", type=int, default=180, help="model download wait timeout in seconds")
    ap.add_argument("--keep-emulator", action="store_true", help="leave a script-started emulator running")
    ap.add_argument("--log-dir", default="", help="optional directory for phase logcat dumps (UTF-8)")
    return ap


def main():
    ap = build_parser()
    args = ap.parse_args()
    if args.avd and args.serial and args.serial != "emulator-5554":
        ap.error("--avd starts the default emulator-5554; omit --serial or use --serial without --avd")
    if args.serial and not args.serial.startswith("emulator-"):
        ap.error("--serial must be an emulator serial (for example emulator-5554)")
    checker = RuntimeCheck(args)
    try:
        result = checker.run_runtime()
        print(result, flush=True)
        return 0
    except Exception as e:
        checker.failed = True
        print("RUNTIME_CHECK_FAILED: %s" % e, file=sys.stderr, flush=True)
        if checker.emulator_log_path:
            print("emulator log kept at: %s" % checker.emulator_log_path, file=sys.stderr, flush=True)
        return 1
    finally:
        try:
            checker.restore_network()
        except Exception as e:
            print("RUNTIME_CLEANUP_WARNING: restore network: %s" % e, file=sys.stderr, flush=True)
        try:
            checker.stop_emulator()
        except Exception as e:
            print("RUNTIME_CLEANUP_WARNING: stop emulator: %s" % e, file=sys.stderr, flush=True)
        checker.stop_probe()


if __name__ == "__main__":
    sys.exit(main())
