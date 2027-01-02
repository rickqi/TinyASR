// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 TinyASR Android contributors
import com.tinyasr.mobile.UiTextBridge;
import com.tinyasr.mobile.ModelNamesBridge;

/** v1.6.1: interface language detection and English string lookup (plain JVM, no Android). */
public class UiTextTest {
    private static int passed = 0;
    private static int failed = 0;

    private static void eq(String name, Object actual, Object expected) {
        if (expected == null ? actual == null : expected.equals(actual)) {
            passed++;
        } else {
            failed++;
            System.out.println("FAIL " + name + ": expected=" + expected + " actual=" + actual);
        }
    }

    private static void ok(String name, boolean cond) {
        if (cond) passed++;
        else { failed++; System.out.println("FAIL " + name); }
    }

    public static void main(String[] args) {
        // ---- resolve(preference, system language) ----
        eq("auto + zh -> zh", UiTextBridge.resolve("auto", "zh"), "zh");
        eq("auto + zh-Hans -> zh", UiTextBridge.resolve("auto", "zh-Hans"), "zh");
        eq("auto + en -> en", UiTextBridge.resolve("auto", "en"), "en");
        eq("auto + en-US -> en", UiTextBridge.resolve("auto", "en-US"), "en");
        eq("auto + fr -> en fallback", UiTextBridge.resolve("auto", "fr"), "en");
        eq("auto + ja -> en fallback", UiTextBridge.resolve("auto", "ja"), "en");
        eq("auto + empty -> en fallback", UiTextBridge.resolve("auto", ""), "en");
        eq("auto + null -> en fallback", UiTextBridge.resolve("auto", null), "en");
        eq("manual zh overrides en system", UiTextBridge.resolve("zh", "en-US"), "zh");
        eq("manual en overrides zh system", UiTextBridge.resolve("en", "zh-CN"), "en");
        eq("manual zh overrides empty system", UiTextBridge.resolve("zh", ""), "zh");
        eq("manual en overrides empty system", UiTextBridge.resolve("en", ""), "en");
        eq("invalid preference falls back to system zh", UiTextBridge.resolve("de", "zh"), "zh");
        eq("invalid preference falls back to system en", UiTextBridge.resolve("", "en"), "en");

        // ---- translate(language, text) ----
        eq("zh returns source", UiTextBridge.translate("zh", "暂停"), "暂停");
        eq("en translates 暂停", UiTextBridge.translate("en", "暂停"), "Pause");
        eq("en translates 取消", UiTextBridge.translate("en", "取消"), "Cancel");
        eq("en translates 正在下载", UiTextBridge.translate("en", "正在下载"), "Downloading");
        eq("en translates 启动失败", UiTextBridge.translate("en", "启动失败"), "Startup failed");
        eq("en translates 模型下载失败", UiTextBridge.translate("en", "模型下载失败"), "Model download failed");
        eq("en translates fragment", UiTextBridge.translate("en", " 个片段"), " segments");
        eq("unknown key is preserved", UiTextBridge.translate("en", "未登记的文案"), "未登记的文案");
        eq("null is preserved", UiTextBridge.translate("en", null), null);
        String pattern = UiTextBridge.translate("en", "已用 %.2f MiB%s · 仅 Wi‑Fi 下载：%s");
        ok("formatted pattern keeps three placeholders", pattern.contains("%.2f") && pattern.split("%s", -1).length == 3);
        eq("formatted string works", String.format(pattern, 6.23, "", "Off"), "Used 6.23 MiB · Wi‑Fi-only downloads: Off");
        String storage = UiTextBridge.translate("en", "存储空间不足：下载 %s 需要约 %.1f MiB（含 16 MiB 安全余量），当前可用 %.1f MiB；请清理存储后重试");
        eq("storage message formats", String.format(storage, "en-ru-uk.tzf.gz", 47.9, 12.5),
                "Insufficient storage: downloading en-ru-uk.tzf.gz needs about 47.9 MiB (including 16 MiB safety margin), but only 12.5 MiB is available; free up storage and retry");

        // ---- process language state used by UiText.t() ----
        UiTextBridge.setLanguage("en");
        eq("language() reports en", UiTextBridge.language(), "en");
        eq("t() uses en", UiTextBridge.t("取消"), "Cancel");
        eq("t() uses en for download prefix", UiTextBridge.t("正在下载") + " x", "Downloading x");
        eq("t() startup prefix", UiTextBridge.t("启动失败") + ": boom", "Startup failed: boom");
        UiTextBridge.setLanguage("zh");
        eq("language() reports zh", UiTextBridge.language(), "zh");
        eq("t() uses zh", UiTextBridge.t("取消"), "取消");
        UiTextBridge.setLanguage("fr");
        eq("unsupported language falls back to zh", UiTextBridge.language(), "zh");

        // v1.8.1: localized model/component labels for the download manager and cache list.
        UiTextBridge.setLanguage("zh");
        eq("model label zh", ModelNamesBridge.label("zh.tzf.gz"), "中文（简体 / 繁体）");
        eq("component label zh", ModelNamesBridge.label("silero_vad.onnx.gz"), "Silero VAD（语音活动检测）");
        eq("unknown model keeps file name", ModelNamesBridge.label("unknown.bin"), "unknown.bin");
        UiTextBridge.setLanguage("en");
        eq("model label en", ModelNamesBridge.label("zh.tzf.gz"), "Chinese (Simplified, Traditional)");
        eq("en-fa model label en", ModelNamesBridge.label("en-fa.tzf.gz"), "English / Persian");
        UiTextBridge.setLanguage("zh");

        // v1.8.2: sensitive-mode copy and removal of the legacy raw-log save messages.
        eq("en translates privacy menu", UiTextBridge.translate("en", "隐私与安全"),
                "Privacy & security");
        eq("en translates sensitive-mode state", UiTextBridge.translate("en", "敏感模式（禁止截屏与最近任务预览）："),
                "Sensitive mode (block screenshots and recent-app previews): ");
        eq("legacy raw-log export string removed",
                UiTextBridge.translate("en", "日志已保存到：下载/TinyASR/"), "日志已保存到：下载/TinyASR/");

        System.out.println("UiTextTest: passed=" + passed + " failed=" + failed);
        if (failed != 0) System.exit(1);
    }
}
