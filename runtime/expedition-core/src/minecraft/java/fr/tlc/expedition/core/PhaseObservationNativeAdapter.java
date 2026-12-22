package fr.tlc.expedition.core;

import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;
import java.util.UUID;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.ServerGamePacketListenerImpl;
import net.neoforged.neoforge.common.util.FakePlayer;

/** Test/host attachment seam only. Instantiation registers no event, packet or command. */
public final class PhaseObservationNativeAdapter {
    /**
     * Trusted server-only, read-only provider. Its caller supplies no block state or measurement.
     * Implementations must not load chunks, take actions, return hidden data to clients or reenter the adapter.
     */
    public interface Provider {
        boolean mayParticipate(ServerLevel scope, ServerPlayer player);
        // Fresh world read on every call; never return a cached frame for this tick.
        Optional<TrialClock.Frame> frame(ServerLevel scope, long authoritativeTick);
        // Empty = invalid/inaccessible/not measured; UNKNOWN = a verified local measurement of unknown.
        // Verify post identity, reach/view/permissions and same world/tick before returning a value.
        Optional<TrialClock.Value> localMeasurement(ServerLevel scope, ServerPlayer player,
                                                    TrialClock.Post post, long authoritativeTick);
    }

    /** Trusted server authority; pure, non-reentrant and no re-use of withdrawn audience revisions. */
    @FunctionalInterface public interface AudienceAuthority {
        Optional<SharedPhaseNotes.AudienceStamp> current(ServerLevel scope,ServerPlayer actor);
    }
    public static final class AttachmentHandle { private AttachmentHandle(){} }
    public record AttachResult(SharedPhaseNotes.Change change,Optional<AttachmentHandle> handle){
        public AttachResult {
            Objects.requireNonNull(change);Objects.requireNonNull(handle);
            if((change==SharedPhaseNotes.Change.CHANGED||change==SharedPhaseNotes.Change.UNCHANGED)!=handle.isPresent())
                throw new IllegalArgumentException("attachment");
        }
    }
    private record Bound(ServerPlayer player, ServerGamePacketListenerImpl connection,AttachmentHandle handle) {}
    private final ServerLevel level;
    private final MinecraftServer server;
    private final Provider provider;
    private final UUID trial;
    private final AudienceAuthority audience;
    private final AudienceRevisionFence revisions;
    private final Map<UUID,Bound> attached = new HashMap<>();
    private PhaseObservationCoordinator coordinator;
    private long attemptedTick=-1, advancedTick=-1, sampledTick=-1;
    private TrialClock.Frame sampledFrame;

    public PhaseObservationNativeAdapter(ServerLevel level, UUID trial, int quietTicks, Provider provider) {
        this(level,trial,quietTicks,provider,null);
    }

    /** Explicit scoped runtime constructor; legacy path remains separate. */
    public PhaseObservationNativeAdapter(ServerLevel level, UUID trial, int quietTicks, Provider provider,AudienceAuthority audience) {
        this.level=Objects.requireNonNull(level);this.trial=Objects.requireNonNull(trial);this.audience=audience;
        this.revisions=new AudienceRevisionFence(trial);
        this.server=level.getServer();
        this.provider=Objects.requireNonNull(provider);
        requireThread();
        if (server.getLevel(level.dimension())!=level)
            throw new IllegalArgumentException("unregistered observation level");
        coordinator=new PhaseObservationCoordinator(trial,quietTicks);
    }

    private void requireThread() {
        if (!server.isSameThread()) throw new IllegalStateException("observation adapter is server-thread only");
    }
    private boolean registered() { return coordinator!=null&&server.getLevel(level.dimension())==level; }
    private boolean isCurrent(ServerPlayer p, ServerGamePacketListenerImpl c) {
        return registered()&&p!=null&&!(p instanceof FakePlayer)&&c!=null&&p.connection==c
            &&p.serverLevel()==level&&!p.isRemoved()&&server.getPlayerList().getPlayer(p.getUUID())==p
            &&c.isAcceptingMessages();
    }
    private Bound active(ServerPlayer p) {
        if(p==null)return null;
        var b=attached.get(p.getUUID());
        if(b==null||b.player()!=p)return null;
        if(!isCurrent(p,b.connection())||!provider.mayParticipate(level,p)||!isCurrent(p,b.connection())){
            retire(p.getUUID(),b);
            return null;
        }
        return b;
    }

    private Optional<SharedPhaseNotes.AudienceStamp> stamp(Bound b) {
        if(audience==null||!boundCurrent(b))return Optional.empty();
        try {
            var s=audience.current(level,b.player());
            if(!boundCurrent(b)||s==null)return Optional.empty();
            return s.flatMap(revisions::observe);
        }catch(RuntimeException refused){return Optional.empty();}
    }

    private boolean boundCurrent(Bound b) {
        return b!=null&&attached.get(b.player().getUUID())==b&&isCurrent(b.player(),b.connection());
    }

    private boolean sameAudience(Bound b,Optional<SharedPhaseNotes.AudienceStamp> expected,long tick) {
        return sameAudience(b,expected,tick,true);
    }

    private boolean sameAudience(Bound b,Optional<SharedPhaseNotes.AudienceStamp> expected,long tick,boolean reconcile) {
        if(!boundCurrent(b)||level.getGameTime()!=tick)return false;
        if(audience==null)return true;
        var now=stamp(b);
        final boolean same=now.isPresent()&&now.equals(expected)&&boundCurrent(b)&&level.getGameTime()==tick;
        if(reconcile&&!same&&boundCurrent(b)&&level.getGameTime()==tick)
            coordinator.reconcileAudience(b.player().getUUID(),b.connection(),now.orElse(null),tick);
        return same;
    }

    private PhaseObservationCoordinator.Capture record(Bound b,TrialClock.Post post,TrialClock.Value value,long tick,
            Optional<SharedPhaseNotes.AudienceStamp> stamp) {
        return audience==null?coordinator.capture(b.player().getUUID(),b.connection(),post,value,tick)
            :coordinator.captureScoped(b.player().getUUID(),b.connection(),post,value,tick,stamp.orElseThrow());
    }

    private void retire(UUID id,Bound bound){
        if(attached.remove(id,bound))coordinator.disconnect(id,bound.connection());
    }

    /** Called by host after the actual player is present in the scoped vanilla PlayerList. */
    public AttachResult attach(ServerPlayer p) {
        requireThread();
        if(p==null)return new AttachResult(SharedPhaseNotes.Change.REFUSED,Optional.empty());
        var c=p.connection;
        if(!isCurrent(p,c)||!provider.mayParticipate(level,p)||!isCurrent(p,c))
            return new AttachResult(SharedPhaseNotes.Change.REFUSED,Optional.empty());
        var old=attached.get(p.getUUID());
        if(old!=null&&(old.player()!=p||old.connection()!=c)){retire(p.getUUID(),old);old=null;}
        var changed=coordinator.connect(p.getUUID(),c);
        if(changed==SharedPhaseNotes.Change.UNCHANGED&&old!=null)
            return new AttachResult(changed,Optional.of(old.handle()));
        if(changed==SharedPhaseNotes.Change.CHANGED||changed==SharedPhaseNotes.Change.UNCHANGED){
            var handle=new AttachmentHandle();attached.put(p.getUUID(),new Bound(p,c,handle));
            return new AttachResult(changed,Optional.of(handle));
        }
        return new AttachResult(changed,Optional.empty());
    }

    /**
     * Host calls this at disconnect, despawn or scope departure even if the player is already
     * absent from PlayerList. The exact host-owned attachment generation, player and listener must match.
     */
    public SharedPhaseNotes.Change detach(ServerPlayer p, ServerGamePacketListenerImpl departing,AttachmentHandle handle) {
        requireThread();
        if(coordinator==null||p==null||departing==null||handle==null)return SharedPhaseNotes.Change.REFUSED;
        var b=attached.get(p.getUUID());
        if(b==null||b.player()!=p||b.connection()!=departing||b.handle()!=handle)return SharedPhaseNotes.Change.REFUSED;
        attached.remove(p.getUUID());
        return coordinator.disconnect(p.getUUID(),b.connection());
    }

    /** Host calls at a fixed server tick phase before any observation requests. No retry within a tick. */
    public boolean advance() {
        requireThread();
        if(!registered())return false;
        long tick=level.getGameTime();
        if(tick<0||tick<=attemptedTick)return false;
        attemptedTick=tick;advancedTick=-1;sampledTick=-1;sampledFrame=null;
        // Defensive lifecycle sweep; host still must detach at logout/scope exit even within a tick.
        for(var e:List.copyOf(attached.entrySet()))
            if(!isCurrent(e.getValue().player(),e.getValue().connection())
               ||!provider.mayParticipate(level,e.getValue().player()))retire(e.getKey(),e.getValue());
        if(audience!=null)for(var b:List.copyOf(attached.values())){
            var now=stamp(b);
            if(boundCurrent(b)&&level.getGameTime()==tick)
                coordinator.reconcileAudience(b.player().getUUID(),b.connection(),now.orElse(null),tick);
        }
        var frame=Objects.requireNonNull(provider.frame(level,tick));
        if(!registered()||level.getGameTime()!=tick)return false;
        if(frame.isEmpty()||frame.get().tick()!=tick){
            coordinator.advance(new TrialClock.Frame(tick,TrialClock.Value.UNKNOWN,TrialClock.Value.UNKNOWN));
            advancedTick=tick;return false;
        }
        coordinator.advance(frame.get());
        advancedTick=tick;sampledTick=tick;sampledFrame=frame.get();
        return true;
    }

    /** Invalid/inaccessible requests are refused. An admitted but unqualified local reading becomes UNKNOWN. */
    public Optional<PhaseObservationCoordinator.Capture> capture(ServerPlayer p, TrialClock.Post post) {
        requireThread();
        if(post==null)return Optional.empty();
        var b=active(p);
        if(b==null)return Optional.empty();
        long tick=level.getGameTime();
        if(tick!=advancedTick)return Optional.empty();
        var scope=stamp(b);
        if(!sameAudience(b,scope,tick))return Optional.empty();
        var reading=Objects.requireNonNull(provider.localMeasurement(level,p,post,tick));
        if(!sameAudience(b,scope,tick)||reading.isEmpty())return Optional.empty();
        if(tick!=sampledTick)return Optional.of(record(b,post,TrialClock.Value.UNKNOWN,tick,scope));
        // Re-read the actual pair privately. A same-tick block change at either post
        // must never turn a stale qualified frame into shareable evidence.
        var live=Objects.requireNonNull(provider.frame(level,tick));
        if(!sameAudience(b,scope,tick))return Optional.empty();
        if(live.isEmpty()||!live.get().equals(sampledFrame)){
            // An authenticated local attempt did occur, but its phase cannot be attested.
            // Invalidate the clock on a conflicting observation at this same tick, and the
            // actor's pending offer. Do not recast an inaccessible request as UNKNOWN.
            coordinator.advance(new TrialClock.Frame(tick,TrialClock.Value.UNKNOWN,TrialClock.Value.UNKNOWN));
            return Optional.of(record(b,post,TrialClock.Value.UNKNOWN,tick,scope));
        }
        return Optional.of(record(b,post,reading.get(),tick,scope));
    }

    /** Offer object must come from host-owned pending state, never client deserialization. */
    public SharedPhaseNotes.Change confirm(ServerPlayer p, SharedPhaseNotes.Offer hostOwnedOffer) {
        requireThread();
        if(audience!=null||hostOwnedOffer==null)return SharedPhaseNotes.Change.REFUSED;
        var b=active(p);
        if(b==null)return SharedPhaseNotes.Change.REFUSED;
        return coordinator.confirm(p.getUUID(),b.connection(),hostOwnedOffer,level.getGameTime());
    }

    private Optional<SharedPhaseNotes.AudienceStamp> freshScope(Bound b,SharedPhaseNotes.Offer offer,long tick,boolean invalidate) {
        if(audience==null||offer==null||tick!=advancedTick||tick!=sampledTick||!boundCurrent(b))return Optional.empty();
        var scope=stamp(b);
        if(!sameAudience(b,scope,tick,invalidate))return Optional.empty();
        var local=Objects.requireNonNull(provider.localMeasurement(level,b.player(),offer.post(),tick));
        if(!sameAudience(b,scope,tick,invalidate))return Optional.empty();
        var frame=Objects.requireNonNull(provider.frame(level,tick));
        if(!sameAudience(b,scope,tick,invalidate))return Optional.empty();
        if(frame.isEmpty()||!frame.get().equals(sampledFrame)){
            if(invalidate)coordinator.advance(new TrialClock.Frame(tick,TrialClock.Value.UNKNOWN,TrialClock.Value.UNKNOWN));
            return Optional.empty();
        }
        return local.isPresent()&&local.get()==offer.value()?scope:Optional.empty();
    }

    public Optional<SharedPhaseNotes.OwnPreview> previewScoped(ServerPlayer p,SharedPhaseNotes.Offer offer) {
        requireThread();
        var b=active(p);if(b==null)return Optional.empty();
        long tick=level.getGameTime();
        return freshScope(b,offer,tick,false).flatMap(scope->coordinator.previewScoped(p.getUUID(),b.connection(),offer,scope,tick));
    }

    public boolean markPresentedScoped(ServerPlayer p,SharedPhaseNotes.Offer offer,SharedPhaseNotes.OwnPreview preview) {
        requireThread();
        var b=active(p);if(b==null)return false;
        long tick=level.getGameTime();
        return freshScope(b,offer,tick,true).map(scope->coordinator.markPresentedScoped(p.getUUID(),b.connection(),offer,preview,scope,tick)).orElse(false);
    }

    public SharedPhaseNotes.Change confirmScoped(ServerPlayer p,SharedPhaseNotes.Offer offer) {
        requireThread();
        var b=active(p);if(b==null)return SharedPhaseNotes.Change.REFUSED;
        long tick=level.getGameTime();
        return freshScope(b,offer,tick,true).map(scope->coordinator.confirmScoped(p.getUUID(),b.connection(),offer,scope,tick))
            .orElse(SharedPhaseNotes.Change.REFUSED);
    }

    /** Server-only use after a separate audience UI authorization; no Host UI in this increment. */
    public Optional<List<SharedPhaseNotes.View>> sharedScoped(ServerPlayer p) {
        requireThread();
        var b=active(p);if(b==null)return Optional.empty();
        long tick=level.getGameTime();
        var scope=stamp(b);
        return sameAudience(b,scope,tick)&&scope.isPresent()?coordinator.sharedScoped(p.getUUID(),b.connection(),scope.get()):Optional.empty();
    }

    public SharedPhaseNotes.Change withdraw(ServerPlayer p,long phase,TrialClock.Post post) {
        requireThread();
        if(post==null||phase<0)return SharedPhaseNotes.Change.REFUSED;
        var b=active(p);
        if(b==null)return SharedPhaseNotes.Change.REFUSED;
        return coordinator.withdraw(p.getUUID(),b.connection(),phase,post);
    }

    public SharedPhaseNotes.Change forget(ServerPlayer p) {
        requireThread();
        var b=active(p);
        return b==null?SharedPhaseNotes.Change.REFUSED:coordinator.forget(p.getUUID(),b.connection());
    }

    public Optional<List<SharedPhaseNotes.View>> shared(ServerPlayer p) {
        requireThread();
        if(audience!=null)return Optional.empty();
        var b=active(p);
        return b==null?Optional.empty():coordinator.shared(p.getUUID(),b.connection());
    }

    /** Explicitly stop at level unload, scope switch or trial teardown. Releases all in-memory state. */
    public void close() {
        requireThread();
        if(coordinator==null)return;
        for(var e:attached.entrySet())coordinator.disconnect(e.getKey(),e.getValue().connection());
        attached.clear();coordinator=null;advancedTick=-1;sampledTick=-1;sampledFrame=null;
    }
}

