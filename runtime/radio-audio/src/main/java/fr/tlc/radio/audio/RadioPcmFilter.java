package fr.tlc.radio.audio;

import java.util.Arrays;
import java.util.Optional;

/** Inactive, dependency-free one-transmission DSP. No capture, routing,
 * transport, playback, authority, player identity, buffering or registration.
 * The future admitted-frame owner must enforce authorization independently
 * before processing and again before releasing any returned frame. */
public final class RadioPcmFilter implements AutoCloseable {
    public static final int SAMPLE_RATE = 48_000;
    public static final int FRAME_SAMPLES = 960; // mono PCM16, 20 ms
    public static final int MAX_FRAMES = 3_000; // at most 60 s per instance
    private static final double HP_CUTOFF = 400.0;
    private static final double LP_CUTOFF = 3_200.0;
    private static final double DT = 1.0 / SAMPLE_RATE;
    private static final double HP_RC = 1.0 / (2.0 * StrictMath.PI * HP_CUTOFF);
    private static final double LP_RC = 1.0 / (2.0 * StrictMath.PI * LP_CUTOFF);
    private static final double HP = HP_RC / (HP_RC + DT);
    private static final double LP = DT / (LP_RC + DT);
    private static final double MASTER = 0.65;
    private static final double STATIC_MAX = 0.045;
    private static final double PEAK_MAX = 0.70;
    // Fixed nonidentity seed; no security/randomness or channel-quality claim.
    private static final long NOISE_SEED = 0x6a09e667f3bcc909L;

    // Only three filter scalars, one noise word and an ordinal survive a successful frame.
    // No PCM array, identity, transport key, file or timestamp is retained.
    private double oldInput, oldHigh, oldLow;
    private long noiseState;
    private int nextFrame;
    private volatile boolean retired;

    private void clearFilter() {
        oldInput = oldHigh = oldLow = 0.0;
        noiseState = 0L;
    }

    private void retireLocked() {
        retired = true;
        clearFilter();
        nextFrame = 0;
    }

    /** Deterministic bounded synthetic hiss, used only inside an admitted
     * nonzero frame with explicit nonzero static configuration. No identity,
     * entropy source, time, recorded sample or RF/channel-state inference. */
    private double staticSample() {
        long x = noiseState == 0L ? NOISE_SEED : noiseState;
        x ^= x << 13;
        x ^= x >>> 7;
        x ^= x << 17;
        noiseState = x;
        return 2.0 * ((x >>> 11) * 0x1.0p-53) - 1.0;
    }

    /** Caller assigns a LOCAL ordinal starting at zero for this admitted
     * transmission. The same owner supplies exactly one exclusive mono PCM16
     * frame per call, with volume and optional static effect 0..100. The
     * latter is authorized feature configuration, never measured link quality.
     * No implicit resampling, padding,
     * extrapolation, duplicate handling, packet ordering or trust inference.
     * Malformed shape, gap, replay or cap exhaustion permanently retires the
     * filter. No frame is generated without an input frame. Empty Optional
     * means do not emit, never substitute a previous frame. */
    public synchronized Optional<short[]> filter(int frameOrdinal, short[] samples, int volumePercent, int staticPercent) {
        if (retired) return Optional.empty();
        if (samples == null || samples.length != FRAME_SAMPLES || volumePercent < 0 || volumePercent > 100
                || staticPercent < 0 || staticPercent > 100
                || frameOrdinal != nextFrame || nextFrame >= MAX_FRAMES) {
            retireLocked();
            return Optional.empty();
        }
        nextFrame++;
        short[] output = new short[FRAME_SAMPLES];
        if (volumePercent == 0) {
            // Exactly silent accepted frame; no filter tail retained.
            clearFilter();
        } else {
            // Fixed-size pass: exact silence is not voice or an invitation
            // to synthesize interference. RMS gates static energy within
            // the admitted frame; it is not voice-activity detection.
            long energy = 0L;
            for (short sample : samples) {
                if (retired) return discard(output);
                energy += (long) sample * sample;
            }
            if (energy == 0L) {
                clearFilter();
                if (retired) return discard(output);
                return Optional.of(output);
            }
            double volume = volumePercent / 100.0;
            double gain = MASTER * volume;
            double rms = StrictMath.sqrt((double) energy / FRAME_SAMPLES) / 32768.0;
            double noiseGain = STATIC_MAX * volume * (staticPercent / 100.0) * Math.min(1.0, 4.0 * rms);
            for (int i = 0; i < FRAME_SAMPLES; i++) {
                // A concurrent close signals revocation without waiting for
                // this lock; abandon and zero our local partial output.
                if (retired) return discard(output);
                double x = samples[i] / 32768.0;
                double high = HP * (oldHigh + x - oldInput);
                oldInput = x;
                oldHigh = high;
                oldLow += LP * (high - oldLow);
                // Smooth bounded compression; static is optional and its
                // amplitude follows only this already admitted frame's RMS.
                double value = gain * StrictMath.tanh(2.0 * oldLow);
                if (noiseGain > 0.0) value += noiseGain * staticSample();
                value = Math.max(-PEAK_MAX, Math.min(PEAK_MAX, value));
                long quantized = StrictMath.round(value * 32767.0);
                output[i] = (short) Math.max(Short.MIN_VALUE, Math.min(Short.MAX_VALUE, quantized));
            }
        }
        if (retired) return discard(output);
        // Returned output is caller-owned and is not retained here. The
        // caller must still check its independent transmit/receive fence.
        return Optional.of(output);
    }

    private Optional<short[]> discard(short[] output) {
        Arrays.fill(output, (short) 0);
        retireLocked();
        return Optional.empty();
    }

    /** Discard filter memory only, without restoring an ordinal or reopening
     * a retired instance. Host may request a reset while still authorized;
     * it must not reset around missing, unauthorized or replayed frames. */
    public synchronized boolean reset() {
        if (retired) return false;
        clearFilter();
        return !retired;
    }

    /** Permanent local retirement on actual PTT release/revocation/end. A
     * concurrent in-flight caller is signalled first, then its state is
     * erased under the lock. Cannot retract output already returned; host
     * must independently discard queued/returned audio on withdrawal. */
    @Override public void close() {
        retired = true;
        synchronized (this) { retireLocked(); }
    }
}
