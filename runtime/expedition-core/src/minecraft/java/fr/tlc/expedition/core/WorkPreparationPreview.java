package fr.tlc.expedition.core;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;
import java.util.OptionalInt;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.ServerGamePacketListenerImpl;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.util.FakePlayer;

/**
 * Private, optional worksite preparation preview (#123). Reads the existing
 * authorized board projection and the actor's carried item types, never escrow.
 * No event, command, transaction, reservation, placement, capsule or data write.
 */
public final class WorkPreparationPreview implements AutoCloseable {
    private static final boolean ACTIVATION = false;

    /** Internal display data. Matching type does not attest admissibility of a stack. */
    private record Row(Item type, int quote, int carried, OptionalInt outstanding) {}
    private record Preview(List<Row> rows, boolean collectiveOpen, boolean collectiveClosed) {
        private Preview { rows = List.copyOf(rows); }
    }

    private final ServerLevel level;
    private final MinecraftServer server;
    private final WorkFundingBoardPresenter.Authority authority;
    private boolean closed;

    /** Same trusted installed-site authority as the existing board, never client input. */
    public WorkPreparationPreview(ServerLevel level, WorkFundingBoardPresenter.Authority authority) {
        this.level = Objects.requireNonNull(level);
        this.server = level.getServer();
        this.authority = Objects.requireNonNull(authority);
        requireThread();
        if (!ACTIVATION || !server.isDedicatedServer() || !server.usesAuthentication()
            || !server.enforceSecureProfile()) throw new IllegalStateException("work preparation locked");
    }

    private void requireThread() {
        if (!server.isSameThread()) throw new IllegalStateException("server thread required");
    }

    private boolean live(ServerPlayer actor, ServerGamePacketListenerImpl listener, BlockPos site) {
        return !closed && server.usesAuthentication() && server.enforceSecureProfile()
            && server.getLevel(level.dimension()) == level && actor != null && listener != null
            && !(actor instanceof FakePlayer) && !actor.isRemoved() && actor.isAlive() && !actor.isSpectator()
            && actor.serverLevel() == level && actor.connection == listener && listener.player == actor
            && actor.getGameProfile() != null && actor.getUUID().equals(actor.getGameProfile().getId())
            && listener.isAcceptingMessages() && server.getPlayerList().getPlayer(actor.getUUID()) == actor
            && site != null && level.hasChunkAt(site) && actor.distanceToSqr(Vec3.atCenterOf(site)) <= 36.0;
    }

    /** Trusted host calls only for a genuine deliberate use of the installed worksite.
     * Do not register a polling route or treat a preview as authorization to transfer. */
    public boolean present(ServerPlayer actor, ServerGamePacketListenerImpl listener, BlockPos site) {
        requireThread();
        BlockPos at = null;
        try {
            if (!live(actor, listener, site)) return false;
            at = site.immutable();
            var first = authority.current(actor, level, at);
            if (first == null || first.isEmpty() || !live(actor, listener, at)) return unavailable(actor, listener, at);
            var selection = first.get();
            if (!selection.dimension().equals(level.dimension().location().toString())) return unavailable(actor, listener, at);
            var board = WorkFundingBoard.project(selection.registry(), selection.world(), selection.dimension(),
                selection.exactPlan(), actor.getUUID(), selection.actorMayReadAggregate(), selection.aggregateGrants());
            if (board.isEmpty() || !live(actor, listener, at)) return unavailable(actor, listener, at);
            var firstPreview = preview(actor, board.get());
            if (firstPreview.isEmpty()) return unavailable(actor, listener, at);
            // Revalidate the exact selection, current grants and carried-type observation.
            // Refuse rather than show a stale quote, revoked aggregate or changed hands.
            var last = authority.current(actor, level, at);
            if (!first.equals(last) || !live(actor, listener, at)) return unavailable(actor, listener, at);
            if (!firstPreview.equals(preview(actor, board.get()))) return unavailable(actor, listener, at);
            if (!live(actor, listener, at)) return false;
            actor.sendSystemMessage(render(firstPreview.get()));
            return true;
        } catch (RuntimeException | LinkageError invalid) {
            return unavailable(actor, listener, at);
        }
    }

    private static Optional<Preview> preview(ServerPlayer actor, WorkFundingBoard.View board) {
        if (board.materials().isEmpty() || board.materials().size() > WorkFundingLedger.MAX_MATERIALS)
            return Optional.empty();
        Map<Item, Integer> counts = new HashMap<>();
        var ordered = new ArrayList<Item>(board.materials().size());
        for (var material : board.materials()) {
            ResourceLocation key = ResourceLocation.tryParse(material.material());
            if (key == null) return Optional.empty();
            Item type = BuiltInRegistries.ITEM.getOptional(key).orElse(Items.AIR);
            if (type == Items.AIR || !key.equals(BuiltInRegistries.ITEM.getKey(type)) || counts.put(type, 0) != null)
                return Optional.empty();
            ordered.add(type);
        }
        Inventory inv = actor.getInventory();
        if (inv == null || inv.player != actor || inv.items.size() != Inventory.INVENTORY_SIZE
            || inv.items.size() != 36 || inv.offhand.size() != 1) return Optional.empty();
        for (ItemStack stack : inv.items) if (!countType(stack, counts)) return Optional.empty();
        if (!countType(inv.offhand.getFirst(), counts)) return Optional.empty();
        var shared = board.collective();
        // Missing/withheld collective view intentionally never reveals even whether financing is open.
        boolean open = shared.isPresent() && shared.get().phase() == WorkFundingLedger.Phase.FUNDING;
        boolean stopped = shared.isPresent() && !open;
        if (shared.isPresent() && shared.get().materials().size() != ordered.size()) return Optional.empty();
        var rows = new ArrayList<Row>(ordered.size());
        for (int i = 0; i < ordered.size(); i++) {
            var own = board.materials().get(i);
            var type = ordered.get(i);
            OptionalInt outstanding = OptionalInt.empty();
            if (shared.isPresent()) {
                var collective = shared.get().materials().get(i);
                if (!own.material().equals(collective.material())) return Optional.empty();
                if (open) {
                    outstanding = collective.missingToFund();
                    if (outstanding.isEmpty() || outstanding.getAsInt() < 0 || outstanding.getAsInt() > own.quote())
                        return Optional.empty();
                }
            }
            rows.add(new Row(type, own.quote(), counts.get(type), outstanding));
        }
        return Optional.of(new Preview(rows, open, stopped));
    }

    private static boolean countType(ItemStack stack, Map<Item, Integer> counts) {
        if (stack == null) return false;
        if (stack.isEmpty()) return true;
        int n = stack.getCount();
        if (n <= 0 || n > stack.getMaxStackSize() || n > 99) return false;
        Item item = stack.getItem();
        Integer before = counts.get(item);
        if (before != null) counts.put(item, Math.addExact(before, n));
        return true;
    }

    private static Component render(Preview view) {
        MutableComponent text = Component.literal("CHANTIER — Préparer ce que j'emporte");
        text.append(Component.literal("\nDevis existant et types d'objets dans vos poches. Ce n'est pas un devis de dépôt."));
        if (view.collectiveOpen()) text.append(Component.literal("\nCollecte partagée ouverte : le manque visible est celui des reçus, non un stock contrôlé."));
        else if (view.collectiveClosed()) text.append(Component.literal("\nD'après l'état collectif partagé, ne préparez pas un nouveau dépôt pour cette collecte."));
        else text.append(Component.literal("\nÉtat collectif non partagé : aucun manque ni suggestion de contribution déduit."));
        for (var row : view.rows()) {
            text.append(Component.literal("\n")).append(Component.translatable(row.type().getDescriptionId()))
                .append(Component.literal(" : devis " + row.quote() + " | vous portez " + row.carried()));
            if (row.outstanding().isPresent()) {
                int missing = row.outstanding().getAsInt();
                text.append(Component.literal(" | manque comptable " + missing
                    + " | correspondance indicative au plus " + Math.min(missing, row.carried())));
            }
        }
        text.append(Component.literal("\nInventaire principal et main secondaire uniquement. Les types ne prouvent pas l'admissibilité des piles ; "
            + "contenus de coffres, accessoires ou réserves d'autres personnes non consultés. Aucun montant réservé ou prélevé."));
        text.append(Component.literal("\nVous pouvez rapporter du matériel, choisir un détour accessible ou revenir plus tard. "
            + "Aucune pose ni possibilité de construire n'est attestée, même si le devis semble couvert."));
        return text;
    }

    private boolean unavailable(ServerPlayer actor, ServerGamePacketListenerImpl listener, BlockPos at) {
        try {
            if (live(actor, listener, at)) actor.sendSystemMessage(Component.literal("Aperçu indisponible. Aucun transfert demandé."));
        } catch (RuntimeException | LinkageError invalid) { /* fixed response, no raw error */ }
        return false;
    }

    @Override public void close() {
        requireThread();
        closed = true;
    }
}
