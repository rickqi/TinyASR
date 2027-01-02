// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 TinyASR Android contributors
package com.tinyasr.mobile;

import static com.tinyasr.mobile.UiText.t;

import android.content.ContentValues;
import android.content.Context;
import android.Manifest;
import android.content.SharedPreferences;
import android.app.ActivityManager;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.os.Environment;
import android.os.SystemClock;
import android.provider.MediaStore;
import android.util.Log;
import android.webkit.WebView;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;

/**
 * Persistent diagnostic log (app logcat + rotating files in filesDir/logs/tinyasr.log and tinyasr.old.log).
 * The in-app "诊断" dialog can view, copy and clear it, and download or share a diagnostic ZIP.
 * Since v1.6.8 each log segment keeps up to 2 MiB; the current and previous segments are read,
 * displayed, searched and exported together (same for events.jsonl / events.old.jsonl), so a long
 * recording that triggers rotation no longer loses the earlier half from the diagnostic bundle.
 * A clean-exit marker and the previous-exit note at the next real process start help distinguish
 * force-stops/system kills from clean Activity destruction.
 *
 * v1.1.1: normal log writes are queued to a single daemon writer thread (bounded queue, drop-on-full)
 * so callers on the UI/download/JS-bridge threads never block on disk I/O. Crash logs use logSync().
 * Page-originated logs are rate limited (20 lines/second) to prevent log floods from scripts.
 */
final class DiagLog {
    private static final String TAG = "TinyASR";
    private static final int JS_MAX_LINES_PER_SECOND = 20;
    private static final String STATE_PREFS = "diag_state";
    private static final String KEY_CLEAN_EXIT_MS = "clean_exit_ms";

    private static final Object FILE_LOCK = new Object();
    private static final Object JS_LOCK = new Object();
    private static final DiagLogQueue QUEUE = new DiagLogQueue(DiagLogPolicy.QUEUE_CAPACITY);
    private static final SimpleDateFormat TS = new SimpleDateFormat("MM-dd HH:mm:ss.SSS", Locale.US);
    private static final SimpleDateFormat FILE_TS = new SimpleDateFormat("yyyyMMdd-HHmmss", Locale.US);

    private static Context appContext;
    private static File logFile;
    private static File oldFile;
    private static File eventsFile;
    private static File eventsOldFile;
    private static DiagLogReader reader;
    private static long initElapsedMs;
    private static volatile boolean writerStarted;
    private static boolean processStartLogged;

    // page-log rate limiter state
    private static long jsWindowStart;
    private static int jsWindowCount;
    private static int jsWindowDropped;

    /**
     * v1.8.0: cached combined log text and parsed index. Normal appends read only the newly written
     * tail of tinyasr.log; a rotation, truncation, clear or external modification triggers a full
     * rebuild. All state is guarded by FILE_LOCK.
     */
    static final class Snapshot {
        final String text;
        final LogFilter.Index index;
        final boolean unchanged;
        final long bytesRead;

        Snapshot(String text, LogFilter.Index index, boolean unchanged, long bytesRead) {
            this.text = text;
            this.index = index;
            this.unchanged = unchanged;
            this.bytesRead = bytesRead;
        }
    }

    private static Snapshot cachedSnapshot;

    private DiagLog() { }

    static synchronized void init(Context context) {
        appContext = context.getApplicationContext();
        File dir = new File(appContext.getFilesDir(), "logs");
        if (!dir.isDirectory()) dir.mkdirs();
        logFile = new File(dir, "tinyasr.log");
        oldFile = new File(dir, "tinyasr.old.log");
        eventsFile = new File(dir, "events.jsonl");
        eventsOldFile = new File(dir, "events.old.jsonl");
        reader = new DiagLogReader(oldFile, logFile);
        boolean firstInProcess = !processStartLogged;
        processStartLogged = true;
        if (initElapsedMs == 0) initElapsedMs = SystemClock.elapsedRealtime();
        synchronized (FILE_LOCK) {
            try {
                DiagLogPolicy.rotateIfNeeded(logFile, oldFile, DiagLogPolicy.MAX_LOG_BYTES);
                DiagLogPolicy.rotateIfNeeded(eventsFile, eventsOldFile, DiagLogPolicy.MAX_EVENTS_BYTES);
            } catch (Throwable ignored) { }
            invalidateCacheLocked();
        }
        startWriter();
        if (firstInProcess) {
            log("INFO", "diag", "===== app process start =====");
            logPreviousExitMarker();
        } else {
            // Activity recreation in the same process: a marker written by the old Activity is stale.
            if (!clearCleanExitMarker()) log("WARN", "diag", "failed to clear stale clean exit marker");
        }
    }

    /** True once per real process start; Activity recreations do not repeat this, and stale markers are cleared. */
    private static void logPreviousExitMarker() {
        if (appContext == null) return;
        try {
            SharedPreferences sp = appContext.getSharedPreferences(STATE_PREFS, Context.MODE_PRIVATE);
            long cleanMs = sp.getLong(KEY_CLEAN_EXIT_MS, 0L);
            if (cleanMs > 0) {
                // Synchronous removal: a stale marker left after a failed write would be reported as a clean exit.
                boolean cleared = sp.edit().remove(KEY_CLEAN_EXIT_MS).commit();
                log("INFO", "diag", "previous exit marker: clean onDestroy at " + formatTs(cleanMs)
                        + (cleared ? "" : " (clear failed)"));
            } else {
                log("INFO", "diag", "previous exit marker: absent (first run, force-stop, system kill, or abnormal exit)");
            }
        } catch (Throwable ignored) { }
    }

    private static boolean clearCleanExitMarker() {
        if (appContext == null) return true;
        try {
            return appContext.getSharedPreferences(STATE_PREFS, Context.MODE_PRIVATE)
                    .edit().remove(KEY_CLEAN_EXIT_MS).commit();
        } catch (Throwable ignored) {
            return false;
        }
    }

    /** Called by the single Activity when it finishes normally (not on configuration recreation). */
    static void markCleanExit() {
        if (appContext == null) return;
        try {
            boolean saved = appContext.getSharedPreferences(STATE_PREFS, Context.MODE_PRIVATE)
                    .edit().putLong(KEY_CLEAN_EXIT_MS, System.currentTimeMillis()).commit();
            log("INFO", "diag", saved ? "clean exit marker saved (onDestroy)" : "clean exit marker save failed");
        } catch (Throwable t) {
            log("WARN", "diag", "clean exit marker failed: " + t);
        }
    }

    private static void startWriter() {
        if (writerStarted) return;
        writerStarted = true;
        Thread t = new Thread(() -> {
            while (true) {
                try {
                    String line = QUEUE.take();
                    writeLineBlocking(line);
                } catch (InterruptedException e) {
                    return;
                } catch (Throwable ignored) { }
            }
        }, "tinyasr-diag-writer");
        t.setDaemon(true);
        t.start();
    }

    static String i(String tag, String msg) {
        log("INFO", tag, msg);
        return msg;
    }

    static String w(String tag, String msg) {
        log("WARN", tag, msg);
        return msg;
    }

    static String e(String tag, String msg) {
        log("ERROR", tag, msg);
        return msg;
    }

    /**
     * v1.6.4: structured phase event, one JSON object per line in events.jsonl. Low-frequency by design
     * (page ready, model download/cache hit, model load, first text). Fields must be a JSON object string.
     */
    static void event(String kind, String tag, String fieldsJson) {
        JSONObject o = new JSONObject();
        try {
            o.put("ts", System.currentTimeMillis());
            o.put("uptimeMs", SystemClock.elapsedRealtime());
            o.put("sinceInitMs", initElapsedMs == 0 ? 0 : SystemClock.elapsedRealtime() - initElapsedMs);
            o.put("kind", kind == null ? "" : kind);
            o.put("tag", tag == null ? "" : tag);
            if (fieldsJson != null && !fieldsJson.trim().isEmpty()) {
                try {
                    o.put("fields", new JSONObject(fieldsJson));
                } catch (Throwable t) {
                    o.put("raw", fieldsJson.length() > 1000 ? fieldsJson.substring(0, 1000) : fieldsJson);
                }
            }
        } catch (Throwable t) {
            return;
        }
        String line = o.toString();
        synchronized (FILE_LOCK) {
            if (eventsFile == null) return;
            try {
                DiagLogPolicy.rotateIfNeeded(eventsFile, eventsOldFile, DiagLogPolicy.MAX_EVENTS_BYTES);
                try (FileOutputStream out = new FileOutputStream(eventsFile, true)) {
                    out.write((line + "\n").getBytes(StandardCharsets.UTF_8));
                }
            } catch (Throwable ignored) { }
        }
    }

    /**
     * v1.6.4: reads structured events. Since v1.6.8 the previous rotated segment
     * (events.old.jsonl) is returned before the current one, so events are not lost at rotation.
     */
    static String readEvents() {
        synchronized (FILE_LOCK) {
            try {
                String old = readTextFile(eventsOldFile);
                String cur = readTextFile(eventsFile);
                return DiagLogPolicy.combineSegments(old, cur);
            } catch (Throwable t) {
                return "";
            }
        }
    }

    static void e(String tag, String msg, Throwable t) {
        log("ERROR", tag, msg + (t == null ? "" : "\n" + Log.getStackTraceString(t)));
    }

    /** Entry point for page JavaScript: tinyasrAndroid.log(level, tag, message). Rate limited. */
    static void fromJs(String level, String tag, String msg) {
        String lv = normalizeLevel(level);
        if (tag == null || tag.isEmpty()) tag = "js";
        if (tag.length() > 40) tag = tag.substring(0, 40);
        if (msg == null) msg = "";
        if (msg.length() > 3500) msg = msg.substring(0, 3500) + "…";

        long now = SystemClock.elapsedRealtime();
        synchronized (JS_LOCK) {
            if (now - jsWindowStart >= 1000) {
                int dropped = jsWindowDropped;
                jsWindowStart = now;
                jsWindowDropped = 0;
                jsWindowCount = 0;
                if (dropped > 0) {
                    writeLogcat("WARN", "js-log-rate", "dropped " + dropped + " page log lines in previous second");
                }
            }
            if (jsWindowCount >= JS_MAX_LINES_PER_SECOND) {
                jsWindowDropped++;
                return;
            }
            jsWindowCount++;
        }
        log(lv, tag, msg);
    }

    private static String normalizeLevel(String level) {
        String lv = level == null ? "INFO" : level.toUpperCase(Locale.US);
        if (!lv.equals("INFO") && !lv.equals("WARN") && !lv.equals("ERROR") && !lv.equals("DEBUG")) lv = "INFO";
        return lv;
    }

    /** Asynchronous normal log call: logcat now, file via the single writer thread. */
    static void log(String level, String tag, String msg) {
        String lv = normalizeLevel(level);
        if (tag == null) tag = "app";
        if (msg == null) msg = "";
        writeLogcat(lv, tag, msg);
        if (logFile == null) return;
        String ts;
        synchronized (TS) { ts = TS.format(new Date()); }
        String line = ts + " [" + lv + "] [" + tag + "] " + msg + "\n";
        if (!QUEUE.offer(line)) {
            long d = QUEUE.dropped();
            if ((d & 255L) == 1L) {
                try { Log.w(TAG, "[diag] log queue full; dropped lines=" + d); } catch (Throwable ignored) { }
            }
        }
    }

    /** Synchronous write for crash reporting only (bounded, does not wait for the queue). */
    static void logSync(String level, String tag, String msg, Throwable t) {
        String lv = normalizeLevel(level);
        String text = msg + (t == null ? "" : "\n" + Log.getStackTraceString(t));
        writeLogcat(lv, tag == null ? "crash" : tag, text);
        if (logFile == null) return;
        String ts;
        synchronized (TS) { ts = TS.format(new Date()); }
        writeLineBlocking(ts + " [" + lv + "] [" + (tag == null ? "crash" : tag) + "] " + text + "\n");
    }

    private static void writeLogcat(String lv, String tag, String msg) {
        int prio;
        if (lv.equals("ERROR")) prio = Log.ERROR;
        else if (lv.equals("WARN")) prio = Log.WARN;
        else if (lv.equals("DEBUG")) prio = Log.DEBUG;
        else prio = Log.INFO;
        try {
            Log.println(prio, TAG, "[" + tag + "] " + msg);
        } catch (Throwable ignored) { }
    }

    private static void writeLineBlocking(String line) {
        if (logFile == null) return;
        synchronized (FILE_LOCK) {
            try {
                rotateIfNeededLocked();
                try (FileOutputStream out = new FileOutputStream(logFile, true)) {
                    out.write(line.getBytes(StandardCharsets.UTF_8));
                }
            } catch (Throwable ignored) { }
        }
    }

    private static void rotateIfNeededLocked() {
        try {
            DiagLogPolicy.rotateIfNeeded(logFile, oldFile, DiagLogPolicy.MAX_LOG_BYTES);
        } catch (Throwable ignored) { }
    }

    /** Writes any queued lines synchronously for a short bounded time (used before reading/exporting). */
    private static void flushPending(long maxMillis) {
        long deadline = System.nanoTime() + maxMillis * 1_000_000L;
        String line;
        while ((line = QUEUE.poll()) != null) {
            writeLineBlocking(line);
            if (System.nanoTime() > deadline) break;
        }
    }

    private static void invalidateCacheLocked() {
        cachedSnapshot = null;
        if (reader != null) reader.invalidate();
    }

    /**
     * v1.8.0: snapshot of the merged current + previous log for the viewer, copy and diagnostic
     * exports. Repeated calls reuse the cached parsed index and read at most the appended tail.
     */
    static Snapshot snapshot() {
        if (logFile == null || reader == null) {
            return new Snapshot(t("(诊断日志尚未初始化)"), LogFilter.index(""), true, 0L);
        }
        flushPending(800);
        synchronized (FILE_LOCK) {
            try {
                DiagLogReader.Read read = reader.read();
                if (read.unchanged && cachedSnapshot != null) {
                    return new Snapshot(cachedSnapshot.text, cachedSnapshot.index, true, 0L);
                }
                cachedSnapshot = new Snapshot(read.anyFile ? read.text : t("(暂无日志)"),
                        read.anyFile ? LogFilter.index(read.text) : LogFilter.index(""), false, read.bytesRead);
                return cachedSnapshot;
            } catch (Throwable t) {
                invalidateCacheLocked();
                return new Snapshot(t("(读取日志失败: ") + t + ")", LogFilter.index(""), false, 0L);
            }
        }
    }

    static String readAll() {
        return snapshot().text;
    }

    private static String readTextFile(File f) throws IOException {
        if (f == null || !f.exists()) return "";
        try (FileInputStream in = new FileInputStream(f)) {
            ByteArrayOutputStream bos = new ByteArrayOutputStream((int) Math.min(f.length(), 8L * 1024 * 1024));
            byte[] buf = new byte[16 * 1024];
            int n;
            while ((n = in.read(buf)) != -1) bos.write(buf, 0, n);
            return new String(bos.toByteArray(), StandardCharsets.UTF_8);
        }
    }

    private static long lengthOf(File f) {
        return f != null && f.exists() ? f.length() : 0L;
    }

    /** v1.6.8: retention sizes included in the report so rotation is visible after the fact. */
    static String storageSummary() {
        synchronized (FILE_LOCK) {
            return "log=" + lengthOf(logFile) + "B, oldLog=" + lengthOf(oldFile)
                    + "B, events=" + lengthOf(eventsFile) + "B, oldEvents=" + lengthOf(eventsOldFile)
                    + "B (per-log-segment limit " + DiagLogPolicy.MAX_LOG_BYTES + "B)";
        }
    }

    static void clear() {
        synchronized (FILE_LOCK) {
            try {
                QUEUE.clear();
                if (logFile != null) {
                    try (FileOutputStream out = new FileOutputStream(logFile, false)) {
                        out.write((formatNow() + t(" [INFO] [diag] 日志已清空\n")).getBytes(StandardCharsets.UTF_8));
                    }
                }
                if (oldFile != null && oldFile.exists()) oldFile.delete();
                if (eventsFile != null) {
                    try (FileOutputStream out = new FileOutputStream(eventsFile, false)) { }
                }
                if (eventsOldFile != null && eventsOldFile.exists()) eventsOldFile.delete();
                invalidateCacheLocked();
            } catch (Throwable ignored) { }
        }
        try { Log.println(Log.INFO, TAG, t("[diag] 日志已清空")); } catch (Throwable ignored) { }
    }

    /**
     * v1.6.2: builds the human-readable diagnostic report that is bundled with the page snapshot and the raw
     * application log. Device identifiers are included (the user explicitly downloads this to report a problem);
     * transcript text, audio, files, location and contacts are not.
     */
    static String buildDiagnosticReport(Context context, String pageSnapshot, String appState, String log, String events) {
        return buildDiagnosticReport(context, pageSnapshot, appState, log, events, false);
    }

    static String buildDiagnosticReport(Context context, String pageSnapshot, String appState, String log, String events, boolean redact) {
        StringBuilder sb = new StringBuilder(64 * 1024);
        sb.append("TinyASR Android diagnostic bundle\n");
        sb.append("Generated: ").append(formatNow()).append("\n");
        String version = "?";
        try {
            PackageInfo pi = context.getPackageManager().getPackageInfo(context.getPackageName(), 0);
            version = pi.versionName + " (" + pi.versionCode + ")";
        } catch (Throwable ignored) { }
        sb.append("App: ").append(version).append(" package=").append(context.getPackageName()).append("\n");
        if (redact) {
            sb.append("Redaction: enabled (device identifiers, system properties, paths and filenames hidden)\n");
            sb.append("Device: <redacted>\n");
            sb.append("Android: ").append(Build.VERSION.RELEASE).append(" (API ").append(Build.VERSION.SDK_INT).append(")\n");
            sb.append("Fingerprint: <redacted>\n");
        } else {
            sb.append("Device: ").append(Build.MANUFACTURER).append(" / ").append(Build.BRAND)
                    .append(" / ").append(Build.MODEL).append("\n");
            sb.append("Android: ").append(Build.VERSION.RELEASE).append(" (API ").append(Build.VERSION.SDK_INT)
                    .append("), display=").append(Build.DISPLAY).append("\n");
            sb.append("Fingerprint: ").append(Build.FINGERPRINT).append("\n");
        }
        try {
            PackageInfo wp = WebView.getCurrentWebViewPackage();
            if (wp != null) {
                sb.append("WebView: ").append(wp.packageName).append(" ").append(wp.versionName)
                        .append(" (").append(wp.versionCode).append(")\n");
            } else {
                sb.append("WebView: provider unknown\n");
            }
        } catch (Throwable t) {
            sb.append("WebView: provider query failed: ").append(t).append("\n");
        }
        sb.append("Locale: ").append(Locale.getDefault().toLanguageTag()).append("\n");
        try {
            boolean mic = context.checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED;
            sb.append("Mic permission: ").append(mic ? "granted" : "denied").append("\n");
        } catch (Throwable ignored) { }
        try {
            ActivityManager am = (ActivityManager) context.getSystemService(Context.ACTIVITY_SERVICE);
            if (am != null) {
                ActivityManager.MemoryInfo mi = new ActivityManager.MemoryInfo();
                am.getMemoryInfo(mi);
                sb.append("RAM: total=").append(mi.totalMem / 1048576).append(" MiB, available=")
                        .append(mi.availMem / 1048576).append(" MiB, lowMemory=").append(mi.lowMemory).append("\n");
            }
        } catch (Throwable ignored) { }
        sb.append("App state: ").append(appState == null ? "" : appState).append("\n");
        sb.append("Log retention: ").append(storageSummary()).append("\n");
        String page = pageSnapshot == null || pageSnapshot.trim().isEmpty() ? "{}" : pageSnapshot;
        sb.append("\n===== Page diagnostic (JSON; state/counts/error text only, no transcript text) =====\n");
        sb.append(redact ? DiagnosticRedactor.redact(page) : page).append("\n");
        String logText = log == null ? "" : log;
        sb.append("\n===== Application log =====\n").append(redact ? DiagnosticRedactor.redact(logText) : logText).append("\n");
        sb.append("\n===== Structured events (JSON lines; also in events.jsonl) =====\n")
                .append(redact ? DiagnosticRedactor.redact(events == null ? "" : events)
                        : (events == null ? "" : events)).append("\n");
        return sb.toString();
    }

    /**
     * v1.6.2: downloads a ZIP with report.txt, page-diagnostic.json, tinyasr.log and events.jsonl. On
     * Android 10+ it is written to the public Downloads/TinyASR folder via MediaStore (no storage
     * permission needed); on older versions or if that fails it falls back to the app-specific
     * external directory or internal files dir. Only this user-triggered diagnostic bundle remains;
     * the legacy raw-log save path was removed in v1.8.2. Must be called off the main thread.
     */
    static String exportDiagnostics(Context context, String pageSnapshot, String appState) {
        return exportDiagnostics(context, pageSnapshot, appState, false);
    }

    static String exportDiagnostics(Context context, String pageSnapshot, String appState, boolean redact) {
        log("INFO", "diag", "diagnostic export requested; redacted=" + redact);
        byte[] data;
        try {
            data = buildDiagnosticZip(context, pageSnapshot, appState, redact);
        } catch (Throwable t) {
            log("ERROR", "diag", "diagnostic pack build failed: " + t);
            return t("生成诊断包失败：") + t;
        }
        String name = "tinyasr-diagnostics-" + formatFileNow() + ".zip";
        if (Build.VERSION.SDK_INT >= 29 && context != null) {
            try {
                ContentValues values = new ContentValues();
                values.put(MediaStore.MediaColumns.DISPLAY_NAME, name);
                values.put(MediaStore.MediaColumns.MIME_TYPE, "application/zip");
                values.put(MediaStore.MediaColumns.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS + "/TinyASR");
                Uri uri = context.getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, values);
                if (uri == null) throw new IOException("MediaStore insert returned null");
                try (OutputStream os = context.getContentResolver().openOutputStream(uri)) {
                    if (os == null) throw new IOException("openOutputStream returned null");
                    os.write(data);
                }
                log("INFO", "diag", t("诊断包已导出到 下载/TinyASR/") + name);
                return t("诊断包已保存到：下载/TinyASR/") + name;
            } catch (Throwable t) {
                log("WARN", "diag", "MediaStore diagnostic export failed: " + t);
            }
        }
        try {
            File dir = context != null ? context.getExternalFilesDir("logs") : null;
            if (dir == null) dir = new File(appContext.getFilesDir(), "logs");
            if (!dir.isDirectory()) dir.mkdirs();
            File f = new File(dir, name);
            try (FileOutputStream out = new FileOutputStream(f)) { out.write(data); }
            log("INFO", "diag", t("诊断包已导出到 ") + f.getAbsolutePath());
            return t("诊断包已保存到：") + f.getAbsolutePath();
        } catch (Throwable t) {
            log("ERROR", "diag", "diagnostic export failed: " + t);
            return t("保存诊断包失败：") + t;
        }
    }

    /** v1.6.3: assembles the diagnostic ZIP bytes from the current log, page snapshot and app state. */
    static byte[] buildDiagnosticZip(Context context, String pageSnapshot, String appState) throws Exception {
        return buildDiagnosticZip(context, pageSnapshot, appState, false);
    }

    static byte[] buildDiagnosticZip(Context context, String pageSnapshot, String appState, boolean redact) throws Exception {
        String log = readAll();
        String events = readEvents();
        String page = pageSnapshot == null || pageSnapshot.trim().isEmpty() ? "{}" : pageSnapshot;
        String report = buildDiagnosticReport(context, page, appState, log, events, redact);
        String logOut = redact ? DiagnosticRedactor.redact(log) : log;
        String pageOut = redact ? DiagnosticRedactor.redact(page) : page;
        String eventsOut = redact ? DiagnosticRedactor.redact(events) : events;
        return DiagnosticPack.buildZip(report, pageOut, logOut, eventsOut);
    }

    /**
     * v1.6.3: writes a diagnostic ZIP to {@code cache/diagnostics/} for the system share sheet. The read-only
     * content URI is created by {@link RecordingProvider#diagnosticUriFor}. Must be called off the main thread.
     */
    static File writeDiagnosticShareFile(Context context, String pageSnapshot, String appState) throws Exception {
        return writeDiagnosticShareFile(context, pageSnapshot, appState, false);
    }

    static File writeDiagnosticShareFile(Context context, String pageSnapshot, String appState, boolean redact) throws Exception {
        byte[] data = buildDiagnosticZip(context, pageSnapshot, appState, redact);
        File dir = RecordingProvider.diagnosticDir(context);
        File f = new File(dir, "tinyasr-diagnostics-share-" + formatFileNow() + ".zip");
        try (FileOutputStream out = new FileOutputStream(f)) {
            out.write(data);
        }
        return f;
    }

    private static String formatNow() {
        synchronized (TS) { return TS.format(new Date()); }
    }

    private static String formatTs(long millis) {
        synchronized (TS) { return TS.format(new Date(millis)); }
    }

    private static String formatFileNow() {
        synchronized (FILE_TS) { return FILE_TS.format(new Date()); }
    }
}
