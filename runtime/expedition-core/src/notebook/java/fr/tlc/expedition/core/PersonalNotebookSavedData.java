package fr.tlc.expedition.core;

import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.*;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.Tag;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.storage.DimensionDataStorage;

/** Optional private-history snapshot; never opens a world, provisions a file,
 * or saves automatically. The server owner must supply an independent current
 * revision/digest witness and commit a candidate before acknowledging a mutation.
 * No audience, prompt, actor session, shared bit or progression is serialized. */
public final class PersonalNotebookSavedData extends SavedData {
    private static final Set<String> FIELDS=Set.of("version","world","lineage","catalogue","trial","revision","personal");
    private static final int VERSION=1, ROW_BYTES=17;
    public record Scope(UUID world,UUID lineage,String catalogue,UUID trial) {
        public Scope { need(world!=null&&lineage!=null&&trial!=null&&hex(catalogue)); }
        @Override public String toString(){return "Scope[redacted]";}
    }
    public record Expected(Scope scope,long revision,String digest) {
        public Expected { need(scope!=null&&revision>=0&&hex(digest)); }
        @Override public String toString(){return "Expected[redacted]";}
    }
    /** A write candidate is not committed evidence. */
    public record Mutation(ObservationJournalState.Change change,PersonalNotebookSavedData candidate) {
        public Mutation { need(change!=null&&((change==ObservationJournalState.Change.CHANGED)==(candidate!=null))); }
    }

    private final Expected expected;
    private final Map<UUID,ObservationJournalState.Entry> privateEntries;

    private PersonalNotebookSavedData(Expected expected,Map<UUID,ObservationJournalState.Entry> entries,boolean dirty){
        this.expected=Objects.requireNonNull(expected);
        this.privateEntries=Map.copyOf(entries);
        need(digest(expected.scope(),expected.revision(),encode(privateEntries)).equals(expected.digest()));
        setDirty(dirty);
    }
    private static boolean hex(String s){return s!=null&&s.matches("[0-9a-f]{64}");}
    private static void need(boolean yes){if(!yes)throw new IllegalArgumentException("invalid or unexpected private notebook");}
    private static byte[] encode(Map<UUID,ObservationJournalState.Entry> entries){
        need(entries!=null&&entries.size()<=ObservationJournalState.MAX_ACTORS);
        var b=ByteBuffer.allocate(entries.size()*ROW_BYTES);
        for(UUID id:entries.keySet().stream().sorted().toList()){
            var e=entries.get(id);need(id!=null&&e!=null&&e.shared()==0);
            b.putLong(id.getMostSignificantBits()).putLong(id.getLeastSignificantBits()).put((byte)e.personal());
        }
        return b.array();
    }
    private static Map<UUID,ObservationJournalState.Entry> decode(byte[] raw){
        need(raw!=null&&raw.length%ROW_BYTES==0&&raw.length<=ROW_BYTES*ObservationJournalState.MAX_ACTORS);
        var b=ByteBuffer.wrap(raw);var result=new HashMap<UUID,ObservationJournalState.Entry>();UUID prior=null;
        while(b.hasRemaining()){
            UUID id=new UUID(b.getLong(),b.getLong());int bits=Byte.toUnsignedInt(b.get());
            need((prior==null||prior.compareTo(id)<0)&&bits>=1&&bits<=15);
            result.put(id,new ObservationJournalState.Entry(bits,0));prior=id;
        }
        return Map.copyOf(result);
    }
    private static String digest(Scope scope,long revision,byte[] rows){
        try{
            var sha=MessageDigest.getInstance("SHA-256");
            sha.update(("TLC_PERSONAL_NOTEBOOK_1\n"+scope.world()+"\n"+scope.lineage()+"\n"+
                scope.catalogue()+"\n"+scope.trial()+"\n"+revision+"\n").getBytes(StandardCharsets.US_ASCII));
            return HexFormat.of().formatHex(sha.digest(rows));
        }catch(NoSuchAlgorithmException e){throw new IllegalStateException(e);}
    }
    /** Explicit empty candidate only: the owner must establish it is a genuinely
     * new scope with no prior record. Never use as a missing-file fallback. */
    public static PersonalNotebookSavedData initial(Scope scope){
        need(scope!=null);
        return new PersonalNotebookSavedData(new Expected(scope,0,digest(scope,0,new byte[0])),Map.of(),true);
    }
    public Expected expected(){return expected;}
    /** Authenticated actor binding is the caller's responsibility. No bulk or public read API. */
    public OptionalInt personal(UUID actor){
        need(actor!=null);var e=privateEntries.get(actor);return e==null?OptionalInt.empty():OptionalInt.of(e.personal());
    }
    private Mutation changed(UUID actor,ObservationJournalState.Observation observation,int action){
        need(actor!=null);
        if(isDirty()||expected.revision()==Long.MAX_VALUE)return new Mutation(ObservationJournalState.Change.REFUSED,null);
        var j=new ObservationJournalState(privateEntries);
        var change=switch(action){
            case 0 -> j.record(actor,observation);
            case 1 -> j.erasePrivate(actor,observation);
            case 2 -> j.forget(actor);
            default -> throw new IllegalArgumentException("unknown private mutation");
        };
        return candidate(j,change);
    }
    private Mutation candidate(ObservationJournalState j,ObservationJournalState.Change change){
        if(change!=ObservationJournalState.Change.CHANGED)return new Mutation(change,null);
        long revision=expected.revision()+1;var entries=j.snapshot();
        return new Mutation(change,new PersonalNotebookSavedData(
            new Expected(expected.scope(),revision,digest(expected.scope(),revision,encode(entries))),entries,true));
    }
    /** One candidate/revision for a whole explicitly selected private edit.
     * Owner is the sole authority for applying or reversing that selection. */
    Mutation eraseSelection(UUID actor,int mask){return changeSelection(actor,mask,false);}
    Mutation restoreSelection(UUID actor,int mask){return changeSelection(actor,mask,true);}
    private Mutation changeSelection(UUID actor,int mask,boolean restore){
        need(actor!=null);
        if(isDirty()||expected.revision()==Long.MAX_VALUE)return new Mutation(ObservationJournalState.Change.REFUSED,null);
        var journal=new ObservationJournalState(privateEntries);
        return candidate(journal,restore?journal.restorePrivateSelection(actor,mask):journal.erasePrivateSelection(actor,mask));
    }
    public Mutation keep(UUID actor,ObservationJournalState.Observation observation){return changed(actor,observation,0);}
    public Mutation erase(UUID actor,ObservationJournalState.Observation observation){return changed(actor,observation,1);}
    public Mutation forget(UUID actor){return changed(actor,null,2);}

    public static PersonalNotebookSavedData load(CompoundTag tag,Expected expected){
        need(expected!=null&&tag!=null&&tag.getAllKeys().equals(FIELDS)
            &&tag.contains("version",Tag.TAG_INT)&&tag.getInt("version")==VERSION
            &&tag.contains("world",Tag.TAG_STRING)&&tag.contains("lineage",Tag.TAG_STRING)
            &&tag.contains("catalogue",Tag.TAG_STRING)&&tag.contains("trial",Tag.TAG_STRING)
            &&tag.contains("revision",Tag.TAG_LONG)&&tag.contains("personal",Tag.TAG_BYTE_ARRAY));
        Scope s=expected.scope();
        need(tag.getString("world").equals(s.world().toString())&&tag.getString("lineage").equals(s.lineage().toString())
            &&tag.getString("catalogue").equals(s.catalogue())&&tag.getString("trial").equals(s.trial().toString())
            &&tag.getLong("revision")==expected.revision());
        var rows=tag.getByteArray("personal");
        need(rows.length<=ROW_BYTES*ObservationJournalState.MAX_ACTORS&&digest(s,expected.revision(),rows).equals(expected.digest()));
        return new PersonalNotebookSavedData(expected,decode(rows),false);
    }
    public static Factory<PersonalNotebookSavedData> existingOnly(Expected expected){
        Objects.requireNonNull(expected);
        return new Factory<>(()->{throw new IllegalStateException("implicit notebook creation forbidden");},
            (tag,registry)->load(tag,expected));
    }
    /** Owner bounds compressed/decompressed storage first, selects correct world/lineage,
     * and obtains witness independently (never infer it from the accessed file). */
    public static PersonalNotebookSavedData requireExisting(DimensionDataStorage storage,Expected expected){
        Objects.requireNonNull(storage);Objects.requireNonNull(expected);
        var value=storage.get(existingOnly(expected),fileKey(expected.scope()));
        if(value==null||value.isDirty()||!value.expected.equals(expected))
            throw new IllegalStateException("private notebook missing, dirty, invalid or unexpected");
        return value;
    }
    public static String fileKey(Scope scope){
        need(scope!=null);return "tlc_notebook_"+digest(scope,0,new byte[0]);
    }
    @Override public CompoundTag save(CompoundTag tag,HolderLookup.Provider registry){
        need(tag!=null&&tag.getAllKeys().isEmpty());var s=expected.scope();
        tag.putInt("version",VERSION);tag.putString("world",s.world().toString());tag.putString("lineage",s.lineage().toString());
        tag.putString("catalogue",s.catalogue());tag.putString("trial",s.trial().toString());tag.putLong("revision",expected.revision());
        tag.putByteArray("personal",encode(privateEntries));return tag;
    }
}
