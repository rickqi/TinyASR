// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 TinyASR Android contributors
package com.tinyasr.mobile;

import static com.tinyasr.mobile.UiText.t;

import android.Manifest;
import android.annotation.SuppressLint;
import android.app.Activity;
import android.app.ActivityManager;
import android.app.AlertDialog;
import android.content.ActivityNotFoundException;
import android.content.BroadcastReceiver;
import android.content.ClipData;
import android.content.ClipDescription;
import android.content.ClipboardManager;
import android.content.ComponentCallbacks2;
import android.content.ContentValues;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.content.res.Configuration;
import android.graphics.Color;
import android.graphics.Insets;
import android.graphics.Rect;
import android.graphics.Typeface;
import android.media.AudioAttributes;
import android.media.AudioFocusRequest;
import android.media.AudioManager;
import android.media.MediaPlayer;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.os.Handler;
import android.os.Looper;
import android.os.PersistableBundle;
import android.os.SystemClock;
import android.provider.MediaStore;
import android.provider.OpenableColumns;
import android.provider.Settings;
import android.text.Editable;
import android.text.InputFilter;
import android.text.InputType;
import android.text.SpannableString;
import android.text.Spanned;
import android.text.TextWatcher;
import android.text.method.ScrollingMovementMethod;
import android.text.style.BackgroundColorSpan;
import android.text.style.ForegroundColorSpan;
import android.text.style.StyleSpan;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.view.WindowManager;
import android.view.inputmethod.EditorInfo;
import android.webkit.ConsoleMessage;
import android.webkit.JavascriptInterface;
import android.webkit.MimeTypeMap;
import android.webkit.PermissionRequest;
import android.webkit.RenderProcessGoneDetail;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.BaseAdapter;
import android.widget.CheckBox;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.HorizontalScrollView;
import android.widget.ImageButton;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ListView;
import android.widget.ProgressBar;
import android.widget.ScrollView;
import android.widget.SeekBar;
import android.widget.TextView;
import android.widget.Toast;

import org.json.JSONArray;
import org.json.JSONObject;
import org.json.JSONTokener;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.IOException;
import java.lang.reflect.Method;
import java.net.URLDecoder;
import java.nio.charset.StandardCharsets;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Date;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import java.util.zip.ZipEntry;
import java.util.zip.ZipOutputStream;

/**
 * TinyASR Android shell.
 *
 * The speech engine and UI are the official TinyASR WebAssembly web demo, loaded from the
 * bundled assets into a secure virtual https origin. Models are NOT bundled: the web page
 * decides which language pack / helper it needs (auto language detection uses tinylid) and
 * requests it; WebAssetServer streams the download from the official distribution, shows
 * progress in the page, and caches it in the app's private storage for offline reuse.
 *
 * v1.1.0: adds diagnostics (DiagLog + "诊断" dialog) and a native AudioRecord microphone
 * fallback for WebViews whose getUserMedia() cannot start an audio source (e.g. HarmonyOS /
 * 卓易通 reports "Could not start audio source").
 */
public class MainActivity extends Activity {
    private static final int REQ_AUDIO = 1001;
    private static final int REQ_FILE = 1002;
    private static final int REQ_NOTIFICATION = 1003;
    private static final int REQ_IMPORT_MODELS = 1004;
    private static final long CAPABILITY_PROBE_TIMEOUT_MS = 3000L;

    private WebView webView;
    private ProgressBar loadingBar;
    private TextView subtitle;
    private WebAssetServer assetServer;
    private boolean downloadNotifPrompted = false;
    // v1.6.0: first-run / preparation failure dialog state (dedupe repeated page status messages).
    private AlertDialog prepFailureDialog;
    private AlertDialog adaptiveGuideDialog;
    private String lastPrepFailureKey = "";
    private long lastPrepFailureAt = 0L;
    // v1.6.9: offline model import + WebView capability preflight state.
    private AlertDialog offlineImportDialog;
    private volatile OfflineModelImporter offlineImporter;
    private AlertDialog capabilityDialog;
    private boolean preflightInProgress = false;
    private boolean preflightPassed = false;
    private int preflightGeneration = 0;
    private Runnable preflightTimeout;
    private NativeMic nativeMic;
    private final Handler mainHandler = new Handler(Looper.getMainLooper());
    private final ExecutorService ioExecutor = Executors.newSingleThreadExecutor();
    private RecordingStore recordings;   // v1.4.0 recording library
    private volatile boolean savingRecording = false;

    // v1.4.2: built-in recording player (MediaPlayer + clickable timeline rows)
    private AlertDialog playerDialog;
    private MediaPlayer player;
    private boolean playerPlaying = false;
    private boolean playerTracking = false;
    private int playerDurationMs = 0;
    // v1.5.0: re-transcription of a saved WAV through the bundled page (reuses /shared/import).
    private boolean retranscribing = false;
    private AlertDialog retranscriptionProgress;
    private static final long RETRANSCRIBE_TIMEOUT_MS = 180_000L;
    private int playerActiveRow = -1;
    private TextView playerPosition;
    private Button playerToggle;
    private SeekBar playerSeek;
    private ScrollView playerScroll;
    private final ArrayList<TextView> playerRows = new ArrayList<>();
    private final java.util.List<SubtitleFormatter.Segment> playerSegments = new ArrayList<>();
    /** True while the bundled local page is the trusted document (set when START_URL is served). */
    private volatile boolean trustedPage = false;
    /** v1.6.4: only the first page-ready report of this process becomes a startup phase event. */
    private boolean pageReadyEventLogged = false;
    private volatile boolean recordingActive = false;
    private boolean stoppedInBackground = false;

    // Audio focus / headset-unplug handling while recording.
    private AudioManager audioManager;
    private AudioFocusRequest audioFocusRequest;
    private boolean hasAudioFocus = false;
    private boolean noisyReceiverRegistered = false;

    // Shared audio/video import (ACTION_SEND from other apps).
    private static final long MAX_SHARE_BYTES = 300L * 1024L * 1024L;
    private volatile boolean pageFinished = false;
    private volatile boolean sharedReady = false;
    private volatile String sharedName = "shared_audio";
    private volatile String sharedMime = "application/octet-stream";

    // v1.2.1: background behavior while recording.
    /** "stop" (default) = stop recording when the app leaves the foreground; "continue" = keep recording via a foreground service. */
    private String bgPolicy = AppSettings.BG_STOP;
    private boolean pausedByUserLeaving = false;

    private final BroadcastReceiver noisyReceiver = new BroadcastReceiver() {
        @Override
        public void onReceive(Context context, Intent intent) {
            if (intent != null && AudioManager.ACTION_AUDIO_BECOMING_NOISY.equals(intent.getAction())) {
                DiagLog.i("mic", "ACTION_AUDIO_BECOMING_NOISY (headset unplugged / audio route changed)");
                if (recordingActive || (nativeMic != null && nativeMic.isRunning())) {
                    stopActiveRecording(t("耳机已断开，已停止录音。"));
                }
            }
        }
    };

    // ------------------------------------------------------------------ audio focus

    private final AudioManager.OnAudioFocusChangeListener focusListener = change -> {
        DiagLog.i("mic", "audio focus change: " + change);
        if (change == AudioManager.AUDIOFOCUS_LOSS
                || change == AudioManager.AUDIOFOCUS_LOSS_TRANSIENT
                || change == AudioManager.AUDIOFOCUS_LOSS_TRANSIENT_CAN_DUCK) {
            hasAudioFocus = false;
            if (recordingActive || (nativeMic != null && nativeMic.isRunning())) {
                stopActiveRecording(t("其他应用正在使用音频，已停止录音。"));
            }
        }
    };

    /** Requests transient-exclusive focus for recording; returns true when granted (or when unavailable). */
    private boolean requestAudioFocus() {
        try {
            if (audioManager == null) {
                audioManager = (AudioManager) getSystemService(Context.AUDIO_SERVICE);
            }
            if (audioManager == null) return true;
            if (hasAudioFocus) return true;
            int result;
            if (audioFocusRequest == null) {
                AudioAttributes attrs = new AudioAttributes.Builder()
                        .setUsage(AudioAttributes.USAGE_VOICE_COMMUNICATION)
                        .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                        .build();
                audioFocusRequest = new AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN_TRANSIENT_EXCLUSIVE)
                        .setAudioAttributes(attrs)
                        .setOnAudioFocusChangeListener(focusListener)
                        .setWillPauseWhenDucked(true)
                        .build();
            }
            result = audioManager.requestAudioFocus(audioFocusRequest);
            hasAudioFocus = result == AudioManager.AUDIOFOCUS_REQUEST_GRANTED;
            DiagLog.i("mic", "audio focus requested: " + (hasAudioFocus ? "granted" : "denied/not granted"));
            return true; // never block recording on focus: some containers deny focus outright
        } catch (Throwable t) {
            DiagLog.w("mic", "audio focus request failed: " + t);
            return true;
        }
    }

    private void abandonAudioFocus() {
        hasAudioFocus = false;
        try {
            if (audioManager == null) return;
            if (audioFocusRequest != null) audioManager.abandonAudioFocusRequest(audioFocusRequest);
        } catch (Throwable t) {
            DiagLog.w("mic", "abandon audio focus failed: " + t);
        }
    }

    private void registerNoisyReceiver() {
        if (noisyReceiverRegistered) return;
        try {
            registerReceiver(noisyReceiver, new IntentFilter(AudioManager.ACTION_AUDIO_BECOMING_NOISY));
            noisyReceiverRegistered = true;
        } catch (Throwable t) {
            DiagLog.w("mic", "register noisy receiver failed: " + t);
        }
    }

    private void unregisterNoisyReceiver() {
        if (!noisyReceiverRegistered) return;
        try {
            unregisterReceiver(noisyReceiver);
        } catch (Throwable ignored) {
        }
        noisyReceiverRegistered = false;
    }

    private ValueCallback<Uri[]> pendingFileCallback;
    private PermissionRequest pendingAudioRequest;
    private long micGuidanceShownAt = 0L;
    private static final long MIC_GUIDANCE_SUPPRESS_MS = 5000L;

    private interface TextCallback {
        void onText(String text);
    }

    @Override
    protected void attachBaseContext(Context base) {
        Context wrapped = UiLocale.wrap(base);
        // v1.8.26: an explicit light/dark appearance overrides the system night mode for this Activity
        // (the page's prefers-color-scheme and the native values-night resources both follow it).
        String theme = AppSettings.themeMode(base);
        if (!AppSettings.THEME_AUTO.equals(theme)) {
            try {
                Configuration c = new Configuration(wrapped.getResources().getConfiguration());
                int night = AppSettings.THEME_DARK.equals(theme)
                        ? Configuration.UI_MODE_NIGHT_YES : Configuration.UI_MODE_NIGHT_NO;
                c.uiMode = (c.uiMode & ~Configuration.UI_MODE_NIGHT_MASK) | night;
                wrapped = wrapped.createConfigurationContext(c);
            } catch (Throwable ignored) {
            }
        }
        super.attachBaseContext(wrapped);
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        DiagLog.init(getApplicationContext());
        installCrashHandler();
        applySecureScreenFlag();
        try {
            setContentView(R.layout.activity_main);
        } catch (RuntimeException e) {
            if (!isWebViewInflationFailure(e)) throw e;
            // Missing/disabled WebView providers make the XML WebView constructor throw
            // before the capability preflight can run. Show the same native guidance
            // dialog instead of crashing during layout inflation.
            DiagLog.e("webview", "cannot inflate WebView layout; showing compatibility dialog", e);
            showCapabilityDialog(WebViewCapabilityPolicy.evaluate(
                    WebViewCapabilityPolicy.NATIVE_PROVIDER_MISSING, null));
            return;
        }
        setupSystemBars();

        webView = findViewById(R.id.webview);
        loadingBar = findViewById(R.id.loading);
        subtitle = findViewById(R.id.subtitle);
        Button btnEdit = findViewById(R.id.btn_edit);
        Button btnModels = findViewById(R.id.btn_models);
        Button btnTimeline = findViewById(R.id.btn_timeline);
        Button btnLogs = findViewById(R.id.btn_logs);
        // v1.6.3: keep labels readable and touch targets >= 48dp at large font scales without truncation.
        setupButtonText(btnEdit, R.dimen.type_button_min, R.dimen.type_button_max, 2);
        setupButtonText(btnTimeline, R.dimen.type_button_min, R.dimen.type_button_max, 2);
        setupButtonText(btnModels, R.dimen.type_button_min, R.dimen.type_button_max, 2);
        setupButtonText(btnLogs, R.dimen.type_button_compact_min, R.dimen.type_button_compact_max, 1);
        assetServer = new WebAssetServer(this);
        recordings = new RecordingStore(this);

        // Native microphone fallback: chunks are delivered to the page's existing recognition pipeline.
        nativeMic = new NativeMic(this, new NativeMic.Sink() {
            @Override
            public void chunk(final String b64) {
                mainHandler.post(() -> {
                    WebView w = webView;
                    if (w != null) {
                        w.evaluateJavascript("window.__tinyasrOnNativeMicChunk && window.__tinyasrOnNativeMicChunk('" + b64 + "')", null);
                    }
                });
            }

            @Override
            public void error(final String message) {
                DiagLog.e("mic", "native mic reported error: " + message);
                mainHandler.post(() -> {
                    WebView w = webView;
                    if (w != null) {
                        String quoted = JSONObject.quote(t("原生录音中断：") + message);
                        w.evaluateJavascript("window.__tinyasrOnNativeMicError && window.__tinyasrOnNativeMicError(" + quoted + ")", null);
                    }
                });
            }
        });

        configureWebView();
        logEnvironmentInfo();

        btnEdit.setOnClickListener(v -> openTextDialog());
        btnModels.setOnClickListener(v -> showDownloadManagerDialog());
        btnTimeline.setOnClickListener(v -> showTimelineMenu());
        btnLogs.setOnClickListener(v -> showMenuDialog());

        loadSettings();
        DiagLog.i("app", "MainActivity.onCreate done; starting WebView capability preflight");
        startCapabilityPreflight();
        handleShareIntent(getIntent());
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        handleShareIntent(intent);
    }

    // ------------------------------------------------------------------ shared audio/video import (ACTION_SEND)

    /**
     * Handles ACTION_SEND of an audio/video file from another app (file manager, WeChat, etc.).
     * The content URI is copied into the app cache on a background thread, then handed to the page as
     * /shared/import so the existing decode + transcribe path runs unchanged.
     */
    private void handleShareIntent(Intent intent) {
        if (intent == null) return;
        String action = intent.getAction();
        if (!Intent.ACTION_SEND.equals(action)) return;
        String type = intent.getType();
        java.util.List<Uri> candidates = new java.util.ArrayList<>();
        try {
            Uri extra = null;
            if (Build.VERSION.SDK_INT >= 33) {
                android.os.Parcelable p = intent.getParcelableExtra(Intent.EXTRA_STREAM, Uri.class);
                if (p instanceof Uri) extra = (Uri) p;
            } else {
                Object p = intent.getParcelableExtra(Intent.EXTRA_STREAM);
                if (p instanceof Uri) extra = (Uri) p;
            }
            if (extra != null) candidates.add(extra);
        } catch (Throwable t) {
            DiagLog.w("share", "cannot read EXTRA_STREAM: " + t);
        }
        // Real senders usually attach the content URI to clipData (that is what URI grants cover);
        // fall back to the intent data as well.
        try {
            ClipData clip = intent.getClipData();
            if (clip != null) {
                for (int i = 0; i < clip.getItemCount(); i++) {
                    Uri u = clip.getItemAt(i).getUri();
                    if (u != null && !candidates.contains(u)) candidates.add(u);
                }
            }
            Uri data = intent.getData();
            if (data != null && !candidates.contains(data)) candidates.add(data);
        } catch (Throwable t) {
            DiagLog.w("share", "cannot read clipData/data: " + t);
        }
        DiagLog.i("share", "ACTION_SEND received: candidates=" + candidates + ", type=" + type);
        if (candidates.isEmpty()) {
            toast(t("没有收到可导入的音频/视频文件"));
            return;
        }
        importSharedUri(candidates, type);
    }

    private void importSharedUri(final java.util.List<Uri> candidates, final String type) {
        final String mime = (type != null && type.contains("/")) ? type : "application/octet-stream";
        sharedMime = mime;
        sharedReady = false;
        if (assetServer != null) assetServer.setSharedMime(mime);
        toast(t("正在导入分享的文件…"));
        ioExecutor.execute(() -> {
            String displayName = "shared_audio";
            long copied = 0;
            Throwable failure = null;
            Uri used = null;
            for (Uri candidate : candidates) {
                try {
                    copied = copyUriToCache(candidate);
                    used = candidate;
                    failure = null;
                    break;
                } catch (Throwable t) {
                    failure = t;
                    DiagLog.w("share", "cannot read shared uri " + candidate + ": " + t);
                }
            }
            try {
                if (used == null) throw failure != null ? failure : new IOException("no readable content URI");
                String name = queryDisplayName(used);
                if (name != null && !name.trim().isEmpty()) displayName = name.trim();
                if (copied <= 0) throw new IOException("empty file");
                sharedName = displayName;
                sharedReady = true;
                DiagLog.i("share", "shared file copied: " + displayName + " (" + copied + " bytes, " + mime + ")");
                final String importedName = displayName;
                mainHandler.post(() -> {
                    if (!isFinishing() && !isDestroyed()) {
                        toast(t("已导入 ") + importedName + t("，准备转写…"));
                        maybeImportShared();
                    }
                });
            } catch (Throwable t) {
                DiagLog.e("share", "cannot import shared file: " + t);
                final String hint = (t instanceof SecurityException)
                        ? t("读取分享文件被系统拒绝，请改用“选择音频/视频…”，或从发送方应用直接分享给 TinyASR")
                        : String.valueOf(t.getMessage());
                mainHandler.post(() -> {
                    if (!isFinishing() && !isDestroyed()) toast(t("导入失败：") + hint);
                });
            }
        });
    }

    /** Copies a content URI into the app cache (bounded); returns the number of bytes copied. */
    private long copyUriToCache(Uri uri) throws IOException {
        File dest = new File(getCacheDir(), "shared_import.dat");
        long copied = 0;
        try (InputStream in = getContentResolver().openInputStream(uri)) {
            if (in == null) throw new IOException("openInputStream returned null");
            try (FileOutputStream out = new FileOutputStream(dest, false)) {
                byte[] buf = new byte[128 * 1024];
                int n;
                while ((n = in.read(buf)) != -1) {
                    copied += n;
                    if (copied > MAX_SHARE_BYTES) {
                        throw new IOException("file larger than " + (MAX_SHARE_BYTES / 1048576) + " MiB");
                    }
                    out.write(buf, 0, n);
                }
            }
        } catch (IOException e) {
            //noinspection ResultOfMethodCallIgnored
            dest.delete();
            throw e;
        }
        return copied;
    }

    private String queryDisplayName(Uri uri) {
        try (android.database.Cursor c = getContentResolver().query(uri, null, null, null, null)) {
            if (c != null && c.moveToFirst()) {
                int idx = c.getColumnIndex(OpenableColumns.DISPLAY_NAME);
                if (idx >= 0) return c.getString(idx);
            }
        } catch (Throwable ignored) {
        }
        String last = uri.getLastPathSegment();
        if (last == null || last.isEmpty()) return null;
        int slash = last.lastIndexOf('/');
        return slash >= 0 ? last.substring(slash + 1) : last;
    }

    /** Hands the copied shared file to the page once the page has finished loading and the copy is ready. */
    private void maybeImportShared() {
        if (!sharedReady || !pageFinished) return;
        final WebView w = webView;
        if (w == null) return;
        sharedReady = false;
        final String url = "https://" + WebAssetServer.HOST + "/shared/import";
        final String name = sharedName;
        final String mime = sharedMime;
        mainHandler.post(() -> {
            try {
                String js = "(function(){ try { if (window.__tinyasrImportSharedFile) window.__tinyasrImportSharedFile("
                        + JSONObject.quote(url) + "," + JSONObject.quote(name) + "," + JSONObject.quote(mime)
                        + "); } catch (e) {} })()";
                w.evaluateJavascript(js, null);
                DiagLog.i("share", "handed shared file to page: " + name);
            } catch (Throwable t) {
                DiagLog.w("share", "cannot hand shared file to page: " + t);
            }
        });
    }

    private void installCrashHandler() {
        final Thread.UncaughtExceptionHandler previous = Thread.getDefaultUncaughtExceptionHandler();
        Thread.setDefaultUncaughtExceptionHandler((thread, ex) -> {
            DiagLog.logSync("ERROR", "crash", "UncaughtException in thread " + thread.getName(), ex);
            if (previous != null) previous.uncaughtException(thread, ex);
        });
    }

    private void logEnvironmentInfo() {
        try {
            PackageInfo pi = getPackageManager().getPackageInfo(getPackageName(), 0);
            DiagLog.i("app", "TinyASR Android version=" + pi.versionName + " (" + pi.versionCode + "), package=" + getPackageName());
        } catch (Throwable t) {
            DiagLog.w("app", "package info failed: " + t);
        }
        DiagLog.i("device", "manufacturer=" + Build.MANUFACTURER + ", brand=" + Build.BRAND + ", model=" + Build.MODEL
                + ", device=" + Build.DEVICE + ", product=" + Build.PRODUCT);
        DiagLog.i("device", "Android=" + Build.VERSION.RELEASE + " (API " + Build.VERSION.SDK_INT + "), display=" + Build.DISPLAY
                + ", characteristics=" + Build.BOOTLOADER);
        DiagLog.i("device", "fingerprint=" + Build.FINGERPRINT);
        String[] props = {
                "ro.build.version.emui", "ro.build.version.harmony", "ro.build.version.harmonyos", "ro.build.version.next",
                "hw_sc.build.platform.version", "ro.build.version.magic", "ro.build.version.magicapi", "ro.miui.ui.version.name",
                "ro.build.version.oplusrom", "ro.build.version.opporom", "ro.vivo.os.version", "ro.build.version.oneui",
                "ro.product.manufacturer", "ro.product.model", "ro.product.brand", "ro.build.characteristics",
                "ro.build.version.release", "ro.build.host"
        };
        StringBuilder found = new StringBuilder();
        for (String key : props) {
            String value = getSystemProp(key);
            if (value != null && !value.isEmpty()) found.append(key).append('=').append(value).append("; ");
        }
        DiagLog.i("device", "system properties: " + found);
        try {
            PackageInfo wp = WebView.getCurrentWebViewPackage();
            if (wp != null) {
                DiagLog.i("webview", "provider=" + wp.packageName + ", version=" + wp.versionName + " (" + wp.versionCode + ")");
            } else {
                DiagLog.w("webview", "getCurrentWebViewPackage() returned null");
            }
        } catch (Throwable t) {
            DiagLog.w("webview", "WebView package query failed: " + t);
        }
        try {
            DiagLog.i("webview", "userAgent=" + webView.getSettings().getUserAgentString());
        } catch (Throwable t) {
            DiagLog.w("webview", "userAgent query failed: " + t);
        }
        try {
            boolean micGranted = checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED;
            DiagLog.i("env", "RECORD_AUDIO granted=" + micGranted + ", locale=" + Locale.getDefault()
                    + ", density=" + getResources().getDisplayMetrics().density
                    + ", screen=" + getResources().getDisplayMetrics().widthPixels + "x" + getResources().getDisplayMetrics().heightPixels);
        } catch (Throwable t) {
            DiagLog.w("env", "permission/locale query failed: " + t);
        }
        try {
            ActivityManager am = (ActivityManager) getSystemService(ACTIVITY_SERVICE);
            if (am != null) {
                ActivityManager.MemoryInfo mi = new ActivityManager.MemoryInfo();
                am.getMemoryInfo(mi);
                DiagLog.i("env", "RAM total=" + (mi.totalMem / 1048576) + " MiB, available=" + (mi.availMem / 1048576)
                        + " MiB, lowMemory=" + mi.lowMemory + ", appLimit=" + (mi.threshold / 1048576) + " MiB threshold");
            }
        } catch (Throwable t) {
            DiagLog.w("env", "memory query failed: " + t);
        }
    }

    /** Sets already-localized UI text without triggering Lint's direct setText concatenation check. */
    private static void setUiText(TextView view, CharSequence text) {
        view.setText(text);
    }

    // Diagnostics only: vendor build properties have no public API; every failure is handled below.
    @SuppressLint("PrivateApi")
    private static String getSystemProp(String key) {
        try {
            Class<?> c = Class.forName("android.os.SystemProperties");
            Method get = c.getMethod("get", String.class, String.class);
            Object v = get.invoke(null, key, "");
            return v == null ? "" : String.valueOf(v);
        } catch (Throwable t) {
            return "";
        }
    }

    private void setupSystemBars() {
        boolean dark = isNightMode();
        int flags = View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION;
        if (!dark) {
            flags |= View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR | View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR;
        }
        if (Build.VERSION.SDK_INT >= 30) {
            getWindow().setDecorFitsSystemWindows(false);
            WindowInsetsController controller = getWindow().getInsetsController();
            if (controller != null) {
                int light = WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS
                        | WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS;
                controller.setSystemBarsAppearance(dark ? 0 : light, light);
            }
        } else {
            getWindow().getDecorView().setSystemUiVisibility(flags);
        }
        getWindow().setStatusBarColor(Color.TRANSPARENT);
        getWindow().setNavigationBarColor(Color.TRANSPARENT);

        final View root = findViewById(R.id.root);
        root.setOnApplyWindowInsetsListener((v, insets) -> {
            int left, top, right, bottom;
            if (Build.VERSION.SDK_INT >= 30) {
                Insets bars = insets.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout());
                left = bars.left;
                top = bars.top;
                right = bars.right;
                bottom = bars.bottom;
            } else {
                left = insets.getSystemWindowInsetLeft();
                top = insets.getSystemWindowInsetTop();
                right = insets.getSystemWindowInsetRight();
                bottom = insets.getSystemWindowInsetBottom();
            }
            v.setPadding(left, top, right, bottom);
            return insets;
        });
        root.requestApplyInsets();
    }

    private boolean isNightMode() {
        return (getResources().getConfiguration().uiMode & Configuration.UI_MODE_NIGHT_MASK) == Configuration.UI_MODE_NIGHT_YES;
    }

    // The page is bundled and local, CSP-restricted, with file/universal access disabled.
    @SuppressLint("SetJavaScriptEnabled")
    private void configureWebView() {
        WebSettings s = webView.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setDatabaseEnabled(false);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(true);
        s.setAllowFileAccessFromFileURLs(false);
        s.setAllowUniversalAccessFromFileURLs(false);
        s.setSaveFormData(false);
        s.setGeolocationEnabled(false);
        s.setSafeBrowsingEnabled(true);
        s.setJavaScriptCanOpenWindowsAutomatically(false);
        s.setSupportMultipleWindows(false);
        s.setLoadWithOverviewMode(false);
        s.setUseWideViewPort(false);
        s.setBuiltInZoomControls(false);
        s.setDisplayZoomControls(false);
        s.setSupportZoom(false);
        s.setCacheMode(WebSettings.LOAD_DEFAULT);
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        if (Build.VERSION.SDK_INT >= 33) {
            s.setAlgorithmicDarkeningAllowed(false);
        }
        webView.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO_EXCLUDE_DESCENDANTS);
        try {
            if ((getApplicationInfo().flags & ApplicationInfo.FLAG_DEBUGGABLE) != 0) {
                WebView.setWebContentsDebuggingEnabled(true);
                DiagLog.i("webview", "debug build: WebContents debugging enabled");
            }
        } catch (Throwable ignored) { }
        webView.setBackgroundColor(getColor(R.color.bg));
        webView.setOverScrollMode(View.OVER_SCROLL_NEVER);
        webView.addJavascriptInterface(new NativeBridge(), "tinyasrAndroid");
        webView.setWebViewClient(new AssetClient());
        webView.setWebChromeClient(new ChromeClient());
    }

    // ------------------------------------------------------------------ WebView clients

    private final class AssetClient extends WebViewClient {
        @Override
        public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
            try {
                if (request != null && request.getUrl() != null
                        && WebAssetServer.START_URL.equals(request.getUrl().toString())) {
                    trustedPage = true;
                }
            } catch (Throwable ignored) { }
            // handle() serves only the bundled local assets/models and returns 403 for any external host.
            return assetServer.handle(request);
        }

        @Override
        public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
            Uri uri = request.getUrl();
            if (uri == null) return false;
            if (WebAssetServer.HOST.equals(uri.getHost())) return false;
            String scheme = uri.getScheme();
            if ("http".equalsIgnoreCase(scheme) || "https".equalsIgnoreCase(scheme)) {
                DiagLog.i("page", "open external link: " + uri);
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, uri));
                } catch (Exception e) {
                    DiagLog.w("page", "cannot open link: " + e);
                    toast(t("无法打开链接：") + uri);
                }
            } else {
                toast(t("已阻止不支持的链接"));
            }
            return true;
        }

        @Override
        public void onPageStarted(WebView view, String url, android.graphics.Bitmap favicon) {
            pageFinished = false;
            trustedPage = url != null && url.startsWith(WebAssetServer.START_URL);
            DiagLog.i("page", "onPageStarted " + url);
        }

        @Override
        public void onPageFinished(WebView view, String url) {
            DiagLog.i("page", "onPageFinished " + url);
            if (WebAssetServer.CAPABILITY_URL.equals(url)) {
                runCapabilityProbe(preflightGeneration);
                return;
            }
            if (!preflightPassed) {
                DiagLog.w("page", "ignoring main page finish before capability preflight passed");
                return;
            }
            loadingBar.setVisibility(View.GONE);
            pageFinished = true;
            maybeImportShared();
            maybeShowOnboarding();
            applyPageHistoryEnabled(AppSettings.pageHistoryEnabled(MainActivity.this));
        }

        @Override
        public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
            boolean main = request != null && request.isForMainFrame();
            DiagLog.e("page", "onReceivedError main=" + main + " code=" + error.getErrorCode()
                    + " desc=" + error.getDescription() + " url=" + (request == null ? "?" : request.getUrl()));
            if (main) {
                if (request != null && WebAssetServer.CAPABILITY_URL.equals(request.getUrl().toString())) {
                    handleCapabilityResult(preflightGeneration,
                            WebViewCapabilityPolicy.evaluate(WebViewCapabilityPolicy.NATIVE_PROBE_ERROR, null));
                    return;
                }
                loadingBar.setVisibility(View.GONE);
                toast(t("页面加载失败，请重新打开应用"));
            }
        }

        @Override
        public void onReceivedHttpError(WebView view, WebResourceRequest request, WebResourceResponse errorResponse) {
            DiagLog.w("page", "onReceivedHttpError status=" + errorResponse.getStatusCode()
                    + " url=" + (request == null ? "?" : request.getUrl()));
        }

        @Override
        public boolean onRenderProcessGone(WebView view, RenderProcessGoneDetail detail) {
            DiagLog.e("page", "onRenderProcessGone didCrash=" + detail.didCrash());
            toast(t("页面渲染进程已退出，正在重新加载"));
            mainHandler.postDelayed(() -> {
                if (!isFinishing() && !isDestroyed()) recreate();
            }, 500);
            return true;
        }
    }

    private final class ChromeClient extends WebChromeClient {
        @Override
        public void onProgressChanged(WebView view, int newProgress) {
            loadingBar.setVisibility(newProgress >= 100 ? View.GONE : View.VISIBLE);
            if (newProgress == 100) DiagLog.i("page", "progress 100%");
        }

        @Override
        public boolean onConsoleMessage(ConsoleMessage m) {
            if (m != null) {
                String level = "INFO";
                if (m.messageLevel() == ConsoleMessage.MessageLevel.ERROR) level = "ERROR";
                else if (m.messageLevel() == ConsoleMessage.MessageLevel.WARNING) level = "WARN";
                DiagLog.fromJs(level, "console", m.message() + " @" + m.sourceId() + ":" + m.lineNumber());
            }
            return true;
        }

        @Override
        public void onPermissionRequest(final PermissionRequest request) {
            runOnUiThread(() -> handlePermissionRequest(request));
        }

        @Override
        public void onPermissionRequestCanceled(PermissionRequest request) {
            DiagLog.w("perm", "onPermissionRequestCanceled; matchesPending=" + (pendingAudioRequest == request));
            if (pendingAudioRequest == request) pendingAudioRequest = null;
        }

        @Override
        public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> filePathCallback,
                                         FileChooserParams fileChooserParams) {
            DiagLog.i("ui", "onShowFileChooser");
            if (pendingFileCallback != null) {
                pendingFileCallback.onReceiveValue(null);
                pendingFileCallback = null;
            }
            pendingFileCallback = filePathCallback;
            String[] mimeTypes = new String[]{"audio/*", "video/*"};
            Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT);
            intent.addCategory(Intent.CATEGORY_OPENABLE);
            intent.setType("*/*");
            intent.putExtra(Intent.EXTRA_MIME_TYPES, mimeTypes);
            intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
            if (intent.resolveActivity(getPackageManager()) == null) {
                // Some trimmed/container systems have no DocumentsUI: fall back to GET_CONTENT.
                intent = new Intent(Intent.ACTION_GET_CONTENT);
                intent.addCategory(Intent.CATEGORY_OPENABLE);
                intent.setType("*/*");
                intent.putExtra(Intent.EXTRA_MIME_TYPES, mimeTypes);
                intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
            }
            if (intent.resolveActivity(getPackageManager()) == null) {
                pendingFileCallback = null;
                DiagLog.w("ui", "no system file picker available for audio/video");
                toast(t("未找到系统文件选择器；请从文件管理器/其他应用“分享”音频或视频到 TinyASR"));
                return false;
            }
            try {
                startActivityForResult(Intent.createChooser(intent, t("选择音频或视频文件")), REQ_FILE);
            } catch (Exception e) {
                DiagLog.w("ui", "file chooser failed: " + e);
                pendingFileCallback = null;
                toast(t("无法打开文件选择器"));
                return false;
            }
            return true;
        }
    }

    private void handlePermissionRequest(final PermissionRequest request) {
        boolean wantsAudio = false;
        StringBuilder res = new StringBuilder();
        String[] resources = request.getResources();
        if (resources != null) {
            for (String r : resources) {
                res.append(r).append(' ');
                if (PermissionRequest.RESOURCE_AUDIO_CAPTURE.equals(r)) wantsAudio = true;
            }
        }
        DiagLog.i("perm", "WebView onPermissionRequest resources=[" + res.toString().trim() + "] wantsAudio=" + wantsAudio);
        if (!wantsAudio) {
            request.deny();
            DiagLog.w("perm", "denied: only audio capture is supported");
            return;
        }
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) {
            DiagLog.i("perm", "RECORD_AUDIO already granted -> grant WebView audio request");
            request.grant(new String[]{PermissionRequest.RESOURCE_AUDIO_CAPTURE});
            return;
        }
        if (pendingAudioRequest != null && pendingAudioRequest != request) {
            try { pendingAudioRequest.deny(); } catch (Exception ignored) { }
        }
        // The page retries openMic (raw, then default) on failure, which produces a second WebView
        // permission request right after the first one was denied. Do not stack a second system
        // permission dialog on top of our guidance dialog for the same attempt.
        if (System.currentTimeMillis() - micGuidanceShownAt < MIC_GUIDANCE_SUPPRESS_MS) {
            try { request.deny(); } catch (Exception ignored) { }
            DiagLog.i("perm", "suppressed duplicate mic request while permission guidance is showing");
            return;
        }
        pendingAudioRequest = request;
        DiagLog.i("perm", "requesting runtime RECORD_AUDIO permission");
        requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, REQ_AUDIO);
    }

    @Override
    public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        if (requestCode == REQ_AUDIO) {
            PermissionRequest req = pendingAudioRequest;
            pendingAudioRequest = null;
            boolean granted = grantResults.length > 0 && grantResults[0] == PackageManager.PERMISSION_GRANTED;
            DiagLog.i("perm", "onRequestPermissionsResult RECORD_AUDIO granted=" + granted + ", pendingRequest=" + (req != null));
            if (req != null) {
                if (granted) {
                    req.grant(new String[]{PermissionRequest.RESOURCE_AUDIO_CAPTURE});
                } else {
                    req.deny();
                    showMicPermissionGuidance();
                }
            }
        } else if (requestCode == REQ_NOTIFICATION) {
            boolean granted = grantResults.length > 0 && grantResults[0] == PackageManager.PERMISSION_GRANTED;
            DiagLog.i("bg", "POST_NOTIFICATIONS granted=" + granted);
            if (!granted) {
                toast(t("未允许通知：后台录音仍在进行，但状态栏不会显示停止按钮（可在系统设置开启通知）"));
                new AlertDialog.Builder(this)
                        .setTitle(t("通知权限未允许"))
                        .setMessage(t("未允许通知时，下载/后台录音进度不会显示在状态栏；下载与录音本身仍会继续。可前往系统设置开启通知。"))
                        .setPositiveButton(t("通知设置"), (d, w) -> openAppNotificationSettings())
                        .setNegativeButton(t("取消"), null)
                        .show();
            }
        }
    }

    /**
     * Explains why the microphone is needed and offers a direct route to the system settings page when the
     * permission was denied (or permanently denied: after "don't ask again" no system dialog appears any more).
     */
    private void showMicPermissionGuidance() {
        boolean canAskAgain = shouldShowRequestPermissionRationale(Manifest.permission.RECORD_AUDIO);
        final boolean askAgain = canAskAgain;
        micGuidanceShownAt = System.currentTimeMillis();
        DiagLog.i("perm", "mic guidance shown; canAskAgain=" + canAskAgain);
        AlertDialog.Builder builder = new AlertDialog.Builder(this)
                .setTitle(t("需要麦克风权限"))
                .setMessage(t("录音转写需要麦克风权限。语音只在本机识别，不会上传。\n\n")
                        + (askAgain
                        ? t("请选择“重新授权”再允许一次；如果系统不再弹窗，请到系统设置中手动开启。")
                        : t("系统已不再弹出权限窗口（可能选择了“禁止且不再询问”），请到系统设置中手动开启。")))
                .setPositiveButton(askAgain ? t("重新授权") : t("去设置"), (d, w) -> {
                    micGuidanceShownAt = 0L;
                    if (askAgain) {
                        requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, REQ_AUDIO);
                    } else {
                        openAppSettings();
                    }
                })
                .setNegativeButton(t("取消"), null);
        if (askAgain) {
            // Extra escape hatch when the system dialog can still be shown.
            builder.setNeutralButton(t("去设置"), (d, w) -> {
                micGuidanceShownAt = 0L;
                openAppSettings();
            });
        }
        AlertDialog dialog = builder.show();
        ensureAlertButtonPanelVisible(dialog);
    }

    private void openAppSettings() {
        try {
            Intent intent = new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS);
            intent.setData(Uri.parse("package:" + getPackageName()));
            startActivity(intent);
        } catch (Throwable t) {
            DiagLog.w("perm", "cannot open app settings: " + t);
            toast(t("无法打开系统设置，请手动进入：设置 → 应用 → TinyASR 语音转写 → 权限"));
        }
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        if (requestCode == REQ_IMPORT_MODELS) {
            if (resultCode != RESULT_OK || data == null) {
                DiagLog.i("import", "offline model picker cancelled");
                return;
            }
            List<Uri> uris = new ArrayList<>();
            ClipData clip = data.getClipData();
            if (clip != null) {
                for (int i = 0; i < clip.getItemCount(); i++) {
                    Uri uri = clip.getItemAt(i) == null ? null : clip.getItemAt(i).getUri();
                    if (uri != null) uris.add(uri);
                }
            }
            if (uris.isEmpty() && data.getData() != null) uris.add(data.getData());
            DiagLog.i("import", "offline model picker returned; files=" + uris.size());
            if (uris.isEmpty()) {
                toast(t("未选择离线模型文件"));
                return;
            }
            startOfflineImport(uris);
            return;
        }
        if (requestCode == REQ_FILE) {
            ValueCallback<Uri[]> callback = pendingFileCallback;
            pendingFileCallback = null;
            DiagLog.i("ui", "file chooser result: resultCode=" + resultCode + ", hasData=" + (data != null && data.getData() != null));
            if (callback != null) {
                Uri[] result = null;
                if (resultCode == RESULT_OK && data != null && data.getData() != null) {
                    result = new Uri[]{data.getData()};
                }
                callback.onReceiveValue(result);
            }
            return;
        }
        super.onActivityResult(requestCode, resultCode, data);
    }

    // ------------------------------------------------------------------ transcript / clipboard

    /** Asks the page for its transcript as URL-encoded text (ASCII-safe through evaluateJavascript). */
    private void fetchTranscript(final TextCallback callback) {
        webView.evaluateJavascript(
                "(window.__tinyasrGetTextEncoded ? window.__tinyasrGetTextEncoded() : '')",
                value -> {
                    String text = "";
                    try {
                        if (value != null && !"null".equals(value) && value.length() >= 2
                                && value.startsWith("\"") && value.endsWith("\"")) {
                            String inner = value.substring(1, value.length() - 1);
                            text = URLDecoder.decode(inner, "UTF-8");
                        }
                    } catch (Exception e) {
                        text = "";
                    }
                    callback.onText(text);
                });
    }

    private void copyTranscript() {
        fetchTranscript(text -> {
            if (text == null || text.trim().isEmpty()) {
                DiagLog.i("ui", "copy transcript: empty");
                toast(t("暂无可复制的转写内容，请先录音或选择音频转写"));
                return;
            }
            copyToClipboard(text, t("转写文字"));
        });
    }

    private void copyToClipboard(String text, String label) {
        ClipboardManager cm = (ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
        if (cm == null) {
            DiagLog.w("ui", "clipboard service unavailable");
            toast(t("系统剪贴板不可用"));
            return;
        }
        ClipData clip = ClipData.newPlainText("TinyASR " + label, text);
        if (!t("诊断日志").equals(label) && Build.VERSION.SDK_INT >= 33) {
            try {
                PersistableBundle extras = new PersistableBundle();
                extras.putBoolean(ClipDescription.EXTRA_IS_SENSITIVE, true);
                clip.getDescription().setExtras(extras);
            } catch (Throwable ignored) { }
        }
        try {
            cm.setPrimaryClip(clip);
        } catch (Throwable ex) {
            DiagLog.e("ui", "clipboard copy failed", ex);
            toast(t("复制失败"));
            return;
        }
        DiagLog.i("ui", "copied " + label + " to clipboard (" + text.length() + " chars)");
        toast(t("已复制") + label + t("（") + text.length() + t(" 字符）"));
    }

    private String readClipboard() {
        ClipboardManager cm = (ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
        if (cm == null) return "";
        ClipData clip = cm.getPrimaryClip();
        if (clip == null || clip.getItemCount() == 0) return "";
        CharSequence cs = clip.getItemAt(0).coerceToText(this);
        return cs == null ? "" : cs.toString();
    }

    private void openTextDialog() {
        fetchTranscript(initial -> {
            DiagLog.i("ui", "text tools opened; initialChars=" + (initial == null ? 0 : initial.length()));
            final EditText et = new EditText(this);
            et.setInputType(InputType.TYPE_CLASS_TEXT
                    | InputType.TYPE_TEXT_FLAG_MULTI_LINE
                    | InputType.TYPE_TEXT_FLAG_CAP_SENTENCES);
            et.setMinLines(6);
            et.setMaxLines(10);
            et.setGravity(Gravity.TOP | Gravity.START);
            et.setHorizontallyScrolling(false);
            et.setVerticalScrollBarEnabled(true);
            et.setMovementMethod(new ScrollingMovementMethod());
            setTextSizeToken(et, R.dimen.type_input);
            et.setText(initial == null ? "" : initial);
            et.setSelection(et.getText().length());
            et.setHint(t("编辑、查找、粘贴、保存或分享当前文本…"));

            int pad = dimenPx(R.dimen.space_20);
            LinearLayout box = new LinearLayout(this);
            box.setOrientation(LinearLayout.VERTICAL);
            box.setPadding(pad, dimenPx(R.dimen.space_8), pad, dimenPx(R.dimen.space_4));
            box.addView(et, new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

            final EditText search = new EditText(this);
            search.setSingleLine(true);
            search.setInputType(InputType.TYPE_CLASS_TEXT);
            search.setImeOptions(EditorInfo.IME_ACTION_SEARCH);
            search.setHint(t("输入关键词查找（不区分大小写）"));
            search.setTextColor(getColor(R.color.text));
            search.setHintTextColor(getColor(R.color.muted));
            setTextSizeToken(search, R.dimen.type_input);
            search.setPadding(0, dimenPx(R.dimen.space_4), 0, dimenPx(R.dimen.space_4));
            box.addView(search, new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

            final TextView matchInfo = new TextView(this);
            matchInfo.setTextColor(getColor(R.color.muted));
            matchInfo.setGravity(Gravity.CENTER);
            matchInfo.setPadding(dimenPx(R.dimen.space_4), 0, dimenPx(R.dimen.space_4), 0);
            setTextSizeToken(matchInfo, R.dimen.type_caption);
            final Button prev = dialogButton(t("上一个"));
            final Button next = dialogButton(t("下一个"));
            prev.setMinHeight(dimenPx(R.dimen.touch_target_min));
            next.setMinHeight(dimenPx(R.dimen.touch_target_min));
            LinearLayout nav = new LinearLayout(this);
            nav.setOrientation(LinearLayout.HORIZONTAL);
            nav.setGravity(Gravity.CENTER_VERTICAL);
            nav.setPadding(0, dimenPx(R.dimen.space_4), 0, dimenPx(R.dimen.space_2));
            nav.addView(prev, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
            nav.addView(matchInfo, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1.15f));
            nav.addView(next, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
            box.addView(nav, new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

            final Button saveTxt = dialogButton(t("保存为 TXT"));
            final Button shareText = dialogButton(t("分享文本"));
            saveTxt.setMinHeight(dimenPx(R.dimen.touch_target_min));
            shareText.setMinHeight(dimenPx(R.dimen.touch_target_min));
            box.addView(buttonRow(new Button[]{saveTxt, shareText}));

            final TextSearchController finder = new TextSearchController(et, search, matchInfo);
            search.addTextChangedListener(new TextWatcher() {
                @Override public void beforeTextChanged(CharSequence s, int start, int count, int after) { }
                @Override public void onTextChanged(CharSequence s, int start, int before, int count) { }
                @Override public void afterTextChanged(Editable s) { finder.refresh(); }
            });
            et.addTextChangedListener(new TextWatcher() {
                @Override public void beforeTextChanged(CharSequence s, int start, int count, int after) { }
                @Override public void onTextChanged(CharSequence s, int start, int before, int count) { }
                @Override public void afterTextChanged(Editable s) { finder.refresh(); }
            });
            search.setOnEditorActionListener((v, actionId, event) -> {
                if (actionId == EditorInfo.IME_ACTION_SEARCH || actionId == EditorInfo.IME_ACTION_GO) {
                    finder.step(true);
                    return true;
                }
                return false;
            });
            prev.setOnClickListener(v -> finder.step(false));
            next.setOnClickListener(v -> finder.step(true));
            saveTxt.setOnClickListener(v -> saveTranscriptTxt(et.getText().toString()));
            shareText.setOnClickListener(v -> shareTranscriptText(et.getText().toString()));
            finder.refresh();

            final AlertDialog dialog = new AlertDialog.Builder(this)
                    .setTitle(t("文本工具"))
                    .setView(box)
                    .setPositiveButton(t("复制全部"), null)
                    .setNeutralButton(t("粘贴"), null)
                    .setNegativeButton(t("关闭"), null)
                    .create();
            dialog.setOnShowListener(d -> {
                dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(v -> {
                    String t = et.getText().toString();
                    if (t.trim().isEmpty()) {
                        toast(t("文本为空，没有可复制的内容"));
                    } else {
                        copyToClipboard(t, t("文本"));
                    }
                });
                dialog.getButton(AlertDialog.BUTTON_NEUTRAL).setOnClickListener(v -> {
                    String clip = readClipboard();
                    if (clip.isEmpty()) {
                        DiagLog.i("ui", "paste: clipboard empty");
                        toast(t("剪贴板为空"));
                        return;
                    }
                    int start = Math.max(0, et.getSelectionStart());
                    int end = Math.max(0, et.getSelectionEnd());
                    if (start > end) { int tmp = start; start = end; end = tmp; }
                    et.getText().replace(start, end, clip);
                    et.setSelection(start + clip.length());
                    DiagLog.i("ui", "pasted clipboard into editor (" + clip.length() + " chars)");
                });
            });
            dialog.show();
            styleAppDialog(dialog);
            if (dialog.getWindow() != null) {
                dialog.getWindow().setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE);
            }
        });
    }

    /** v1.8.30: live find controller for the text tools editor (literal, case-insensitive). */
    private final class TextSearchController {
        private final EditText editor;
        private final EditText query;
        private final TextView info;
        private int[] matches = new int[0];
        private int index = -1;

        TextSearchController(EditText editor, EditText query, TextView info) {
            this.editor = editor;
            this.query = query;
            this.info = info;
        }

        void refresh() {
            String q = query.getText().toString();
            matches = TranscriptSearch.findMatches(editor.getText(), q);
            index = -1;
            if (q.isEmpty()) {
                info.setText(t("输入关键词查找"));
            } else if (matches.length == 0) {
                info.setText(t("未找到匹配"));
            } else {
                int total = matches.length / 2;
                info.setText(total == 1
                        ? t("共 1 个匹配")
                        : String.format(Locale.US, t("共 %d 个匹配"), total));
            }
            applyHighlights();
        }

        void step(boolean forward) {
            String q = query.getText().toString();
            if (q.isEmpty()) {
                info.setText(t("输入关键词查找"));
                return;
            }
            if (matches.length == 0) {
                info.setText(t("未找到匹配"));
                return;
            }
            int total = matches.length / 2;
            index = TranscriptSearch.nextIndex(total, index, forward);
            int start = matches[index * 2];
            int end = matches[index * 2 + 1];
            applyHighlights();
            editor.setSelection(start, end);
            editor.bringPointIntoView(start);
            info.setText(String.format(Locale.US, t("第 %d / %d 个匹配"), index + 1, total));
        }

        /** Highlight every match softly and the current match with the accent/on-accent tokens. */
        private void applyHighlights() {
            Editable text = editor.getText();
            for (BackgroundColorSpan span : text.getSpans(0, text.length(), BackgroundColorSpan.class)) {
                text.removeSpan(span);
            }
            for (ForegroundColorSpan span : text.getSpans(0, text.length(), ForegroundColorSpan.class)) {
                text.removeSpan(span);
            }
            int accent = getColor(R.color.accent);
            int soft = Color.argb(52, Color.red(accent), Color.green(accent), Color.blue(accent));
            int onAccent = getColor(R.color.on_accent);
            for (int i = 0; i < matches.length / 2; i++) {
                int start = matches[i * 2];
                int end = matches[i * 2 + 1];
                if (start < 0 || end > text.length() || end <= start) continue;
                if (i == index) {
                    text.setSpan(new BackgroundColorSpan(accent), start, end, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
                    text.setSpan(new ForegroundColorSpan(onAccent), start, end, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
                } else {
                    text.setSpan(new BackgroundColorSpan(soft), start, end, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
                }
            }
        }
    }

    /** v1.8.30: save the edited text tools buffer as UTF-8 TXT under Download/TinyASR. */
    private void saveTranscriptTxt(String text) {
        if (text == null || text.trim().isEmpty()) {
            toast(t("文本为空，无法保存"));
            return;
        }
        String name = "tinyasr-transcript-"
                + new SimpleDateFormat("yyyyMMdd-HHmmss", Locale.US).format(new Date()) + ".txt";
        final byte[] bytes = text.getBytes(StandardCharsets.UTF_8);
        final String label = t("转写文本");
        ioExecutor.execute(() -> {
            final String msg = writePublicBytes(name, "text/plain", bytes, label);
            DiagLog.i("ui", "saved text tools TXT: " + name + " (" + text.length()
                    + " chars, " + bytes.length + " bytes)");
            mainHandler.post(() -> {
                if (!isFinishing() && !isDestroyed()) toast(msg);
            });
        });
    }

    /** v1.8.30: hand the edited text tools buffer to the system share sheet as plain text. */
    private void shareTranscriptText(String text) {
        if (text == null || text.trim().isEmpty()) {
            toast(t("文本为空，没有可分享的内容"));
            return;
        }
        String name = "tinyasr-transcript-"
                + new SimpleDateFormat("yyyyMMdd-HHmmss", Locale.US).format(new Date()) + ".txt";
        try {
            Intent i = new Intent(Intent.ACTION_SEND);
            i.setType("text/plain");
            i.putExtra(Intent.EXTRA_SUBJECT, name);
            i.putExtra(Intent.EXTRA_TEXT, text);
            startActivity(Intent.createChooser(i, t("分享转写文本")));
            DiagLog.i("ui", "shared text tools text (" + text.length() + " chars)");
        } catch (Throwable e) {
            DiagLog.e("ui", "share text tools text failed", e);
            toast(t("分享文本失败：") + e.getMessage());
        }
    }

    // ------------------------------------------------------------------ model cache dialog

    // ------------------------------------------------------------------ download manager (v1.3.0)

    /**
     * Live download/cache manager: per-file state (downloading / done / failed / cancelled), progress,
     * cancel, per-item delete, cache quota and the "Wi-Fi only" switch. Refreshes itself while open.
     */
    private void showDownloadManagerDialog() {
        DiagLog.i("ui", "download manager opened");
        final int downloadListMax = Math.min(dp(360),
                getResources().getDisplayMetrics().heightPixels * 46 / 100);
        final ScrollView sv = new MaxHeightScrollView(this, downloadListMax);
        final LinearLayout list = new LinearLayout(this);
        list.setOrientation(LinearLayout.VERTICAL);
        int pad = dimenPx(R.dimen.space_14);
        list.setPadding(pad, dimenPx(R.dimen.space_6), pad, dimenPx(R.dimen.space_6));
        sv.addView(list, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        final LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.addView(sv, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT));

        final TextView summary = new TextView(this);
        setTextSizeToken(summary, R.dimen.type_caption);
        summary.setTextColor(getColor(R.color.muted));
        summary.setPadding(pad, dimenPx(R.dimen.space_4), pad, dimenPx(R.dimen.space_2));
        box.addView(summary);

        LinearLayout row = new LinearLayout(this);
        row.setOrientation(LinearLayout.HORIZONTAL);
        row.setPadding(dimenPx(R.dimen.space_6), dimenPx(R.dimen.space_6), dimenPx(R.dimen.space_6), 0);
        final Button bWifi = dialogButton(AppSettings.wifiOnly(this) ? t("仅 Wi‑Fi：开") : t("仅 Wi‑Fi：关"));
        final Button bQuota = dialogButton(t("限额 ") + quotaLabel());
        final Button bClear = dialogButton(t("清除全部"));
        for (Button b : new Button[]{bWifi, bQuota, bClear}) {
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
            lp.setMargins(dimenPx(R.dimen.space_3), 0, dimenPx(R.dimen.space_3), 0);
            setTextSizeToken(b, R.dimen.type_caption);
            row.addView(b, lp);
        }
        box.addView(row);

        // v1.6.9: import official offline model files through SAF (no storage permission).
        final Button bImport = dialogButton(t("导入离线模型"));
        setTextSizeToken(bImport, R.dimen.type_caption);
        bImport.setOnClickListener(v -> openOfflineModelPicker());
        LinearLayout.LayoutParams importLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        importLp.setMargins(dimenPx(R.dimen.space_6), 0, dimenPx(R.dimen.space_6), dimenPx(R.dimen.space_2));
        box.addView(bImport, importLp);

        final AlertDialog dialog = new AlertDialog.Builder(this)
                .setTitle(t("下载与缓存"))
                .setView(box)
                .setNegativeButton(t("关闭"), null)
                .create();

        final Runnable[] refresh = new Runnable[1];
        // Rebuild only when the snapshot changes: avoids flicker, keeps the UI idle when nothing moves
        // (also keeps accessibility/automation services able to settle), and cuts the polling cost.
        final String[] lastSignature = {""};
        final Map<String, long[]> etaSamples = new HashMap<>();
        refresh[0] = () -> {
            if (!dialog.isShowing()) return;
            java.util.List<WebAssetServer.DlState> states = assetServer.downloadStates();
            java.util.List<File> cached = assetServer.cachedFiles();
            long totalCached = assetServer.totalCachedBytes();
            StringBuilder sig = new StringBuilder();
            for (WebAssetServer.DlState st : states) {
                sig.append(st.name).append(':').append(st.status).append(':').append(st.got)
                        .append(':').append(st.error).append(';');
            }
            for (File f : cached) sig.append(f.getName()).append(':').append(f.length()).append(':')
                    .append(f.lastModified()).append(';');
            sig.append(totalCached).append('/').append(AppSettings.cacheQuotaMb(this))
                    .append('/').append(AppSettings.wifiOnly(this));
            String signature = sig.toString();
            if (!signature.equals(lastSignature[0])) {
                lastSignature[0] = signature;
                list.removeAllViews();
                populateDownloadManager(list, states, cached, totalCached, etaSamples, refresh, dialog);
            }

            int quotaMb = AppSettings.cacheQuotaMb(this);
            summary.setText(String.format(Locale.US, t("已用 %.2f MiB%s · 仅 Wi‑Fi 下载：%s"),
                    totalCached / 1048576.0,
                    quotaMb > 0 ? String.format(Locale.US, t(" / 上限 %d MiB"), quotaMb) : t("（不限）"),
                    AppSettings.wifiOnly(this) ? t("开") : t("关")));
            mainHandler.postDelayed(refresh[0], 800);
        };

        bWifi.setOnClickListener(v -> {
            boolean next = !AppSettings.wifiOnly(this);
            AppSettings.setWifiOnly(this, next);
            bWifi.setText(next ? t("仅 Wi‑Fi：开") : t("仅 Wi‑Fi：关"));
            DiagLog.i("ui", "wifi-only downloads = " + next);
            toast(next ? t("已开启仅 Wi‑Fi 下载（移动网络下不下载模型）") : t("已允许移动网络下载模型"));
            refresh[0].run();
        });
        bQuota.setOnClickListener(v -> showQuotaChooser(bQuota, refresh));
        bClear.setOnClickListener(v -> {
            dialog.dismiss();
            confirmClearModels();
        });

        dialog.setOnDismissListener(d -> DiagLog.i("ui", "download manager closed"));
        dialog.show();
        styleAppDialog(dialog);
        refresh[0].run();
    }


    private void populateDownloadManager(LinearLayout list, java.util.List<WebAssetServer.DlState> states,
                                         java.util.List<File> cached, long totalCached,
                                         final Map<String, long[]> etaSamples,
                                         final Runnable[] refresh, final AlertDialog dialog) {
            if (states.isEmpty() && cached.isEmpty()) {
                list.addView(rowText(t("尚未下载任何模型。首次录音或选择语言时会自动下载所需组件与语言包。")));
            }
            for (WebAssetServer.DlState st : states) {
                if (st.status == WebAssetServer.DlState.DONE && !assetServer.isDownloading(st.name)) continue;
                String display = ModelNames.label(st.name);
                LinearLayout item = new LinearLayout(this);
                item.setOrientation(LinearLayout.VERTICAL);
                item.setPadding(0, dimenPx(R.dimen.space_4), 0, dimenPx(R.dimen.space_4));
                TextView tv = new TextView(this);
                StringBuilder text = new StringBuilder(display).append("\n").append(st.statusText());
                if (st.total > 0) {
                    text.append(String.format(Locale.US, " %.1f/%.1f MiB", st.got / 1048576.0, st.total / 1048576.0));
                }
                if (!st.host.isEmpty()) text.append(" · ").append(st.host);
                if (st.status == WebAssetServer.DlState.RUNNING && !assetServer.isPaused(st.name)) {
                    long now = SystemClock.elapsedRealtime();
                    long[] prev = etaSamples.get(st.name);
                    long eta = prev == null ? -1L
                            : DownloadProgress.etaSeconds(st.got, st.total, prev[0], prev[1], now);
                    etaSamples.put(st.name, new long[]{st.got, now});
                    if (eta > 0L) text.append(" · ").append(t("预计剩余 ")).append(DownloadProgress.etaLabel(eta));
                } else {
                    etaSamples.remove(st.name);
                }
                if (!st.error.isEmpty()) text.append("\n").append(st.error);
                tv.setText(text.toString());
                setTextSizeToken(tv, R.dimen.type_caption);
                tv.setTextColor(getColor(R.color.text));
                item.addView(tv, new LinearLayout.LayoutParams(
                        ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
                if (assetServer.isDownloading(st.name)) {
                    LinearLayout actions = new LinearLayout(this);
                    actions.setOrientation(LinearLayout.HORIZONTAL);
                    actions.setPadding(0, dimenPx(R.dimen.space_4), 0, dimenPx(R.dimen.space_2));
                    Button pause = dialogButton(assetServer.isPaused(st.name) ? t("继续") : t("暂停"));
                    setTextSizeToken(pause, R.dimen.type_caption);
                    pause.setOnClickListener(v -> {
                        if (assetServer.isPaused(st.name)) {
                            if (assetServer.resumeDownload(st.name)) toast(t("已继续下载：") + display);
                            else toast(t("下载状态已变化，请重试"));
                        } else {
                            if (assetServer.pauseDownload(st.name)) toast(t("已暂停下载：") + display);
                            else toast(t("下载状态已变化，请重试"));
                        }
                        refresh[0].run();
                    });
                    Button cancel = dialogButton(t("取消"));
                    setTextSizeToken(cancel, R.dimen.type_caption);
                    cancel.setOnClickListener(v -> {
                        assetServer.cancelDownload(st.name);
                        toast(t("已取消下载：") + display);
                        refresh[0].run();
                    });
                    LinearLayout.LayoutParams actionLp = new LinearLayout.LayoutParams(
                            0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
                    actionLp.setMargins(dimenPx(R.dimen.space_4), 0, dimenPx(R.dimen.space_4), 0);
                    actions.addView(pause, new LinearLayout.LayoutParams(actionLp));
                    actions.addView(cancel, new LinearLayout.LayoutParams(actionLp));
                    item.addView(actions, new LinearLayout.LayoutParams(
                            ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
                } else if (st.status == WebAssetServer.DlState.FAILED
                        || st.status == WebAssetServer.DlState.CANCELLED
                        || st.status == WebAssetServer.DlState.PAUSED) {
                    Button retry = dialogButton(t("重试"));
                    setTextSizeToken(retry, R.dimen.type_caption);
                    retry.setOnClickListener(v -> {
                        if (assetServer.retryDownload(st.name)) toast(t("已重新开始下载：") + display);
                        else toast(t("下载状态已变化，请重试"));
                        refresh[0].run();
                    });
                    LinearLayout.LayoutParams retryLp = new LinearLayout.LayoutParams(
                            ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
                    retryLp.topMargin = dimenPx(R.dimen.space_4);
                    retryLp.bottomMargin = dimenPx(R.dimen.space_2);
                    item.addView(retry, retryLp);
                }
                list.addView(item);
            }
            if (!cached.isEmpty()) {
                list.addView(rowText(t("已缓存（点条目可删除）：")));
                for (File f : cached) {
                    String name = f.getName();
                    StringBuilder label = new StringBuilder(ModelNames.label(name))
                            .append("   ").append(String.format(Locale.US, "%.2f MiB", f.length() / 1048576.0));
                    if (f.lastModified() > 0L) {
                        label.append("\n").append(t("下载于 ")).append(formatCacheTime(f.lastModified()));
                    }
                    label.append(" · ").append(assetServer.isCachedVerified(name) ? t("已校验") : t("待校验"));
                    Button b = dialogButton(label.toString());
                    setTextSizeToken(b, R.dimen.type_caption);
                    b.setGravity(Gravity.START | Gravity.CENTER_VERTICAL);
                    LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                            ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
                    lp.setMargins(0, dimenPx(R.dimen.space_2), 0, dimenPx(R.dimen.space_2));
                    b.setLayoutParams(lp);
                    b.setOnClickListener(v -> confirmDeleteCached(name));
                    list.addView(b);
                }
            }
    }

    private TextView rowText(String text) {
        TextView tv = new TextView(this);
        tv.setText(text);
        setTextSizeToken(tv, R.dimen.type_caption);
        tv.setTextColor(getColor(R.color.muted));
        tv.setPadding(0, dimenPx(R.dimen.space_6), 0, dimenPx(R.dimen.space_2));
        return tv;
    }

    private String quotaLabel() {
        int mb = AppSettings.cacheQuotaMb(this);
        return mb > 0 ? mb + " MiB" : t("不限");
    }

    private void showQuotaChooser(final Button bQuota, final Runnable[] refresh) {
        final int[] options = {0, 60, 150, 300, 600, 1200};
        String[] labels = new String[options.length];
        for (int i = 0; i < options.length; i++) {
            labels[i] = options[i] == 0 ? t("不限制（全部 38 个语言包约 1.26 GiB）")
                    : String.format(Locale.US, t("上限 %d MiB（超出后自动淘汰最久未用）"), options[i]);
        }
        int checked = 0;
        int cur = AppSettings.cacheQuotaMb(this);
        for (int i = 0; i < options.length; i++) if (options[i] == cur) checked = i;
        AlertDialog dialog = new AlertDialog.Builder(this)
                .setTitle(t("缓存容量上限"))
                .setSingleChoiceItems(labels, checked, (d, which) -> {
                    AppSettings.setCacheQuotaMb(this, options[which]);
                    DiagLog.i("ui", "cache quota set to " + options[which] + " MiB");
                    setUiText(bQuota, t("限额 ") + quotaLabel());
                    toast(t("已设置缓存上限：") + quotaLabel());
                    d.dismiss();
                    if (refresh != null && refresh[0] != null) refresh[0].run();
                })
                .setNegativeButton(t("取消"), null)
                .create();
        dialog.show();
        styleAppDialog(dialog);
    }

    private void confirmDeleteCached(final String name) {
        final String display = ModelNames.label(name);
        new AlertDialog.Builder(this)
                .setTitle(t("删除缓存的模型？"))
                .setMessage(display + t("\n\n删除后如需使用该语言/组件需重新下载。"))
                .setPositiveButton(t("删除"), (d, w) -> {
                    long freed = assetServer.deleteCached(name);
                    DiagLog.i("ui", "deleted cached file " + name + ", freed=" + freed);
                    toast(freed > 0 ? t("已删除 ") + display + t("（释放 ") + String.format(Locale.US, "%.2f", freed / 1048576.0) + t(" MiB）")
                            : t("未删除（可能在下载中）"));
                })
                .setNegativeButton(t("取消"), null)
                .show();
    }

    private String formatCacheTime(long millis) {
        return new SimpleDateFormat("yyyy-MM-dd HH:mm", Locale.getDefault()).format(new Date(millis));
    }

    // ------------------------------------------------------------------ offline model import (v1.6.9)

    private void openOfflineModelPicker() {
        if (isFinishing() || isDestroyed()) return;
        Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        intent.addCategory(Intent.CATEGORY_OPENABLE);
        intent.setType("*/*");
        intent.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true);
        intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
        try {
            startActivityForResult(Intent.createChooser(intent, t("选择离线模型或 ZIP 包")), REQ_IMPORT_MODELS);
            return;
        } catch (ActivityNotFoundException first) {
            DiagLog.w("import", "ACTION_OPEN_DOCUMENT picker missing; falling back to GET_CONTENT");
        } catch (Throwable ex) {
            DiagLog.e("import", "cannot open offline model picker", ex);
            toast(t("未找到系统文件选择器，无法导入离线模型"));
            return;
        }
        // Trimmed/container systems may expose only the legacy GET_CONTENT picker.
        Intent fallback = new Intent(Intent.ACTION_GET_CONTENT);
        fallback.addCategory(Intent.CATEGORY_OPENABLE);
        fallback.setType("*/*");
        fallback.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true);
        fallback.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
        try {
            startActivityForResult(Intent.createChooser(fallback, t("选择离线模型或 ZIP 包")), REQ_IMPORT_MODELS);
        } catch (Throwable ex) {
            DiagLog.e("import", "cannot open offline model picker", ex);
            toast(t("未找到系统文件选择器，无法导入离线模型"));
        }
    }

    private void startOfflineImport(final List<Uri> uris) {
        if (offlineImporter != null) {
            toast(t("正在导入离线模型，请稍候"));
            return;
        }
        final OfflineModelImporter importer = new OfflineModelImporter(this, assetServer);
        offlineImporter = importer;
        final TextView progress = new TextView(this);
        setTextSizeToken(progress, R.dimen.type_body);
        progress.setTextColor(getColor(R.color.text));
        progress.setPadding(dimenPx(R.dimen.space_20), dimenPx(R.dimen.space_12), dimenPx(R.dimen.space_20), dimenPx(R.dimen.space_8));
        progress.setText(t("正在准备导入离线模型…"));
        final AlertDialog dialog = new AlertDialog.Builder(this)
                .setTitle(t("导入离线模型"))
                .setView(progress)
                .setNegativeButton(t("取消"), (d, w) -> {
                    importer.cancel();
                    progress.setText(t("正在取消…"));
                })
                .setCancelable(false)
                .create();
        offlineImportDialog = dialog;
        dialog.setOnDismissListener(d -> {
            if (offlineImportDialog == d) offlineImportDialog = null;
        });
        dialog.show();
        ioExecutor.execute(() -> {
            OfflineModelImporter.BatchResult result = importer.importUris(uris,
                    (name, index, total) -> runOnUiThread(() -> {
                        if (!isFinishing() && !isDestroyed() && offlineImportDialog == dialog) {
                            setUiText(progress, t("正在导入：") + name + "（" + index + " / " + total + "）");
                        }
                    }));
            runOnUiThread(() -> finishOfflineImport(importer, result, dialog));
        });
    }

    private void finishOfflineImport(OfflineModelImporter importer,
                                     OfflineModelImporter.BatchResult result,
                                     AlertDialog progressDialog) {
        if (offlineImporter == importer) offlineImporter = null;
        try { progressDialog.dismiss(); } catch (Throwable ignored) { }
        if (offlineImportDialog == progressDialog) offlineImportDialog = null;
        if (isFinishing() || isDestroyed()) return;
        StringBuilder sb = new StringBuilder();
        if (!result.batchError.isEmpty()) sb.append(result.batchError).append("\n\n");
        sb.append(t("成功 ")).append(result.ok)
                .append(t("，已存在 ")).append(result.skipped)
                .append(t("，失败 ")).append(result.failed);
        if (result.cancelled) sb.append(t("，已取消"));
        for (OfflineModelImporter.ItemResult item : result.items) {
            if (item.outcome == OfflineModelImporter.OUTCOME_OK) {
                sb.append("\n- ").append(item.name);
            } else if (item.outcome == OfflineModelImporter.OUTCOME_SKIPPED) {
                sb.append("\n- ").append(item.name).append(t("（已存在）"));
            } else {
                sb.append("\n- ").append(item.name).append(": ").append(item.reason);
            }
        }
        if (result.ok > 0) {
            sb.append("\n\n").append(t("如页面正在等待模型，请在准备失败提示中点击“重试”。"));
        }
        String title;
        if (result.cancelled) title = t("已取消导入");
        else if (result.batchError.isEmpty() && result.failed == 0) title = t("离线导入完成");
        else title = t("离线导入结果");
        new AlertDialog.Builder(this)
                .setTitle(title)
                .setMessage(sb.toString())
                .setPositiveButton(t("确定"), null)
                .show();
    }

    // ------------------------------------------------------------------ first-run onboarding (v1.3.0)

    private void maybeShowOnboarding() {
        if (AppSettings.onboardingDone(this)) return;
        DiagLog.i("ui", "showing first-run onboarding (step 1/3)");
        showOnboardingStep(0);
    }

    /** v1.6.0: three-step first-run guide (network/models, microphone, usage/privacy). */
    private void showOnboardingStep(final int step) {
        final String[] titles = {
                t("欢迎使用 TinyASR 语音转写（1/3）"),
                t("麦克风与权限（2/3）"),
                t("开始使用与隐私（3/3）")
        };
        final String[] messages = {
                t("① 准备模型：首次使用需要联网下载基础组件（约 6.2 MiB），首次录音/选择语言时按需下载语言包（30–38 MiB）。\n")
                        + t("• 确保网络可用，可用存储空间建议至少预留 100 MiB。\n")
                        + t("• “菜单 → 下载与缓存”可查看进度/暂停/继续/取消、设置仅 Wi‑Fi 下载与缓存限额。\n")
                        + t("• 已下载的模型之后可离线使用。"),
                t("② 允许麦克风：点击“开始录音”时按系统提示允许麦克风权限；拒绝后可从“菜单 → 录制与后台设置”重新授权。\n")
                        + t("• 普通设备走系统 WebView 采集；若 WebView 无法启动音频（如部分鸿蒙 / 卓易通设备），会自动回退到原生 AudioRecord 采集。\n")
                        + t("• 首次使用前建议关闭占用麦克风的其他应用。"),
                t("③ 开始使用：默认“自动检测语言（推荐）”，也可手动选择语言；说话后点“停止”，可复制转写或编辑 / 粘贴。\n")
                        + t("• 其他应用的音频/视频可“分享”到本应用自动转写；底部“时间轴”可导出字幕。\n")
                        + t("• 语音识别与转写全部在本机完成，音频与文字不上传；切到后台默认停止录音，可在“录制与后台设置”改为继续录音（通知栏可停止）。\n")
                        + t("• 版本更新、功能清单与隐私政策见“菜单 → 功能与更新 / 隐私政策”。")
        };
        final boolean last = step >= 2;
        AlertDialog.Builder b = new AlertDialog.Builder(this)
                .setTitle(titles[Math.max(0, Math.min(2, step))])
                .setMessage(messages[Math.max(0, Math.min(2, step))])
                .setPositiveButton(last ? t("完成") : t("下一步"), (d, w) -> {
                    if (last) {
                        AppSettings.setOnboardingDone(this);
                        DiagLog.i("ui", "onboarding finished");
                        mainHandler.postDelayed(() -> {
                            if (!isFinishing() && !isDestroyed()) maybeShowAdaptiveGuide();
                        }, 600);
                    } else {
                        DiagLog.i("ui", "onboarding next step=" + (step + 2) + "/3");
                        showOnboardingStep(step + 1);
                    }
                })
                .setNegativeButton(t("跳过"), (d, w) -> {
                    AppSettings.setOnboardingDone(this);
                    DiagLog.i("ui", "onboarding skipped at step=" + (step + 1) + "/3");
                    mainHandler.postDelayed(() -> {
                        if (!isFinishing() && !isDestroyed()) maybeShowAdaptiveGuide();
                    }, 600);
                })
                .setCancelable(false);
        if (last) {
            b.setNeutralButton(t("查看功能清单"), (d, w) -> {
                AppSettings.setOnboardingDone(this);
                DiagLog.i("ui", "onboarding finished -> feature list");
                showFeatureListDialog();
            });
        }
        AlertDialog dialog = b.show();
        ensureAlertButtonPanelVisible(dialog);
        applyBottomSheet(dialog, 380);
    }

    // ------------------------------------------------------------------ adaptive window guide (v1.8.28)

    /** True on a multi-window / freeform window or on a wide (tablet / unfolded foldable) screen. */
    private boolean isAdaptiveWindow() {
        Configuration c = getResources().getConfiguration();
        return isInMultiWindowMode()
                || c.smallestScreenWidthDp >= 600
                || c.screenWidthDp >= 600;
    }

    /**
     * v1.8.28: offer the split-screen / foldable guide once, automatically, when the app enters a
     * multi-window or wide/foldable layout while the main page is idle. The menu entry always opens
     * it again; the one-time flag only suppresses the automatic prompt.
     */
    private void maybeShowAdaptiveGuide() {
        if (AppSettings.adaptiveGuideSeen(this)) return;
        if (!AppSettings.onboardingDone(this)) return;
        if (!preflightPassed || !pageFinished || webView == null) return;
        if (isFinishing() || isDestroyed()) return;
        if (recordingActive || retranscribing
                || (assetServer != null && assetServer.hasActiveDownloads())) return;
        if (!isAdaptiveWindow()) return;
        if (adaptiveGuideDialog != null && adaptiveGuideDialog.isShowing()) return;
        if ((prepFailureDialog != null && prepFailureDialog.isShowing())
                || (offlineImportDialog != null && offlineImportDialog.isShowing())
                || (capabilityDialog != null && capabilityDialog.isShowing())
                || (playerDialog != null && playerDialog.isShowing())
                || (retranscriptionProgress != null && retranscriptionProgress.isShowing())) return;
        DiagLog.i("ui", "showing one-time split-screen/foldable guide");
        showAdaptiveGuideStep(0);
    }

    /** Three-step split-screen / foldable adaptation guide, presented as a bottom sheet. */
    private void showAdaptiveGuideStep(final int step) {
        final String[] titles = {
                t("分屏与折叠屏（1/3）"),
                t("录音与焦点（2/3）"),
                t("小屏与大字体（3/3）")
        };
        final String[] messages = {
                t("① 分屏、小窗与折叠屏：本应用支持 Android 分屏、自由窗口和折叠屏展开/折叠。\n")
                        + t("• 窗口大小变化时保留当前页面、转写与录音状态。\n")
                        + t("• 空间较小时，主页面与对话框按可用高度自适应，内容可滚动。"),
                t("② 录音与焦点：录音需要麦克风可用。\n")
                        + t("• 分屏或小窗中把焦点切到另一个应用时，默认停止录音并释放麦克风；如需继续，可在“录制与后台设置”选择“后台继续录音”（需要通知权限）。\n")
                        + t("• 分屏下两个应用不能同时独占麦克风，若其他应用正在录音请先停止它。\n")
                        + t("• 来电或耳机拔出时仍会自动停止录音。"),
                t("③ 输入与可达性：在分屏、折叠屏或系统字体放大时，按钮保持至少 48dp，对话框内容可滚动。\n")
                        + t("• 若键盘遮挡输入区，可先收起键盘或滚动对话框。\n")
                        + t("• 需要重新查看本提示：菜单 → 分屏与折叠屏使用提示。\n")
                        + t("• 本提示只在本机记录是否已读，不联网、不收集屏幕尺寸数据。")
        };
        final int safeStep = Math.max(0, Math.min(2, step));
        final boolean last = safeStep >= 2;
        AlertDialog.Builder b = new AlertDialog.Builder(this)
                .setTitle(titles[safeStep])
                .setMessage(messages[safeStep])
                .setPositiveButton(last ? t("完成") : t("下一步"), (d, w) -> {
                    if (last) {
                        AppSettings.setAdaptiveGuideSeen(this, true);
                        DiagLog.i("ui", "adaptive guide finished");
                    } else {
                        DiagLog.i("ui", "adaptive guide next step=" + (safeStep + 2) + "/3");
                        showAdaptiveGuideStep(safeStep + 1);
                    }
                })
                .setNegativeButton(t("关闭"), (d, w) -> {
                    AppSettings.setAdaptiveGuideSeen(this, true);
                    DiagLog.i("ui", "adaptive guide closed at step=" + (safeStep + 1) + "/3");
                })
                .setCancelable(true);
        AlertDialog dialog = b.create();
        dialog.setOnCancelListener(d -> {
            AppSettings.setAdaptiveGuideSeen(this, true);
            DiagLog.i("ui", "adaptive guide cancelled at step=" + (safeStep + 1) + "/3");
        });
        dialog.setOnDismissListener(d -> {
            if (adaptiveGuideDialog == d) adaptiveGuideDialog = null;
        });
        adaptiveGuideDialog = dialog;
        dialog.show();
        ensureAlertButtonPanelVisible(dialog);
        applyBottomSheet(dialog, 420);
    }

    /**
     * v1.6.0: actionable native failure dialog when page boot or a model download fails. The page only
     * shows a raw error line; this dialog offers retry (reload the page), network settings and guidance.
     */
    private void maybeShowPreparationFailure(final String detail) {
        if (detail == null || detail.trim().isEmpty()) return;
        if (isFinishing() || isDestroyed()) return;
        if (prepFailureDialog != null && prepFailureDialog.isShowing()) return;
        String trimmed = detail.trim();
        String key = trimmed.length() > 100 ? trimmed.substring(0, 100) : trimmed;
        long now = System.currentTimeMillis();
        if (key.equals(lastPrepFailureKey) && now - lastPrepFailureAt < 15000L) return;
        lastPrepFailureKey = key;
        lastPrepFailureAt = now;
        DiagLog.w("ui", "preparation failure dialog: " + key);
        final boolean first = !AppSettings.onboardingDone(this);
        String shownDetail = trimmed.length() > 260 ? trimmed.substring(0, 260) + "…" : trimmed;
        AlertDialog.Builder b = new AlertDialog.Builder(this)
                .setTitle(first ? t("首次准备未完成") : t("模型/组件准备失败"))
                .setMessage(t("应用需要联网下载基础组件（约 6.2 MiB）和语言包（30–38 MiB）后才能离线使用。\n\n")
                        + t("错误信息：") + shownDetail + "\n\n"
                        + t("“网络设置”打开系统网络/Wi‑Fi 设置；“离线说明”查看更多。"))
                .setPositiveButton(t("重试"), (d, w) -> {
                    lastPrepFailureKey = "";
                    retryPageLoad();
                })
                .setNeutralButton(t("网络设置"), (d, w) -> openNetworkSettings())
                .setNegativeButton(t("离线说明"), (d, w) -> showOfflineGuideDialog());
        prepFailureDialog = b.create();
        prepFailureDialog.setOnDismissListener(d -> {
            if (prepFailureDialog != null && prepFailureDialog == d) prepFailureDialog = null;
        });
        prepFailureDialog.show();
        ensureAlertButtonPanelVisible(prepFailureDialog);
        applyBottomSheet(prepFailureDialog, 400);
    }

    /**
     * At 200% font scale AlertDialog stacks its buttons vertically and the button panel can
     * shrink to its minimum height while the scrollable message takes the remaining space.
     * Reserve the measured height of the actual button row so every action stays reachable.
     */
    private static void ensureAlertButtonPanelVisible(final AlertDialog dialog) {
        if (dialog == null || dialog.getWindow() == null) return;
        final View decor = dialog.getWindow().getDecorView();
        if (decor == null) return;
        decor.post(() -> {
            if (!dialog.isShowing()) return;
            Button probe = dialog.getButton(AlertDialog.BUTTON_POSITIVE);
            if (probe == null) probe = dialog.getButton(AlertDialog.BUTTON_NEGATIVE);
            if (probe == null) probe = dialog.getButton(AlertDialog.BUTTON_NEUTRAL);
            if (probe == null) return;
            View buttons = probe.getParent() instanceof View ? (View) probe.getParent() : null;
            View panel = buttons != null && buttons.getParent() instanceof View
                    ? (View) buttons.getParent() : null;
            if (buttons == null || panel == null) return;
            int needed = buttons.getHeight() + panel.getPaddingTop() + panel.getPaddingBottom();
            if (needed > panel.getHeight() && panel.getMinimumHeight() < needed) {
                panel.setMinimumHeight(needed);
                panel.requestLayout();
            }
        });
    }

    /**
     * v1.8.33: shared visual shell for standard dialogs. Keeps AlertDialog semantics and node ids,
     * while matching the menu card / sheet radius, title hierarchy, action pills and dark surface.
     */
    @SuppressLint("DiscouragedApi") // android.R.id.alertTitle is a hidden framework id, not in the public SDK.
    private void styleAppDialog(final AlertDialog dialog) {
        if (dialog == null) return;
        Window w = dialog.getWindow();
        if (w == null) return;
        w.setBackgroundDrawableResource(R.drawable.bg_dialog);
        applyCardDialogWidth(w);
        w.getDecorView().post(() -> {
            if (dialog.isShowing()) applyCardDialogWidth(w);
        });
        try {
            w.setDimAmount(0.46f);
        } catch (Throwable ignored) {
        }
        w.addFlags(WindowManager.LayoutParams.FLAG_DIM_BEHIND);
        int titleId = getResources().getIdentifier("alertTitle", "id", "android");
        TextView title = titleId == 0 ? null : dialog.findViewById(titleId);
        if (title != null) {
            title.setTextSize(TypedValue.COMPLEX_UNIT_PX, getResources().getDimension(R.dimen.type_title));
            title.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
            title.setTextColor(getColor(R.color.text));
            title.setLetterSpacing(0f);
        }
        styleDialogActionButtons(dialog);
        ensureAlertButtonPanelVisible(dialog);
    }

    private void styleDialogActionButtons(AlertDialog dialog) {
        int[] whichButtons = {AlertDialog.BUTTON_POSITIVE, AlertDialog.BUTTON_NEGATIVE,
                AlertDialog.BUTTON_NEUTRAL};
        for (int which : whichButtons) {
            Button b = dialog.getButton(which);
            if (b == null) continue;
            boolean primary = which == AlertDialog.BUTTON_POSITIVE;
            b.setAllCaps(false);
            b.setMinHeight(dimenPx(R.dimen.touch_target_min));
            b.setMinWidth(dimenPx(R.dimen.touch_target_min));
            b.setPadding(dimenPx(R.dimen.space_12), dimenPx(R.dimen.space_6),
                    dimenPx(R.dimen.space_12), dimenPx(R.dimen.space_6));
            b.setBackgroundResource(primary ? R.drawable.bg_btn_primary : R.drawable.bg_btn);
            b.setTextColor(getColor(primary ? R.color.on_accent : R.color.text));
            b.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
            b.setTextSize(TypedValue.COMPLEX_UNIT_PX, getResources().getDimension(R.dimen.type_body));
            b.setAllCaps(false);
            ViewGroup.LayoutParams lp = b.getLayoutParams();
            if (lp instanceof ViewGroup.MarginLayoutParams) {
                ViewGroup.MarginLayoutParams mlp = (ViewGroup.MarginLayoutParams) lp;
                mlp.setMargins(dimenPx(R.dimen.space_4), dimenPx(R.dimen.space_2),
                        dimenPx(R.dimen.space_4), dimenPx(R.dimen.space_2));
                b.setLayoutParams(mlp);
            }
        }
    }

    /** Custom title row with a stable {@code android.R.id.alertTitle} node and an optional close icon. */
    @SuppressLint("DiscouragedApi") // android.R.id.alertTitle is a hidden framework id, not in the public SDK.
    private LinearLayout buildDialogTitleBar(String text, View.OnClickListener closeAction) {
        LinearLayout bar = new LinearLayout(this);
        bar.setOrientation(LinearLayout.HORIZONTAL);
        bar.setGravity(Gravity.CENTER_VERTICAL);
        bar.setPadding(dimenPx(R.dimen.space_16), dimenPx(R.dimen.space_6),
                dimenPx(R.dimen.space_8), dimenPx(R.dimen.space_2));
        bar.setLayoutParams(new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        TextView title = new TextView(this);
        int titleId = getResources().getIdentifier("alertTitle", "id", "android");
        if (titleId != 0) title.setId(titleId);
        title.setText(text);
        title.setTextColor(getColor(R.color.text));
        title.setTextSize(TypedValue.COMPLEX_UNIT_PX, getResources().getDimension(R.dimen.type_title));
        title.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) title.setAccessibilityHeading(true);
        title.setSingleLine(false);
        bar.addView(title, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        if (closeAction != null) {
            ImageButton close = new ImageButton(this);
            close.setImageResource(R.drawable.ic_dialog_close);
            close.setBackgroundResource(R.drawable.bg_icon_button);
            close.setContentDescription(t("关闭"));
            close.setPadding(dp(13), dp(13), dp(13), dp(13));
            close.setOnClickListener(closeAction);
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                    dimenPx(R.dimen.touch_target_min), dimenPx(R.dimen.touch_target_min));
            lp.leftMargin = dimenPx(R.dimen.space_8);
            bar.addView(close, lp);
        }
        return bar;
    }

    /**
     * v1.8.26: present onboarding / preparation failures / the offline guide as bottom sheets while
     * keeping the standard AlertDialog title, message and button semantics (and their UI ids).
     */
    private void applyBottomSheet(final AlertDialog dialog, int desiredHeightDp) {
        if (dialog == null) return;
        Window w = dialog.getWindow();
        if (w == null) return;
        try {
            w.setGravity(Gravity.BOTTOM);
            w.setBackgroundDrawableResource(R.drawable.bg_sheet);
            WindowManager.LayoutParams lp = w.getAttributes();
            lp.width = ViewGroup.LayoutParams.MATCH_PARENT;
            // AlertDialog's weighted message scroller makes WRAP_CONTENT fill nearly the whole
            // screen; cap the sheet height so it reads as a bottom panel and stays scrollable.
            lp.height = Math.min(dp(desiredHeightDp),
                    Math.round(getResources().getDisplayMetrics().heightPixels * 0.8f));
            lp.gravity = Gravity.BOTTOM;
            w.setAttributes(lp);
            w.setDimAmount(0.46f);
            w.addFlags(WindowManager.LayoutParams.FLAG_DIM_BEHIND);
        } catch (Throwable ignored) {
        }
    }

    private void retryPageLoad() {
        if (webView == null || isFinishing() || isDestroyed()) return;
        if (!preflightPassed) {
            startCapabilityPreflight();
            return;
        }
        DiagLog.i("page", "retrying page load after preparation failure");
        toast(t("正在重试加载…"));
        pageFinished = false;
        try {
            webView.loadUrl(WebAssetServer.START_URL);
        } catch (Throwable t) {
            DiagLog.w("page", "retry load failed: " + t);
            toast(t("重试失败，请稍后再试"));
        }
    }

    // ------------------------------------------------------------------ WebView capability preflight (v1.6.9)

    private void clearPreflightTimeout() {
        if (preflightTimeout != null) {
            mainHandler.removeCallbacks(preflightTimeout);
            preflightTimeout = null;
        }
    }

    private void dismissCapabilityDialog() {
        if (capabilityDialog != null) {
            try { capabilityDialog.dismiss(); } catch (Throwable ignored) { }
            capabilityDialog = null;
        }
    }

    /** Loads the local capability probe before the real page; never trusts the probe as the app page. */
    private void startCapabilityPreflight() {
        if (webView == null || isFinishing() || isDestroyed()) return;
        clearPreflightTimeout();
        dismissCapabilityDialog();
        final int gen = ++preflightGeneration;
        preflightInProgress = true;
        preflightPassed = false;
        pageFinished = false;
        trustedPage = false;
        PackageInfo wp = null;
        try { wp = WebView.getCurrentWebViewPackage(); } catch (Throwable ignored) { }
        if (wp == null) {
            DiagLog.w("webview", "capability preflight: no WebView provider");
            handleCapabilityResult(gen, WebViewCapabilityPolicy.evaluate(
                    WebViewCapabilityPolicy.NATIVE_PROVIDER_MISSING, null));
            return;
        }
        DiagLog.i("webview", "capability preflight started; provider=" + wp.packageName + " " + wp.versionName);
        try {
            loadingBar.setVisibility(View.VISIBLE);
            webView.loadUrl(WebAssetServer.CAPABILITY_URL);
        } catch (Throwable t) {
            DiagLog.w("webview", "capability probe load failed: " + t);
            handleCapabilityResult(gen, WebViewCapabilityPolicy.evaluate(
                    WebViewCapabilityPolicy.NATIVE_PROBE_ERROR, null));
            return;
        }
        preflightTimeout = () -> {
            if (gen == preflightGeneration && preflightInProgress
                    && !isFinishing() && !isDestroyed()) {
                DiagLog.w("webview", "capability probe timed out");
                handleCapabilityResult(gen, WebViewCapabilityPolicy.evaluate(
                        WebViewCapabilityPolicy.NATIVE_TIMEOUT, null));
            }
        };
        mainHandler.postDelayed(preflightTimeout, CAPABILITY_PROBE_TIMEOUT_MS);
    }

    /** True when layout inflation failed because no usable WebView provider could be created. */
    private static boolean isWebViewInflationFailure(Throwable error) {
        Throwable t = error;
        for (int depth = 0; t != null && depth < 24; depth++, t = t.getCause()) {
            if (t.getClass().getName().contains("MissingWebViewPackageException")) return true;
            String message = t.getMessage();
            if (message != null && (message.contains("android.webkit.WebView")
                    || message.contains("Failed to create WebView"))) {
                return true;
            }
        }
        return false;
    }

    private void runCapabilityProbe(final int generation) {
        if (webView == null || generation != preflightGeneration || !preflightInProgress
                || isFinishing() || isDestroyed()) return;
        try {
            webView.evaluateJavascript(
                    "(window.__tinyasrCapabilityResult ? JSON.stringify(window.__tinyasrCapabilityResult) : '')",
                    value -> {
                        if (generation != preflightGeneration || !preflightInProgress
                                || isFinishing() || isDestroyed()) return;
                        Map<String, Boolean> features = parseCapabilityProbe(value);
                        int status = features == null
                                ? WebViewCapabilityPolicy.NATIVE_PROBE_ERROR
                                : WebViewCapabilityPolicy.NATIVE_OK;
                        handleCapabilityResult(generation, WebViewCapabilityPolicy.evaluate(status, features));
                    });
        } catch (Throwable t) {
            DiagLog.w("webview", "capability probe evaluate failed: " + t);
            handleCapabilityResult(generation, WebViewCapabilityPolicy.evaluate(
                    WebViewCapabilityPolicy.NATIVE_PROBE_ERROR, null));
        }
    }

    private Map<String, Boolean> parseCapabilityProbe(String raw) {
        if (raw == null) return null;
        String trimmed = raw.trim();
        if (trimmed.isEmpty() || "null".equals(trimmed)) return null;
        try {
            Object decoded = new JSONTokener(trimmed).nextValue();
            if (!(decoded instanceof String)) return null;
            String json = ((String) decoded).trim();
            if (json.isEmpty() || "null".equals(json)) return null;
            JSONObject object = new JSONObject(json);
            Map<String, Boolean> features = new HashMap<>();
            JSONArray names = object.names();
            if (names != null) {
                for (int i = 0; i < names.length(); i++) {
                    String key = names.optString(i, "");
                    if (!key.isEmpty()) features.put(key, object.optBoolean(key, false));
                }
            }
            return features.isEmpty() ? null : features;
        } catch (Throwable t) {
            DiagLog.w("webview", "capability probe result parse failed: " + t);
            return null;
        }
    }

    private void handleCapabilityResult(int generation, WebViewCapabilityPolicy.Result result) {
        if (generation != preflightGeneration || !preflightInProgress
                || isFinishing() || isDestroyed()) return;
        clearPreflightTimeout();
        preflightInProgress = false;
        if (result.blocked) {
            DiagLog.w("webview", "capability preflight blocked; reason=" + result.reason
                    + ", missing=" + result.missingRequired);
            showCapabilityDialog(result);
            return;
        }
        preflightPassed = true;
        DiagLog.i("webview", "capability preflight passed; optionalMissing=" + result.missingOptional);
        if (webView == null) return;
        try {
            pageFinished = false;
            trustedPage = false;
            webView.loadUrl(WebAssetServer.START_URL);
        } catch (Throwable t) {
            DiagLog.e("page", "cannot load main page after capability preflight", t);
            toast(t("页面加载失败，请重新打开应用"));
        }
    }

    private String capabilityProviderLabel() {
        try {
            PackageInfo wp = WebView.getCurrentWebViewPackage();
            if (wp != null) {
                return wp.packageName + " " + wp.versionName + " (" + wp.versionCode + ")";
            }
        } catch (Throwable ignored) { }
        return "";
    }

    private void showCapabilityDialog(WebViewCapabilityPolicy.Result result) {
        if (isFinishing() || isDestroyed()) return;
        if (loadingBar != null) loadingBar.setVisibility(View.GONE);
        StringBuilder msg = new StringBuilder();
        if (WebViewCapabilityPolicy.REASON_PROVIDER_MISSING.equals(result.reason)) {
            msg.append(t("未检测到可用的系统 WebView。请安装或启用 Android System WebView / Chrome 后重试。"));
        } else if (WebViewCapabilityPolicy.REASON_TIMEOUT.equals(result.reason)) {
            msg.append(t("检测系统 WebView 能力超时。请重试；若仍失败，请更新 Android System WebView / Chrome。"));
        } else if (WebViewCapabilityPolicy.REASON_PROBE_ERROR.equals(result.reason)) {
            msg.append(t("无法检测系统 WebView 能力。请重试；若仍失败，请更新 Android System WebView / Chrome。"));
        } else {
            msg.append(t("当前系统 WebView 缺少运行 TinyASR 所需的以下能力：")).append("\n");
            for (String key : result.missingRequired) msg.append("• ").append(key).append("\n");
            msg.append("\n").append(t("请更新 Android System WebView / Chrome 后重试。"));
        }
        String provider = capabilityProviderLabel();
        if (!provider.isEmpty()) {
            msg.append("\n\n").append(t("当前 WebView：")).append(provider);
        }
        AlertDialog dialog = new AlertDialog.Builder(this)
                .setTitle(t("WebView 兼容性检查未通过"))
                .setMessage(msg.toString())
                .setPositiveButton(t("重试"), (d, w) -> {
                    if (webView == null) recreate();
                    else startCapabilityPreflight();
                })
                .setNeutralButton(t("打开 WebView 设置"), (d, w) -> openWebViewSettings())
                .setNegativeButton(t("退出应用"), (d, w) -> finish())
                .setCancelable(false)
                .create();
        dialog.setOnDismissListener(d -> {
            if (capabilityDialog == d) capabilityDialog = null;
        });
        capabilityDialog = dialog;
        dialog.show();
        ensureAlertButtonPanelVisible(dialog);
    }

    private void openWebViewSettings() {
        try {
            startActivity(new Intent("android.settings.WEBVIEW_SETTINGS"));
            return;
        } catch (Throwable ignored) { }
        try {
            PackageInfo wp = WebView.getCurrentWebViewPackage();
            if (wp != null) {
                Intent intent = new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS);
                intent.setData(Uri.parse("package:" + wp.packageName));
                startActivity(intent);
                return;
            }
        } catch (Throwable ignored) { }
        try {
            Intent intent = new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS);
            intent.setData(Uri.parse("package:" + getPackageName()));
            startActivity(intent);
        } catch (Throwable t) {
            DiagLog.w("webview", "cannot open WebView settings: " + t);
            toast(t("无法打开系统设置，请手动更新 Android System WebView / Chrome"));
        }
    }

    private void openNetworkSettings() {
        try {
            startActivity(new Intent(Settings.ACTION_WIRELESS_SETTINGS));
        } catch (Throwable first) {
            try {
                startActivity(new Intent(Settings.ACTION_WIFI_SETTINGS));
            } catch (Throwable second) {
                DiagLog.w("ui", "cannot open network settings: " + second);
                toast(t("无法打开系统网络设置，请手动到系统设置中检查网络"));
            }
        }
    }

    private void showOfflineGuideDialog() {
        AlertDialog dialog = new AlertDialog.Builder(this)
                .setTitle(t("离线使用与网络说明"))
                .setMessage(t("【首次准备】\n")
                        + t("• 首次使用需要联网下载基础组件（约 6.2 MiB）和所选语言包（30–38 MiB）。\n")
                        + t("• 语言包只在需要时下载：自动检测到语种或手动选择语言后才会下载对应包。\n\n")
                        + t("【下载与存储】\n")
                        + t("• 下载前会检查可用空间：至少需要“模型大小 + 16 MiB”的安全余量，建议预留 100 MiB 以上。\n")
                        + t("• “菜单 → 下载与缓存”可查看进度、暂停/继续/取消，并设置仅 Wi‑Fi 下载与缓存上限。\n")
                        + t("• 若开启了“仅 Wi‑Fi 下载”，移动网络下不会下载模型。\n\n")
                        + t("【离线使用】\n")
                        + t("• 已下载的模型/组件可离线使用，重启应用后仍保留；无网络时无法下载新语言包或首次准备组件。\n")
                        + t("• 准备失败时，请切换网络后点“重试”；如仍失败，可在“菜单 → 诊断日志 → 保存”导出日志反馈。\n")
                        + t("• 隐私：语音识别与转写全部在本机完成，音频与转写文字不上传。") + "\n\n"
                        + t("可以尝试：\n")
                        + t("• 确认 Wi‑Fi 或移动网络可用，然后点“重试”重新加载页面\n")
                        + t("• 若开启了“仅 Wi‑Fi 下载”，请连接 Wi‑Fi，或到“菜单 → 下载与缓存”关闭该限制\n")
                        + t("• 清理存储空间（建议预留 100 MiB 以上）\n")
                        + t("• 已下载的模型可离线使用；无网络时仍可查看诊断日志并反馈\n\n"))
                .setPositiveButton(t("重试"), (d, w) -> {
                    lastPrepFailureKey = "";
                    retryPageLoad();
                })
                .setNegativeButton(t("关闭"), null)
                .show();
        applyBottomSheet(dialog, 460);
    }

    private void showModelsDialog() {
        final List<File> files = assetServer.cachedFiles();
        long total = 0;
        StringBuilder sb = new StringBuilder();
        if (files.isEmpty()) {
            sb.append(t("尚未下载任何模型或组件。\n\n"))
              .append(t("本应用安装包不内置模型：首次录音、选择语言或自动检测语种时，会按需下载需要的组件（VAD、语种识别、分段模型）和对应语言包，并缓存到应用私有目录，之后即可离线使用。\n\n"))
              .append(t("下载源：官方 Hugging Face 仓库（优先国内镜像 hf-mirror.com），失败时自动回退到其他官方源。"));
        } else {
            for (File f : files) {
                total += f.length();
                sb.append("• ").append(f.getName()).append("   ")
                  .append(String.format(Locale.US, "%.2f MiB", f.length() / 1048576.0)).append("\n");
            }
            sb.append(t("\n合计：")).append(String.format(Locale.US, "%.2f MiB", total / 1048576.0)).append(t("（")).append(files.size()).append(t(" 个文件）\n\n"))
              .append(t("以上文件位于应用私有存储。清除后下次使用会重新自动下载；当前页面已加载到内存的模型不受影响。"));
        }
        DiagLog.i("ui", "model cache dialog: files=" + files.size() + ", totalBytes=" + total);
        AlertDialog.Builder b = new AlertDialog.Builder(this)
                .setTitle(t("模型缓存"))
                .setMessage(sb.toString())
                .setNegativeButton(t("关闭"), null);
        if (!files.isEmpty()) {
            b.setPositiveButton(t("清除全部"), (d, w) -> confirmClearModels());
        }
        b.show();
    }

    private void confirmClearModels() {
        new AlertDialog.Builder(this)
                .setTitle(t("清除已下载的模型？"))
                .setMessage(t("清除后，下次录音或切换语言时需要重新联网下载。"))
                .setPositiveButton(t("确定清除"), (d, w) -> {
                    long freed = assetServer.clearCache();
                    DiagLog.i("ui", "model cache cleared; freedBytes=" + freed);
                    toast(t("已清除模型缓存，释放 ") + String.format(Locale.US, "%.2f", freed / 1048576.0) + " MiB");
                })
                .setNegativeButton(t("取消"), null)
                .show();
    }

    // ------------------------------------------------------------------ recording library (v1.4.0)

    private static final int WAV_CHUNK_BYTES = 512 * 1024;

    /** Result of asking the page for its in-memory recording. */
    private static final class WavInfo {
        int samples;
        int seconds;
        String lang = "";
    }

    /** Menu → 录音文件：list saved recordings with per-item actions. */
    private void showRecordingsDialog() {
        final java.util.List<RecordingStore.Recording> list = recordings.list();
        DiagLog.i("rec", "recording library opened; files=" + list.size() + ", totalBytes=" + recordings.totalBytes());
        String title = t("录音文件") + (list.isEmpty() ? "" : t("（") + list.size() + t("）"));
        AlertDialog.Builder b = new AlertDialog.Builder(this).setTitle(title);
        if (list.isEmpty()) {
            b.setMessage(t("还没有保存的录音。\n\n录音结束后点“保存本次录音”即可存为 WAV（") + recordings.dir().getAbsolutePath() + "）。\n"
                    + t("也可以在“录制与后台设置”里开启“录音结束后自动保存”。"));
            b.setPositiveButton(t("保存本次录音"), (d, w) -> saveCurrentRecording());
            b.setNegativeButton(t("关闭"), null);
            b.show();
            return;
        }
        final String[] items = new String[list.size()];
        for (int i = 0; i < list.size(); i++) {
            RecordingStore.Recording r = list.get(i);
            items[i] = r.displayName + "\n" + RecordingNaming.formatDuration(r.durationSec) + " · "
                    + r.sizeLabel() + (r.lang.isEmpty() ? "" : " · " + r.lang)
                    + (r.hasTimeline ? t(" · 含转写/时间轴") : (r.hasTranscript ? t(" · 含转写") : ""))
                    + (r.revisions.size() > 1 ? " · " + r.revisions.size() + t(" 个版本") : "");
        }
        b.setItems(items, (d, which) -> showRecordingActions(list.get(which)));
        b.setNeutralButton(t("保存本次录音"), (d, w) -> saveCurrentRecording());
        b.setPositiveButton(t("清理"), (d, w) -> confirmPruneRecordings());
        b.setNegativeButton(t("关闭"), null);
        AlertDialog dialog = b.show();
        ensureAlertButtonPanelVisible(dialog);
    }

    private void showRecordingActions(final RecordingStore.Recording r) {
        final ArrayList<String> list = new ArrayList<>();
        list.add(t("播放 / 时间轴"));
        list.add(t("重新转写（WAV）"));
        if (!r.revisions.isEmpty()) list.add(t("转写版本（") + r.revisions.size() + t("）"));
        list.add(t("分享录音（WAV）"));
        list.add(t("分享转写文本（.txt）"));
        if (r.hasTimeline) list.add(t("导出字幕（SRT / VTT）"));
        list.add(t("导出到“音乐/TinyASR”"));
        list.add(t("重命名"));
        list.add(t("删除"));
        final String[] actions = list.toArray(new String[0]);
        new AlertDialog.Builder(this)
                .setTitle(r.displayName)
                .setItems(actions, (d, which) -> {
                    String a = actions[which];
                    if (t("播放 / 时间轴").equals(a)) playRecording(r);
                    else if (t("重新转写（WAV）").equals(a)) startRetranscription(r);
                    else if (a.startsWith(t("转写版本（"))) showRecordingRevisions(r);
                    else if (t("分享录音（WAV）").equals(a)) shareRecording(r, false);
                    else if (t("分享转写文本（.txt）").equals(a)) shareRecording(r, true);
                    else if (t("导出字幕（SRT / VTT）").equals(a)) {
                        if (r.hasTimeline) showRecordingSubtitleChooser(r);
                        else toast(t("该录音没有时间轴数据（旧版本保存的录音不含此数据）"));
                    }
                    else if (t("导出到“音乐/TinyASR”").equals(a)) exportRecording(r);
                    else if (t("重命名").equals(a)) renameRecording(r);
                    else if (t("删除").equals(a)) confirmDeleteRecording(r);
                })
                .setNegativeButton(t("返回"), (d, w) -> showRecordingsDialog())
                .show();
    }


    // ------------------------------------------------------------------ transcript revisions / re-transcription (v1.5.0)

    /** Confirms and starts re-transcribing a saved WAV with the page's current language/model settings. */
    private void startRetranscription(final RecordingStore.Recording r) {
        if (recordingActive || (nativeMic != null && nativeMic.isRunning())) {
            toast(t("请先停止当前录音，再重新转写"));
            return;
        }
        if (retranscribing) {
            toast(t("正在重新转写，请稍候…"));
            return;
        }
        if (r == null || r.wav == null || !r.wav.isFile()) {
            toast(t("找不到该录音的 WAV 文件，无法重新转写"));
            return;
        }
        new AlertDialog.Builder(this)
                .setTitle(t("重新转写该录音？"))
                .setMessage(t("将用当前页面的语言/模型设置，在本机重新识别这段 WAV。\n\n")
                        + t("当前页面上的转写结果会被替换；识别结果会作为新的转写版本保存，旧版本与音频保留。"))
                .setPositiveButton(t("开始重新转写"), (d, w) -> beginRetranscription(r))
                .setNegativeButton(t("取消"), null)
                .show();
    }

    private void beginRetranscription(final RecordingStore.Recording r) {
        if (retranscribing || isFinishing() || isDestroyed()) return;
        if (webView == null) {
            toast(t("页面尚未就绪，请稍后重试"));
            return;
        }
        retranscribing = true;
        final AlertDialog progress = new AlertDialog.Builder(this)
                .setTitle(t("正在重新转写"))
                .setMessage(t("正在本机重新识别该录音…\n完成后会添加为新的转写版本（保留旧版本与音频）。"))
                .setCancelable(false)
                .create();
        retranscriptionProgress = progress;
        try {
            progress.show();
        } catch (Throwable t) {
            retranscribing = false;
            retranscriptionProgress = null;
            toast(t("无法显示进度窗口，请稍后重试"));
            return;
        }
        final long startedAt = System.currentTimeMillis();
        ioExecutor.execute(() -> {
            String err = null;
            long copied = 0;
            try {
                File tmp = new File(getCacheDir(), "shared_import.dat");
                copied = copyFile(r.wav, tmp);
            } catch (Throwable t) {
                err = String.valueOf(t.getMessage());
            }
            final String copyError = err;
            final long bytes = copied;
            mainHandler.post(() -> {
                if (!retranscribing || progress != retranscriptionProgress) return;
                if (isFinishing() || isDestroyed() || webView == null) {
                    finishRetranscription(progress);
                    return;
                }
                if (copyError != null) {
                    DiagLog.w("rec", "retranscription copy failed for " + r.wav.getName() + ": " + copyError);
                    finishRetranscription(progress);
                    showRetranscriptionError(t("无法读取该录音的 WAV 文件：") + copyError + t("\n旧版本未被修改。"));
                    return;
                }
                if (assetServer != null) assetServer.setSharedMime("audio/wav");
                DiagLog.i("rec", "retranscription started; file=" + r.wav.getName() + ", bytes=" + bytes);
                String js = "(function(){ try {"
                        + " window.__tinyasrLastTranscription = { state: 'busy', lang: '', text: '', timeline: null, error: '' };"
                        + " if (window.__tinyasrImportSharedFile) window.__tinyasrImportSharedFile('https://" + WebAssetServer.HOST + "/shared/import', "
                        + JSONObject.quote(r.wav.getName()) + ", 'audio/wav');"
                        + " return 'ok'; } catch (e) { return 'error'; } })()";
                webView.evaluateJavascript(js, null);
                mainHandler.postDelayed(() -> pollRetranscription(r, progress, startedAt), 300);
            });
        });
    }

    /** Polls the page's last file-transcription state until it reports done/error or times out. */
    private void pollRetranscription(final RecordingStore.Recording r, final AlertDialog progress, final long startedAt) {
        if (!retranscribing || progress != retranscriptionProgress) return;
        if (isFinishing() || isDestroyed() || webView == null) {
            finishRetranscription(progress);
            return;
        }
        if (System.currentTimeMillis() - startedAt > RETRANSCRIBE_TIMEOUT_MS) {
            failRetranscription(r, progress, t("重新转写超时（180 秒），请重试。\n旧版本未被修改。"));
            return;
        }
        webView.evaluateJavascript(
                "(window.__tinyasrGetLastTranscriptionEncoded ? window.__tinyasrGetLastTranscriptionEncoded() : '')",
                value -> {
                    if (!retranscribing || progress != retranscriptionProgress) return;
                    String json = decodeEncodedPageString(value);
                    JSONObject o = null;
                    if (json != null && !json.trim().isEmpty()) {
                        try { o = new JSONObject(json); } catch (Throwable ignored) { }
                    }
                    String state = o == null ? "" : o.optString("state", "");
                    if ("done".equals(state)) {
                        handleRetranscriptionDone(r, progress, o);
                    } else if ("error".equals(state)) {
                        String err = o.optString("error", "");
                        failRetranscription(r, progress, t("识别失败：") + (err == null || err.trim().isEmpty() ? t("未知错误") : err)
                                + t("\n旧版本未被修改。"));
                    } else {
                        mainHandler.postDelayed(() -> pollRetranscription(r, progress, startedAt), 300);
                    }
                });
    }

    private void handleRetranscriptionDone(RecordingStore.Recording r, AlertDialog progress, JSONObject o) {
        String text = o.optString("text", "");
        String lang = o.optString("lang", "");
        JSONArray flat = new JSONArray();
        try {
            JSONObject tl = o.optJSONObject("timeline");
            JSONArray ps = tl == null ? null : tl.optJSONArray("paragraphs");
            if (ps != null) {
                for (int i = 0; i < ps.length() && flat.length() < RecordingStore.MAX_SEGMENTS; i++) {
                    JSONObject p = ps.optJSONObject(i);
                    JSONArray segs = p == null ? null : p.optJSONArray("segments");
                    if (segs == null) continue;
                    for (int j = 0; j < segs.length() && flat.length() < RecordingStore.MAX_SEGMENTS; j++) {
                        JSONObject seg = segs.optJSONObject(j);
                        if (seg == null) continue;
                        String st = seg.optString("text", "");
                        if (st.trim().isEmpty()) continue;
                        JSONObject item = new JSONObject();
                        item.put("startMs", seg.optLong("startMs", 0));
                        item.put("endMs", seg.optLong("endMs", 0));
                        item.put("text", st);
                        flat.put(item);
                    }
                }
            }
        } catch (Throwable t) {
            DiagLog.w("rec", "cannot flatten retranscription timeline: " + t);
        }
        boolean hasText = text != null && !text.trim().isEmpty();
        if (!hasText && flat.length() == 0) {
            DiagLog.w("rec", "retranscription produced no text; file=" + r.wav.getName() + ", lang=" + lang);
            finishRetranscription(progress);
            showRetranscriptionError(t("没有识别到文字（录音可能为静音，或模型未就绪）。\n旧版本未被修改。"));
            return;
        }
        String segmentsJson = flat.length() > 0 ? flat.toString() : null;
        finishRetranscription(progress);
        boolean ok = recordings.addRevision(r, "retranscribe", lang, text, segmentsJson);
        if (!ok) {
            DiagLog.w("rec", "retranscription save failed; file=" + r.wav.getName());
            showRetranscriptionError(t("识别完成，但保存转写版本失败，请查看诊断日志。\n旧版本未被修改。"));
            return;
        }
        DiagLog.i("rec", "retranscription saved: file=" + r.wav.getName() + ", lang=" + lang
                + ", chars=" + (text == null ? 0 : text.length()) + ", segments=" + flat.length());
        toast(t("已添加转写版本（") + flat.length() + t(" 句 / ") + (text == null ? 0 : text.length()) + t(" 字）"));
        showRecordingsDialog();
    }

    private void failRetranscription(RecordingStore.Recording r, AlertDialog progress, String message) {
        finishRetranscription(progress);
        DiagLog.w("rec", "retranscription failed; file=" + (r == null ? "?" : r.wav.getName()) + ", reason=" + message);
        showRetranscriptionError(message);
    }

    private void finishRetranscription(AlertDialog progress) {
        retranscribing = false;
        if (retranscriptionProgress == progress) retranscriptionProgress = null;
        try {
            if (progress != null && progress.isShowing()) progress.dismiss();
        } catch (Throwable ignored) { }
    }

    private void showRetranscriptionError(String message) {
        if (isFinishing() || isDestroyed()) return;
        new AlertDialog.Builder(this)
                .setTitle(t("重新转写失败"))
                .setMessage(message)
                .setNegativeButton(t("关闭"), null)
                .show();
    }

    /** Lists transcript revisions; tap a non-current one to make it current, or delete all old versions. */
    private void showRecordingRevisions(final RecordingStore.Recording r) {
        if (r.revisions.isEmpty()) {
            toast(t("该录音还没有转写版本"));
            return;
        }
        final java.util.List<RecordingStore.Revision> revs = r.revisions;
        final int cur = r.currentRevision;
        final boolean more = revs.size() > 1;
        final String[] items = new String[revs.size() + (more ? 1 : 0)];
        SimpleDateFormat fmt = new SimpleDateFormat("MM-dd HH:mm", Locale.US);
        for (int i = 0; i < revs.size(); i++) {
            RecordingStore.Revision rev = revs.get(i);
            StringBuilder sb = new StringBuilder();
            sb.append(i == cur ? t("● 当前 · ") : "○ ");
            sb.append(fmt.format(new Date(rev.createdAt)));
            sb.append(" · ").append("retranscribe".equals(rev.source) ? t("重新转写") : t("录音时转写"));
            if (!rev.lang.isEmpty()) sb.append(" · ").append(rev.lang);
            sb.append(" · ").append(rev.charCount).append(t(" 字"));
            if (rev.segmentCount > 0) sb.append(" · ").append(rev.segmentCount).append(t(" 句"));
            items[i] = sb.toString();
        }
        if (more) items[revs.size()] = t("删除旧版本（保留当前）");
        new AlertDialog.Builder(this)
                .setTitle(t("转写版本（") + revs.size() + t("）· ") + r.displayName)
                .setItems(items, (d, which) -> {
                    if (more && which == revs.size()) {
                        confirmDeleteOldRevisions(r);
                        return;
                    }
                    if (which == cur) {
                        toast(t("已是当前版本"));
                        return;
                    }
                    if (recordings.setCurrentRevision(r, which)) {
                        DiagLog.i("rec", "revision switched via UI; file=" + r.wav.getName() + ", index=" + which + "/" + revs.size());
                        toast(t("已切换到该版本"));
                        showRecordingsDialog();
                    } else {
                        toast(t("切换版本失败，请查看诊断日志"));
                    }
                })
                .setNegativeButton(t("关闭"), null)
                .show();
    }

    private void confirmDeleteOldRevisions(final RecordingStore.Recording r) {
        final int old = Math.max(0, r.revisions.size() - 1);
        new AlertDialog.Builder(this)
                .setTitle(t("删除旧版本？"))
                .setMessage(t("将删除 ") + old + t(" 个旧转写版本，仅保留当前版本。音频与其他录音不受影响。"))
                .setPositiveButton(t("删除"), (d, w) -> {
                    int removed = recordings.deleteOldRevisions(r);
                    if (removed >= 0) {
                        DiagLog.i("rec", "old revisions deleted via UI; file=" + r.wav.getName() + ", removed=" + removed);
                        toast(t("已删除 ") + removed + t(" 个旧版本，仅保留当前版本"));
                        showRecordingsDialog();
                    } else {
                        toast(t("删除旧版本失败，请查看诊断日志"));
                    }
                })
                .setNegativeButton(t("取消"), null)
                .show();
    }

    /** Copies a local file, returning the number of bytes written. */
    private static long copyFile(File src, File dst) throws IOException {
        File parent = dst.getParentFile();
        if (parent != null && !parent.isDirectory()) {
            //noinspection ResultOfMethodCallIgnored
            parent.mkdirs();
        }
        long total = 0;
        try (InputStream in = new FileInputStream(src); FileOutputStream out = new FileOutputStream(dst, false)) {
            byte[] buf = new byte[128 * 1024];
            int n;
            while ((n = in.read(buf)) != -1) {
                out.write(buf, 0, n);
                total += n;
            }
        }
        return total;
    }

    /** v1.4.2: built-in player for a saved recording, with timeline rows that seek on click. */
    private void playRecording(final RecordingStore.Recording r) {
        if (playerDialog != null) {
            try { playerDialog.dismiss(); } catch (Throwable ignored) { }
        }
        releasePlayer();
        final java.util.List<SubtitleFormatter.Segment> segs = parseSegments(parseJsonArray(r.segmentsJson));
        playerSegments.clear();
        playerSegments.addAll(segs);
        playerActiveRow = -1;
        playerDurationMs = Math.max(1000, r.durationSec * 1000);

        int pad = dimenPx(R.dimen.space_18);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(pad, dimenPx(R.dimen.space_8), pad, dimenPx(R.dimen.space_4));

        playerPosition = new TextView(this);
        playerPosition.setTextColor(getColor(R.color.text));
        setTextSizeToken(playerPosition, R.dimen.type_title_small);
        playerPosition.setTypeface(Typeface.MONOSPACE);
        setUiText(playerPosition, "00:00 / " + SubtitleFormatter.clock(playerDurationMs));
        root.addView(playerPosition, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        playerSeek = new SeekBar(this);
        playerSeek.setMax(playerDurationMs);
        root.addView(playerSeek, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        playerSeek.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
            @Override public void onProgressChanged(SeekBar sb, int progress, boolean fromUser) {
                if (!fromUser) return;
                if (player != null) {
                    try { player.seekTo(progress); } catch (Throwable ignored) { }
                }
                updatePlayerPosition(progress);
            }
            @Override public void onStartTrackingTouch(SeekBar sb) { playerTracking = true; }
            @Override public void onStopTrackingTouch(SeekBar sb) {
                playerTracking = false;
                if (player != null && !player.isPlaying()) startPlayer();
            }
        });

        LinearLayout controls = new LinearLayout(this);
        controls.setOrientation(LinearLayout.HORIZONTAL);
        playerToggle = dialogButton(t("暂停"));
        setTextSizeToken(playerToggle, R.dimen.type_body);
        playerToggle.setPadding(dimenPx(R.dimen.space_10), dimenPx(R.dimen.space_8), dimenPx(R.dimen.space_10), dimenPx(R.dimen.space_8));
        playerToggle.setOnClickListener(v -> togglePlayer());
        controls.addView(playerToggle, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        root.addView(controls, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        if (segs.isEmpty()) {
            TextView hint = new TextView(this);
            hint.setText(t("该录音没有保存时间轴（旧版本录音，或录音时没有转写文本）。仍可播放、暂停与拖动进度；有转写后保存的新录音会在此显示逐句时间轴。"));
            setTextSizeToken(hint, R.dimen.type_label);
            hint.setTextColor(getColor(R.color.muted));
            hint.setPadding(0, dimenPx(R.dimen.space_10), 0, dimenPx(R.dimen.space_6));
            root.addView(hint, new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        } else {
            TextView hint = new TextView(this);
            setUiText(hint, t("时间轴 · 共 ") + segs.size() + t(" 句，点击句子从该处播放"));
            setTextSizeToken(hint, R.dimen.type_label);
            hint.setTextColor(getColor(R.color.muted));
            hint.setPadding(0, dimenPx(R.dimen.space_8), 0, dimenPx(R.dimen.space_4));
            root.addView(hint, new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

            LinearLayout rowsBox = new LinearLayout(this);
            rowsBox.setOrientation(LinearLayout.VERTICAL);
            for (int i = 0; i < segs.size(); i++) {
                final int index = i;
                SubtitleFormatter.Segment s = segs.get(i);
                final TextView row = new TextView(this);
                setUiText(row, SubtitleFormatter.clock(s.startMs) + " – " + SubtitleFormatter.clockEnd(s.startMs, s.endMs)
                        + "  " + s.text.replace('\n', ' '));
                setTextSizeToken(row, R.dimen.type_body);
                row.setTextColor(getColor(R.color.text));
                row.setLineSpacing(0f, 1.15f);
                row.setPadding(dimenPx(R.dimen.space_12), dimenPx(R.dimen.space_10), dimenPx(R.dimen.space_12), dimenPx(R.dimen.space_10));
                row.setBackgroundResource(R.drawable.bg_btn);
                row.setOnClickListener(v -> selectPlayerRow(index));
                LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                        ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
                lp.topMargin = dimenPx(R.dimen.space_6);
                rowsBox.addView(row, lp);
                playerRows.add(row);
            }
            playerScroll = new ScrollView(this);
            playerScroll.addView(rowsBox);
            int est = dimenPx(R.dimen.space_14) + segs.size() * dp(62);
            int maxH = Math.min(dp(320), getResources().getDisplayMetrics().heightPixels * 36 / 100);
            root.addView(playerScroll, new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT, Math.min(maxH, est)));
        }

        playerDialog = new AlertDialog.Builder(this)
                .setTitle(t("播放 · ") + r.displayName)
                .setView(root)
                .setNegativeButton(t("关闭"), null)
                .create();
        playerDialog.setOnDismissListener(d -> {
            DiagLog.i("rec", "player closed: " + r.wav.getName());
            releasePlayer();
        });
        playerDialog.show();
        openPlayer(r);
    }

    private void openPlayer(final RecordingStore.Recording r) {
        MediaPlayer mp = null;
        try {
            mp = new MediaPlayer();
            mp.setAudioAttributes(new AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_MEDIA)
                    .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                    .build());
            mp.setDataSource(this, RecordingProvider.uriFor(this, r.wav));
            mp.setOnCompletionListener(m -> {
                playerPlaying = false;
                if (playerToggle != null) playerToggle.setText(t("重新播放"));
                updatePlayerPosition(playerDurationMs);
                if (playerSeek != null) playerSeek.setProgress(playerDurationMs);
                DiagLog.i("rec", "player completed: " + r.wav.getName());
            });
            mp.setOnErrorListener((m, what, extra) -> {
                DiagLog.w("rec", "player error what=" + what + " extra=" + extra);
                toast(t("内置播放器播放失败（") + what + "/" + extra + t("）；可导出后用其他应用播放"));
                if (playerDialog != null) playerDialog.dismiss();
                return true;
            });
            mp.prepare();
            player = mp;
            int real = mp.getDuration();
            if (real > 0) {
                playerDurationMs = real;
                if (playerSeek != null) playerSeek.setMax(real);
            }
            DiagLog.i("rec", "player opened; file=" + r.wav.getName() + ", segments=" + playerSegments.size()
                    + ", durationMs=" + playerDurationMs + ", via=MediaPlayer");
            startPlayer();
        } catch (Throwable t) {
            if (mp != null && mp != player) {
                try { mp.release(); } catch (Throwable ignored) { }
            }
            DiagLog.e("rec", "built-in player failed for " + r.wav.getName(), t);
            toast(t("内置播放器不可用：") + t.getMessage() + t("；可导出后用其他应用播放"));
            if (playerDialog != null) playerDialog.dismiss();
        }
    }

    private void togglePlayer() {
        if (player == null) return;
        boolean playing;
        try { playing = player.isPlaying(); } catch (Throwable t) { playing = false; }
        if (playing) {
            pausePlayer();
        } else {
            try {
                int d = playerDurationMs, pos = player.getCurrentPosition();
                if (d > 0 && pos >= d - 60) player.seekTo(0);
            } catch (Throwable ignored) { }
            startPlayer();
        }
    }

    private void startPlayer() {
        if (player == null) return;
        try {
            player.start();
            playerPlaying = true;
            if (playerToggle != null) playerToggle.setText(t("暂停"));
            DiagLog.i("rec", "player playing at " + player.getCurrentPosition() + " ms");
        } catch (Throwable t) {
            DiagLog.w("rec", "player start failed: " + t);
            toast(t("无法播放：") + t.getMessage());
            return;
        }
        mainHandler.removeCallbacks(playerTick);
        mainHandler.post(playerTick);
    }

    private void pausePlayer() {
        if (player == null) return;
        try { if (player.isPlaying()) player.pause(); } catch (Throwable ignored) { }
        playerPlaying = false;
        if (playerToggle != null) playerToggle.setText(t("播放"));
        DiagLog.i("rec", "player paused at " + player.getCurrentPosition() + " ms");
    }

    private void selectPlayerRow(int index) {
        if (player == null || index < 0 || index >= playerSegments.size()) return;
        SubtitleFormatter.Segment s = playerSegments.get(index);
        try {
            player.seekTo((int) Math.min(Integer.MAX_VALUE, s.startMs));
            updatePlayerPosition((int) s.startMs);
            setActivePlayerRow(index);
            scrollPlayerRow(index);
            if (!player.isPlaying()) {
                player.start();
                playerPlaying = true;
                if (playerToggle != null) playerToggle.setText(t("暂停"));
                mainHandler.removeCallbacks(playerTick);
                mainHandler.post(playerTick);
            }
            DiagLog.i("rec", "player seek row=" + index + " at=" + s.startMs + " ms; playing=" + player.isPlaying());
        } catch (Throwable t) {
            DiagLog.w("rec", "player seek failed: " + t);
        }
    }

    private void updatePlayerPosition(int posMs) {
        if (playerPosition == null) return;
        int pos = Math.max(0, Math.min(posMs, playerDurationMs));
        setUiText(playerPosition, SubtitleFormatter.clock(pos) + " / " + SubtitleFormatter.clock(playerDurationMs));
    }

    private final Runnable playerTick = new Runnable() {
        @Override public void run() {
            if (player == null || playerDialog == null || !playerDialog.isShowing()) return;
            try {
                int pos = player.getCurrentPosition();
                if (!playerTracking && playerSeek != null) playerSeek.setProgress(Math.min(pos, playerSeek.getMax()));
                updatePlayerPosition(pos);
                highlightPlayerRow(pos);
                if (player.isPlaying()) mainHandler.postDelayed(this, 200);
            } catch (Throwable t) {
                DiagLog.w("rec", "player tick failed: " + t);
            }
        }
    };

    private void highlightPlayerRow(int posMs) {
        if (playerRows.isEmpty()) return;
        int active = -1;
        for (int i = 0; i < playerSegments.size(); i++) {
            if (posMs + 20 >= playerSegments.get(i).startMs) active = i;
            else break;
        }
        setActivePlayerRow(active);
    }

    private void setActivePlayerRow(int index) {
        if (index == playerActiveRow) return;
        if (playerActiveRow >= 0 && playerActiveRow < playerRows.size()) {
            TextView old = playerRows.get(playerActiveRow);
            old.setBackgroundResource(R.drawable.bg_btn);
            old.setTextColor(getColor(R.color.text));
        }
        playerActiveRow = index;
        try { DiagLog.i("rec", "player active row=" + index); } catch (Throwable ignored) { }
        if (index >= 0 && index < playerRows.size()) {
            TextView now = playerRows.get(index);
            now.setBackgroundResource(R.drawable.bg_btn_primary);
            now.setTextColor(getColor(R.color.on_accent));
            if (player != null) {
                try {
                    if (player.isPlaying()) scrollPlayerRow(index);
                } catch (Throwable ignored) { }
            }
        }
    }

    private void scrollPlayerRow(int index) {
        if (playerScroll == null || index < 0 || index >= playerRows.size()) return;
        final TextView row = playerRows.get(index);
        final ScrollView sv = playerScroll;
        sv.post(() -> {
            try { sv.smoothScrollTo(0, Math.max(0, row.getTop() - dimenPx(R.dimen.space_6))); } catch (Throwable ignored) { }
        });
    }

    private void releasePlayer() {
        mainHandler.removeCallbacks(playerTick);
        if (player != null) {
            try { if (player.isPlaying()) player.pause(); } catch (Throwable ignored) { }
            try { player.release(); } catch (Throwable ignored) { }
            player = null;
        }
        playerPlaying = false;
        playerTracking = false;
        playerDialog = null;
        playerPosition = null;
        playerToggle = null;
        playerSeek = null;
        playerScroll = null;
        playerRows.clear();
        playerSegments.clear();
        playerActiveRow = -1;
    }

    private void shareRecording(RecordingStore.Recording r, boolean transcript) {
        try {
            if (transcript && recordings.transcriptFile(r) == null) {
                toast(t("该录音没有保存转写文本"));
                return;
            }
            Intent i = recordings.shareIntent(r, transcript);
            startActivity(Intent.createChooser(i, transcript ? t("分享转写文本") : t("分享录音")));
            DiagLog.i("rec", "share recording " + r.wav.getName() + " transcript=" + transcript);
        } catch (Throwable t) {
            DiagLog.e("rec", "share failed", t);
            toast(t("分享失败：") + t.getMessage());
        }
    }

    private void exportRecording(final RecordingStore.Recording r) {
        toast(t("正在导出…"));
        ioExecutor.execute(() -> {
            final String msg = recordings.export(r);
            mainHandler.post(() -> {
                if (!isFinishing() && !isDestroyed()) toast(msg);
            });
        });
    }

    private void renameRecording(final RecordingStore.Recording r) {
        final EditText et = new EditText(this);
        et.setText(r.displayName);
        et.setSelection(et.getText().length());
        et.setHint(t("录音名称"));
        new AlertDialog.Builder(this)
                .setTitle(t("重命名录音"))
                .setView(et)
                .setPositiveButton(t("保存"), (d, w) -> {
                    String name = et.getText().toString();
                    if (recordings.rename(r, name)) {
                        toast(t("已重命名"));
                        showRecordingsDialog();
                    } else {
                        toast(t("名称不能为空"));
                    }
                })
                .setNegativeButton(t("取消"), null)
                .show();
    }

    private void confirmDeleteRecording(final RecordingStore.Recording r) {
        new AlertDialog.Builder(this)
                .setTitle(t("删除录音？"))
                .setMessage(r.displayName + "\n" + RecordingNaming.formatDuration(r.durationSec) + " · " + r.sizeLabel()
                        + t("\n\n删除后不可恢复（转写文本若已保存也会一并删除）。"))
                .setPositiveButton(t("删除"), (d, w) -> {
                    if (recordings.delete(r)) {
                        toast(t("已删除"));
                        showRecordingsDialog();
                    } else {
                        toast(t("删除失败"));
                    }
                })
                .setNegativeButton(t("取消"), null)
                .show();
    }

    private void confirmPruneRecordings() {
        final int[] options = {10, 50, 200, 0};
        String[] labels = {t("只保留最近 10 条"), t("只保留最近 50 条"), t("只保留最近 200 条"), t("删除全部录音")};
        new AlertDialog.Builder(this)
                .setTitle(t("清理录音"))
                .setItems(labels, (d, which) -> {
                    int removed;
                    if (options[which] == 0) {
                        removed = 0;
                        for (RecordingStore.Recording r : recordings.list()) if (recordings.delete(r)) removed++;
                    } else {
                        removed = recordings.pruneTo(options[which]);
                    }
                    toast(t("已删除 ") + removed + t(" 条录音"));
                    showRecordingsDialog();
                })
                .setNegativeButton(t("取消"), null)
                .show();
    }

    /** Asks the page for the in-memory recording and saves it as a WAV file (chunked transfer). */
    private void saveCurrentRecording() {
        if (savingRecording) {
            toast(t("正在保存，请稍候…"));
            return;
        }
        savingRecording = true;
        toast(t("正在保存录音…"));
        webView.evaluateJavascript("(window.__tinyasrRecordingMeta ? window.__tinyasrRecordingMeta() : '')", metaJson -> {
            final WavInfo info = new WavInfo();
            try {
                String raw = unquoteJsString(metaJson);
                JSONObject o = new JSONObject(raw);
                info.samples = o.optInt("samples", 0);
                info.seconds = o.optInt("seconds", 0);
                info.lang = o.optString("lang", "");
            } catch (Throwable ignored) { }
            if (info.samples <= 0) {
                savingRecording = false;
                toast(t("当前没有可保存的录音（请先录音）"));
                return;
            }
            webView.evaluateJavascript("(window.__tinyasrStartWavPrep ? window.__tinyasrStartWavPrep() : 'unsupported')", r -> {
                DiagLog.i("rec", "wav prep requested for " + info.samples + " samples (" + info.seconds + " s, "
                        + info.lang + ")");
                pollWavReady(info, 0);
            });
        });
    }

    private void pollWavReady(final WavInfo info, final int attempt) {
        if (attempt > 120) { // ~18 s
            savingRecording = false;
            toast(t("准备录音文件超时，请重试"));
            DiagLog.w("rec", "wav prep timed out");
            return;
        }
        webView.evaluateJavascript("(window.__tinyasrWavStatus ? window.__tinyasrWavStatus() : '')", statusJson -> {
            String state = "";
            int size = 0;
            try {
                JSONObject o = new JSONObject(unquoteJsString(statusJson));
                state = o.optString("state", "");
                size = o.optInt("size", 0);
            } catch (Throwable ignored) { }
            if ("ready".equals(state) && size > 0) {
                pullWavChunks(info, size);
            } else if ("error".equals(state) || "empty".equals(state) || "unsupported".equals(state)) {
                savingRecording = false;
                toast(t("无法读取录音数据（") + state + t("）"));
                DiagLog.w("rec", "wav prep state=" + state);
            } else {
                mainHandler.postDelayed(() -> pollWavReady(info, attempt + 1), 150);
            }
        });
    }

    private void pullWavChunks(final WavInfo info, final int totalSize) {
        ioExecutor.execute(() -> {
            final File target = recordings.newFile(System.currentTimeMillis(), info.lang, info.seconds);
            String failure = null;
            try (java.io.OutputStream out = new java.io.BufferedOutputStream(new java.io.FileOutputStream(target, false), 256 * 1024)) {
                int offset = 0;
                while (offset < totalSize) {
                    final int off = offset;
                    final int len = Math.min(WAV_CHUNK_BYTES, totalSize - offset);
                    final String[] holder = new String[1];
                    final Object lock = new Object();
                    final boolean[] done = new boolean[1];
                    webView.post(() -> webView.evaluateJavascript(
                            "(window.__tinyasrWavChunk ? window.__tinyasrWavChunk(" + off + "," + len + ") : '')",
                            value -> {
                                synchronized (lock) {
                                    holder[0] = value;
                                    done[0] = true;
                                    lock.notifyAll();
                                }
                            }));
                    synchronized (lock) {
                        long deadline = System.currentTimeMillis() + 8000;
                        while (!done[0]) {
                            long wait = deadline - System.currentTimeMillis();
                            if (wait <= 0) break;
                            try { lock.wait(Math.min(wait, 200)); } catch (InterruptedException ie) {
                                Thread.currentThread().interrupt();
                                break;
                            }
                        }
                    }
                    if (!done[0]) throw new IOException("chunk timeout at offset " + off);
                    byte[] bytes = decodeBase64Chunk(holder[0]);
                    if (bytes == null) throw new IOException("undecodable chunk at offset " + off);
                    if (bytes.length != len) throw new IOException("chunk size " + bytes.length + " != " + len + " at " + off);
                    out.write(bytes);
                    offset += len;
                }
            } catch (Throwable t) {
                failure = String.valueOf(t.getMessage());
                //noinspection ResultOfMethodCallIgnored
                target.delete();
                DiagLog.e("rec", "saving recording failed", t);
            }
            final String err = failure;
            mainHandler.post(() -> {
                savingRecording = false;
                webView.evaluateJavascript("(window.__tinyasrClearWav ? window.__tinyasrClearWav() : '')", null);
                if (err != null) {
                    toast(t("保存录音失败：") + err);
                    return;
                }
                recordings.writeMeta(target, RecordingNaming.buildFileName(System.currentTimeMillis(), info.lang, info.seconds)
                        .replace(RecordingNaming.EXT, ""), info.lang, info.seconds, currentTranscriptOrNull(),
                        currentTimelineJsonOrNull());
                {
                    final int keep = AppSettings.recordingKeepCount(this);
                    if (keep > 0) recordings.pruneTo(keep);
                }
                DiagLog.i("rec", "recording saved: " + target.getName() + " (" + target.length() + " bytes)");
                toast(t("已保存录音：") + RecordingNaming.formatSize(target.length()));
                showRecordingsDialog();
            });
        });
    }

    /** Reads the finalized transcript (used to embed it in the recording metadata); null when empty. */
    private String currentTranscriptOrNull() {
        // fetchTranscript is async; for the metadata we accept the last known plain text if cheaply available.
        try {
            final String[] holder = new String[1];
            final Object lock = new Object();
            final boolean[] done = new boolean[1];
            webView.post(() -> webView.evaluateJavascript(
                    "(window.__tinyasrGetTextEncoded ? window.__tinyasrGetTextEncoded() : '')",
                    value -> {
                        synchronized (lock) {
                            holder[0] = value;
                            done[0] = true;
                            lock.notifyAll();
                        }
                    }));
            synchronized (lock) {
                long deadline = System.currentTimeMillis() + 2000;
                while (!done[0]) {
                    long wait = deadline - System.currentTimeMillis();
                    if (wait <= 0) break;
                    try { lock.wait(Math.min(wait, 100)); } catch (InterruptedException ie) { break; }
                }
            }
            String encoded = unquoteJsString(holder[0]);
            if (encoded == null || encoded.isEmpty() || "null".equals(encoded)) return null;
            String text = java.net.URLDecoder.decode(encoded, "UTF-8");
            return text.trim().isEmpty() ? null : text;
        } catch (Throwable t) {
            return null;
        }
    }

    /** The page returns JSON/base64 wrapped in a JS string literal; unwrap and unescape it. */
    private static String unquoteJsString(String value) {
        if (value == null || "null".equals(value)) return "";
        String v = value;
        if (v.length() >= 2 && v.startsWith("\"") && v.endsWith("\"")) {
            v = v.substring(1, v.length() - 1);
        }
        return v.replace("\\\"", "\"").replace("\\\\", "\\").replace("\\n", "\n").replace("\\/", "/");
    }

    private static byte[] decodeBase64Chunk(String jsValue) {
        try {
            String b64 = unquoteJsString(jsValue);
            if (b64 == null || b64.isEmpty()) return null;
            return android.util.Base64.decode(b64, android.util.Base64.DEFAULT);
        } catch (Throwable t) {
            return null;
        }
    }

    /** Called from the page after a user-stopped recording (auto-save is opt-in). */
    // ------------------------------------------------------------------ transcript timeline (v1.4.1)

    /** Decodes a page helper that returns encodeURIComponent(JSON). */
    private static String decodeEncodedPageString(String jsValue) {
        String encoded = unquoteJsString(jsValue);
        if (encoded == null || encoded.isEmpty() || "null".equals(encoded)) return "";
        try {
            return URLDecoder.decode(encoded, "UTF-8");
        } catch (Throwable t) {
            return "";
        }
    }

    /** Parses the page timeline JSON: paragraphs, each a list of timed segments. */
    private static java.util.List<java.util.List<SubtitleFormatter.Segment>> parseTimeline(String json) {
        java.util.List<java.util.List<SubtitleFormatter.Segment>> out = new java.util.ArrayList<>();
        try {
            if (json == null || json.trim().isEmpty()) return out;
            JSONObject root = new JSONObject(json);
            JSONArray paras = root.optJSONArray("paragraphs");
            if (paras == null) return out;
            for (int i = 0; i < paras.length(); i++) {
                JSONObject p = paras.optJSONObject(i);
                if (p == null) continue;
                java.util.List<SubtitleFormatter.Segment> segs = parseSegments(p.optJSONArray("segments"));
                if (!segs.isEmpty()) out.add(segs);
            }
        } catch (Throwable t) {
            DiagLog.w("timeline", "cannot parse timeline: " + t);
        }
        return out;
    }

    private static java.util.List<SubtitleFormatter.Segment> parseSegments(JSONArray arr) {
        java.util.List<SubtitleFormatter.Segment> out = new java.util.ArrayList<>();
        if (arr == null) return out;
        for (int i = 0; i < arr.length(); i++) {
            JSONObject o = arr.optJSONObject(i);
            if (o == null) continue;
            String text = o.optString("text", "");
            if (text.trim().isEmpty()) continue;
            out.add(new SubtitleFormatter.Segment(o.optLong("startMs", 0), o.optLong("endMs", 0), text));
        }
        return out;
    }

    /** Menu → 转写时间轴: copy timestamped text or export SRT/VTT for the current (last) page segment. */
    private void showTimelineMenu() {
        webView.evaluateJavascript("(window.__tinyasrGetTimelineEncoded ? window.__tinyasrGetTimelineEncoded() : '')", value -> {
            final java.util.List<java.util.List<SubtitleFormatter.Segment>> paras =
                    parseTimeline(decodeEncodedPageString(value));
            int count = 0;
            for (java.util.List<SubtitleFormatter.Segment> p : paras) count += p.size();
            final int total = count;
            DiagLog.i("timeline", "timeline menu; paragraphs=" + paras.size() + ", segments=" + total);
            if (total == 0) {
                toast(t("还没有可导出的转写时间轴，请先录音或选择音频转写"));
                return;
            }
            final java.util.List<SubtitleFormatter.Segment> current = paras.get(paras.size() - 1);
            String title = t("转写时间轴 · ") + total + t(" 句") + (paras.size() > 1 ? " / " + paras.size() + t(" 个片段") : "");
            final String[] items = {
                    t("复制带时间轴文本（全部片段）"),
                    t("导出 SRT 字幕（当前片段，") + current.size() + t(" 句）"),
                    t("导出 VTT 字幕（当前片段，") + current.size() + t(" 句）"),
                    t("分享字幕…（SRT / VTT 文本或文件）"),
                    t("导出全部片段字幕 ZIP（") + paras.size() + t(" 个片段）"),
                    t("导出合并字幕 SRT（按片段顺序累加）")
            };
            new AlertDialog.Builder(this)
                    .setTitle(title)
                    .setItems(items, (d, which) -> {
                        if (which == 0) {
                            StringBuilder sb = new StringBuilder();
                            for (java.util.List<SubtitleFormatter.Segment> p : paras) {
                                String s = SubtitleFormatter.taggedText(p);
                                if (s.isEmpty()) continue;
                                if (sb.length() > 0) sb.append("\n\n");
                                sb.append(s);
                            }
                            if (sb.length() == 0) {
                                toast(t("没有可复制的时间轴文本"));
                                return;
                            }
                            copyToClipboard(sb.toString(), t("带时间轴文本"));
                            DiagLog.i("timeline", "copied timed text; paragraphs=" + paras.size() + ", segments=" + total);
                        } else if (which == 1 || which == 2) {
                            exportSubtitle(current, which == 2, null);
                        } else if (which == 3) {
                            showSubtitleShareChooser(current, null);
                        } else if (which == 4) {
                            exportSubtitleZip(paras);
                        } else {
                            exportMergedSrt(paras);
                        }
                    })
                    .setNegativeButton(t("关闭"), null)
                    .show();
        });
    }

    /** Recording library: subtitles for a saved recording, built from the timeline stored in its sidecar. */
    private void showRecordingSubtitleChooser(final RecordingStore.Recording r) {
        final java.util.List<SubtitleFormatter.Segment> segs = parseSegments(parseJsonArray(r.segmentsJson));
        if (segs.isEmpty()) {
            toast(t("该录音没有可用的时间轴数据（旧版本保存的录音无此数据）"));
            return;
        }
        final String[] items = {
                t("复制带时间轴文本"),
                t("导出 SRT 字幕（") + segs.size() + t(" 句）"),
                t("导出 VTT 字幕（") + segs.size() + t(" 句）"),
                t("分享字幕…（SRT / VTT 文本或文件）")
        };
        new AlertDialog.Builder(this)
                .setTitle(t("字幕 · ") + r.displayName)
                .setItems(items, (d, which) -> {
                    if (which == 0) {
                        String s = SubtitleFormatter.taggedText(segs);
                        if (s.isEmpty()) {
                            toast(t("没有可复制的时间轴文本"));
                            return;
                        }
                        copyToClipboard(s, t("带时间轴文本"));
                        DiagLog.i("timeline", "copied recording timed text; file=" + r.wav.getName()
                                + ", segments=" + segs.size());
                    } else if (which == 1 || which == 2) {
                        exportSubtitle(segs, which == 2, r.displayName);
                    } else {
                        showSubtitleShareChooser(segs, r.displayName);
                    }
                })
                .setNegativeButton(t("取消"), null)
                .show();
    }

    /** v1.5.0: choose text or file (.srt/.vtt) sharing for the current subtitle segment list. */
    private void showSubtitleShareChooser(final java.util.List<SubtitleFormatter.Segment> segs, final String baseName) {
        final String[] items = {
                t("分享 SRT 字幕文本"),
                t("分享 VTT 字幕文本"),
                t("分享 SRT 字幕文件（.srt）"),
                t("分享 VTT 字幕文件（.vtt）")
        };
        new AlertDialog.Builder(this)
                .setTitle(t("分享字幕") + (baseName == null ? "" : " · " + baseName))
                .setItems(items, (d, which) -> {
                    if (which == 0) shareSubtitleText(segs, false, baseName);
                    else if (which == 1) shareSubtitleText(segs, true, baseName);
                    else if (which == 2) shareSubtitleFile(segs, false, baseName);
                    else shareSubtitleFile(segs, true, baseName);
                })
                .setNegativeButton(t("取消"), null)
                .show();
    }

    /** Writes a temporary .srt/.vtt into cache/subtitles and shares it as a content URI (read-only grant). */
    private void shareSubtitleFile(final java.util.List<SubtitleFormatter.Segment> segments, final boolean vtt, final String baseName) {
        final String content = vtt ? SubtitleFormatter.toVtt(segments) : SubtitleFormatter.toSrt(segments);
        if (content.isEmpty()) {
            toast(t("没有可分享的字幕内容"));
            return;
        }
        final String name = subtitleFileName(baseName, vtt ? ".vtt" : ".srt");
        try {
            final File file = new File(RecordingProvider.subtitleDir(this), name);
            try (FileOutputStream out = new FileOutputStream(file, false)) {
                out.write(content.getBytes(StandardCharsets.UTF_8));
            }
            final Uri uri = RecordingProvider.subtitleUriFor(this, file);
            final Intent i = new Intent(Intent.ACTION_SEND);
            i.setType(vtt ? "text/vtt" : "application/x-subrip");
            i.putExtra(Intent.EXTRA_STREAM, uri);
            i.putExtra(Intent.EXTRA_SUBJECT, name);
            i.setClipData(ClipData.newRawUri(name, uri));
            i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
            try {
                startActivity(Intent.createChooser(i, vtt ? t("分享 VTT 字幕文件") : t("分享 SRT 字幕文件")));
            } catch (ActivityNotFoundException noApp) {
                DiagLog.w("timeline", "no app accepts subtitle file share (" + name + "); falling back to text");
                shareSubtitleText(segments, vtt, baseName);
                return;
            }
            DiagLog.i("timeline", "shared subtitle file: " + name + " (" + content.getBytes(StandardCharsets.UTF_8).length
                    + " bytes, cues=" + segments.size() + ") path=" + file.getAbsolutePath());
        } catch (Throwable t) {
            DiagLog.e("timeline", "share subtitle file failed", t);
            toast(t("分享字幕文件失败：") + t.getMessage());
        }
    }

    /** Writes one ZIP with part-NN.srt and part-NN.vtt per non-empty paragraph plus a README.txt. */
    private void exportSubtitleZip(final java.util.List<java.util.List<SubtitleFormatter.Segment>> paras) {
        int parts = 0;
        for (java.util.List<SubtitleFormatter.Segment> p : paras) {
            if (p != null && !p.isEmpty()) parts++;
        }
        if (parts == 0) {
            toast(t("没有可导出的字幕内容"));
            return;
        }
        final String name = "tinyasr-" + new SimpleDateFormat("yyyyMMdd-HHmmss", Locale.US).format(new Date()) + "-subtitles.zip";
        toast(t("正在导出全部片段字幕…"));
        ioExecutor.execute(() -> {
            String msg;
            try {
                ByteArrayOutputStream bos = new ByteArrayOutputStream();
                ZipOutputStream zos = new ZipOutputStream(bos, StandardCharsets.UTF_8);
                int idx = 0;
                int cues = 0;
                for (java.util.List<SubtitleFormatter.Segment> p : paras) {
                    if (p == null || p.isEmpty()) continue;
                    idx++;
                    String base = String.format(Locale.US, "part-%02d", idx);
                    putZipEntry(zos, base + ".srt", SubtitleFormatter.toSrt(p));
                    putZipEntry(zos, base + ".vtt", SubtitleFormatter.toVtt(p));
                    cues += p.size();
                }
                StringBuilder readme = new StringBuilder();
                readme.append(t("TinyASR 全部片段字幕包\n\n"));
                readme.append(t("片段数：")).append(idx).append(t("；字幕条目（句）：")).append(cues).append("\n");
                readme.append(t("每个非空片段提供 part-NN.srt 与 part-NN.vtt（UTF-8）。\n"));
                readme.append(t("每个片段的时间从 00:00 开始，与各自的音频对应（未做跨片段合并）。\n"));
                readme.append(t("如需把多个片段按顺序拼成一条时间轴，请使用应用内“导出合并字幕 SRT”（片段间隔 500 ms）。\n"));
                putZipEntry(zos, "README.txt", readme.toString());
                zos.close();
                byte[] data = bos.toByteArray();
                msg = writePublicBytes(name, "application/zip", data, t("字幕包"));
                DiagLog.i("timeline", "subtitle zip " + (msg.startsWith(t("已导出")) ? "ok" : "failed") + ": " + name
                        + " (" + data.length + " bytes, paragraphs=" + idx + ", cues=" + cues + ") -> " + msg);
            } catch (Throwable t) {
                DiagLog.e("timeline", "subtitle zip export failed", t);
                msg = t("导出字幕包失败：") + t.getMessage();
            }
            final String outMsg = msg;
            mainHandler.post(() -> {
                if (!isFinishing() && !isDestroyed()) toast(outMsg);
            });
        });
    }

    private static void putZipEntry(ZipOutputStream zos, String name, String text) throws IOException {
        zos.putNextEntry(new ZipEntry(name));
        zos.write(text.getBytes(StandardCharsets.UTF_8));
        zos.closeEntry();
    }

    /** Merges all page paragraphs into one SRT timeline (each paragraph starts after the previous end + 500 ms). */
    private void exportMergedSrt(final java.util.List<java.util.List<SubtitleFormatter.Segment>> paras) {
        final java.util.List<SubtitleFormatter.Segment> merged = SubtitleFormatter.mergeWithOffsets(paras, 500);
        final String content = SubtitleFormatter.toSrt(merged);
        if (content.isEmpty()) {
            toast(t("没有可合并的字幕内容"));
            return;
        }
        final String name = "tinyasr-" + new SimpleDateFormat("yyyyMMdd-HHmmss", Locale.US).format(new Date()) + "-merged.srt";
        toast(t("正在导出合并字幕…"));
        ioExecutor.execute(() -> {
            final String msg = writePublicText(name, "application/x-subrip", content);
            DiagLog.i("timeline", "merged subtitle " + (msg.startsWith(t("已导出")) ? "ok" : "failed") + ": " + name
                    + " (" + content.getBytes(StandardCharsets.UTF_8).length + " bytes, cues=" + merged.size()
                    + ", paragraphs=" + paras.size() + ") -> " + msg);
            mainHandler.post(() -> {
                if (!isFinishing() && !isDestroyed()) toast(msg);
            });
        });
    }

    private static JSONArray parseJsonArray(String json) {
        if (json == null || json.trim().isEmpty()) return null;
        try {
            return new JSONArray(json);
        } catch (Throwable t) {
            return null;
        }
    }

    /**
     * Writes subtitle text to Download/TinyASR. baseName is null for page results (timestamped name),
     * or the recording's display name for library exports.
     */
    private void exportSubtitle(final java.util.List<SubtitleFormatter.Segment> segments, final boolean vtt, final String baseName) {
        final String content = vtt ? SubtitleFormatter.toVtt(segments) : SubtitleFormatter.toSrt(segments);
        if (content.isEmpty()) {
            toast(t("没有可导出的字幕内容"));
            return;
        }
        final String mime = vtt ? "text/vtt" : "application/x-subrip";
        final String name = subtitleFileName(baseName, vtt ? ".vtt" : ".srt");
        toast(t("正在导出字幕…"));
        ioExecutor.execute(() -> {
            final String msg = writePublicText(name, mime, content);
            DiagLog.i("timeline", "subtitle export " + (msg.startsWith(t("已导出")) ? "ok" : "failed") + ": " + name
                    + " (" + content.getBytes(StandardCharsets.UTF_8).length + " bytes, cues=" + segments.size() + ") -> " + msg);
            mainHandler.post(() -> {
                if (!isFinishing() && !isDestroyed()) toast(msg);
            });
        });
    }

    private static String subtitleFileName(String baseName, String ext) {
        String safeBase = (baseName == null || baseName.trim().isEmpty())
                ? "tinyasr-" + new SimpleDateFormat("yyyyMMdd-HHmmss", Locale.US).format(new Date())
                : RecordingNaming.sanitizeDisplayName(baseName);
        return (safeBase.isEmpty() ? "tinyasr-" + System.currentTimeMillis() : safeBase) + ext;
    }

    /** Shares SRT/VTT text through the system share sheet (plain text, no file or permission needed). */
    private void shareSubtitleText(final java.util.List<SubtitleFormatter.Segment> segments, final boolean vtt, final String baseName) {
        final String content = vtt ? SubtitleFormatter.toVtt(segments) : SubtitleFormatter.toSrt(segments);
        if (content.isEmpty()) {
            toast(t("没有可分享的字幕内容"));
            return;
        }
        final String name = subtitleFileName(baseName, vtt ? ".vtt" : ".srt");
        try {
            Intent i = new Intent(Intent.ACTION_SEND);
            i.setType("text/plain");
            i.putExtra(Intent.EXTRA_SUBJECT, name);
            i.putExtra(Intent.EXTRA_TEXT, content);
            startActivity(Intent.createChooser(i, vtt ? t("分享 VTT 字幕文本") : t("分享 SRT 字幕文本")));
            DiagLog.i("timeline", "shared subtitle text: " + name + " ("
                    + content.getBytes(StandardCharsets.UTF_8).length + " bytes, cues=" + segments.size() + ")");
        } catch (Throwable t) {
            DiagLog.e("timeline", "share subtitle failed", t);
            toast(t("分享字幕失败：") + t.getMessage());
        }
    }

    /** Writes text to public Download/TinyASR (MediaStore on API 29+) or the app-specific external Downloads dir. */
    private String writePublicText(String name, String mime, String text) {
        return writePublicBytes(name, mime, text.getBytes(StandardCharsets.UTF_8), t("字幕"));
    }

    /**
     * Writes bytes to public Download/TinyASR (MediaStore on API 29+) or the app-specific external Downloads dir.
     * {@code label} is used in the user-facing success/failure message (e.g. 字幕 / 字幕包).
     */
    private String writePublicBytes(String name, String mime, byte[] data, String label) {
        if (Build.VERSION.SDK_INT >= 29) {
            try {
                ContentValues values = new ContentValues();
                values.put(MediaStore.MediaColumns.DISPLAY_NAME, name);
                values.put(MediaStore.MediaColumns.MIME_TYPE, mime);
                values.put(MediaStore.MediaColumns.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS + "/TinyASR");
                Uri uri = getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, values);
                if (uri == null) throw new IOException("MediaStore insert returned null");
                try (java.io.OutputStream os = getContentResolver().openOutputStream(uri)) {
                    if (os == null) throw new IOException("openOutputStream returned null");
                    os.write(data);
                }
                return t("已导出") + label + t("：下载/TinyASR/") + name;
            } catch (Throwable t) {
                DiagLog.w("timeline", "MediaStore subtitle export failed: " + t);
            }
        }
        try {
            File base = getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS);
            if (base == null) base = new File(getFilesDir(), "subtitles");
            File dir = new File(base, "TinyASR");
            if (!dir.isDirectory()) {
                //noinspection ResultOfMethodCallIgnored
                dir.mkdirs();
            }
            File f = new File(dir, name);
            try (java.io.FileOutputStream out = new java.io.FileOutputStream(f)) {
                out.write(data);
            }
            return t("已导出") + label + t("：") + f.getAbsolutePath();
        } catch (Throwable t) {
            DiagLog.e("timeline", "subtitle export failed", t);
            return t("导出") + label + t("失败：") + t.getMessage();
        }
    }

    /** The timeline of the current recording (its last page paragraph) as a JSON array, or null. */
    private String currentTimelineJsonOrNull() {
        try {
            final String[] holder = new String[1];
            final Object lock = new Object();
            final boolean[] done = new boolean[1];
            webView.post(() -> webView.evaluateJavascript(
                    "(window.__tinyasrRecordingTimelineEncoded ? window.__tinyasrRecordingTimelineEncoded() : '')",
                    value -> {
                        synchronized (lock) {
                            holder[0] = value;
                            done[0] = true;
                            lock.notifyAll();
                        }
                    }));
            synchronized (lock) {
                long deadline = System.currentTimeMillis() + 2000;
                while (!done[0]) {
                    long wait = deadline - System.currentTimeMillis();
                    if (wait <= 0) break;
                    try {
                        lock.wait(Math.min(wait, 100));
                    } catch (InterruptedException ie) {
                        break;
                    }
                }
            }
            JSONArray arr = parseJsonArray(decodeEncodedPageString(holder[0]));
            if (arr == null || arr.length() == 0) return null;
            return arr.toString();
        } catch (Throwable t) {
            DiagLog.w("timeline", "current timeline read failed: " + t);
            return null;
        }
    }

    private void onRecordingFinishedInPage() {
        if (!AppSettings.autoSaveRecording(this)) {
            DiagLog.i("rec", "recording finished; auto-save is off");
            return;
        }
        DiagLog.i("rec", "recording finished; auto-save is on -> saving");
        mainHandler.post(this::saveCurrentRecording);
    }

    // ------------------------------------------------------------------ diagnostics dialog

    // ------------------------------------------------------------------ settings

    private void loadSettings() {
        try {
            bgPolicy = AppSettings.backgroundPolicy(this);
        } catch (Throwable t) {
            bgPolicy = AppSettings.BG_STOP;
        }
        DiagLog.i("app", "background recording policy = " + bgPolicy
                + ", wifiOnly=" + AppSettings.wifiOnly(this)
                + ", cacheQuotaMb=" + AppSettings.cacheQuotaMb(this));
    }

    private void saveBackgroundPolicy(String policy) {
        bgPolicy = AppSettings.BG_CONTINUE.equals(policy) ? AppSettings.BG_CONTINUE : AppSettings.BG_STOP;
        try {
            getSharedPreferences("settings", MODE_PRIVATE).edit()
                    .putString(AppSettings.KEY_BG_POLICY, bgPolicy).apply();
        } catch (Throwable t) {
            DiagLog.w("app", "cannot save background policy: " + t);
        }
        DiagLog.i("app", "background recording policy set to " + bgPolicy);
    }

    /** Header "菜单": one place for diagnostics, feature/update info, recording settings and licenses. */
    private static final class MenuRow {
        final String title;
        final String subtitle;
        final int iconRes;
        final int action;

        MenuRow(String sectionTitle) {
            this.iconRes = 0;
            this.title = sectionTitle;
            this.subtitle = null;
            this.action = -1;
        }

        MenuRow(int iconRes, String title, String subtitle, int action) {
            this.iconRes = iconRes;
            this.title = title;
            this.subtitle = subtitle;
            this.action = action;
        }

        boolean isHeader() {
            return action < 0;
        }
    }

    /** v1.8.29: grouped two-line rows with section headers and icons, shown in AlertDialog's list. */
    private final class MenuAdapter extends BaseAdapter {
        private final List<MenuRow> rows;

        MenuAdapter(List<MenuRow> rows) {
            this.rows = rows;
        }

        @Override
        public int getCount() {
            return rows.size();
        }

        @Override
        public Object getItem(int position) {
            return rows.get(position);
        }

        @Override
        public long getItemId(int position) {
            return position;
        }

        @Override
        public int getViewTypeCount() {
            return 2;
        }

        @Override
        public int getItemViewType(int position) {
            return rows.get(position).isHeader() ? 0 : 1;
        }

        @Override
        public boolean areAllItemsEnabled() {
            return false;
        }

        @Override
        public boolean isEnabled(int position) {
            return !rows.get(position).isHeader();
        }

        @Override
        public View getView(int position, View convertView, ViewGroup parent) {
            MenuRow row = rows.get(position);
            LayoutInflater inflater = LayoutInflater.from(MainActivity.this);
            if (row.isHeader()) {
                View view = inflater.inflate(R.layout.item_menu_section, parent, false);
                ((TextView) view.findViewById(R.id.menu_section)).setText(row.title);
                return view;
            }
            View view = inflater.inflate(R.layout.item_menu_row, parent, false);
            ImageView icon = view.findViewById(R.id.menu_item_icon);
            icon.setImageResource(row.iconRes);
            ((TextView) view.findViewById(android.R.id.text1)).setText(row.title);
            TextView subtitle = view.findViewById(android.R.id.text2);
            subtitle.setText(row.subtitle);
            return view;
        }
    }

    private void showMenuDialog() {
        final boolean ctxSet = AppSettings.hasRecognitionContext(this);
        final List<MenuRow> rows = new ArrayList<>();
        rows.add(new MenuRow(t("功能与数据")));
        rows.add(new MenuRow(R.drawable.ic_menu_features, t("功能与更新"),
                t("版本说明、功能清单与更新信息"), 0));
        rows.add(new MenuRow(R.drawable.ic_menu_download, t("下载与缓存"),
                t("模型进度、暂停、存储限额"), 1));
        rows.add(new MenuRow(R.drawable.ic_menu_recordings, t("录音文件"),
                t("保存、播放、分享与导出"), 2));
        rows.add(new MenuRow(R.drawable.ic_timeline, t("转写时间轴"),
                t("复制带时间文本，导出 SRT / VTT"), 3));
        rows.add(new MenuRow(R.drawable.ic_menu_settings, t("录制与后台设置"),
                t("后台继续录音、通知与权限"), 4));
        rows.add(new MenuRow(t("工具与隐私")));
        rows.add(new MenuRow(R.drawable.ic_menu_shield, t("隐私与安全"),
                t("敏感模式，隐藏最近任务预览"), 5));
        rows.add(new MenuRow(R.drawable.ic_menu_history, t("页面转写历史"),
                t("仅本机、默认关闭；可开启或清空"), 6));
        rows.add(new MenuRow(R.drawable.ic_menu_log, t("诊断日志"),
                t("搜索、筛选、下载或分享诊断包"), 7));
        rows.add(new MenuRow(R.drawable.ic_edit, t("识别上下文") + (ctxSet ? t(" · 已设置") : ""),
                t("热词、术语与偏置强度；仅本机"), 8));
        rows.add(new MenuRow(R.drawable.ic_menu_license, t("开源许可与声明"),
                t("GPL、第三方组件、修改说明与隐私"), 9));
        rows.add(new MenuRow(R.drawable.ic_menu_policy, t("隐私政策"),
                t("本机处理、日志与网络说明"), 10));
        rows.add(new MenuRow(t("界面与提示")));
        rows.add(new MenuRow(R.drawable.ic_menu_language, t("界面语言"),
                t("跟随系统 / 简体中文 / English"), 11));
        rows.add(new MenuRow(R.drawable.ic_menu_theme, t("外观主题"),
                t("跟随系统 / 浅色 / 深色"), 12));
        rows.add(new MenuRow(R.drawable.ic_menu_guide, t("分屏与折叠屏使用提示"),
                t("分屏、小窗与大字体使用说明"), 13));
        final MenuAdapter adapter = new MenuAdapter(rows);
        AlertDialog dialog = new AlertDialog.Builder(this)
                .setTitle(t("菜单 · ") + getAppVersionName())
                .setAdapter(adapter, (d, which) -> {
                    Object item = adapter.getItem(which);
                    if (item instanceof MenuRow && !((MenuRow) item).isHeader()) {
                        handleMenuAction(((MenuRow) item).action);
                    }
                })
                .setNegativeButton(t("关闭"), null)
                .create();
        dialog.setOnShowListener(d -> {
            Window w = dialog.getWindow();
            if (w != null) {
                w.setBackgroundDrawableResource(R.drawable.bg_menu_dialog);
                applyCardDialogWidth(w);
                w.getDecorView().post(() -> applyCardDialogWidth(w));
            }
            ListView list = dialog.getListView();
            if (list != null) {
                list.setDivider(null);
                list.setDividerHeight(0);
                list.setClipToPadding(false);
            }
            ensureAlertButtonPanelVisible(dialog);
        });
        dialog.show();
    }

    /**
     * v1.8.29: on displays with a size override the Activity's resource metrics can report the
     * smaller physical size while the window is actually larger; use the larger of the two widths
     * and cap the card at 560dp. The call is repeated after layout so AlertDialog's own sizing
     * cannot replace it.
     */
    private void applyCardDialogWidth(Window w) {
        if (w == null) return;
        android.util.DisplayMetrics dm = getResources().getDisplayMetrics();
        int screenWidth = dm.widthPixels;
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            Rect bounds = getWindowManager().getMaximumWindowMetrics().getBounds();
            if (bounds.width() > screenWidth) screenWidth = bounds.width();
        }
        int width = Math.min(Math.round(560f * dm.density), Math.round(screenWidth * 0.94f));
        WindowManager.LayoutParams lp = w.getAttributes();
        if (lp.width != width) {
            lp.width = width;
            w.setAttributes(lp);
        }
    }

    private void handleMenuAction(int which) {
        switch (which) {
            case 0: showFeatureAndUpdateDialog(); break;
            case 1: showDownloadManagerDialog(); break;
            case 2: showRecordingsDialog(); break;
            case 3: showTimelineMenu(); break;
            case 4: showRecordingSettingsDialog(); break;
            case 5: showPrivacySecurityDialog(); break;
            case 6: showPageHistoryDialog(); break;
            case 7: showLogsDialog(); break;
            case 8: showRecognitionContextDialog(); break;
            case 9: showLicenseChooser(); break;
            case 10: showTextAssetDialog(t("隐私政策"), docAsset("PRIVACY")); break;
            case 11: showLanguageDialog(); break;
            case 12: showThemeDialog(); break;
            case 13: showAdaptiveGuideStep(0); break;
            default: break;
        }
    }

    /** v1.8.7: page-level transcript history (local only, off by default, up to 5 entries in the page). */
    private void showPageHistoryDialog() {
        final boolean enabled = AppSettings.pageHistoryEnabled(this);
        AlertDialog dialog = new AlertDialog.Builder(this)
                .setTitle(t("页面转写历史（仅本机）"))
                .setMessage(enabled
                        ? t("页面转写历史已开启。每条仅保存时间、语种、文本与时间轴，不保存音频；仅保存在本机，最多保留 5 条。关闭后已有记录不会自动删除。")
                        : t("页面转写历史已关闭。已有记录仍保留在本机，可在菜单中查看或清空。"))
                .setPositiveButton(enabled ? t("关闭") : t("开启"), (d, w) -> {
                    final boolean next = !enabled;
                    AppSettings.setPageHistoryEnabled(this, next);
                    applyPageHistoryEnabled(next);
                    DiagLog.i("ui", "page history " + (next ? "enabled" : "disabled"));
                    toast(next ? t("已开启页面转写历史（仅本机）") : t("已关闭页面转写历史，已有记录保留"));
                })
                .setNeutralButton(t("清空历史"), (d, w) -> confirmClearPageHistory())
                .setNegativeButton(t("取消"), null)
                .show();
        ensureAlertButtonPanelVisible(dialog);
    }

    private void confirmClearPageHistory() {
        new AlertDialog.Builder(this)
                .setTitle(t("清空页面历史？"))
                .setMessage(t("确定清空全部页面转写历史？此操作不可恢复。这些记录仅保存在本机。"))
                .setPositiveButton(t("清空"), (d, w) -> {
                    clearPageHistory();
                    toast(t("历史已清空"));
                })
                .setNegativeButton(t("取消"), null)
                .show();
    }

    private void applyPageHistoryEnabled(final boolean enabled) {
        final WebView w = webView;
        if (w == null) return;
        w.post(() -> {
            try {
                w.evaluateJavascript("try { if (window.__tinyasrSetPageHistoryEnabled) window.__tinyasrSetPageHistoryEnabled("
                        + (enabled ? "true" : "false") + "); } catch (e) {}", null);
            } catch (Throwable ex) {
                DiagLog.w("ui", "cannot sync page history setting: " + ex);
            }
        });
    }

    private void clearPageHistory() {
        final WebView w = webView;
        if (w == null) return;
        w.post(() -> {
            try {
                w.evaluateJavascript("try { if (window.__tinyasrClearPageHistory) window.__tinyasrClearPageHistory(); } catch (e) {}", null);
            } catch (Throwable ex) {
                DiagLog.w("ui", "cannot clear page history: " + ex);
            }
        });
    }

    /**
     * v1.6.1: interface language. "Follow system" detects the system language (Chinese -> zh,
     * any other language -> English); a manual choice overrides it until changed again.
     */
    private void showLanguageDialog() {
        final String[] values = {UiLocale.AUTO, UiLocale.ZH, UiLocale.EN};
        final String[] labels = {
                t("跟随系统"),
                t("简体中文"),
                "English"
        };
        String pref = AppSettings.uiLanguage(this);
        int checked = 0;
        for (int i = 0; i < values.length; i++) {
            if (values[i].equals(pref)) { checked = i; break; }
        }
        AlertDialog dialog = new AlertDialog.Builder(this)
                .setTitle(t("界面语言"))
                .setSingleChoiceItems(labels, checked, (d, which) -> {
                    d.dismiss();
                    applyUiLanguage(values[which]);
                })
                .setNegativeButton(t("取消"), null)
                .create();
        dialog.show();
        styleAppDialog(dialog);
    }

    private void applyUiLanguage(final String value) {
        if (value.equals(AppSettings.uiLanguage(this))) return;
        if (recordingActive) {
            Toast.makeText(this, t("请先停止录音再切换界面语言"), Toast.LENGTH_SHORT).show();
            return;
        }
        if (retranscribing) {
            Toast.makeText(this, t("正在重新转写，请稍后切换界面语言"), Toast.LENGTH_SHORT).show();
            return;
        }
        if (assetServer != null && assetServer.hasActiveDownloads()) {
            Toast.makeText(this, t("请等待模型下载完成后再切换界面语言"), Toast.LENGTH_SHORT).show();
            return;
        }
        AlertDialog dialog = new AlertDialog.Builder(this)
                .setTitle(t("切换界面语言？"))
                .setMessage(t("切换后将重新加载界面，当前页面未保存的转写结果会丢失。"))
                .setPositiveButton(t("确认切换"), (d, which) -> {
                    AppSettings.setUiLanguage(this, value);
                    String lang = UiText.resolve(value, UiLocale.systemLanguage(this));
                    UiText.setLanguage(lang);
                    DiagLog.i("ui", "interface language changed to " + lang + " (pref=" + value + ")");
                    recreate();
                })
                .setNegativeButton(t("取消"), null)
                .create();
        dialog.show();
        styleAppDialog(dialog);
    }

    /**
     * v1.8.26: explicit appearance theme. "auto" follows the system; light/dark override the night mode
     * for this Activity and its WebView. Changing it reloads the page, so confirm like the language flow.
     */
    private void showThemeDialog() {
        final String[] values = {AppSettings.THEME_AUTO, AppSettings.THEME_LIGHT, AppSettings.THEME_DARK};
        final String[] labels = {t("跟随系统"), t("浅色主题"), t("深色主题")};
        String pref = AppSettings.themeMode(this);
        int checked = 0;
        for (int i = 0; i < values.length; i++) {
            if (values[i].equals(pref)) { checked = i; break; }
        }
        AlertDialog dialog = new AlertDialog.Builder(this)
                .setTitle(t("外观主题"))
                .setSingleChoiceItems(labels, checked, (d, which) -> {
                    d.dismiss();
                    applyThemeMode(values[which]);
                })
                .setNegativeButton(t("取消"), null)
                .create();
        dialog.show();
        styleAppDialog(dialog);
    }

    private void applyThemeMode(final String value) {
        if (value.equals(AppSettings.themeMode(this))) return;
        if (recordingActive) {
            Toast.makeText(this, t("请先停止录音再切换外观主题"), Toast.LENGTH_SHORT).show();
            return;
        }
        if (retranscribing) {
            Toast.makeText(this, t("正在重新转写，请稍后切换外观主题"), Toast.LENGTH_SHORT).show();
            return;
        }
        if (assetServer != null && assetServer.hasActiveDownloads()) {
            Toast.makeText(this, t("请等待模型下载完成后再切换外观主题"), Toast.LENGTH_SHORT).show();
            return;
        }
        AlertDialog dialog = new AlertDialog.Builder(this)
                .setTitle(t("切换外观主题？"))
                .setMessage(t("切换后将重新加载界面，当前页面未保存的转写结果会丢失。"))
                .setPositiveButton(t("确认切换"), (d, which) -> {
                    AppSettings.setThemeMode(this, value);
                    DiagLog.i("ui", "theme mode changed to " + value);
                    recreate();
                })
                .setNegativeButton(t("取消"), null)
                .create();
        dialog.show();
        styleAppDialog(dialog);
    }

    /**
     * v1.5.1: recognition context (hotwords / terms). Stored only in local SharedPreferences and read by
     * the bundled page at the next start / replay / file engine call; never uploaded.
     */
    private void showRecognitionContextDialog() {
        final LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        int pad = dimenPx(R.dimen.space_18);
        root.setPadding(pad, dimenPx(R.dimen.space_8), pad, dimenPx(R.dimen.space_4));

        TextView hint = new TextView(this);
        setUiText(hint, t("识别上下文仅在本机参与识别，不会上传。\n")
                + t("• 关键词/人名/术语：优先级最高，可用空格或换行分隔\n")
                + t("• 补充说明：主题、背景、专有表达等\n")
                + t("• 相关文本：标题、字幕、常用句子等\n")
                + t("保存后对下一次录音、语言切换后的重放以及文件转写/重新转写生效；空内容即不启用偏置。"));
        setTextSizeToken(hint, R.dimen.type_label);
        hint.setTextColor(getColor(R.color.muted));
        root.addView(hint, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        final EditText titleEt = addContextField(root, t("关键词 / 人名 / 术语（最高优先级）"),
                t("例如：TinyASR、专有名词、联系人名"), AppSettings.contextTitle(this), AppSettings.CTX_TITLE_MAX, 2);
        final EditText descEt = addContextField(root, t("补充说明"),
                t("例如：主题、背景、说话人身份"), AppSettings.contextDescription(this), AppSettings.CTX_DESCRIPTION_MAX, 2);
        final EditText capEt = addContextField(root, t("相关文本"),
                t("例如：标题、字幕、常用句子"), AppSettings.contextCaption(this), AppSettings.CTX_CAPTION_MAX, 3);
        final EditText scoreEt = addContextField(root, t("偏置强度（0.5–3.0，默认 1.5）"),
                t("默认 1.5"), String.valueOf(AppSettings.contextScore(this)), 4, 1);
        scoreEt.setInputType(InputType.TYPE_CLASS_NUMBER | InputType.TYPE_NUMBER_FLAG_DECIMAL);
        scoreEt.setSingleLine(true);

        ScrollView sv = new ScrollView(this);
        sv.addView(root);
        final AlertDialog dialog = new AlertDialog.Builder(this)
                .setTitle(t("识别上下文（热词 / 术语）"))
                .setView(sv)
                .setPositiveButton(t("保存"), null)
                .setNeutralButton(t("清空已保存"), null)
                .setNegativeButton(t("取消"), null)
                .create();
        dialog.show();
        ensureAlertButtonPanelVisible(dialog);
        dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(v -> {
            float score;
            try {
                score = Float.parseFloat(scoreEt.getText().toString().trim().replace(',', '.'));
            } catch (Throwable t) {
                score = -1f;
            }
            if (!(score >= AppSettings.CTX_SCORE_MIN) || score > AppSettings.CTX_SCORE_MAX) {
                toast(t("偏置强度请输入 0.5–3.0 之间的数字"));
                scoreEt.requestFocus();
                return;
            }
            AppSettings.setRecognitionContext(this, titleEt.getText().toString(), descEt.getText().toString(),
                    capEt.getText().toString(), score);
            DiagLog.i("ctx", "recognition context saved; titleChars=" + AppSettings.contextTitle(this).length()
                    + ", descriptionChars=" + AppSettings.contextDescription(this).length()
                    + ", captionChars=" + AppSettings.contextCaption(this).length()
                    + ", score=" + AppSettings.contextScore(this));
            toast(AppSettings.hasRecognitionContext(this)
                    ? t("已保存识别上下文（仅本机生效，下次识别起生效）")
                    : t("已清空识别上下文（不启用偏置）"));
            dialog.dismiss();
        });
        dialog.getButton(AlertDialog.BUTTON_NEUTRAL).setOnClickListener(v -> {
            AppSettings.clearRecognitionContext(this);
            DiagLog.i("ctx", "recognition context cleared");
            toast(t("已清空识别上下文"));
            dialog.dismiss();
        });
    }

    private EditText addContextField(LinearLayout root, String label, String hint, String value, int maxLen, int minLines) {
        TextView lv = new TextView(this);
        lv.setText(label);
        setTextSizeToken(lv, R.dimen.type_label);
        lv.setTextColor(getColor(R.color.text));
        lv.setPadding(0, dimenPx(R.dimen.space_10), 0, dimenPx(R.dimen.space_2));
        root.addView(lv, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        EditText et = new EditText(this);
        et.setHint(hint);
        et.setText(value == null ? "" : value);
        et.setFilters(new InputFilter[] { new InputFilter.LengthFilter(maxLen) });
        et.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_MULTI_LINE | InputType.TYPE_TEXT_FLAG_CAP_SENTENCES);
        et.setGravity(Gravity.TOP | Gravity.START);
        et.setMinLines(Math.max(1, minLines));
        et.setMaxLines(Math.max(2, minLines + 2));
        setTextSizeToken(et, R.dimen.type_body);
        root.addView(et, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        return et;
    }

    /**
     * v1.2.1: the changelog is also the app's feature documentation. Shows the current version, a short
     * feature summary, then lets the user open the bundled CHANGELOG (which is the single source of truth
     * for both "what the app can do" and "what changed in each version").
     */
    private void showFeatureAndUpdateDialog() {
        DiagLog.i("ui", "feature & update dialog opened");
        final String[] items = {
                t("版本更新信息（CHANGELOG：各版本新增/修复）"),
                t("功能清单（本应用能做什么）"),
                t("后台录音说明（切后台暂停还是继续）")
        };
        new AlertDialog.Builder(this)
                .setTitle(t("功能与更新 · ") + getAppVersionName())
                .setItems(items, (d, which) -> {
                    if (which == 0) showChangelogDialog();
                    else if (which == 1) showFeatureListDialog();
                    else showBackgroundBehaviorDocDialog();
                })
                .setNegativeButton(t("关闭"), null)
                .show();
    }

    private void showFeatureListDialog() {
        String features = t("当前版本 ") + getAppVersionName() + t(" 提供：\n\n")
                + t("【语音转写】\n")
                + t("• 实时录音转写：流式出字，停止后完整上下文二次解码\n")
                + t("• 自动检测语言：说话过程中识别语种并自动切换/下载对应语言包\n")
                + t("• 手动选择语言：37 个可选语言包（覆盖 75 种语言及变体）\n")
                + t("• 音频/视频文件转写：系统文件选择器导入，本机解码转写\n")
                + t("• 分享导入：其他应用“分享”音频/视频到本应用即自动转写\n")
                + t("• 识别上下文（v1.5.1）：可填关键词/人名/术语、补充说明、相关文本与偏置强度（0.5–3.0）；仅在本机参与识别，不上传；空内容不启用偏置\n")
                + t("• 保存后对下一次录音、语言切换后的重放以及文件转写/重新转写生效\n\n")
                + t("【结果使用】\n")
                + t("• 一键复制转写（含段落，Android 13+ 标记为敏感内容）\n")
                + t("• 文本工具弹窗：查找定位、编辑/粘贴、复制、保存为 TXT 与分享文本\n")
                + t("• 结果字数统计、点击文字回放录音位置\n\n")
                + t("【录音文件】\n")
                + t("• 录音可保存为 WAV（默认手动保存；“录音文件设置”可开启停止后自动保存）\n")
                + t("• 录音库：内置播放器（逐句时间轴、点击跳句、高亮当前句）、重新转写已保存 WAV、转写版本（保留最近 10 个，可切换/删除旧版本）、分享 WAV / 转写文本（.txt）、导出到“音乐/TinyASR”、重命名、删除、清理\n")
                + t("• 录音默认只在内存中；只有保存或开启自动保存后才写入应用私有目录，可随时删除\n\n")
                + t("【时间轴与字幕】\n")
                + t("• 转写结果按句显示开始–结束时间，点击时间或文字可从该处回放，播放时高亮当前句并自动滚动\n")
                + t("• 底部“时间轴”或菜单“转写时间轴”：复制带时间轴文本、导出到“下载/TinyASR”、分享 SRT / VTT 字幕文本或文件（.srt/.vtt）\n")
                + t("• 多片段：导出全部片段字幕 ZIP（每片段 SRT+VTT）或按片段顺序累加的合并 SRT\n")
                + t("• 保存的录音同时记录其时间轴与转写版本，可在“录音文件”中内置播放、逐句跳转、重新转写，并导出 / 分享字幕\n\n")
                + t("【体验与隐私】\n")
                + t("• 录音计时与输入电平、深色模式、48dp 触控按钮\n")
                + t("• 录音时默认保持屏幕常亮，可在“录制与后台设置”关闭\n")
                + t("• 音频焦点保护：来电/闹钟/其他应用打断时自动停止\n")
                + t("• 耳机拔出自动停止录音\n")
                + t("• 切后台策略可选：停止录音（默认）或前台服务继续录音\n")
                + t("• 可选敏感模式（v1.8.2，默认关闭）：禁止截屏、录屏与最近任务预览\n")
                + t("• 语音识别与转写全部在本机完成，音频与文字不上传\n\n")
                + t("【模型与诊断】\n")
                + t("• APK 不内置模型：按需下载 + 固定版本 + SHA-256 校验 + 缓存复用\n")
                + t("• 下载管理：进度/取消/暂停/继续/断点续传、下载前剩余空间检查、仅 Wi‑Fi、缓存配额（v1.6.0）\n")
                + t("• 模型缓存查看/清除、诊断日志搜索/筛选/复制/下载/分享/清空\n")
                + t("• 开源许可、第三方组件通知、隐私政策、版本更新信息应用内可查");
        new AlertDialog.Builder(this)
                .setTitle(t("功能清单"))
                .setMessage(features)
                .setPositiveButton(t("查看版本更新信息"), (d, w) -> showChangelogDialog())
                .setNegativeButton(t("关闭"), null)
                .show();
    }

    private void showBackgroundBehaviorDocDialog() {
        diagBackgroundBehaviorLog();
        new AlertDialog.Builder(this)
                .setTitle(t("后台录音说明"))
                .setMessage(backgroundBehaviorExplanation())
                .setPositiveButton(t("去设置"), (d, w) -> showRecordingSettingsDialog())
                .setNegativeButton(t("关闭"), null)
                .show();
    }

    private String backgroundBehaviorExplanation() {
        return t("录音（尤其是语音转写）在应用切到后台后如何处理，取决于下面的设置：\n\n")
                + t("【停止录音（默认）】\n")
                + t("• 切到后台/锁屏时立即停止采集并释放麦克风，界面提示“应用进入后台，已停止录音”。\n")
                + t("• 已转写的文字保留；返回应用后点“开始录音”可继续追加，不会重复已有内容。\n")
                + t("• 录音时默认保持屏幕常亮（可在“录制与后台设置”关闭）。\n")
                + t("• 最省电、隐私风险最低；缺点是不能锁屏后继续录入。\n\n")
                + t("【继续录音（前台服务）】\n")
                + t("• 切到后台后仍继续录音与识别，状态栏显示常驻通知（可一键“停止录音”）。\n")
                + t("• 需要系统允许通知；Android 14+ 使用 microphone 类型前台服务。\n")
                + t("• 更适合长时间录音（会议/讲座）；更耗电，且麦克风处于占用状态。\n\n")
                + t("【自动停止的情况（两种模式都会生效）】\n")
                + t("• 来电、闹钟、其他应用播放音频（音频焦点被抢占）\n")
                + t("• 拔出耳机/音频路由变化\n")
                + t("• 用户手动点“停止”或通知里的“停止录音”\n\n")
                + t("说明：由于 WebView 与原生录音都在本进程内，切后台继续录音必须依赖前台服务；")
                + t("部分定制系统（如鸿蒙/卓易通）可能限制后台麦克风，此时建议使用默认的“停止录音”。\n\n")
                + t("当前设置：") + (AppSettings.BG_CONTINUE.equals(bgPolicy) ? t("继续录音（前台服务）") : t("停止录音（默认）"));
    }

    private void showRecordingSettingsDialog() {
        final String[] labels = {
                t("停止录音（默认，切回后点开始录音继续）"),
                t("继续录音（前台服务 + 常驻通知，后台持续转写）")
        };
        int checked = AppSettings.BG_CONTINUE.equals(bgPolicy) ? 1 : 0;
        final boolean keepScreenOn = AppSettings.keepScreenOn(this);
        final String[] items = {
                (checked == 0 ? "✓ " : "   ") + labels[0],
                (checked == 1 ? "✓ " : "   ") + labels[1],
                t("录音时保持屏幕常亮：") + (keepScreenOn ? t("开") : t("关")),
                t("通知权限：") + notificationPermissionStatusLabel() + t("（点按管理）"),
                t("录音文件设置…")
        };
        AlertDialog dialog = new AlertDialog.Builder(this)
                .setTitle(t("录制与后台设置"))
                .setItems(items, (d, which) -> {
                    if (which == 0 || which == 1) {
                        String policy = which == 1 ? AppSettings.BG_CONTINUE : AppSettings.BG_STOP;
                        saveBackgroundPolicy(policy);
                        if (AppSettings.BG_CONTINUE.equals(policy)) {
                            ensureNotificationPermission();
                        } else {
                            BackgroundRecordingService.stop(this);
                        }
                        toast(t("已设置：") + labels[which]);
                        d.dismiss();
                    } else if (which == 2) {
                        boolean now = !AppSettings.keepScreenOn(this);
                        AppSettings.setKeepScreenOn(this, now);
                        applyRecordingKeepScreenOn();
                        DiagLog.i("ui", "keep screen on while recording = " + now);
                        toast(t("录音时保持屏幕常亮：") + (now ? t("开") : t("关")));
                        d.dismiss();
                        showRecordingSettingsDialog();
                    } else if (which == 3) {
                        d.dismiss();
                        manageNotificationPermission();
                    } else {
                        d.dismiss();
                        showRecordingFileSettings();
                    }
                })
                .setNegativeButton(t("关闭"), null)
                .create();
        dialog.show();
        styleAppDialog(dialog);
        ListView settingsList = dialog.getListView();
        if (settingsList != null) {
            int hpad = dimenPx(R.dimen.space_20) + dimenPx(R.dimen.space_4);
            settingsList.setPadding(hpad, 0, hpad, dimenPx(R.dimen.space_4));
            settingsList.setClipToPadding(false);
        }
    }

    /** v1.4.0: recording-library settings (auto-save + how many to keep). */
    private void showRecordingFileSettings() {
        final boolean auto = AppSettings.autoSaveRecording(this);
        final String[] items = {
                t("录音结束后自动保存：") + (auto ? t("开") : t("关")),
                t("保留条数：") + (AppSettings.recordingKeepCount(this) == 0
                        ? t("不限") : AppSettings.recordingKeepCount(this) + t(" 条")),
                t("立即保存本次录音"),
                t("打开录音文件列表")
        };
        // A vertical list of buttons in a custom view. (An AlertDialog cannot show setMessage and
        // setItems at the same time: the message replaces the list, which hid these options.)
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        int pad = dimenPx(R.dimen.space_20);
        box.setPadding(pad, dimenPx(R.dimen.space_4), pad, dimenPx(R.dimen.space_4));
        TextView msg = new TextView(this);
        msg.setText(t("默认不自动保存：录音只存在于内存，退出即丢弃。开启后每次停止录音会另存为 WAV（约 32 KB/秒）。"));
        setTextSizeToken(msg, R.dimen.type_label);
        msg.setTextColor(getColor(R.color.text));
        box.addView(msg, new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT));

        final AlertDialog[] holder = new AlertDialog[1];
        for (int i = 0; i < items.length; i++) {
            final int which = i;
            final Button row = new Button(this);
            row.setText(items[i]);
            row.setAllCaps(false);
            setTextSizeToken(row, R.dimen.type_title_small);
            row.setTextColor(getColor(R.color.text));
            row.setGravity(Gravity.START | Gravity.CENTER_VERTICAL);
            row.setBackgroundResource(R.drawable.bg_btn);
            row.setPadding(dimenPx(R.dimen.space_16), 0, dimenPx(R.dimen.space_16), 0);
            row.setOnClickListener(v -> {
                switch (which) {
                    case 0:
                        boolean now = !AppSettings.autoSaveRecording(this);
                        AppSettings.setAutoSaveRecording(this, now);
                        DiagLog.i("rec", "auto-save recording = " + now);
                        toast(t("录音结束后自动保存：") + (now ? t("开") : t("关")));
                        if (holder[0] != null) holder[0].dismiss();
                        showRecordingFileSettings();
                        break;
                    case 1:
                        if (holder[0] != null) holder[0].dismiss();
                        showKeepCountChooser();
                        break;
                    case 2:
                        if (holder[0] != null) holder[0].dismiss();
                        saveCurrentRecording();
                        break;
                    default:
                        if (holder[0] != null) holder[0].dismiss();
                        showRecordingsDialog();
                        break;
                }
            });
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.MATCH_PARENT, dimenPx(R.dimen.touch_target_min));
            lp.topMargin = dimenPx(R.dimen.space_6);
            box.addView(row, lp);
        }
        holder[0] = new AlertDialog.Builder(this)
                .setTitle(t("录音文件设置"))
                .setView(box)
                .setNegativeButton(t("关闭"), null)
                .create();
        holder[0].show();
        styleAppDialog(holder[0]);
    }

    /** v1.8.2: optional sensitive mode applying FLAG_SECURE to the main window. */
    private void showPrivacySecurityDialog() {
        final boolean enabled = AppSettings.secureScreen(this);
        final String state = enabled ? t("开") : t("关");
        new AlertDialog.Builder(this)
                .setTitle(t("隐私与安全"))
                .setMessage(t("敏感模式（禁止截屏与最近任务预览）：") + state + "\n\n"
                        + t("开启后阻止截屏、录屏与最近任务预览；适合处理敏感内容，可能影响投屏；默认关闭。"))
                .setPositiveButton(enabled ? t("关闭敏感模式") : t("开启敏感模式"), (d, w) -> {
                    final boolean next = !enabled;
                    AppSettings.setSecureScreen(this, next);
                    applySecureScreenFlag();
                    DiagLog.i("ui", "sensitive screen mode " + (next ? "enabled" : "disabled"));
                    toast(next ? t("已开启敏感模式：禁止截屏和最近任务预览") : t("已关闭敏感模式"));
                })
                .setNegativeButton(t("取消"), null)
                .show();
    }

    private void showKeepCountChooser() {
        final int[] options = {10, 50, 100, 300, 0};
        String[] labels = {t("保留 10 条"), t("保留 50 条"), t("保留 100 条（默认）"), t("保留 300 条"), t("不限制")};
        int checked = 2;
        int cur = AppSettings.recordingKeepCount(this);
        for (int i = 0; i < options.length; i++) if (options[i] == cur) checked = i;
        new AlertDialog.Builder(this)
                .setTitle(t("保留录音条数"))
                .setSingleChoiceItems(labels, checked, (d, which) -> {
                    AppSettings.setRecordingKeepCount(this, options[which]);
                    DiagLog.i("rec", "recording keep count = " + options[which]);
                    d.dismiss();
                    toast(t("保留条数已更新"));
                    showRecordingFileSettings();
                })
                .setNegativeButton(t("取消"), null)
                .show();
    }

    private void ensureNotificationPermission() {
        if (Build.VERSION.SDK_INT < 33) return;
        try {
            if (checkSelfPermission("android.permission.POST_NOTIFICATIONS") != PackageManager.PERMISSION_GRANTED) {
                requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"}, REQ_NOTIFICATION);
            }
        } catch (Throwable t) {
            DiagLog.w("bg", "cannot request notification permission: " + t);
        }
    }

    /** v1.6.3: human-readable notification permission state for the recording/background settings dialog. */
    private String notificationPermissionStatusLabel() {
        if (Build.VERSION.SDK_INT < 33) return t("无需授权（Android 12 及以下）");
        try {
            boolean granted = checkSelfPermission("android.permission.POST_NOTIFICATIONS") == PackageManager.PERMISSION_GRANTED;
            return granted ? t("已允许") : t("未允许");
        } catch (Throwable t) {
            return t("未知");
        }
    }

    private void manageNotificationPermission() {
        DiagLog.i("bg", "notification permission entry tapped; state=" + notificationPermissionStatusLabel());
        if (Build.VERSION.SDK_INT < 33) {
            toast(t("Android 12 及以下无需通知权限"));
            return;
        }
        boolean granted = false;
        try {
            granted = checkSelfPermission("android.permission.POST_NOTIFICATIONS") == PackageManager.PERMISSION_GRANTED;
        } catch (Throwable ignored) { }
        if (granted) {
            openAppNotificationSettings();
        } else {
            ensureNotificationPermission();
        }
    }

    private void openAppNotificationSettings() {
        try {
            Intent i = new Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS);
            i.putExtra(Settings.EXTRA_APP_PACKAGE, getPackageName());
            startActivity(i);
        } catch (Throwable t) {
            DiagLog.w("bg", "app notification settings unavailable: " + t);
            try {
                startActivity(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                        Uri.parse("package:" + getPackageName())));
            } catch (Throwable t2) {
                DiagLog.w("bg", "app details settings unavailable: " + t2);
                toast(t("无法打开系统设置"));
            }
        }
    }

    private void diagBackgroundBehaviorLog() {
        DiagLog.i("bg", "behavior doc: policy=" + bgPolicy
                + ", recordingActive=" + recordingActive
                + ", nativeMicRunning=" + (nativeMic != null && nativeMic.isRunning())
                + ", serviceRunning=" + BackgroundRecordingService.running);
    }

    /** v1.8.26: color the ERROR/WARN/INFO/DEBUG severity token of each log header without changing its text. */
    private CharSequence colorizeLogPage(String text) {
        if (text == null || text.isEmpty()) return "";
        SpannableString out = new SpannableString(text);
        Matcher m = Pattern.compile(
                "(?m)^\\d{2}-\\d{2} \\d{2}:\\d{2}:\\d{2}\\.\\d{3} \\[(DEBUG|INFO|WARN|ERROR)\\]").matcher(text);
        while (m.find()) {
            String level = m.group(1);
            int color = R.color.muted;
            if ("ERROR".equals(level)) color = R.color.live;
            else if ("WARN".equals(level)) color = R.color.warning;
            else if ("INFO".equals(level)) color = R.color.accent;
            out.setSpan(new ForegroundColorSpan(getColor(color)), m.start(), m.end(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
            out.setSpan(new StyleSpan(Typeface.BOLD), m.start(), m.end(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
        }
        return out;
    }

    private void showLogsDialog() {
        DiagLog.i("ui", "diagnostics dialog opened");
        final long openedAt = SystemClock.elapsedRealtime();
        final TextView tv = new TextView(this);
        tv.setTypeface(Typeface.MONOSPACE);
        setTextSizeToken(tv, R.dimen.type_overline);
        tv.setTextColor(getColor(R.color.text));
        tv.setTextIsSelectable(true);
        tv.setHorizontallyScrolling(false);
        tv.setBackgroundResource(R.drawable.bg_log_panel);
        tv.setLineSpacing(0f, 1.18f);
        tv.setText(t("正在读取日志…"));
        int pad = dimenPx(R.dimen.space_14);
        tv.setPadding(pad, dimenPx(R.dimen.space_12), pad, dimenPx(R.dimen.space_12));

        ScrollView sv = new ScrollView(this);
        sv.setFillViewport(true);
        sv.addView(tv, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        final EditText search = new EditText(this);
        search.setHint(t("搜索日志：关键词，或 tag:page-status / level:error"));
        search.setContentDescription(t("搜索诊断日志"));
        search.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        search.setSingleLine(false);
        search.setMaxLines(2);
        search.setHorizontallyScrolling(false);
        search.setImeOptions(android.view.inputmethod.EditorInfo.IME_ACTION_SEARCH);
        setTextSizeToken(search, R.dimen.type_label);
        search.setTextColor(getColor(R.color.text));
        search.setHintTextColor(getColor(R.color.muted));
        search.setPadding(dimenPx(R.dimen.space_12), dimenPx(R.dimen.space_8), dimenPx(R.dimen.space_12), dimenPx(R.dimen.space_8));
        search.setMinHeight(dimenPx(R.dimen.touch_target_min));
        search.setBackground(null);
        FrameLayout searchBox = new FrameLayout(this);
        searchBox.setBackgroundResource(R.drawable.bg_dialog_input);
        searchBox.addView(search, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        final TextView count = new TextView(this);
        setTextSizeToken(count, R.dimen.type_overline);
        count.setTextColor(getColor(R.color.muted));
        count.setPadding(dimenPx(R.dimen.space_2), dimenPx(R.dimen.space_2), dimenPx(R.dimen.space_2), dimenPx(R.dimen.space_4));
        count.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        count.setText(t("正在读取日志…"));

        // v1.6.8: explicit refresh (the log is a snapshot while the dialog stays open, e.g. during recording).
        final Button bRefresh = dialogButton(t("刷新"));
        LinearLayout countRow = new LinearLayout(this);
        countRow.setOrientation(LinearLayout.HORIZONTAL);
        countRow.setGravity(Gravity.CENTER_VERTICAL);
        countRow.addView(count, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        countRow.addView(bRefresh, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        // v1.8.0: bounded pages; only the visible page is put into the TextView.
        final Button bPrev = dialogButton(t("上一页"));
        final Button bNext = dialogButton(t("下一页"));
        final TextView pageInfo = new TextView(this);
        setTextSizeToken(pageInfo, R.dimen.type_overline);
        pageInfo.setTextColor(getColor(R.color.muted));
        pageInfo.setGravity(Gravity.CENTER);
        pageInfo.setContentDescription(t("日志页码"));
        pageInfo.setText(String.format(Locale.US, t("第 %d / %d 页 · 每页 %d 条"),
                0, 0, LogFilter.DEFAULT_PAGE_SIZE));
        bPrev.setEnabled(false);
        bNext.setEnabled(false);
        LinearLayout pageRow = new LinearLayout(this);
        pageRow.setOrientation(LinearLayout.HORIZONTAL);
        pageRow.setGravity(Gravity.CENTER_VERTICAL);
        // Equal-width paging buttons leave the page label enough width at 200% font, where
        // wrap-content buttons used to squeeze it into a very tall column and overflow the dialog.
        pageRow.addView(bPrev, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        pageRow.addView(pageInfo, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1.4f));
        pageRow.addView(bNext, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));

        // v1.8.26: severity filter chips. Chips map to the existing LogFilter "level:" token, so they
        // combine with free-text search and keep using the cached index / paging path.
        final String[] chipLevels = {"", "level:error", "level:warn", "level:info"};
        final String[] chipLabels = {t("全部"), t("错误"), t("警告"), t("信息")};
        final Button[] chips = new Button[chipLabels.length];
        final LinearLayout chipRow = new LinearLayout(this);
        chipRow.setOrientation(LinearLayout.HORIZONTAL);
        chipRow.setGravity(Gravity.CENTER_VERTICAL);
        for (int i = 0; i < chipLabels.length; i++) {
            Button chip = dialogChip(chipLabels[i]);
            chips[i] = chip;
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
            if (i > 0) lp.leftMargin = dimenPx(R.dimen.space_4);
            chipRow.addView(chip, lp);
        }
        HorizontalScrollView chipScroll = new HorizontalScrollView(this);
        chipScroll.setHorizontalScrollBarEnabled(false);
        chipScroll.setClipToPadding(false);
        chipScroll.setPadding(0, dimenPx(R.dimen.space_4), 0, 0);
        chipScroll.addView(chipRow, new ViewGroup.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT,
                ViewGroup.LayoutParams.WRAP_CONTENT));

        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(dimenPx(R.dimen.space_16), dimenPx(R.dimen.space_4),
                dimenPx(R.dimen.space_16), dimenPx(R.dimen.space_12));
        box.addView(searchBox, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        box.addView(chipScroll, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        box.addView(countRow, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        box.addView(pageRow, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        // v1.8.26 full-screen console: this initial height fits the large-font regression; once the
        // window is on screen fitLogConsoleViewport() expands it to the remaining viewport height.
        LinearLayout.LayoutParams logLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(190));
        logLp.topMargin = dimenPx(R.dimen.space_8);
        box.addView(sv, logLp);

        final Button bCopy = dialogButton(t("复制本页"));
        final Button bSave = dialogButton(t("下载诊断"));
        final Button bShare = dialogButton(t("分享诊断"));
        final Button bClear = dialogButton(t("清空"));
        final Button bAbout = dialogButton(t("关于"));
        final Button bClose = dialogButton(t("关闭"));
        for (Button b : new Button[]{bCopy, bSave, bShare, bClear, bAbout, bClose}) {
            b.setBackgroundResource(R.drawable.bg_dock_button);
        }
        LinearLayout actionBar = new LinearLayout(this);
        actionBar.setOrientation(LinearLayout.VERTICAL);
        actionBar.setBackgroundResource(R.drawable.bg_action_bar);
        actionBar.setPadding(dimenPx(R.dimen.space_4), dimenPx(R.dimen.space_4),
                dimenPx(R.dimen.space_4), dimenPx(R.dimen.space_4));
        actionBar.addView(buttonRow(new Button[]{bCopy, bSave, bShare}));
        actionBar.addView(buttonRow(new Button[]{bClear, bAbout, bClose}));
        LinearLayout.LayoutParams actionLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        actionLp.topMargin = dimenPx(R.dimen.space_8);
        box.addView(actionBar, actionLp);

        final String[] shownLog = new String[]{""};
        final LogFilter.Index[] index = new LogFilter.Index[]{LogFilter.index("")};
        final int[] filterGen = new int[]{0};
        final int[] loadGen = new int[]{0};
        final int[] matchedState = new int[]{0, 0};
        final int[] currentPage = new int[]{Integer.MAX_VALUE};
        final boolean[] tailMode = new boolean[]{true};
        final boolean[] dialogOpen = new boolean[]{true};
        final String[] levelFilter = new String[]{""};
        final Runnable[] applyFilter = new Runnable[1];
        final Runnable[] reload = new Runnable[1];
        final Runnable[] debounce = new Runnable[1];

        applyFilter[0] = () -> {
            final String typed = search.getText() == null ? "" : search.getText().toString().trim();
            final String q = (levelFilter[0] + " " + typed).trim();
            final LogFilter.Index idx = index[0];
            final int requestedPage = currentPage[0];
            final int gen = ++filterGen[0];
            ioExecutor.execute(() -> {
                final long t0 = System.nanoTime();
                final LogFilter.Page r = idx.page(q, requestedPage, LogFilter.DEFAULT_PAGE_SIZE);
                final long ms = (System.nanoTime() - t0) / 1_000_000L;
                final boolean filtered = !q.trim().isEmpty();
                mainHandler.post(() -> {
                    if (!dialogOpen[0] || isFinishing() || isDestroyed() || gen != filterGen[0]) return;
                    currentPage[0] = r.page;
                    matchedState[0] = r.matched;
                    matchedState[1] = r.total;
                    shownLog[0] = r.matched == 0 ? "" : r.text;
                    pageInfo.setText(String.format(Locale.US, t("第 %d / %d 页 · 每页 %d 条"),
                            r.pages == 0 ? 0 : r.page + 1, r.pages, LogFilter.DEFAULT_PAGE_SIZE));
                    bPrev.setEnabled(r.pages > 0 && r.page > 0);
                    bNext.setEnabled(r.pages > 0 && r.page + 1 < r.pages);
                    if (r.total == 0) {
                        tv.setText(t("暂无日志"));
                        count.setText(t("暂无日志"));
                    } else {
                        tv.setText(r.matched == 0 ? t("没有匹配的日志。") : colorizeLogPage(r.text));
                        if (!filtered) setUiText(count, t("共 ") + r.total + t(" 条日志"));
                        else setUiText(count, t("匹配 ") + r.matched + t(" / ") + r.total + t(" 条日志"));
                    }
                    if (filtered) {
                        DiagLog.i("ui", "diagnostics filter applied; queryLen=" + q.length()
                                + ", matched=" + r.matched + ", total=" + r.total + ", page=" + (r.page + 1)
                                + "/" + r.pages + ", ms=" + ms);
                    }
                });
            });
        };

        reload[0] = () -> {
            if (!dialogOpen[0] || isFinishing() || isDestroyed()) return;
            final int gen = ++loadGen[0];
            filterGen[0]++;
            count.setText(t("正在读取日志…"));
            ioExecutor.execute(() -> {
                final long t0 = System.nanoTime();
                final DiagLog.Snapshot snap = DiagLog.snapshot();
                final long ms = (System.nanoTime() - t0) / 1_000_000L;
                mainHandler.post(() -> {
                    if (!dialogOpen[0] || isFinishing() || isDestroyed() || gen != loadGen[0]) return;
                    index[0] = snap.index;
                    if (tailMode[0]) currentPage[0] = Integer.MAX_VALUE;
                    DiagLog.i("ui", "diagnostics log loaded; chars=" + snap.text.length()
                            + ", entries=" + snap.index.size() + ", readBytes=" + snap.bytesRead
                            + ", unchanged=" + snap.unchanged + ", ms=" + ms);
                    applyFilter[0].run();
                });
            });
        };

        debounce[0] = () -> applyFilter[0].run();
        search.addTextChangedListener(new android.text.TextWatcher() {
            @Override public void beforeTextChanged(CharSequence s, int start, int count1, int after) { }
            @Override public void onTextChanged(CharSequence s, int start, int before, int count1) { }
            @Override public void afterTextChanged(android.text.Editable s) {
                if (!dialogOpen[0]) return;
                boolean empty = (s == null || s.toString().trim().isEmpty()) && levelFilter[0].isEmpty();
                tailMode[0] = empty;
                currentPage[0] = empty ? Integer.MAX_VALUE : 0;
                mainHandler.removeCallbacks(debounce[0]);
                mainHandler.postDelayed(debounce[0], 150L);
            }
        });

        bPrev.setOnClickListener(v -> {
            if (currentPage[0] <= 0) return;
            tailMode[0] = false;
            currentPage[0]--;
            applyFilter[0].run();
        });
        bNext.setOnClickListener(v -> {
            tailMode[0] = false;
            currentPage[0]++;
            applyFilter[0].run();
        });

        final Runnable[] syncChips = new Runnable[1];
        syncChips[0] = () -> {
            for (int i = 0; i < chips.length; i++) {
                boolean active = chipLevels[i].equals(levelFilter[0]);
                chips[i].setSelected(active);
                chips[i].setBackgroundResource(active ? R.drawable.bg_btn_primary : R.drawable.bg_btn);
                chips[i].setTextColor(getColor(active ? R.color.on_accent : R.color.text));
            }
        };
        for (int i = 0; i < chips.length; i++) {
            final int idx = i;
            chips[i].setOnClickListener(v -> {
                if (chipLevels[idx].equals(levelFilter[0])) return;
                levelFilter[0] = chipLevels[idx];
                syncChips[0].run();
                boolean empty = chipLevels[idx].isEmpty()
                        && (search.getText() == null || search.getText().toString().trim().isEmpty());
                tailMode[0] = empty;
                currentPage[0] = empty ? Integer.MAX_VALUE : 0;
                mainHandler.removeCallbacks(debounce[0]);
                applyFilter[0].run();
            });
        }
        syncChips[0].run();

        final ScrollView page = new ScrollView(this);
        page.setFillViewport(false);
        page.addView(box, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        final AlertDialog[] dialogRef = new AlertDialog[1];
        LinearLayout dialogTitle = buildDialogTitleBar(t("诊断日志"), v -> {
            if (dialogRef[0] != null) dialogRef[0].dismiss();
        });
        final AlertDialog dialog = new AlertDialog.Builder(this)
                .setCustomTitle(dialogTitle)
                // v1.6.4: the outer scroll view keeps the action rows reachable at large fonts on short screens.
                .setView(page)
                .create();
        dialogRef[0] = dialog;

        bRefresh.setOnClickListener(v -> {
            DiagLog.i("ui", "diagnostics log refresh requested");
            mainHandler.removeCallbacks(debounce[0]);
            reload[0].run();
        });

        bCopy.setOnClickListener(v -> {
            String cur = shownLog[0];
            if (cur == null || cur.isEmpty()) {
                DiagLog.i("ui", "diagnostics copy skipped; no visible log lines");
                toast(t("没有可复制的日志"));
                return;
            }
            String q = search.getText() == null ? "" : search.getText().toString();
            DiagLog.i("ui", "diagnostics copy page; filtered=" + !q.trim().isEmpty()
                    + ", page=" + (matchedState[1] > 0 ? currentPage[0] + 1 : 0)
                    + ", chars=" + cur.length() + ", pageCharsOnly=true");
            copyToClipboard(cur, t("诊断日志"));
        });

        bSave.setOnClickListener(v -> {
            DiagLog.i("ui", "diagnostics download confirmation opened");
            // The diagnostic bundle contains device identifiers / system properties: tell the user before it leaves the app data dir.
            showDiagnosticConfirmDialog(t("下载诊断包？"),
                    t("诊断包只用于排查问题，其中的内容包含：\n")
                            + t("• 设备厂商/型号、Android 版本、系统属性（如 EMUI/HarmonyOS）\n")
                            + t("• WebView 版本与 User-Agent、屏幕与内存信息\n")
                            + t("• 权限状态、麦克风尝试、模型下载与校验结果、错误信息\n")
                            + t("• 页面引擎状态（录音/音频统计、转写字数、恢复次数）与错误堆栈\n\n")
                            + t("不包含：转写正文、录音音频、文件内容、位置或联系人。\n\n")
                            + t("保存后会写入“下载/TinyASR/”，请自行决定是否分享给他人。"),
                    t("下载"), redact -> exportDiagnosticsAsync(reload[0], redact));
        });

        bShare.setOnClickListener(v -> {
            DiagLog.i("ui", "diagnostics share confirmation opened");
            showDiagnosticConfirmDialog(t("分享诊断包？"),
                    t("诊断包只用于排查问题，包含设备、WebView、页面引擎状态与日志，不含转写正文或音频。\n\n分享后会通过系统分享面板交给您选择的应用，请自行决定是否分享给他人。"),
                    t("分享"), redact -> shareDiagnosticsAsync(redact));
        });

        bClear.setOnClickListener(v -> {
            DiagLog.i("ui", "diagnostics clear confirmation opened");
            new AlertDialog.Builder(this)
                    .setTitle(t("清空诊断日志？"))
                    .setMessage(t("将清空当前日志、滚动日志与结构化事件，且无法恢复。建议先下载诊断包保存需要的内容。"))
                    .setPositiveButton(t("清空"), (d, w) -> {
                        DiagLog.i("ui", "diagnostics clear confirmed");
                        filterGen[0]++;
                        loadGen[0]++;
                        ioExecutor.execute(() -> {
                            DiagLog.clear();
                            DiagLog.i("diag", "log cleared by user");
                            mainHandler.post(() -> {
                                if (dialogOpen[0] && !isFinishing() && !isDestroyed()) reload[0].run();
                            });
                        });
                    })
                    .setNegativeButton(t("取消"), (d, w) -> DiagLog.i("ui", "diagnostics clear cancelled"))
                    .show();
        });

        bAbout.setOnClickListener(v -> showAboutDialog());
        bClose.setOnClickListener(v -> dialog.dismiss());

        dialog.setOnDismissListener(d -> {
            dialogOpen[0] = false;
            loadGen[0]++;
            filterGen[0]++;
            mainHandler.removeCallbacks(debounce[0]);
            DiagLog.i("ui", "diagnostics dialog closed; durationMs=" + (SystemClock.elapsedRealtime() - openedAt)
                    + "; filterActive=" + (search.getText() != null && !search.getText().toString().trim().isEmpty())
                    + "; matched=" + matchedState[0] + "; total=" + matchedState[1]);
        });

        dialog.show();
        applyConsoleWindow(dialog);
        fitLogConsoleViewport(dialog, box, sv);
        reload[0].run();
    }

    /** Size the log view to the remaining console height; the outer ScrollView still handles overflow. */
    @SuppressLint("DiscouragedApi") // android.R.id.topPanel is a hidden framework id used for the dialog inset.
    private void fitLogConsoleViewport(final AlertDialog dialog, final LinearLayout box, final ScrollView logView) {
        final Runnable fit = () -> {
            if (dialog == null || !dialog.isShowing() || box.getHeight() <= 0
                    || !(box.getParent() instanceof View) || dialog.getWindow() == null) return;
            View decor = dialog.getWindow().getDecorView();
            int topId = getResources().getIdentifier("topPanel", "id", "android");
            View topPanel = topId == 0 ? null : dialog.findViewById(topId);
            int available = decor.getHeight() - (topPanel == null ? 0 : topPanel.getHeight());
            if (available <= 0) return;
            View page = (View) box.getParent();
            ViewGroup.LayoutParams pageLp = page.getLayoutParams();
            if (pageLp != null && pageLp.height != available) {
                pageLp.height = available;
                page.setLayoutParams(pageLp);
            }
            int fixed = box.getPaddingTop() + box.getPaddingBottom();
            for (int i = 0; i < box.getChildCount(); i++) {
                View c = box.getChildAt(i);
                if (c == logView || c.getVisibility() == View.GONE) continue;
                LinearLayout.LayoutParams lp = (LinearLayout.LayoutParams) c.getLayoutParams();
                fixed += c.getHeight() + lp.topMargin + lp.bottomMargin;
            }
            int want = Math.max(dp(140), available - fixed);
            LinearLayout.LayoutParams llp = (LinearLayout.LayoutParams) logView.getLayoutParams();
            if (llp.height != want) {
                llp.height = want;
                logView.setLayoutParams(llp);
                box.requestLayout();
            }
        };
        box.post(fit);
        box.postDelayed(fit, 140);
    }

    /** v1.8.26: make the diagnostic log an edge-to-edge console while keeping AlertDialog nodes. */
    private void applyConsoleWindow(final AlertDialog dialog) {
        if (dialog == null) return;
        Window w = dialog.getWindow();
        if (w == null) return;
        try {
            w.setBackgroundDrawableResource(R.drawable.bg_console);
            WindowManager.LayoutParams lp = w.getAttributes();
            lp.width = ViewGroup.LayoutParams.MATCH_PARENT;
            lp.height = ViewGroup.LayoutParams.MATCH_PARENT;
            lp.gravity = Gravity.FILL;
            w.setAttributes(lp);
            w.setDimAmount(0.64f);
            w.addFlags(WindowManager.LayoutParams.FLAG_DIM_BEHIND);
            w.setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE);
        } catch (Throwable ignored) {
        }
    }

    /** v1.6.5: optional redaction checkbox shown in the diagnostic download/share confirmations. */
    private CheckBox redactCheckBox() {
        CheckBox cb = new CheckBox(this);
        cb.setText(t("脱敏导出（隐藏设备标识、系统属性及日志中的路径与文件名）"));
        setTextSizeToken(cb, R.dimen.type_label);
        cb.setTextColor(getColor(R.color.text));
        cb.setPadding(dimenPx(R.dimen.space_4), dimenPx(R.dimen.space_6), dimenPx(R.dimen.space_4), dimenPx(R.dimen.space_2));
        return cb;
    }

    private interface RedactCallback { void run(boolean redact); }

    /**
     * v1.6.5: scrollable confirmation dialog with the optional redaction checkbox and in-view action buttons,
     * so long privacy text and both buttons stay reachable at 150%+ font and in landscape.
     */
    private void showDiagnosticConfirmDialog(String title, String message, String positiveLabel, final RedactCallback action) {
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        TextView msg = new TextView(this);
        msg.setText(message);
        setTextSizeToken(msg, R.dimen.type_label);
        msg.setTextColor(getColor(R.color.text));
        msg.setPadding(dimenPx(R.dimen.space_2), dimenPx(R.dimen.space_2), dimenPx(R.dimen.space_2), dimenPx(R.dimen.space_2));
        ScrollView msgScroll = new ScrollView(this);
        msgScroll.setFillViewport(false);
        msgScroll.addView(msg, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        int msgHeight = Math.min(dp(260), Math.max(dp(72), getResources().getDisplayMetrics().heightPixels - dp(340)));
        box.addView(msgScroll, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, msgHeight));
        final CheckBox redact = redactCheckBox();
        box.addView(redact, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        final Button cancel = dialogButton(t("取消"));
        final Button ok = dialogButton(positiveLabel);
        box.addView(buttonRow(new Button[]{cancel, ok}));
        final AlertDialog dialog = new AlertDialog.Builder(this)
                .setTitle(title)
                .setView(box)
                .create();
        cancel.setOnClickListener(v -> dialog.dismiss());
        ok.setOnClickListener(v -> {
            boolean checked = redact.isChecked();
            dialog.dismiss();
            action.run(checked);
        });
        dialog.show();
    }

    /** v1.6.2: snapshot the live page state, then build and save the diagnostic ZIP off the main thread. */
    private void exportDiagnosticsAsync(final Runnable afterExport, final boolean redact) {
        Toast.makeText(this, t("正在生成诊断包…"), Toast.LENGTH_SHORT).show();
        final String appState = diagnosticAppState();
        withPageSnapshot(snapshot -> runDiagnosticExport(afterExport, appState, snapshot, redact));
    }

    private interface StringCallback {
        void accept(String value);
    }

    /** v1.6.3: reads the page's privacy-safe diagnostic snapshot, or a note when the WebView is unavailable. */
    private void withPageSnapshot(final StringCallback cb) {
        if (webView == null) {
            cb.accept("{\"note\":\"page diagnostic snapshot unavailable\"}");
            return;
        }
        webView.evaluateJavascript(
                "(function(){try{return window.__tinyasrGetDiagnosticEncoded?window.__tinyasrGetDiagnosticEncoded():'';}catch(e){return '';}})()",
                value -> {
                    String snapshot = decodeEncodedPageString(value);
                    if (snapshot == null || snapshot.trim().isEmpty()) {
                        snapshot = "{\"note\":\"page diagnostic snapshot unavailable\"}";
                    }
                    cb.accept(snapshot);
                });
    }

    /** v1.6.3: writes a diagnostic ZIP to cache and opens the system share sheet (read-only provider URI). */
    private void shareDiagnosticsAsync(final boolean redact) {
        Toast.makeText(this, t("正在生成诊断包…"), Toast.LENGTH_SHORT).show();
        final String appState = diagnosticAppState();
        withPageSnapshot(snapshot -> ioExecutor.execute(() -> {
            File file = null;
            String error = null;
            try {
                file = DiagLog.writeDiagnosticShareFile(MainActivity.this, snapshot, appState, redact);
            } catch (Throwable t) {
                error = String.valueOf(t.getMessage());
                DiagLog.e("diag", "diagnostic share file failed", t);
            }
            final File f = file;
            final String err = error;
            mainHandler.post(() -> {
                if (isFinishing() || isDestroyed()) return;
                if (f == null) {
                    Toast.makeText(this, t("生成诊断包失败：") + err, Toast.LENGTH_LONG).show();
                    return;
                }
                try {
                    Uri uri = RecordingProvider.diagnosticUriFor(this, f);
                    Intent i = new Intent(Intent.ACTION_SEND);
                    i.setType("application/zip");
                    i.putExtra(Intent.EXTRA_STREAM, uri);
                    i.putExtra(Intent.EXTRA_SUBJECT, t("TinyASR 诊断包"));
                    i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                    startActivity(Intent.createChooser(i, t("分享诊断包")));
                    DiagLog.i("diag", "diagnostic share chooser opened: " + f.getName() + " (" + f.length()
                            + " bytes), redacted=" + redact);
                } catch (Throwable ex) {
                    DiagLog.w("diag", "diagnostic share failed: " + ex);
                    Toast.makeText(this, t("分享诊断包失败：") + ex, Toast.LENGTH_LONG).show();
                }
            });
        }));
    }

    private void runDiagnosticExport(final Runnable afterExport, final String appState, final String pageSnapshot, final boolean redact) {
        ioExecutor.execute(() -> {
            final String msg = DiagLog.exportDiagnostics(MainActivity.this, pageSnapshot, appState, redact);
            DiagLog.i("diag", "diagnostic export result; redacted=" + redact + ": " + msg);
            mainHandler.post(() -> {
                if (isFinishing() || isDestroyed()) return;
                Toast.makeText(this, msg, Toast.LENGTH_LONG).show();
                if (afterExport != null) afterExport.run();
            });
        });
    }

    private String diagnosticAppState() {
        long cacheBytes = 0L;
        try { cacheBytes = assetServer != null ? assetServer.totalCachedBytes() : 0; } catch (Throwable ignored) { }
        return "recordingActive=" + recordingActive
                + ", nativeMicRunning=" + (nativeMic != null && nativeMic.isRunning())
                + ", retranscribing=" + retranscribing
                + ", backgroundServiceRunning=" + BackgroundRecordingService.running
                + ", theme=" + (isNightMode() ? "dark" : "light")
                + ", uiLanguage=" + AppSettings.uiLanguage(this)
                + ", cacheBytes=" + cacheBytes;
    }

    /** v1.6.2: shown when the page reports that the WASM recognition engine failed. */
    private void showEngineErrorDialog(String message, boolean wasRecording) {
        String summary = message == null ? "" : message.trim().replaceAll("\\s+", " ");
        if (summary.length() > 240) summary = summary.substring(0, 240) + "…";
        String msg = (wasRecording
                ? t("识别过程中引擎出错，已自动停止录音并释放麦克风；已识别的文字已保留。\n\n")
                : t("识别引擎出错；已保留当前结果。\n\n"))
                + t("错误摘要：") + summary + "\n\n"
                + t("可下载诊断包反馈问题（包含设备、WebView、引擎状态与日志，不包含录音音频和转写正文）。");
        new AlertDialog.Builder(this)
                .setTitle(t("识别引擎出错"))
                .setMessage(msg)
                .setPositiveButton(t("下载诊断包"), (d, w) -> exportDiagnosticsAsync(null, false))
                .setNegativeButton(t("关闭"), null)
                .show();
    }

    private String getAppVersionName() {
        try {
            PackageInfo pi = getPackageManager().getPackageInfo(getPackageName(), 0);
            return pi.versionName + " (" + pi.versionCode + ")";
        } catch (Throwable t) {
            return "?";
        }
    }

    private void showAboutDialog() {
        DiagLog.i("ui", "about dialog opened");
        String version = getAppVersionName();
        boolean micGranted = false;
        try {
            micGranted = checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED;
        } catch (Throwable ignored) { }
        String msg = t("TinyASR 语音转写 ") + version + "\n\n"
                + t("非官方 Android 客户端，基于 dkaraush/tinyasr（GPL-3.0-or-later）；与 Telegram 及上游作者无隶属或背书关系。\n\n")
                + t("当前状态：麦克风权限") + (micGranted ? t("已授权") : t("未授权")) + t("；主题") + (isNightMode() ? t("深色") : t("浅色"))
                + t("；缓存 ") + String.format(Locale.US, "%.2f MiB", assetServer != null ? assetServer.totalCachedBytes() / 1048576.0 : 0.0) + t("。\n\n")
                + t("上游：https://github.com/dkaraush/tinyasr（commit 39021c5）；模型：huggingface.co/TelegramMessenger/TinyASR（revision ")
                + WebAssetServer.HF_REVISION + t("）。\n")
                + t("本应用对官方 Web 页面做了中文化、移动端样式、复制辅助、诊断转发与麦克风回退等修改，详见“开源许可 → 修改说明”。\n\n")
                + t("许可证：GPL-3.0-or-later（本应用与分发的 TinyASR 引擎/模型均适用）。如向他人分发本 APK，请同时提供对应源码或书面源码获取方式；源码与构建脚本位于项目目录，可随安装包附上或公开发布。\n\n")
                + t("隐私：语音识别与转写在本机完成，音频与转写内容不上传服务器；仅首次使用/下载新语言包时访问 huggingface.co、hf-mirror.com 等官方模型源。诊断日志与诊断包只保存在本机，只有您主动点“下载/复制/分享”才会离开设备；包含设备型号、系统属性、WebView 版本、页面引擎状态与错误信息，不包含转写正文。\n\n")
                + t("第三方组件：Silero VAD（MIT）、Whisper-tiny encoder（MIT，tinylid 基础）、YODAS v3 数据集（CC BY 3.0）等，详见“开源许可与声明 → 第三方通知”。\n\n")
                + t("版本更新：点击下方“版本更新信息”查看当前版本说明与历史版本更新内容。");
        AlertDialog dialog = new AlertDialog.Builder(this)
                .setTitle(t("关于 TinyASR 语音转写"))
                .setMessage(msg)
                .setPositiveButton(t("开源许可"), (d, w) -> showLicenseChooser())
                .setNeutralButton(t("版本更新信息"), (d, w) -> showChangelogDialog())
                .setNegativeButton(t("关闭"), null)
                .show();
        ensureAlertButtonPanelVisible(dialog);
    }

    /** Version update notes (current version + changelog), bundled as assets/licenses/CHANGELOG.md. */
    private void showChangelogDialog() {
        DiagLog.i("ui", "changelog dialog opened");
        showTextAssetDialog(t("版本更新信息 · 当前 ") + getAppVersionName(), docAsset("CHANGELOG"));
    }

    /** v1.6.4: the English UI opens bundled English copies; the Chinese UI keeps the Chinese documents. */
    private String docAsset(String baseName) {
        return UiText.isEnglish() ? "licenses/" + baseName + "_en.md" : "licenses/" + baseName + ".md";
    }

    private void showLicenseChooser() {
        new AlertDialog.Builder(this)
                .setTitle(t("开源许可与声明"))
                .setItems(new String[]{
                        t("GPL-3.0 许可证（TinyASR 上游）"),
                        t("第三方组件通知（Silero / Whisper / YODAS 等）"),
                        t("对上游 Web 页面的修改说明（CHANGES）"),
                        t("隐私政策（本机处理、日志与网络说明）")
                }, (d, which) -> {
                    if (which == 0) showTextAssetDialog(t("GPL-3.0 许可证"), "licenses/tinyasr-LICENSE.txt");
                    else if (which == 1) showTextAssetDialog(t("第三方组件通知"), "licenses/THIRD_PARTY_NOTICES.md");
                    else if (which == 2) showTextAssetDialog(t("修改说明"), docAsset("CHANGES"));
                    else showTextAssetDialog(t("隐私政策"), docAsset("PRIVACY"));
                })
                .setNegativeButton(t("关闭"), null)
                .show();
    }

    /** Shows a license/privacy document from assets, loaded on the I/O executor (never on the UI thread). */
    private void showTextAssetDialog(final String title, final String assetPath) {
        final TextView tv = new TextView(this);
        tv.setTypeface(Typeface.MONOSPACE);
        setTextSizeToken(tv, R.dimen.type_overline);
        tv.setTextColor(getColor(R.color.text));
        tv.setTextIsSelectable(true);
        tv.setHorizontallyScrolling(false);
        tv.setText(t("正在加载…"));
        int pad = dimenPx(R.dimen.space_16);
        tv.setPadding(pad, dimenPx(R.dimen.space_12), pad, dimenPx(R.dimen.space_12));
        ScrollView sv = new ScrollView(this);
        sv.setFillViewport(true);
        sv.addView(tv, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        FrameLayout box = new FrameLayout(this);
        int height = Math.min(dp(460), getResources().getDisplayMetrics().heightPixels * 62 / 100);
        box.addView(sv, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, height));
        final AlertDialog dialog = new AlertDialog.Builder(this)
                .setTitle(title)
                .setView(box)
                .setPositiveButton(t("关闭"), null)
                .create();
        ioExecutor.execute(() -> {
            String content;
            try (InputStream in = getAssets().open(assetPath)) {
                ByteArrayOutputStream bos = new ByteArrayOutputStream();
                byte[] buf = new byte[8192];
                int n;
                while ((n = in.read(buf)) != -1) bos.write(buf, 0, n);
                content = new String(bos.toByteArray(), StandardCharsets.UTF_8);
            } catch (Throwable t) {
                content = t("读取失败：") + t;
            }
            final String text = content;
            mainHandler.post(() -> {
                if (!isFinishing() && !isDestroyed()) tv.setText(text);
            });
        });
        dialog.show();
    }

    private Button dialogButton(String text) {
        Button b = new Button(this);
        b.setText(text);
        b.setTextColor(getColor(R.color.text));
        b.setAllCaps(false);
        b.setMinWidth(0);
        b.setPadding(dimenPx(R.dimen.space_12), dimenPx(R.dimen.space_6), dimenPx(R.dimen.space_12), dimenPx(R.dimen.space_6));
        b.setBackgroundResource(R.drawable.bg_btn);
        setupButtonText(b, R.dimen.type_button_compact_min, R.dimen.type_button_compact_max, 2);
        return b;
    }

    /** Scroll view that wraps short content but never grows past a fixed cap (keeps dialogs compact). */
    private static final class MaxHeightScrollView extends ScrollView {
        private final int maxHeight;

        MaxHeightScrollView(Context context, int maxHeight) {
            super(context);
            this.maxHeight = maxHeight;
        }

        @Override
        protected void onMeasure(int widthMeasureSpec, int heightMeasureSpec) {
            int capped = MeasureSpec.makeMeasureSpec(maxHeight, MeasureSpec.AT_MOST);
            super.onMeasure(widthMeasureSpec, capped);
        }
    }

    /** v1.8.31: compact filter chip used by the diagnostic console (48dp hit target, 12sp cap). */
    private Button dialogChip(String text) {
        Button b = new Button(this);
        b.setText(text);
        b.setAllCaps(false);
        b.setTextColor(getColor(R.color.text));
        b.setBackgroundResource(R.drawable.bg_btn);
        b.setSingleLine(true);
        b.setMaxLines(1);
        b.setGravity(Gravity.CENTER);
        b.setMinWidth(0);
        b.setPadding(dimenPx(R.dimen.space_10), 0, dimenPx(R.dimen.space_10), 0);
        setupButtonText(b, R.dimen.type_button_compact_min, R.dimen.type_caption, 1);
        return b;
    }

    /** v1.6.3: a row of equally weighted dialog buttons (used as two rows in the diagnostics dialog at large fonts). */
    private LinearLayout buttonRow(Button[] buttons) {
        LinearLayout row = new LinearLayout(this);
        row.setOrientation(LinearLayout.HORIZONTAL);
        row.setPadding(dimenPx(R.dimen.space_6), dimenPx(R.dimen.space_4), dimenPx(R.dimen.space_6), dimenPx(R.dimen.space_2));
        for (Button b : buttons) {
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
            lp.setMargins(dimenPx(R.dimen.space_2), 0, dimenPx(R.dimen.space_2), 0);
            row.addView(b, lp);
        }
        return row;
    }

    /** v1.6.3: buttons stay >= 48dp tall and auto-size (up to maxLines) when the user scales the font to 200%. */
    private void setupButtonText(Button b, int minDimen, int maxDimen, int maxLines) {
        float minPx = getResources().getDimension(minDimen);
        float maxPx = getResources().getDimension(maxDimen);
        b.setTextSize(TypedValue.COMPLEX_UNIT_PX, maxPx);
        b.setMaxLines(maxLines);
        b.setHorizontallyScrolling(false);
        b.setGravity(Gravity.CENTER);
        b.setMinHeight(dimenPx(R.dimen.touch_target_min));
        b.setMinWidth(0);
        int stepPx = Math.max(1, Math.round(getResources().getDisplayMetrics().scaledDensity));
        b.setAutoSizeTextTypeUniformWithConfiguration(Math.round(minPx), Math.round(maxPx), stepPx, TypedValue.COMPLEX_UNIT_PX);
    }

    private int dp(int v) {
        return Math.round(v * getResources().getDisplayMetrics().density);
    }

    private int dimenPx(int dimenId) {
        return getResources().getDimensionPixelSize(dimenId);
    }

    private void setTextSizeToken(TextView view, int dimenId) {
        view.setTextSize(TypedValue.COMPLEX_UNIT_PX, getResources().getDimension(dimenId));
    }

    private void toast(String msg) {
        Toast.makeText(this, msg, Toast.LENGTH_SHORT).show();
    }

    /** Minimal JS bridge: only diagnostics logging, mic fallback control and recording keep-screen-on. */
    private final class NativeBridge {
        private boolean trusted(String method) {
            if (!trustedPage) {
                DiagLog.w("security", "blocked JS bridge call " + method + " (page not trusted)");
                return false;
            }
            return true;
        }

        @JavascriptInterface
        public void log(String level, String tag, String message) {
            if (!trusted("log")) return;
            final String lv = isPageStatusFailure(tag, message) ? "ERROR" : level;
            DiagLog.fromJs(lv, tag, message);
            // v1.6.4: page-ready marks the end of startup; the event's sinceInitMs is the startup duration.
            if (!pageReadyEventLogged && "page-status".equals(tag) && message != null
                    && (message.startsWith("\u51c6\u5907\u5c31\u7eea") || message.startsWith("Ready"))) {
                pageReadyEventLogged = true;
                DiagLog.event("phase", "app", "{\"phase\":\"page_ready\"}");
            }
            // v1.6.0: the first model download is a good moment to ask for notification permission so the
            // foreground-service progress notification can be shown on Android 13+.
            if (!downloadNotifPrompted && message != null && message.startsWith(t("正在下载"))
                    && ("page-download".equals(tag) || "page-status".equals(tag))) {
                downloadNotifPrompted = true;
                runOnUiThread(() -> ensureNotificationPermission());
            }
            // v1.6.0: actionable failure UI for boot failures and model download failures.
            if (message != null && (("page-status".equals(tag) && message.startsWith(t("启动失败")))
                    || (("page-download".equals(tag) || "page-status".equals(tag)) && message.startsWith(t("模型下载失败"))))) {
                final String detail = message;
                runOnUiThread(() -> maybeShowPreparationFailure(detail));
            }
        }

        /** v1.8.7: page-level transcript history is stored locally and disabled by default. */
        @JavascriptInterface
        public boolean isPageHistoryEnabled() {
            if (!trusted("isPageHistoryEnabled")) return false;
            return AppSettings.pageHistoryEnabled(MainActivity.this);
        }

        /** v1.8.7: copy one history entry through the app's clipboard path. */
        @JavascriptInterface
        public void copyHistoryText(String text) {
            if (!trusted("copyHistoryText")) return;
            if (text == null) return;
            final String value = text.length() > 200000 ? text.substring(0, 200000) : text;
            runOnUiThread(() -> copyToClipboard(value, t("转写文字")));
        }

        /** v1.8.26: copy the current transcript from the in-page result toolbar. */
        @JavascriptInterface
        public void copyTranscriptFromPage() {
            if (!trusted("copyTranscriptFromPage")) return;
            runOnUiThread(MainActivity.this::copyTranscript);
        }

        /** v1.6.8: page engine/startup errors used to reach the file as INFO [page-status]; make them grep-able. */
        private boolean isPageStatusFailure(String tag, String message) {
            if (!"page-status".equals(tag) || message == null) return false;
            return message.startsWith(t("出错：")) || message.startsWith("Error: ")
                    || message.startsWith(t("启动失败")) || message.startsWith(t("模型下载失败"));
        }

        /**
         * v1.6.2: the page now stops recording and releases the microphone on an engine failure, then reports it
         * here so the user gets an actionable summary and a one-tap diagnostic bundle download.
         */
        @JavascriptInterface
        public void event(String kind, String fieldsJson) {
            if (!trusted("event")) return;
            String k = kind == null || kind.isEmpty() ? "event" : kind;
            if (k.length() > 32) k = k.substring(0, 32);
            if (fieldsJson != null && fieldsJson.length() > 4000) fieldsJson = fieldsJson.substring(0, 4000);
            DiagLog.event(k, "page", fieldsJson);
        }

        @JavascriptInterface
        public void onEngineError(final String message, final boolean wasRecording) {
            if (!trusted("onEngineError")) return;
            DiagLog.e("engine", "page reported engine failure; wasRecording=" + wasRecording
                    + "; " + (message == null ? "" : message.replace('\n', ' ')));
            runOnUiThread(() -> {
                if (isFinishing() || isDestroyed()) return;
                showEngineErrorDialog(message, wasRecording);
            });
        }

        @JavascriptInterface
        public String startNativeMic() {
            if (!trusted("startNativeMic")) return "ERR: untrusted page";
            requestAudioFocus();
            registerNoisyReceiver();
            String r = nativeMic.start();
            DiagLog.i("mic", "bridge startNativeMic -> " + r);
            if (!r.startsWith("OK")) {
                abandonAudioFocus();
                unregisterNoisyReceiver();
            }
            return r;
        }

        @JavascriptInterface
        public String stopNativeMic() {
            if (!trusted("stopNativeMic")) return "ERR: untrusted page";
            String r = nativeMic.stop();
            abandonAudioFocus();
            unregisterNoisyReceiver();
            DiagLog.i("mic", "bridge stopNativeMic -> " + r);
            return r;
        }

        @JavascriptInterface
        public void onRecordingStopped() {
            if (!trusted("onRecordingStopped")) return;
            onRecordingFinishedInPage();
        }

        @JavascriptInterface
        public void setRecordingActive(final boolean active) {
            if (!trusted("setRecordingActive")) return;
            runOnUiThread(() -> {
                recordingActive = active;
                applyRecordingKeepScreenOn();
                DiagLog.i("ui", "recordingActive=" + active);
            });
        }

        @JavascriptInterface
        public String getRecognitionContext() {
            if (!trusted("getRecognitionContext")) return "{}";
            String title = AppSettings.contextTitle(MainActivity.this);
            String desc = AppSettings.contextDescription(MainActivity.this);
            String cap = AppSettings.contextCaption(MainActivity.this);
            float score = AppSettings.contextScore(MainActivity.this);
            DiagLog.i("ctx", "page read recognition context; titleChars=" + title.length()
                    + ", descriptionChars=" + desc.length() + ", captionChars=" + cap.length() + ", score=" + score);
            return AppSettings.recognitionContextJson(MainActivity.this);
        }
    }

    // ------------------------------------------------------------------ lifecycle

    /** v1.8.30: keep the display awake only while recording and when the user preference is on. */
    private void applyRecordingKeepScreenOn() {
        try {
            if (recordingActive && AppSettings.keepScreenOn(this)) {
                getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
            } else {
                getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
            }
        } catch (Throwable ignored) {
        }
    }

    /** v1.8.2: keep FLAG_SECURE in sync with the local preference; off by default. */
    private void applySecureScreenFlag() {
        if (AppSettings.secureScreen(this)) {
            getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
        } else {
            getWindow().clearFlags(WindowManager.LayoutParams.FLAG_SECURE);
        }
    }

    @Override
    protected void onResume() {
        super.onResume();
        applySecureScreenFlag();
        if (webView != null) webView.onResume();
        if (webView != null && !preflightPassed && !preflightInProgress && capabilityDialog == null
                && !isFinishing() && !isDestroyed()) {
            // Returning from system WebView settings: re-run the probe so an updated WebView can proceed.
            DiagLog.i("webview", "resuming without a passed capability preflight; re-probing");
            startCapabilityPreflight();
        }
        if (stoppedInBackground) {
            stoppedInBackground = false;
            // The page was already reset when the app went to the background; tell the user how to resume.
            toast(t("录音已在后台停止；点“开始录音”可继续追加转写"));
        }
        DiagLog.i("bg", "onResume: policy=" + bgPolicy + ", recordingActive=" + recordingActive
                + ", serviceRunning=" + BackgroundRecordingService.running);
    }

    @Override
    protected void onPause() {
        if (player != null) {
            try { if (player.isPlaying()) pausePlayer(); } catch (Throwable ignored) { }
        }
        handleLeavingForeground("onPause");
        super.onPause();
    }

    @Override
    protected void onStop() {
        // Secondary safety net: e.g. multi-window/screen-off transitions.
        handleLeavingForeground("onStop");
        super.onStop();
    }

    /**
     * v1.2.1 background recording policy.
     *
     * "stop" (default): stop capture, release the microphone, keep the transcript; the page is told so it
     * resets its record button and shows why. "continue": keep the WebView and the capture thread alive and
     * run a microphone-type foreground service with a persistent notification, otherwise Android 9+ may kill
     * the microphone or the process while in the background.
     */
    private void handleLeavingForeground(String where) {
        boolean active = recordingActive || (nativeMic != null && nativeMic.isRunning());
        if (!active) {
            if (AppSettings.BG_CONTINUE.equals(bgPolicy)) BackgroundRecordingService.stop(this);
            // v1.5.0: a running re-transcription needs the page's JS/worker to keep going when the app
            // goes to the background (the modal progress dialog stays and polling continues on return).
            // v1.6.0: likewise, an active model download needs the page fetch to keep reading its response;
            // the download foreground service keeps the process alive.
            if (webView != null && !retranscribing
                    && (assetServer == null || !assetServer.hasActiveDownloads())) {
                webView.onPause();
            }
            return;
        }
        if (AppSettings.BG_CONTINUE.equals(bgPolicy)) {
            if (!BackgroundRecordingService.running) {
                BackgroundRecordingService.start(this);
                pauseWebView(false);
                DiagLog.i("bg", where + ": keeping recording in background via foreground service");
                toast(t("已切换到后台继续录音（通知栏可停止）"));
            }
            // Do not pause the WebView: its JS keeps receiving audio chunks and updating the transcript.
            return;
        }
        DiagLog.i("bg", where + ": stopping recording because background policy is stop");
        stopActiveRecording(t("应用进入后台，已停止录音。"));
        stoppedInBackground = true;
        pauseWebView(true);
    }

    private void pauseWebView(boolean pause) {
        if (webView == null) return;
        if (pause && (retranscribing || (assetServer != null && assetServer.hasActiveDownloads()))) return;
        if (pause) webView.onPause();
        else webView.onResume();
    }

    @Override
    public void onConfigurationChanged(Configuration newConfig) {
        super.onConfigurationChanged(newConfig);
        // uiMode is no longer handled by configChanges, so a day/night switch re-creates the activity;
        // this callback stays for font/rotation changes and keeps the system bars in sync.
        DiagLog.i("ui", "onConfigurationChanged uiMode=" + newConfig.uiMode
                + " orientation=" + newConfig.orientation + " fontScale=" + newConfig.fontScale);
        setupSystemBars();
        if (webView != null) webView.setBackgroundColor(getColor(R.color.bg));
        if (isAdaptiveWindow()) {
            mainHandler.postDelayed(() -> {
                if (!isFinishing() && !isDestroyed()) maybeShowAdaptiveGuide();
            }, 700);
        }
    }

    @Override
    public void onMultiWindowModeChanged(boolean isInMultiWindowMode, Configuration newConfig) {
        super.onMultiWindowModeChanged(isInMultiWindowMode, newConfig);
        DiagLog.i("ui", "onMultiWindowModeChanged multiWindow=" + isInMultiWindowMode);
        if (isInMultiWindowMode) {
            mainHandler.postDelayed(() -> {
                if (!isFinishing() && !isDestroyed()) maybeShowAdaptiveGuide();
            }, 700);
        }
    }

    /** Stops an active recording when leaving the foreground: releases AudioRecord and resets the page UI. */
    private void stopActiveRecording(String reason) {
        DiagLog.i("ui", "stopping active recording: " + reason);
        recordingActive = false;
        BackgroundRecordingService.stop(this);
        getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        abandonAudioFocus();
        unregisterNoisyReceiver();
        if (nativeMic != null) {
            try {
                String r = nativeMic.stop();
                DiagLog.i("mic", "foreground-loss stopNativeMic -> " + r);
            } catch (Throwable t) {
                DiagLog.w("mic", "foreground-loss stopNativeMic failed: " + t);
            }
        }
        if (webView != null) {
            String quoted = JSONObject.quote(reason);
            webView.evaluateJavascript("(function(){ try { if (window.__tinyasrNativeStopRecording) window.__tinyasrNativeStopRecording(" + quoted + "); } catch(e){} })()", null);
        }
    }

    @Override
    protected void onDestroy() {
        DiagLog.i("app", "MainActivity.onDestroy (finishing=" + isFinishing() + ")");
        preflightGeneration++;
        preflightInProgress = false;
        clearPreflightTimeout();
        dismissCapabilityDialog();
        OfflineModelImporter imp = offlineImporter;
        offlineImporter = null;
        if (imp != null) {
            try { imp.cancel(); } catch (Throwable ignored) { }
        }
        if (offlineImportDialog != null) {
            try { offlineImportDialog.dismiss(); } catch (Throwable ignored) { }
            offlineImportDialog = null;
        }
        retranscribing = false;
        if (retranscriptionProgress != null) {
            try { retranscriptionProgress.dismiss(); } catch (Throwable ignored) { }
            retranscriptionProgress = null;
        }
        releasePlayer();
        BackgroundRecordingService.stop(this);
        if (nativeMic != null) {
            try { nativeMic.stop(); } catch (Throwable ignored) { }
        }
        getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        abandonAudioFocus();
        unregisterNoisyReceiver();
        ioExecutor.shutdownNow();
        if (webView != null) {
            webView.setWebChromeClient(null);
            webView.setWebViewClient(null);
            webView.removeJavascriptInterface("tinyasrAndroid");
            webView.stopLoading();
            webView.destroy();
            webView = null;
        }
        if (isFinishing()) DiagLog.markCleanExit();
        super.onDestroy();
    }

    @Override
    public void onTrimMemory(int level) {
        super.onTrimMemory(level);
        if (level >= ComponentCallbacks2.TRIM_MEMORY_UI_HIDDEN) {
            DiagLog.i("lifecycle", "onTrimMemory level=" + level);
        }
    }

    @Override
    public void onLowMemory() {
        super.onLowMemory();
        DiagLog.w("lifecycle", "onLowMemory");
    }
}
