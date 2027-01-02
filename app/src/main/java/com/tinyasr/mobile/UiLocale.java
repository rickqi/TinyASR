// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 TinyASR Android contributors
package com.tinyasr.mobile;

import android.annotation.SuppressLint;
import android.content.Context;
import android.content.SharedPreferences;
import android.content.res.Configuration;
import android.content.res.Resources;
import android.os.LocaleList;

import java.util.Locale;

/**
 * v1.6.1: UI language detection and application.
 *
 * Preference values: "auto" (follow the system language), "zh" (Simplified Chinese), "en" (English).
 * With "auto", Chinese system languages (zh*) use Chinese and every other system language uses English.
 * The effective language drives both the native strings (UiText) and the loaded web page
 * (WebAssetServer picks index.html or index_en.html).
 */
final class UiLocale {
    static final String PREF_KEY = "ui_language";
    static final String AUTO = "auto";
    static final String ZH = "zh";
    static final String EN = "en";
    static final String FILE = "settings";

    private UiLocale() { }

    static String normalize(String value) {
        return (ZH.equals(value) || EN.equals(value)) ? value : AUTO;
    }

    /** Read the preference without needing a localized context (called from attachBaseContext). */
    static String pref(Context base) {
        try {
            SharedPreferences p = base.getSharedPreferences(FILE, Context.MODE_PRIVATE);
            return normalize(p.getString(PREF_KEY, AUTO));
        } catch (Throwable t) {
            return AUTO;
        }
    }

    static String systemLanguage(Context context) {
        String lang = "";
        try {
            // Always read the system configuration: an Activity's own resources may already be
            // overridden to a previously selected UI language.
            Configuration c = Resources.getSystem().getConfiguration();
            Locale l = c.getLocales().isEmpty() ? Locale.getDefault() : c.getLocales().get(0);
            if (l != null) lang = l.getLanguage();
        } catch (Throwable t) {
            lang = Locale.getDefault().getLanguage();
        }
        return lang == null ? "" : lang;
    }

    static String effective(Context context) {
        return UiText.resolve(pref(context), systemLanguage(context));
    }

    /**
     * Wrap a base context so that resource lookups (values/strings.xml, values-en/strings.xml)
     * and UiText follow the selected UI language. Also records the effective language for
     * UiText.t() calls made from non-context code (download worker, diagnostics, providers).
     */
    // The app is an APK with both locales bundled; it does not use Play App Bundle language splits.
    @SuppressLint("AppBundleLocaleChanges")
    static Context wrap(Context base) {
        String lang = effective(base);
        UiText.setLanguage(lang);
        try {
            Configuration c = new Configuration(base.getResources().getConfiguration());
            Locale locale = EN.equals(lang) ? Locale.US : Locale.SIMPLIFIED_CHINESE;
            c.setLocales(new LocaleList(locale));
            return base.createConfigurationContext(c);
        } catch (Throwable t) {
            return base;
        }
    }
}
