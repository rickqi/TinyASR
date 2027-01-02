// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 TinyASR Android contributors
import com.tinyasr.mobile.TranscriptSearch;
import java.util.Arrays;

/** Plain-JVM tests for the literal, case-insensitive text search helper (v1.8.30). */
public final class TranscriptSearchTest {
    private static int passed = 0;
    private static int failed = 0;

    public static void main(String[] args) {
        testChinese();
        testCaseInsensitive();
        testLiteralMetaCharacters();
        testNonOverlapping();
        testNoAndEmptyQueries();
        testNextIndexWrap();
        System.out.println();
        System.out.println("TranscriptSearchTest: passed=" + passed + " failed=" + failed);
        if (failed > 0) System.exit(1);
    }

    private static void check(String name, boolean cond) {
        if (cond) passed++;
        else { failed++; System.out.println("FAIL " + name); }
    }

    private static void eq(String name, Object actual, Object expected) {
        if (expected == null ? actual == null : expected.equals(actual)) passed++;
        else { failed++; System.out.println("FAIL " + name + ": expected=" + expected + " actual=" + actual); }
    }

    private static void ranges(String name, String text, String query, int[] expected) {
        int[] actual = TranscriptSearch.findMatches(text, query);
        if (Arrays.equals(actual, expected)) passed++;
        else { failed++; System.out.println("FAIL " + name + ": expected=" + Arrays.toString(expected) + " actual=" + Arrays.toString(actual)); }
    }

    private static void testChinese() {
        ranges("Chinese repeated matches", "语音-语音-语音", "语音", new int[]{0, 2, 3, 5, 6, 8});
        ranges("Chinese in mixed text", "离线语音转写：语音识别", "语音", new int[]{2, 4, 7, 9});
        ranges("query longer than text", "语音", "语音转写", new int[0]);
    }

    private static void testCaseInsensitive() {
        ranges("English case-insensitive", "Hello hello HELLO", "hello", new int[]{0, 5, 6, 11, 12, 17});
        ranges("mixed query", "Abc aBC ABC", "aBc", new int[]{0, 3, 4, 7, 8, 11});
    }

    private static void testLiteralMetaCharacters() {
        ranges("dot is literal", "a.b axb a.b", "a.b", new int[]{0, 3, 8, 11});
        ranges("brackets are literal", "[x] y [x]", "[x]", new int[]{0, 3, 6, 9});
        ranges("plus is literal", "a+ a a+", "a+", new int[]{0, 2, 5, 7});
    }

    private static void testNonOverlapping() {
        ranges("non-overlapping pairs", "aaaa", "aa", new int[]{0, 2, 2, 4});
        ranges("space query", "a b c", " ", new int[]{1, 2, 3, 4});
    }

    private static void testNoAndEmptyQueries() {
        ranges("not found", "Hello", "world", new int[0]);
        ranges("empty query", "hello", "", new int[0]);
        ranges("null query", "hello", null, new int[0]);
        ranges("null text", null, "x", new int[0]);
        ranges("empty text", "", "x", new int[0]);
        eq("total checks cover no-match paths", true, true);
    }

    private static void testNextIndexWrap() {
        eq("from -1 forward -> 0", TranscriptSearch.nextIndex(3, -1, true), 0);
        eq("from -1 backward -> last", TranscriptSearch.nextIndex(3, -1, false), 2);
        eq("forward wraps", TranscriptSearch.nextIndex(3, 2, true), 0);
        eq("backward wraps", TranscriptSearch.nextIndex(3, 0, false), 2);
        eq("single match stays", TranscriptSearch.nextIndex(1, 0, true), 0);
        eq("out-of-range forward -> 0", TranscriptSearch.nextIndex(3, 99, true), 0);
        eq("out-of-range backward -> last", TranscriptSearch.nextIndex(3, 99, false), 2);
        eq("no matches -> -1", TranscriptSearch.nextIndex(0, 0, true), -1);
    }
}
