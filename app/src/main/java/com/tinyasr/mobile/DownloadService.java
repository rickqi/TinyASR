// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 TinyASR Android contributors
package com.tinyasr.mobile;

import static com.tinyasr.mobile.UiText.t;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.os.Build;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;

import java.util.List;
import java.util.Locale;

/**
 * v1.6.0: foreground service that keeps the app process alive while models are being downloaded and
 * mirrors the download state in an ongoing notification with progress and pause / resume / cancel
 * actions. The actual transfer stays in {@link WebAssetServer}; this service only polls its state
 * and forwards notification actions, so it has no independent network logic.
 *
 * Android 8–13 need a foreground service to keep downloads running in the background; Android 14+
 * additionally require the declared {@code dataSync} type and FOREGROUND_SERVICE_DATA_SYNC permission.
 */
public class DownloadService extends Service {
    static final String ACTION_START = "com.tinyasr.mobile.action.DOWNLOAD_START";
    static final String ACTION_PAUSE_ALL = "com.tinyasr.mobile.action.DOWNLOAD_PAUSE_ALL";
    static final String ACTION_RESUME_ALL = "com.tinyasr.mobile.action.DOWNLOAD_RESUME_ALL";
    static final String ACTION_CANCEL_ALL = "com.tinyasr.mobile.action.DOWNLOAD_CANCEL_ALL";

    private static final String CHANNEL_ID = "tinyasr_downloads";
    private static final int NOTIFICATION_ID = 43;
    private static final long POLL_MS = 500L;

    private final Handler handler = new Handler(Looper.getMainLooper());
    private boolean foreground = false;
    private boolean destroyed = false;

    private final Runnable tick = new Runnable() {
        @Override
        public void run() {
            if (destroyed) return;
            WebAssetServer srv = WebAssetServer.getCurrent();
            if (srv == null || !srv.hasActiveDownloads()) {
                stopDownloadForeground();
                return;
            }
            Snapshot snap = Snapshot.capture(srv);
            updateNotification(snap);
            handler.postDelayed(this, POLL_MS);
        }
    };

    /** Snapshot of all in-flight downloads for the notification text and actions. */
    private static final class Snapshot {
        int active;
        int running;
        int paused;
        long got;
        long total;
        String firstName = "";

        static Snapshot capture(WebAssetServer srv) {
            Snapshot s = new Snapshot();
            List<WebAssetServer.DlState> states = srv.downloadStates();
            for (WebAssetServer.DlState st : states) {
                if (!srv.isDownloading(st.name)) continue;
                boolean paused = srv.isPaused(st.name);
                s.active++;
                if (paused) s.paused++;
                else s.running++;
                s.got += Math.max(0L, st.got);
                s.total += Math.max(0L, st.total);
                if (s.firstName.isEmpty()) s.firstName = ModelNames.label(st.name);
            }
            if (s.active == 0 && srv.hasActiveDownloads()) {
                // A handle was registered but its first progress state has not been published yet.
                s.active = 1;
                s.running = 1;
            }
            return s;
        }
    }

    static void ensureRunning(Context context) {
        try {
            Intent i = new Intent(context, DownloadService.class);
            i.setAction(ACTION_START);
            context.startForegroundService(i);
        } catch (Throwable t) {
            // e.g. Android 12+ background-start restrictions; downloads still work while the app is visible.
            DiagLog.w("dl", "cannot start download foreground service: " + t);
        }
    }

    @Override
    public void onCreate() {
        super.onCreate();
        createChannel();
    }

    @Override
    protected void attachBaseContext(Context base) {
        super.attachBaseContext(UiLocale.wrap(base));
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        String action = intent == null ? ACTION_START : intent.getAction();
        WebAssetServer srv = WebAssetServer.getCurrent();
        if (ACTION_PAUSE_ALL.equals(action) && srv != null) {
            for (WebAssetServer.DlState st : srv.downloadStates()) {
                if (srv.isDownloading(st.name) && !srv.isPaused(st.name)) srv.pauseDownload(st.name);
            }
        } else if (ACTION_RESUME_ALL.equals(action) && srv != null) {
            for (WebAssetServer.DlState st : srv.downloadStates()) {
                if (srv.isDownloading(st.name) && srv.isPaused(st.name)) srv.resumeDownload(st.name);
            }
        } else if (ACTION_CANCEL_ALL.equals(action) && srv != null) {
            for (WebAssetServer.DlState st : srv.downloadStates()) {
                if (srv.isDownloading(st.name)) srv.cancelDownload(st.name);
            }
            DiagLog.i("dl", "all downloads cancelled from notification");
            stopDownloadForeground();
            return START_NOT_STICKY;
        }

        Snapshot snap = srv == null ? new Snapshot() : Snapshot.capture(srv);
        if (srv == null || (!srv.hasActiveDownloads() && snap.active == 0)) {
            stopDownloadForeground();
            return START_NOT_STICKY;
        }
        try {
            Notification n = buildNotification(snap);
            if (Build.VERSION.SDK_INT >= 29) {
                startForeground(NOTIFICATION_ID, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC);
            } else {
                startForeground(NOTIFICATION_ID, n);
            }
            foreground = true;
        } catch (Throwable t) {
            // Permission/runtime restrictions: leave the in-app download manager as the fallback.
            DiagLog.e("dl", "cannot enter download foreground service: " + t);
            stopSelf();
            return START_NOT_STICKY;
        }
        handler.removeCallbacks(tick);
        handler.post(tick);
        if (ACTION_START.equals(action)) {
            DiagLog.i("dl", "download foreground service started; active=" + snap.active);
        } else {
            DiagLog.i("dl", "download notification action=" + action + "; active=" + snap.active
                    + ", running=" + snap.running + ", paused=" + snap.paused);
        }
        return START_NOT_STICKY;
    }

    @Override
    public void onDestroy() {
        destroyed = true;
        handler.removeCallbacks(tick);
        stopDownloadForeground();
        DiagLog.i("dl", "download foreground service destroyed");
        super.onDestroy();
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }

    private void stopDownloadForeground() {
        handler.removeCallbacks(tick);
        if (foreground) {
            foreground = false;
            try {
                stopForeground(STOP_FOREGROUND_REMOVE);
            } catch (Throwable ignored) { }
        }
        stopSelf();
    }

    private void updateNotification(Snapshot snap) {
        try {
            NotificationManager nm = (NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE);
            if (nm != null) nm.notify(NOTIFICATION_ID, buildNotification(snap));
        } catch (Throwable t) {
            DiagLog.w("dl", "cannot update download notification: " + t);
        }
    }

    private void createChannel() {
        try {
            NotificationManager nm = (NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE);
            if (nm == null) return;
            NotificationChannel ch = new NotificationChannel(CHANNEL_ID, t("模型下载"), NotificationManager.IMPORTANCE_LOW);
            ch.setDescription(t("正在下载模型/组件时显示进度与暂停、取消操作"));
            ch.setShowBadge(false);
            ch.setSound(null, null);
            nm.createNotificationChannel(ch);
        } catch (Throwable t) {
            DiagLog.w("dl", "cannot create download notification channel: " + t);
        }
    }

    private Notification buildNotification(Snapshot snap) {
        int flags = PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE;

        Intent openIntent = new Intent(this, MainActivity.class);
        openIntent.addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP | Intent.FLAG_ACTIVITY_CLEAR_TOP);
        PendingIntent open = PendingIntent.getActivity(this, 10, openIntent, flags);

        int pct = snap.total > 0 ? (int) Math.min(100L, snap.got * 100L / snap.total) : 0;
        String title;
        if (snap.running == 0 && snap.paused > 0) title = t("模型下载已暂停");
        else title = t("正在下载模型");

        StringBuilder text = new StringBuilder();
        if (snap.active <= 1 && !snap.firstName.isEmpty()) {
            text.append(snap.firstName).append("  ");
        } else if (snap.active > 1) {
            text.append(snap.active).append(t(" 个文件  "));
        }
        if (snap.total > 0) {
            text.append(String.format(Locale.US, "%.1f / %.1f MiB (%d%%)", snap.got / 1048576.0,
                    snap.total / 1048576.0, pct));
        } else {
            text.append(t("准备中…"));
        }
        if (snap.paused > 0 && snap.running > 0) {
            text.append(" · ").append(snap.paused).append(t(" 个已暂停"));
        }

        Notification.Builder b = new Notification.Builder(this, CHANNEL_ID);
        b.setContentTitle(title)
                .setContentText(text.toString())
                .setSmallIcon(android.R.drawable.stat_sys_download)
                .setContentIntent(open)
                .setOngoing(true)
                .setOnlyAlertOnce(true)
                .setShowWhen(false);
        if (snap.total > 0) b.setProgress(100, pct, false);
        else b.setProgress(0, 0, true);
        b.setCategory(Notification.CATEGORY_PROGRESS);

        if (snap.running > 0) {
            Intent pause = new Intent(this, DownloadService.class).setAction(ACTION_PAUSE_ALL);
            PendingIntent pi = PendingIntent.getService(this, 11, pause, flags);
            b.addAction(new Notification.Action.Builder(android.R.drawable.ic_media_pause, t("暂停"), pi).build());
        }
        if (snap.paused > 0) {
            Intent resume = new Intent(this, DownloadService.class).setAction(ACTION_RESUME_ALL);
            PendingIntent pi = PendingIntent.getService(this, 12, resume, flags);
            b.addAction(new Notification.Action.Builder(android.R.drawable.ic_media_play, t("继续"), pi).build());
        }
        Intent cancel = new Intent(this, DownloadService.class).setAction(ACTION_CANCEL_ALL);
        PendingIntent cancelPi = PendingIntent.getService(this, 13, cancel, flags);
        b.addAction(new Notification.Action.Builder(android.R.drawable.ic_menu_close_clear_cancel, t("取消下载"), cancelPi).build());
        if (Build.VERSION.SDK_INT >= 31) {
            b.setForegroundServiceBehavior(Notification.FOREGROUND_SERVICE_IMMEDIATE);
        }
        return b.build();
    }
}
