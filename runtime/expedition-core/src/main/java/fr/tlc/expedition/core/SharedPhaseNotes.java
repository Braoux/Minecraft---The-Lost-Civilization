package fr.tlc.expedition.core;

import java.util.*;
import static fr.tlc.expedition.core.TrialClock.*;

/** Per-session, server-thread reference model. Not a client authority, persistence or quest gate. */
public final class SharedPhaseNotes {
    public static final int MAX_CONNECTIONS=256, MAX_SHARED_KEYS=512, OFFER_TTL=1200;
    public enum Change { CHANGED, UNCHANGED, REFUSED, EXPIRED, CAPACITY, NOT_OPEN }
    public enum Comparison { INCOMPLETE, TWO_POSTS_SAME_PHASE, AMBIGUOUS }

    /** Opaque handle: exact object must be presented to confirm. Display only the actor's own reading. */
    public static final class Offer {
        private final Token token;
        private final Post post;
        private final Value value;
        private final long tick;
        private Offer(Token token,Post post,Value value,long tick){
            this.token=token;this.post=post;this.value=value;this.tick=tick;
        }
        public long phase(){return token.phase();}
        long capturedAt(){return tick;}
        public Post post(){return post;}
        public Value value(){return value;}
    }
    /** An anonymous view of explicitly shared observations; grouping is not a finding or causal inference. */
    public record View(long phase,Set<Value> first,Set<Value> second,Comparison comparison){
        public View {
            if(phase<0||first==null||second==null||comparison==null)throw new IllegalArgumentException("view");
            first=Set.copyOf(first); second=Set.copyOf(second);
            if(first.contains(Value.UNKNOWN)||second.contains(Value.UNKNOWN))throw new IllegalArgumentException("unknown");
        }
    }

    private record Key(UUID actor,long phase,Post post){}
    private static final class Connection {
        final Object identity;
        long lastTick=-1,lastOrdinal=-1;
        Offer pending;
        Connection(Object identity){this.identity=identity;}
    }
    private final UUID trial;
    private long latestPhase=-1;
    private final Map<UUID,Connection> connections=new HashMap<>();
    private final Map<Key,EnumSet<Value>> shares=new HashMap<>();
    public SharedPhaseNotes(UUID trial){this.trial=Objects.requireNonNull(trial,"trial");}

    /** Called only by the host upon a real authenticated connection. No identity supplied by client data. */
    public Change connect(UUID actor,Object connection){
        if(actor==null||connection==null)return Change.REFUSED;
        var old=connections.get(actor);
        if(old!=null&&old.identity==connection)return Change.UNCHANGED;
        if(old==null&&connections.size()>=MAX_CONNECTIONS)return Change.CAPACITY;
        // A live connection identity cannot be reused for a second actor.
        if(connections.entrySet().stream().anyMatch(e->!e.getKey().equals(actor)&&e.getValue().identity==connection))
            return Change.REFUSED;
        connections.put(actor,new Connection(connection));return Change.CHANGED;
    }
    private Connection active(UUID actor,Object connection){
        var c=connections.get(actor);
        return c!=null&&connection!=null&&c.identity==connection?c:null;
    }
    public Change disconnect(UUID actor,Object connection){
        if(active(actor,connection)==null)return Change.REFUSED;
        connections.remove(actor);return Change.CHANGED;
    }

    /** Only the host's ordered authoritative local witness (from TrialClock.witness plus actual sight). */
    public Optional<Offer> offer(UUID actor,Object connection,Token token,Post post,Value reading,long tick,long ordinal){
        var c=active(actor,connection);
        if(c==null||token==null||!trial.equals(token.trial())||post==null||reading==null||
                reading==Value.UNKNOWN||token.phase()<latestPhase||tick<0||tick<c.lastTick||ordinal<0||ordinal<=c.lastOrdinal)return Optional.empty();
        c.lastTick=tick;c.lastOrdinal=ordinal;c.pending=null;latestPhase=token.phase();
        c.pending=new Offer(token,post,reading,tick);
        return Optional.of(c.pending);
    }
    /** Authoritative unknown: no qualified token is expected. Invalid/stale/foreign inputs cannot purge. */
    public Change unknown(UUID actor,Object connection,long tick,long ordinal){
        var c=active(actor,connection);
        if(c==null||tick<0||tick<c.lastTick||ordinal<0||ordinal<=c.lastOrdinal)return Change.REFUSED;
        c.lastTick=tick;c.lastOrdinal=ordinal;boolean had=c.pending!=null;c.pending=null;return had?Change.CHANGED:Change.UNCHANGED;
    }

    /** Host-clock internal guard: invalidate unconfirmed offers at/after a contested frame tick.
     * Earlier historical offers and already consented shares are not silently erased.
     */
    void invalidatePendingFrom(long tick){
        if(tick<0)throw new IllegalArgumentException("tick");
        for(var c:connections.values())if(c.pending!=null&&c.pending.tick>=tick)c.pending=null;
    }

    /** Confirm exactly the latest prepared reading, not the actor's entire diary. No replay. */
    public Change confirm(UUID actor,Object connection,Offer offer,long now){
        var c=active(actor,connection);
        if(c==null||offer==null||c.pending!=offer||now<offer.tick||now<c.lastTick)return Change.REFUSED;
        c.lastTick=now;
        if(now-offer.tick>OFFER_TTL){c.pending=null;return Change.EXPIRED;}
        var key=new Key(actor,offer.token.phase(),offer.post);
        var values=shares.get(key);
        if(values==null){
            if(shares.size()>=MAX_SHARED_KEYS)return Change.CAPACITY;
            values=EnumSet.noneOf(Value.class);shares.put(key,values);
        }
        c.pending=null;
        return values.add(offer.value)?Change.CHANGED:Change.UNCHANGED;
    }
    /** Removes only this authenticated actor's shared reading(s) at the declared post/phase. */
    public Change withdraw(UUID actor,Object connection,long phase,Post post){
        if(active(actor,connection)==null||phase<0||post==null)return Change.REFUSED;
        var c=active(actor,connection);
        boolean cancelled=c.pending!=null&&c.pending.phase()==phase&&c.pending.post()==post;
        if(cancelled)c.pending=null;
        return shares.remove(new Key(actor,phase,post))!=null||cancelled?Change.CHANGED:Change.NOT_OPEN;
    }
    /** Erases this actor's pending offer and this session's shared notes, never another actor's data. */
    public Change forget(UUID actor,Object connection){
        var c=active(actor,connection);if(c==null)return Change.REFUSED;
        boolean had=c.pending!=null;c.pending=null;
        boolean removed=shares.keySet().removeIf(k->k.actor.equals(actor));
        return had||removed?Change.CHANGED:Change.NOT_OPEN;
    }

    /** Views include only voluntarily shared values. Empty phases are not announced. No exact timing or actor IDs. */
    public Optional<List<View>> shared(UUID actor,Object connection){
        if(active(actor,connection)==null)return Optional.empty();
        return Optional.of(views());
    }
    private List<View> views(){
        var grouped=new TreeMap<Long,EnumMap<Post,EnumSet<Value>>>();
        shares.forEach((key,values)->grouped.computeIfAbsent(key.phase,k->new EnumMap<>(Post.class))
            .computeIfAbsent(key.post,p->EnumSet.noneOf(Value.class)).addAll(values));
        var out=new ArrayList<View>();
        grouped.forEach((phase,posts)->{
            Set<Value> a=posts.getOrDefault(Post.FIRST,EnumSet.noneOf(Value.class));
            Set<Value> b=posts.getOrDefault(Post.SECOND,EnumSet.noneOf(Value.class));
            var state=a.size()>1||b.size()>1?Comparison.AMBIGUOUS:
                a.isEmpty()||b.isEmpty()?Comparison.INCOMPLETE:Comparison.TWO_POSTS_SAME_PHASE;
            out.add(new View(phase,a,b,state));
        });
        return List.copyOf(out);
    }
}
