// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 TinyASR Android contributors
package com.tinyasr.mobile;

import java.util.concurrent.ArrayBlockingQueue;
import java.util.concurrent.BlockingQueue;
import java.util.concurrent.atomic.AtomicLong;

/**
 * v1.8.8: bounded, non-blocking diagnostic line queue with an explicit dropped-line counter,
 * extracted from DiagLog so the drop-on-full behavior can be covered by pure JVM tests.
 */
final class DiagLogQueue {
    private final BlockingQueue<String> queue;
    private final AtomicLong dropped = new AtomicLong(0);

    DiagLogQueue(int capacity) {
        if (capacity <= 0) throw new IllegalArgumentException("capacity must be positive");
        this.queue = new ArrayBlockingQueue<>(capacity);
    }

    /** Never blocks: appends when there is room, otherwise counts one dropped line and returns false. */
    boolean offer(String line) {
        if (queue.offer(line)) return true;
        dropped.incrementAndGet();
        return false;
    }

    String take() throws InterruptedException {
        return queue.take();
    }

    String poll() {
        return queue.poll();
    }

    void clear() {
        queue.clear();
    }

    long dropped() {
        return dropped.get();
    }

    int size() {
        return queue.size();
    }
}
