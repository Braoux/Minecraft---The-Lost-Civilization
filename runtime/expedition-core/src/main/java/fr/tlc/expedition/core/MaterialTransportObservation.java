package fr.tlc.expedition.core;

import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.UUID;
import fr.tlc.expedition.core.FundingTransferRecovery.Slot;

/**
 * Pure bounded comparison of an independently observed material-transport
 * attempt against an author-selected functional envelope. Multiple actual
 * methods may satisfy the same envelope. No native observation, authority,
 * transfer, receipt, journal, progress grant, recipe, effect dispatch, or
 * proof that the supplied evidence is authentic. The owner must establish
 * those prerequisites independently; MATCHES_BOUNDED_DELTA is arithmetic
 * consistency only, not success, a historical fact, or a permission.
 */
public final class MaterialTransportObservation {
    private MaterialTransportObservation() {}
    public static final int MAX_SLOTS = 128;
    private static final UUID ZERO = new UUID(0,0);

    private static void need(boolean yes) {
        if (!yes) throw new IllegalArgumentException("material observation refused");
    }
    private static boolean id(UUID id) { return id != null && !ZERO.equals(id); }
    private static boolean pin(String digest) {
        return digest != null && digest.matches("[0-9a-f]{64}");
    }
    private static boolean material(String value) {
        return value != null && value.length() <= 128 && value.matches("[a-z0-9_.-]+:[a-z0-9_./-]+");
    }

    /** Opaque internal binding chosen by the trusted owner, not a client. */
    public record Scope(UUID world, String dimension, UUID site, UUID session,
                        UUID attempt, long epoch, String boundaryDigest) {
        public Scope {
            need(id(world) && material(dimension) && id(site) && id(session)
                    && id(attempt) && epoch >= 0 && pin(boundaryDigest));
        }
        @Override public String toString() { return "MaterialObservationScope[redacted]"; }
    }

    /** Exact item identity including independently established component
     * digest; a name or count alone is not equivalence. */
    public record Material(String item, String componentsDigest) {
        public Material { need(material(item) && pin(componentsDigest)); }
        @Override public String toString() { return "MaterialObservationItem[redacted]"; }
    }
    public enum Zone { SOURCE, DESTINATION, GUARD }
    private record SlotKey(UUID container, int index) {}
    public record SlotBinding(UUID container, int index, int capacity, Zone zone) {
        public SlotBinding {
            need(id(container) && index >= 0 && index < 256 && capacity >= 1
                    && capacity <= 64 && zone != null);
        }
        private SlotKey key() { return new SlotKey(container,index); }
        @Override public String toString() { return "MaterialObservationSlotBinding[redacted]"; }
    }

    /** Owner/author declares result envelope, exact bounded slots and guards.
     * SOURCE and DESTINATION must use distinct container identities. GUARD
     * may describe separate protected slots in either or other containers.
     * No blueprint, method, or progression criterion is approved here. */
    public record Spec(Scope scope, Material target, int minimum, int maximum,
                       List<SlotBinding> slots) {
        public Spec {
            need(scope != null && target != null && slots != null
                    && slots.size() >= 2 && slots.size() <= MAX_SLOTS
                    && minimum >= 1 && maximum >= minimum && maximum <= MAX_SLOTS*64);
            need(slots.stream().allMatch(Objects::nonNull));
            slots = List.copyOf(slots);
            Set<SlotKey> seen = new HashSet<>();
            Set<UUID> sources = new HashSet<>(), destinations = new HashSet<>();
            int sourceCapacity = 0, destCapacity = 0;
            for (SlotBinding b : slots) {
                need(seen.add(b.key()));
                if (b.zone() == Zone.SOURCE) {
                    sources.add(b.container()); sourceCapacity += b.capacity();
                } else if (b.zone() == Zone.DESTINATION) {
                    destinations.add(b.container()); destCapacity += b.capacity();
                }
            }
            need(!sources.isEmpty() && !destinations.isEmpty()
                    && sources.stream().noneMatch(destinations::contains)
                    && maximum <= sourceCapacity && maximum <= destCapacity);
        }
        @Override public String toString() { return "MaterialObservationSpec[redacted]"; }
    }

    /** Narrow, component-attested inventory portion of a future observation.
     * Exactly two complete 27-slot dedicated barrels in source/destination
     * order. The owner proves actual provenance/selection; this record
     * validates shape and never invents an outside-boundary digest, operation,
     * Frame, Physical, authority or movement. */
    public record DedicatedBarrelPair(Scope scope,long tick,long ordinal,UUID witness,
            UUID sourceId,int sourceIndex,UUID destinationId,int destinationIndex,List<Slot> slots){
        private static final int CAP=27;
        private static final Set<String> PLAIN=Set.of("minecraft:stone","minecraft:cobblestone",
            "minecraft:stone_bricks","minecraft:polished_andesite");
        public DedicatedBarrelPair {
            need(scope!=null&&tick>=0&&ordinal>=0&&id(witness)&&id(sourceId)&&id(destinationId)
                &&!sourceId.equals(destinationId)&&sourceIndex>=0&&sourceIndex<CAP&&destinationIndex>=0
                &&destinationIndex<CAP&&slots!=null&&slots.size()==CAP*2&&slots.stream().allMatch(Objects::nonNull));
            slots=List.copyOf(slots);
            for(int i=0;i<slots.size();i++){
                Slot slot=slots.get(i);
                UUID container=i<CAP?sourceId:destinationId;
                need(container.equals(slot.containerId())&&slot.index()==i%CAP&&slot.capacity()==64
                    &&(slot.count()==0||(PLAIN.contains(slot.item())&&!slot.componentsDigest().equals("0".repeat(64)))));
            }
        }
        public Slot selectedSource(){return slots.get(sourceIndex);}
        public Slot selectedDestination(){return slots.get(CAP+destinationIndex);}
        /** The rest of the two barrels, not the protected world boundary. */
        public List<Slot> unselectedSlots(){
            var result=new java.util.ArrayList<Slot>(CAP*2-2);
            for(int i=0;i<slots.size();i++)if(i!=sourceIndex&&i!=CAP+destinationIndex)result.add(slots.get(i));
            return List.copyOf(result);
        }
        @Override public String toString(){return "DedicatedBarrelPair[redacted]";}
    }

    public enum Sample { COMPLETE, UNKNOWN }
    /** A complete frame enumerates all selected slots exactly. outsideDigest
     * describes the independently observed protected boundary excluding the
     * selected slots and documented intended operation state. Never derive it
     * from the proposal. UNKNOWN carries no partial slot values or digest. */
    public record Frame(Scope scope, long tick, long ordinal, UUID witness,
                        Sample sample, String outsideDigest, List<Slot> slots) {
        public Frame {
            need(scope != null && tick >= 0 && ordinal >= 0 && id(witness) && sample != null
                    && slots != null && slots.size() <= MAX_SLOTS);
            need(slots.stream().allMatch(Objects::nonNull));
            slots = List.copyOf(slots);
            if (sample == Sample.COMPLETE) {
                need(pin(outsideDigest) && !slots.isEmpty());
            } else {
                need(outsideDigest == null && slots.isEmpty());
            }
            Set<SlotKey> seen = new HashSet<>();
            for (Slot s : slots)
                need(id(s.containerId()) && seen.add(new SlotKey(s.containerId(),s.index())));
        }
        @Override public String toString() { return "MaterialObservationFrame[redacted]"; }
    }

    /** Narrow bridge for one two-slot transfer. The trusted owner must
     * independently assemble the COMPLETE frame for exactly these 54 slots,
     * with an actual, separately measured outside-boundary digest excluding
     * ALL 54 enumerated slots (never the declared expected boundary pin).
     * Scope/tick/ordinal/witness are the same composite observation. The pair
     * alone is insufficient; no Frame, observation, authority or receipt is
     * manufactured here. Shape/equality checks do not prove external origin.
     *
     * The two selected slots are mutable within the proposed intent; merge
     * the 52 independently observed remaining slots into the exact protected
     * witness required by FundingTransferRecovery.Physical. No item or count
     * from either selected slot is included in that protected witness. */
    public static java.util.Optional<FundingTransferRecovery.Physical> transferPhysical(
            DedicatedBarrelPair pair,Frame complete){
        if(pair==null||complete==null||complete.sample()!=Sample.COMPLETE
            ||!pair.scope().equals(complete.scope())||pair.tick()!=complete.tick()
            ||pair.ordinal()!=complete.ordinal()||!pair.witness().equals(complete.witness())
            ||!pair.slots().equals(complete.slots())||!pin(complete.outsideDigest())
            ||complete.outsideDigest().equals("0".repeat(64))
            ||pair.scope().boundaryDigest().equals("0".repeat(64))
            ||pair.scope().boundaryDigest().equals(complete.outsideDigest()))return java.util.Optional.empty();
        var scope=pair.scope();
        // Canonical ASCII fields are validated by the existing records:
        // UUIDs, registry names, fixed hex digests and bounded integers only.
        // Include exact attempt/selection and declared scope separately from
        // actual outside observation. Exclude tick/ordinal/sample witness so
        // before/after within the same attempt can compare identical guards.
        StringBuilder text=new StringBuilder("tlc-dedicated-barrel-protected-v1\n");
        text.append(scope.world()).append('\n').append(scope.dimension()).append('\n')
            .append(scope.site()).append('\n').append(scope.session()).append('\n').append(scope.attempt()).append('\n')
            .append(scope.epoch()).append('\n').append(scope.boundaryDigest()).append('\n').append(complete.outsideDigest()).append('\n')
            .append(pair.sourceId()).append('\n').append(pair.sourceIndex()).append('\n')
            .append(pair.destinationId()).append('\n').append(pair.destinationIndex()).append('\n');
        for(Slot slot:pair.unselectedSlots()){
            text.append(slot.containerId()).append('\n').append(slot.index()).append('\n').append(slot.capacity()).append('\n')
                .append(slot.count()).append('\n').append(slot.count()==0?"-":slot.item()).append('\n')
                .append(slot.count()==0?"-":slot.componentsDigest()).append('\n');
        }
        try{
            byte[] raw=text.toString().getBytes(java.nio.charset.StandardCharsets.US_ASCII);
            String guard=java.util.HexFormat.of().formatHex(java.security.MessageDigest.getInstance("SHA-256").digest(raw));
            return java.util.Optional.of(new FundingTransferRecovery.Physical(scope.world(),scope.dimension(),
                pair.selectedSource(),pair.selectedDestination(),guard));
        }catch(java.security.NoSuchAlgorithmException impossible){
            throw new IllegalStateException("protected material digest unavailable");
        }
    }

    public enum OperationResult { OBSERVED, UNKNOWN }
    /** An independent native owner must witness the authorized actual
     * operation and its exact temporal scope, no extra unobserved changes.
     * This record merely binds that externally supplied assertion; it is
     * not authentication, causality proof, permission, or a client report. */
    public record Operation(Scope scope, UUID before, UUID after,
                            long beforeOrdinal, long afterOrdinal,
                            UUID witness, OperationResult result) {
        public Operation {
            need(scope != null && id(before) && id(after) && !before.equals(after)
                    && beforeOrdinal >= 0 && afterOrdinal > beforeOrdinal && result != null);
            if (result == OperationResult.OBSERVED)
                need(id(witness) && !witness.equals(before) && !witness.equals(after));
            else need(witness == null);
        }
        @Override public String toString() { return "MaterialObservationOperation[redacted]"; }
    }

    public enum Classification {
        UNKNOWN, SCOPE_OR_SEQUENCE_CONFLICT, BOUNDARY_CONFLICT,
        MATERIAL_CONFLICT, BELOW_TARGET, ABOVE_BOUND, MATCHES_BOUNDED_DELTA
    }

    private static Map<SlotKey,Slot> indexed(Frame frame) {
        Map<SlotKey,Slot> result = new HashMap<>();
        for (Slot s : frame.slots()) {
            if (result.put(new SlotKey(s.containerId(),s.index()),s) != null)
                return Map.of();
        }
        return result;
    }

    private static boolean targetOrEmpty(Slot s, Material target) {
        return s.count() == 0 || (target.item().equals(s.item())
                && target.componentsDigest().equals(s.componentsDigest()));
    }

    /**
     * Compare a conserved target item transported among a bounded set of
     * actual selected slots. A valid alternative path/mechanism is not
     * required to match a fixed design. This does NOT model transformations,
     * recipes, fluid/energy, uncontrolled resources, real motion, or a
     * transfer transaction. It rejects unexpected changes and inconsistent
     * quantity; unknown evidence is never credited. Only the exact existing
     * owner/oracle of campaign facts may separately establish any progression.
     */
    public static Classification classify(Spec spec, Frame before, Frame after, Operation operation) {
        if (spec == null || before == null || after == null || operation == null)
            return Classification.UNKNOWN;
        Scope scope = spec.scope();
        if (!scope.equals(before.scope()) || !scope.equals(after.scope()) || !scope.equals(operation.scope())
                || before.ordinal() >= after.ordinal() || before.tick() > after.tick()
                || before.witness().equals(after.witness())
                || !before.witness().equals(operation.before()) || !after.witness().equals(operation.after())
                || before.ordinal() != operation.beforeOrdinal() || after.ordinal() != operation.afterOrdinal())
            return Classification.SCOPE_OR_SEQUENCE_CONFLICT;
        if (before.sample() != Sample.COMPLETE || after.sample() != Sample.COMPLETE
                || operation.result() != OperationResult.OBSERVED)
            return Classification.UNKNOWN;
        if (!before.outsideDigest().equals(after.outsideDigest()))
            return Classification.BOUNDARY_CONFLICT;
        var left = indexed(before);
        var right = indexed(after);
        Set<SlotKey> bound = new HashSet<>();
        for (SlotBinding binding : spec.slots()) bound.add(binding.key());
        if (!left.keySet().equals(bound) || !right.keySet().equals(bound))
            return Classification.BOUNDARY_CONFLICT;

        int removed = 0, received = 0;
        for (SlotBinding binding : spec.slots()) {
            Slot a = left.get(binding.key()), b = right.get(binding.key());
            if (a.capacity() != binding.capacity() || b.capacity() != binding.capacity())
                return Classification.BOUNDARY_CONFLICT;
            if (a.equals(b)) continue;
            if (binding.zone() == Zone.GUARD)
                return Classification.BOUNDARY_CONFLICT;
            if (!targetOrEmpty(a,spec.target()) || !targetOrEmpty(b,spec.target()))
                return Classification.MATERIAL_CONFLICT;
            if (binding.zone() == Zone.SOURCE) {
                if (a.count() <= b.count()) return Classification.MATERIAL_CONFLICT;
                removed += a.count() - b.count();
            } else {
                if (b.count() <= a.count()) return Classification.MATERIAL_CONFLICT;
                received += b.count() - a.count();
            }
        }
        if (removed != received) return Classification.MATERIAL_CONFLICT;
        if (received < spec.minimum()) return Classification.BELOW_TARGET;
        if (received > spec.maximum()) return Classification.ABOVE_BOUND;
        return Classification.MATCHES_BOUNDED_DELTA;
    }
}
