// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 TinyASR Android contributors
package com.tinyasr.mobile;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.RandomAccessFile;
import java.nio.charset.StandardCharsets;

/**
 * v1.8.8: pure-Java reader/cache for the previous and current diagnostic log segments. It keeps
 * the old-before-current ordering, reads only the appended tail when the current segment grew and
 * the old segment stayed unchanged, and rebuilds after rotation, truncation or invalidation.
 * Callers must guard it with DiagLog's file lock; it is not thread-safe on its own.
 */
final class DiagLogReader {
    static final class Read {
        final String text;
        final boolean unchanged;
        final boolean anyFile;
        final long bytesRead;

        Read(String text, boolean unchanged, boolean anyFile, long bytesRead) {
            this.text = text;
            this.unchanged = unchanged;
            this.anyFile = anyFile;
            this.bytesRead = bytesRead;
        }
    }

    private final File oldFile;
    private final File curFile;
    private String cachedOldText = "";
    private String cachedCurText = "";
    private boolean cachedOldExists;
    private boolean cachedCurExists;
    private long cachedOldLen = -1L;
    private long cachedOldMtime = -1L;
    private long cachedCurLen = -1L;
    private long cachedCurMtime = -1L;
    private boolean cached;
    private String cachedText = "";

    DiagLogReader(File oldFile, File curFile) {
        this.oldFile = oldFile;
        this.curFile = curFile;
    }

    void invalidate() {
        cachedOldText = "";
        cachedCurText = "";
        cachedOldExists = false;
        cachedCurExists = false;
        cachedOldLen = -1L;
        cachedOldMtime = -1L;
        cachedCurLen = -1L;
        cachedCurMtime = -1L;
        cached = false;
        cachedText = "";
    }

    Read read() throws IOException {
        boolean oldExists = oldFile != null && oldFile.isFile();
        long oldLen = oldExists ? oldFile.length() : 0L;
        long oldMtime = oldExists ? oldFile.lastModified() : 0L;
        boolean curExists = curFile != null && curFile.isFile();
        long curLen = curExists ? curFile.length() : 0L;
        long curMtime = curExists ? curFile.lastModified() : 0L;

        if (cached
                && oldExists == cachedOldExists && oldLen == cachedOldLen && oldMtime == cachedOldMtime
                && curExists == cachedCurExists && curLen == cachedCurLen && curMtime == cachedCurMtime) {
            return new Read(cachedText, true, oldExists || curExists, 0L);
        }
        if (cached
                && oldExists == cachedOldExists && oldLen == cachedOldLen && oldMtime == cachedOldMtime
                && curExists && cachedCurExists && curLen > cachedCurLen) {
            String appended = DiagLogPolicy.sanitizeForDisplay(readTextFileFrom(curFile, cachedCurLen));
            long previousLen = cachedCurLen;
            cachedCurText = cachedCurText + appended;
            cachedCurLen = curLen;
            cachedCurMtime = curMtime;
            cachedText = DiagLogPolicy.combineSegments(cachedOldText, cachedCurText);
            return new Read(cachedText, false, true, curLen - previousLen);
        }

        String oldText = oldExists ? DiagLogPolicy.sanitizeForDisplay(readTextFile(oldFile)) : "";
        String curText = curExists ? DiagLogPolicy.sanitizeForDisplay(readTextFile(curFile)) : "";
        String combined = DiagLogPolicy.combineSegments(oldText, curText);
        cachedOldText = oldText;
        cachedCurText = curText;
        cachedOldExists = oldExists;
        cachedCurExists = curExists;
        cachedOldLen = oldLen;
        cachedOldMtime = oldMtime;
        cachedCurLen = curLen;
        cachedCurMtime = curMtime;
        cached = true;
        cachedText = combined;
        return new Read(combined, false, oldExists || curExists,
                (oldExists ? oldLen : 0L) + (curExists ? curLen : 0L));
    }

    private static String readTextFileFrom(File f, long offset) throws IOException {
        long available = Math.max(0L, f.length() - offset);
        if (available == 0L) return "";
        try (RandomAccessFile raf = new RandomAccessFile(f, "r")) {
            raf.seek(offset);
            ByteArrayOutputStream bos = new ByteArrayOutputStream((int) Math.min(available, 8L * 1024 * 1024));
            byte[] buf = new byte[16 * 1024];
            int n;
            while ((n = raf.read(buf)) != -1) bos.write(buf, 0, n);
            return new String(bos.toByteArray(), StandardCharsets.UTF_8);
        }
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
}
