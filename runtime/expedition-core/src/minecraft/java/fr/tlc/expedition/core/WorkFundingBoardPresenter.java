package fr.tlc.expedition.core;

import java.util.Map;
import java.util.Objects;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.ServerGamePacketListenerImpl;
import net.minecraft.world.item.Items;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.util.FakePlayer;

/** Explicitly wired server-only presenter; no event bus, route, packet,
 * storage open, provisioning, inventory movement, construction or broadcast. */
public final class WorkFundingBoardPresenter implements AutoCloseable {
    private static final boolean ACTIVATION = false;

    /**
     * Server-owned current read authority. Return a selection only after
     * resolving exact installed site, discovery/eligibility, active world,
     * independently anchored reconciled registry and current per-work/public
     * aggregate grants. No client supplies these facts. Reading must not
     * create data, reserve stock or recover an intent. Absence fails closed.
     */
    @FunctionalInterface
    public interface Authority {
        Optional<Selection> current(ServerPlayer actor, ServerLevel level, BlockPos installedSite);

        /** Same owner, explicit alternate read of the current installed site.
         * Return an atomic, independently read-authorized pair for this actor:
         * first is the current primary selection; second is separately disclosed
         * and eligible at this same site, for equivalent purpose. Establish
         * compiler evidence origin, integrity, freshness and exact common scope;
         * both selections use the same anchored, reconciled current registry.
         * No client work ID, cached proof, side effect or authority expansion.
         * Existing owners that cannot establish this return no comparison. */
        default Optional<Alternatives> currentAlternatives(ServerPlayer actor,ServerLevel level,
                BlockPos installedSite) {
            return Optional.empty();
        }

        /** Same owner, distinct voluntary local read of the current primary
         * work. Return only after independently authenticating the exact
         * current private #760 binding (complete source/provenance/selection
         * and canonical digest), its plan/devis, the same actual discovered
         * site, current actor read authorization and the independently anchored
         * worldPin-to-registry-world identity. Never trust a client or cache.
         * No real provider is installed; all existing owners deny by default.
         * Synchronous, read-only and nonreentrant on the server thread. */
        default Optional<SelectedNetworkWork> currentSelectedNetworkWork(ServerPlayer actor,ServerLevel level,
                BlockPos installedSite) {
            return Optional.empty();
        }

    }

    /** Internal server input, never a packet, UI DTO, or log record. */
    public record Selection(UUID world, String dimension, WorkFundingLedger.Plan exactPlan,
            WorldFundingRegistry registry, boolean actorMayReadAggregate, Set<UUID> aggregateGrants) {
        public Selection {
            Objects.requireNonNull(world);
            Objects.requireNonNull(dimension);
            Objects.requireNonNull(exactPlan);
            Objects.requireNonNull(registry);
            if (aggregateGrants == null || aggregateGrants.size() > WorkFundingLedger.MAX_RECEIPTS)
                throw new IllegalArgumentException("aggregate grant bounds");
            aggregateGrants = Set.copyOf(aggregateGrants);
        }
        @Override public String toString() { return "Selection[redacted]"; }
    }

    /** Private owner projection, never a packet, UI DTO or log record. */
    public record Alternatives(Selection primary, Selection alternative,
            WorkAlternativesCard.Comparison comparison) {
        public Alternatives {
            Objects.requireNonNull(primary);
            Objects.requireNonNull(alternative);
            Objects.requireNonNull(comparison);
        }
        @Override public String toString(){return "WorkAlternatives[redacted]";}
    }

    /** Redacted internal projection after independent verification of the full
     * #760 binding by the same trusted owner. No segment/geometry/source
     * document, no UI DTO or client-authorized proof. The digest is not a
     * signature. WorldPin is private and linked to primary.world by owner. */
    public record SelectedNetworkWork(Selection primary,int version,String kind,String authority,
            String worldPin,String dimension,String bindingDigest,String planDigest,
            Map<String,Integer> bill,int plannedCells,int placements) {
        private static final Set<String> SURFACE=Set.of("minecraft:stone","minecraft:cobblestone",
            "minecraft:stone_bricks","minecraft:polished_andesite");
        public SelectedNetworkWork {
            Objects.requireNonNull(primary);
            if(version!=1||!"selected-partial-surface-work".equals(kind)||!"none".equals(authority)
                ||!pin(worldPin)||!pin(bindingDigest)||!pin(planDigest)||dimension==null
                ||!dimension.equals(primary.dimension())||!planDigest.equals(primary.exactPlan().exactDigest())
                ||bill==null||bill.isEmpty()||bill.size()>SURFACE.size()||!bill.equals(primary.exactPlan().bill())
                ||plannedCells<1||plannedCells>128||placements!=plannedCells)
                throw new IllegalArgumentException("selected network quote unavailable");
            bill=Map.copyOf(bill);
            long units=0;
            for(var row:bill.entrySet()){
                if(!SURFACE.contains(row.getKey())||row.getValue()<1||row.getValue()>128)
                    throw new IllegalArgumentException("selected network quote unavailable");
                units+=row.getValue();
            }
            if(units!=placements)throw new IllegalArgumentException("selected network quote unavailable");
        }
        private static boolean pin(String digest){return digest!=null&&digest.matches("[0-9a-f]{64}");}
        @Override public String toString(){return "SelectedNetworkWork[redacted]";}
    }

    private final ServerLevel level;
    private final MinecraftServer server;
    private final Authority authority;
    private boolean closed;

    public WorkFundingBoardPresenter(ServerLevel level, Authority authority) {
        this.level = Objects.requireNonNull(level);
        this.server = level.getServer();
        this.authority = Objects.requireNonNull(authority);
        requireThread();
        if (!ACTIVATION || !server.isDedicatedServer() || !server.usesAuthentication() ||
            !server.enforceSecureProfile()) throw new IllegalStateException("funding board locked");
    }

    private void requireThread() {
        if (!server.isSameThread()) throw new IllegalStateException("server thread required");
    }

    private boolean live(ServerPlayer actor, ServerGamePacketListenerImpl listener, BlockPos site) {
        return !closed && server.usesAuthentication() && server.enforceSecureProfile() &&
            server.getLevel(level.dimension()) == level && actor != null && listener != null &&
            !(actor instanceof FakePlayer) && !actor.isRemoved() && actor.isAlive() &&
            actor.serverLevel() == level && actor.connection == listener && listener.player == actor &&
            actor.getGameProfile() != null && actor.getUUID().equals(actor.getGameProfile().getId()) &&
            listener.isAcceptingMessages() && server.getPlayerList().getPlayer(actor.getUUID()) == actor &&
            site != null && level.hasChunkAt(site) && actor.distanceToSqr(Vec3.atCenterOf(site)) <= 36.0;
    }

    /** Genuine worksite-use handler only. Exact live listener and installed
     * site, no command, client-selected work ID, async callback or poll. */
    public boolean present(ServerPlayer actor, ServerGamePacketListenerImpl listener, BlockPos site) {
        requireThread();
        BlockPos at = null;
        try {
            if (!live(actor, listener, site)) return false;
            at = site.immutable();
            var first = authority.current(actor, level, at);
            if (first == null || first.isEmpty()) return unavailable(actor, listener, at);
            var selection = first.get();
            if (!selection.dimension().equals(level.dimension().location().toString()))
                return unavailable(actor, listener, at);
            var view = WorkFundingBoard.project(selection.registry(), selection.world(), selection.dimension(),
                selection.exactPlan(), actor.getUUID(), selection.actorMayReadAggregate(), selection.aggregateGrants());
            if (view.isEmpty()) return unavailable(actor, listener, at);
            var component = render(view.get());
            // Do not deliver a stale snapshot or revoked scope; host reads
            // are synchronous; a replaced listener never inherits access.
            var last = authority.current(actor, level, at);
            if (component.isEmpty() || !first.equals(last) || !live(actor, listener, at))
                return unavailable(actor, listener, at);
            actor.sendSystemMessage(component.get());
            return true;
        } catch (RuntimeException | LinkageError invalid) {
            // Fixed response only; no internal exception, ID or material list.
            return unavailable(actor, listener, at);
        }
    }

    /** Distinct deliberate comparison gesture at the installed worksite, using
     * only the existing current authority. No automatic display alongside a
     * normal board read; no caller or path to activation is established here. */
    public boolean presentAlternatives(ServerPlayer actor,ServerGamePacketListenerImpl listener,BlockPos site) {
        requireThread();
        BlockPos at=null;
        try{
            if(!comparisonLive(actor,listener,site))return false;
            at=site.immutable();
            var primary=authority.current(actor,level,at);
            if(primary==null||primary.isEmpty()||!comparisonLive(actor,listener,at))
                return comparisonUnavailable(actor,listener,at);
            var pair=authority.currentAlternatives(actor,level,at);
            if(pair==null||pair.isEmpty()||!comparisonLive(actor,listener,at))
                return comparisonUnavailable(actor,listener,at);
            var exact=pair.get();
            if(!primary.get().equals(exact.primary())
                ||!exact.primary().dimension().equals(level.dimension().location().toString()))
                return comparisonUnavailable(actor,listener,at);
            var card=WorkAlternativesCard.render(exact.primary(),exact.alternative(),exact.comparison());
            if(card.isEmpty())return comparisonUnavailable(actor,listener,at);
            // Revalidate the primary authority and BOTH exact selections/proof;
            // both reads are synchronous on the same thread, pure/non-reentrant.
            var lastPrimary=authority.current(actor,level,at);
            if(!primary.equals(lastPrimary)||!comparisonLive(actor,listener,at))
                return comparisonUnavailable(actor,listener,at);
            var lastPair=authority.currentAlternatives(actor,level,at);
            if(!pair.equals(lastPair)||!comparisonLive(actor,listener,at))
                return comparisonUnavailable(actor,listener,at);
            actor.sendSystemMessage(card.get());
            return true;
        }catch(RuntimeException|LinkageError invalid){
            return comparisonUnavailable(actor,listener,at);
        }
    }

    /** Distinct genuine local read gesture, never a request to choose a
     * segment or issue a work order. Uses the same existing current owner. */
    public boolean presentSelectedNetworkWork(ServerPlayer actor,ServerGamePacketListenerImpl listener,BlockPos site){
        requireThread();
        BlockPos at=null;
        try{
            if(!comparisonLive(actor,listener,site))return false;
            at=site.immutable();
            var primary=authority.current(actor,level,at);
            if(primary==null||primary.isEmpty()||!comparisonLive(actor,listener,at))
                return networkUnavailable(actor,listener,at);
            var proposed=authority.currentSelectedNetworkWork(actor,level,at);
            if(proposed==null||proposed.isEmpty()||!comparisonLive(actor,listener,at))
                return networkUnavailable(actor,listener,at);
            var exact=proposed.get();
            if(!primary.get().equals(exact.primary())
                ||!exact.dimension().equals(level.dimension().location().toString()))
                return networkUnavailable(actor,listener,at);
            var card=renderNetworkWork(exact);
            if(card.isEmpty())return networkUnavailable(actor,listener,at);
            // Both the existing board selection and exact attested network
            // bridge are re-read; no actor/connection or grant survives a change.
            var lastPrimary=authority.current(actor,level,at);
            if(!primary.equals(lastPrimary)||!comparisonLive(actor,listener,at))
                return networkUnavailable(actor,listener,at);
            var last=authority.currentSelectedNetworkWork(actor,level,at);
            if(!proposed.equals(last)||!comparisonLive(actor,listener,at))
                return networkUnavailable(actor,listener,at);
            actor.sendSystemMessage(card.get());return true;
        }catch(RuntimeException|LinkageError invalid){return networkUnavailable(actor,listener,at);}
    }

    private static Optional<Component> renderNetworkWork(SelectedNetworkWork quote){
        var s=quote.primary();
        if(!s.world().equals(s.registry().worldId()))return Optional.empty();
        var entry=s.registry().works().get(s.exactPlan().workId());
        if(entry==null||!entry.dimension().equals(s.dimension())||!entry.ledger().plan().equals(s.exactPlan()))
            return Optional.empty();
        // No receipt, phase, stock, other work, segment, pin or identity is
        // read into the player-facing text. The usual board remains separate.
        var text=Component.literal("CHANTIER — Proposition partielle de revêtement local");
        text.append(Component.literal("\nCe devis est lié à une proposition de réseau examinée par le propriétaire. "
            +quote.placements()+" poses envisagées, "+quote.bill().size()+" types de matériaux."));
        text.append(Component.literal("\nIl ne décrit pas un tronçon terminé, une voie praticable, un financement acquis"
            +" ou une mesure de coût/temps de voyage. Consultez le devis détaillé au tableau si vous le souhaitez."));
        text.append(Component.literal("\nVous pouvez reporter, contourner ou poursuivre votre propre projet. Aucun transfert, travail ou choix déclenché."));
        return Optional.of(text);
    }

    private boolean networkUnavailable(ServerPlayer actor,ServerGamePacketListenerImpl listener,BlockPos at){
        try{
            if(comparisonLive(actor,listener,at))
                actor.sendSystemMessage(Component.literal("Aperçu de chantier indisponible. Aucun transfert demandé."));
        }catch(RuntimeException|LinkageError invalid){ /* fixed response only */ }
        return false;
    }

    private boolean comparisonLive(ServerPlayer actor,ServerGamePacketListenerImpl listener,BlockPos site){
        return server.isSameThread()&&server.isDedicatedServer()&&live(actor,listener,site)&&!actor.isSpectator();
    }

    private boolean comparisonUnavailable(ServerPlayer actor,ServerGamePacketListenerImpl listener,BlockPos at){
        try{
            if(comparisonLive(actor,listener,at))
                actor.sendSystemMessage(Component.literal("Comparaison indisponible. Aucun transfert demandé."));
        }catch(RuntimeException|LinkageError invalid){ /* fixed response, no raw error */ }
        return false;
    }

    private boolean unavailable(ServerPlayer actor, ServerGamePacketListenerImpl listener, BlockPos at) {
        try {
            if (live(actor, listener, at))
                actor.sendSystemMessage(Component.literal("Tableau indisponible. Aucun transfert demandé."));
        } catch (RuntimeException | LinkageError invalid) {
            // The unavailable response is itself best-effort; do not expose exceptions.
        }
        return false;
    }

    private static Optional<Component> render(WorkFundingBoard.View view) {
        MutableComponent text = Component.literal("CHANTIER — Devis et contributions constatées");
        var collective = view.collective();
        if (collective.isEmpty()) {
            text.append(Component.literal("\nÉtat collectif non partagé. Vos reçus restent personnels."));
        } else {
            text.append(Component.literal("\n" + switch (collective.get().phase()) {
                case FUNDING -> collective.get().materials().stream().allMatch(row -> row.missingToFund().orElse(-1) == 0)
                    ? "Collecte complète, proposition non préparée. Aucun travail autorisé par ce statut."
                    : "Collecte ouverte. Le devis n'autorise aucun travail.";
                case READY_TO_PROPOSE -> "Devis financé : proposition prête, chantier non autorisé par ce statut.";
                case RETURNING -> "Retours en cours : seules les restitutions constatées comptent.";
                case RETURNED -> "Tous les dépôts enregistrés ont un reçu de restitution.";
            }));
        }
        int index = 0;
        for (var row : view.materials()) {
            var key = ResourceLocation.tryParse(row.material());
            if (key == null) return Optional.empty();
            var item = BuiltInRegistries.ITEM.getOptional(key).orElse(Items.AIR);
            if (item == Items.AIR) return Optional.empty();
            text.append(Component.literal("\n")).append(Component.translatable(item.getDescriptionId()))
                .append(Component.literal(" : devis " + row.quote() + " | vos dépôts " + row.deposited()
                    + ", restitués " + row.returned() + ", non restitués " + row.notReturned()));
            if (collective.isPresent()) {
                var shared = collective.get().materials().get(index);
                if (!shared.material().equals(row.material())) return Optional.empty();
                text.append(Component.literal(" | total collectif déposé " + shared.deposited()
                    + ", restitué " + shared.returned() + ", non restitué " + shared.notReturned()));
                if (shared.missingToFund().isPresent())
                    text.append(Component.literal(", manque " + shared.missingToFund().getAsInt()));
            }
            index++;
        }
        text.append(Component.literal("\nComptabilité des reçus, pas inventaire ni avancement du bâti. "
            + "Aucune ressource prélevée, aucune restitution lancée, aucune pose déclenchée."));
        return Optional.of(text);
    }

    @Override public void close() {
        requireThread();
        closed = true;
    }
}
