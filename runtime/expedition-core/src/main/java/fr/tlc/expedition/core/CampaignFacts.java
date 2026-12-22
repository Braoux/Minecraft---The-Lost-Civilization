package fr.tlc.expedition.core;

import java.io.ByteArrayOutputStream;
import java.io.DataOutputStream;
import java.io.IOException;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.TreeMap;
import java.util.TreeSet;
import java.util.UUID;
import java.util.regex.Pattern;

/** Server-owned progression model. There is deliberately no actor, journal, evaluator or world-write API. */
public final class CampaignFacts {
    public static final int SCHEMA = 1, MAX_NODES = 64, MAX_LEDGER = 512, MAX_OCCURRENCES = 16;
    private static final Pattern ID = Pattern.compile("[a-z][a-z0-9-]{0,30}");

    public enum Result { APPLIED, PROPOSED, REPLAY, NOT_ELIGIBLE, OCCUPIED, REFUSED, UNCERTAIN, CAPACITY }
    /** A trusted native oracle must independently attest either of the first two outcomes. */
    public enum EffectWitness { VERIFIED_EFFECT, VERIFIED_NO_EFFECT, UNKNOWN }
    private enum Phase { PENDING, COMPLETE, NO_EFFECT }

    public record Rule(String event, String effect, int occurrences, List<List<String>> anyOf, Set<String> grants) {
        public Rule {
            key(event, "event-");
            key(effect, "effect-");
            if (occurrences < 1 || occurrences > MAX_OCCURRENCES || anyOf == null || anyOf.isEmpty()
                    || anyOf.size() > 8 || grants == null || grants.isEmpty() || grants.size() > 8)
                throw malformed();
            var routes = new ArrayList<List<String>>();
            for (var route : anyOf) {
                if (route == null || route.size() > 8) throw malformed();
                var sorted = new TreeSet<String>();
                for (String id : route) if (!sorted.add(key(id,"fact-"))) throw malformed();
                var canonical = List.copyOf(sorted);
                if (routes.contains(canonical)) throw malformed();
                routes.add(canonical);
            }
            routes.sort(java.util.Comparator.comparing(r -> String.join(" ", r)));
            anyOf = List.copyOf(routes);
            var positive = new TreeSet<String>();
            for (String id : grants) positive.add(key(id,"fact-"));
            grants = Collections.unmodifiableSet(positive);
        }
    }

    /** Immutable author data. Only named allowlisted native effect keys are accepted by the host. */
    public record Catalog(int revision, Set<String> witnessFacts, Set<String> effectKeys, Map<String,Rule> rules) {
        public Catalog {
            if (revision < 1 || witnessFacts == null || effectKeys == null || rules == null
                || witnessFacts.size() > MAX_NODES || effectKeys.size() > MAX_NODES
                || rules.isEmpty() || rules.size() > MAX_NODES) throw malformed();
            var witnessed = new TreeSet<String>();
            for (String id : witnessFacts) witnessed.add(key(id,"fact-"));
            witnessFacts = Collections.unmodifiableSet(witnessed);
            var allowed = new TreeSet<String>();
            for (String id : effectKeys) allowed.add(key(id,"effect-"));
            effectKeys = Collections.unmodifiableSet(allowed);
            var sorted = new TreeMap<String,Rule>();
            var universe = new HashSet<String>(witnessFacts);
            for (var entry : rules.entrySet()) {
                var rule = entry.getValue();
                if (rule == null || !rule.event().equals(entry.getKey()) || !allowed.contains(rule.effect()))
                    throw malformed();
                sorted.put(rule.event(),rule);
                for (String output : rule.grants()) if (!universe.add(output)) throw malformed();
            }
            if (universe.size()+sorted.size()>MAX_NODES) throw malformed();
            for (var rule : sorted.values())
                for (var route : rule.anyOf())
                    if (!universe.containsAll(route)) throw malformed();
            // Just as in the offline graph, every declared dependency must be acyclic,
            // not merely the first route that happens to be reachable.
            var seen = new HashSet<>(witnessFacts);
            for (int i=0;i<sorted.size();i++) {
                for (var rule : sorted.values())
                    if (rule.anyOf().stream().allMatch(seen::containsAll)) seen.addAll(rule.grants());
            }
            if (!seen.equals(universe)) throw malformed();
            rules = Collections.unmodifiableMap(sorted);
        }

        /** Identity of the complete canonical catalog; scope/authority must be pinned independently by the host. */
        public String identity(){
            try{return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(canonicalBytes()));}
            catch(NoSuchAlgorithmException impossible){throw new IllegalStateException(impossible);}
        }

        byte[] canonicalBytes(){
            var bytes=new ByteArrayOutputStream();
            try(var out=new DataOutputStream(bytes)){
                out.writeUTF("TLC-CAMPAIGN-CATALOG-1");
                out.writeInt(revision);
                writeStrings(out,witnessFacts);
                writeStrings(out,effectKeys);
                out.writeInt(rules.size());
                for(var entry:rules.entrySet()){
                    var rule=entry.getValue();
                    out.writeUTF(entry.getKey());out.writeUTF(rule.effect());
                    out.writeInt(rule.occurrences());out.writeInt(rule.anyOf().size());
                    for(var route:rule.anyOf())writeStrings(out,route);
                    writeStrings(out,rule.grants());
                }
            }catch(IOException impossible){throw new IllegalStateException(impossible);}
            return bytes.toByteArray();
        }
        private static void writeStrings(DataOutputStream out,java.util.Collection<String> xs)throws IOException{
            out.writeInt(xs.size());
            for(String x:xs)out.writeUTF(x);
        }
    }

    public sealed interface Entry permits Witnessed, Requested, Settled, Rearmed {}
    /** Accepted positive world evidence only, not a diary/note or absence of something. */
    public record Witnessed(UUID scope, String fact, UUID witness) implements Entry {
        public Witnessed { Objects.requireNonNull(scope); key(fact,"fact-"); Objects.requireNonNull(witness); }
    }
    /** A server-generated idempotency key and explicit intended occurrence, never player-supplied. */
    public record Requested(UUID scope, UUID request, String event, int occurrence) implements Entry {
        public Requested { Objects.requireNonNull(scope); Objects.requireNonNull(request); key(event,"event-"); ordinal(occurrence); }
    }
    /** Exact proposal plus strictly scoped result from the trusted native oracle. */
    public record Proposal(UUID scope, Requested request, String effect) {
        public Proposal {
            Objects.requireNonNull(request);
            if(!request.scope().equals(scope))throw malformed();
            key(effect,"effect-");
        }
    }
    public record Settled(Proposal proposal, EffectWitness outcome, UUID evidence) implements Entry {
        public Settled {
            Objects.requireNonNull(proposal); Objects.requireNonNull(outcome);
            if((outcome==EffectWitness.UNKNOWN)!=(evidence==null))throw malformed();
        }
    }
    /** Rearm is an explicit author decision that cites the completed occurrence exactly. */
    public record Rearmed(Requested completed) implements Entry {
        public Rearmed { Objects.requireNonNull(completed); }
    }
    public record Snapshot(int schema, int catalogRevision, String catalogIdentity, UUID scope, List<Entry> ledger) {
        public Snapshot {
            if (schema!=SCHEMA || catalogRevision<1 || catalogIdentity==null || !catalogIdentity.matches("[0-9a-f]{64}") || ledger==null || ledger.size()>MAX_LEDGER)
                throw malformed();
            Objects.requireNonNull(scope);
            ledger=List.copyOf(ledger);
        }
    }
    private record RequestState(Requested original, Phase phase) {}
    private static final class Cursor {
        int ordinal;
        UUID request;
    }

    private final UUID scope;
    private final Catalog catalog;
    private final List<Entry> ledger=new ArrayList<>();
    private final Set<String> facts=new TreeSet<>();
    private final Map<String,UUID> proofByFact=new HashMap<>();
    private final Map<UUID,String> factByProof=new HashMap<>();
    private final Map<String,Cursor> cursors=new HashMap<>();
    private final Map<UUID,RequestState> requests=new HashMap<>();
    private final Map<UUID,Settled> receipts=new HashMap<>();
    private final Set<UUID> effectEvidenceIds=new HashSet<>();
    private int pendingCount;

    public CampaignFacts(UUID scope, Catalog catalog) {
        this.scope=Objects.requireNonNull(scope);
        this.catalog=Objects.requireNonNull(catalog);
        for (String id:catalog.rules().keySet()) cursors.put(id,new Cursor());
    }

    /** Observation eligibility only, ordered stable by event id; never creates a proposal or a credit. */
    public synchronized List<String> eligible() {
        return catalog.rules().values().stream().filter(this::eligible).map(Rule::event).toList();
    }

    public synchronized Set<String> positiveFacts() {
        return Collections.unmodifiableSet(new TreeSet<>(facts));
    }

    /** Host calls only with authorized, explicit positive evidence; unknown/contested does not call this. */
    public synchronized Result admitPositive(Witnessed evidence) {
        if(evidence==null || !scope.equals(evidence.scope()) || !catalog.witnessFacts().contains(evidence.fact()))return Result.REFUSED;
        var existing=proofByFact.get(evidence.fact());
        if(existing!=null)return existing.equals(evidence.witness())?Result.REPLAY:Result.REFUSED;
        if(factByProof.containsKey(evidence.witness())||effectEvidenceIds.contains(evidence.witness()))return Result.REFUSED;
        if(!fits(1,0))return Result.CAPACITY;
        facts.add(evidence.fact()); proofByFact.put(evidence.fact(),evidence.witness());
        factByProof.put(evidence.witness(),evidence.fact()); ledger.add(evidence);
        return Result.APPLIED;
    }

    /** Explicit admitted server request only. PROPOSED is not a dispatch or a completion. */
    public synchronized Result request(Requested request) {
        if(request==null||!scope.equals(request.scope()))return Result.REFUSED;
        var existing=requests.get(request.request());
        if(existing!=null)return existing.original().equals(request)?Result.REPLAY:Result.REFUSED;
        var rule=catalog.rules().get(request.event());
        if(rule==null)return Result.REFUSED;
        var cursor=cursors.get(request.event());
        if(cursor.ordinal!=request.occurrence() || cursor.ordinal>=rule.occurrences())return Result.REFUSED;
        if(cursor.request!=null)return Result.OCCUPIED;
        if(!eligible(rule))return Result.NOT_ELIGIBLE;
        // Reserve one ledger slot to settle every pending proposal, even at capacity.
        if(!fits(1,1))return Result.CAPACITY;
        cursor.request=request.request(); pendingCount++;
        requests.put(request.request(),new RequestState(request,Phase.PENDING)); ledger.add(request);
        return Result.PROPOSED;
    }

    /** For reconciliation only after replay/restart; a pending proposal NEVER implies safe dispatch. */
    public synchronized List<Proposal> pending() {
        return catalog.rules().values().stream().map(r -> {
            var c=cursors.get(r.event());
            var state=c.request==null?null:requests.get(c.request);
            return state!=null&&state.phase()==Phase.PENDING?proposal(state.original()):null;
        }).filter(Objects::nonNull).toList();
    }

    /** Invoked by trusted effect verifier, never by successful dispatch alone or a player's assertion. */
    public synchronized Result settle(Settled receipt) {
        if(receipt==null||!scope.equals(receipt.proposal().scope()))return Result.REFUSED;
        var requested=receipt.proposal().request();
        var state=requests.get(requested.request());
        if(state==null||!state.original().equals(requested)||!proposal(requested).equals(receipt.proposal()))
            return Result.REFUSED;
        var outcome=receipt.outcome();
        if(outcome==EffectWitness.UNKNOWN)return state.phase()==Phase.PENDING?Result.UNCERTAIN:Result.REFUSED;
        Phase next=outcome==EffectWitness.VERIFIED_EFFECT?Phase.COMPLETE:Phase.NO_EFFECT;
        if(state.phase()!=Phase.PENDING)
            return receipt.equals(receipts.get(requested.request()))?Result.REPLAY:Result.REFUSED;
        if(effectEvidenceIds.contains(receipt.evidence())||factByProof.containsKey(receipt.evidence()))return Result.REFUSED;
        var cursor=cursors.get(requested.event());
        if(cursor.ordinal!=requested.occurrence()||!requested.request().equals(cursor.request))
            return Result.REFUSED;
        if(!fits(1,-1))throw new IllegalStateException("settlement reserve invariant");
        pendingCount--;
        requests.put(requested.request(),new RequestState(requested,next));
        receipts.put(requested.request(),receipt);
        effectEvidenceIds.add(receipt.evidence());
        if(next==Phase.COMPLETE)facts.addAll(catalog.rules().get(requested.event()).grants());
        else cursor.request=null; // Verified no effect, same ordinal may be proposed with a NEW key.
        ledger.add(receipt);
        return Result.APPLIED;
    }

    public synchronized Result rearm(Rearmed approval) {
        if(approval==null)return Result.REFUSED;
        var requested=approval.completed();
        var state=requests.get(requested.request());
        if(state==null||state.phase()!=Phase.COMPLETE||!state.original().equals(requested))return Result.REFUSED;
        var cursor=cursors.get(requested.event());
        var rule=catalog.rules().get(requested.event());
        if(cursor.ordinal>requested.occurrence())return Result.REPLAY;
        if(cursor.ordinal!=requested.occurrence()||!requested.request().equals(cursor.request)
            ||cursor.ordinal+1>=rule.occurrences())return Result.REFUSED;
        if(!fits(1,0))return Result.CAPACITY;
        cursor.ordinal++; cursor.request=null; ledger.add(approval);
        return Result.APPLIED;
    }

    public synchronized Snapshot snapshot() { return new Snapshot(SCHEMA,catalog.revision(),catalog.identity(),scope,ledger); }

    /** No state accepted unless every entry is a valid, non-replayed state transition. */
    public static CampaignFacts restore(Catalog catalog, UUID expectedScope, Snapshot snapshot) {
        Objects.requireNonNull(catalog); Objects.requireNonNull(expectedScope);
        if(snapshot==null||!expectedScope.equals(snapshot.scope())||catalog.revision()!=snapshot.catalogRevision()||!catalog.identity().equals(snapshot.catalogIdentity()))
            throw malformed();
        var book=new CampaignFacts(expectedScope,catalog);
        for(Entry entry:snapshot.ledger()){
            Result result=switch(entry){
                case Witnessed w -> book.admitPositive(w);
                case Requested r -> book.request(r);
                case Settled s -> book.settle(s);
                case Rearmed r -> book.rearm(r);
            };
            if(result!=Result.APPLIED&&result!=Result.PROPOSED)throw malformed();
        }
        return book;
    }

    /** Additions only: old definitions, witnesses and effect keys must match exactly or remain present. */
    public static Snapshot migrate(Catalog old, Catalog next, UUID expectedScope, Snapshot snapshot) {
        restore(old,expectedScope,snapshot);
        if(old.revision()==Integer.MAX_VALUE||next.revision()!=old.revision()+1
            ||!next.witnessFacts().containsAll(old.witnessFacts())||!next.effectKeys().containsAll(old.effectKeys())
            ||!next.rules().entrySet().containsAll(old.rules().entrySet()))throw malformed();
        var migrated=new Snapshot(SCHEMA,next.revision(),next.identity(),expectedScope,snapshot.ledger());
        return restore(next,expectedScope,migrated).snapshot();
    }

    private boolean eligible(Rule rule) {
        var c=cursors.get(rule.event());
        return c.request==null && c.ordinal<rule.occurrences()
            && rule.anyOf().stream().anyMatch(facts::containsAll);
    }
    private Proposal proposal(Requested request) {
        return new Proposal(scope,request,catalog.rules().get(request.event()).effect());
    }
    private boolean fits(int ledgerDelta,int pendingDelta) {
        return ledger.size()+ledgerDelta+pendingCount+pendingDelta<=MAX_LEDGER;
    }
    private static String key(String id,String prefix) {
        if(id==null||!id.startsWith(prefix)||!ID.matcher(id.substring(prefix.length())).matches())throw malformed();
        return id;
    }
    private static void ordinal(int ordinal) { if(ordinal<0 || ordinal>=MAX_OCCURRENCES)throw malformed(); }
    private static IllegalArgumentException malformed() { return new IllegalArgumentException("invalid campaign progression data"); }
}
