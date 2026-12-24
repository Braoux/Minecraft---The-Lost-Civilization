package fr.tlc.expedition.core;

import java.io.IOException;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;
import java.util.Objects;
import java.util.Set;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.Tag;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.storage.DimensionDataStorage;
import static fr.tlc.expedition.core.CrewVoyageRoles.Checkpoint;
import static fr.tlc.expedition.core.CrewVoyageCheckpointCodec.Scope;

/** Immutable server-side checkpoint data. Explicit creation and existing-only
 * read. No component chooses a live world, writes a file or promotes a
 * checkpoint automatically. A trusted host owns save ordering and exact digest.
 */
public final class CrewVoyageSavedData extends SavedData {
    private static final Set<String> FIELDS=Set.of("version","checkpoint");
    /** This witness must come from an independently trusted save/revision record. */
    public record Expected(Scope scope,String digest) {
        public Expected {
            need(scope!=null && digest!=null && digest.matches("[0-9a-f]{64}"));
        }
    }
    private final Expected expected;
    private final Checkpoint checkpoint;
    private final byte[] payload;

    private CrewVoyageSavedData(Expected expected,Checkpoint checkpoint,byte[] payload,boolean dirty){
        this.expected=expected;this.checkpoint=checkpoint;this.payload=payload.clone();setDirty(dirty);
    }
    private static void need(boolean yes){if(!yes)throw new IllegalArgumentException("invalid or unexpected crew data");}
    public static String digest(byte[] raw) {
        try{return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(raw));}
        catch(NoSuchAlgorithmException e){throw new IllegalStateException(e);}
    }
    private static Checkpoint decode(byte[] payload,Expected expected){
        need(payload!=null&&expected!=null&&payload.length<=CrewVoyageCheckpointCodec.MAX_BYTES
             &&digest(payload).equals(expected.digest()));
        try{return CrewVoyageCheckpointCodec.decode(expected.scope(),payload);}
        catch(IOException refused){throw new IllegalArgumentException("invalid or unexpected crew data");}
    }

    /** Explicit creation of a new immutable candidate only, not a storage operation. */
    public static CrewVoyageSavedData create(Checkpoint checkpoint,Expected expected){
        need(checkpoint!=null&&expected!=null);
        try{
            byte[] raw=CrewVoyageCheckpointCodec.encode(expected.scope(),checkpoint);
            need(decode(raw,expected).equals(checkpoint));
            return new CrewVoyageSavedData(expected,checkpoint,raw,true);
        }catch(IOException refused){throw new IllegalArgumentException("invalid or unexpected crew data");}
    }

    public Checkpoint checkpoint(){return checkpoint;}
    public Expected expected(){return expected;}
    /** A cached SavedData from another expected identity must never pass requireExisting. */
    public static CrewVoyageSavedData load(CompoundTag tag,Expected expected){
        need(tag!=null&&expected!=null&&tag.getAllKeys().equals(FIELDS)
            &&tag.contains("version",Tag.TAG_INT)&&tag.getInt("version")==1
            &&tag.contains("checkpoint",Tag.TAG_BYTE_ARRAY));
        byte[] raw=tag.getByteArray("checkpoint");
        need(raw.length<=CrewVoyageCheckpointCodec.MAX_BYTES);
        byte[] stable=raw.clone();
        var checkpoint=decode(stable,expected);
        return new CrewVoyageSavedData(expected,checkpoint,stable,false);
    }

    public static Factory<CrewVoyageSavedData> existingOnly(Expected expected){
        Objects.requireNonNull(expected);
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
        if(data==null||!data.expected.equals(expected)||data.isDirty())
            throw new IllegalStateException("crew file missing, dirty, invalid or unexpected");
        return data;
    }

    public static String fileKey(Scope scope){return "tlc_crew_"+scope.session();}
    @Override public CompoundTag save(CompoundTag tag,HolderLookup.Provider registry){
        need(tag!=null&&tag.getAllKeys().isEmpty());
        tag.putInt("version",1);tag.putByteArray("checkpoint",payload.clone());
        return tag;
    }
}
