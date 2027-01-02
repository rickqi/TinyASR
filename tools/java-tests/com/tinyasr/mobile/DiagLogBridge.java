// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 TinyASR Android contributors
package com.tinyasr.mobile;

import java.io.File;
import java.io.IOException;

/** v1.8.8: public test bridge for the pure-Java DiagLog helpers. */
public final class DiagLogBridge {
    private DiagLogBridge() { }

    public static long maxLogBytes() {
        return DiagLogPolicy.MAX_LOG_BYTES;
    }

    public static long maxEventsBytes() {
        return DiagLogPolicy.MAX_EVENTS_BYTES;
    }

    public static int queueCapacity() {
        return DiagLogPolicy.QUEUE_CAPACITY;
    }

    public static boolean shouldRotate(long currentBytes, long limitBytes) {
        return DiagLogPolicy.shouldRotate(currentBytes, limitBytes);
    }

    public static boolean rotateIfNeeded(File current, File old, long limitBytes) {
        return DiagLogPolicy.rotateIfNeeded(current, old, limitBytes);
    }

    public static String combineSegments(String oldText, String curText) {
        return DiagLogPolicy.combineSegments(oldText, curText);
    }

    public static String sanitize(String text) {
        return DiagLogPolicy.sanitizeForDisplay(text);
    }

    public static final class Queue {
        private final DiagLogQueue queue;

        public Queue(int capacity) {
            queue = new DiagLogQueue(capacity);
        }

        public boolean offer(String line) {
            return queue.offer(line);
        }

        public String poll() {
            return queue.poll();
        }

        public void clear() {
            queue.clear();
        }

        public long dropped() {
            return queue.dropped();
        }

        public int size() {
            return queue.size();
        }
    }

    public static final class Read {
        public final String text;
        public final boolean unchanged;
        public final boolean anyFile;
        public final long bytesRead;

        Read(DiagLogReader.Read read) {
            this.text = read.text;
            this.unchanged = read.unchanged;
            this.anyFile = read.anyFile;
            this.bytesRead = read.bytesRead;
        }
    }

    public static final class Reader {
        private final DiagLogReader reader;

        public Reader(File oldFile, File currentFile) {
            reader = new DiagLogReader(oldFile, currentFile);
        }

        public Read read() throws IOException {
            return new Read(reader.read());
        }

        public void invalidate() {
            reader.invalidate();
        }
    }
}
