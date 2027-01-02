// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 TinyASR Android contributors
import com.tinyasr.mobile.DiagLogBridge;

import java.io.File;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;

/** v1.8.8: JVM checks for pure-Java DiagLog retention, queue and snapshot-cache rules. */
public final class DiagLogTest {
    private static int passed = 0;
    private static int failed = 0;

    private static void check(String name, boolean ok) {
        if (ok) {
            passed++;
        } else {
            failed++;
            System.out.println("FAIL  " + name);
        }
    }

    private static void write(File f, String text) throws IOException {
        Files.write(f.toPath(), text.getBytes(StandardCharsets.UTF_8));
    }

    private static void append(File f, String text) throws IOException {
        Files.write(f.toPath(), text.getBytes(StandardCharsets.UTF_8), StandardOpenOption.APPEND);
    }

    private static void deleteTree(Path root) throws IOException {
        if (root == null || !Files.exists(root)) return;
        try (java.util.stream.Stream<Path> walk = Files.walk(root)) {
            walk.sorted(java.util.Comparator.reverseOrder()).forEach(p -> {
                try { Files.deleteIfExists(p); } catch (IOException ignored) { }
            });
        }
    }

    public static void main(String[] args) throws Exception {
        check("log limit is 2 MiB", DiagLogBridge.maxLogBytes() == 2L * 1024 * 1024);
        check("events limit is 1 MiB", DiagLogBridge.maxEventsBytes() == 1024L * 1024);
        check("default queue capacity is 4096", DiagLogBridge.queueCapacity() == 4096);

        // Rotation threshold: strict greater-than at both limits.
        long max = DiagLogBridge.maxLogBytes();
        check("below log limit does not rotate", !DiagLogBridge.shouldRotate(max - 1, max));
        check("exactly 2 MiB does not rotate", !DiagLogBridge.shouldRotate(max, max));
        check("one byte over 2 MiB rotates", DiagLogBridge.shouldRotate(max + 1, max));
        long eventsMax = DiagLogBridge.maxEventsBytes();
        check("exactly 1 MiB events does not rotate", !DiagLogBridge.shouldRotate(eventsMax, eventsMax));
        check("one byte over 1 MiB events rotates", DiagLogBridge.shouldRotate(eventsMax + 1, eventsMax));

        Path dir = Files.createTempDirectory("tinyasr-diaglog-test-");
        try {
            File exact = dir.resolve("exact.log").toFile();
            File exactOld = dir.resolve("exact.old.log").toFile();
            byte[] exactBytes = new byte[(int) max];
            for (int i = 0; i < exactBytes.length; i++) exactBytes[i] = (byte) ('a' + (i % 26));
            Files.write(exact.toPath(), exactBytes);
            check("exactly 2 MiB file stays current", !DiagLogBridge.rotateIfNeeded(exact, exactOld, max)
                    && exact.isFile() && exact.length() == max && !exactOld.exists());
            append(exact, "z");
            check("2 MiB + 1 file rotates", DiagLogBridge.rotateIfNeeded(exact, exactOld, max)
                    && exactOld.isFile() && exactOld.length() == max + 1 && !exact.exists());

            File cur = dir.resolve("small.log").toFile();
            File old = dir.resolve("small.old.log").toFile();
            write(cur, "first-current\n");
            write(old, "previous-old\n");
            check("smaller limit rotates and replaces old", DiagLogBridge.rotateIfNeeded(cur, old, 4)
                    && old.isFile() && "first-current\n".equals(new String(Files.readAllBytes(old.toPath()), StandardCharsets.UTF_8))
                    && !cur.exists());
            write(cur, "second-current\n");
            check("second rotation replaces previous old", DiagLogBridge.rotateIfNeeded(cur, old, 4)
                    && "second-current\n".equals(new String(Files.readAllBytes(old.toPath()), StandardCharsets.UTF_8)));
        } finally {
            deleteTree(dir);
        }

        // Segment merging: old before current, with a missing separator added only when needed.
        check("merge old before current", "old\ncur\n".equals(DiagLogBridge.combineSegments("old\n", "cur\n")));
        check("merge inserts missing newline", "old\ncur\n".equals(DiagLogBridge.combineSegments("old", "cur\n")));
        check("merge does not duplicate newline", "old\ncur\n".equals(DiagLogBridge.combineSegments("old\n", "cur\n")));
        check("empty old keeps current", "cur\n".equals(DiagLogBridge.combineSegments("", "cur\n")));
        check("empty current keeps old", "old\n".equals(DiagLogBridge.combineSegments("old\n", "")));
        check("both empty gives empty", "".equals(DiagLogBridge.combineSegments("", "")));
        check("null segments are empty", "".equals(DiagLogBridge.combineSegments(null, null)));
        check("sanitize strips NUL and DEL", "a b c\nd\te".equals(DiagLogBridge.sanitize("a\u0000b\u007fc\nd\te")));
        check("sanitize keeps null-free text unchanged", "plain\n".equals(DiagLogBridge.sanitize("plain\n")));
        check("sanitize null gives empty", "".equals(DiagLogBridge.sanitize(null)));

        // Bounded queue: fill, drop-on-full, non-blocking, preserve order and dropped count.
        DiagLogBridge.Queue q = new DiagLogBridge.Queue(3);
        check("queue accepts up to capacity", q.offer("a") && q.offer("b") && q.offer("c") && q.size() == 3);
        check("full queue drops and counts", !q.offer("d") && q.dropped() == 1 && q.size() == 3);
        check("repeated full offer drops", !q.offer("e") && q.dropped() == 2);
        check("poll returns oldest line", "a".equals(q.poll()) && q.size() == 2);
        check("offer works after poll", q.offer("f") && q.size() == 3 && q.dropped() == 2);
        check("queue keeps FIFO order", "b".equals(q.poll()) && "c".equals(q.poll()) && "f".equals(q.poll()) && q.poll() == null);
        q.clear();
        check("clear empties queue but keeps dropped counter", q.size() == 0 && q.dropped() == 2);
        DiagLogBridge.Queue tiny = new DiagLogBridge.Queue(1);
        tiny.offer("x");
        long startNs = System.nanoTime();
        for (int i = 0; i < 5000; i++) tiny.offer("y");
        long elapsedMs = (System.nanoTime() - startNs) / 1_000_000L;
        check("full queue offer returns without blocking", tiny.dropped() == 5000 && tiny.size() == 1 && elapsedMs < 1000);

        // Reader/cache: old+current merge, append-only fast path, rebuild and invalidation.
        Path readDir = Files.createTempDirectory("tinyasr-diagreader-test-");
        try {
            File oldFile = readDir.resolve("tinyasr.old.log").toFile();
            File curFile = readDir.resolve("tinyasr.log").toFile();
            write(oldFile, "old-1\nold-2\n");
            write(curFile, "cur-1\n");
            DiagLogBridge.Reader reader = new DiagLogBridge.Reader(oldFile, curFile);
            DiagLogBridge.Read first = reader.read();
            check("reader merges old before current", "old-1\nold-2\ncur-1\n".equals(first.text)
                    && !first.unchanged && first.anyFile && first.bytesRead == 18);
            DiagLogBridge.Read second = reader.read();
            check("reader reuses unchanged cache", second.unchanged && second.bytesRead == 0
                    && first.text.equals(second.text) && second.anyFile);
            append(curFile, "cur-2\n");
            DiagLogBridge.Read third = reader.read();
            check("reader reads appended tail only", !third.unchanged && third.bytesRead == 6
                    && "old-1\nold-2\ncur-1\ncur-2\n".equals(third.text));
            write(oldFile, "old-x\n");
            DiagLogBridge.Read fourth = reader.read();
            check("reader rebuilds when old segment changes", !fourth.unchanged && fourth.bytesRead == 18
                    && "old-x\ncur-1\ncur-2\n".equals(fourth.text));
            write(curFile, "new\n");
            reader.invalidate();
            DiagLogBridge.Read fifth = reader.read();
            check("invalidate rebuilds after clear/truncate", !fifth.unchanged && fifth.bytesRead == 10
                    && "old-x\nnew\n".equals(fifth.text));
            oldFile.delete();
            write(curFile, "");
            reader.invalidate();
            DiagLogBridge.Read sixth = reader.read();
            check("cleared segments produce empty text", !sixth.unchanged && sixth.anyFile
                    && sixth.text.isEmpty() && sixth.bytesRead == 0);
            curFile.delete();
            reader.invalidate();
            DiagLogBridge.Read seventh = reader.read();
            check("missing segments report no file", !seventh.unchanged && !seventh.anyFile
                    && seventh.text.isEmpty() && seventh.bytesRead == 0);
            write(curFile, "a\u0000b\n");
            reader.invalidate();
            DiagLogBridge.Read eighth = reader.read();
            check("reader sanitizes full read", eighth.bytesRead == 4 && "a b\n".equals(eighth.text));
            append(curFile, "c\u0000\n");
            DiagLogBridge.Read ninth = reader.read();
            check("reader sanitizes appended tail", !ninth.unchanged && ninth.bytesRead == 3
                    && "a b\nc \n".equals(ninth.text));
        } finally {
            deleteTree(readDir);
        }

        System.out.println("DiagLogTest passed=" + passed + " failed=" + failed);
        if (failed > 0) System.exit(1);
    }
}
