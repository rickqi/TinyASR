#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 TinyASR Android contributors
"""Emulator smoke for TinyASR Android (native shell; no network or model downloads).

Covers the native shell without network or model downloads:
  install/replace -> clear data -> grant notification permission (API 33+) -> cold start ->
  WebView capability preflight -> main page -> skip onboarding -> open diagnostic log -> verify
  hint, paging, search, cached refresh, copy, diagnostic download (cancel, unredacted, redacted,
  after clear), diagnostic share (cancel, redacted and chooser), about, clear (cancel + confirm),
  close -> paste copied page into the edit dialog to prove clipboard contents -> download manager
  Wi-Fi-only and quota controls -> background recording policy Stop -> Continue -> Stop -> clean exit.

It intentionally leaves real model downloads, transcription and -no-audio fallback automation to
Chrome E2E/manual device checks and the optional emulator integration check in
android_runtime_check.py; large-font (200%) and 48dp touch-target layout automation lives in the
optional emulator check android_font_scale_check.py.
Requires only Python 3 stdlib, adb and (when --avd is used) the Android emulator.

Examples:
  python tools/android_smoke.py --apk dist/TinyASR-Android-1.6.9.apk --avd tinyasr_test --sdk D:\\tools\\android-sdk
  python tools/android_smoke.py --apk dist/TinyASR-Android-1.6.9.apk --serial emulator-5554 --sdk D:\\tools\\android-sdk
"""
import argparse
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

PACKAGE = "com.tinyasr.mobile"
ACTIVITY = PACKAGE + "/.MainActivity"
MAIN_URL = "https://appassets.androidplatform.net/web/index.html"


def find_tool(arg_value, sdk, rel_parts, fallback_name):
    if arg_value:
        p = Path(arg_value)
        if not p.is_file():
            raise RuntimeError("tool not found: %s" % p)
        return str(p)
    candidates = []
    if sdk:
        candidates.append(Path(sdk).joinpath(*rel_parts))
    for env_name in ("ANDROID_HOME", "ANDROID_SDK_ROOT"):
        base = os.environ.get(env_name)
        if base:
            candidates.append(Path(base).joinpath(*rel_parts))
    for c in candidates:
        if c.is_file():
            return str(c)
    which = shutil.which(fallback_name)
    if which:
        return which
    raise RuntimeError("cannot locate %s; pass --sdk, --adb or --emulator" % fallback_name)


class Smoke:
    def __init__(self, args):
        self.args = args
        self.sdk = args.sdk or os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT")
        self.adb = find_tool(args.adb, self.sdk, ("platform-tools", "adb.exe" if os.name == "nt" else "adb"), "adb")
        emu_rel = ("emulator", "emulator.exe" if os.name == "nt" else "emulator")
        self.emulator = None
        if args.avd:
            self.emulator = find_tool(args.emulator, self.sdk, emu_rel, "emulator")
        self.serial = args.serial or ("emulator-5554" if args.avd else "")
        self.emulator_proc = None
        self.emulator_log_path = None
        self.emulator_log_file = None
        self.started_emulator = False
        self.total = 0

    def log(self, message):
        print("[smoke] " + message, flush=True)

    def adb_cmd(self, *args, timeout=60, check=False):
        cmd = [self.adb]
        if self.serial:
            cmd += ["-s", self.serial]
        cmd += list(args)
        try:
            p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               text=True, encoding="utf-8", errors="replace", timeout=timeout)
        except subprocess.TimeoutExpired as e:
            raise RuntimeError("adb command timed out: %s" % " ".join(args[:3])) from e
        out = (p.stdout or "").strip()
        if check and p.returncode != 0:
            raise RuntimeError("adb failed (%s): %s\n%s" % (p.returncode, " ".join(args[:4]), out[-1200:]))
        return p.returncode, out

    def device_online(self):
        rc, out = self.adb_cmd("get-state", timeout=10)
        return rc == 0 and out.strip() == "device"

    def wait_device(self, timeout):
        deadline = time.time() + timeout
        last = ""
        while time.time() < deadline:
            if self.emulator_proc is not None and self.emulator_proc.poll() is not None:
                raise RuntimeError("emulator exited early (code %s)" % self.emulator_proc.returncode)
            rc, out = self.adb_cmd("get-state", timeout=10)
            last = out
            if rc == 0 and out.strip() == "device":
                rc2, boot = self.adb_cmd("shell", "getprop", "sys.boot_completed", timeout=10)
                if rc2 == 0 and boot.strip() == "1":
                    rc3, pm = self.adb_cmd("shell", "pm", "path", "android", timeout=15)
                    if rc3 == 0 and pm.strip().startswith("package:"):
                        return
            time.sleep(2)
        raise RuntimeError("device %s did not boot within %ss (last=%r)" % (self.serial, timeout, last[-120:]))

    def start_emulator(self):
        log_fd, self.emulator_log_path = tempfile.mkstemp(prefix="tinyasr-smoke-emulator-", suffix=".log")
        self.emulator_log_file = os.fdopen(log_fd, "w", encoding="utf-8", errors="replace")
        cmd = [self.emulator, "-avd", self.args.avd, "-no-window", "-no-audio", "-no-boot-anim",
               "-no-snapshot-save", "-gpu", "swiftshader_indirect"]
        self.log("starting emulator: " + " ".join(cmd))
        self.emulator_proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=self.emulator_log_file,
                                              stderr=subprocess.STDOUT)
        self.started_emulator = True
        self.wait_device(self.args.boot_timeout)

    def stop_emulator(self):
        if self.started_emulator and self.serial and not self.args.keep_emulator:
            self.log("stopping emulator " + self.serial)
            try:
                self.adb_cmd("emu", "kill", timeout=15)
            except Exception:
                pass
            if self.emulator_proc is not None:
                try:
                    self.emulator_proc.wait(timeout=12)
                except Exception:
                    try:
                        self.emulator_proc.terminate()
                    except Exception:
                        pass
        if self.emulator_log_file is not None:
            try:
                self.emulator_log_file.close()
            except Exception:
                pass
        if self.emulator_log_path:
            if self.args.keep_emulator or (not self.started_emulator and False):
                pass
            else:
                # Keep the log on failure (set by caller through retain_log); otherwise remove it.
                if not getattr(self, "failed", False):
                    try:
                        os.unlink(self.emulator_log_path)
                    except OSError:
                        pass

    def require_device(self):
        if self.args.avd:
            # A new emulator always uses the default port unless a serial was explicitly supplied.
            if not self.serial:
                raise RuntimeError("missing serial for emulator")
            if self.device_online():
                raise RuntimeError("an emulator/device is already attached as %s; stop it or use --serial without --avd"
                                   % self.serial)
            self.start_emulator()
        else:
            if not self.serial:
                rc, out = self.adb_cmd("devices", timeout=10)
                devices = []
                if rc == 0:
                    for line in out.splitlines()[1:]:
                        parts = line.split()
                        if len(parts) >= 2 and parts[1] == "device":
                            devices.append(parts[0])
                if not devices:
                    raise RuntimeError("no online adb device; start an emulator or pass --avd/--serial")
                self.serial = devices[0]
            self.wait_device(30)

    def wait_log(self, patterns, timeout, label):
        deadline = time.time() + timeout
        last = ""
        while time.time() < deadline:
            rc, out = self.adb_cmd("logcat", "-d", "-s", "TinyASR:I", timeout=15)
            last = out
            if all(re.search(p, out) for p in patterns):
                return out
            time.sleep(1)
        raise RuntimeError("timed out waiting for %s (log tail: %s)" % (label, last[-800:]))

    def dump_ui(self):
        last = ""
        for _ in range(6):
            rc, out = self.adb_cmd("shell", "uiautomator", "dump", "/sdcard/tinyasr_smoke_ui.xml", timeout=25)
            last = out
            if rc == 0 and "dumped" in out.lower():
                rc2, xml = self.adb_cmd("exec-out", "cat", "/sdcard/tinyasr_smoke_ui.xml", timeout=20)
                if rc2 == 0 and "<hierarchy" in xml:
                    try:
                        root = ET.fromstring(xml)
                    except ET.ParseError:
                        last = xml[:200]
                        time.sleep(0.5)
                        continue
                    parents = {}
                    for parent in root.iter():
                        for child in parent:
                            parents[child] = parent
                    nodes = []
                    for n in root.iter("node"):
                        ancestor_bounds = []
                        ancestor = parents.get(n)
                        while ancestor is not None:
                            b = ancestor.attrib.get("bounds")
                            if b:
                                ancestor_bounds.append(b)
                            ancestor = parents.get(ancestor)
                        nodes.append({
                            "text": n.attrib.get("text", ""),
                            "desc": n.attrib.get("content-desc", ""),
                            "rid": n.attrib.get("resource-id", ""),
                            "bounds": n.attrib.get("bounds", ""),
                            "ancestor_bounds": ancestor_bounds,
                            "cls": n.attrib.get("class", ""),
                            "enabled": n.attrib.get("enabled", ""),
                            "checked": n.attrib.get("checked", ""),
                        })
                    return nodes
            time.sleep(0.7)
        raise RuntimeError("uiautomator dump failed: %s" % last[-300:])

    @staticmethod
    def norm(s):
        return (s or "").strip().lower()

    def find_text(self, nodes, names, exact=False, contains=False):
        wanted = [self.norm(n) for n in names]
        for n in nodes:
            for value in (n["text"], n["desc"]):
                v = self.norm(value)
                if not v:
                    continue
                if exact and v in wanted:
                    return n
                if contains and any(w in v for w in wanted):
                    return n
                if not exact and not contains and any(v == w for w in wanted):
                    return n
        return None

    def wait_ui(self, predicate, timeout, label):
        deadline = time.time() + timeout
        last = []
        while time.time() < deadline:
            last = self.dump_ui()
            for n in last:
                if predicate(n):
                    return n, last
            time.sleep(0.8)
        sample = "; ".join(sorted({n["text"] or n["desc"] for n in last if n["text"] or n["desc"]})[:14])
        raise RuntimeError("timed out waiting for %s (visible=%s)" % (label, sample[:500]))

    def wait_nodes(self, predicate, timeout, label):
        deadline = time.time() + timeout
        last = []
        while time.time() < deadline:
            last = self.dump_ui()
            if predicate(last):
                return last
            time.sleep(0.7)
        sample = "; ".join(sorted({n["text"] or n["desc"] for n in last if n["text"] or n["desc"]})[:18])
        raise RuntimeError("timed out waiting for %s (visible=%s)" % (label, sample[:700]))

    def find_button(self, nodes, names):
        wanted = [self.norm(n) for n in names]
        for n in nodes:
            if "button" not in (n.get("cls") or "").lower():
                continue
            if self.norm(n["text"]) in wanted or self.norm(n["desc"]) in wanted:
                return n
        return None

    def wait_button(self, names, timeout, label):
        node, _ = self.wait_ui(
            lambda n: "button" in (n.get("cls") or "").lower()
            and (self.norm(n["text"]) in [self.norm(x) for x in names]
                 or self.norm(n["desc"]) in [self.norm(x) for x in names]),
            timeout, label)
        return node

    def wait_text_node(self, names, timeout, label):
        wanted = [self.norm(x) for x in names]
        node, _ = self.wait_ui(lambda n: self.norm(n["text"]) in wanted or self.norm(n["desc"]) in wanted,
                               timeout, label)
        return node

    def logcat_tinyasr(self):
        rc, out = self.adb_cmd("logcat", "-d", "-s", "TinyASR:I", timeout=25)
        return out

    def log_count(self, pattern):
        return len(re.findall(pattern, self.logcat_tinyasr()))

    def wait_log_count(self, pattern, previous, timeout, label):
        deadline = time.time() + timeout
        last = ""
        while time.time() < deadline:
            last = self.logcat_tinyasr()
            if len(re.findall(pattern, last)) > previous:
                return last
            time.sleep(0.5)
        raise RuntimeError("timed out waiting for %s (pattern=%s; tail=%s)" % (label, pattern, last[-700:]))

    def count_from_nodes(self, nodes):
        for n in nodes:
            m = re.match(r"^(?:Total|共)\s*(\d+)", (n["text"] or "").strip())
            if m:
                return int(m.group(1))
        return None

    def matched_from_nodes(self, nodes):
        for n in nodes:
            m = re.match(r"^(?:Matched|匹配)\s+(\d+)\s*/\s*(\d+)", (n["text"] or "").strip())
            if m:
                return int(m.group(1)), int(m.group(2))
        return None

    def page_from_nodes(self, nodes):
        for n in nodes:
            t = (n["text"] or "").strip()
            m = re.match(r"^(?:Page|第)\s*(\d+)\s*/\s*(\d+)", t)
            if m:
                return int(m.group(1)), int(m.group(2))
        return None

    def log_text_node(self, nodes):
        timed = [n for n in nodes if re.search(r"\d\d-\d\d \d\d:\d\d:\d\d\.\d{3}", n["text"] or "")]
        if not timed:
            return None
        return max(timed, key=lambda n: len(n["text"]))["text"]

    def wait_page(self, timeout, label, page=None, pages=None):
        deadline = time.time() + timeout
        last_nodes = []
        while time.time() < deadline:
            last_nodes = self.dump_ui()
            p = self.page_from_nodes(last_nodes)
            if p and (page is None or p[0] == page) and (pages is None or p[1] == pages):
                return p, last_nodes
            time.sleep(0.5)
        raise RuntimeError("page condition not met for %s (current=%s)" %
                           (label, self.page_from_nodes(last_nodes)))

    def hide_ime(self):
        rc, out = self.adb_cmd("shell", "dumpsys", "input_method", timeout=20)
        if "mInputShown=true" in out:
            self.adb_cmd("shell", "input", "keyevent", "4", timeout=20)
            time.sleep(0.5)

    def adb_read_bytes(self, remote):
        cmd = [self.adb]
        if self.serial:
            cmd += ["-s", self.serial]
        cmd += ["exec-out", "cat", remote]
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
        if p.returncode != 0 or not p.stdout:
            raise RuntimeError("cannot read %s via adb: %s" % (remote, p.stderr.decode("utf-8", "replace")[:300]))
        return p.stdout

    def diag_files(self):
        rc, out = self.adb_cmd("shell", "ls", "-1", "/sdcard/Download/TinyASR", timeout=20)
        if rc != 0:
            return set()
        return {line.strip() for line in out.splitlines()
                if line.strip().startswith("tinyasr-diagnostics-") and line.strip().endswith(".zip")}

    def wait_new_diag_file(self, before, timeout):
        deadline = time.time() + timeout
        while time.time() < deadline:
            new = self.diag_files() - before
            if new:
                return sorted(new)[-1]
            time.sleep(0.4)
        raise RuntimeError("no new diagnostic zip in Download/TinyASR; before=%s now=%s" %
                           (sorted(before), sorted(self.diag_files())))

    def inspect_diag_zip(self, name, data, redacted):
        try:
            z = zipfile.ZipFile(io.BytesIO(data))
        except Exception as e:
            raise RuntimeError("diagnostic zip %s is unreadable: %s" % (name, e))
        names = set(z.namelist())
        expected = {"report.txt", "page-diagnostic.json", "tinyasr.log", "events.jsonl"}
        if names != expected:
            raise RuntimeError("diagnostic zip entries mismatch: %s" % sorted(names))
        report = z.read("report.txt").decode("utf-8")
        page = z.read("page-diagnostic.json").decode("utf-8")
        log = z.read("tinyasr.log").decode("utf-8")
        events = z.read("events.jsonl").decode("utf-8")
        for marker in ("TinyASR Android diagnostic bundle", "App: ", "Log retention:",
                       "===== Application log =====", "===== Structured events"):
            if marker not in report:
                raise RuntimeError("diagnostic report missing %r" % marker)
        try:
            json.loads(page)
            for line in events.splitlines():
                if line.strip():
                    json.loads(line)
        except Exception as e:
            raise RuntimeError("diagnostic zip has invalid JSON: %s" % e)
        if redacted:
            if "Redaction: enabled" not in report or "Device: <redacted>" not in report \
                    or "Fingerprint: <redacted>" not in report:
                raise RuntimeError("redacted report does not mark device fields redacted")
            for part, text in (("report.txt", report), ("tinyasr.log", log), ("page-diagnostic.json", page),
                               ("events.jsonl", events)):
                if "Download/TinyASR" in text or "tinyasr-diagnostics-" in text:
                    raise RuntimeError("redacted %s leaked a diagnostic path/file name" % part)
        else:
            if "Fingerprint: <redacted>" in report or "Redaction: enabled" in report:
                raise RuntimeError("unredacted diagnostic report unexpectedly has redaction markers")
        log_cleared = "日志已清空" in log or "Log cleared" in log or "log cleared by user" in log
        return {"size": len(data), "report_chars": len(report), "log_chars": len(log),
                "log_cleared": log_cleared, "log_has_app_start": "app process start" in log}

    def open_logs_dialog(self):
        self.open_menu_entry("diagnostic log", "诊断日志", "menu diagnostic entry")
        refresh, nodes = self.wait_ui(
            lambda n: self.norm(n["text"]) in ("refresh", "刷新")
            or self.norm(n["desc"]) in ("refresh", "刷新"),
            12, "diagnostic Refresh button")
        return refresh, nodes

    def open_menu_entry(self, en_prefix, zh_prefix, label, timeout=None):
        timeout = self.args.timeout if timeout is None else timeout
        menu, _ = self.wait_ui(lambda n: n["rid"] == PACKAGE + ":id/btn_logs",
                               timeout, "menu button")
        self.tap(menu)
        deadline = time.time() + timeout
        last = []
        while time.time() < deadline:
            last = self.dump_ui()
            for n in last:
                if n["rid"] == PACKAGE + ":id/select_dialog_listview":
                    continue
                text = self.norm(n["text"])
                if text.startswith(en_prefix.lower()) or text.startswith(zh_prefix):
                    self.tap(n)
                    return
            lst = next((n for n in last if n["rid"] == PACKAGE + ":id/select_dialog_listview"), None)
            if lst is not None:
                m = re.match(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", lst["bounds"])
                if m:
                    x1, y1, x2, y2 = map(int, m.groups())
                    x = (x1 + x2) // 2
                    span = y2 - y1
                    self.adb_cmd("shell", "input", "swipe", str(x),
                                 str(y2 - max(40, span // 4)), str(x),
                                 str(y1 + max(40, span // 4)), "450", timeout=20)
                    time.sleep(0.8)
                    continue
            time.sleep(0.7)
        sample = "; ".join(sorted({n["text"] or n["desc"] for n in last if n["text"] or n["desc"]})[:16])
        raise RuntimeError("timed out waiting for %s (visible=%s)" % (label, sample[:600]))

    def wait_log_dialog(self, timeout=12):
        return self.wait_nodes(
            lambda ns: self.find_button(ns, ["Refresh", "刷新"]) is not None
            and self.find_button(ns, ["Close", "关闭"]) is not None,
            timeout, "diagnostic log dialog")

    def tap(self, node):
        m = re.match(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", node["bounds"])
        if not m:
            raise RuntimeError("node has no bounds: %r" % node)
        x1, y1, x2, y2 = map(int, m.groups())
        self.adb_cmd("shell", "input", "tap", str((x1 + x2) // 2), str((y1 + y2) // 2), timeout=20)
        self.total += 1

    def find_checkbox(self, nodes):
        for n in nodes:
            if "checkbox" in (n.get("cls") or "").lower():
                return n
        return None

    def export_diag(self, redacted):
        nodes = self.wait_log_dialog()
        before_files = self.diag_files()
        result_pattern = r"diagnostic export result; redacted=(?:true|false):"
        before_results = self.log_count(result_pattern)
        time.sleep(1.1)
        button = self.find_button(nodes, ["Download", "下载诊断"])
        if button is None:
            raise RuntimeError("diagnostic Download button not found")
        self.tap(button)
        nodes = self.wait_nodes(
            lambda ns: self.find_text(ns, ["Download diagnostic bundle?", "下载诊断包？"], exact=True) is not None,
            10, "diagnostic download confirmation")
        checkbox = self.find_checkbox(nodes)
        if checkbox is None:
            raise RuntimeError("diagnostic redaction checkbox not found")
        if redacted:
            self.tap(checkbox)
            self.wait_nodes(
                lambda ns: (self.find_checkbox(ns) or {}).get("checked") == "true",
                8, "redaction checkbox checked")
        elif checkbox.get("checked") == "true":
            raise RuntimeError("redaction checkbox unexpectedly checked by default")
        nodes = self.dump_ui()
        button = self.find_button(nodes, ["Download", "下载"])
        if button is None:
            raise RuntimeError("diagnostic download confirmation button not found")
        self.tap(button)
        out = self.wait_log_count(result_pattern, before_results, 20, "diagnostic export result")
        results = re.findall(r"diagnostic export result; redacted=(true|false): (.*)", out)
        if (results[-1][0] == "true") != redacted:
            raise RuntimeError("diagnostic export redaction flag mismatch: %s" % (results[-1],))
        name = self.wait_new_diag_file(before_files, 20)
        data = self.adb_read_bytes("/sdcard/Download/TinyASR/" + name)
        info = self.inspect_diag_zip(name, data, redacted)
        self.log("diagnostic export ok: redacted=%s file=%s size=%d log_chars=%d entries=%d" %
                 (redacted, name, info["size"], info["log_chars"], 4))
        self.wait_log_dialog(15)
        return name, info

    def share_diag(self, redacted):
        nodes = self.wait_log_dialog()
        pattern = r"diagnostic share chooser opened:"
        before_shares = self.log_count(pattern)
        button = self.find_button(nodes, ["Share", "分享诊断"])
        if button is None:
            raise RuntimeError("diagnostic Share button not found")
        self.tap(button)
        nodes = self.wait_nodes(
            lambda ns: self.find_text(ns, ["Share diagnostic bundle?", "分享诊断包？"], exact=True) is not None,
            10, "diagnostic share confirmation")
        checkbox = self.find_checkbox(nodes)
        if checkbox is None:
            raise RuntimeError("diagnostic share redaction checkbox not found")
        if redacted:
            self.tap(checkbox)
            self.wait_nodes(
                lambda ns: (self.find_checkbox(ns) or {}).get("checked") == "true",
                8, "share redaction checkbox checked")
        elif checkbox.get("checked") == "true":
            raise RuntimeError("share redaction checkbox unexpectedly checked by default")
        nodes = self.dump_ui()
        button = self.find_button(nodes, ["Share", "分享"])
        if button is None:
            raise RuntimeError("diagnostic share confirmation button not found")
        self.tap(button)
        out = self.wait_log_count(pattern, before_shares, 20, "diagnostic share chooser")
        m = re.findall(
            r"diagnostic share chooser opened: ([^ ]+) \((\d+) bytes\), redacted=(true|false)", out)
        if not m or (m[-1][2] == "true") != redacted:
            raise RuntimeError("diagnostic share redaction/result mismatch: %s" % (m[-1] if m else None,))
        # The chooser may close immediately on an image without share targets, or stay on top waiting.
        deadline = time.time() + 15
        dumpsys = ""
        chooser_seen = False
        while time.time() < deadline:
            rc, dumpsys = self.adb_cmd("shell", "dumpsys", "activity", "activities", timeout=25)
            if re.search(r"ChooserActivity|ResolverActivity", dumpsys):
                chooser_seen = True
                break
            time.sleep(0.5)
        if not chooser_seen:
            raise RuntimeError("diagnostic share did not reach system chooser/resolver")
        self.log("diagnostic share chooser observed: redacted=%s file=%s bytes=%s" %
                 (redacted, m[-1][0], m[-1][1]))
        # If the chooser is still on top, Back dismisses it and returns to our log dialog. If it already
        # finished (no share targets), the log dialog is still open and Back would close it.
        nodes = self.dump_ui()
        if self.find_button(nodes, ["Refresh", "刷新"]) is None:
            self.adb_cmd("shell", "input", "keyevent", "4", timeout=20)
        self.wait_log_dialog(15)

    def cancel_diag_download(self):
        nodes = self.wait_log_dialog()
        before_files = self.diag_files()
        before_results = self.log_count(r"diagnostic export result; redacted=(?:true|false):")
        button = self.find_button(nodes, ["Download", "下载诊断"])
        self.tap(button)
        nodes = self.wait_nodes(
            lambda ns: self.find_text(ns, ["Download diagnostic bundle?", "下载诊断包？"], exact=True) is not None,
            10, "diagnostic download confirmation")
        button = self.find_button(nodes, ["Cancel", "取消"])
        if button is None:
            raise RuntimeError("download confirmation Cancel button not found")
        self.tap(button)
        self.wait_log_dialog(12)
        if self.diag_files() != before_files:
            raise RuntimeError("diagnostic download Cancel still produced a file")
        if self.log_count(r"diagnostic export result; redacted=(?:true|false):") != before_results:
            raise RuntimeError("diagnostic download Cancel still ran an export")

    def cancel_diag_share(self):
        nodes = self.wait_log_dialog()
        before_shares = self.log_count(r"diagnostic share chooser opened:")
        button = self.find_button(nodes, ["Share", "分享诊断"])
        self.tap(button)
        nodes = self.wait_nodes(
            lambda ns: self.find_text(ns, ["Share diagnostic bundle?", "分享诊断包？"], exact=True) is not None,
            10, "diagnostic share confirmation")
        button = self.find_button(nodes, ["Cancel", "取消"])
        if button is None:
            raise RuntimeError("share confirmation Cancel button not found")
        self.tap(button)
        self.wait_log_dialog(12)
        if self.log_count(r"diagnostic share chooser opened:") != before_shares:
            raise RuntimeError("diagnostic share Cancel still opened a chooser")

    def dismiss_dialogs(self, timeout=20):
        """Dismiss the offline preparation warning (Back) and skip the first-run guide."""
        names_skip = ["skip", "跳过"]
        names_next = ["next", "下一步"]
        names_done = ["done", "get started", "完成", "开始使用"]
        prep_markers = ["first-time setup incomplete", "model/component preparation failed",
                        "首次准备未完成", "模型/组件准备失败", "the app needs an internet connection",
                        "应用需要联网下载基础组件"]
        deadline = time.time() + timeout
        while time.time() < deadline:
            nodes = self.dump_ui()
            btn = self.find_text(nodes, names_skip, exact=True)
            if btn:
                self.log("dismissing onboarding (skip)")
                self.tap(btn)
                time.sleep(0.8)
                continue
            btn = self.find_text(nodes, names_done, exact=True)
            if btn:
                self.log("dismissing onboarding (done)")
                self.tap(btn)
                time.sleep(0.8)
                continue
            btn = self.find_text(nodes, names_next, exact=True)
            if btn:
                self.log("advancing onboarding")
                self.tap(btn)
                time.sleep(0.6)
                continue
            joined = "\n".join((n["text"] + "\n" + n["desc"]) for n in nodes).lower()
            if any(marker in joined for marker in prep_markers):
                # Fresh emulators without seeded models cannot download offline. The preparation
                # failure AlertDialog is cancelable; dismissing it must not block native diagnostics.
                self.log("dismissing offline preparation warning (Back)")
                self.adb_cmd("shell", "input", "keyevent", "4", timeout=20)
                time.sleep(0.8)
                continue
            # Main controls visible and no onboarding dialog -> nothing to dismiss.
            if any(n["rid"] == PACKAGE + ":id/btn_logs" for n in nodes) and not btn:
                return
            time.sleep(0.7)
        raise RuntimeError("first-run/preparation dialogs did not settle within %ss" % timeout)

    def run(self):
        if not os.path.isfile(self.args.apk):
            raise RuntimeError("APK not found: %s" % self.args.apk)
        self.require_device()
        self.log("device ready: " + self.serial)
        rc, out = self.adb_cmd("install", "-r", self.args.apk, timeout=180)
        if rc != 0 or "Success" not in out:
            raise RuntimeError("adb install failed: " + out[-1000:])
        rc, out = self.adb_cmd("shell", "pm", "clear", PACKAGE, timeout=30)
        if rc != 0 or "Success" not in out:
            raise RuntimeError("pm clear failed: " + out[-500:])
        self.adb_cmd("logcat", "-c", timeout=20)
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
            self.log("granted POST_NOTIFICATIONS for deterministic background-setting smoke")

        rc, out = self.adb_cmd("shell", "am", "start", "-W", "-n", ACTIVITY, timeout=45)
        if rc != 0 or "Error" in out:
            raise RuntimeError("am start failed: " + out[-800:])

        # Native preflight + main page must both be observed in the app log.
        self.wait_log([r"capability preflight passed", re.escape("onPageFinished " + MAIN_URL)],
                      self.args.timeout, "capability preflight + main page")
        self.log("capability preflight passed and main page finished")

        # Dismiss a fresh-install offline preparation warning and the first-run guide if present.
        # The app may have no network/models on a clean emulator; this smoke must still reach the
        # native menu and diagnostics without downloading anything.
        time.sleep(1.0)
        self.dismiss_dialogs()

        refresh, nodes = self.open_logs_dialog()
        self.log("diagnostic log dialog opened")
        hint = self.find_text(nodes, ["tag:page-status / level:error"], contains=True)
        if hint is None:
            # The hint may be exposed as a content-desc on some WebView/Android versions.
            joined = " ".join((n["text"] + " " + n["desc"]) for n in nodes)
            if "tag:page-status / level:error" not in joined:
                raise RuntimeError("diagnostic search hint not found in UI dump")
        if self.page_from_nodes(nodes) is None:
            raise RuntimeError("log page indicator not found")

        # ---- 1. Generate enough entries to exercise paging, then verify Previous/Next + disabled edges ----
        for _ in range(4):
            count = self.count_from_nodes(nodes)
            page = self.page_from_nodes(nodes)
            if count is not None and count > 100 and page and page[1] >= 2:
                break
            refresh = self.find_button(nodes, ["Refresh", "刷新"])
            if refresh is None:
                # The refresh button sits above the growing log box and can be
                # missing from one accessibility dump while the dialog re-lays
                # out. Re-read the hierarchy before treating it as a failure.
                self.log("Refresh button transiently missing while growing log; re-reading UI")
                deadline = time.time() + 8
                while time.time() < deadline:
                    time.sleep(0.5)
                    nodes = self.dump_ui()
                    refresh = self.find_button(nodes, ["Refresh", "刷新"])
                    if refresh is not None:
                        break
            if refresh is None:
                raise RuntimeError("Refresh button missing while growing log")
            for _ in range(30):
                self.tap(refresh)
                time.sleep(0.13)
            time.sleep(1.3)
            nodes = self.dump_ui()
        count = self.count_from_nodes(nodes)
        page = self.page_from_nodes(nodes)
        if count is None or count <= 100 or page is None or page[1] < 2:
            raise RuntimeError("could not grow log beyond one page (count=%s page=%s)" % (count, page))
        if page[0] != page[1]:
            raise RuntimeError("log dialog did not open at the newest page: %s" % (page,))
        self.log("log paging ready: entries=%d page=%s" % (count, page))
        last_page = page[1]
        rows_before = self.log_text_node(nodes)
        prev = self.find_button(nodes, ["Previous page", "上一页"])
        nxt = self.find_button(nodes, ["Next page", "下一页"])
        if prev is None or nxt is None:
            raise RuntimeError("log paging buttons not found")
        if prev.get("enabled") != "true" or nxt.get("enabled") != "false":
            raise RuntimeError("paging edge state wrong on newest page: prev=%s next=%s" %
                               (prev.get("enabled"), nxt.get("enabled")))
        self.tap(prev)
        page, nodes = self.wait_page(10, "previous page", page=last_page - 1, pages=last_page)
        rows_prev = self.log_text_node(nodes)
        if rows_prev is None or rows_prev == rows_before:
            raise RuntimeError("Previous page did not change displayed log text")
        while page[0] > 1:
            prev = self.find_button(nodes, ["Previous page", "上一页"])
            if prev is None or prev.get("enabled") != "true":
                raise RuntimeError("Previous page disabled before first page")
            self.tap(prev)
            page, nodes = self.wait_page(10, "earlier page", page=page[0] - 1)
        prev = self.find_button(nodes, ["Previous page", "上一页"])
        nxt = self.find_button(nodes, ["Next page", "下一页"])
        if prev.get("enabled") != "false" or nxt.get("enabled") != "true":
            raise RuntimeError("paging edge state wrong on first page: prev=%s next=%s" %
                               (prev.get("enabled"), nxt.get("enabled")))
        first_rows = self.log_text_node(nodes)
        self.tap(nxt)
        page, nodes = self.wait_page(10, "next page", page=2, pages=last_page)
        if self.log_text_node(nodes) == first_rows and first_rows is not None:
            raise RuntimeError("Next page did not change displayed log text")
        while page[0] < page[1]:
            nxt = self.find_button(nodes, ["Next page", "下一页"])
            if nxt is None or nxt.get("enabled") != "true":
                raise RuntimeError("Next page disabled before last page")
            self.tap(nxt)
            page, nodes = self.wait_page(10, "later page", page=page[0] + 1)
        if (self.find_button(nodes, ["Next page", "下一页"]) or {}).get("enabled") != "false":
            raise RuntimeError("Next page should be disabled on last page")
        self.log("paging buttons verified: pages=%d back to newest page" % last_page)

        # ---- 2. Search + clear; verify counts and return to newest page ----
        edit = None
        for n in nodes:
            if "edittext" in (n.get("cls") or "").lower():
                edit = n
                break
        if edit is None:
            raise RuntimeError("log search EditText not found")
        self.tap(edit)
        time.sleep(0.3)
        query = "onboarding"
        self.adb_cmd("shell", "input", "text", query, timeout=20)
        self.hide_ime()
        nodes = self.wait_nodes(
            lambda ns: self.matched_from_nodes(ns) is not None and (self.page_from_nodes(ns) or (0, 0))[0] == 1,
            12, "filtered log results")
        matched = self.matched_from_nodes(nodes)
        if not matched or matched[0] < 1 or matched[0] >= matched[1]:
            raise RuntimeError("search filter did not narrow results: %s" % (matched,))
        filtered_text = self.log_text_node(nodes) or ""
        if query not in filtered_text.lower():
            raise RuntimeError("filtered log text does not contain query %r" % query)
        self.log("search verified: query=%s matched=%d total=%d" % (query, matched[0], matched[1]))
        # Clear the EditText with DEL so the native empty-query watcher restores tail mode.
        edit = None
        for n in nodes:
            if "edittext" in (n.get("cls") or "").lower():
                edit = n
                break
        if edit is None:
            raise RuntimeError("search EditText missing after filtering")
        self.tap(edit)
        self.adb_cmd("shell", "input", "keyevent", "123", timeout=20)  # MOVE_END
        self.adb_cmd("shell", "input", "keyevent", *(["67"] * len(query)), timeout=20)
        self.hide_ime()
        nodes = self.wait_nodes(
            lambda ns: self.count_from_nodes(ns) is not None and (self.page_from_nodes(ns) or (0, 0))[0] ==
            (self.page_from_nodes(ns) or (0, 0))[1] and (self.page_from_nodes(ns) or (0, 0))[1] >= 2,
            12, "unfiltered newest page after clearing search")
        self.log("search clear verified: entry count=%d page=%s" %
                 (self.count_from_nodes(nodes), self.page_from_nodes(nodes)))

        # ---- 3. Cached Refresh: the new snapshot only reads the appended tail ----
        before_loads = self.log_count(r"diagnostics log loaded;")
        refresh = self.find_button(nodes, ["Refresh", "刷新"])
        self.tap(refresh)
        out = self.wait_log_count(r"diagnostics log loaded;", before_loads, 12, "refresh log reload")
        loads = re.findall(
            r"diagnostics log loaded; chars=(\d+), entries=(\d+), readBytes=(\d+), unchanged=(\w+), ms=(\d+)", out)
        if not loads:
            raise RuntimeError("diagnostics log loaded did not report cache counters")
        chars, entries, read_bytes, unchanged, ms = loads[-1]
        chars, entries, read_bytes = int(chars), int(entries), int(read_bytes)
        if chars <= 0 or entries <= 100 or read_bytes >= chars:
            raise RuntimeError("cached refresh did not read only appended bytes: chars=%d entries=%d readBytes=%d" %
                               (chars, entries, read_bytes))
        self.log("cached refresh verified: entries=%d chars=%d readBytes=%d unchanged=%s ms=%s" %
                 (entries, chars, read_bytes, unchanged, ms))
        nodes = self.wait_log_dialog()

        # ---- 4. Copy current page; later paste into the edit dialog to prove clipboard contents ----
        before_copies = self.log_count(r"diagnostics copy page;")
        copy_btn = self.find_button(nodes, ["Copy page", "复制本页"])
        if copy_btn is None:
            raise RuntimeError("Copy page button not found")
        self.tap(copy_btn)
        out = self.wait_log_count(r"diagnostics copy page;", before_copies, 10, "copy page log")
        copies = re.findall(
            r"diagnostics copy page; filtered=(\w+), page=(\d+), chars=(\d+), pageCharsOnly=true", out)
        if not copies:
            raise RuntimeError("copy page did not log page-only copy")
        copy_filtered, copy_page, copy_chars = copies[-1][0], int(copies[-1][1]), int(copies[-1][2])
        if copy_chars <= 0 or copy_page < 1 or copy_filtered != "false":
            raise RuntimeError("unexpected copy log: %s" % (copies[-1],))
        self.log("copy page verified: page=%d chars=%d" % (copy_page, copy_chars))
        nodes = self.wait_log_dialog()

        # ---- 5. Diagnostic download: Cancel, unredacted, redacted, and post-clear ----
        self.cancel_diag_download()
        self.log("diagnostic download Cancel verified: no new file/export")
        name, info = self.export_diag(False)
        self.log("unredacted download verified: %s report=%d log=%d" %
                 (name, info["report_chars"], info["log_chars"]))
        name, info = self.export_diag(True)
        self.log("redacted download verified: %s report=%d log=%d" %
                 (name, info["report_chars"], info["log_chars"]))

        # ---- 6. Diagnostic share: Cancel then redacted confirm and chooser/resolver observation ----
        self.cancel_diag_share()
        self.log("diagnostic share Cancel verified: no chooser")
        self.share_diag(True)
        self.log("redacted share verified: chooser/resolver reached")
        nodes = self.wait_log_dialog()

        # ---- 7. About button opens the about dialog and its Close returns to the log dialog ----
        about = self.find_button(nodes, ["About", "关于"])
        if about is None:
            raise RuntimeError("log About button not found")
        self.tap(about)
        nodes = self.wait_nodes(
            lambda ns: self.find_text(ns, ["About TinyASR Voice Transcription", "关于 TinyASR 语音转写"],
                                      exact=True) is not None,
            10, "about dialog")
        about_close = self.find_button(nodes, ["Close", "关闭"])
        if about_close is None:
            raise RuntimeError("about dialog Close button not found")
        self.tap(about_close)
        nodes = self.wait_log_dialog()
        self.log("about button verified: about dialog opened and closed")

        # ---- 8. Clear: Cancel keeps entries; confirm clears files, UI, and later exported log ----
        before_clear = self.count_from_nodes(nodes)
        before_clear_cancel = self.log_count(r"diagnostics clear cancelled")
        clear = self.find_button(nodes, ["Clear", "清空"])
        if clear is None:
            raise RuntimeError("log Clear button not found")
        self.tap(clear)
        nodes = self.wait_nodes(
            lambda ns: self.find_text(ns, ["Clear diagnostic log?", "清空诊断日志？"], exact=True) is not None,
            10, "clear confirmation")
        cancel = self.find_button(nodes, ["Cancel", "取消"])
        self.tap(cancel)
        self.wait_log_count(r"diagnostics clear cancelled", before_clear_cancel, 10, "clear cancel log")
        nodes = self.wait_log_dialog()
        if self.log_count(r"log cleared by user") > 0:
            raise RuntimeError("Clear Cancel still cleared the log")
        self.log("clear Cancel verified: entries still displayed (%s)" % self.count_from_nodes(nodes))
        before_clear_confirm = self.log_count(r"log cleared by user")
        clear = self.find_button(nodes, ["Clear", "清空"])
        self.tap(clear)
        nodes = self.wait_nodes(
            lambda ns: self.find_text(ns, ["Clear diagnostic log?", "清空诊断日志？"], exact=True) is not None,
            10, "second clear confirmation")
        confirm = self.find_button(nodes, ["Clear", "清空"])
        self.tap(confirm)
        self.wait_log_count(r"log cleared by user", before_clear_confirm, 12, "clear confirmed log")
        nodes = self.wait_nodes(
            lambda ns: self.count_from_nodes(ns) is not None and self.count_from_nodes(ns) <= 6,
            12, "cleared log UI")
        cleared_count = self.count_from_nodes(nodes)
        cleared_text = self.log_text_node(nodes) or ""
        if "app process start" in cleared_text:
            raise RuntimeError("cleared UI still shows pre-clear process start entry")
        self.log("clear verified in UI: entries=%d (before=%s)" % (cleared_count, before_clear))
        _name, cleared_info = self.export_diag(False)
        if cleared_info["log_chars"] >= 2500 or cleared_info["log_has_app_start"] or not cleared_info["log_cleared"]:
            raise RuntimeError("post-clear diagnostic export still contains old log history: %s" % cleared_info)
        self.log("clear verified in exported log: log_chars=%d no app-start marker" % cleared_info["log_chars"])
        nodes = self.wait_log_dialog()

        # ---- 9. Close the log dialog, then paste the copied page into Edit / paste ----
        close = self.find_button(nodes, ["Close", "关闭"])
        self.tap(close)
        nodes = self.wait_nodes(
            lambda ns: any(n["rid"] == PACKAGE + ":id/btn_edit" for n in ns),
            self.args.timeout, "main screen after closing diagnostics")
        edit_btn = next(n for n in nodes if n["rid"] == PACKAGE + ":id/btn_edit")
        self.tap(edit_btn)
        nodes = self.wait_nodes(
            lambda ns: self.find_text(ns, ["Edit / paste text", "编辑 / 粘贴文本"], exact=True) is not None,
            12, "edit/paste dialog")
        paste_btn = self.find_button(nodes, ["Paste", "粘贴"])
        if paste_btn is None:
            self.hide_ime()
            nodes = self.dump_ui()
            paste_btn = self.find_button(nodes, ["Paste", "粘贴"])
        if paste_btn is None:
            raise RuntimeError("edit/paste Paste button not found")
        before_pastes = self.log_count(r"pasted clipboard into editor")
        self.tap(paste_btn)
        self.wait_log_count(r"pasted clipboard into editor", before_pastes, 10, "paste into editor")
        pastes = re.findall(r"pasted clipboard into editor \((\d+) chars\)", self.logcat_tinyasr())
        if not pastes or int(pastes[-1]) != copy_chars:
            raise RuntimeError("clipboard paste length %s != copied page length %d" %
                               (pastes[-1] if pastes else None, copy_chars))
        self.log("clipboard verified: pasted %d chars equal to copied page" % copy_chars)
        nodes = self.dump_ui()
        close_edit = self.find_button(nodes, ["Close", "关闭"])
        if close_edit is None:
            self.hide_ime()
            nodes = self.dump_ui()
            close_edit = self.find_button(nodes, ["Close", "关闭"])
        self.tap(close_edit)
        self.wait_nodes(lambda ns: self.find_button(ns, ["Close", "关闭"]) is None,
                        10, "edit dialog closed")
        time.sleep(0.5)

        # ---- 10. Downloads & cache: Wi-Fi-only toggle and cache quota controls ----
        def button_where(ns, pred):
            for n in ns:
                if "button" in (n.get("cls") or "").lower() and pred(n):
                    return n
            return None

        def wifi_button(ns):
            def pred(n):
                t = self.norm(n["text"])
                return (("wi" in t and "only" in t and (t.endswith("on") or t.endswith("off")))
                        or ("仅" in t and "wi" in t and (t.endswith("开") or t.endswith("关"))))
            return button_where(ns, pred)

        def quota_button(ns):
            def pred(n):
                t = self.norm(n["text"])
                return (t.startswith("limit ") or t.startswith("上限 ")) and "mib" in t
            return button_where(ns, pred)

        def summary_node(ns):
            for n in ns:
                t = self.norm(n["text"])
                if t.startswith("used ") or n["text"].strip().startswith("已用 "):
                    return n
            return None

        self.open_menu_entry("downloads & cache", "下载与缓存", "downloads & cache menu entry")
        nodes = self.wait_nodes(
            lambda ns: wifi_button(ns) is not None and quota_button(ns) is not None
                       and summary_node(ns) is not None,
            10, "download manager controls")
        initial_wifi = wifi_button(nodes)["text"]
        if self.norm(initial_wifi).endswith("on") or initial_wifi.strip().endswith("开"):
            raise RuntimeError("fresh download manager Wi-Fi-only default should be Off: %r" % initial_wifi)
        summary = summary_node(nodes)["text"]
        if "300" not in summary or not (self.norm(summary).endswith("off") or summary.strip().endswith("关")):
            raise RuntimeError("unexpected initial download summary: %r" % summary)
        self.log("download manager opened: %s" % summary)

        self.tap(wifi_button(nodes))
        nodes = self.wait_nodes(
            lambda ns: wifi_button(ns) is not None
                       and (self.norm(wifi_button(ns)["text"]).endswith("on")
                            or wifi_button(ns)["text"].strip().endswith("开"))
                       and summary_node(ns) is not None
                       and (self.norm(summary_node(ns)["text"]).endswith("on")
                            or summary_node(ns)["text"].strip().endswith("开")),
            10, "Wi-Fi-only toggled On")
        self.tap(wifi_button(nodes))
        nodes = self.wait_nodes(
            lambda ns: wifi_button(ns) is not None
                       and (self.norm(wifi_button(ns)["text"]).endswith("off")
                            or wifi_button(ns)["text"].strip().endswith("关"))
                       and summary_node(ns) is not None
                       and (self.norm(summary_node(ns)["text"]).endswith("off")
                            or summary_node(ns)["text"].strip().endswith("关")),
            10, "Wi-Fi-only toggled Off")
        self.log("download manager Wi-Fi-only Off->On->Off verified with summary sync")

        self.tap(quota_button(nodes))
        nodes = self.wait_nodes(
            lambda ns: self.find_text(ns, ["Limit 150 MiB", "上限 150 MiB"], contains=True) is not None,
            10, "cache quota options")
        option150 = self.find_text(nodes, ["Limit 150 MiB", "上限 150 MiB"], contains=True)
        self.tap(option150)
        nodes = self.wait_nodes(
            lambda ns: quota_button(ns) is not None and "150" in quota_button(ns)["text"]
                       and summary_node(ns) is not None and "150" in summary_node(ns)["text"],
            10, "cache quota 150 MiB")
        self.tap(quota_button(nodes))
        nodes = self.wait_nodes(
            lambda ns: self.find_text(ns, ["Limit 300 MiB", "上限 300 MiB"], contains=True) is not None,
            10, "cache quota options for restore")
        option300 = self.find_text(nodes, ["Limit 300 MiB", "上限 300 MiB"], contains=True)
        self.tap(option300)
        nodes = self.wait_nodes(
            lambda ns: quota_button(ns) is not None and "300" in quota_button(ns)["text"]
                       and summary_node(ns) is not None and "300" in summary_node(ns)["text"],
            10, "cache quota restored to 300 MiB")
        self.log("download manager cache quota 300->150->300 MiB verified")
        close = self.find_button(nodes, ["Close", "关闭"])
        if close is None:
            raise RuntimeError("download manager Close button not found")
        self.tap(close)
        self.wait_nodes(
            lambda ns: wifi_button(ns) is None
                       and any(n["rid"] == PACKAGE + ":id/btn_logs" for n in ns),
            10, "main screen after download manager")

        # ---- 11. Background recording policy: Stop(default) -> Continue -> Stop ----
        def policy_row(ns, key):
            for n in ns:
                t = self.norm(n["text"])
                if key == "continue" and ("continue recording" in t or "继续录音" in t):
                    return n
                if key == "stop" and ("stop recording" in t or "停止录音" in t):
                    return n
            return None

        def is_selected(row):
            return row is not None and "✓" in (row["text"] or "")

        self.open_menu_entry("recording & background settings", "录制与后台设置",
                             "recording settings menu entry")
        nodes = self.wait_nodes(
            lambda ns: policy_row(ns, "stop") is not None and policy_row(ns, "continue") is not None,
            10, "recording settings options")
        if not is_selected(policy_row(nodes, "stop")) or is_selected(policy_row(nodes, "continue")):
            raise RuntimeError("fresh background policy should have Stop selected")

        before_continue = self.log_count(r"background recording policy set to continue")
        self.tap(policy_row(nodes, "continue"))
        self.wait_log_count(r"background recording policy set to continue", before_continue,
                            10, "background policy Continue")
        self.open_menu_entry("recording & background settings", "录制与后台设置",
                             "recording settings menu entry")
        nodes = self.wait_nodes(
            lambda ns: policy_row(ns, "stop") is not None and policy_row(ns, "continue") is not None,
            10, "recording settings after Continue")
        if not is_selected(policy_row(nodes, "continue")) or is_selected(policy_row(nodes, "stop")):
            raise RuntimeError("Continue background policy was not persisted in the settings dialog")

        before_stop = self.log_count(r"background recording policy set to stop")
        self.tap(policy_row(nodes, "stop"))
        self.wait_log_count(r"background recording policy set to stop", before_stop,
                            10, "background policy Stop")
        self.open_menu_entry("recording & background settings", "录制与后台设置",
                             "recording settings menu entry")
        nodes = self.wait_nodes(
            lambda ns: policy_row(ns, "stop") is not None and policy_row(ns, "continue") is not None,
            10, "recording settings after Stop")
        if not is_selected(policy_row(nodes, "stop")) or is_selected(policy_row(nodes, "continue")):
            raise RuntimeError("Stop background policy was not restored in the settings dialog")
        close = self.find_button(nodes, ["Close", "关闭"])
        if close is None:
            raise RuntimeError("recording settings Close button not found")
        self.tap(close)
        self.wait_nodes(
            lambda ns: policy_row(ns, "stop") is None
                       and any(n["rid"] == PACKAGE + ":id/btn_logs" for n in ns),
            10, "main screen after recording settings")
        self.log("background policy verified: Stop(default) -> Continue -> Stop with dialog persistence")

        # ---- 11. Page transcript history (local only, default off, toggle and clear confirmation) ----
        def history_dialog_title(ns):
            return any(self.norm(n["text"]) == "page transcript history (local only)"
                       or (n["text"] or "").strip() == "页面转写历史（仅本机）" for n in ns)

        def history_button(ns, en, zh):
            return button_where(ns, lambda n: self.norm(n["text"]) == en.lower()
                                or (n["text"] or "").strip() == zh)

        def history_message(ns, en_text, zh_text):
            return any(en_text in self.norm(n["text"]) or zh_text in (n["text"] or "") for n in ns)

        self.open_menu_entry("page transcript history", "页面转写历史",
                             "page transcript history menu entry")
        nodes = self.wait_nodes(
            lambda ns: history_dialog_title(ns)
                       and history_button(ns, "Turn on", "开启") is not None
                       and history_button(ns, "Clear history", "清空历史") is not None
                       and history_message(ns, "page transcript history is off", "页面转写历史已关闭"),
            10, "page transcript history dialog (off)")
        before_history_on = self.log_count(r"page history enabled")
        self.tap(history_button(nodes, "Turn on", "开启"))
        self.wait_log_count(r"page history enabled", before_history_on, 10, "page history enabled")

        self.open_menu_entry("page transcript history", "页面转写历史",
                             "page transcript history menu entry")
        nodes = self.wait_nodes(
            lambda ns: history_dialog_title(ns)
                       and history_button(ns, "Close", "关闭") is not None
                       and history_message(ns, "page transcript history is on", "页面转写历史已开启"),
            10, "page transcript history dialog (on)")
        before_history_off = self.log_count(r"page history disabled")
        self.tap(history_button(nodes, "Close", "关闭"))
        self.wait_log_count(r"page history disabled", before_history_off, 10, "page history disabled")

        self.open_menu_entry("page transcript history", "页面转写历史",
                             "page transcript history menu entry")
        nodes = self.wait_nodes(
            lambda ns: history_dialog_title(ns)
                       and history_button(ns, "Clear history", "清空历史") is not None,
            10, "page transcript history dialog before clear")
        self.tap(history_button(nodes, "Clear history", "清空历史"))
        nodes = self.wait_nodes(
            lambda ns: any(self.norm(n["text"]) == "clear page history?"
                           or (n["text"] or "").strip() == "清空页面历史？" for n in ns)
                       and history_button(ns, "Clear", "清空") is not None
                       and history_button(ns, "Cancel", "取消") is not None,
            10, "page history clear confirmation")
        self.tap(history_button(nodes, "Clear", "清空"))
        self.wait_nodes(
            lambda ns: any(n["rid"] == PACKAGE + ":id/btn_logs" for n in ns)
                       and not any(self.norm(n["text"]) == "clear page history?" for n in ns),
            10, "main screen after clearing page history")
        self.log("page transcript history verified: default off -> On -> Off -> clear confirmation")

        # Exit with Back; verify a clean finishing lifecycle in the app log.
        self.adb_cmd("shell", "input", "keyevent", "4", timeout=20)
        deadline = time.time() + 12
        exited = False
        last_log = ""
        while time.time() < deadline:
            rc, last_log = self.adb_cmd("logcat", "-d", "-s", "TinyASR:I", timeout=15)
            if "MainActivity.onDestroy (finishing=true)" in last_log and "clean exit marker saved" in last_log:
                exited = True
                break
            time.sleep(0.7)
        if not exited:
            raise RuntimeError("clean Activity exit markers not observed after Back: " + last_log[-600:])

        # Crash scan across the full log buffer captured for this run.
        rc, full_log = self.adb_cmd("logcat", "-d", "-v", "brief", timeout=25)
        other_crashes = 0
        for block in full_log.split("FATAL EXCEPTION")[1:]:
            block = block[:3500]
            if re.search(r"Process:\s*" + re.escape(PACKAGE) + r"\b", block):
                raise RuntimeError("runtime crash in " + PACKAGE + " found in logcat:\nFATAL EXCEPTION" + block)
            other_crashes += 1
        if other_crashes:
            # Sharing a diagnostic bundle may make the image's resolver launch a system share target
            # (seen with com.android.bluetooth on the slim ATD image). It is not our process; record it
            # explicitly instead of treating it as a TinyASR crash.
            self.log("ignored %d non-TinyASR FATAL EXCEPTION block(s), e.g. system share target" % other_crashes)
        self.adb_cmd("shell", "rm", "-f", "/sdcard/tinyasr_smoke_ui.xml", timeout=15)
        self.log("clean exit markers observed; no fatal crash in logcat")
        return "SMOKE_OK package=%s serial=%s ui_actions=%d" % (PACKAGE, self.serial, self.total)


def main():
    ap = argparse.ArgumentParser(description="TinyASR Android emulator smoke (install/start/preflight/diagnostics)")
    ap.add_argument("--apk", required=True, help="path to the built APK")
    ap.add_argument("--avd", default="", help="AVD name; starts a headless emulator (serial defaults to emulator-5554)")
    ap.add_argument("--serial", default="", help="use an already-running adb device; mutually exclusive with --avd start")
    ap.add_argument("--sdk", default="", help="Android SDK root (or use ANDROID_HOME/ANDROID_SDK_ROOT)")
    ap.add_argument("--adb", default="", help="explicit adb executable")
    ap.add_argument("--emulator", default="", help="explicit emulator executable")
    ap.add_argument("--boot-timeout", type=int, default=180)
    ap.add_argument("--timeout", type=int, default=45, help="per-UI/log wait timeout in seconds")
    ap.add_argument("--keep-emulator", action="store_true", help="leave the emulator started by this script running")
    args = ap.parse_args()
    if args.avd and args.serial and args.serial != "emulator-5554":
        ap.error("--avd starts the default emulator-5554; omit --serial or use --serial without --avd")
    smoke = Smoke(args)
    try:
        result = smoke.run()
        print(result, flush=True)
        return 0
    except Exception as e:
        smoke.failed = True
        print("SMOKE_FAILED: %s" % e, file=sys.stderr, flush=True)
        if smoke.emulator_log_path:
            print("emulator log kept at: %s" % smoke.emulator_log_path, file=sys.stderr, flush=True)
        return 1
    finally:
        try:
            smoke.stop_emulator()
        except Exception as e:
            print("SMOKE_CLEANUP_WARNING: %s" % e, file=sys.stderr, flush=True)


if __name__ == "__main__":
    sys.exit(main())
