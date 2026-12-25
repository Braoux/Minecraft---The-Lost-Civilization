package fr.tlc.expedition.core;

import java.util.*;

/** Inert, session-local policy. Inputs come from a trusted host; no game effect is represented. */
public final class DirectorRhythm {
    public enum Mode { EXPEDITION, FREE_PLAY, ABSENT, PAUSE, RECOVERING, OFF }
    public enum Phase { EXPLORE, BUILD, PEAK, RECOVER }
    public enum Space { OPEN, PROTECTED, UNKNOWN }
    public record Frame(long revision, long tick, Mode mode, Space space, int pressure,
                        boolean certain, boolean authoredPriority, boolean retreatAvailable) {
        public Frame {
            if (revision < 0 || tick < 0 || pressure < 0 || pressure > 100)
                throw new IllegalArgumentException("Invalid Director frame");
            Objects.requireNonNull(mode);
            Objects.requireNonNull(space);
        }
        boolean eligible() {
            return mode == Mode.EXPEDITION && space == Space.OPEN && certain
                && !authoredPriority && retreatAvailable;
        }
    }
    public record Entry(String id, Phase phase, int cost, int cooldown, int maxUses,
                        boolean qualified, boolean retreatSupported) {
        public Entry {
            if (id == null || !id.matches("[a-z][a-z0-9-]{0,31}") || phase == null
                || cost < 1 || cost > 16 || cooldown < 1 || cooldown > 3600
                || maxUses < 1 || maxUses > 16)
                throw new IllegalArgumentException("Invalid Director entry");
        }
    }
    // Opaque ownership by reference: another instance or even a forged matching value is refused.
    public static final class Proposal {
        private final long revision;
        private final String id;
        private Proposal(long revision, String id) { this.revision = revision; this.id = id; }
        public long revision() { return revision; }
        public String id() { return id; }
    }

    private record Use(long tick, int count) {}
    private final List<Entry> catalogue;
    private final Map<String, Use> uses = new HashMap<>();
    private final long seed;
    private Frame frame;
    private Proposal pending;
    private Phase phase = Phase.EXPLORE;
    private int remaining;
    private int smoothed;
    private long lastAccepted = -1;
    private int warmup;
    private boolean decidedThisTick;
    private long blockedThroughRevision = -1;

    public DirectorRhythm(Collection<Entry> catalogue, int budget, long seed) {
        if (catalogue == null || catalogue.size() > 32 || budget < 0 || budget > 64)
            throw new IllegalArgumentException("Invalid Director limits");
        this.catalogue = catalogue.stream().sorted(Comparator.comparing(Entry::id)).toList();
        if (this.catalogue.stream().map(Entry::id).distinct().count() != this.catalogue.size())
            throw new IllegalArgumentException("Duplicate Director id");
        this.remaining = budget;
        this.seed = seed;
    }
    /** Consecutive revisions are not required; when observations have a time gap, requalify rhythm. */
    public synchronized boolean observe(Frame next) {
        if (next == null || next.revision() <= blockedThroughRevision) return false;
        if (frame != null) {
            if (next.revision() < frame.revision()) return false;
            if (next.revision() == frame.revision()) {
                if (!next.equals(frame)) quarantine(next.revision());
                return false;
            }
            if (next.tick() < frame.tick()) {
                quarantine(next.revision());
                return false;
            }
        }
        boolean reset = frame == null || frame.revision() <= blockedThroughRevision
            || !frame.eligible() || next.tick() - frame.tick() > 120;
        boolean sameTick = frame != null && next.tick() == frame.tick();
        if (!sameTick) decidedThisTick = false;
        frame = next;
        pending = null;
        if (!next.eligible()) {
            phase = Phase.RECOVER; smoothed = 0; warmup = 0;
            return true;
        }
        if (reset) {
            phase = Phase.RECOVER; smoothed = next.pressure(); warmup = 0;
            return true;
        }
        if (sameTick) {
            // Admitted same-tick corrections may invalidate, never accelerate or preserve a candidate.
            phase = Phase.RECOVER; smoothed = Math.max(smoothed, next.pressure()); warmup = 0;
            return true;
        }
        smoothed = (2 * smoothed + next.pressure()) / 3;
        warmup = Math.min(2, warmup + 1);
        phase = switch (phase) {
            case EXPLORE -> smoothed >= 45 ? Phase.BUILD : Phase.EXPLORE;
            case BUILD -> smoothed >= 72 ? Phase.PEAK : smoothed <= 32 ? Phase.EXPLORE : Phase.BUILD;
            case PEAK -> smoothed <= 58 ? Phase.RECOVER : Phase.PEAK;
            case RECOVER -> warmup >= 2 && smoothed <= 28 ? Phase.EXPLORE : Phase.RECOVER;
        };
        return true;
    }

    /** At most one proposal object per revision. No effect or charge on proposal. */
    public synchronized Optional<Proposal> suggest() {
        if (pending != null) return Optional.of(pending);
        if (frame == null || frame.revision() <= blockedThroughRevision
            || !frame.eligible() || decidedThisTick || warmup < 2
            || phase == Phase.RECOVER || phase == Phase.PEAK || smoothed >= 72
            || (lastAccepted >= 0 && frame.tick() - lastAccepted < 4)) return Optional.empty();
        var pool = catalogue.stream().filter(e -> e.qualified() && e.retreatSupported()
            && e.phase() == phase && e.cost() <= remaining
            && Optional.ofNullable(uses.get(e.id())).map(u -> u.count() < e.maxUses()
                && frame.tick() - u.tick() >= e.cooldown()).orElse(true)).toList();
        if (pool.isEmpty()) return Optional.empty();
        int least = pool.stream().mapToInt(e -> count(e.id())).min().orElseThrow();
        var novel = pool.stream().filter(e -> count(e.id()) == least).toList();
        int index = Math.floorMod(seed ^ Long.rotateLeft(frame.revision(), 23) ^ frame.tick(), novel.size());
        pending = new Proposal(frame.revision(), novel.get(index).id());
        return Optional.of(pending);
    }

    /** Books internal proposal budget only. Trusted host must provide exact current frame. No effects. */
    public synchronized boolean accept(Proposal proposal, Frame current) {
        if (proposal == null || proposal != pending || current == null) return false;
        if (!current.equals(frame)) {
            if (current.revision() >= frame.revision()) quarantine(current.revision());
            return false;
        }
        if (current.revision() <= blockedThroughRevision || !current.eligible() || decidedThisTick)
            return false;
        var entry = catalogue.stream().filter(e -> e.id().equals(proposal.id())).findFirst().orElseThrow();
        remaining -= entry.cost();
        uses.put(entry.id(), new Use(frame.tick(), count(entry.id()) + 1));
        lastAccepted = frame.tick(); pending = null; decidedThisTick = true;
        return true;
    }
    /** Declines this exact unaccepted proposal after an explicit current host-authorized
     * choice. Not a player-identity/consent verifier, effect cancellation, or game pause.
     * Suppresses proposals for this tick and re-enters normal recovery without spending
     * budget, usage or cooldown. The existing observations alone govern later recovery. */
    public synchronized boolean decline(Proposal proposal, Frame current) {
        if (proposal == null || proposal != pending || current == null) return false;
        if (!current.equals(frame)) {
            if (current.revision() >= frame.revision()) quarantine(current.revision());
            return false;
        }
        if (current.revision() <= blockedThroughRevision || !current.eligible() || decidedThisTick)
            return false;
        pending = null;
        decidedThisTick = true;
        phase = Phase.RECOVER;
        warmup = 0;
        return true;
    }
    private void quarantine(long revision) {
        blockedThroughRevision = Math.max(blockedThroughRevision, revision);
        pending = null;
        phase = Phase.RECOVER; smoothed = 0; warmup = 0;
    }
    private int count(String id) { return Optional.ofNullable(uses.get(id)).map(Use::count).orElse(0); }
    public synchronized Phase phase() { return phase; }
    public synchronized int remainingBudget() { return remaining; }
}
