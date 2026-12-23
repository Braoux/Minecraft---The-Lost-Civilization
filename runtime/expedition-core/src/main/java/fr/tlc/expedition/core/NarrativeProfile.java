package fr.tlc.expedition.core;

import java.util.*;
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
        if(optedIn==optIn)return Change.REPLAY;
        if(epoch==Long.MAX_VALUE)return Change.REFUSED;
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
        if(!current(campaign,actor,expected)||participation==null)return Change.REFUSED;
        if(!optedIn||participation!=Participation.PERSONAL)return Change.NO_EVIDENCE;
        if(context==null||option==null)return Change.REFUSED;
        var declared=catalog.contexts().get(context);
        if(declared==null||!declared.choices().containsKey(option))return Change.REFUSED;
        var old=decisions.get(context);
        if(old!=null)return old.equals(option)?Change.REPLAY:Change.REFUSED;
        if(decisions.size()>=MAX_CONTEXTS)return Change.REFUSED;
        decisions.put(context,option);return Change.APPLIED;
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
    private static String key(String id){if(id==null||!ID.matcher(id).matches())throw invalid();return id;}
    private static IllegalArgumentException invalid(){return new IllegalArgumentException("Invalid narrative catalog or profile");}
}
