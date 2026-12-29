package fr.tlc.expedition.core;

import java.io.IOException;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;
import java.util.Objects;
import java.util.Optional;
import java.util.Set;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.Tag;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.storage.DimensionDataStorage;
import static fr.tlc.expedition.core.CrewVoyageRoles.Checkpoint;
import static fr.tlc.expedition.core.CrewVoyageRoles.Completion;
import static fr.tlc.expedition.core.CrewVoyageRoles.Fence;
import static fr.tlc.expedition.core.CrewVoyageCheckpointCodec.Scope;

/** Immutable server-side checkpoint data. Explicit creation and existing-only
 * read. No component chooses a live world, writes a file or promotes a
 * checkpoint automatically. A trusted host owns save ordering and exact digest.
 */
public final class CrewVoyageSavedData extends SavedData {
    private static final boolean TERMINAL_ACTIVATION=false;
    private static final Set<String> FIELDS=Set.of("version","checkpoint");
    private static final Set<String> TERMINAL_FIELDS=Set.of("version","completion");
    /** The independent witness selects the lineage, digest and record kind;
     * never fall back to an older checkpoint after terminal publication. */
    public enum RecordKind { CHECKPOINT, COMPLETION }
    public record Expected(Scope scope,String digest,RecordKind kind) {
        /** Historical constructor remains active-checkpoint only. */
        public Expected(Scope scope,String digest){this(scope,digest,RecordKind.CHECKPOINT);}
        public Expected {
            need(scope!=null && digest!=null && digest.matches("[0-9a-f]{64}")&&kind!=null);
        }
    }
    private final Expected expected;
    private final Checkpoint checkpoint;
    private final Completion completion;
    private final byte[] payload;

    private CrewVoyageSavedData(Expected expected,Checkpoint checkpoint,Completion completion,byte[] payload,boolean dirty){
        need((checkpoint==null)!=(completion==null)&&expected!=null
            &&(checkpoint!=null)==(expected.kind()==RecordKind.CHECKPOINT));
        this.expected=expected;this.checkpoint=checkpoint;this.completion=completion;this.payload=payload.clone();setDirty(dirty);
    }
    private static void need(boolean yes){if(!yes)throw new IllegalArgumentException("invalid or unexpected crew data");}
    public static String digest(byte[] raw) {
        try{return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(raw));}
        catch(NoSuchAlgorithmException e){throw new IllegalStateException(e);}
    }
    private static Checkpoint decode(byte[] payload,Expected expected){
        need(payload!=null&&expected!=null&&expected.kind()==RecordKind.CHECKPOINT&&payload.length<=CrewVoyageCheckpointCodec.MAX_BYTES
             &&digest(payload).equals(expected.digest()));
        try{return CrewVoyageCheckpointCodec.decode(expected.scope(),payload);}
        catch(IOException refused){throw new IllegalArgumentException("invalid or unexpected crew data");}
    }

    /** Explicit creation of a new immutable candidate only, not a storage operation. */
    public static CrewVoyageSavedData create(Checkpoint checkpoint,Expected expected){
        need(checkpoint!=null&&expected!=null&&expected.kind()==RecordKind.CHECKPOINT);
        try{
            byte[] raw=CrewVoyageCheckpointCodec.encode(expected.scope(),checkpoint);
            need(decode(raw,expected).equals(checkpoint));
            return new CrewVoyageSavedData(expected,checkpoint,null,raw,true);
        }catch(IOException refused){throw new IllegalArgumentException("invalid or unexpected crew data");}
    }

    /** Terminal data never supplies an active model recovery checkpoint. */
    public Checkpoint checkpoint(){need(checkpoint!=null);return checkpoint;}
    public Optional<Completion> completion(){return Optional.ofNullable(completion);}
    public Expected expected(){return expected;}
    /** A cached SavedData from another expected identity must never pass requireExisting. */
    public static CrewVoyageSavedData load(CompoundTag tag,Expected expected){
        need(tag!=null&&expected!=null&&expected.kind()==RecordKind.CHECKPOINT&&tag.getAllKeys().equals(FIELDS)
            &&tag.contains("version",Tag.TAG_INT)&&tag.getInt("version")==1
            &&tag.contains("checkpoint",Tag.TAG_BYTE_ARRAY));
        byte[] raw=tag.getByteArray("checkpoint");
        need(raw.length<=CrewVoyageCheckpointCodec.MAX_BYTES);
        byte[] stable=raw.clone();
        var checkpoint=decode(stable,expected);
        return new CrewVoyageSavedData(expected,checkpoint,null,stable,false);
    }

    public static Factory<CrewVoyageSavedData> existingOnly(Expected expected){
        need(expected!=null&&expected.kind()==RecordKind.CHECKPOINT);
        return new Factory<>(()->{throw new IllegalStateException("implicit crew data creation forbidden");},
                             (tag,registry)->load(tag,expected));
    }

    /** Existing-only. Before this call the native host must bound the actual
     * compressed NBT and decompressed NBT, ensure trusted local storage and
     * identify the correct world/session/vehicle and expected save digest.
     * This adapter is not a storage CAS, not an atomic world save.
     */
    public static CrewVoyageSavedData requireExisting(DimensionDataStorage storage,Expected expected){
        Objects.requireNonNull(expected);
        var data=storage.get(existingOnly(expected),fileKey(expected.scope()));
        if(data==null||data.checkpoint==null||!data.expected.equals(expected)||data.isDirty())
            throw new IllegalStateException("crew file missing, dirty, invalid or unexpected");
        return data;
    }

    /** Same per-session storage lineage, independent terminal-only expected
     * receipt. No caller may choose this mode from file presence or cache. */
    private static Completion decodeCompleted(byte[] payload,Expected expected){
        need(payload!=null&&expected!=null&&expected.kind()==RecordKind.COMPLETION&&payload.length<=CrewVoyageCheckpointCodec.MAX_TERMINAL_BYTES
            &&digest(payload).equals(expected.digest()));
        try{return CrewVoyageCheckpointCodec.decodeCompletion(expected.scope(),payload);}
        catch(IOException refused){throw new IllegalArgumentException("invalid or unexpected crew data");}
    }
    /** Build the immutable terminal MODEL receipt candidate only. A future
     * host must independently verify terminal/fence, native arrival, exact
     * predecessor and world-save revision; never blindly overwrite v1 data. */
    public static CrewVoyageSavedData createCompleted(CrewVoyageRoles model,Fence terminalFence,
            CrewVoyageSavedData predecessor,Expected priorExpected,Expected expected){
        // Require an explicit independently selected active predecessor and
        // the exact actual terminal model, never a caller-assembled result.
        need(TERMINAL_ACTIVATION);
        need(model!=null&&terminalFence!=null&&predecessor!=null&&priorExpected!=null&&expected!=null
            &&priorExpected.kind()==RecordKind.CHECKPOINT&&expected.kind()==RecordKind.COMPLETION
            &&priorExpected.scope().equals(expected.scope())&&priorExpected.equals(predecessor.expected)
            &&predecessor.checkpoint!=null&&!predecessor.isDirty()
            &&digest(predecessor.payload).equals(priorExpected.digest()));
        var selected=model.completionForSave(terminalFence);
        need(selected.isPresent());var completion=selected.orElseThrow();
        need(completion.extendsPrior(predecessor.checkpoint));
        try{
            byte[] raw=CrewVoyageCheckpointCodec.encodeCompletion(expected.scope(),completion);
            need(decodeCompleted(raw,expected).equals(completion));
            return new CrewVoyageSavedData(expected,null,completion,raw,true);
        }catch(IOException refused){throw new IllegalArgumentException("invalid or unexpected crew data");}
    }
    /** Explicit terminal-only loader. Active v1 loader still refuses v2. */
    public static CrewVoyageSavedData loadCompleted(CompoundTag tag,Expected expected){
        need(TERMINAL_ACTIVATION);
        need(tag!=null&&expected!=null&&expected.kind()==RecordKind.COMPLETION&&tag.getAllKeys().equals(TERMINAL_FIELDS)
            &&tag.contains("version",Tag.TAG_INT)&&tag.getInt("version")==2
            &&tag.contains("completion",Tag.TAG_BYTE_ARRAY));
        byte[] raw=tag.getByteArray("completion");
        need(raw.length<=CrewVoyageCheckpointCodec.MAX_TERMINAL_BYTES);
        byte[] stable=raw.clone();
        var completion=decodeCompleted(stable,expected);
        return new CrewVoyageSavedData(expected,null,completion,stable,false);
    }
    public static Factory<CrewVoyageSavedData> existingCompletedOnly(Expected expected){
        need(TERMINAL_ACTIVATION);
        need(expected!=null&&expected.kind()==RecordKind.COMPLETION);
        return new Factory<>(()->{throw new IllegalStateException("implicit crew data creation forbidden");},
                           (tag,registry)->loadCompleted(tag,expected));
    }
    /** Independent owner already established terminal digest, same world
     * revision, compressed/decompressed bounds and no restore-active path. */
    public static CrewVoyageSavedData requireExistingCompleted(DimensionDataStorage storage,Expected expected){
        need(TERMINAL_ACTIVATION);
        Objects.requireNonNull(storage);
        var data=storage.get(existingCompletedOnly(expected),fileKey(expected.scope()));
        if(data==null||data.completion==null||!data.expected.equals(expected)||data.isDirty())
            throw new IllegalStateException("crew completion missing, dirty, invalid or unexpected");
        return data;
    }
    public static String fileKey(Scope scope){return "tlc_crew_"+scope.session();}
    @Override public CompoundTag save(CompoundTag tag,HolderLookup.Provider registry){
        need(tag!=null&&tag.getAllKeys().isEmpty());
        if(checkpoint!=null){tag.putInt("version",1);tag.putByteArray("checkpoint",payload.clone());}
        else{need(TERMINAL_ACTIVATION);tag.putInt("version",2);tag.putByteArray("completion",payload.clone());}
        return tag;
    }
}
