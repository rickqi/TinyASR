// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 TinyASR Android contributors
package com.tinyasr.mobile;

import static com.tinyasr.mobile.UiText.t;

import android.content.Context;
import android.net.ConnectivityManager;
import android.net.Network;
import android.net.NetworkCapabilities;
import android.net.Uri;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.os.StatFs;
import android.os.SystemClock;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.widget.Toast;

import org.json.JSONObject;

import java.io.BufferedOutputStream;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.io.PipedInputStream;
import java.io.PipedOutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.Arrays;
import java.util.Collections;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.atomic.AtomicLong;

/**
 * Serves the bundled web demo (assets/web) and the on-demand model cache over the virtual
 * origin https://appassets.androidplatform.net/.
 *
 * No model is bundled in the APK. When the page requests /models/<name>.gz, the file is
 * served from the app-private cache if present and valid; otherwise it is streamed from the
 * official TinyASR Hugging Face repository (hf-mirror first, then huggingface.co), verified
 * against assets/model-manifest.json (size + SHA-256) and only then atomically cached.
 *
 * v1.1.1:
 *  - pinned Hugging Face revision + size/SHA-256 manifest verification (fail closed);
 *  - single-flight per file, cancellable downloads, clearCache() cancels and waits for
 *    in-flight downloads so a cleared cache cannot be silently repopulated;
 *  - stale *.part files are removed at startup; external WebView requests are blocked.
 */
final class WebAssetServer {
    static final String HOST = "appassets.androidplatform.net";
    static final String START_URL = "https://" + HOST + "/web/index.html";

    /** Pinned Hugging Face repository revision of TelegramMessenger/TinyASR. */
    static final String HF_REVISION = "fd84d0d9d53869464859e521b7e783ddae89f056";
    private static final String[] MODEL_SOURCES = {
            "https://hf-mirror.com/TelegramMessenger/TinyASR/resolve/" + HF_REVISION + "/models/",
            "https://huggingface.co/TelegramMessenger/TinyASR/resolve/" + HF_REVISION + "/models/"
    };

    /** Attempts per source for transient network failures (429 chatty mirrors, 5xx, resets). */
    private static final int SOURCE_ATTEMPTS = 3;
    private static final long RETRY_BACKOFF_MS = 1500L;
    /** Extra free space required on top of the model size before starting a network download (v1.6.0). */
    private static final long SPACE_MARGIN_BYTES = 16L * 1024L * 1024L;

    private static final String CSP = "default-src 'self'; script-src 'self' 'unsafe-inline' 'wasm-unsafe-eval' blob:; "
            + "worker-src 'self' blob:; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
            + "media-src 'self' blob:; connect-src 'self' blob:; font-src 'self' data:; object-src 'none'; "
            + "base-uri 'none'; form-action 'none'";

    private static final Set<String> WEB_ASSETS = Collections.unmodifiableSet(new HashSet<>(Arrays.asList(
            "index.html", "index_en.html", "capability.html", "tinyasr.wasm", "tinyasr-relaxed.wasm",
            "tts/engine.js", "tts/kanti-client.js", "tts/read-aloud.js", "tts/lvdou.wasm", "tts/g2p.wasm",
            "tts/lvdou.lvd", "tts/g2p-dict.zg2u", "tts/kanti/index.js", "tts/kanti/core.js", "tts/kanti/voice.js")));

    /** v1.6.9: pre-start capability probe page (local asset only, never grants bridge trust). */
    static final String CAPABILITY_URL = "https://" + HOST + "/web/capability.html";

    private final Context appContext;
    private final File modelsDir;
    private final Set<String> allowedModels;
    /** Base components every start needs; never evicted by the cache quota (only ~6.2 MiB in total). */
    private static final Set<String> REQUIRED = Collections.unmodifiableSet(new HashSet<>(Arrays.asList(
            "silero_vad.onnx.gz", "tinylid.bin.gz", "tinypar.tpar.gz")));
    private final Map<String, ModelMeta> manifest = new HashMap<>();
    private final AtomicLong lastErrorToast = new AtomicLong(0);

    private final Object stateLock = new Object();
    private final Map<String, DownloadHandle> activeDownloads = new HashMap<>();
    private final Set<String> verifiedInMemory = java.util.concurrent.ConcurrentHashMap.newKeySet();
    private final Map<String, DlState> states = new java.util.concurrent.ConcurrentHashMap<>();
    private boolean clearing = false;
    /** v1.6.9: serializes offline imports with downloads/deletes/clears. */
    private boolean importing = false;
    private volatile String sharedMime = "application/octet-stream";
    /** Latest server instance, used by the download foreground service to poll/act on active downloads. */
    private static volatile WebAssetServer current;

    static final class ModelMeta {
        final long size;
        final String sha256;
        ModelMeta(long size, String sha256) {
            this.size = size;
            this.sha256 = sha256 == null ? "" : sha256.toLowerCase(Locale.US);
        }
    }

    /** Progress/state of one model file, polled by the in-app "下载与缓存" page. */
    static final class DlState {
        static final int IDLE = 0, RUNNING = 1, DONE = 2, FAILED = 3, CANCELLED = 4, PAUSED = 5;
        final String name;
        volatile int status = IDLE;
        volatile long got;
        volatile long total;
        volatile String host = "";
        volatile String error = "";
        volatile long updatedAt = System.currentTimeMillis();
        DlState(String name) { this.name = name; }

        String statusText() {
            switch (status) {
                case RUNNING: return total > 0 ? String.format(Locale.US, "%d%%", Math.min(100, got * 100 / total)) : "…";
                case DONE: return t("已完成");
                case FAILED: return t("失败");
                case CANCELLED: return t("已取消");
                case PAUSED: return t("已暂停");
                default: return t("未开始");
            }
        }
    }

    private static final class DownloadHandle {
        final String name;
        volatile boolean cancelled;
        volatile boolean paused;
        final Object pauseLock = new Object();
        volatile HttpURLConnection conn;
        DownloadHandle(String name) { this.name = name; }
        void setPaused(boolean value) {
            paused = value;
            synchronized (pauseLock) { pauseLock.notifyAll(); }
        }
        void cancel() {
            cancelled = true;
            paused = false;
            synchronized (pauseLock) { pauseLock.notifyAll(); }
            HttpURLConnection c = conn;
            if (c != null) {
                try { c.disconnect(); } catch (Throwable ignored) { }
            }
        }
    }

    WebAssetServer(Context context) {
        this.appContext = context.getApplicationContext();
        this.modelsDir = new File(appContext.getFilesDir(), "models");
        this.allowedModels = Collections.unmodifiableSet(new HashSet<>(Arrays.asList(AllowedModels.FILES)));
        loadManifest();
        cleanupStaleParts();
        current = this;
    }

    /** Latest server instance (or null before the activity created one). */
    static WebAssetServer getCurrent() {
        return current;
    }

    private void loadManifest() {
        try (InputStream in = appContext.getAssets().open("model-manifest.json")) {
            JSONObject root = new JSONObject(new String(readAll(in), StandardCharsets.UTF_8));
            JSONObject files = root.optJSONObject("files");
            if (files == null) files = root;
            int loaded = 0;
            for (String name : AllowedModels.FILES) {
                JSONObject o = files.optJSONObject(name);
                if (o == null) continue;
                long size = o.optLong("size", -1);
                String sha = o.optString("sha256", "");
                if (size > 0 && sha.length() == 64) {
                    manifest.put(name, new ModelMeta(size, sha));
                    loaded++;
                }
            }
            if (loaded != AllowedModels.FILES.length) {
                DiagLog.w("model", "model manifest incomplete: " + loaded + "/" + AllowedModels.FILES.length + " entries; missing entries cannot be downloaded");
            } else {
                DiagLog.i("model", "model manifest loaded: " + loaded + " files, HF revision " + HF_REVISION);
            }
        } catch (Throwable t) {
            DiagLog.e("model", "cannot load assets/model-manifest.json: " + t);
        }
    }

    private void cleanupStaleParts() {
        File[] files = modelsDir.listFiles();
        if (files == null) return;
        for (File f : files) {
            if (f.isFile() && (f.getName().endsWith(".part") || f.getName().endsWith(".importing"))) {
                if (f.delete()) DiagLog.i("model", "removed stale partial download/import temp: " + f.getName());
            }
        }
    }

    File getModelsDir() {
        return modelsDir;
    }

    /** v1.6.9: manifest entry for an allow-listed model name, or null. */
    ModelMeta metaFor(String name) {
        return manifest.get(name);
    }

    /** v1.6.9: immutable allow-list used by offline import validation. */
    Set<String> allowedModelNames() {
        return allowedModels;
    }

    long totalManifestBytes() {
        long total = 0;
        for (ModelMeta m : manifest.values()) total += m.size;
        return total;
    }

    /** v1.6.9: true only when an existing cache entry passes the manifest verification. */
    boolean isCachedModelValid(String name) {
        ModelMeta meta = manifest.get(name);
        if (meta == null) return false;
        File dest = new File(modelsDir, name);
        return dest.isFile() && verifyCached(dest, name, meta);
    }

    /** v1.6.9: mark a fully verified imported/cached file without exposing the marker format. */
    void markModelVerified(String name, String digest) {
        writeVerifiedMarker(name, digest);
    }

    static final int IMPORT_OK = 0;
    static final int IMPORT_BUSY_DOWNLOAD = 1;
    static final int IMPORT_BUSY_IMPORT = 2;
    static final int IMPORT_BUSY_CLEARING = 3;

    /**
     * v1.6.9: reserve exclusive access for one offline-import batch. While active, new model
     * downloads are rejected (the page sees a retryable 503) and delete/clear operations refuse
     * to remove files; existing active downloads block the start instead.
     */
    int beginImport() {
        synchronized (stateLock) {
            if (importing) return IMPORT_BUSY_IMPORT;
            if (clearing) return IMPORT_BUSY_CLEARING;
            if (!activeDownloads.isEmpty()) return IMPORT_BUSY_DOWNLOAD;
            importing = true;
            return IMPORT_OK;
        }
    }

    void endImport() {
        synchronized (stateLock) {
            importing = false;
            stateLock.notifyAll();
        }
    }

    boolean isImporting() {
        synchronized (stateLock) {
            return importing;
        }
    }

    /** MIME type for the currently shared audio/video file served at /shared/import (for ACTION_SEND import). */
    void setSharedMime(String mime) {
        if (mime != null && !mime.isEmpty()) sharedMime = mime;
    }

    /** Handles requests for the virtual app origin; every other host is blocked (403). */
    WebResourceResponse handle(WebResourceRequest request) {
        try {
            Uri uri = request.getUrl();
            if (uri == null) return textResponse(400, "Bad Request", "bad request");
            if (!HOST.equals(uri.getHost())) {
                // Only the local demo page is allowed to issue WebView requests. External links are opened in
                // the system browser via shouldOverrideUrlLoading, never fetched inside the WebView.
                DiagLog.w("security", "blocked external WebView request: " + uri);
                return textResponse(403, "Forbidden", "external requests are blocked");
            }
            String path = uri.getPath();
            String method = request.getMethod();
            if (path == null) return textResponse(404, "Not Found", "not found");
            if ("/favicon.ico".equals(path)) return textResponse(204, "No Content", "");
            if (method != null && !"GET".equalsIgnoreCase(method) && !"HEAD".equalsIgnoreCase(method)) {
                return textResponse(405, "Method Not Allowed", "method not allowed");
            }
            if ("/shared/import".equals(path)) {
                // A file shared from another app, copied to the app cache by MainActivity.importSharedUri().
                File shared = new File(appContext.getCacheDir(), "shared_import.dat");
                if (!shared.isFile() || shared.length() <= 0) return textResponse(404, "Not Found", "no shared file");
                try {
                    FileInputStream in = new FileInputStream(shared);
                    Map<String, String> headers = baseHeaders();
                    headers.put("Content-Type", sharedMime);
                    headers.put("Content-Length", Long.toString(shared.length()));
                    headers.put("Cache-Control", "no-store");
                    headers.put("X-Content-Type-Options", "nosniff");
                    return new WebResourceResponse(sharedMime, null, 200, "OK", headers, in);
                } catch (IOException e) {
                    DiagLog.w("share", "cannot serve shared file: " + e);
                    return textResponse(500, "Internal Server Error", "cannot read shared file");
                }
            }
            if (path.startsWith("/models/")) {
                String name = path.substring("/models/".length());
                if (!allowedModels.contains(name)) return textResponse(404, "Not Found", "unknown model file");
                if ("HEAD".equalsIgnoreCase(method)) {
                    File cached = new File(modelsDir, name);
                    if (!cached.isFile()) return textResponse(404, "Not Found", "not cached");
                    Map<String, String> headers = baseHeaders();
                    headers.put("Content-Type", "application/gzip");
                    headers.put("Content-Length", Long.toString(cached.length()));
                    return new WebResourceResponse("application/gzip", null, 200, "OK", headers, new ByteArrayInputStream(new byte[0]));
                }
                return serveModel(name);
            }
            if (path.startsWith("/web/")) {
                String rel = path.substring("/web/".length());
                if ("index.html".equals(rel) && UiText.isEnglish()) rel = "index_en.html";
                if (!WEB_ASSETS.contains(rel)) return textResponse(404, "Not Found", "not found");
                return serveWebAsset(rel);
            }
            return textResponse(404, "Not Found", "not found");
        } catch (Throwable t) {
            DiagLog.e("server", "asset request failed", t);
            return textResponse(500, "Internal Server Error", "internal error");
        }
    }

    private WebResourceResponse serveWebAsset(String rel) throws IOException {
        byte[] data;
        try (InputStream in = appContext.getAssets().open("web/" + rel)) {
            data = readAll(in);
        }
        String mime = rel.endsWith(".html") ? "text/html" : rel.endsWith(".wasm") ? "application/wasm"
                : rel.endsWith(".js") ? "application/javascript" : "application/octet-stream";
        Map<String, String> headers = baseHeaders();
        headers.put("Content-Length", Integer.toString(data.length));
        headers.put("Cache-Control", "no-cache");
        headers.put("X-Content-Type-Options", "nosniff");
        headers.put("Referrer-Policy", "no-referrer");
        if (rel.endsWith(".html")) headers.put("Content-Security-Policy", CSP);
        return new WebResourceResponse(mime, rel.endsWith(".html") || rel.endsWith(".js") ? "utf-8" : null, 200, "OK", headers, new ByteArrayInputStream(data));
    }

    /**
     * Serves a model from cache or downloads it (single-flight per file, SHA-256 verified).
     * Only the caller that registered the DownloadHandle performs the network transfer; other
     * concurrent requests for the same file wait and then reuse the cached file.
     */
    private WebResourceResponse serveModel(String name) {
        final File dest = new File(modelsDir, name);
        final ModelMeta meta = manifest.get(name);
        if (meta == null) {
            DiagLog.e("model", "no manifest entry for " + name + "; refusing to download unverified model");
            return textResponse(500, "Internal Server Error", "missing manifest entry for " + name);
        }

        final DownloadHandle handle;
        synchronized (stateLock) {
            while (true) {
                if (importing) {
                    return textResponse(503, "Service Unavailable", t("正在导入离线模型，请稍后重试"));
                }
                if (clearing) {
                    return textResponse(503, "Service Unavailable", t("模型缓存正在清理，请稍后重试"));
                }
                if (dest.isFile() && dest.length() > 0) {
                    if (verifyCached(dest, name, meta)) {
                        WebResourceResponse cached = openCached(dest, name);
                        if (cached != null) return cached;
                    } else {
                        DiagLog.w("model", "cached file failed verification; deleting: " + name);
                        //noinspection ResultOfMethodCallIgnored
                        dest.delete();
                        //noinspection ResultOfMethodCallIgnored
                        new File(modelsDir, name + ".verified").delete();
                        verifiedInMemory.remove(name);
                    }
                    // fall through to re-download when the cached file is unreadable/unverified
                }
                DownloadHandle existing = activeDownloads.get(name);
                if (existing == null) {
                    handle = new DownloadHandle(name);
                    activeDownloads.put(name, handle);
                    break;
                }
                try {
                    stateLock.wait(300);
                } catch (InterruptedException e) {
                    Thread.currentThread().interrupt();
                    return textResponse(503, "Service Unavailable", t("等待下载时被中断，请重试"));
                }
            }
        }

        boolean streamingStarted = false;
        try {
            if (!hasUsableNetwork()) {
                notifyNetworkProblem(t("当前无网络连接，无法下载模型；请联网后重试"));
                return textResponse(503, "Service Unavailable", t("当前无网络连接，无法下载模型（") + name + t("）；请联网后重试"));
            }
            if (AppSettings.wifiOnly(appContext) && !isUnmeteredNetwork()) {
                DiagLog.w("model", "wifi-only is enabled and the active network is metered; refusing " + name);
                notifyNetworkProblem(t("已开启“仅 Wi‑Fi 下载”：当前是移动网络，已暂停下载模型"));
                return textResponse(503, "Service Unavailable", t("已开启“仅 Wi‑Fi 下载”：当前不是 Wi‑Fi/未计量网络，请连接 Wi‑Fi 或到“下载与缓存”关闭该限制后重试"));
            }
            // v1.6.0: check free space before opening a network download (resumable .part still needs the
            // remaining bytes, and verification/quota sidecars need a little headroom).
            try {
                // The cache directory may not exist yet on a fresh install; StatFs needs a real path,
                // otherwise the first-run precheck would be skipped.
                if (!modelsDir.exists()) modelsDir.mkdirs();
                long freeBytes = new StatFs(modelsDir.getAbsolutePath()).getAvailableBytes();
                long needBytes = meta.size + SPACE_MARGIN_BYTES;
                if (freeBytes < needBytes) {
                    String msg = String.format(Locale.US,
                            t("存储空间不足：下载 %s 需要约 %.1f MiB（含 16 MiB 安全余量），当前可用 %.1f MiB；请清理存储后重试"),
                            name, needBytes / 1048576.0, freeBytes / 1048576.0);
                    DiagLog.w("model", "insufficient storage for " + name + ": free=" + freeBytes + ", need=" + needBytes);
                    notifyNetworkProblem(t("存储空间不足，无法下载模型；请清理存储后重试"));
                    return textResponse(507, "Insufficient Storage", msg);
                }
            } catch (Throwable t) {
                DiagLog.w("model", "storage precheck skipped for " + name + ": " + t);
            }
            if (!modelsDir.isDirectory() && !modelsDir.mkdirs()) {
                DiagLog.e("model", "cannot create model cache dir " + modelsDir);
                return textResponse(500, "Internal Server Error", t("无法创建模型缓存目录"));
            }
            // v1.6.0: mirror this download in an ongoing notification and keep the process alive in background.
            DownloadService.ensureRunning(appContext);

            Exception last = null;
            outer:
            for (String base : MODEL_SOURCES) {
                if (handle.cancelled) break;
                String url = base + name;
                HttpURLConnection conn = null;
                // Retry transient failures (429 rate limit, 5xx, connect reset) with backoff before moving on.
                for (int attempt = 0; attempt < SOURCE_ATTEMPTS; attempt++) {
                if (handle.cancelled) break outer;
                try {
                    URL u = new URL(url);
                    conn = (HttpURLConnection) u.openConnection();
                    handle.conn = conn;
                    if (handle.cancelled) { conn.disconnect(); break; }
                    conn.setInstanceFollowRedirects(true);
                    conn.setConnectTimeout(8000);
                    conn.setReadTimeout(25000);
                    conn.setRequestMethod("GET");
                    conn.setRequestProperty("User-Agent", "TinyASR-Android/1.3.0");
                    conn.setRequestProperty("Accept", "*/*");
                    // The payload is itself a .gz file; ask for it verbatim so Content-Length is the file size.
                    conn.setRequestProperty("Accept-Encoding", "identity");

                    // Resume: continue an interrupted .part when the source still has the same entity (If-Range).
                    long resumeFrom = 0;
                    String partEtag = readPartEtag(name);
                    File partFile = new File(modelsDir, name + ".part");
                    if (partFile.isFile() && partFile.length() > 0 && partEtag != null) {
                        resumeFrom = partFile.length();
                        if (resumeFrom >= meta.size) {
                            // Full-size .part: just verify it instead of downloading again.
                            DiagLog.i("model", "reusing complete .part for " + name + " (" + resumeFrom + " bytes)");
                        }
                        conn.setRequestProperty("Range", "bytes=" + resumeFrom + "-");
                        conn.setRequestProperty("If-Range", partEtag);
                    }

                    int code = conn.getResponseCode();
                    long headerLen = conn.getContentLengthLong();
                    // One shared, unit-tested state machine decides what to do with this answer.
                    ResumePlanner.Decision decision = ResumePlanner.decide(
                            resumeFrom, partEtag != null, meta.size, code, headerLen);
                    if (ResumePlanner.isTransient(code) && attempt + 1 < SOURCE_ATTEMPTS) {
                        long waitMs = RETRY_BACKOFF_MS * (attempt + 1L);
                        DiagLog.w("model", "transient HTTP " + code + " for " + name + " from " + u.getHost()
                                + "; retrying in " + waitMs + " ms");
                        drainQuietly(conn);
                        conn.disconnect();
                        handle.conn = null;
                        try { Thread.sleep(waitMs); } catch (InterruptedException ie) {
                            Thread.currentThread().interrupt();
                            break outer;
                        }
                        continue;
                    }
                    boolean resumed = decision.action == ResumePlanner.Action.RESUME;
                    switch (decision.action) {
                        case VERIFY_EXISTING:
                            DiagLog.i("model", "reusing complete .part for " + name + " (" + resumeFrom + " bytes)");
                            conn.disconnect();
                            handle.conn = null;
                            // Reuse the finished .part: verify and promote it without touching the network.
                            if (promoteExistingPart(name, dest, meta)) {
                                WebResourceResponse reused = openCached(dest, name);
                                if (reused != null) {
                                    DlState st = stateFor(name);
                                    st.status = DlState.DONE;
                                    st.got = meta.size;
                                    st.total = meta.size;
                                    finishHandle(handle);
                                    return reused;
                                }
                            }
                            discardPart(name);
                            last = new IOException("complete .part failed verification");
                            continue;
                        case DISCARD_AND_RESTART:
                            DiagLog.w("model", "discarding .part for " + name + " (HTTP " + code + "); restarting from zero");
                            discardPart(name);
                            resumeFrom = 0;
                            last = new IOException("HTTP " + code + "; restarting");
                            conn.disconnect();
                            handle.conn = null;
                            continue;
                        case NEXT_SOURCE:
                            last = new IOException("HTTP " + code + " from " + u.getHost());
                            drainQuietly(conn);
                            conn.disconnect();
                            handle.conn = null;
                            DiagLog.w("model", "model source failed: " + url + " -> HTTP " + code);
                            continue;
                        case DOWNLOAD_FULL:
                            if (headerLen > 0 && headerLen != meta.size) {
                                last = new IOException("size mismatch from " + u.getHost() + ": " + headerLen + " != manifest " + meta.size);
                                conn.disconnect();
                                handle.conn = null;
                                DiagLog.w("model", "model source rejected: " + url + " -> " + last.getMessage());
                                continue;
                            }
                            resumeFrom = 0;
                            break;
                        case RESUME:
                            DiagLog.i("model", "resuming " + name + " from byte " + decision.resumeFrom);
                            break;
                        default:
                            last = new IOException("unexpected decision " + decision + " for HTTP " + code);
                            conn.disconnect();
                            handle.conn = null;
                            continue;
                    }
                    String etag = conn.getHeaderField("ETag");
                    InputStream upstream = conn.getInputStream();
                    DiagLog.i("model", "downloading " + name + " from " + u.getHost() + " (" + meta.size + " bytes, sha256 "
                            + meta.sha256.substring(0, 12) + "…" + (resumed ? ", resumed@" + resumeFrom : "") + ")");
                    WebResourceResponse response = startStreamingResponse(name, conn, upstream, meta.size, dest, meta,
                            handle, resumed ? resumeFrom : 0, resumed ? etag : null);
                    streamingStarted = true;
                    return response;
                } catch (Exception e) {
                    last = e;
                    if (handle.conn != null) {
                        try { handle.conn.disconnect(); } catch (Exception ignored) { }
                        handle.conn = null;
                    }
                    if (attempt + 1 < SOURCE_ATTEMPTS && !handle.cancelled) {
                        long waitMs = RETRY_BACKOFF_MS * (attempt + 1L);
                        DiagLog.w("model", "model source error: " + url + " -> " + e + "; retrying in " + waitMs + " ms");
                        try { Thread.sleep(waitMs); } catch (InterruptedException ie) { Thread.currentThread().interrupt(); break outer; }
                        continue;
                    }
                    DiagLog.w("model", "model source error: " + url + " -> " + e);
                }
                break; // this source succeeded or gave a non-retryable answer; do not retry it further
                }
            }

            if (handle.cancelled) {
                DiagLog.i("model", t("下载已取消：") + name);
                return textResponse(503, "Service Unavailable", "download cancelled: " + name);
            }
            String detail = last == null ? "network error" : String.valueOf(last.getMessage());
            DiagLog.e("model", "all sources failed for " + name + ": " + detail);
            notifyNetworkProblem(t("模型下载失败，请检查网络后重试"));
            return textResponse(502, "Bad Gateway", t("模型下载失败（") + name + t("）：") + detail);
        } finally {
            if (!streamingStarted) finishHandle(handle);
        }
    }

    private WebResourceResponse openCached(File dest, String name) {
        try {
            FileInputStream in = new FileInputStream(dest);
            DiagLog.i("model", "cache hit: " + name + " (" + dest.length() + " bytes)");
            DiagLog.event("phase", "model", "{\"phase\":\"model_cache_hit\",\"file\":\"" + name
                    + "\",\"bytes\":" + dest.length() + "}");
            Map<String, String> headers = baseHeaders();
            headers.put("Content-Type", "application/gzip");
            headers.put("Content-Length", Long.toString(dest.length()));
            headers.put("Cache-Control", "no-store");
            return new WebResourceResponse("application/gzip", null, 200, "OK", headers, in);
        } catch (IOException e) {
            DiagLog.w("model", "cached model unreadable, deleting and re-downloading: " + name + ": " + e);
            //noinspection ResultOfMethodCallIgnored
            dest.delete();
            return null;
        }
    }

    /**
     * Verifies a cached file against the manifest: size first, then a sidecar marker written after a
     * successful verified download, or a full SHA-256 pass (also heals caches created by older app
     * versions that predate the manifest). This keeps integrity guarantees for pre-existing caches too.
     */
    private boolean verifyCached(File dest, String name, ModelMeta meta) {
        if (dest.length() != meta.size) {
            DiagLog.w("model", "cached size mismatch for " + name + ": " + dest.length() + " != " + meta.size);
            return false;
        }
        if (verifiedInMemory.contains(name)) return true;
        File marker = new File(modelsDir, name + ".verified");
        if (marker.isFile()) {
            try (InputStream in = new FileInputStream(marker)) {
                String marked = new String(readAll(in), StandardCharsets.UTF_8).trim();
                if (marked.equalsIgnoreCase(meta.sha256)) {
                    verifiedInMemory.add(name);
                    return true;
                }
            } catch (Throwable ignored) { }
        }
        try (InputStream in = new FileInputStream(dest)) {
            MessageDigest md = MessageDigest.getInstance("SHA-256");
            byte[] buf = new byte[64 * 1024];
            int n;
            while ((n = in.read(buf)) != -1) md.update(buf, 0, n);
            String digest = toHex(md.digest());
            if (digest.equalsIgnoreCase(meta.sha256)) {
                writeVerifiedMarker(name, digest);
                DiagLog.i("model", "cached file verified by SHA-256: " + name);
                return true;
            }
            DiagLog.w("model", "cached SHA-256 mismatch for " + name + ": got " + digest + ", expected " + meta.sha256);
            return false;
        } catch (Throwable t) {
            DiagLog.w("model", "cannot verify cached file " + name + ": " + t);
            return false;
        }
    }

    private void writeVerifiedMarker(String name, String sha256) {
        verifiedInMemory.add(name);
        try (OutputStream out = new FileOutputStream(new File(modelsDir, name + ".verified"), false)) {
            out.write(sha256.getBytes(StandardCharsets.UTF_8));
        } catch (Throwable t) {
            DiagLog.w("model", "cannot write verification marker for " + name + ": " + t);
        }
    }

    /**
     * Streams the upstream response to the page while also writing it to a temporary file and
     * computing SHA-256. The cache file is only created (atomic rename) after size and digest match
     * the manifest. The page gets a Content-Length header so its own progress bar works.
     */
    private WebResourceResponse startStreamingResponse(String name, HttpURLConnection conn, InputStream upstream,
                                                       long total, File dest, ModelMeta meta, DownloadHandle handle,
                                                       long resumeFrom, String etag) throws IOException {
        final File part = new File(modelsDir, name + ".part");
        if (resumeFrom <= 0 && part.exists() && !part.delete()) DiagLog.w("model", "cannot remove stale part file " + part);
        if (etag != null) writePartEtag(name, etag);
        final DlState st = stateFor(name);
        st.status = DlState.RUNNING;
        st.total = meta.size;
        st.got = resumeFrom;
        st.error = "";
        try {
            st.host = conn.getURL().getHost();
        } catch (Throwable ignored) { }
        st.updatedAt = System.currentTimeMillis();

        final long startAt = Math.max(0, resumeFrom);
        final long streamStartedAt = SystemClock.elapsedRealtime();
        final PipedInputStream pin = new PipedInputStream(256 * 1024);
        final PipedOutputStream pout = new PipedOutputStream(pin);
        Thread worker = new Thread(() -> {
            boolean ok = false;
            try (InputStream in = upstream;
                 OutputStream fs = new BufferedOutputStream(new FileOutputStream(part, startAt > 0), 128 * 1024)) {
                MessageDigest md = MessageDigest.getInstance("SHA-256");
                if (startAt > 0) {
                    // Hash what the previous attempt already wrote so the final digest covers the whole file.
                    try (InputStream prev = new FileInputStream(part)) {
                        byte[] pbuf = new byte[64 * 1024];
                        long remaining = startAt;
                        int pn;
                        while (remaining > 0 && (pn = prev.read(pbuf, 0, (int) Math.min(pbuf.length, remaining))) != -1) {
                            md.update(pbuf, 0, pn);
                            remaining -= pn;
                        }
                    }
                }
                byte[] buf = new byte[64 * 1024];
                long got = startAt;
                long nextLog = Math.max(1, meta.size / 4);
                int lastPct = (int) Math.min(100, got * 100 / meta.size);
                int n;
                while ((n = in.read(buf)) != -1) {
                    if (handle.cancelled) throw new IOException("download cancelled by user");
                    if (n == 0) continue;
                    if (handle.paused) {
                        st.status = DlState.PAUSED;
                        st.updatedAt = System.currentTimeMillis();
                        synchronized (handle.pauseLock) {
                            while (handle.paused && !handle.cancelled) {
                                try {
                                    handle.pauseLock.wait(500);
                                } catch (InterruptedException ie) {
                                    Thread.currentThread().interrupt();
                                    throw new IOException("download interrupted");
                                }
                            }
                        }
                        if (handle.cancelled) throw new IOException("download cancelled by user");
                        st.status = DlState.RUNNING;
                        st.updatedAt = System.currentTimeMillis();
                    }
                    fs.write(buf, 0, n);
                    md.update(buf, 0, n);
                    try {
                        pout.write(buf, 0, n);
                    } catch (IOException clientClosed) {
                        throw new IOException("client closed the download", clientClosed);
                    }
                    got += n;
                    st.got = got;
                    st.updatedAt = System.currentTimeMillis();
                    if (got > meta.size) throw new IOException("download exceeds manifest size");
                    if (got >= nextLog) {
                        int pct = (int) Math.min(100, got * 100 / meta.size);
                        if (pct > lastPct) {
                            lastPct = pct;
                            DiagLog.i("model", "download progress: " + name + " " + pct + "% (" + got + "/" + meta.size + ")");
                        }
                        nextLog += Math.max(1, meta.size / 4);
                    }
                }
                fs.flush();
                if (got != meta.size) {
                    throw new IOException("incomplete download " + got + " != " + meta.size);
                }
                String digest = toHex(md.digest());
                if (!digest.equalsIgnoreCase(meta.sha256)) {
                    throw new IOException("SHA-256 mismatch for " + name + ": got " + digest + ", expected " + meta.sha256);
                }
                fs.close();
                if (dest.exists() && !dest.delete()) DiagLog.w("model", "cannot replace existing cache file " + dest);
                if (!part.renameTo(dest)) throw new IOException("cannot store downloaded model");
                writeVerifiedMarker(name, digest);
                clearPartEtag(name);
                ok = true;
                st.status = DlState.DONE;
                st.got = meta.size;
                st.updatedAt = System.currentTimeMillis();
                long durationMs = Math.max(0, SystemClock.elapsedRealtime() - streamStartedAt);
                DiagLog.i("model", "model cached and verified: " + name + " (" + got + " bytes, sha256 " + digest.substring(0, 12) + "…)");
                DiagLog.event("phase", "model", "{\"phase\":\"model_download\",\"file\":\"" + name
                        + "\",\"bytes\":" + got + ",\"durationMs\":" + durationMs
                        + ",\"resumedFrom\":" + startAt + "}");
                try { pout.close(); } catch (IOException ignored) { }
                enforceQuota(name);
            } catch (Exception e) {
                boolean cancelled = handle.cancelled || String.valueOf(e.getMessage()).contains("cancelled");
                st.status = cancelled ? DlState.CANCELLED : DlState.FAILED;
                st.error = String.valueOf(e.getMessage());
                st.updatedAt = System.currentTimeMillis();
                DiagLog.w("model", "download failed for " + name + ": " + e.getMessage()
                        + (st.status == DlState.CANCELLED ? " (cancelled; .part kept for resume)" : ""));
                // Android's PipedOutputStream has no closeWithError(); closing early makes the page see a
                // truncated body (Content-Length was sent), so fetch() rejects and the page reports the failure.
                try { pout.close(); } catch (Exception ignored) { }
            } finally {
                // Keep an interrupted .part (that is what makes resume possible); drop it only for bad digests.
                if (!ok && part.exists()) {
                    boolean digestProblem = st.error != null && st.error.contains("SHA-256");
                    if (digestProblem) discardPart(name);
                }
                if (!ok) dest.delete(); // never leave an unverified/partial file under the final name
                try { conn.disconnect(); } catch (Exception ignored) { }
                handle.conn = null;
                finishHandle(handle);
            }
        }, "tinyasr-download-" + name);
        worker.setDaemon(true);
        worker.start();

        Map<String, String> headers = baseHeaders();
        headers.put("Content-Type", "application/gzip");
        headers.put("Cache-Control", "no-store");
        headers.put("Content-Length", Long.toString(meta.size));
        return new WebResourceResponse("application/gzip", null, 200, "OK", headers, pin);
    }

    /** Verifies a fully downloaded .part and promotes it to the final cache file. */
    private boolean promoteExistingPart(String name, File dest, ModelMeta meta) {
        File part = new File(modelsDir, name + ".part");
        if (!part.isFile() || part.length() != meta.size) return false;
        try (InputStream in = new FileInputStream(part)) {
            MessageDigest md = MessageDigest.getInstance("SHA-256");
            byte[] buf = new byte[64 * 1024];
            int n;
            while ((n = in.read(buf)) != -1) md.update(buf, 0, n);
            String digest = toHex(md.digest());
            if (!digest.equalsIgnoreCase(meta.sha256)) {
                DiagLog.w("model", "existing .part failed SHA-256 for " + name);
                return false;
            }
            if (dest.exists()) dest.delete();
            if (!part.renameTo(dest)) throw new IOException("cannot promote .part");
            writeVerifiedMarker(name, digest);
            clearPartEtag(name);
            DiagLog.i("model", "promoted verified .part for " + name + " (" + meta.size + " bytes)");
            enforceQuota(name);
            return true;
        } catch (Throwable e) {
            DiagLog.w("model", "cannot promote .part for " + name + ": " + e);
            return false;
        }
    }

    // ------------------------------------------------------------------ download state / resume helpers

    DlState stateFor(String name) {
        return states.computeIfAbsent(name, DlState::new);
    }

    /** Snapshot of all known download states (for the in-app download manager UI). */
    java.util.List<DlState> downloadStates() {
        java.util.List<DlState> out = new java.util.ArrayList<>();
        for (String name : allowedModels) {
            DlState st = states.get(name);
            if (st != null && st.status != DlState.IDLE) out.add(st);
        }
        Collections.sort(out, (a, b) -> a.name.compareTo(b.name));
        return out;
    }

    /** Cancels one in-flight download; the partial file is kept for a later resume. */
    boolean cancelDownload(String name) {
        DownloadHandle h;
        synchronized (stateLock) {
            h = activeDownloads.get(name);
        }
        if (h == null) return false;
        h.cancel();
        DiagLog.i("model", "download cancelled by user: " + name);
        DlState st = stateFor(name);
        st.status = DlState.CANCELLED;
        st.updatedAt = System.currentTimeMillis();
        return true;
    }

    boolean isDownloading(String name) {
        synchronized (stateLock) {
            return activeDownloads.containsKey(name);
        }
    }

    /** True while a download is in flight and paused by the user (v1.6.0). */
    boolean isPaused(String name) {
        synchronized (stateLock) {
            DownloadHandle h = activeDownloads.get(name);
            return h != null && h.paused;
        }
    }

    /** Pauses one in-flight download without releasing the upstream connection or the .part file. */
    boolean pauseDownload(String name) {
        DownloadHandle h;
        synchronized (stateLock) { h = activeDownloads.get(name); }
        if (h == null || h.cancelled) return false;
        h.setPaused(true);
        DlState st = stateFor(name);
        st.status = DlState.PAUSED;
        st.updatedAt = System.currentTimeMillis();
        DiagLog.i("model", "download paused by user: " + name);
        return true;
    }

    /** Continues a paused download on the same connection (v1.6.0). */
    boolean resumeDownload(String name) {
        DownloadHandle h;
        synchronized (stateLock) { h = activeDownloads.get(name); }
        if (h == null || h.cancelled || !h.paused) return false;
        h.setPaused(false);
        DlState st = stateFor(name);
        st.status = DlState.RUNNING;
        st.updatedAt = System.currentTimeMillis();
        DiagLog.i("model", "download resumed by user: " + name);
        return true;
    }

    /** True while at least one download is active (running or paused). */
    boolean hasActiveDownloads() {
        synchronized (stateLock) {
            return !activeDownloads.isEmpty();
        }
    }

    /**
     * v1.8.1: true when the cached file has a matching manifest verification marker. This is a
     * cheap marker check for the cache list; full SHA-256 verification still happens when the file
     * is actually served or reused.
     */
    boolean isCachedVerified(String name) {
        if (name == null || !allowedModels.contains(name)) return false;
        ModelMeta meta = manifest.get(name);
        File dest = new File(modelsDir, name);
        File marker = new File(modelsDir, name + ".verified");
        if (meta == null || !dest.isFile() || !marker.isFile()) return false;
        try (InputStream in = new FileInputStream(marker)) {
            return new String(readAll(in), StandardCharsets.UTF_8).trim().equalsIgnoreCase(meta.sha256);
        } catch (Throwable t) {
            return false;
        }
    }

    /**
     * v1.8.1: retries a failed/cancelled download from the in-app manager without a page request.
     * It reuses the exact same verified download pipeline (single-flight, Range resume, SHA-256 and
     * quota checks) by starting a background consumer for an internal model response.
     */
    boolean retryDownload(String name) {
        if (name == null || !allowedModels.contains(name)) return false;
        synchronized (stateLock) {
            if (importing || clearing || activeDownloads.containsKey(name)) return false;
        }
        DlState st = stateFor(name);
        st.status = DlState.RUNNING;
        st.error = "";
        st.updatedAt = System.currentTimeMillis();
        Thread worker = new Thread(() -> {
            try {
                WebResourceResponse response = serveModel(name);
                if (response == null) throw new IOException("no response");
                int code = response.getStatusCode();
                InputStream in = response.getData();
                if (code >= 400) {
                    String body = "";
                    if (in != null) {
                        try { body = new String(readAll(in), StandardCharsets.UTF_8).trim(); } catch (Throwable ignored) { }
                        try { in.close(); } catch (Throwable ignored) { }
                    }
                    DlState failed = stateFor(name);
                    if (failed.status != DlState.CANCELLED) {
                        failed.status = DlState.FAILED;
                        failed.error = body.isEmpty() ? "HTTP " + code : body;
                        failed.updatedAt = System.currentTimeMillis();
                    }
                    return;
                }
                if (in == null) return;
                byte[] buf = new byte[16 * 1024];
                while (in.read(buf) != -1) { /* drain the internal stream; the server worker writes the cache */ }
                try { in.close(); } catch (Throwable ignored) { }
                DlState done = stateFor(name);
                ModelMeta meta = manifest.get(name);
                if (meta != null && done.status != DlState.CANCELLED
                        && new File(modelsDir, name).isFile()) {
                    // Cache hits return a file stream without starting the background download worker.
                    done.status = DlState.DONE;
                    done.got = meta.size;
                    done.total = meta.size;
                    done.error = "";
                    done.updatedAt = System.currentTimeMillis();
                }
            } catch (Throwable e) {
                DlState failed = stateFor(name);
                if (failed.status != DlState.CANCELLED && failed.status != DlState.DONE) {
                    failed.status = DlState.FAILED;
                    if (failed.error == null || failed.error.isEmpty()) failed.error = String.valueOf(e.getMessage());
                    failed.updatedAt = System.currentTimeMillis();
                }
                DiagLog.w("model", "retry worker failed for " + name + ": " + e);
            }
        }, "tinyasr-retry-" + name);
        worker.setDaemon(true);
        worker.start();
        DiagLog.i("model", "download retry requested: " + name);
        return true;
    }

    private File partEtagFile(String name) {
        return new File(modelsDir, name + ".part.etag");
    }

    private String readPartEtag(String name) {
        File f = partEtagFile(name);
        if (!f.isFile()) return null;
        try (InputStream in = new FileInputStream(f)) {
            String v = new String(readAll(in), StandardCharsets.UTF_8).trim();
            return v.isEmpty() ? null : v;
        } catch (Throwable t) {
            return null;
        }
    }

    private void writePartEtag(String name, String etag) {
        try (OutputStream out = new FileOutputStream(partEtagFile(name), false)) {
            out.write(etag.getBytes(StandardCharsets.UTF_8));
        } catch (Throwable t) {
            DiagLog.w("model", "cannot store etag for " + name + ": " + t);
        }
    }

    private void clearPartEtag(String name) {
        //noinspection ResultOfMethodCallIgnored
        partEtagFile(name).delete();
    }

    private void discardPart(String name) {
        //noinspection ResultOfMethodCallIgnored
        new File(modelsDir, name + ".part").delete();
        clearPartEtag(name);
    }

    /** Deletes one cached model (and its sidecars). Returns bytes freed. */
    long deleteCached(String name) {
        if (!allowedModels.contains(name)) return 0;
        synchronized (stateLock) {
            if (importing) {
                DiagLog.w("model", "refusing to delete " + name + " while an offline import is active");
                return 0;
            }
        }
        if (isDownloading(name)) {
            DiagLog.w("model", "refusing to delete " + name + " while it is downloading");
            return 0;
        }
        long freed = 0;
        for (String suffix : new String[]{"", ".verified", ".part", ".part.etag"}) {
            File f = new File(modelsDir, name + suffix);
            if (f.isFile()) {
                long len = f.length();
                if (f.delete()) freed += len;
            }
        }
        verifiedInMemory.remove(name);
        states.remove(name);
        if (freed > 0) DiagLog.i("model", "deleted cached file " + name + " (" + freed + " bytes)");
        return freed;
    }

    /**
     * Keeps the cache within the configured quota (Settings.cacheQuotaMb, 0 = unlimited) by evicting the
     * least-recently-used files, never the one that was just written or any file being downloaded.
     */
    private void enforceQuota(String keep) {
        int quotaMb = AppSettings.cacheQuotaMb(appContext);
        if (quotaMb <= 0) return;
        java.util.List<File> files = cachedFiles();
        java.util.List<QuotaPlanner.Entry> entries = new java.util.ArrayList<>();
        for (File f : files) {
            String n = f.getName();
            entries.add(new QuotaPlanner.Entry(n, f.length(), f.lastModified(), REQUIRED.contains(n), isDownloading(n)));
        }
        java.util.List<String> victims = QuotaPlanner.selectVictims(entries, quotaMb * 1024L * 1024L, keep);
        if (victims.isEmpty()) return;
        long freed = 0;
        for (String n : victims) freed += deleteCached(n);
        DiagLog.i("model", "cache quota " + quotaMb + " MiB exceeded; evicted LRU: " + victims
                + " (freed " + freed + " bytes; required components are never evicted)");
    }

    private boolean isUnmeteredNetwork() {
        try {
            ConnectivityManager cm = (ConnectivityManager) appContext.getSystemService(Context.CONNECTIVITY_SERVICE);
            if (cm == null) return true;
            Network n = cm.getActiveNetwork();
            if (n == null) return false;
            NetworkCapabilities caps = cm.getNetworkCapabilities(n);
            return caps != null && (caps.hasTransport(NetworkCapabilities.TRANSPORT_WIFI)
                    || caps.hasTransport(NetworkCapabilities.TRANSPORT_ETHERNET));
        } catch (Throwable t) {
            return true;
        }
    }

    private void finishHandle(DownloadHandle handle) {
        synchronized (stateLock) {
            DownloadHandle cur = activeDownloads.get(handle.name);
            if (cur == handle) activeDownloads.remove(handle.name);
            stateLock.notifyAll();
        }
    }

    private static boolean isTransientHttp(int code) {
        return code == 429 || code == 408 || code == 500 || code == 502 || code == 503 || code == 504;
    }

    private static String toHex(byte[] bytes) {
        StringBuilder sb = new StringBuilder(bytes.length * 2);
        for (byte b : bytes) sb.append(String.format(Locale.US, "%02x", b & 0xff));
        return sb.toString();
    }

    private boolean hasUsableNetwork() {
        try {
            ConnectivityManager cm = (ConnectivityManager) appContext.getSystemService(Context.CONNECTIVITY_SERVICE);
            if (cm == null) return true;
            Network n = cm.getActiveNetwork();
            if (n == null) return false;
            NetworkCapabilities caps = cm.getNetworkCapabilities(n);
            if (caps == null
                    || !caps.hasCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET)
                    || !caps.hasCapability(NetworkCapabilities.NET_CAPABILITY_VALIDATED)) {
                return false;
            }
            // NET_CAPABILITY_NOT_SUSPENDED exists only on API 28+; on Android 8.0/8.1 the
            // constant check would always be false and wrongly block every download.
            if (Build.VERSION.SDK_INT >= 28) {
                return caps.hasCapability(NetworkCapabilities.NET_CAPABILITY_NOT_SUSPENDED);
            }
            return true;
        } catch (Exception e) {
            return true;
        }
    }

    /** Files currently in the model cache (name + bytes), sorted by name. */
    java.util.List<File> cachedFiles() {
        java.util.List<File> out = new java.util.ArrayList<>();
        File[] files = modelsDir.listFiles();
        if (files != null) {
            for (File f : files) {
                if (f.isFile() && allowedModels.contains(f.getName())) out.add(f);
            }
        }
        Collections.sort(out, (a, b) -> a.getName().compareTo(b.getName()));
        return out;
    }

    /** Total bytes used by cached model/component files (excluding .verified/.part sidecars). */
    long totalCachedBytes() {
        long total = 0;
        for (File f : cachedFiles()) total += f.length();
        return total;
    }

    /**
     * Cancels in-flight downloads, waits (bounded) for them to stop, then deletes all cached model files and
     * stale .part files. New model requests fail fast with 503 while clearing. Returns bytes freed.
     */
    long clearCache() {
        final long waitDeadline = SystemClock.uptimeMillis() + 6000;
        synchronized (stateLock) {
            if (importing) {
                DiagLog.w("model", "refusing to clear cache while an offline import is active");
                return 0;
            }
            clearing = true;
            for (DownloadHandle h : new java.util.ArrayList<>(activeDownloads.values())) {
                h.cancel();
            }
            while (!activeDownloads.isEmpty() && SystemClock.uptimeMillis() < waitDeadline) {
                try {
                    stateLock.wait(100);
                } catch (InterruptedException e) {
                    Thread.currentThread().interrupt();
                    break;
                }
            }
        }
        long freed = 0;
        try {
            // New downloads cannot start while clearing == true, so no new .part files can appear here.
            File[] files = modelsDir.listFiles();
            if (files != null) {
                for (File f : files) {
                    if (!f.isFile()) continue;
                    boolean inUse = false;
                    synchronized (stateLock) {
                        for (DownloadHandle h : activeDownloads.values()) {
                            if (f.getName().equals(h.name + ".part") || f.getName().equals(h.name)) inUse = true;
                        }
                        if (inUse) continue;
                    }
                    long len = f.length();
                    if (f.delete()) freed += len;
                }
            }
            if (activeDownloads.isEmpty()) {
                DiagLog.i("model", "cache cleared; freedBytes=" + freed);
            } else {
                DiagLog.w("model", "cache clear finished with still-active downloads; freedBytes=" + freed
                        + ", active=" + activeDownloads.keySet());
            }
        } finally {
            synchronized (stateLock) {
                verifiedInMemory.clear();
                clearing = false;
                stateLock.notifyAll();
            }
        }
        return freed;
    }

    private void notifyNetworkProblem(String message) {
        long now = System.currentTimeMillis();
        long prev = lastErrorToast.get();
        if (now - prev < 4000) return;
        if (!lastErrorToast.compareAndSet(prev, now)) return;
        new Handler(Looper.getMainLooper()).post(() ->
                Toast.makeText(appContext, message, Toast.LENGTH_LONG).show());
    }

    private static Map<String, String> baseHeaders() {
        Map<String, String> headers = new HashMap<>();
        headers.put("Access-Control-Allow-Origin", "*");
        headers.put("Cross-Origin-Resource-Policy", "same-origin");
        return headers;
    }

    private static WebResourceResponse textResponse(int status, String reason, String body) {
        byte[] bytes = body.getBytes(StandardCharsets.UTF_8);
        Map<String, String> headers = baseHeaders();
        headers.put("Content-Type", "text/plain; charset=utf-8");
        headers.put("Content-Length", Integer.toString(bytes.length));
        headers.put("Cache-Control", "no-store");
        return new WebResourceResponse("text/plain", "utf-8", status, reason, headers, new ByteArrayInputStream(bytes));
    }

    private static byte[] readAll(InputStream in) throws IOException {
        ByteArrayOutputStream out = new ByteArrayOutputStream(1024 * 1024);
        byte[] buf = new byte[64 * 1024];
        int n;
        while ((n = in.read(buf)) != -1) out.write(buf, 0, n);
        return out.toByteArray();
    }

    private static void drainQuietly(HttpURLConnection conn) {
        try (InputStream err = conn.getErrorStream()) {
            if (err != null) {
                byte[] buf = new byte[4096];
                while (err.read(buf) != -1) { /* discard */ }
            }
        } catch (Exception ignored) { }
    }
}
