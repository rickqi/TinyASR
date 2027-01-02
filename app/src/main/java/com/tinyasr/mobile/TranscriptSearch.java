// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 TinyASR Android contributors
package com.tinyasr.mobile;

import java.util.Arrays;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * v1.8.30: pure-Java literal search used by the native text tools dialog.
 *
 * <p>Matches are non-overlapping and case-insensitive (Unicode case folding), and are returned as
 * flat UTF-16 [start, end, start, end, ...] pairs so callers can pass them directly to
 * {@code Editable.setSelection}. The query is treated as literal text; regular-expression
 * metacharacters have no special meaning.
 */
public final class TranscriptSearch {
    private TranscriptSearch() { }

    /** Returns flat [start, end] pairs of non-overlapping matches, or an empty array. */
    public static int[] findMatches(CharSequence text, String query) {
        if (text == null || query == null || query.isEmpty()) return new int[0];
        Matcher matcher = Pattern.compile(Pattern.quote(query),
                Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE).matcher(text);
        int[] pairs = new int[8];
        int used = 0;
        while (matcher.find()) {
            if (used + 2 > pairs.length) pairs = Arrays.copyOf(pairs, pairs.length * 2);
            pairs[used++] = matcher.start();
            pairs[used++] = matcher.end();
        }
        return Arrays.copyOf(pairs, used);
    }

    /**
     * Returns the next wrapped match index. From -1, forward selects the first match and backward
     * selects the last; count &lt;= 0 returns -1.
     */
    public static int nextIndex(int count, int current, boolean forward) {
        if (count <= 0) return -1;
        if (current < 0 || current >= count) return forward ? 0 : count - 1;
        return forward ? (current + 1) % count : (current - 1 + count) % count;
    }
}
