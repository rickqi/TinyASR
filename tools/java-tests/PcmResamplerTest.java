// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 TinyASR Android contributors
import com.tinyasr.mobile.PcmResamplerBridge;

import java.util.Arrays;

/**
 * Plain-JVM tests for the streaming resampler (no Android SDK, no JUnit needed).
 * Run with: powershell -File tools/run-java-tests.ps1
 */
public final class PcmResamplerTest {
    private static int passed = 0;
    private static int failed = 0;

    public static void main(String[] args) {
        testPassthrough16k();
        testSilenceStaysSilent();
        testDownsample48kLength();
        testDcAmplitudePreserved();
        testStreamingEqualsWholeBuffer();
        testNonIntegerRatio44100();
        testUpsample8k();
        testNoNaNOrInfinite();
        System.out.println();
        System.out.println("PcmResamplerTest: passed=" + passed + " failed=" + failed);
        if (failed > 0) System.exit(1);
    }

    // ---------------------------------------------------------------- cases

    private static void testPassthrough16k() {
        short[] in = new short[1600];
        for (int i = 0; i < in.length; i++) in[i] = (short) ((i % 200) - 100);
        float[] out = PcmResamplerBridge.process(in, in.length, 16000);
        check("16 kHz passthrough length", out.length == in.length);
        boolean ok = true;
        for (int i = 0; i < in.length; i++) {
            if (Math.abs(out[i] - in[i] / 32768.0f) > 1e-7) { ok = false; break; }
        }
        check("16 kHz passthrough values", ok);
    }

    private static void testSilenceStaysSilent() {
        PcmResamplerBridge.reset();
        short[] in = new short[4800]; // 100 ms at 48 kHz of zeros
        float[] out = PcmResamplerBridge.process(in, in.length, 48000);
        boolean ok = true;
        for (float v : out) if (v != 0f) { ok = false; break; }
        check("48 kHz silence -> silence", ok);
    }

    private static void testDownsample48kLength() {
        PcmResamplerBridge.reset();
        short[] in = new short[48000]; // exactly 1 s at 48 kHz
        int total = 0;
        float[] out = PcmResamplerBridge.process(in, in.length, 48000);
        total += out.length;
        // Streaming the same second in 100 ms chunks must also total ~16000 (see the streaming test);
        // the single-buffer case legitimately keeps one sample pending for interpolation.
        check("48 kHz 1 s -> ~15999..16001 samples (got " + total + ")", total >= 15999 && total <= 16001);
    }

    private static void testDcAmplitudePreserved() {
        PcmResamplerBridge.reset();
        short[] in = new short[48000];
        Arrays.fill(in, (short) 16384); // 0.5 full scale
        float[] out = PcmResamplerBridge.process(in, in.length, 48000);
        float min = 1f, max = -1f;
        for (float v : out) { if (v < min) min = v; if (v > max) max = v; }
        check("DC amplitude preserved (min=" + min + ", max=" + max + ")",
                Math.abs(min - 0.5f) < 0.01f && Math.abs(max - 0.5f) < 0.01f);
    }

    private static void testStreamingEqualsWholeBuffer() {
        final int rate = 48000;
        final int totalSource = 48000; // 1 s
        short[] all = new short[totalSource];
        for (int i = 0; i < totalSource; i++) {
            all[i] = (short) Math.round(8000 * Math.sin(2 * Math.PI * 440 * i / rate));
        }

        // whole buffer in one call
        PcmResamplerBridge.reset();
        float[] once = PcmResamplerBridge.process(all, all.length, rate);

        // same data in irregular chunks with a kept-over tail
        PcmResamplerBridge.reset();
        int chunk = 1600; // 100 ms
        float[] streamed = new float[once.length + 8];
        int outN = 0;
        for (int off = 0; off < totalSource; off += chunk) {
            int n = Math.min(chunk, totalSource - off);
            short[] part = Arrays.copyOfRange(all, off, off + n);
            float[] o = PcmResamplerBridge.process(part, n, rate);
            System.arraycopy(o, 0, streamed, outN, o.length);
            outN += o.length;
        }
        check("streaming sample count matches whole-buffer (" + outN + " vs " + once.length + ")",
                Math.abs(outN - once.length) <= 2);
        int cmp = Math.min(outN, once.length);
        float maxDiff = 0f;
        for (int i = 0; i < cmp; i++) maxDiff = Math.max(maxDiff, Math.abs(streamed[i] - once[i]));
        check("streaming equals whole-buffer (max diff " + maxDiff + ")", maxDiff < 1e-6f);
    }

    private static void testNonIntegerRatio44100() {
        PcmResamplerBridge.reset();
        short[] in = new short[44100]; // 1 s at 44.1 kHz
        int total = 0;
        for (int off = 0; off < in.length; off += 4410) { // 100 ms chunks
            int n = Math.min(4410, in.length - off);
            total += PcmResamplerBridge.process(Arrays.copyOfRange(in, off, off + n), n, 44100).length;
        }
        check("44.1 kHz 1 s -> ~16000 samples (got " + total + ")", total >= 15995 && total <= 16005);
    }

    private static void testNoNaNOrInfinite() {
        PcmResamplerBridge.reset();
        short[] in = new short[32000];
        for (int i = 0; i < in.length; i++) in[i] = (short) ((i * 7919) % 65536 - 32768); // noisy ramp
        float[] out = PcmResamplerBridge.process(in, in.length, 32000);
        boolean ok = true;
        for (float v : out) {
            if (Float.isNaN(v) || Float.isInfinite(v) || Math.abs(v) > 1.0001f) { ok = false; break; }
        }
        check("32 kHz noisy input -> finite values within [-1,1]", ok);
    }

    private static void testUpsample8k() {
        PcmResamplerBridge.reset();
        final int rate = 8000;
        int total = 0;
        boolean finite = true;
        for (int off = 0; off < rate; off += 800) { // 100 ms chunks
            short[] chunk = new short[800];
            for (int i = 0; i < chunk.length; i++) {
                int idx = off + i;
                chunk[i] = (short) Math.round(16384 * Math.sin(2 * Math.PI * 440 * idx / rate));
            }
            float[] out = PcmResamplerBridge.process(chunk, chunk.length, rate);
            total += out.length;
            for (float v : out) {
                if (Float.isNaN(v) || Float.isInfinite(v) || Math.abs(v) > 1.0001f) {
                    finite = false;
                    break;
                }
            }
        }
        check("8 kHz 1 s -> ~16000 samples (got " + total + ")", total >= 15995 && total <= 16005);
        check("8 kHz output finite and within [-1,1]", finite);

        PcmResamplerBridge.reset();
        short[] dc = new short[800]; // 100 ms at 8 kHz
        Arrays.fill(dc, (short) 16384); // 0.5 full scale
        float min = 1f, max = -1f;
        for (int i = 0; i < 10; i++) {
            float[] out = PcmResamplerBridge.process(dc, dc.length, rate);
            for (float v : out) { if (v < min) min = v; if (v > max) max = v; }
        }
        check("8 kHz DC amplitude preserved (min=" + min + ", max=" + max + ")",
                Math.abs(min - 0.5f) < 0.01f && Math.abs(max - 0.5f) < 0.01f);
    }

    // ---------------------------------------------------------------- helpers

    private static void check(String name, boolean ok) {
        if (ok) {
            passed++;
            System.out.println("  PASS  " + name);
        } else {
            failed++;
            System.out.println("  FAIL  " + name);
        }
    }
}
