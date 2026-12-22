package fr.tlc.expedition.core;

import java.util.Objects;
import java.util.Set;
import java.util.UUID;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.Tag;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.storage.DimensionDataStorage;

/** Immutable snapshot adapter. External expected state is a fixture witness, not live receipt authority. */
public final class WorkFundingSavedData extends SavedData {
    public record Scope(UUID world, String dimension) {
        public Scope {
            need(world != null && dimension != null && dimension.length() <= 128
                 && dimension.matches("[a-z0-9_.-]+:[a-z0-9_./-]+"));
        }
    }
    public record Expected(Scope scope, WorkFundingLedger.Plan plan, long revision,
                           WorkFundingLedger knownLedger) {
        public Expected {
            need(scope != null && plan != null && revision >= 0
                 && knownLedger != null && knownLedger.plan().equals(plan));
        }
    }
    public record Snapshot(Scope scope, long revision, WorkFundingLedger ledger) {
        public Snapshot { need(scope != null && revision >= 0 && ledger != null); }
    }

    private static final Set<String> FIELDS = Set.of("version", "world", "dimension", "revision", "ledger");
    private final Snapshot snapshot;

    private WorkFundingSavedData(Snapshot snapshot, boolean dirty) {
        this.snapshot = snapshot;
        setDirty(dirty);
    }

    private static void need(boolean valid) {
        if (!valid) throw new IllegalArgumentException("invalid or unexpected funding snapshot");
    }

    private static boolean matches(Snapshot s, Expected e) {
        return e != null && s.scope().equals(e.scope()) && s.revision() == e.revision()
            && s.ledger().plan().equals(e.plan()) && s.ledger().equals(e.knownLedger());
    }

    /** Explicit provisioning only. Does not attach, overwrite, select or save a file. */
    public static WorkFundingSavedData create(Snapshot snapshot, Expected expected) {
        need(snapshot != null && matches(snapshot, expected));
        return new WorkFundingSavedData(snapshot, true);
    }

    public Snapshot snapshot() { return snapshot; }

    public static WorkFundingSavedData load(CompoundTag tag, Expected expected) {
        need(expected != null && tag != null && tag.getAllKeys().equals(FIELDS)
            && tag.contains("version", Tag.TAG_INT) && tag.getInt("version") == 1
            && tag.contains("world", Tag.TAG_STRING) && tag.contains("dimension", Tag.TAG_STRING)
            && tag.contains("revision", Tag.TAG_LONG) && tag.contains("ledger", Tag.TAG_COMPOUND));
        String world = tag.getString("world");
        String dimension = tag.getString("dimension");
        long revision = tag.getLong("revision");
        need(world.equals(expected.scope().world().toString()) && dimension.equals(expected.scope().dimension())
             && revision == expected.revision());
        var ledger = WorkFundingNbt.decode(tag.getCompound("ledger"), expected.plan());
        need(ledger.equals(expected.knownLedger()));
        return new WorkFundingSavedData(new Snapshot(expected.scope(), revision, ledger), false);
    }

    public static Factory<WorkFundingSavedData> existingOnly(Expected expected) {
        Objects.requireNonNull(expected);
        return new Factory<>(() -> { throw new IllegalStateException("implicit funding creation forbidden"); },
                             (tag, registry) -> load(tag, expected));
    }

    /** No automatic recovery, initialization, or dirty write. Caller chooses and owns storage. */
    public static WorkFundingSavedData requireExisting(DimensionDataStorage storage, Expected expected) {
        Objects.requireNonNull(expected);
        var data = storage.get(existingOnly(expected), fileKey(expected.plan()));
        // get can return a cached object that did not pass this factory, or null on invalid/missing.
        if (data == null || !matches(data.snapshot(), expected))
            throw new IllegalStateException("funding file missing, invalid or unexpected");
        return data;
    }

    public static String fileKey(WorkFundingLedger.Plan plan) { return "tlc_funding_" + plan.workId(); }

    @Override public CompoundTag save(CompoundTag tag, HolderLookup.Provider registry) {
        need(tag != null && tag.getAllKeys().isEmpty());
        tag.putInt("version", 1);
        tag.putString("world", snapshot.scope().world().toString());
        tag.putString("dimension", snapshot.scope().dimension());
        tag.putLong("revision", snapshot.revision());
        tag.put("ledger", WorkFundingNbt.encode(snapshot.ledger()));
        return tag;
    }
}
