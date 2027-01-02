// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 TinyASR Android contributors
package com.tinyasr.mobile;

import java.io.File;

/**
 * v1.8.8: pure-Java retention, segment-combining and display-sanitizing rules extracted from
 * DiagLog. Keeping these rules free of Android APIs lets the JVM tests cover the exact 2 MiB
 * rotation boundary, old-segment replacement and merged old/current ordering without an emulator.
 */
final class DiagLogPolicy {
    static final long MAX_LOG_BYTES = 2L * 1024 * 1024;
    static final long MAX_EVENTS_BYTES = 1024L * 1024;
    static final int QUEUE_CAPACITY = 4096;

    private DiagLogPolicy() { }

    /**
     * A segment rotates only when it is already strictly larger than the limit before the next
     * append (the historical DiagLog behavior). Exactly at the limit it stays current.
     */
    static boolean shouldRotate(long currentBytes, long limitBytes) {
        return currentBytes > limitBytes;
    }

    /**
     * Deletes any previous old segment and renames the current segment to old when it exceeds the
     * limit. Returns true only when the rename succeeded.
     */
    static boolean rotateIfNeeded(File current, File old, long limitBytes) {
        if (current == null || old == null) return false;
        if (!shouldRotate(current.length(), limitBytes)) return false;
        if (old.exists()) old.delete();
        return current.renameTo(old);
    }

    /**
     * Returns the previous segment followed by the current segment. A newline is inserted when
     * the previous non-empty segment does not already end with one, so the merged text never
     * joins two log records on the same line.
     */
    static String combineSegments(String oldText, String curText) {
        StringBuilder sb = new StringBuilder((oldText == null ? 0 : oldText.length())
                + (curText == null ? 0 : curText.length()) + 1);
        appendSegment(sb, oldText);
        appendSegment(sb, curText);
        return sb.toString();
    }

    private static void appendSegment(StringBuilder sb, String text) {
        if (text == null || text.isEmpty()) return;
        if (sb.length() > 0 && sb.charAt(sb.length() - 1) != '\n') sb.append('\n');
        sb.append(text);
    }

    /** Strips control characters (NUL, etc.) that can break UI accessibility/XML serializers and logs. */
    static String sanitizeForDisplay(String s) {
        if (s == null) return "";
        StringBuilder sb = null;
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            boolean bad = c == 0 || c == 0x7f || (c < 0x20 && c != '\n' && c != '\r' && c != '\t');
            if (bad) {
                if (sb == null) {
                    sb = new StringBuilder(s.length());
                    sb.append(s, 0, i);
                }
                sb.append(' ');
            } else if (sb != null) {
                sb.append(c);
            }
        }
        return sb == null ? s : sb.toString();
    }
}
