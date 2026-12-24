package fr.tlc.expedition.core;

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
