package fr.tlc.expedition.core;

import java.util.*;
import java.io.ByteArrayOutputStream;
import java.io.DataOutputStream;
import java.io.IOException;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.regex.Pattern;

/** Pure, voluntary narrative choices, never real-life personality or gameplay authority. */
public final class NarrativeProfile {
    public static final int MAX_CONTEXTS=64, MAX_OPTIONS=8, MAX_ARCHETYPES=32, MAX_WEIGHT=3;
    private static final Pattern ID=Pattern.compile("[a-z][a-z0-9-]{0,47}");
    public enum Axis { CURIOSITY, PRUDENCE, SOLIDARITY, PRAGMATISM, AMBITION, AUTONOMY, TRUST, COORDINATION, EVIDENCE, PRESERVATION }
    public enum Participation { PERSONAL, COLLECTIVE, PASSIVE, REFUSED, ABSENT }
    public enum Change { APPLIED, REPLAY, REFUSED, NO_EVIDENCE }
    public enum Kind { NEUTRAL, INDETERMINATE, DOMINANT, HYBRID }

    public record Archetype(String id, Set<Axis> axes) {
        public Archetype {
            key(id);
            if(axes==null||axes.size()!=2)throw invalid();
            axes=Set.copyOf(axes);
        }
    }

    /** Positive hints only. Missing hints are not negative evidence. */
    public record Choice(String id, Map<Axis,Integer> weights) {
        public Choice {
            key(id);
            if(weights==null||weights.isEmpty()||weights.size()>3
                ||weights.entrySet().stream().anyMatch(e->e.getKey()==null||e.getValue()==null||e.getValue()<1||e.getValue()>MAX_WEIGHT))
                throw invalid();
            weights=Map.copyOf(weights);
        }
    }

    /** A context is a unique opportunity, not a repeatedly farmable action. */
    public record Context(String id, Map<String,Choice> choices) {
        public Context {
            key(id);
            if(choices==null||choices.size()<2||choices.size()>MAX_OPTIONS
                ||choices.entrySet().stream().anyMatch(e->e.getValue()==null||!e.getValue().id().equals(e.getKey())))
                throw invalid();
            choices=Map.copyOf(choices);
        }
    }

    public record Catalog(int revision, Map<String,Archetype> archetypes, Map<String,Context> contexts) {
        public Catalog {
            if(revision<1||archetypes==null||archetypes.isEmpty()||archetypes.size()>MAX_ARCHETYPES
                ||contexts==null||contexts.size()>MAX_CONTEXTS
                ||archetypes.entrySet().stream().anyMatch(e->e.getValue()==null||!e.getValue().id().equals(e.getKey()))
                ||contexts.entrySet().stream().anyMatch(e->e.getValue()==null||!e.getValue().id().equals(e.getKey())))
                throw invalid();
            archetypes=Map.copyOf(archetypes);contexts=Map.copyOf(contexts);
        }
        /** Full authored catalogue identity, not an authority or player export. */
        String identity(){
            return digest(out->{
                out.writeUTF("TLC-NARRATIVE-PROFILE-CATALOG-1");
                out.writeInt(revision);
                out.writeInt(archetypes.size());
                for(var entry:new TreeMap<>(archetypes).entrySet()){
                    out.writeUTF(entry.getKey());
                    var axes=entry.getValue().axes().stream().sorted(Comparator.comparing(Axis::name)).toList();
                    out.writeInt(axes.size());
                    for(var axis:axes)out.writeUTF(axis.name());
                }
                out.writeInt(contexts.size());
                for(var entry:new TreeMap<>(contexts).entrySet()){
                    out.writeUTF(entry.getKey());
                    var choices=entry.getValue().choices();out.writeInt(choices.size());
                    for(var choice:new TreeMap<>(choices).entrySet()){
                        out.writeUTF(choice.getKey());
                        var weights=choice.getValue().weights();out.writeInt(weights.size());
                        for(var axis:weights.keySet().stream().sorted(Comparator.comparing(Axis::name)).toList()){
                            out.writeUTF(axis.name());out.writeInt(weights.get(axis));
                        }
                    }
                }
            });
        }
    }

    /** Labels belong only to the owner's personal narrative view. HYBRID labels have equal rank. */
    public record Profile(Kind kind, List<String> labels) {
        public Profile {
            Objects.requireNonNull(kind);labels=List.copyOf(labels);
            if(switch(kind){case NEUTRAL,INDETERMINATE->!labels.isEmpty();
                case DOMINANT->labels.isEmpty()||labels.size()>2;case HYBRID->labels.size()!=2;})
                throw invalid();
        }
        // Avoid exposing labels accidentally through standard logging.
        @Override public String toString(){return "NarrativeProfile.View[private]";}
    }

    static final int CHECKPOINT_SCHEMA=1;
    /** Internal private candidate state, not a file/transport codec or player
     * view. Only retained authored context/choice IDs, not scores or labels.
     * Even its digest can be sensitive; never send it to other actors/logs. */
    record PrivateCheckpoint(int schema,UUID campaign,UUID owner,int catalogRevision,
            String catalogIdentity,long epoch,boolean optedIn,Map<String,String> decisions){
        PrivateCheckpoint{
            Objects.requireNonNull(campaign);Objects.requireNonNull(owner);
            if(schema!=CHECKPOINT_SCHEMA||catalogRevision<1||!digestSyntax(catalogIdentity)
                    ||epoch<0||(epoch==0&&optedIn)||decisions==null||decisions.size()>MAX_CONTEXTS
                    ||(!optedIn&&!decisions.isEmpty()))throw invalid();
            var sorted=new TreeMap<String,String>();
            for(var entry:decisions.entrySet())sorted.put(key(entry.getKey()),key(entry.getValue()));
            decisions=Collections.unmodifiableMap(sorted);
        }
        String identity(){return digest(out->{
            out.writeUTF("TLC-NARRATIVE-PROFILE-CHECKPOINT-1");out.writeInt(schema);
            writeUuid(out,campaign);writeUuid(out,owner);
            out.writeInt(catalogRevision);out.writeUTF(catalogIdentity);out.writeLong(epoch);
            out.writeBoolean(optedIn);out.writeInt(decisions.size());
            for(var entry:decisions.entrySet()){
                out.writeUTF(entry.getKey());out.writeUTF(entry.getValue());
            }
        });}
        @Override public String toString(){return "NarrativeProfile.Checkpoint[private]";}
    }
    /** Opaque prepared successor. No live profile until an independent future
     * owner has actually committed and read it back (CAS + anti-rollback
     * anchor). This pure check cannot attest durability or provenance itself. */
    static final class PreparedRestore {
        private Catalog target;
        private PrivateCheckpoint successor;
        private String priorDigest;
        private boolean spent;
        private PreparedRestore(Catalog target,PrivateCheckpoint successor,String priorDigest){
            this.target=target;this.successor=successor;this.priorDigest=priorDigest;
        }
        synchronized PrivateCheckpoint checkpointForCommit(){
            if(spent)throw new IllegalStateException("narrative profile preparation closed");
            return successor;
        }
        synchronized String expectedSourceDigestForCas(){
            if(spent)throw new IllegalStateException("narrative profile preparation closed");
            return priorDigest;
        }
        /** One-shot even on refusal. The trusted owner must supply the actual
         * winning CAS from exactly this source digest, committed readback and
         * independently pinned result digest, never simply echo this candidate
         * or another writer's identical commit. Exactly one active preparation
         * per owner/lineage; retire the former aggregate before prepare. */
        synchronized Optional<NarrativeProfile> openCommitted(PrivateCheckpoint actualReadback,
                String independentlyVerifiedPriorDigest,String independentlyVerifiedDigest){
            if(spent)return Optional.empty();
            spent=true;
            try{
                if(!priorDigest.equals(independentlyVerifiedPriorDigest)||!successor.equals(actualReadback)
                        ||!digestSyntax(independentlyVerifiedDigest)
                        ||!successor.identity().equals(independentlyVerifiedDigest)
                        ||!validCheckpoint(successor.campaign(),successor.owner(),target,
                            actualReadback,successor.epoch(),independentlyVerifiedDigest))return Optional.empty();
                var restored=new NarrativeProfile(successor.campaign(),successor.owner(),target);
                restored.epoch=successor.epoch();restored.optedIn=successor.optedIn();
                restored.decisions.putAll(successor.decisions());
                return Optional.of(restored);
            }finally{
                // Release this spent holder's private refs, not an erasure of
                // external copies or proof of JVM/storage forensic deletion.
                target=null;successor=null;priorDigest=null;
            }
        }
        @Override public String toString(){return "NarrativeProfile.PreparedRestore[private]";}
    }

    private final UUID campaign,owner;
    private final Catalog catalog;
    private final Map<String,String> decisions=new HashMap<>();
    private boolean optedIn;
    private long epoch;

    /** One aggregate per campaign and player. A trusted host owns it, never a client. */
    public NarrativeProfile(UUID campaign,UUID owner,Catalog catalog){
        this.campaign=Objects.requireNonNull(campaign);this.owner=Objects.requireNonNull(owner);
        this.catalog=Objects.requireNonNull(catalog);
    }

    private boolean owns(UUID campaign,UUID actor){return this.campaign.equals(campaign)&&owner.equals(actor);}
    private boolean current(UUID campaign,UUID actor,long expected){return owns(campaign,actor)&&epoch==expected;}
    public synchronized OptionalLong epoch(UUID campaign,UUID actor){
        return owns(campaign,actor)?OptionalLong.of(epoch):OptionalLong.empty();
    }
    /** Explicit private owner preference; opt-out erases all observations. */
    public synchronized Change consent(UUID campaign,UUID actor,long expected,boolean optIn){
        if(!current(campaign,actor,expected))return Change.REFUSED;
        if(epoch==Long.MAX_VALUE){
            // Privacy overrides exhaustion: exact terminal withdrawal only.
            // No wrapped/decremented epoch, re-opt-in or later admission.
            if(optedIn&&!optIn){optedIn=false;decisions.clear();return Change.APPLIED;}
            return !optedIn&&!optIn?Change.REPLAY:Change.REFUSED;
        }
        if(optedIn==optIn)return Change.REPLAY;
        optedIn=optIn;decisions.clear();epoch++;return Change.APPLIED;
    }
    /** Explicit owner reset; keeps consent, invalidates all in-flight decisions. */
    public synchronized Change reset(UUID campaign,UUID actor,long expected){
        if(!current(campaign,actor,expected)||epoch==Long.MAX_VALUE)return Change.REFUSED;
        decisions.clear();epoch++;return Change.APPLIED;
    }

    /**
     * Host certifies identity, explicit personal choice and authored context.
     * Replaying the same context and option is idempotent; another option conflicts.
     * No scoring on passive observation, group vote, refusal or absence.
     */
    public synchronized Change observe(UUID campaign,UUID actor,long expected,Participation participation,
                                      String context,String option){
        if(!current(campaign,actor,expected)||epoch==Long.MAX_VALUE||participation==null)return Change.REFUSED;
        if(!optedIn||participation!=Participation.PERSONAL)return Change.NO_EVIDENCE;
        if(context==null||option==null)return Change.REFUSED;
        var declared=catalog.contexts().get(context);
        if(declared==null||!declared.choices().containsKey(option))return Change.REFUSED;
        var old=decisions.get(context);
        if(old!=null)return old.equals(option)?Change.REPLAY:Change.REFUSED;
        if(decisions.size()>=MAX_CONTEXTS)return Change.REFUSED;
        decisions.put(context,option);return Change.APPLIED;
    }

    /** Current private candidate only. Epoch fences consent/reset, not every
     * choice; a future durable owner must CAS the complete checkpoint digest. */
    synchronized Optional<PrivateCheckpoint> checkpoint(UUID campaign,UUID actor,long expected){
        if(!current(campaign,actor,expected))return Optional.empty();
        return Optional.of(new PrivateCheckpoint(CHECKPOINT_SCHEMA,this.campaign,owner,
            catalog.revision(),catalog.identity(),epoch,optedIn,decisions));
    }

    /** Source checkpoint and epoch/digest must be independently selected by
     * the private owner from its actual atomic state and anti-rollback anchor.
     * Merely hashing a supplied checkpoint does not grant restoration. */
    static Optional<PreparedRestore> prepareRestore(UUID campaign,UUID owner,Catalog catalog,
            PrivateCheckpoint source,long expectedEpoch,String independentlyExpectedDigest){
        return prepare(campaign,owner,catalog,catalog,source,expectedEpoch,independentlyExpectedDigest);
    }
    /** Additions of new contexts only, with unchanged archetypes and all old
     * choices/weights. A new archetype could reinterpret OLD choices, so it
     * needs a separate explicit migration decision and is refused here. */
    static Optional<PreparedRestore> prepareMigration(UUID campaign,UUID owner,Catalog old,Catalog next,
            PrivateCheckpoint source,long expectedEpoch,String independentlyExpectedDigest){
        if(old==null||next==null||old.revision()==Integer.MAX_VALUE||next.revision()!=old.revision()+1
                ||!old.archetypes().equals(next.archetypes())
                ||!next.contexts().entrySet().containsAll(old.contexts().entrySet()))return Optional.empty();
        return prepare(campaign,owner,old,next,source,expectedEpoch,independentlyExpectedDigest);
    }
    private static Optional<PreparedRestore> prepare(UUID campaign,UUID owner,Catalog original,Catalog target,
            PrivateCheckpoint source,long expectedEpoch,String independentlyExpectedDigest){
        // Preserve room for one ordinary revocation after advancing the epoch.
        if(expectedEpoch>=Long.MAX_VALUE-1||!validCheckpoint(campaign,owner,original,source,expectedEpoch,
                independentlyExpectedDigest))return Optional.empty();
        var successor=new PrivateCheckpoint(CHECKPOINT_SCHEMA,campaign,owner,target.revision(),target.identity(),
            expectedEpoch+1,source.optedIn(),source.decisions());
        return Optional.of(new PreparedRestore(target,successor,independentlyExpectedDigest));
    }
    private static boolean validCheckpoint(UUID campaign,UUID owner,Catalog catalog,PrivateCheckpoint state,
            long expectedEpoch,String independentlyExpectedDigest){
        if(campaign==null||owner==null||catalog==null||state==null||expectedEpoch<0
                ||!campaign.equals(state.campaign())||!owner.equals(state.owner())||state.epoch()!=expectedEpoch
                ||catalog.revision()!=state.catalogRevision()||!catalog.identity().equals(state.catalogIdentity())
                ||!digestSyntax(independentlyExpectedDigest)||!state.identity().equals(independentlyExpectedDigest)
                ||(state.epoch()==0&&state.optedIn())||(!state.optedIn()&&!state.decisions().isEmpty()))return false;
        for(var entry:state.decisions().entrySet()){
            var context=catalog.contexts().get(entry.getKey());
            if(context==null||!context.choices().containsKey(entry.getValue()))return false;
        }
        return true;
    }

    /** No group projection, score export, passive collection or gameplay selection API. */
    public synchronized Optional<Profile> personal(UUID campaign,UUID actor){
        if(!owns(campaign,actor))return Optional.empty();
        if(!optedIn)return Optional.of(new Profile(Kind.NEUTRAL,List.of()));
        var totals=new EnumMap<Axis,Integer>(Axis.class);
        var contexts=new EnumMap<Axis,Integer>(Axis.class);
        for(var e:decisions.entrySet()){
            var hint=catalog.contexts().get(e.getKey()).choices().get(e.getValue()).weights();
            for(var axis:hint.entrySet()){
                totals.merge(axis.getKey(),axis.getValue(),Integer::sum);
                contexts.merge(axis.getKey(),1,Integer::sum);
            }
        }
        // Each defining axis needs at least two independently answered contexts;
        // weakest supported axis defines strength, bounded by 64 contexts * weight 3.
        var ranked=new TreeMap<Integer,List<String>>(Comparator.reverseOrder());
        for(var archetype:catalog.archetypes().values()){
            if(archetype.axes().stream().anyMatch(a->contexts.getOrDefault(a,0)<2))continue;
            int strength=archetype.axes().stream().mapToInt(a->totals.getOrDefault(a,0)).min().orElseThrow();
            ranked.computeIfAbsent(strength,k->new ArrayList<>()).add(archetype.id());
        }
        if(ranked.isEmpty())return Optional.of(new Profile(Kind.INDETERMINATE,List.of()));
        var top=ranked.firstEntry().getValue();Collections.sort(top);
        // No arbitrary ranking among broad ties.
        if(top.size()>2)return Optional.of(new Profile(Kind.INDETERMINATE,List.of()));
        if(top.size()==2)return Optional.of(new Profile(Kind.HYBRID,top));
        var labels=new ArrayList<>(top);
        var secondary=ranked.higherEntry(ranked.firstKey());
        if(secondary!=null&&secondary.getValue().size()==1)labels.add(secondary.getValue().get(0));
        return Optional.of(new Profile(Kind.DOMINANT,labels));
    }
    @FunctionalInterface private interface CanonicalWriter {void write(DataOutputStream out)throws IOException;}
    private static String digest(CanonicalWriter writer){
        var bytes=new ByteArrayOutputStream();
        try(var out=new DataOutputStream(bytes)){writer.write(out);}
        catch(IOException impossible){throw new IllegalStateException("narrative profile encoding");}
        try{return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes.toByteArray()));}
        catch(NoSuchAlgorithmException impossible){throw new IllegalStateException("narrative profile digest");}
    }
    private static boolean digestSyntax(String value){return value!=null&&value.matches("[0-9a-f]{64}");}
    private static void writeUuid(DataOutputStream out,UUID id)throws IOException{
        out.writeLong(id.getMostSignificantBits());out.writeLong(id.getLeastSignificantBits());
    }
    private static String key(String id){if(id==null||!ID.matcher(id).matches())throw invalid();return id;}
    private static IllegalArgumentException invalid(){return new IllegalArgumentException("Invalid narrative catalog or profile");}
}
