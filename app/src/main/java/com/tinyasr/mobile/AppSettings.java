// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 TinyASR Android contributors
package com.tinyasr.mobile;

import android.content.Context;
import android.content.SharedPreferences;

import org.json.JSONObject;

/**
 * App settings stored in SharedPreferences ("settings"). Shared by the UI and the download layer so a
 * change takes effect for in-flight and future downloads without a restart.
 */
final class AppSettings {
    private static final String FILE = "settings";

    static final String KEY_BG_POLICY = "bg_policy";
    static final String KEY_WIFI_ONLY = "wifi_only";
    static final String KEY_CACHE_QUOTA_MB = "cache_quota_mb";
    static final String KEY_ONBOARDED = "onboarded";
    static final String KEY_AUTO_SAVE_REC = "auto_save_recording";
    static final String KEY_REC_KEEP = "recording_keep";
    static final String KEY_SECURE_SCREEN = "secure_screen";
    static final String KEY_PAGE_HISTORY = "page_history";
    static final String KEY_THEME = "theme_mode";
    static final String KEY_ADAPTIVE_GUIDE_SEEN = "adaptive_guide_seen";
    static final String KEY_KEEP_SCREEN_ON = "keep_screen_on";
    static final String KEY_CTX_TITLE = "ctx_title";
    static final String KEY_CTX_DESCRIPTION = "ctx_description";
    static final String KEY_CTX_CAPTION = "ctx_caption";
    static final String KEY_CTX_SCORE = "ctx_score";

    static final String BG_STOP = "stop";
    static final String BG_CONTINUE = "continue";
    static final String THEME_AUTO = "auto";
    static final String THEME_LIGHT = "light";
    static final String THEME_DARK = "dark";

    static final int DEFAULT_QUOTA_MB = 300;
    /** v1.5.1 recognition context limits and defaults (matching the engine's default biasing score). */
    static final int CTX_TITLE_MAX = 2000;
    static final int CTX_DESCRIPTION_MAX = 10000;
    static final int CTX_CAPTION_MAX = 10000;
    static final float CTX_SCORE_MIN = 0.5f;
    static final float CTX_SCORE_MAX = 3.0f;
    static final float CTX_DEFAULT_SCORE = 1.5f;

    private AppSettings() { }

    private static SharedPreferences prefs(Context c) {
        return c.getApplicationContext().getSharedPreferences(FILE, Context.MODE_PRIVATE);
    }

    static String backgroundPolicy(Context c) {
        String v = prefs(c).getString(KEY_BG_POLICY, BG_STOP);
        return BG_CONTINUE.equals(v) ? BG_CONTINUE : BG_STOP;
    }

    static boolean wifiOnly(Context c) {
        return prefs(c).getBoolean(KEY_WIFI_ONLY, false);
    }

    static void setWifiOnly(Context c, boolean value) {
        prefs(c).edit().putBoolean(KEY_WIFI_ONLY, value).apply();
    }

    /** Cache quota in MiB; 0 means unlimited. */
    static int cacheQuotaMb(Context c) {
        return prefs(c).getInt(KEY_CACHE_QUOTA_MB, DEFAULT_QUOTA_MB);
    }

    static void setCacheQuotaMb(Context c, int mb) {
        prefs(c).edit().putInt(KEY_CACHE_QUOTA_MB, Math.max(0, mb)).apply();
    }

    /** Whether a finished recording is saved automatically (default off: recordings stay in memory only). */
    static boolean autoSaveRecording(Context c) {
        return prefs(c).getBoolean(KEY_AUTO_SAVE_REC, false);
    }

    static void setAutoSaveRecording(Context c, boolean value) {
        prefs(c).edit().putBoolean(KEY_AUTO_SAVE_REC, value).apply();
    }

    /** How many recordings to keep (0 = unlimited; default 100). */
    static int recordingKeepCount(Context c) {
        return prefs(c).getInt(KEY_REC_KEEP, 100);
    }

    static void setRecordingKeepCount(Context c, int count) {
        prefs(c).edit().putInt(KEY_REC_KEEP, Math.max(0, count)).apply();
    }

    /**
     * v1.8.2: optional sensitive mode. When on, the activity adds FLAG_SECURE so the system blocks
     * screenshots/screen recordings and hides the content from recent-task previews. Off by default.
     */
    static boolean secureScreen(Context c) {
        return prefs(c).getBoolean(KEY_SECURE_SCREEN, false);
    }

    static void setSecureScreen(Context c, boolean value) {
        prefs(c).edit().putBoolean(KEY_SECURE_SCREEN, value).apply();
    }

    /**
     * v1.8.7: optional page-level transcript history. Off by default; records are stored only in the
     * page's local storage and are never uploaded. Turning this off keeps existing records.
     */
    static boolean pageHistoryEnabled(Context c) {
        return prefs(c).getBoolean(KEY_PAGE_HISTORY, false);
    }

    static void setPageHistoryEnabled(Context c, boolean value) {
        prefs(c).edit().putBoolean(KEY_PAGE_HISTORY, value).apply();
    }

    /**
     * v1.8.30: keep the display on while a live recording is active. Default on so a long dictation
     * is not interrupted by the screen timeout; users can disable it in recording settings.
     */
    static boolean keepScreenOn(Context c) {
        return prefs(c).getBoolean(KEY_KEEP_SCREEN_ON, true);
    }

    static void setKeepScreenOn(Context c, boolean value) {
        prefs(c).edit().putBoolean(KEY_KEEP_SCREEN_ON, value).apply();
    }

    // ------------------------------------------------------------------ v1.8.26 appearance theme

    static String normalizeTheme(String value) {
        return (THEME_LIGHT.equals(value) || THEME_DARK.equals(value)) ? value : THEME_AUTO;
    }

    /**
     * Appearance preference: "auto" (follow the system), "light" or "dark". Read through the base
     * context directly because MainActivity.attachBaseContext calls this before the Application exists.
     */
    static String themeMode(Context c) {
        try {
            SharedPreferences p = c.getSharedPreferences(FILE, Context.MODE_PRIVATE);
            return normalizeTheme(p.getString(KEY_THEME, THEME_AUTO));
        } catch (Throwable t) {
            return THEME_AUTO;
        }
    }

    static void setThemeMode(Context c, String value) {
        prefs(c).edit().putString(KEY_THEME, normalizeTheme(value)).apply();
    }

    // ------------------------------------------------------------------ v1.6.1 UI language

    /** UI language preference: "auto" (follow the system), "zh" or "en". */
    static String uiLanguage(Context c) {
        return UiLocale.normalize(prefs(c).getString(UiLocale.PREF_KEY, UiLocale.AUTO));
    }

    static void setUiLanguage(Context c, String value) {
        prefs(c).edit().putString(UiLocale.PREF_KEY, UiLocale.normalize(value)).apply();
    }

    // ------------------------------------------------------------------ v1.5.1 recognition context

    static String contextTitle(Context c) {
        return clip(prefs(c).getString(KEY_CTX_TITLE, ""), CTX_TITLE_MAX);
    }

    static String contextDescription(Context c) {
        return clip(prefs(c).getString(KEY_CTX_DESCRIPTION, ""), CTX_DESCRIPTION_MAX);
    }

    static String contextCaption(Context c) {
        return clip(prefs(c).getString(KEY_CTX_CAPTION, ""), CTX_CAPTION_MAX);
    }

    /** Biasing score; values outside 0.5–3.0 fall back to the default 1.5. */
    static float contextScore(Context c) {
        float v = prefs(c).getFloat(KEY_CTX_SCORE, CTX_DEFAULT_SCORE);
        return (v >= CTX_SCORE_MIN && v <= CTX_SCORE_MAX) ? v : CTX_DEFAULT_SCORE;
    }

    static boolean hasRecognitionContext(Context c) {
        return !contextTitle(c).isEmpty() || !contextDescription(c).isEmpty() || !contextCaption(c).isEmpty();
    }

    static void setRecognitionContext(Context c, String title, String description, String caption, float score) {
        float v = (score >= CTX_SCORE_MIN && score <= CTX_SCORE_MAX) ? score : CTX_DEFAULT_SCORE;
        prefs(c).edit()
                .putString(KEY_CTX_TITLE, clip(title, CTX_TITLE_MAX))
                .putString(KEY_CTX_DESCRIPTION, clip(description, CTX_DESCRIPTION_MAX))
                .putString(KEY_CTX_CAPTION, clip(caption, CTX_CAPTION_MAX))
                .putFloat(KEY_CTX_SCORE, v)
                .apply();
    }

    static void clearRecognitionContext(Context c) {
        prefs(c).edit()
                .remove(KEY_CTX_TITLE)
                .remove(KEY_CTX_DESCRIPTION)
                .remove(KEY_CTX_CAPTION)
                .remove(KEY_CTX_SCORE)
                .apply();
    }

    /** JSON object read by the page's getRecognitionContext bridge (only sent to the local WASM engine). */
    static String recognitionContextJson(Context c) {
        try {
            JSONObject o = new JSONObject();
            o.put("title", contextTitle(c));
            o.put("description", contextDescription(c));
            o.put("caption", contextCaption(c));
            o.put("score", (double) contextScore(c));
            return o.toString();
        } catch (Throwable t) {
            return "{}";
        }
    }

    private static String clip(String s, int max) {
        if (s == null) return "";
        s = s.trim();
        return s.length() > max ? s.substring(0, max) : s;
    }

    static boolean onboardingDone(Context c) {
        return prefs(c).getBoolean(KEY_ONBOARDED, false);
    }

    static void setOnboardingDone(Context c) {
        prefs(c).edit().putBoolean(KEY_ONBOARDED, true).apply();
    }

    /** v1.8.28: whether the one-time split-screen / foldable adaptation guide was shown or dismissed. */
    static boolean adaptiveGuideSeen(Context c) {
        return prefs(c).getBoolean(KEY_ADAPTIVE_GUIDE_SEEN, false);
    }

    static void setAdaptiveGuideSeen(Context c, boolean seen) {
        prefs(c).edit().putBoolean(KEY_ADAPTIVE_GUIDE_SEEN, seen).apply();
    }
}
