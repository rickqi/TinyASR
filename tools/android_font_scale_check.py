#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 TinyASR Android contributors
"""Repeatable AVD large-font and touch-target check (U-06 / E-01).

This is an emulator-only integration check that reuses the adb/UI helpers from
android_smoke.py. It installs the APK, clears app data, temporarily sets the
system font_scale (default 2.0), launches the app and verifies:

  1. on an offline AVD the first-run preparation failure dialog is present; its
     title/message fit and all three buttons (Retry / Network / Offline) are fully
     visible, do not overlap, and are at least 48dp tall/wide; the Offline guide
     then shows both Close and Retry at >=48dp;
  2. the onboarding guide reaches step 3/3; Done / Skip / Features must all be
     visible, non-overlapping and >=48dp before skipping onboarding;
  3. the main page shows the full title/subtitle, Menu and three bottom buttons
     with their complete labels, >=48dp touch targets, and no overlapping bounds;
     the WebView keeps a positive height between the header and bottom bar;
  4. the Menu dialog shows the app version in its title, a >=48dp CLOSE button,
     grouped two-line rows with icons under three section headers, and all 14
     rows become fully visible while the list is scrolled; every fully visible
     row is at least 48dp tall and all three section headers are reachable;
  5. the Page transcript history dialog opened from Menu shows Turn on / Cancel /
     Clear history fully visible, non-overlapping and >=48dp before Cancel.
  6. the Edit/paste custom-view dialog shows Copy all / Close / Paste fully visible,
     non-overlapping and >=48dp, with a non-overlapping input area, before Close;
  7. the Recognition context custom-view dialog opened from Menu shows Save / Cancel /
     Clear saved fully visible, non-overlapping and >=48dp before Cancel;
  8. the diagnostic log panel opened from Menu keeps its search field inside the
     custom view and shows all nine action buttons fully visible, inside the custom
     view, non-overlapping and >=48dp;
  9. the About dialog opened from the diagnostic panel shows Licenses / Close /
     Updates fully visible, non-overlapping and >=48dp with a non-overlapping
     message, then Close returns to the diagnostic panel and its Close returns to
     the main page;
 10. after seeding a synthetic zero-byte file named
     rec-20270101-170000-en-1s.wav through run-as, the non-empty Recordings dialog
     shows its title, the saved row, and Clean up / Close / Save fully visible,
     non-overlapping and >=48dp; Close returns to the main page and the synthetic
     file is removed. This check requires a debuggable APK (the debug test build).
 11. the active WebView provider is temporarily disabled so the app cannot create
     its XML WebView; it must still show the native three-button WebView
     compatibility dialog (Retry / Open WebView settings / Exit app) at >=48dp
     without crashing, and Exit app must close the activity. The provider is
     re-enabled and verified before the check finishes (and in the finally block
     if an assertion fails). The check waits for the package state and WebView
     provider removal to settle, and retries the launch if a stale provider still
     shows the offline startup dialog. This requires a dedicated AVD whose active
     WebView provider can be disabled by the shell user.
 12. after resetting RECORD_AUDIO to denied, getUserMedia is invoked in the
      WebView through its debug DevTools endpoint; the system audio-permission
      dialog is denied once, and the app must show the three-button microphone
      guidance dialog (Grant / Cancel / Settings) at >=48dp without crashing, with
      a non-overlapping message. Cancel returns to the main page. Setup resets the
      permission's mutable flags so every run starts with a fresh first denial;
      this requires a debuggable APK with WebView debugging enabled.
 13. the interface-language single-choice dialog and the open-source-licenses
      list are validated (all options can be reached by scrolling inside the
      list, each fully visible row is >=48dp, and Cancel/Close return safely),
      and the appearance single-choice dialog is validated the same way before
      Cancel. These checks do not change the language or open a license file.
 14. appearance modes are actually switched through the real UI: Dark must
      persist theme_mode=dark, make the WebView report
      prefers-color-scheme: dark and leave the system night-mode command
      unchanged; Light must persist theme_mode=light and make the WebView report
      light; Auto must persist theme_mode=auto and follow the original system
      scheme. After Dark is selected the app is force-stopped and restarted to
      verify the preference and dark WebView scheme survive a process restart.
      The check finishes with Auto restored and requires a debuggable APK for
      run-as preference reads (and WebView debugging for the DevTools probe).
 15. the interface language is actually switched to the opposite language
      through the same menu/choice/confirmation flow (English or Simplified
      Chinese relative to the current system language), verifying
      ui_language=<en|zh>, the native main labels, and the loaded WebView
      page's documentElement.lang (en vs zh-CN; English still uses the
      index.html URL served as index_en.html); after force-stop/restart the
      language is still in effect, then Follow system restores the original
      native labels and page while the system locale property is unchanged.
      The check finishes with ui_language=auto.
 16. the split-screen / foldable adaptation guide opens from menu item 14
      (after the 14-item menu scroll check), shows three steps with the
      Next/Close and Done/Close buttons fully visible, non-overlapping and at
      least 48dp, and finishing step 3 persists adaptive_guide_seen=true before
      returning to the main page.

The offline preparation-failure dialog and first-run onboarding can appear in
either order (or stacked), so the startup state machine validates both and
continues until the main page is ready.

The original font_scale is restored in a finally block, followed by a 4s wait,
sync and readback so an emulator shutdown cannot lose the setting. The check also
clears app data, installs the APK and stops any emulator it started. Use only a
dedicated test AVD, never a shared or physical device.

Before launch the check resets the app's RECORD_AUDIO runtime permission to denied
and clears its mutable user-choice flags, so the microphone guidance path always
starts with a first-denial system prompt. The permission is left denied after the
check (the next run resets it again). The Recordings, microphone-guidance,
WebView, appearance-switch and language-switch checks require a debuggable test
APK; the WebView, appearance-switch and language-switch checks also need WebView
debugging enabled (the theme/language checks read preferences through run-as).
The appearance and language checks finish with Follow system restored and log a
cleanup warning if that restoration fails.

The startup-failure dialog is expected on an offline AVD (no network/no cached
models). Use --allow-online to keep the main-page/menu checks usable on an online
AVD where setup may succeed instead.

Use --isolate-offline to temporarily enable airplane mode and disable Wi-Fi/mobile
data before the check, then restore and verify the saved network settings in the
finally block. It cannot be combined with --allow-online.

Examples:
  python tools/android_font_scale_check.py --apk dist/TinyASR-Android-1.8.27-debug.apk \\
      --avd tinyasr_test --sdk D:\\tools\\android-sdk
  python tools/android_font_scale_check.py --apk <apk> --serial emulator-5554 --allow-online
  python tools/android_font_scale_check.py --apk <apk> --avd tinyasr_test --isolate-offline
"""
import argparse
import base64
import json
import math
import os
import re
import socket
import struct
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from android_smoke import ACTIVITY, PACKAGE, Smoke  # noqa: E402


BOUNDS_RE = re.compile(r"\[(-?\d+),(-?\d+)\]\[(-?\d+),(-?\d+)\]")

FAILURE_TITLES = {
    "first-time setup incomplete", "model/component setup failed",
    "首次准备未完成", "模型/组件准备失败",
}
GUIDE_TITLES = {"offline use and network guide", "离线使用与网络说明"}
ONBOARDING_BUTTONS = {
    "button1": {"done", "完成"},
    "button2": {"skip", "跳过"},
    "button3": {"features", "查看功能清单"},
}
PAGE_HISTORY_TITLES = {"page transcript history (local only)", "页面转写历史（仅本机）"}
PAGE_HISTORY_BUTTONS = {
    "button1": {"turn on", "开启"},
    "button2": {"cancel", "取消"},
    "button3": {"clear history", "清空历史"},
}
PAGE_HISTORY_CONFIRM_TITLES = {"clear page history?", "清空页面历史？"}
PAGE_HISTORY_CONFIRM_BUTTONS = {
    "button1": {"clear", "清空"},
    "button2": {"cancel", "取消"},
}
EDIT_TITLES = {"text tools", "文本工具"}
EDIT_BUTTONS = {
    "button1": {"copy all", "复制全部"},
    "button2": {"close", "关闭"},
    "button3": {"paste", "粘贴"},
}
CONTEXT_TITLES = {"recognition context (hotwords / terms)", "识别上下文（热词 / 术语）"}
CONTEXT_BUTTONS = {
    "button1": {"save", "保存"},
    "button2": {"cancel", "取消"},
    "button3": {"clear saved", "清空已保存"},
}
DIAGNOSTIC_TITLES = {"diagnostic log", "诊断日志"}
DIAGNOSTIC_BUTTONS = {
    "copy page": {"copy page", "复制本页"},
    "refresh": {"refresh", "刷新"},
    "previous page": {"previous page", "上一页"},
    "next page": {"next page", "下一页"},
    "download": {"download", "下载诊断"},
    "share": {"share", "分享诊断"},
    "clear": {"clear", "清空"},
    "about": {"about", "关于"},
    "close": {"close", "关闭"},
}
DIAGNOSTIC_CLEAR_TITLES = {"clear diagnostic log?", "清空诊断日志？"}
DIAGNOSTIC_CLEAR_BUTTONS = {
    "button1": {"clear", "清空"},
    "button2": {"cancel", "取消"},
}
DIAGNOSTIC_DOWNLOAD_TITLES = {"download diagnostic bundle?", "下载诊断包？"}
DIAGNOSTIC_DOWNLOAD_BUTTONS = {
    "cancel": {"cancel", "取消"},
    "download": {"download", "下载"},
}
DIAGNOSTIC_SHARE_TITLES = {"share diagnostic bundle?", "分享诊断包？"}
DIAGNOSTIC_SHARE_BUTTONS = {
    "cancel": {"cancel", "取消"},
    "share": {"share", "分享"},
}
ABOUT_TITLES = {"about tinyasr voice transcription", "关于 tinyasr 语音转写"}
ABOUT_BUTTONS = {
    "button1": {"licenses", "开源许可"},
    "button2": {"close", "关闭"},
    "button3": {"updates", "版本更新信息"},
}
LANGUAGE_TITLES = {"language", "界面语言"}
LANGUAGE_ITEMS_EN = {"follow system", "simplified chinese", "english"}
LANGUAGE_ITEMS_ZH = {"跟随系统", "简体中文", "english"}
LANGUAGE_BUTTONS = {"button2": {"cancel", "取消"}}
LANGUAGE_CONFIRM_TITLES = {"change interface language?", "切换界面语言？"}
LANGUAGE_CONFIRM_BUTTONS = {
    "button1": {"switch", "确认切换"},
    "button2": {"cancel", "取消"},
}
THEME_TITLES = {"appearance", "外观主题"}
THEME_ITEMS_EN = {"follow system", "light", "dark"}
THEME_ITEMS_ZH = {"跟随系统", "浅色主题", "深色主题"}
THEME_BUTTONS = {"button2": {"cancel", "取消"}}
THEME_CONFIRM_TITLES = {"change appearance?", "切换外观主题？"}
THEME_CONFIRM_BUTTONS = {
    "button1": {"switch", "确认切换"},
    "button2": {"cancel", "取消"},
}
ADAPTIVE_GUIDE_STEPS = (
    ({"split screen & foldables (1/3)", "分屏与折叠屏（1/3）"},
     {"button1": {"next", "下一步"}, "button2": {"close", "关闭"}}),
    ({"recording & focus (2/3)", "录音与焦点（2/3）"},
     {"button1": {"next", "下一步"}, "button2": {"close", "关闭"}}),
    ({"small windows & large text (3/3)", "小屏与大字体（3/3）"},
     {"button1": {"done", "完成"}, "button2": {"close", "关闭"}}),
)
LICENSE_CHOOSER_TITLES = {"open-source licenses & notices", "开源许可与声明"}
LICENSE_CHOOSER_ITEMS_EN = {
    "gpl-3.0 license (tinyasr upstream)",
    "third-party notices (silero / whisper / yodas, etc.)",
    "changes to the upstream web page (changes)",
    "privacy policy (local processing, logs and network)",
}
LICENSE_CHOOSER_ITEMS_ZH = {
    "gpl-3.0 许可证（tinyasr 上游）",
    "第三方组件通知（silero / whisper / yodas 等）",
    "对上游 web 页面的修改说明（changes）",
    "隐私政策（本机处理、日志与网络说明）",
}
LICENSE_CHOOSER_BUTTONS = {"button2": {"close", "关闭"}}
RECORDINGS_TITLES = {"recordings (1)", "录音文件（1）"}
RECORDINGS_BUTTONS = {
    "button1": {"clean up", "清理"},
    "button2": {"close", "关闭"},
    "button3": {"save", "保存本次录音"},
}
PRUNE_RECORDINGS_TITLES = {"clean up recordings", "清理录音"}
PRUNE_RECORDINGS_ITEMS_EN = {
    "keep only the latest 10", "keep only the latest 50",
    "keep only the latest 200", "delete all recordings",
}
PRUNE_RECORDINGS_ITEMS_ZH = {
    "只保留最近 10 条", "只保留最近 50 条",
    "只保留最近 200 条", "删除全部录音",
}
PRUNE_RECORDINGS_BUTTONS = {"button2": {"cancel", "取消"}}
WEBVIEW_TITLES = {"webview compatibility check failed", "webview 兼容性检查未通过"}
WEBVIEW_BUTTONS = {
    "button1": {"retry", "重试"},
    "button2": {"exit app", "退出应用"},
    "button3": {"open webview settings", "打开 webview 设置"},
}
MIC_TITLES = {"microphone permission required", "需要麦克风权限"}
MIC_BUTTONS = {
    "button1": {"grant", "重新授权"},
    "button2": {"cancel", "取消"},
    "button3": {"settings", "去设置"},
}
SYSTEM_MIC_DENY_LABELS = {"don't allow", "don’t allow", "deny", "不允许", "拒绝"}
SYNTHETIC_RECORDING = "rec-20270101-170000-en-1s.wav"

STARTUP_BUTTONS = {
    "button1": {"retry", "重试"},
    "button2": {"offline", "离线说明"},
    "button3": {"network", "网络设置"},
}
GUIDE_BUTTONS = {
    "button1": {"retry", "重试"},
    "button2": {"close", "关闭"},
}

MAIN_TEXT = {
    "title": {
        "tinyasr",
        "tinyasr offline transcription",
        "tinyasr 离线语音转写",
    },
    "subtitle": {
        "offline transcription · on-device",
        "离线语音转写 · 本机运行",
        "unofficial client · models not bundled · auto language detection with on-demand downloads · works offline after download",
        "非官方客户端 · 模型不随包分发 · 自动检测并按需下载 · 下载后可离线使用",
    },
}
MAIN_BUTTONS = {
    "btn_logs": {"menu", "菜单"},
    "btn_edit": {"edit / paste", "编辑 / 粘贴"},
    "btn_timeline": {"timeline", "时间轴"},
    "btn_models": {"model cache", "模型缓存"},
}

MENU_ITEMS = [
    {"features & updates", "功能与更新"},
    {"downloads & cache", "下载与缓存"},
    {"recordings", "录音文件"},
    {"transcript timeline", "转写时间轴"},
    {"recording & background settings", "录制与后台设置"},
    {"privacy & security", "隐私与安全"},
    {"page transcript history", "页面转写历史"},
    {"diagnostic log", "诊断日志"},
    {"recognition context", "识别上下文"},
    {"open-source licenses & notices", "开源许可与声明"},
    {"privacy policy", "隐私政策"},
    {"language", "界面语言"},
    {"appearance", "外观主题"},
    {"split-screen & foldable tips", "分屏与折叠屏使用提示"},
]
MENU_SECTIONS = {
    "features & data", "tools & privacy", "interface & tips",
    "功能与数据", "工具与隐私", "界面与提示",
}


def norm(text):
    return " ".join((text or "").split()).casefold()


def rid_tail(node):
    return (node.get("rid") or "").rsplit("/", 1)[-1]


def rect(node):
    m = BOUNDS_RE.fullmatch((node or {}).get("bounds") or "")
    if not m:
        raise RuntimeError("node has no parsable bounds: %r" % (node,))
    return tuple(map(int, m.groups()))


def inside(inner, outer):
    return (inner[0] >= outer[0] and inner[1] >= outer[1]
            and inner[2] <= outer[2] and inner[3] <= outer[3])


def overlaps(a, b):
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


class FontScaleCheck(Smoke):
    def __init__(self, args):
        super().__init__(args)
        self.failed = False
        self.orig_font_scale = None
        self.width = 0
        self.height = 0
        self.density = 0
        self.min_touch = 0
        self.version_name = ""
        self.version_code = ""
        self.network_state = None
        self.webview_provider = None
        self.webview_provider_disabled = False

    def log(self, message):
        print("[fontcheck] " + message, flush=True)

    def by_id(self, nodes, tail):
        return next((n for n in nodes if rid_tail(n) == tail), None)

    def title_node(self, nodes):
        return self.by_id(nodes, "alertTitle")

    def webview_node(self, nodes):
        # Once the page DOM is exposed to accessibility, the WebView container can
        # lose its resource-id/content-description while keeping its class/bounds.
        for n in nodes:
            if rid_tail(n) == "webview" or (n.get("cls") or "").lower().endswith("webview"):
                return n
            if norm(n.get("desc")) in {"transcription content", "转写内容"}:
                return n
        return None

    def read_screen_metrics(self):
        rc, out = self.adb_cmd("shell", "wm", "size", timeout=15)
        if rc != 0:
            raise RuntimeError("wm size failed: " + out[-300:])
        m = (re.search(r"Override size:\s*(\d+)x(\d+)", out)
             or re.search(r"Physical size:\s*(\d+)x(\d+)", out))
        if not m:
            raise RuntimeError("cannot parse wm size: " + out[-300:])
        self.width, self.height = int(m.group(1)), int(m.group(2))
        rc, out = self.adb_cmd("shell", "wm", "density", timeout=15)
        if rc != 0:
            raise RuntimeError("wm density failed: " + out[-300:])
        m = (re.search(r"Override density:\s*(\d+)", out)
             or re.search(r"Physical density:\s*(\d+)", out))
        if not m:
            raise RuntimeError("cannot parse wm density: " + out[-300:])
        self.density = int(m.group(1))
        self.min_touch = int(math.ceil(48.0 * self.density / 160.0))
        self.log("screen %dx%d density=%ddpi min_touch=%dpx (48dp)"
                 % (self.width, self.height, self.density, self.min_touch))

    def font_scale_value(self):
        rc, out = self.adb_cmd("shell", "settings", "get", "system", "font_scale", timeout=15)
        if rc != 0:
            raise RuntimeError("settings get system font_scale failed: " + out[-300:])
        lines = [x.strip() for x in out.splitlines() if x.strip()]
        return lines[-1] if lines else "null"

    def set_font_scale(self, value):
        if value in ("", "null"):
            rc, out = self.adb_cmd("shell", "settings", "delete", "system", "font_scale", timeout=15)
        else:
            rc, out = self.adb_cmd("shell", "settings", "put", "system", "font_scale", str(value), timeout=15)
        if rc != 0:
            raise RuntimeError("setting font_scale=%r failed: %s" % (value, out[-300:]))

    def read_version(self):
        rc, out = self.adb_cmd("shell", "dumpsys", "package", PACKAGE, timeout=20)
        if rc == 0:
            m = re.search(r"versionName=(\S+)", out)
            if m:
                self.version_name = m.group(1)
            m = re.search(r"versionCode=(\d+)", out)
            if m:
                self.version_code = m.group(1)
        if not self.version_name or not self.version_code:
            raise RuntimeError("cannot read installed versionName/versionCode")
        self.log("installed version %s (%s)" % (self.version_name, self.version_code))

    def read_network_state(self):
        state = {}
        for key in ("airplane_mode_on", "wifi_on", "mobile_data"):
            rc, out = self.adb_cmd("shell", "settings", "get", "global", key, timeout=15)
            if rc != 0:
                raise RuntimeError("settings get global %s failed: %s" % (key, out[-300:]))
            state[key] = out.strip().splitlines()[-1].strip() if out.strip() else "null"
        return state

    def enable_offline_isolation(self):
        self.network_state = self.read_network_state()
        self.log("offline isolation: saved airplane_mode_on=%s wifi_on=%s mobile_data=%s"
                 % (self.network_state["airplane_mode_on"], self.network_state["wifi_on"],
                    self.network_state["mobile_data"]))
        for cmd in (("cmd", "connectivity", "airplane-mode", "enable"),
                    ("svc", "wifi", "disable"), ("svc", "data", "disable")):
            rc, out = self.adb_cmd("shell", *cmd, timeout=20)
            if rc != 0:
                raise RuntimeError("offline isolation failed (%s): %s"
                                   % (" ".join(cmd), out[-300:]))
        time.sleep(3.0)
        active = self.read_network_state()
        self.log("offline isolation active: airplane_mode_on=%s wifi_on=%s mobile_data=%s"
                 % (active["airplane_mode_on"], active["wifi_on"], active["mobile_data"]))
        if active["airplane_mode_on"] != "1":
            raise RuntimeError("offline isolation did not enable airplane mode: %r" % active)

    def restore_network_state(self):
        if not self.network_state:
            return
        saved = self.network_state
        commands = []
        if saved["airplane_mode_on"] != "1":
            commands.append(("cmd", "connectivity", "airplane-mode", "disable"))
        commands.append(("svc", "wifi", "enable" if saved["wifi_on"] == "1" else "disable"))
        commands.append(("svc", "data", "enable" if saved["mobile_data"] == "1" else "disable"))
        for cmd in commands:
            rc, out = self.adb_cmd("shell", *cmd, timeout=20)
            if rc != 0:
                raise RuntimeError("restore network state failed (%s): %s"
                                   % (" ".join(cmd), out[-300:]))
        time.sleep(2.0)
        actual = self.read_network_state()
        deadline = time.time() + 10
        while actual != saved and time.time() < deadline:
            time.sleep(1.0)
            actual = self.read_network_state()
        self.log("network state restored: airplane_mode_on=%s wifi_on=%s mobile_data=%s"
                 % (actual["airplane_mode_on"], actual["wifi_on"], actual["mobile_data"]))
        if actual != saved:
            raise RuntimeError("network state restore mismatch: saved=%r actual=%r"
                               % (saved, actual))

    def viewport_for(self, nodes, preferred_tail, fallback):
        node = self.by_id(nodes, preferred_tail)
        return rect(node) if node is not None else fallback

    def validate_button(self, nodes, tail, labels, viewport, where):
        node = self.by_id(nodes, tail)
        if node is None:
            raise RuntimeError("%s: %s button (%s) is missing or clipped at large font"
                               % (where, tail, "/".join(sorted(labels))))
        if "button" not in (node.get("cls") or "").lower():
            raise RuntimeError("%s: %s is not a Button: %r" % (where, tail, node))
        text = norm(node.get("text"))
        if text not in labels:
            raise RuntimeError("%s: %s label %r not in expected %r"
                               % (where, tail, node.get("text"), sorted(labels)))
        r = rect(node)
        w, h = r[2] - r[0], r[3] - r[1]
        if w < self.min_touch or h < self.min_touch:
            raise RuntimeError("%s: %s label %r is %dx%dpx, below 48dp (%dpx)"
                               % (where, tail, node.get("text"), w, h, self.min_touch))
        if not inside(r, (0, 0, self.width, self.height)):
            raise RuntimeError("%s: %s %r extends outside screen: %r" % (where, tail, node.get("text"), r))
        if not inside(r, viewport):
            raise RuntimeError("%s: %s %r is clipped by button panel %r: %r"
                               % (where, tail, node.get("text"), viewport, r))
        return node

    def check_dialog_buttons(self, nodes, expected, where):
        panel = self.by_id(nodes, "buttonPanel")
        viewport = rect(panel) if panel is not None else (0, 0, self.width, self.height)
        buttons = {}
        for tail, labels in expected.items():
            buttons[tail] = self.validate_button(nodes, tail, {norm(x) for x in labels}, viewport, where)
        rects = [rect(buttons[t]) for t in expected]
        for i in range(len(rects)):
            for j in range(i + 1, len(rects)):
                if overlaps(rects[i], rects[j]):
                    raise RuntimeError("%s: dialog buttons overlap: %r and %r"
                                       % (where, rects[i], rects[j]))
        return buttons

    def check_labeled_buttons(self, nodes, expected, viewport, where):
        buttons = {}
        for name, labels in expected.items():
            wanted = {norm(x) for x in labels}
            node = next((n for n in nodes
                         if "button" in (n.get("cls") or "").lower()
                         and norm(n.get("text")) in wanted), None)
            if node is None:
                raise RuntimeError("%s: %s button (%s) is missing or clipped at large font"
                                   % (where, name, "/".join(sorted(labels))))
            r = rect(node)
            w, h = r[2] - r[0], r[3] - r[1]
            if w < self.min_touch or h < self.min_touch:
                raise RuntimeError("%s: %s label %r is %dx%dpx, below 48dp (%dpx)"
                                   % (where, name, node.get("text"), w, h, self.min_touch))
            if not inside(r, (0, 0, self.width, self.height)):
                raise RuntimeError("%s: %s %r extends outside screen: %r"
                                   % (where, name, node.get("text"), r))
            if not inside(r, viewport):
                raise RuntimeError("%s: %s %r is clipped by custom view %r: %r"
                                   % (where, name, node.get("text"), viewport, r))
            buttons[name] = node
        rects = [(name, rect(node)) for name, node in buttons.items()]
        for i in range(len(rects)):
            for j in range(i + 1, len(rects)):
                if overlaps(rects[i][1], rects[j][1]):
                    raise RuntimeError("%s: buttons overlap: %s %r and %s %r"
                                       % (where, rects[i][0], rects[i][1],
                                          rects[j][0], rects[j][1]))
        return buttons

    def check_two_button_confirm(self, nodes, titles, expected, where):
        """Validate a standard two-button AlertDialog without accepting its action."""
        wanted = {norm(x) for x in titles}
        title = self.title_node(nodes)
        if title is None or norm(title.get("text")) not in wanted:
            raise RuntimeError("%s: title %r not recognized"
                               % (where, title.get("text") if title else None))
        if "…" in (title.get("text") or "") or "..." in (title.get("text") or ""):
            raise RuntimeError("%s: title is ellipsized: %r" % (where, title.get("text")))
        if not inside(rect(title), (0, 0, self.width, self.height)):
            raise RuntimeError("%s: title is outside screen: %r" % (where, rect(title),))
        msg = self.by_id(nodes, "message")
        if msg is None or not (msg.get("text") or "").strip():
            raise RuntimeError("%s: message is missing" % where)
        panels = [rect(title), rect(msg)]
        panel = self.by_id(nodes, "buttonPanel")
        if panel is not None:
            if overlaps(rect(msg), rect(panel)):
                raise RuntimeError("%s: message overlaps button panel: %r vs %r"
                                   % (where, rect(msg), rect(panel)))
            panels.append(rect(panel))
        for i in range(len(panels)):
            for j in range(i + 1, len(panels)):
                if overlaps(panels[i], panels[j]):
                    raise RuntimeError("%s: title/message/button panel overlap: %r and %r"
                                       % (where, panels[i], panels[j]))
        if self.by_id(nodes, "button3") is not None:
            raise RuntimeError("%s: unexpected third button on two-button dialog" % where)
        return self.check_dialog_buttons(nodes, expected, where)

    def check_diagnostic_confirm(self, nodes, titles, expected, where):
        """Validate the custom diagnostic export confirmation (scroll, redact checkbox, in-view buttons)."""
        wanted = {norm(x) for x in titles}
        title = self.title_node(nodes)
        if title is None or norm(title.get("text")) not in wanted:
            raise RuntimeError("%s: title %r not recognized"
                               % (where, title.get("text") if title else None))
        if "…" in (title.get("text") or "") or "..." in (title.get("text") or ""):
            raise RuntimeError("%s: title is ellipsized: %r" % (where, title.get("text")))
        if not inside(rect(title), (0, 0, self.width, self.height)):
            raise RuntimeError("%s: title is outside screen: %r" % (where, rect(title),))
        scrolls = [n for n in nodes if (n.get("cls") or "").lower().endswith("scrollview")]
        if not scrolls:
            raise RuntimeError("%s: message ScrollView is missing" % where)
        scroll = max(scrolls, key=lambda n: ((rect(n)[2] - rect(n)[0]) * (rect(n)[3] - rect(n)[1])))
        sr = rect(scroll)
        if not inside(sr, (0, 0, self.width, self.height)) or sr[2] <= sr[0] or sr[3] <= sr[1]:
            raise RuntimeError("%s: message ScrollView bounds invalid: %r" % (where, sr))
        # The long message lives inside the ScrollView, so its own bounds may be
        # taller than the viewport; require its top/left/right to start inside.
        msgs = [n for n in nodes
                if "textview" in (n.get("cls") or "").lower()
                and n is not title and n is not self.by_id(nodes, "message")
                and len((n.get("text") or "").strip()) >= 40]
        if not msgs:
            raise RuntimeError("%s: scrollable message text is missing" % where)
        msg = max(msgs, key=lambda n: len(n.get("text") or ""))
        mr = rect(msg)
        if not (mr[0] >= sr[0] and mr[1] >= sr[1] and mr[2] <= sr[2] and overlaps(mr, sr)):
            raise RuntimeError("%s: message text does not start inside message ScrollView: %r vs %r"
                               % (where, mr, sr))
        checkbox = next((n for n in nodes
                         if "checkbox" in (n.get("cls") or "").lower()), None)
        if checkbox is None:
            raise RuntimeError("%s: redaction checkbox is missing" % where)
        label = norm(checkbox.get("text"))
        if not any(token in label for token in ("redacted export", "脱敏导出")):
            raise RuntimeError("%s: unexpected redaction checkbox label: %r"
                               % (where, checkbox.get("text")))
        cb = rect(checkbox)
        if (cb[2] - cb[0] < self.min_touch or cb[3] - cb[1] < self.min_touch
                or not inside(cb, (0, 0, self.width, self.height))):
            raise RuntimeError("%s: redaction checkbox is below 48dp or outside screen: %r"
                               % (where, cb))
        buttons = self.check_labeled_buttons(nodes, expected,
                                             (0, 0, self.width, self.height), where)
        blocks = [("title", rect(title)), ("message ScrollView", sr),
                  ("redaction checkbox", cb)]
        blocks += [(name, rect(node)) for name, node in buttons.items()]
        for i in range(len(blocks)):
            for j in range(i + 1, len(blocks)):
                if overlaps(blocks[i][1], blocks[j][1]):
                    raise RuntimeError("%s: %s overlaps %s: %r vs %r"
                                       % (where, blocks[i][0], blocks[j][0],
                                          blocks[i][1], blocks[j][1]))
        return buttons

    def check_prune_recordings_dialog(self, nodes):
        """Validate the 'Clean up recordings' list dialog without choosing a prune action."""
        where = "clean up recordings dialog"
        title = self.title_node(nodes)
        if title is None or norm(title.get("text")) not in {norm(x) for x in PRUNE_RECORDINGS_TITLES}:
            raise RuntimeError("%s: title %r not recognized"
                               % (where, title.get("text") if title else None))
        if "…" in (title.get("text") or "") or "..." in (title.get("text") or ""):
            raise RuntimeError("%s: title is ellipsized: %r" % (where, title.get("text")))
        tr = rect(title)
        if not inside(tr, (0, 0, self.width, self.height)):
            raise RuntimeError("%s: title is outside screen: %r" % (where, tr))
        list_node = self.by_id(nodes, "select_dialog_listview")
        if list_node is None:
            raise RuntimeError("%s: options list is missing" % where)
        lr = rect(list_node)
        if not inside(lr, (0, 0, self.width, self.height)) or lr[2] <= lr[0] or lr[3] <= lr[1]:
            raise RuntimeError("%s: options list bounds invalid: %r" % (where, lr))
        panel = self.by_id(nodes, "buttonPanel")
        if panel is None:
            raise RuntimeError("%s: buttonPanel is missing" % where)
        pr = rect(panel)
        if not inside(pr, (0, 0, self.width, self.height)) or pr[2] <= pr[0] or pr[3] <= pr[1]:
            raise RuntimeError("%s: buttonPanel bounds invalid: %r" % (where, pr))
        blocks = [("title", tr), ("options list", lr), ("buttonPanel", pr)]
        for i in range(len(blocks)):
            for j in range(i + 1, len(blocks)):
                if overlaps(blocks[i][1], blocks[j][1]):
                    raise RuntimeError("%s: %s overlaps %s: %r vs %r"
                                       % (where, blocks[i][0], blocks[j][0],
                                          blocks[i][1], blocks[j][1]))
        if self.by_id(nodes, "button1") is not None or self.by_id(nodes, "button3") is not None:
            raise RuntimeError("%s: unexpected extra dialog button" % where)
        rows = [n for n in nodes if rid_tail(n) == "text1" and inside(rect(n), lr)]
        labels = {norm(n.get("text")) for n in rows}
        missing_en = PRUNE_RECORDINGS_ITEMS_EN - labels
        missing_zh = PRUNE_RECORDINGS_ITEMS_ZH - labels
        if missing_en and missing_zh:
            raise RuntimeError("%s: options not fully visible (en missing=%r, zh missing=%r)"
                               % (where, sorted(missing_en), sorted(missing_zh)))
        for row in rows:
            rr = rect(row)
            if rr[2] - rr[0] < self.min_touch or rr[3] - rr[1] < self.min_touch:
                raise RuntimeError("%s: option %r is below 48dp: %r"
                                   % (where, row.get("text"), rr))
        return self.check_dialog_buttons(nodes, PRUNE_RECORDINGS_BUTTONS, where)

    def check_simple_list_dialog(self, nodes, titles, items_en, items_zh, buttons, where,
                                 allow_scroll=False):
        """Validate a list/single-choice dialog with one negative button; never choose an item."""
        seen = set()
        for attempt in range(1, 7):
            title = self.title_node(nodes)
            if title is None or norm(title.get("text")) not in {norm(x) for x in titles}:
                raise RuntimeError("%s: title %r not recognized"
                                   % (where, title.get("text") if title else None))
            if "…" in (title.get("text") or "") or "..." in (title.get("text") or ""):
                raise RuntimeError("%s: title is ellipsized: %r" % (where, title.get("text")))
            tr = rect(title)
            if not inside(tr, (0, 0, self.width, self.height)):
                raise RuntimeError("%s: title is outside screen: %r" % (where, tr))
            list_node = self.by_id(nodes, "select_dialog_listview")
            if list_node is None:
                raise RuntimeError("%s: options list is missing" % where)
            lr = rect(list_node)
            if not inside(lr, (0, 0, self.width, self.height)) or lr[2] <= lr[0] or lr[3] <= lr[1]:
                raise RuntimeError("%s: options list bounds invalid: %r" % (where, lr))
            panel = self.by_id(nodes, "buttonPanel")
            if panel is None:
                raise RuntimeError("%s: buttonPanel is missing" % where)
            pr = rect(panel)
            if not inside(pr, (0, 0, self.width, self.height)) or pr[2] <= pr[0] or pr[3] <= pr[1]:
                raise RuntimeError("%s: buttonPanel bounds invalid: %r" % (where, pr))
            blocks = [("title", tr), ("options list", lr), ("buttonPanel", pr)]
            for i in range(len(blocks)):
                for j in range(i + 1, len(blocks)):
                    if overlaps(blocks[i][1], blocks[j][1]):
                        raise RuntimeError("%s: %s overlaps %s: %r vs %r"
                                           % (where, blocks[i][0], blocks[j][0],
                                              blocks[i][1], blocks[j][1]))
            for tail in ("button1", "button3"):
                if tail not in buttons and self.by_id(nodes, tail) is not None:
                    raise RuntimeError("%s: unexpected extra dialog button %s" % (where, tail))
            rows = [n for n in nodes if rid_tail(n) == "text1" and inside(rect(n), lr)]
            # A partially clipped row has a height below 48dp; do not count it
            # as fully visible until it is scrolled completely into the list.
            for row in rows:
                rr = rect(row)
                if rr[2] - rr[0] >= self.min_touch and rr[3] - rr[1] >= self.min_touch:
                    seen.add(norm(row.get("text")))
            missing_en = items_en - seen
            missing_zh = items_zh - seen
            if not missing_en or not missing_zh:
                return self.check_dialog_buttons(nodes, buttons, where)
            if not allow_scroll or attempt == 6:
                raise RuntimeError("%s: options not fully visible/reachable (en missing=%r, "
                                   "zh missing=%r)" % (where, sorted(missing_en), sorted(missing_zh)))
            # Scroll down inside the options list only, then re-read the dialog.
            x = (lr[0] + lr[2]) // 2
            span = lr[3] - lr[1]
            self.adb_cmd("shell", "input", "swipe", str(x),
                         str(lr[3] - max(40, span // 4)), str(x),
                         str(lr[1] + max(40, span // 4)), "450", timeout=20)
            time.sleep(0.8)
            nodes = self.dump_ui()
        raise RuntimeError("%s: unreachable" % where)

    def check_startup_dialog(self, nodes):
        title = self.title_node(nodes)
        if title is None or norm(title.get("text")) not in {norm(x) for x in FAILURE_TITLES}:
            raise RuntimeError("startup failure dialog title not recognized")
        tr = rect(title)
        if not inside(tr, (0, 0, self.width, self.height)):
            raise RuntimeError("startup failure dialog title is outside screen: %r" % (tr,))
        msg = self.by_id(nodes, "message")
        if msg is None or not (msg.get("text") or "").strip():
            raise RuntimeError("startup failure dialog message is missing")
        self.check_dialog_buttons(nodes, STARTUP_BUTTONS, "startup failure dialog")
        self.log("startup failure dialog: Retry/Network/Offline visible, non-overlapping and >=48dp")

        offline = self.by_id(nodes, "button2")
        self.tap(offline)
        nodes = self.wait_nodes(
            lambda ns: self.title_node(ns) is not None
            and norm(self.title_node(ns).get("text")) in {norm(x) for x in GUIDE_TITLES},
            self.args.timeout, "offline guide dialog")
        msg = self.by_id(nodes, "message")
        if msg is None or not (msg.get("text") or "").strip():
            raise RuntimeError("offline guide message is missing")
        self.check_dialog_buttons(nodes, GUIDE_BUTTONS, "offline guide")
        self.log("offline guide: Close/Retry visible, non-overlapping and >=48dp")
        self.tap(self.by_id(nodes, "button2"))
        # Closing the guide returns to the main page (or shows onboarding next);
        # dismiss_dialogs() settles the remaining first-run UI.
        time.sleep(0.8)

    def wait_launch_state(self, timeout):
        deadline = time.time() + timeout
        last = []
        failure_titles = {norm(x) for x in FAILURE_TITLES}
        while time.time() < deadline:
            last = self.dump_ui()
            title = self.title_node(last)
            if title is not None and norm(title.get("text")) in failure_titles:
                return "failure", last
            if self.onboarding_stage(last) in (1, 2, 3):
                return "onboarding", last
            if self.by_id(last, "btn_logs") is not None:
                return "main", last
            time.sleep(0.8)
        visible = "; ".join(sorted({n["text"] or n["desc"] for n in last if n["text"] or n["desc"]})[:18])
        raise RuntimeError("timed out waiting for startup dialog or main controls; visible=%s" % visible[:700])

    def onboarding_stage(self, nodes):
        title = self.title_node(nodes)
        if title is None:
            return None
        m = re.search(r"[（(]([123])/3[)）]\s*$", (title.get("text") or "").strip())
        return int(m.group(1)) if m else None

    def check_onboarding(self):
        nodes = self.wait_nodes(lambda ns: self.onboarding_stage(ns) in (1, 2, 3),
                                self.args.timeout, "onboarding guide on fresh app data")
        stage = self.onboarding_stage(nodes)
        while stage < 3:
            nxt = None
            for tail in ("button1", "button2", "button3"):
                n = self.by_id(nodes, tail)
                if n is not None and norm(n.get("text")) in {"next", "下一步"}:
                    nxt = n
                    break
            if nxt is None:
                raise RuntimeError("onboarding step %d has no Next button" % stage)
            self.tap(nxt)
            nodes = self.wait_nodes(lambda ns, want=stage + 1: self.onboarding_stage(ns) == want,
                                    self.args.timeout, "onboarding step %d" % (stage + 1))
            stage += 1
        # Let the dialog's posted button-panel layout adjustment run before asserting.
        time.sleep(0.8)
        nodes = self.dump_ui()
        title = self.title_node(nodes)
        msg = self.by_id(nodes, "message")
        if title is None or not (title.get("text") or "").strip():
            raise RuntimeError("onboarding 3/3 title is missing")
        if msg is None or not (msg.get("text") or "").strip():
            raise RuntimeError("onboarding 3/3 message is missing")
        if "…" in (title.get("text") or "") or "..." in (title.get("text") or ""):
            raise RuntimeError("onboarding 3/3 title is ellipsized: %r" % title.get("text"))
        self.check_dialog_buttons(nodes, ONBOARDING_BUTTONS, "onboarding 3/3")
        self.log("onboarding 3/3: Done/Skip/Features visible, non-overlapping and >=48dp")
        self.tap(self.by_id(nodes, "button2"))
        self.wait_nodes(lambda ns: self.onboarding_stage(ns) is None,
                        self.args.timeout, "onboarding dismissed")

    def check_main_page(self):
        nodes = self.wait_nodes(lambda ns: self.by_id(ns, "btn_logs") is not None,
                                self.args.timeout, "main controls after onboarding")
        screen = (0, 0, self.width, self.height)
        rects = {}
        for tail, labels in MAIN_TEXT.items():
            node = self.by_id(nodes, tail)
            if node is None:
                raise RuntimeError("main page: %s is missing at font_scale=%s"
                                   % (tail, self.args.font_scale))
            if norm(node.get("text")) not in {norm(x) for x in labels}:
                raise RuntimeError("main page: %s label %r is incomplete or unexpected"
                                   % (tail, node.get("text")))
            r = rect(node)
            if not inside(r, screen) or r[2] <= r[0] or r[3] <= r[1]:
                raise RuntimeError("main page: %s bounds invalid: %r" % (tail, r))
            if "…" in (node.get("text") or "") or "..." in (node.get("text") or ""):
                raise RuntimeError("main page: %s text is ellipsized: %r" % (tail, node.get("text")))
            rects[tail] = r
        for tail, labels in MAIN_BUTTONS.items():
            node = self.validate_button(nodes, tail, {norm(x) for x in labels}, screen,
                                        "main page")
            if norm(node.get("desc")) not in {norm(x) for x in labels}:
                raise RuntimeError("main page: %s content-description %r is incomplete"
                                   % (tail, node.get("desc")))
            if "…" in (node.get("text") or "") or "..." in (node.get("text") or ""):
                raise RuntimeError("main page: %s text is ellipsized: %r" % (tail, node.get("text")))
            rects[tail] = rect(node)
        webview = self.webview_node(nodes)
        if webview is None:
            raise RuntimeError("main page: webview is missing")
        rects["webview"] = rect(webview)
        wr = rects["webview"]
        if not inside(wr, screen) or wr[2] <= wr[0] or wr[3] <= wr[1]:
            raise RuntimeError("main page: webview bounds invalid: %r" % (wr,))
        groups = [("title", "subtitle"), ("title", "btn_logs"), ("subtitle", "btn_logs"),
                  ("title", "webview"), ("subtitle", "webview"), ("btn_logs", "webview"),
                  ("btn_edit", "btn_timeline"), ("btn_timeline", "btn_models"),
                  ("btn_edit", "btn_models"),
                  ("webview", "btn_edit"), ("webview", "btn_timeline"),
                  ("webview", "btn_models")]
        for a, b in groups:
            if overlaps(rects[a], rects[b]):
                raise RuntimeError("main page: %s overlaps %s at large font: %r vs %r"
                                   % (a, b, rects[a], rects[b]))
        self.log("main page: title/subtitle and Menu+3 buttons full, non-overlapping, >=48dp; "
                 "webview height %dpx" % (wr[3] - wr[1]))

    def menu_key(self, text):
        nt = norm(text)
        for i, labels in enumerate(MENU_ITEMS):
            if nt in {norm(x) for x in labels}:
                return i
            if i == 8:
                for label in labels:
                    if nt.startswith(norm(label) + " · "):
                        return i
        return None

    def visible_menu_items(self, nodes, list_rect):
        found = {}
        for n in nodes:
            if rid_tail(n) != "text1":
                continue
            text_r = rect(n)
            if not inside(text_r, list_rect) or text_r[2] <= text_r[0] or text_r[3] <= text_r[1]:
                continue
            key = self.menu_key(n.get("text"))
            if key is None:
                continue
            if key in found:
                continue
            # v1.8.29: the title is only one TextView inside a two-line row; measure the
            # enclosing row container (largest ancestor inside the list viewport) so the
            # touch-target assertion applies to the actual ListView row, not just its title.
            r = text_r
            best_area = 0
            for bounds in n.get("ancestor_bounds", []):
                m = BOUNDS_RE.fullmatch(bounds or "")
                if not m:
                    continue
                candidate = tuple(map(int, m.groups()))
                if (candidate[2] <= candidate[0] or candidate[3] <= candidate[1]
                        or candidate == list_rect or not inside(candidate, list_rect)):
                    continue
                area = (candidate[2] - candidate[0]) * (candidate[3] - candidate[1])
                if area > best_area:
                    best_area = area
                    r = candidate
            if r[3] - r[1] < self.min_touch:
                # UIAutomator clips partially visible rows to the list viewport; an item
                # touching the top/bottom edge is a scroll fragment, not a short row.
                if r[1] <= list_rect[1] or r[3] >= list_rect[3]:
                    continue
                raise RuntimeError("menu item %r is only %dpx tall (below 48dp=%dpx): %r"
                                   % (n.get("text"), r[3] - r[1], self.min_touch, r))
            found[key] = n
        return found

    def visible_menu_sections(self, nodes, list_rect):
        found = set()
        for n in nodes:
            if rid_tail(n) != "menu_section":
                continue
            r = rect(n)
            if not inside(r, list_rect) or r[2] <= r[0] or r[3] <= r[1]:
                continue
            text = norm(n.get("text"))
            if text in {norm(x) for x in MENU_SECTIONS}:
                found.add(text)
        return found

    def check_menu(self):
        nodes = self.dump_ui()
        self.tap(self.by_id(nodes, "btn_logs"))
        nodes = self.wait_nodes(
            lambda ns: self.by_id(ns, "select_dialog_listview") is not None
            and self.title_node(ns) is not None,
            self.args.timeout, "menu dialog")
        title = self.title_node(nodes)
        expected_titles = {
            "menu · %s (%s)" % (self.version_name, self.version_code),
            "菜单 · %s (%s)" % (self.version_name, self.version_code),
        }
        if norm(title.get("text")) not in {norm(x) for x in expected_titles}:
            raise RuntimeError("menu title %r does not match installed version: %r"
                               % (title.get("text"), sorted(expected_titles)))
        tr = rect(title)
        if not inside(tr, (0, 0, self.width, self.height)):
            raise RuntimeError("menu title is outside screen: %r" % (tr,))
        list_node = self.by_id(nodes, "select_dialog_listview")
        list_rect = rect(list_node)
        if not inside(list_rect, (0, 0, self.width, self.height)):
            raise RuntimeError("menu list bounds are outside screen: %r" % (list_rect,))
        panel = self.viewport_for(nodes, "buttonPanel", (0, 0, self.width, self.height))
        close = self.find_button(nodes, ["CLOSE", "关闭"])
        if close is None:
            raise RuntimeError("menu CLOSE button is missing at large font")
        close_r = rect(close)
        cw, ch = close_r[2] - close_r[0], close_r[3] - close_r[1]
        if cw < self.min_touch or ch < self.min_touch:
            raise RuntimeError("menu CLOSE is %dx%dpx, below 48dp (%dpx)"
                               % (cw, ch, self.min_touch))
        if not inside(close_r, panel) or not inside(close_r, (0, 0, self.width, self.height)):
            raise RuntimeError("menu CLOSE is clipped or outside screen: %r (panel %r)"
                               % (close_r, panel))
        top = self.visible_menu_items(nodes, list_rect)
        if not top:
            raise RuntimeError("menu top snapshot has no fully visible item")
        seen = set(top)
        sections = self.visible_menu_sections(nodes, list_rect)
        self.log("menu top: title %r, %d/%d items fully visible, CLOSE %dx%dpx"
                 % (title.get("text"), len(top), len(MENU_ITEMS), cw, ch))
        for _ in range(24):
            if len(seen) >= len(MENU_ITEMS):
                break
            cur = self.dump_ui()
            list_node = self.by_id(cur, "select_dialog_listview")
            if list_node is None:
                raise RuntimeError("menu list disappeared while scrolling")
            lr = rect(list_node)
            x = (lr[0] + lr[2]) // 2
            span = lr[3] - lr[1]
            y1 = lr[3] - max(40, span // 6)
            y2 = lr[1] + max(40, span // 6)
            self.adb_cmd("shell", "input", "swipe", str(x), str(y1), str(x), str(y2),
                         "450", timeout=20)
            time.sleep(0.9)
            cur = self.dump_ui()
            cur_list = self.by_id(cur, "select_dialog_listview")
            if cur_list is None:
                raise RuntimeError("menu list disappeared while scrolling")
            seen.update(self.visible_menu_items(cur, rect(cur_list)))
            sections.update(self.visible_menu_sections(cur, rect(cur_list)))
            close = self.find_button(cur, ["CLOSE", "关闭"])
            if close is None or not inside(rect(close), self.viewport_for(
                    cur, "buttonPanel", (0, 0, self.width, self.height))):
                raise RuntimeError("menu CLOSE disappeared after scrolling")
        missing = set(range(len(MENU_ITEMS))) - seen
        if missing:
            raise RuntimeError("not all menu items became fully visible while scrolling; missing %r"
                               % [(i + 1, sorted(MENU_ITEMS[i])[0]) for i in sorted(missing)])
        sections_en = {"features & data", "tools & privacy", "interface & tips"}
        sections_zh = {"功能与数据", "工具与隐私", "界面与提示"}
        if not (sections_en <= sections or sections_zh <= sections):
            raise RuntimeError("not all menu section headers became visible: %r" % sorted(sections))
        self.log("menu scroll: all %d/%d items fully visible at >=48dp across 3 section headers; "
                 "CLOSE remained visible" % (len(MENU_ITEMS), len(MENU_ITEMS)))
        nodes = self.dump_ui()
        close = self.find_button(nodes, ["CLOSE", "关闭"])
        if close is None:
            raise RuntimeError("menu CLOSE missing before closing")
        self.tap(close)
        self.wait_nodes(lambda ns: self.by_id(ns, "select_dialog_listview") is None
                        and self.by_id(ns, "btn_logs") is not None,
                        self.args.timeout, "menu close")

    def open_menu_item(self, key, label):
        nodes = self.dump_ui()
        self.tap(self.by_id(nodes, "btn_logs"))
        nodes = self.wait_nodes(lambda ns: self.by_id(ns, "select_dialog_listview") is not None,
                                self.args.timeout, "menu for " + label)
        target = None
        for _ in range(24):
            list_node = self.by_id(nodes, "select_dialog_listview")
            if list_node is None:
                raise RuntimeError("menu list disappeared before opening " + label)
            lr = rect(list_node)
            target = self.visible_menu_items(nodes, lr).get(key)
            if target is not None:
                break
            x = (lr[0] + lr[2]) // 2
            span = lr[3] - lr[1]
            self.adb_cmd("shell", "input", "swipe", str(x),
                         str(lr[3] - max(40, span // 6)), str(x),
                         str(lr[1] + max(40, span // 6)), "450", timeout=20)
            time.sleep(0.9)
            nodes = self.dump_ui()
        if target is None:
            raise RuntimeError("menu item %r never became fully visible" % label)
        self.tap(target)

    def check_custom_dialog_frame(self, nodes, titles, buttons, where, require_edit_text=False):
        title = self.title_node(nodes)
        if title is None or norm(title.get("text")) not in {norm(x) for x in titles}:
            raise RuntimeError("%s: title %r not recognized" % (where, title.get("text") if title else None))
        if "…" in (title.get("text") or "") or "..." in (title.get("text") or ""):
            raise RuntimeError("%s: title is ellipsized: %r" % (where, title.get("text")))
        tr = rect(title)
        if not inside(tr, (0, 0, self.width, self.height)):
            raise RuntimeError("%s: title is outside screen: %r" % (where, tr))
        custom = self.by_id(nodes, "customPanel")
        panel = self.by_id(nodes, "buttonPanel")
        if custom is None or panel is None:
            raise RuntimeError("%s: customPanel/buttonPanel missing" % where)
        cr, pr = rect(custom), rect(panel)
        if not inside(cr, (0, 0, self.width, self.height)) or cr[2] <= cr[0] or cr[3] <= cr[1]:
            raise RuntimeError("%s: custom view bounds invalid: %r" % (where, cr))
        if overlaps(cr, pr):
            raise RuntimeError("%s: custom view overlaps button panel: %r vs %r" % (where, cr, pr))
        if require_edit_text:
            edits = [n for n in nodes if (n.get("cls") or "").lower().endswith("edittext")]
            if not edits:
                raise RuntimeError("%s: EditText is missing" % where)
            er = rect(edits[0])
            if not inside(er, cr) or er[2] <= er[0] or er[3] <= er[1]:
                raise RuntimeError("%s: EditText bounds invalid or outside custom view: %r" % (where, er))
        self.check_dialog_buttons(nodes, buttons, where)

    def check_page_history_dialog(self):
        self.open_menu_item(6, "page transcript history")
        nodes = self.wait_nodes(
            lambda ns: self.title_node(ns) is not None
            and norm(self.title_node(ns).get("text")) in {norm(x) for x in PAGE_HISTORY_TITLES},
            self.args.timeout, "page history dialog")
        time.sleep(0.6)
        nodes = self.dump_ui()
        msg = self.by_id(nodes, "message")
        if msg is None or not (msg.get("text") or "").strip():
            raise RuntimeError("page history dialog message is missing")
        self.check_dialog_buttons(nodes, PAGE_HISTORY_BUTTONS, "page history dialog")
        self.log("page history dialog: Turn on/Cancel/Clear history visible, "
                 "non-overlapping and >=48dp")
        self.tap(self.by_id(nodes, "button3"))
        nodes = self.wait_nodes(
            lambda ns: self.title_node(ns) is not None
            and norm(self.title_node(ns).get("text")) in {norm(x) for x in PAGE_HISTORY_CONFIRM_TITLES},
            self.args.timeout, "clear page history confirmation")
        time.sleep(0.6)
        nodes = self.dump_ui()
        self.check_two_button_confirm(nodes, PAGE_HISTORY_CONFIRM_TITLES,
                                      PAGE_HISTORY_CONFIRM_BUTTONS,
                                      "clear page history confirmation")
        self.log("clear page history confirmation: message and Clear/Cancel buttons visible, "
                 "non-overlapping and >=48dp")
        self.tap(self.by_id(nodes, "button2"))
        self.wait_nodes(lambda ns: self.by_id(ns, "btn_logs") is not None
                        and self.title_node(ns) is None and self.by_id(ns, "select_dialog_listview") is None,
                        self.args.timeout, "main page after clear-history Cancel")

    def check_edit_dialog(self):
        nodes = self.dump_ui()
        self.tap(self.by_id(nodes, "btn_edit"))
        nodes = self.wait_nodes(
            lambda ns: self.title_node(ns) is not None
            and norm(self.title_node(ns).get("text")) in {norm(x) for x in EDIT_TITLES},
            self.args.timeout, "edit/paste dialog")
        time.sleep(0.6)
        nodes = self.dump_ui()
        self.check_custom_dialog_frame(nodes, EDIT_TITLES, EDIT_BUTTONS,
                                       "edit/paste dialog", require_edit_text=True)
        self.log("edit/paste dialog: Copy all/Close/Paste visible, non-overlapping and >=48dp; "
                 "EditText stays inside custom view")
        self.tap(self.by_id(nodes, "button2"))
        self.wait_nodes(lambda ns: self.by_id(ns, "btn_logs") is not None
                        and self.title_node(ns) is None,
                        self.args.timeout, "main page after edit/paste Close")

    def check_context_dialog(self):
        self.open_menu_item(8, "recognition context")
        nodes = self.wait_nodes(
            lambda ns: self.title_node(ns) is not None
            and norm(self.title_node(ns).get("text")) in {norm(x) for x in CONTEXT_TITLES},
            self.args.timeout, "recognition context dialog")
        time.sleep(0.6)
        nodes = self.dump_ui()
        self.check_custom_dialog_frame(nodes, CONTEXT_TITLES, CONTEXT_BUTTONS,
                                       "recognition context dialog")
        self.log("recognition context dialog: Save/Cancel/Clear saved visible, "
                 "non-overlapping and >=48dp; custom view separate from button panel")
        self.tap(self.by_id(nodes, "button2"))
        self.wait_nodes(lambda ns: self.by_id(ns, "btn_logs") is not None
                        and self.title_node(ns) is None,
                        self.args.timeout, "main page after recognition context Cancel")

    def check_diagnostics_and_about(self):
        self.open_menu_item(7, "diagnostic log")
        diagnostic_titles = {norm(x) for x in DIAGNOSTIC_TITLES}
        nodes = self.wait_nodes(
            lambda ns: self.title_node(ns) is not None
            and norm(self.title_node(ns).get("text")) in diagnostic_titles,
            self.args.timeout, "diagnostic log dialog")
        time.sleep(0.8)
        nodes = self.dump_ui()
        title = self.title_node(nodes)
        if title is None or norm(title.get("text")) not in diagnostic_titles:
            raise RuntimeError("diagnostic log dialog: title not recognized")
        if "…" in (title.get("text") or "") or "..." in (title.get("text") or ""):
            raise RuntimeError("diagnostic log dialog: title is ellipsized: %r" % title.get("text"))
        if not inside(rect(title), (0, 0, self.width, self.height)):
            raise RuntimeError("diagnostic log dialog: title is outside screen: %r" % (rect(title),))
        custom = self.by_id(nodes, "customPanel")
        if custom is None:
            raise RuntimeError("diagnostic log dialog: customPanel is missing")
        cr = rect(custom)
        if not inside(cr, (0, 0, self.width, self.height)) or cr[2] <= cr[0] or cr[3] <= cr[1]:
            raise RuntimeError("diagnostic log dialog: custom view bounds invalid: %r" % (cr,))
        buttons = self.check_labeled_buttons(nodes, DIAGNOSTIC_BUTTONS, cr,
                                             "diagnostic log dialog")
        edits = [n for n in nodes if (n.get("cls") or "").lower().endswith("edittext")]
        if not edits:
            raise RuntimeError("diagnostic log dialog: search field is missing")
        er = rect(edits[0])
        if not inside(er, cr) or er[2] <= er[0] or er[3] <= er[1]:
            raise RuntimeError("diagnostic log dialog: search field bounds invalid or outside custom view: %r" % (er,))
        if er[3] - er[1] < self.min_touch:
            raise RuntimeError("diagnostic log dialog: search field is only %dpx tall, below 48dp (%dpx)"
                               % (er[3] - er[1], self.min_touch))
        for name, node in buttons.items():
            if overlaps(er, rect(node)):
                raise RuntimeError("diagnostic log dialog: search field overlaps %s button" % name)
        self.log("diagnostic log dialog: search field and 9 action buttons visible, "
                 "non-overlapping and >=48dp; custom view within screen")
        clear = self.find_button(nodes, ["Clear", "清空"])
        if clear is None:
            raise RuntimeError("diagnostic log dialog: Clear button not found")
        self.tap(clear)
        nodes = self.wait_nodes(
            lambda ns: self.title_node(ns) is not None
            and norm(self.title_node(ns).get("text")) in {norm(x) for x in DIAGNOSTIC_CLEAR_TITLES},
            self.args.timeout, "clear diagnostic log confirmation")
        time.sleep(0.6)
        nodes = self.dump_ui()
        self.check_two_button_confirm(nodes, DIAGNOSTIC_CLEAR_TITLES,
                                      DIAGNOSTIC_CLEAR_BUTTONS,
                                      "clear diagnostic log confirmation")
        self.log("clear diagnostic log confirmation: message and Clear/Cancel buttons visible, "
                 "non-overlapping and >=48dp")
        self.tap(self.by_id(nodes, "button2"))
        nodes = self.wait_nodes(
            lambda ns: self.title_node(ns) is not None
            and norm(self.title_node(ns).get("text")) in diagnostic_titles
            and self.find_button(ns, ["About", "关于"]) is not None,
            self.args.timeout, "diagnostic log dialog after clear Cancel")
        for entry_labels, titles, expected, positive, where in (
                (["Download", "下载诊断"], DIAGNOSTIC_DOWNLOAD_TITLES,
                 DIAGNOSTIC_DOWNLOAD_BUTTONS, "Download",
                 "download diagnostic bundle confirmation"),
                (["Share", "分享诊断"], DIAGNOSTIC_SHARE_TITLES,
                 DIAGNOSTIC_SHARE_BUTTONS, "Share",
                 "share diagnostic bundle confirmation")):
            entry = self.find_button(nodes, entry_labels)
            if entry is None:
                raise RuntimeError("diagnostic log dialog: %s button not found" % positive)
            self.tap(entry)
            nodes = self.wait_nodes(
                lambda ns, ts=titles: self.title_node(ns) is not None
                and norm(self.title_node(ns).get("text")) in {norm(x) for x in ts},
                self.args.timeout, where)
            time.sleep(0.8)
            nodes = self.dump_ui()
            buttons = self.check_diagnostic_confirm(nodes, titles, expected, where)
            self.log("%s: title, message scroller, redaction checkbox and Cancel/%s buttons "
                     "visible, non-overlapping and >=48dp" % (where, positive))
            self.tap(buttons["cancel"])
            nodes = self.wait_nodes(
                lambda ns: self.title_node(ns) is not None
                and norm(self.title_node(ns).get("text")) in diagnostic_titles
                and self.find_button(ns, ["About", "关于"]) is not None,
                self.args.timeout, "diagnostic log dialog after %s Cancel" % positive.lower())
        about = self.find_button(nodes, ["About", "关于"])
        if about is None:
            raise RuntimeError("diagnostic log dialog: About button not found")
        self.tap(about)
        about_titles = {norm(x) for x in ABOUT_TITLES}
        nodes = self.wait_nodes(
            lambda ns: self.title_node(ns) is not None
            and norm(self.title_node(ns).get("text")) in about_titles,
            self.args.timeout, "about dialog")
        time.sleep(0.6)
        nodes = self.dump_ui()
        title = self.title_node(nodes)
        if title is None or norm(title.get("text")) not in about_titles:
            raise RuntimeError("about dialog: title not recognized")
        if "…" in (title.get("text") or "") or "..." in (title.get("text") or ""):
            raise RuntimeError("about dialog: title is ellipsized: %r" % title.get("text"))
        if not inside(rect(title), (0, 0, self.width, self.height)):
            raise RuntimeError("about dialog: title is outside screen: %r" % (rect(title),))
        msg = self.by_id(nodes, "message")
        if msg is None or not (msg.get("text") or "").strip():
            raise RuntimeError("about dialog: message is missing")
        panel = self.by_id(nodes, "buttonPanel")
        if panel is None:
            raise RuntimeError("about dialog: buttonPanel is missing")
        if overlaps(rect(msg), rect(panel)):
            raise RuntimeError("about dialog: message overlaps button panel: %r vs %r"
                               % (rect(msg), rect(panel)))
        self.check_dialog_buttons(nodes, ABOUT_BUTTONS, "about dialog")
        self.log("about dialog: Licenses/Close/Updates visible, non-overlapping and >=48dp; "
                 "message separate from button panel")
        self.tap(self.by_id(nodes, "button1"))
        nodes = self.wait_nodes(
            lambda ns: self.title_node(ns) is not None
            and norm(self.title_node(ns).get("text")) in {norm(x) for x in LICENSE_CHOOSER_TITLES},
            self.args.timeout, "license chooser dialog")
        time.sleep(0.6)
        nodes = self.dump_ui()
        self.check_simple_list_dialog(nodes, LICENSE_CHOOSER_TITLES,
                                      LICENSE_CHOOSER_ITEMS_EN, LICENSE_CHOOSER_ITEMS_ZH,
                                      LICENSE_CHOOSER_BUTTONS, "license chooser dialog")
        self.log("license chooser dialog: title, four items and Close visible, "
                 "non-overlapping and >=48dp")
        self.tap(self.by_id(nodes, "button2"))
        nodes = self.wait_nodes(
            lambda ns: self.title_node(ns) is not None
            and norm(self.title_node(ns).get("text")) in diagnostic_titles
            and self.find_button(ns, ["About", "关于"]) is not None,
            self.args.timeout, "diagnostic log dialog after license chooser Close")
        close = self.find_button(nodes, ["Close", "关闭"])
        if close is None:
            raise RuntimeError("diagnostic log dialog: Close button not found after license chooser Close")
        self.tap(close)
        self.wait_nodes(lambda ns: self.by_id(ns, "btn_logs") is not None
                        and self.title_node(ns) is None,
                        self.args.timeout, "main page after diagnostic log Close")

    def check_language_dialog(self):
        self.open_menu_item(11, "interface language")
        nodes = self.wait_nodes(
            lambda ns: self.title_node(ns) is not None
            and norm(self.title_node(ns).get("text")) in {norm(x) for x in LANGUAGE_TITLES},
            self.args.timeout, "language dialog")
        time.sleep(0.6)
        nodes = self.dump_ui()
        self.check_simple_list_dialog(nodes, LANGUAGE_TITLES,
                                      LANGUAGE_ITEMS_EN, LANGUAGE_ITEMS_ZH,
                                      LANGUAGE_BUTTONS, "language dialog", allow_scroll=True)
        self.log("language dialog: title, three options reachable by scrolling and Cancel "
                 "visible, non-overlapping and >=48dp")
        self.tap(self.by_id(nodes, "button2"))
        self.wait_nodes(lambda ns: self.by_id(ns, "btn_logs") is not None
                        and self.title_node(ns) is None,
                        self.args.timeout, "main page after language Cancel")

    def check_theme_dialog(self):
        self.open_menu_item(12, "appearance")
        nodes = self.wait_nodes(
            lambda ns: self.title_node(ns) is not None
            and norm(self.title_node(ns).get("text")) in {norm(x) for x in THEME_TITLES},
            self.args.timeout, "appearance dialog")
        time.sleep(0.6)
        nodes = self.dump_ui()
        self.check_simple_list_dialog(nodes, THEME_TITLES,
                                      THEME_ITEMS_EN, THEME_ITEMS_ZH,
                                      THEME_BUTTONS, "appearance dialog", allow_scroll=True)
        self.log("appearance dialog: title, three options reachable by scrolling and Cancel "
                 "visible, non-overlapping and >=48dp")
        self.tap(self.by_id(nodes, "button2"))
        self.wait_nodes(lambda ns: self.by_id(ns, "btn_logs") is not None
                        and self.title_node(ns) is None,
                        self.args.timeout, "main page after appearance Cancel")

    def string_preference(self, key, default):
        rc, out = self.adb_cmd("shell", "run-as", PACKAGE, "cat",
                               "shared_prefs/settings.xml", timeout=20)
        if rc != 0:
            if "No such file" in out or "does not exist" in out:
                return default
            raise RuntimeError("preference %s: cannot read shared_prefs/settings.xml: %s"
                               % (key, out[-300:]))
        m = re.search(r'<string name="%s">([^<]*)</string>' % re.escape(key), out)
        return m.group(1) if m else default

    def theme_preference(self):
        return self.string_preference("theme_mode", "auto")

    def ui_language_preference(self):
        return self.string_preference("ui_language", "auto")

    def wait_ui_language_preference(self, value, where, timeout=None):
        deadline = time.time() + (timeout or self.args.timeout)
        last = None
        while time.time() < deadline:
            last = self.ui_language_preference()
            if last == value:
                return last
            time.sleep(0.4)
        raise RuntimeError("%s: ui_language expected %r, got %r" % (where, value, last))

    def system_locale_property(self):
        rc, out = self.adb_cmd("shell", "getprop", "persist.sys.locale", timeout=15)
        if rc != 0:
            raise RuntimeError("language switch: cannot read persist.sys.locale: " + out[-300:])
        return out.strip()

    def wait_theme_preference(self, value, where, timeout=None):
        deadline = time.time() + (timeout or self.args.timeout)
        last = None
        while time.time() < deadline:
            last = self.theme_preference()
            if last == value:
                return last
            time.sleep(0.4)
        raise RuntimeError("%s: theme_mode expected %r, got %r" % (where, value, last))

    def system_night_mode(self):
        rc, out = self.adb_cmd("shell", "cmd", "uimode", "night", timeout=15)
        if rc != 0 or not out.strip():
            raise RuntimeError("theme switch: cannot query system night mode: " + out[-300:])
        return out.strip()

    def webview_dark_scheme(self, timeout=15):
        reply = self.devtools_evaluate(
            "window.matchMedia('(prefers-color-scheme: dark)').matches", timeout=timeout)
        try:
            value = reply["result"]["result"]["value"]
        except (KeyError, TypeError):
            raise RuntimeError("theme check: unexpected Runtime.evaluate reply: %r" % (reply,))
        if not isinstance(value, bool):
            raise RuntimeError("theme check: prefers-color-scheme probe returned %r" % (value,))
        return value

    def wait_webview_dark_scheme(self, expected, where, timeout=None):
        deadline = time.time() + (timeout or self.args.timeout)
        last = None
        while time.time() < deadline:
            try:
                last = self.webview_dark_scheme(timeout=8)
                if last == expected:
                    return last
            except Exception as exc:
                last = "probe error: " + str(exc)[:160]
            time.sleep(0.8)
        raise RuntimeError("%s: WebView prefers-color-scheme expected dark=%r, last=%r"
                           % (where, expected, last))

    def wait_initial_webview_scheme(self):
        deadline = time.time() + self.args.timeout
        last = None
        while time.time() < deadline:
            try:
                return self.webview_dark_scheme(timeout=8)
            except Exception as exc:
                last = str(exc)[:180]
            time.sleep(0.8)
        raise RuntimeError("theme switch: WebView prefers-color-scheme baseline failed: %s" % last)

    def select_single_choice_option(self, label_en, label_zh, where):
        labels = {norm(label_en), norm(label_zh)}
        nodes = self.dump_ui()
        for _ in range(8):
            list_node = self.by_id(nodes, "select_dialog_listview")
            if list_node is None:
                raise RuntimeError("%s: options list disappeared before selecting %r"
                                   % (where, label_en))
            lr = rect(list_node)
            for row in nodes:
                if rid_tail(row) != "text1" or norm(row.get("text")) not in labels:
                    continue
                rr = rect(row)
                if (inside(rr, lr) and rr[2] - rr[0] >= self.min_touch
                        and rr[3] - rr[1] >= self.min_touch):
                    self.tap(row)
                    return
            x = (lr[0] + lr[2]) // 2
            span = lr[3] - lr[1]
            self.adb_cmd("shell", "input", "swipe", str(x),
                         str(lr[3] - max(40, span // 4)), str(x),
                         str(lr[1] + max(40, span // 4)), "450", timeout=20)
            time.sleep(0.8)
            nodes = self.dump_ui()
        raise RuntimeError("%s: option %r/%r never became fully visible"
                           % (where, label_en, label_zh))

    def wait_main_after_recreate(self, where, timeout=None):
        """Settle the reloaded Activity, dismissing a re-shown offline warning if any."""
        deadline = time.time() + (timeout or self.args.timeout)
        time.sleep(0.5)
        while time.time() < deadline:
            nodes = self.dump_ui()
            title = self.title_node(nodes)
            title_text = norm(title.get("text")) if title is not None else ""
            if title_text in {norm(x) for x in FAILURE_TITLES}:
                self.check_startup_dialog(nodes)
                time.sleep(0.8)
                continue
            if self.onboarding_stage(nodes):
                raise RuntimeError(where + ": onboarding unexpectedly shown after appearance switch")
            if self.by_id(nodes, "btn_logs") is not None and title is None:
                # Let async page events (for example an offline warning) arrive before use.
                time.sleep(1.2)
                nodes2 = self.dump_ui()
                title2 = self.title_node(nodes2)
                if title2 is None and self.by_id(nodes2, "btn_logs") is not None:
                    return
                continue
            time.sleep(0.6)
        raise RuntimeError(where + ": main page did not settle after activity restart")

    def choose_theme_option(self, value, label_en, label_zh, expected_dark, where):
        self.open_menu_item(12, "appearance")
        self.wait_nodes(
            lambda ns: self.title_node(ns) is not None
            and norm(self.title_node(ns).get("text")) in {norm(x) for x in THEME_TITLES},
            self.args.timeout, where + " appearance dialog")
        time.sleep(0.5)
        self.select_single_choice_option(label_en, label_zh, where)
        nodes = self.wait_nodes(
            lambda ns: self.title_node(ns) is not None
            and norm(self.title_node(ns).get("text")) in {norm(x) for x in THEME_CONFIRM_TITLES}
            and self.by_id(ns, "button1") is not None and self.by_id(ns, "button2") is not None,
            self.args.timeout, where + " appearance confirmation")
        time.sleep(0.6)
        nodes = self.dump_ui()
        title = self.title_node(nodes)
        if title is None or norm(title.get("text")) not in {norm(x) for x in THEME_CONFIRM_TITLES}:
            raise RuntimeError(where + ": appearance confirmation title not recognized")
        if "…" in (title.get("text") or "") or "..." in (title.get("text") or ""):
            raise RuntimeError(where + ": appearance confirmation title is ellipsized")
        if not inside(rect(title), (0, 0, self.width, self.height)):
            raise RuntimeError(where + ": appearance confirmation title is outside screen")
        msg = self.by_id(nodes, "message")
        if msg is None or not (msg.get("text") or "").strip():
            raise RuntimeError(where + ": appearance confirmation message is missing")
        self.check_dialog_buttons(nodes, THEME_CONFIRM_BUTTONS, where + " appearance confirmation")
        self.tap(self.by_id(nodes, "button1"))
        self.wait_main_after_recreate(where + " after appearance switch")
        self.wait_theme_preference(value, where)
        self.wait_webview_dark_scheme(expected_dark, where)

    def check_theme_switch(self):
        system_before = self.system_night_mode()
        initial_theme = self.theme_preference()
        if initial_theme != "auto":
            raise RuntimeError("theme switch: fresh app data should start with theme_mode=auto, got %r"
                               % initial_theme)
        initial_dark = self.wait_initial_webview_scheme()
        self.log("theme switch: baseline theme_mode=auto system_night=%r webview_dark=%r"
                 % (system_before, initial_dark))
        try:
            self.choose_theme_option("dark", "Dark", "深色主题", True, "theme switch dark")
            if self.system_night_mode() != system_before:
                raise RuntimeError("theme switch dark: system night mode changed")
            self.log("theme switch dark: theme_mode=dark, WebView prefers-color-scheme dark, "
                     "system night mode unchanged")

            self.adb_cmd("shell", "am", "force-stop", PACKAGE, timeout=30)
            time.sleep(1.0)
            rc, out = self.adb_cmd("shell", "am", "start", "-W", "-n", ACTIVITY, timeout=45)
            if rc != 0 or "Error" in out:
                raise RuntimeError("theme persistence: am start after force-stop failed: " + out[-500:])
            self.wait_main_after_recreate("theme persistence after process restart")
            self.wait_theme_preference("dark", "theme persistence after process restart")
            self.wait_webview_dark_scheme(True, "theme persistence after process restart")
            if self.system_night_mode() != system_before:
                raise RuntimeError("theme persistence: system night mode changed after process restart")
            self.log("theme persistence: theme_mode=dark and WebView dark scheme survived process restart")

            self.choose_theme_option("light", "Light", "浅色主题", False, "theme switch light")
            if self.system_night_mode() != system_before:
                raise RuntimeError("theme switch light: system night mode changed")
            self.log("theme switch light: theme_mode=light, WebView prefers-color-scheme light, "
                     "system night mode unchanged")

            self.choose_theme_option("auto", "Follow system", "跟随系统", initial_dark,
                                     "theme switch follow system")
            if self.system_night_mode() != system_before:
                raise RuntimeError("theme switch follow system: system night mode changed")
            self.log("theme switch follow system: theme_mode=auto, WebView follows system scheme (%r), "
                     "system night mode unchanged" % initial_dark)
        finally:
            if self.theme_preference() != "auto":
                try:
                    self.log("theme cleanup: restoring follow-system mode")
                    self.choose_theme_option("auto", "Follow system", "跟随系统", initial_dark,
                                             "theme cleanup follow system")
                except Exception as exc:
                    self.log("theme cleanup warning: could not restore follow-system mode: %s"
                             % str(exc)[:250])

    def webview_page_language(self, timeout=15):
        reply = self.devtools_evaluate(
            "((document.documentElement && document.documentElement.lang || '')"
            ".toLowerCase().indexOf('en') === 0 ? 'en' : 'zh')", timeout=timeout)
        try:
            value = reply["result"]["result"]["value"]
        except (KeyError, TypeError):
            raise RuntimeError("language check: unexpected Runtime.evaluate reply: %r" % (reply,))
        if value not in ("en", "zh"):
            raise RuntimeError("language check: WebView page probe returned %r" % (value,))
        return value

    def wait_initial_webview_language(self):
        deadline = time.time() + self.args.timeout
        last = None
        while time.time() < deadline:
            try:
                return self.webview_page_language(timeout=8)
            except Exception as exc:
                last = str(exc)[:180]
            time.sleep(0.8)
        raise RuntimeError("language switch: WebView page-language baseline failed: %s" % last)

    def wait_webview_page_language(self, expected, where, timeout=None):
        deadline = time.time() + (timeout or self.args.timeout)
        last = None
        while time.time() < deadline:
            try:
                last = self.webview_page_language(timeout=8)
                if last == expected:
                    return last
            except Exception as exc:
                last = "probe error: " + str(exc)[:160]
            time.sleep(0.8)
        raise RuntimeError("%s: WebView page expected language %r, last=%r" % (where, expected, last))

    def wait_native_main_labels(self, expected, where, timeout=None):
        deadline = time.time() + (timeout or self.args.timeout)
        last = {}
        while time.time() < deadline:
            nodes = self.dump_ui()
            if self.by_id(nodes, "btn_logs") is not None and self.title_node(nodes) is None:
                last = {tail: norm((self.by_id(nodes, tail) or {}).get("text"))
                        for tail in expected}
                if last == expected:
                    return
            time.sleep(0.6)
        raise RuntimeError("%s: native main labels expected %r, got %r" % (where, expected, last))

    def choose_language_option(self, value, label_en, label_zh, expected_lang,
                               expected_labels, where):
        self.open_menu_item(11, "interface language")
        self.wait_nodes(
            lambda ns: self.title_node(ns) is not None
            and norm(self.title_node(ns).get("text")) in {norm(x) for x in LANGUAGE_TITLES},
            self.args.timeout, where + " language dialog")
        time.sleep(0.5)
        self.select_single_choice_option(label_en, label_zh, where)
        self.wait_nodes(
            lambda ns: self.title_node(ns) is not None
            and norm(self.title_node(ns).get("text")) in {norm(x) for x in LANGUAGE_CONFIRM_TITLES}
            and self.by_id(ns, "button1") is not None and self.by_id(ns, "button2") is not None,
            self.args.timeout, where + " language confirmation")
        time.sleep(0.6)
        nodes = self.dump_ui()
        title = self.title_node(nodes)
        if title is None or norm(title.get("text")) not in {norm(x) for x in LANGUAGE_CONFIRM_TITLES}:
            raise RuntimeError(where + ": language confirmation title not recognized")
        if "…" in (title.get("text") or "") or "..." in (title.get("text") or ""):
            raise RuntimeError(where + ": language confirmation title is ellipsized")
        if not inside(rect(title), (0, 0, self.width, self.height)):
            raise RuntimeError(where + ": language confirmation title is outside screen")
        msg = self.by_id(nodes, "message")
        if msg is None or not (msg.get("text") or "").strip():
            raise RuntimeError(where + ": language confirmation message is missing")
        self.check_dialog_buttons(nodes, LANGUAGE_CONFIRM_BUTTONS, where + " language confirmation")
        self.tap(self.by_id(nodes, "button1"))
        self.wait_main_after_recreate(where + " after language switch")
        self.wait_ui_language_preference(value, where)
        self.wait_webview_page_language(expected_lang, where)
        self.wait_native_main_labels(expected_labels, where)

    def check_language_switch(self):
        locale_before = self.system_locale_property()
        if self.ui_language_preference() != "auto":
            raise RuntimeError("language switch: fresh app data should start with ui_language=auto")
        nodes = self.wait_nodes(
            lambda ns: self.by_id(ns, "btn_logs") is not None and self.title_node(ns) is None,
            self.args.timeout, "language switch baseline main page")
        baseline = {tail: norm((self.by_id(nodes, tail) or {}).get("text"))
                    for tail in ("btn_logs", "btn_edit", "btn_timeline", "btn_models")}
        baseline_page = self.wait_initial_webview_language()
        if baseline["btn_logs"] == norm("menu"):
            target_value, label_en, label_zh = "zh", "Simplified Chinese", "简体中文"
            target_lang = "zh"
            target_labels = {
                "btn_logs": norm("菜单"), "btn_edit": norm("编辑 / 粘贴"),
                "btn_timeline": norm("时间轴"), "btn_models": norm("模型缓存"),
            }
        elif baseline["btn_logs"] == norm("菜单"):
            target_value, label_en, label_zh = "en", "English", "English"
            target_lang = "en"
            target_labels = {
                "btn_logs": norm("menu"), "btn_edit": norm("edit / paste"),
                "btn_timeline": norm("timeline"), "btn_models": norm("model cache"),
            }
        else:
            raise RuntimeError("language switch: baseline native labels are not Chinese or English: %r"
                               % baseline)
        if target_lang == baseline_page:
            raise RuntimeError("language switch: baseline labels/page disagree: %r / %s"
                               % (baseline, baseline_page))
        self.log("language switch: baseline ui_language=auto locale=%r labels=%r page=%s; target=%s"
                 % (locale_before, baseline, baseline_page, target_lang))
        try:
            self.choose_language_option(target_value, label_en, label_zh, target_lang,
                                        target_labels, "language switch to " + target_value)
            if self.system_locale_property() != locale_before:
                raise RuntimeError("language switch: system locale property changed")
            self.log("language switch %s: ui_language=%s, native labels and %s page verified; "
                     "system locale unchanged" % (target_value, target_value, target_lang))

            self.adb_cmd("shell", "am", "force-stop", PACKAGE, timeout=30)
            time.sleep(1.0)
            rc, out = self.adb_cmd("shell", "am", "start", "-W", "-n", ACTIVITY, timeout=45)
            if rc != 0 or "Error" in out:
                raise RuntimeError("language persistence: am start after force-stop failed: "
                                   + out[-500:])
            self.wait_main_after_recreate("language persistence after process restart")
            self.wait_ui_language_preference(target_value, "language persistence after process restart")
            self.wait_webview_page_language(target_lang, "language persistence after process restart")
            self.wait_native_main_labels(target_labels, "language persistence after process restart")
            if self.system_locale_property() != locale_before:
                raise RuntimeError("language persistence: system locale property changed")
            self.log("language persistence: ui_language=%s, native labels and %s page survived "
                     "process restart" % (target_value, target_lang))

            self.choose_language_option("auto", "Follow system", "跟随系统", baseline_page,
                                        baseline, "language restore follow system")
            if self.system_locale_property() != locale_before:
                raise RuntimeError("language restore: system locale property changed")
            self.log("language restore follow system: ui_language=auto, original native labels and "
                     "%s page restored; system locale unchanged" % baseline_page)
        finally:
            if self.ui_language_preference() != "auto":
                try:
                    self.log("language cleanup: restoring follow-system language")
                    self.choose_language_option("auto", "Follow system", "跟随系统", baseline_page,
                                                baseline, "language cleanup follow system")
                except Exception as exc:
                    self.log("language cleanup warning: could not restore follow-system language: %s"
                             % str(exc)[:250])

    def check_adaptive_guide(self):
        self.open_menu_item(13, "split-screen & foldable tips")
        for idx, (titles, buttons) in enumerate(ADAPTIVE_GUIDE_STEPS, 1):
            nodes = self.wait_nodes(
                lambda ns, want=titles: self.title_node(ns) is not None
                and norm(self.title_node(ns).get("text")) in {norm(x) for x in want},
                self.args.timeout, "adaptive guide step %d" % idx)
            time.sleep(0.6)
            nodes = self.dump_ui()
            title = self.title_node(nodes)
            if title is None or norm(title.get("text")) not in {norm(x) for x in titles}:
                raise RuntimeError("adaptive guide step %d: title not recognized" % idx)
            if "…" in (title.get("text") or "") or "..." in (title.get("text") or ""):
                raise RuntimeError("adaptive guide step %d: title is ellipsized" % idx)
            if not inside(rect(title), (0, 0, self.width, self.height)):
                raise RuntimeError("adaptive guide step %d: title is outside screen" % idx)
            msg = self.by_id(nodes, "message")
            if msg is None or not (msg.get("text") or "").strip():
                raise RuntimeError("adaptive guide step %d: message is missing" % idx)
            self.check_dialog_buttons(nodes, buttons, "adaptive guide step %d" % idx)
            self.log("adaptive guide step %d: title/message present; buttons non-overlapping and >=48dp"
                     % idx)
            self.tap(self.by_id(nodes, "button1"))
            if idx < len(ADAPTIVE_GUIDE_STEPS):
                time.sleep(0.4)
            else:
                self.wait_nodes(
                    lambda ns: self.by_id(ns, "btn_logs") is not None
                    and self.title_node(ns) is None,
                    self.args.timeout, "main page after adaptive guide Done")
        rc, out = self.adb_cmd("shell", "run-as", PACKAGE, "cat",
                               "shared_prefs/settings.xml", timeout=20)
        if rc != 0 or 'name="adaptive_guide_seen" value="true"' not in out:
            raise RuntimeError("adaptive guide: adaptive_guide_seen=true was not persisted: "
                               + out[-300:])
        self.log("adaptive guide: 3 steps completed; adaptive_guide_seen=true persisted")

    def check_recordings_dialog(self):
        rc, out = self.adb_cmd("shell", "run-as", PACKAGE, "mkdir", "-p", "files/recordings")
        if rc != 0:
            raise RuntimeError("recordings dialog: run-as mkdir failed (requires a debuggable test APK): "
                               + out[-300:])
        rc, out = self.adb_cmd("shell", "run-as", PACKAGE, "touch",
                               "files/recordings/" + SYNTHETIC_RECORDING)
        if rc != 0:
            raise RuntimeError("recordings dialog: run-as touch failed (requires a debuggable test APK): "
                               + out[-300:])
        try:
            self.open_menu_item(2, "recordings")
            titles = {norm(x) for x in RECORDINGS_TITLES}
            nodes = self.wait_nodes(
                lambda ns: self.title_node(ns) is not None
                and norm(self.title_node(ns).get("text")) in titles,
                self.args.timeout, "recordings dialog with a saved recording")
            time.sleep(0.6)
            nodes = self.dump_ui()
            title = self.title_node(nodes)
            if "…" in (title.get("text") or "") or "..." in (title.get("text") or ""):
                raise RuntimeError("recordings dialog: title is ellipsized: %r" % title.get("text"))
            if not inside(rect(title), (0, 0, self.width, self.height)):
                raise RuntimeError("recordings dialog: title is outside screen: %r" % (rect(title),))
            list_node = self.by_id(nodes, "select_dialog_listview")
            if list_node is None:
                raise RuntimeError("recordings dialog: saved-recordings list is missing")
            lr = rect(list_node)
            if not inside(lr, (0, 0, self.width, self.height)) or lr[2] <= lr[0] or lr[3] <= lr[1]:
                raise RuntimeError("recordings dialog: list bounds invalid: %r" % (lr,))
            panel = self.by_id(nodes, "buttonPanel")
            if panel is None:
                raise RuntimeError("recordings dialog: buttonPanel is missing")
            if overlaps(lr, rect(panel)):
                raise RuntimeError("recordings dialog: list overlaps button panel: %r vs %r"
                                   % (lr, rect(panel)))
            rows = [n for n in nodes if rid_tail(n) == "text1" and inside(rect(n), lr)]
            if not rows:
                raise RuntimeError("recordings dialog: the saved recording row is missing")
            row_text = rows[0].get("text") or ""
            if "rec-20270101-170000-en-1s" not in row_text:
                raise RuntimeError("recordings dialog: saved row text %r does not contain the "
                                   "synthetic recording" % row_text[:160])
            self.check_dialog_buttons(nodes, RECORDINGS_BUTTONS, "recordings dialog")
            self.log("recordings dialog: saved row visible; Clean up/Close/Save non-overlapping and >=48dp")
            self.tap(self.by_id(nodes, "button1"))
            prune_where = "clean up recordings dialog"
            nodes = self.wait_nodes(
                lambda ns: self.title_node(ns) is not None
                and norm(self.title_node(ns).get("text")) in {norm(x) for x in PRUNE_RECORDINGS_TITLES},
                self.args.timeout, prune_where)
            time.sleep(0.6)
            nodes = self.dump_ui()
            self.check_prune_recordings_dialog(nodes)
            self.log("clean up recordings dialog: title, four options and Cancel visible, "
                     "non-overlapping and >=48dp")
            self.tap(self.by_id(nodes, "button2"))
            self.wait_nodes(lambda ns: self.by_id(ns, "btn_logs") is not None
                            and self.title_node(ns) is None,
                            self.args.timeout, "main page after clean-up Cancel")
        finally:
            self.adb_cmd("shell", "run-as", PACKAGE, "rm", "-f",
                         "files/recordings/" + SYNTHETIC_RECORDING)

    def devtools_evaluate(self, expression, timeout=15, user_gesture=False):
        """Run Runtime.evaluate in the debug WebView via a minimal stdlib WebSocket client."""
        rc, pid_out = self.adb_cmd("shell", "pidof", PACKAGE, timeout=15)
        if rc != 0 or not pid_out.strip():
            raise RuntimeError("mic guidance: app process not found for WebView devtools")
        pid = pid_out.strip().split()[0]
        probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        finally:
            probe.close()
        rc, out = self.adb_cmd("forward", "tcp:%d" % port,
                               "localabstract:webview_devtools_remote_" + pid, timeout=20)
        if rc != 0:
            raise RuntimeError("mic guidance: adb forward for WebView devtools failed: " + out[-400:])
        try:
            target = None
            deadline = time.time() + 15
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            while time.time() < deadline:
                try:
                    with opener.open("http://127.0.0.1:%d/json" % port, timeout=5) as resp:
                        targets = json.loads(resp.read().decode("utf-8", errors="replace"))
                    target = next((t for t in targets if t.get("type") == "page"
                                   and any(u in t.get("url", "") for u in (
                                       "appassets.androidplatform.net/web/index.html",
                                       "appassets.androidplatform.net/web/index_en.html"))), None)
                except Exception:
                    target = None
                if target and target.get("webSocketDebuggerUrl"):
                    break
                time.sleep(0.5)
            if not target:
                raise RuntimeError("mic guidance: no WebView devtools page target; "
                                   "this check requires a debuggable APK with WebView debugging enabled")
            m = re.match(r"ws://([^/:]+):(\d+)(/.*)$", target["webSocketDebuggerUrl"])
            if not m:
                raise RuntimeError("mic guidance: unexpected WebView devtools URL: "
                                   + str(target.get("webSocketDebuggerUrl")))
            host, ws_port, path = m.group(1), int(m.group(2)), m.group(3)
            ws = socket.create_connection((host, ws_port), timeout=timeout)
            try:
                ws.settimeout(timeout)
                key = base64.b64encode(os.urandom(16)).decode("ascii")
                request = ("GET %s HTTP/1.1\r\nHost: %s:%d\r\nUpgrade: websocket\r\n"
                           "Connection: Upgrade\r\nSec-WebSocket-Key: %s\r\n"
                           "Sec-WebSocket-Version: 13\r\n\r\n" % (path, host, ws_port, key))
                ws.sendall(request.encode("ascii"))
                buf = b""
                while b"\r\n\r\n" not in buf:
                    chunk = ws.recv(4096)
                    if not chunk:
                        raise RuntimeError("mic guidance: WebView devtools closed during WebSocket handshake")
                    buf += chunk
                if b" 101 " not in buf.split(b"\r\n", 1)[0]:
                    raise RuntimeError("mic guidance: WebSocket handshake failed: %r" % buf[:200])
                params = {"expression": expression}
                if user_gesture:
                    # v1.8.31: lets the offline TTS test start/resume WebAudio as a user gesture.
                    params["userGesture"] = True
                payload = json.dumps({"id": 1, "method": "Runtime.evaluate",
                                      "params": params}).encode("utf-8")
                mask = os.urandom(4)
                frame = bytearray([0x81])
                if len(payload) < 126:
                    frame.append(0x80 | len(payload))
                elif len(payload) < 65536:
                    frame.append(0x80 | 126)
                    frame += struct.pack(">H", len(payload))
                else:
                    frame.append(0x80 | 127)
                    frame += struct.pack(">Q", len(payload))
                frame += mask
                frame += bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
                ws.sendall(bytes(frame))

                def recv_exact(n):
                    data = b""
                    while len(data) < n:
                        chunk = ws.recv(n - len(data))
                        if not chunk:
                            raise RuntimeError("mic guidance: WebView devtools closed before replying")
                        data += chunk
                    return data

                for _ in range(8):
                    b1, b2 = recv_exact(2)
                    opcode = b1 & 0x0f
                    length = b2 & 0x7f
                    if length == 126:
                        length = struct.unpack(">H", recv_exact(2))[0]
                    elif length == 127:
                        length = struct.unpack(">Q", recv_exact(8))[0]
                    masked = bool(b2 & 0x80)
                    mask_key = recv_exact(4) if masked else None
                    body = recv_exact(length)
                    if masked:
                        body = bytes(b ^ mask_key[i % 4] for i, b in enumerate(body))
                    if opcode == 0x9:
                        pong_mask = os.urandom(4)
                        pong = bytearray([0x8a])
                        if len(body) < 126:
                            pong.append(0x80 | len(body))
                        elif len(body) < 65536:
                            pong.append(0x80 | 126)
                            pong += struct.pack(">H", len(body))
                        else:
                            pong.append(0x80 | 127)
                            pong += struct.pack(">Q", len(body))
                        pong += pong_mask
                        pong += bytes(b ^ pong_mask[i % 4] for i, b in enumerate(body))
                        ws.sendall(bytes(pong))
                        continue
                    if opcode == 0x8:
                        raise RuntimeError("mic guidance: WebView devtools closed the connection")
                    if opcode != 0x1:
                        continue
                    reply = json.loads(body.decode("utf-8", errors="replace"))
                    if reply.get("id") == 1:
                        if "error" in reply:
                            raise RuntimeError("mic guidance: Runtime.evaluate failed: %r" % (reply["error"],))
                        return reply
                raise RuntimeError("mic guidance: no Runtime.evaluate reply from WebView devtools")
            finally:
                try:
                    ws.close()
                except Exception:
                    pass
        finally:
            self.adb_cmd("forward", "--remove", "tcp:%d" % port, timeout=15)

    def check_mic_permission_guidance(self):
        rc, pkg = self.adb_cmd("shell", "dumpsys", "package", PACKAGE, timeout=20)
        m = re.search(r"android\.permission\.RECORD_AUDIO:\s+granted=(true|false)", pkg)
        if rc != 0 or not m or m.group(1) != "false":
            raise RuntimeError("mic guidance: RECORD_AUDIO must start denied after install/pm clear; "
                               "found %r" % (m.group(1) if m else None))
        expression = ("navigator.mediaDevices.getUserMedia({audio:true})"
                      ".then(function(s){s.getTracks().forEach(function(t){t.stop()});"
                      "window.__tinyasrMicProbe='ok'})"
                      ".catch(function(e){window.__tinyasrMicProbe='err:'+(e&&e.name)+':'+(e&&e.message)});"
                      " 'started'")
        self.devtools_evaluate(expression)
        self.log("mic guidance: getUserMedia requested; waiting for system permission dialog")
        system = self.wait_nodes(
            lambda ns: any(rid_tail(n) == "permission_deny_button" for n in ns)
            or any("button" in (n.get("cls") or "").lower()
                   and norm(n.get("text")) in SYSTEM_MIC_DENY_LABELS for n in ns),
            self.args.timeout, "system microphone permission dialog")
        deny = next((n for n in system if rid_tail(n) == "permission_deny_button"), None)
        if deny is None:
            deny = self.find_button(system, sorted(SYSTEM_MIC_DENY_LABELS))
        if deny is None:
            raise RuntimeError("mic guidance: system microphone deny button not found")
        system_msg = self.by_id(system, "permission_message")
        if system_msg is None or not any(x in norm(system_msg.get("text"))
                                         for x in ("record audio", "microphone", "录音")):
            raise RuntimeError("mic guidance: system dialog is not the audio permission prompt: %r"
                               % (system_msg.get("text") if system_msg else ""))
        self.tap(deny)
        titles = {norm(x) for x in MIC_TITLES}
        nodes = self.wait_nodes(
            lambda ns: self.title_node(ns) is not None
            and norm(self.title_node(ns).get("text")) in titles
            and all(self.by_id(ns, b) is not None for b in ("button1", "button2", "button3")),
            self.args.timeout, "microphone permission guidance dialog")
        time.sleep(0.6)
        nodes = self.dump_ui()
        title = self.title_node(nodes)
        if title is None or norm(title.get("text")) not in titles:
            raise RuntimeError("mic guidance: title not recognized")
        if "…" in (title.get("text") or "") or "..." in (title.get("text") or ""):
            raise RuntimeError("mic guidance: title is ellipsized: %r" % title.get("text"))
        if not inside(rect(title), (0, 0, self.width, self.height)):
            raise RuntimeError("mic guidance: title is outside screen: %r" % (rect(title),))
        msg = self.by_id(nodes, "message")
        if msg is None or not (msg.get("text") or "").strip():
            raise RuntimeError("mic guidance: message is missing")
        if not any(x in norm(msg.get("text")) for x in ("microphone", "麦克风")):
            raise RuntimeError("mic guidance: message is not the microphone explanation: %r"
                               % (msg.get("text") or "")[:160])
        mr = rect(msg)
        if not inside(mr, (0, 0, self.width, self.height)) or mr[2] <= mr[0] or mr[3] <= mr[1]:
            raise RuntimeError("mic guidance: message bounds invalid: %r" % (mr,))
        panel = self.by_id(nodes, "buttonPanel")
        if panel is None:
            raise RuntimeError("mic guidance: buttonPanel is missing")
        if overlaps(mr, rect(panel)):
            raise RuntimeError("mic guidance: message overlaps button panel: %r vs %r"
                               % (mr, rect(panel)))
        self.check_dialog_buttons(nodes, MIC_BUTTONS, "mic permission guidance dialog")
        self.log("mic permission guidance dialog: Grant/Cancel/Settings visible, non-overlapping "
                 "and >=48dp; message separate from button panel")
        self.tap(self.by_id(nodes, "button2"))
        self.wait_nodes(
            lambda ns: self.title_node(ns) is None and self.by_id(ns, "btn_logs") is not None,
            self.args.timeout, "main page after mic guidance Cancel")

    def current_webview_provider(self):
        rc, out = self.adb_cmd("shell", "dumpsys", "webviewupdate", timeout=20)
        if rc != 0:
            raise RuntimeError("dumpsys webviewupdate failed: " + out[-300:])
        m = re.search(r"Current WebView package \(name, version\): \(([^,]+),", out)
        if not m:
            raise RuntimeError("cannot determine the active WebView provider: " + out[-600:])
        return m.group(1).strip()

    def restore_webview_provider(self):
        if not self.webview_provider or not self.webview_provider_disabled:
            return
        pkg = self.webview_provider
        rc, out = self.adb_cmd("shell", "pm", "enable", "--user", "0", pkg, timeout=30)
        if rc != 0:
            raise RuntimeError("restore WebView provider %s failed: %s" % (pkg, out[-400:]))
        deadline = time.time() + 10
        enabled = False
        while time.time() < deadline:
            rc, out = self.adb_cmd("shell", "dumpsys", "package", pkg, timeout=20)
            if rc == 0 and re.search(r"User 0:.*\benabled=1\b", out):
                enabled = True
                break
            time.sleep(1.0)
        if not enabled:
            raise RuntimeError("WebView provider %s is not enabled after restore" % pkg)
        self.webview_provider_disabled = False
        self.adb_cmd("shell", "am", "force-stop", PACKAGE, timeout=20)
        self.log("webview provider restored: %s enabled" % pkg)

    def check_webview_compatibility_dialog(self):
        self.webview_provider = self.current_webview_provider()
        pkg = self.webview_provider
        # Mark as needing restoration before the first package-state change so a
        # partial failure is still repaired by the top-level finally block.
        self.webview_provider_disabled = True
        self.log("webview compatibility: cycling provider %s to disabled-user" % pkg)
        titles = {norm(x) for x in WEBVIEW_TITLES}
        startup_titles = {norm(x) for x in FAILURE_TITLES}
        nodes = None
        last_state = None
        for cycle in range(1, 4):
            # A cold-booted AVD can ignore the first disable (or leave the package
            # in enabled=0) while WebViewUpdateService keeps serving the old
            # provider. Always do an explicit enable -> disable cycle and verify
            # that the package reaches disabled-user (enabled=3).
            rc, out = self.adb_cmd("shell", "pm", "enable", "--user", "0", pkg, timeout=30)
            if rc != 0:
                raise RuntimeError("webview compatibility: cannot enable provider %s "
                                   "for cycle %d: %s" % (pkg, cycle, out[-400:]))
            enable_deadline = time.time() + 10
            while time.time() < enable_deadline:
                rc, out = self.adb_cmd("shell", "dumpsys", "package", pkg, timeout=20)
                m = re.search(r"User 0:[^\n]*\benabled=(\d+)", out)
                last_state = m.group(1) if m else None
                if rc == 0 and last_state == "1":
                    break
                time.sleep(0.5)
            else:
                raise RuntimeError("webview compatibility: provider %s did not reach "
                                   "enabled=1 in cycle %d: %s" % (pkg, cycle, out[-400:]))
            time.sleep(1.0)
            rc, out = self.adb_cmd("shell", "pm", "disable-user", "--user", "0", pkg, timeout=30)
            if rc != 0 or "disabled-user" not in out:
                raise RuntimeError("webview compatibility: cannot disable provider %s "
                                   "in cycle %d: %s" % (pkg, cycle, out[-400:]))
            disable_deadline = time.time() + 10
            state_disabled = False
            while time.time() < disable_deadline:
                rc, out = self.adb_cmd("shell", "dumpsys", "package", pkg, timeout=20)
                m = re.search(r"User 0:[^\n]*\benabled=(\d+)", out)
                last_state = m.group(1) if m else None
                if rc == 0 and last_state == "3":
                    state_disabled = True
                    break
                time.sleep(0.5)
            if not state_disabled:
                if cycle < 3:
                    self.log("webview compatibility: cycle %d left package state %r; retrying"
                             % (cycle, last_state))
                    continue
                raise RuntimeError("webview compatibility: provider %s did not reach "
                                   "disabled-user (enabled=3), last state %r: %s"
                                   % (pkg, last_state, out[-400:]))
            self.log("webview compatibility: package state enabled=3 (cycle %d); waiting for "
                     "provider removal" % cycle)
            time.sleep(3.0)
            self.adb_cmd("shell", "am", "force-stop", PACKAGE, timeout=20)
            rc, out = self.adb_cmd("shell", "am", "start", "-W", "-n", ACTIVITY, timeout=45)
            if rc != 0 or "Error" in out:
                raise RuntimeError("webview compatibility: cannot start app with WebView "
                                   "disabled: " + out[-800:])
            try:
                nodes = self.wait_nodes(
                    lambda ns: self.title_node(ns) is not None
                    and norm(self.title_node(ns).get("text")) in titles | startup_titles,
                    min(self.args.timeout, 12), "webview compatibility or startup dialog")
            except RuntimeError:
                if cycle == 3:
                    raise
                self.log("webview compatibility: no expected dialog in cycle %d; retrying" % cycle)
                continue
            shown = norm(self.title_node(nodes).get("text"))
            if shown in titles:
                break
            if cycle == 3:
                raise RuntimeError("webview compatibility dialog did not appear after 3 provider "
                                   "cycles; still seeing %r" % self.title_node(nodes).get("text"))
            self.log("webview compatibility: cycle %d still showed %r; re-enabling provider and "
                     "retrying" % (cycle, self.title_node(nodes).get("text")))
        else:
            raise RuntimeError("webview compatibility: provider removal did not produce the dialog")
        time.sleep(0.6)
        nodes = self.dump_ui()
        title = self.title_node(nodes)
        if title is None or norm(title.get("text")) not in titles:
            raise RuntimeError("webview compatibility dialog: title not recognized")
        if "…" in (title.get("text") or "") or "..." in (title.get("text") or ""):
            raise RuntimeError("webview compatibility dialog: title is ellipsized: %r"
                               % title.get("text"))
        if not inside(rect(title), (0, 0, self.width, self.height)):
            raise RuntimeError("webview compatibility dialog: title is outside screen: %r"
                               % (rect(title),))
        msg = self.by_id(nodes, "message")
        if msg is None or not (msg.get("text") or "").strip():
            raise RuntimeError("webview compatibility dialog: message is missing")
        if "webview" not in norm(msg.get("text")):
            raise RuntimeError("webview compatibility dialog: message is not the WebView "
                               "provider guidance: %r" % (msg.get("text") or "")[:160])
        mr = rect(msg)
        if not inside(mr, (0, 0, self.width, self.height)) or mr[2] <= mr[0] or mr[3] <= mr[1]:
            raise RuntimeError("webview compatibility dialog: message bounds invalid: %r" % (mr,))
        panel = self.by_id(nodes, "buttonPanel")
        if panel is None:
            raise RuntimeError("webview compatibility dialog: buttonPanel is missing")
        if overlaps(mr, rect(panel)):
            raise RuntimeError("webview compatibility dialog: message overlaps button panel: "
                               "%r vs %r" % (mr, rect(panel)))
        self.check_dialog_buttons(nodes, WEBVIEW_BUTTONS, "webview compatibility dialog")
        self.log("webview compatibility dialog: Retry/Open WebView settings/Exit app visible, "
                 "non-overlapping and >=48dp; message separate from button panel")
        self.tap(self.by_id(nodes, "button2"))
        self.wait_nodes(
            lambda ns: self.title_node(ns) is None
            or norm(self.title_node(ns).get("text")) not in titles,
            self.args.timeout, "webview compatibility dialog dismissed by Exit app")
        self.restore_webview_provider()

    def crash_scan(self):
        rc, full_log = self.adb_cmd("logcat", "-d", "-v", "brief", timeout=25)
        for block in full_log.split("FATAL EXCEPTION")[1:]:
            if re.search(r"Process:\s*" + re.escape(PACKAGE) + r"\b", block[:3500]):
                raise RuntimeError("app crash during font-scale check:\nFATAL EXCEPTION" + block[:3000])

    def run_check(self):
        if not os.path.isfile(self.args.apk):
            raise RuntimeError("APK not found: %s" % self.args.apk)
        self.require_device()
        if not self.serial.startswith("emulator-"):
            raise RuntimeError("font-scale check only supports an Android emulator serial; got %s"
                               % self.serial)
        self.log("device ready: " + self.serial)
        self.read_screen_metrics()
        self.orig_font_scale = self.font_scale_value()
        self.log("original font_scale=%r target=%s" % (self.orig_font_scale, self.args.font_scale))

        rc, out = self.adb_cmd("install", "-r", self.args.apk, timeout=180)
        if rc != 0 or "Success" not in out:
            raise RuntimeError("adb install failed: " + out[-1000:])
        rc, out = self.adb_cmd("shell", "pm", "clear", PACKAGE, timeout=30)
        if rc != 0 or "Success" not in out:
            raise RuntimeError("pm clear failed: " + out[-500:])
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
        # The microphone guidance check expects a fresh first denial. pm clear
        # normally resets runtime permissions, but also make this explicit so a
        # previously granted or permanently denied state cannot skip the prompt.
        self.adb_cmd("shell", "pm", "revoke", "--user", "0", PACKAGE,
                     "android.permission.RECORD_AUDIO", timeout=20)
        self.adb_cmd("shell", "pm", "clear-permission-flags", "--user", "0", PACKAGE,
                     "android.permission.RECORD_AUDIO", "user-set", "user-fixed",
                     "review-required", "revoked-compat", "revoke-when-requested", timeout=20)
        self.log("mic permission: reset RECORD_AUDIO to denied with cleared mutable flags")
        self.read_version()
        self.adb_cmd("logcat", "-c", timeout=20)
        if self.args.isolate_offline:
            self.enable_offline_isolation()
        self.set_font_scale(self.args.font_scale)
        time.sleep(1.0)
        current = self.font_scale_value()
        if abs(float(current) - float(self.args.font_scale)) > 1e-6:
            raise RuntimeError("font_scale did not apply: requested %s got %r"
                               % (self.args.font_scale, current))
        rc, out = self.adb_cmd("shell", "am", "start", "-W", "-n", ACTIVITY, timeout=45)
        if rc != 0 or "Error" in out:
            raise RuntimeError("am start failed: " + out[-800:])
        # The first-run onboarding and the offline preparation-failure dialog come
        # from different async paths (onPageFinished vs. the page JS bridge) and can
        # be stacked in either order. Handle whichever is visible, then re-check
        # until both dialogs are gone and the main page is reached.
        startup_dialog = "skipped"
        onboarding = False
        state = None
        for _ in range(6):
            state, nodes = self.wait_launch_state(self.args.timeout)
            if state == "failure":
                self.check_startup_dialog(nodes)
                startup_dialog = "checked"
                continue
            if state == "onboarding":
                self.check_onboarding()
                onboarding = True
                continue
            break
        else:
            raise RuntimeError("startup dialogs did not settle on the main page")
        if state != "main":
            raise RuntimeError("startup dialogs did not settle on the main page")
        if not self.args.allow_online and startup_dialog != "checked":
            raise RuntimeError(
                "startup failure dialog was not shown; this check expects an offline test "
                "AVD with cleared app data. Use --allow-online on a networked AVD.")
        if not onboarding:
            raise RuntimeError("onboarding guide was not shown on fresh app data")
        self.check_main_page()
        self.check_menu()
        self.check_page_history_dialog()
        self.check_edit_dialog()
        self.check_context_dialog()
        self.check_diagnostics_and_about()
        self.check_language_dialog()
        self.check_theme_dialog()
        self.check_theme_switch()
        self.check_language_switch()
        self.check_adaptive_guide()
        self.check_recordings_dialog()
        self.check_mic_permission_guidance()
        self.check_webview_compatibility_dialog()
        self.crash_scan()
        self.log("no TinyASR FATAL EXCEPTION in logcat")
        return ("FONT_SCALE_CHECK_OK package=%s serial=%s font_scale=%s original=%s "
                "screen=%dx%d density=%d main_buttons=%d menu_items=%d startup_dialog=%s "
                "onboarding=checked page_history=checked edit_dialog=checked "
                "context_dialog=checked diagnostics_dialog=checked about_dialog=checked "
                "license_chooser_dialog=checked language_dialog=checked theme_dialog=checked "
                "theme_cycle=checked theme_persist=checked "
                "language_cycle=checked language_persist=checked "
                "adaptive_guide=checked "
                "recordings_dialog=checked recordings_prune_dialog=checked mic_dialog=checked webview_dialog=checked "
                "page_history_confirm=checked diagnostics_clear_confirm=checked "
                "diagnostic_download_confirm=checked diagnostic_share_confirm=checked ui_actions=%d"
                % (PACKAGE, self.serial, self.args.font_scale, self.orig_font_scale,
                   self.width, self.height, self.density, len(MAIN_BUTTONS),
                   len(MENU_ITEMS), startup_dialog, self.total))

    def restore_font_scale(self):
        if self.orig_font_scale is None:
            return
        self.set_font_scale(self.orig_font_scale)
        time.sleep(4)
        self.adb_cmd("shell", "sync", timeout=15)
        time.sleep(1)
        readback = self.font_scale_value()
        self.log("cleanup readback: font_scale=%r (original %r)" % (readback, self.orig_font_scale))
        if readback != self.orig_font_scale:
            raise RuntimeError("font_scale readback %r != original %r" % (readback, self.orig_font_scale))


def build_parser():
    ap = argparse.ArgumentParser(
        description="TinyASR Android repeatable AVD large-font/touch-target check "
                    "(destructive on the test AVD: installs APK, clears app data, changes font_scale)")
    ap.add_argument("--apk", required=True, help="path to the built debuggable test APK")
    ap.add_argument("--avd", default="", help="AVD name; starts a headless emulator (serial defaults to emulator-5554)")
    ap.add_argument("--serial", default="", help="existing emulator serial; must start with emulator-")
    ap.add_argument("--sdk", default="", help="Android SDK root (or use ANDROID_HOME/ANDROID_SDK_ROOT)")
    ap.add_argument("--adb", default="", help="explicit adb executable")
    ap.add_argument("--emulator", default="", help="explicit emulator executable")
    ap.add_argument("--boot-timeout", type=int, default=180)
    ap.add_argument("--timeout", type=int, default=45, help="per-UI wait timeout in seconds")
    ap.add_argument("--font-scale", default="2.0", help="system font_scale to test (default 2.0 = 200%%)")
    ap.add_argument("--allow-online", action="store_true",
                    help="do not require the offline startup-failure dialog")
    ap.add_argument("--isolate-offline", action="store_true",
                    help="temporarily enable airplane mode and disable Wi-Fi/mobile data, "
                         "then restore the saved network state in the finally block")
    ap.add_argument("--keep-emulator", action="store_true", help="leave a script-started emulator running")
    return ap


def main():
    ap = build_parser()
    args = ap.parse_args()
    if args.avd and args.serial and args.serial != "emulator-5554":
        ap.error("--avd starts the default emulator-5554; omit --serial or use --serial without --avd")
    if args.serial and not args.serial.startswith("emulator-"):
        ap.error("--serial must be an emulator serial (for example emulator-5554)")
    if args.allow_online and args.isolate_offline:
        ap.error("--isolate-offline cannot be combined with --allow-online")
    try:
        if float(args.font_scale) <= 0:
            raise ValueError
    except ValueError:
        ap.error("--font-scale must be a positive number (for example 2.0)")
    checker = FontScaleCheck(args)
    try:
        result = checker.run_check()
        print(result, flush=True)
        return 0
    except Exception as e:
        checker.failed = True
        print("FONT_SCALE_CHECK_FAILED: %s" % e, file=sys.stderr, flush=True)
        if checker.emulator_log_path:
            print("emulator log kept at: %s" % checker.emulator_log_path, file=sys.stderr, flush=True)
        return 1
    finally:
        try:
            checker.restore_font_scale()
        except Exception as e:
            print("FONT_SCALE_CLEANUP_WARNING: restore font_scale: %s" % e, file=sys.stderr, flush=True)
        try:
            checker.restore_webview_provider()
        except Exception as e:
            print("FONT_SCALE_CLEANUP_WARNING: restore webview provider: %s" % e,
                  file=sys.stderr, flush=True)
        try:
            checker.restore_network_state()
        except Exception as e:
            print("FONT_SCALE_CLEANUP_WARNING: restore network: %s" % e, file=sys.stderr, flush=True)
        try:
            checker.stop_emulator()
        except Exception as e:
            print("FONT_SCALE_CLEANUP_WARNING: stop emulator: %s" % e, file=sys.stderr, flush=True)


if __name__ == "__main__":
    sys.exit(main())
