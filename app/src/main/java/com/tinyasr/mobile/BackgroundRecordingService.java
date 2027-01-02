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
import android.os.IBinder;

/**
 * Keeps the app process (and therefore the WebView ASR session plus the native AudioRecord thread) alive
 * while the app is in the background, for the optional "切后台继续录音" mode.
 *
 * Android 14+ requires a declared foregroundServiceType="microphone" (see AndroidManifest.xml) and the
 * FOREGROUND_SERVICE_MICROPHONE permission; recording may still be stopped by the system when the
 * microphone is requested from the background without such a service, which is exactly why this exists.
 */
public class BackgroundRecordingService extends Service {
    static final String ACTION_START = "com.tinyasr.mobile.action.START_BG_RECORDING";
    static final String ACTION_STOP = "com.tinyasr.mobile.action.STOP_BG_RECORDING";

    private static final String CHANNEL_ID = "tinyasr_recording";
    private static final int NOTIFICATION_ID = 42;

    static volatile boolean running = false;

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
        if (ACTION_STOP.equals(action)) {
            DiagLog.i("bg", "background recording service stop requested");
            stopSelf();
            return START_NOT_STICKY;
        }
        try {
            startForeground(NOTIFICATION_ID, buildNotification());
            running = true;
            DiagLog.i("bg", "background recording foreground service started");
        } catch (Throwable t) {
            // e.g. Android 14 ForegroundServiceStartNotAllowedException when not started from the foreground
            running = false;
            DiagLog.e("bg", "cannot start foreground service: " + t);
            stopSelf();
        }
        return START_NOT_STICKY;
    }

    @Override
    public void onDestroy() {
        running = false;
        DiagLog.i("bg", "background recording service destroyed");
        try {
            stopForeground(true);
        } catch (Throwable ignored) {
        }
        super.onDestroy();
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }

    private void createChannel() {
        try {
            NotificationManager nm = (NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE);
            if (nm == null) return;
            NotificationChannel ch = new NotificationChannel(CHANNEL_ID, t("录音转写"), NotificationManager.IMPORTANCE_LOW);
            ch.setDescription(t("切到后台继续录音时显示的常驻通知"));
            ch.setShowBadge(false);
            ch.setSound(null, null);
            nm.createNotificationChannel(ch);
        } catch (Throwable t) {
            DiagLog.w("bg", "cannot create notification channel: " + t);
        }
    }

    private Notification buildNotification() {
        Intent openIntent = new Intent(this, MainActivity.class);
        openIntent.addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP | Intent.FLAG_ACTIVITY_CLEAR_TOP);
        int flags = PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE;
        PendingIntent open = PendingIntent.getActivity(this, 1, openIntent, flags);

        Intent stopIntent = new Intent(this, BackgroundRecordingService.class);
        stopIntent.setAction(ACTION_STOP);
        PendingIntent stop = PendingIntent.getService(this, 2, stopIntent, flags);

        Notification.Builder b = new Notification.Builder(this, CHANNEL_ID);
        b.setContentTitle(t("TinyASR 正在后台录音"))
                .setContentText(t("点此返回应用；转写仍在本机进行"))
                .setSmallIcon(android.R.drawable.ic_btn_speak_now)
                .setContentIntent(open)
                .setOngoing(true)
                .setOnlyAlertOnce(true)
                .addAction(new Notification.Action.Builder(
                        android.R.drawable.ic_menu_close_clear_cancel, t("停止录音"), stop).build());
        b.setCategory(Notification.CATEGORY_SERVICE);
        return b.build();
    }

    static void start(Context context) {
        try {
            Intent i = new Intent(context, BackgroundRecordingService.class);
            i.setAction(ACTION_START);
            context.startForegroundService(i);
        } catch (Throwable t) {
            DiagLog.e("bg", "cannot request background recording service: " + t);
        }
    }

    static void stop(Context context) {
        try {
            context.stopService(new Intent(context, BackgroundRecordingService.class));
        } catch (Throwable t) {
            DiagLog.w("bg", "cannot stop background recording service: " + t);
        }
    }
}
