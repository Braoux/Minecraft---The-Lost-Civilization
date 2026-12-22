package fr.tlc.expedition.core;

import java.util.ArrayList;
import java.util.Collection;
import java.util.Comparator;
import java.util.HashSet;
import java.util.List;
import java.util.Objects;
import java.util.UUID;
import java.util.function.BiPredicate;
import java.util.function.Predicate;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.ServerGamePacketListenerImpl;
import net.neoforged.neoforge.common.util.FakePlayer;
import net.neoforged.neoforge.event.RegisterCommandsEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.event.level.LevelEvent;
import net.neoforged.neoforge.event.server.ServerStoppingEvent;
import net.neoforged.neoforge.event.tick.LevelTickEvent;
import fr.tlc.expedition.core.TrialClock.Post;

/** Opt-in disposable-lab event bridge. No subscriptions, commands or world changes by construction. */
public final class AuthoredTrialLabLifecycle {
    private record Active(ServerLevel level, AuthoredTrialConsentCommands commands) {}
    private Active active;
    private Agreement agreement;
    public static final int AGREEMENT_TTL=1200;
    public static final class Agreement {
        private final Active trial;
        private final List<ModeratedAdmission> roster;
        private final long issuedAt;
        private Agreement(Active trial,List<ModeratedAdmission> roster,long issuedAt){
            this.trial=trial;this.roster=roster;this.issuedAt=issuedAt;
        }
    }

    /**
     * Trusted moderator supplies the exact current generation of each actor after obtaining
     * independent affirmative agreement from every member for this complete group.
     * Creating this record is not proof of consent. Never deserialize from a packet/sign.
     * Acquire and apply on the server thread in one moderator decision; no queued replay.
     */
    public record ModeratedAdmission(ServerPlayer player, ServerGamePacketListenerImpl listener) {
        public ModeratedAdmission { Objects.requireNonNull(player); Objects.requireNonNull(listener); }
    }

    /** Explicit private bootstrap only, after the disposable dedicated scope has loaded. Initially no audience. */
    public void enable(ServerLevel level, UUID trial, int quietTicks,
            AuthoredPhaseObservationProvider.Spec first, AuthoredPhaseObservationProvider.Spec second,
            Predicate<ServerPlayer> eligibleAtSite, BiPredicate<ServerPlayer, Post> access) {
        Objects.requireNonNull(level);
        var server = level.getServer();
        requireThread(server);
        if (active != null || server.getLevel(level.dimension()) != level)
            throw new IllegalStateException("trial already active or level not registered");
        active = new Active(level, new AuthoredTrialConsentCommands(level, trial, quietTicks,
            first, second, eligibleAtSite, access));
    }

    /** Called only by the explicitly enabled bootstrap's RegisterCommandsEvent subscription. */
    public void registerCommands(RegisterCommandsEvent event) {
        AuthoredTrialConsentCommands.registerRoute(event.getDispatcher(), source -> {
            var a = active;
            return a != null && a.level().getServer() == source.getServer() && a.level() == source.getLevel()
                ? a.commands() : null;
        });
    }

    /** Capture before collecting affirmative responses for the exact proposed group.
     * Replacing the ticket, departure or explicit withdrawal invalidates prior agreement.
     */
    public Agreement beginAgreement(MinecraftServer server,Collection<ModeratedAdmission> proposed) {
        requireThread(server);
        var a=current(server);
        if(a==null)throw new IllegalStateException("no active trial");
        agreement=null;
        var snapshot=validated(a,server,proposed);
        if(snapshot==null||a.level().getGameTime()<0){
            rejectRoster(a);throw new IllegalArgumentException("invalid proposed audience");
        }
        agreement=new Agreement(a,snapshot,a.level().getGameTime());
        return agreement;
    }

    /** No offline lookup, no usernames in configuration, no implicit inclusion of online players. */
    public boolean replaceAgreed(MinecraftServer server, Agreement ticket, Collection<ModeratedAdmission> complete) {
        requireThread(server);
        var a = current(server);
        if (a == null || ticket == null || ticket != agreement) return false;
        agreement = null;
        long tick=a.level().getGameTime();
        if(ticket.trial!=a||tick<ticket.issuedAt||tick-ticket.issuedAt>AGREEMENT_TTL)return rejectRoster(a);
        var supplied=validated(a,server,complete);
        if(supplied==null||supplied.size()!=ticket.roster.size())return rejectRoster(a);
        for(int i=0;i<supplied.size();i++){
            var x=supplied.get(i);var y=ticket.roster.get(i);
            if(x.player()!=y.player()||x.listener()!=y.listener())return rejectRoster(a);
        }
        return a.commands().replaceAuthorized(supplied.stream().map(p->p.player().getUUID()).toList());
    }

    private List<ModeratedAdmission> validated(Active a,MinecraftServer server,Collection<ModeratedAdmission> complete){
        if (complete == null || complete.size() > ExpeditionAudienceRoster.MAX_DISPLAYED)return null;
        var entries = new ArrayList<ModeratedAdmission>();
        var seen = new HashSet<UUID>();
        for (var entry : complete) {
            if (entry == null || entries.size() >= ExpeditionAudienceRoster.MAX_DISPLAYED)return null;
            var p = entry.player();
            if (p instanceof FakePlayer || p.isRemoved() || p.serverLevel() != a.level()
                || p.connection != entry.listener() || !entry.listener().isAcceptingMessages()
                || server.getPlayerList().getPlayer(p.getUUID()) != p || !seen.add(p.getUUID()))return null;
            entries.add(entry);
        }
        entries.sort(Comparator.comparing(e->e.player().getUUID()));
        return List.copyOf(entries);
    }

    private boolean rejectRoster(Active a) {
        agreement = null;
        a.commands().replaceAuthorized(List.of());
        return false;
    }

    /** Mode stays enabled, but all shares/pending are quarantined. No automatic regrant. */
    public void emptyAudience(MinecraftServer server) {
        requireThread(server);
        var a = current(server);
        if (a != null) rejectRoster(a);
    }

    private Active current(MinecraftServer server) {
        var a = active;
        return a != null && a.level().getServer() == server ? a : null;
    }

    private static void requireThread(MinecraftServer server) {
        if (server == null || !server.isSameThread()) throw new IllegalStateException("server thread required");
    }

    /** Exact-level POST: after that level's gameTime/block changes, before connection tick.
     * Earlier actions fail closed; never replay an event or resample in an action hook.
     */
    public void afterLevelTick(LevelTickEvent.Post event) {
        var a = active;
        if(a!=null && event.getLevel()==a.level()){
            requireThread(a.level().getServer());
            a.commands().advance();
        }
    }

    /** Subscribe LOWEST, no receiveCanceled; ordinary right-click action is never cancelled. */
    public void rightClick(PlayerInteractEvent.RightClickBlock event) {
        var a = active;
        if (a != null && event.getLevel() == a.level() && event.getEntity() instanceof ServerPlayer
            && !event.isCanceled()) {
            requireThread(a.level().getServer());
            a.commands().observe(event);
        }
    }

    public void logout(PlayerEvent.PlayerLoggedOutEvent event) {
        var a = active;
        if (a != null && event.getEntity() instanceof ServerPlayer p && p.getServer() == a.level().getServer()) {
            requireThread(a.level().getServer());
            agreement=null;
            a.commands().departedTrackedActor(p);
        }
    }

    public void dimensionChanged(PlayerEvent.PlayerChangedDimensionEvent event) {
        var a = active;
        if (a != null && a.level().dimension().equals(event.getFrom())
            && event.getEntity() instanceof ServerPlayer p && p.getServer() == a.level().getServer()) {
            requireThread(a.level().getServer());
            agreement=null;
            a.commands().departedTrackedActor(p);
        }
    }

    /** The OLD player object is authority for invalidation, even if its listener was already moved. */
    public void cloned(PlayerEvent.Clone event) {
        var a = active;
        if (a != null && event.getOriginal() instanceof ServerPlayer old
            && old.getServer() == a.level().getServer()) {
            requireThread(a.level().getServer());
            agreement=null;
            a.commands().departedTrackedActor(old);
        }
    }

    // Login, a respawn's new object and dimension entry never grant admission or attach automatically.

    public void unloaded(LevelEvent.Unload event) {
        var a = active;
        if (a != null && event.getLevel() == a.level()) disable(a.level().getServer());
    }

    public void stopping(ServerStoppingEvent event) { disable(event.getServer()); }

    /** Volatile lab ledger is discarded on hard disable; a later trial starts empty. */
    public void disable(MinecraftServer server) {
        var a = current(server);
        if (a == null) return;
        requireThread(server);
        active = null;
        agreement = null;
        a.commands().close();
    }
}
