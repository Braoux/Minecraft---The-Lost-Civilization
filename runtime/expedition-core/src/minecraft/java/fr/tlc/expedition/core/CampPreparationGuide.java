package fr.tlc.expedition.core;

import com.mojang.brigadier.CommandDispatcher;
import java.util.EnumMap;
import java.util.HashMap;
import java.util.UUID;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;
import net.minecraft.ChatFormatting;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.chat.ClickEvent;
import net.minecraft.network.chat.Component;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.ServerGamePacketListenerImpl;
import net.minecraft.tags.ItemTags;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.ShulkerBoxBlock;
import net.neoforged.neoforge.common.util.FakePlayer;

/**
 * Voluntary, private, inventory-read-only Minecraft camp guide (#519/#520).
 * Host must explicitly register it. No listener/automatic activation, placement, ticks or persistence.
 */
public final class CampPreparationGuide {
    private static final String COMMAND = "tlc-camp";
    private static final String PREFIX = "/" + COMMAND;
    private CampPreparationGuide() {}

    public enum Plan { SHORT, BIVOUAC, EXPOSED }
    public enum Kit { SHELTER, BED, LIGHT, SIMPLE_MEAL, OTHER_EDIBLE, STORAGE, COOKING }

    /** Counts of directly carried stacks only; no identities, coordinates or item contents. */
    public record Snapshot(Map<Kit, Integer> counts) {
        public Snapshot {
            counts = Map.copyOf(counts);
            for (Kit kind : Kit.values()) {
                Integer n = counts.get(kind);
                if (n == null || n < 0) throw new IllegalArgumentException("invalid kit snapshot");
            }
        }
        public int count(Kit kind) { return counts.get(Objects.requireNonNull(kind)); }
    }

    /** Explicit actor binding: caller must be a live authenticated dedicated-server player. */
    private static boolean live(MinecraftServer server, ServerPlayer p, ServerGamePacketListenerImpl listener) {
        return server != null && server.isSameThread() && server.isDedicatedServer()
            && server.usesAuthentication() && server.enforceSecureProfile()
            && p != null && listener != null && !(p instanceof FakePlayer) && !p.isRemoved()
            && p.isAlive() && !p.isSpectator() && p.connection == listener && listener.player == p && listener.isAcceptingMessages()
            && p.getGameProfile() != null && p.getUUID().equals(p.getGameProfile().getId())
            && server.getPlayerList().getPlayer(p.getUUID()) == p && p.serverLevel().getServer() == server
            && server.getLevel(p.serverLevel().dimension()) == p.serverLevel();
    }

    /** Read actual own carried items on server thread. No chest, menu, armor or nested contents access. */
    public static Optional<Snapshot> readOwn(MinecraftServer server, ServerPlayer actor,
                                             ServerGamePacketListenerImpl listener) {
        if (!live(server, actor, listener)) return Optional.empty();
        Inventory inv = actor.getInventory();
        if (inv == null || inv.player != actor || inv.items.size() != Inventory.INVENTORY_SIZE
            || inv.items.size() != 36 || inv.offhand.size() != 1) return Optional.empty();
        var counts = new EnumMap<Kit, Integer>(Kit.class);
        for (Kit kind : Kit.values()) counts.put(kind, 0);
        for (ItemStack stack : inv.items) if (!readStack(stack, counts)) return Optional.empty();
        if (!readStack(inv.offhand.getFirst(), counts)) return Optional.empty();
        if (!live(server, actor, listener)) return Optional.empty();
        return Optional.of(new Snapshot(counts));
    }

    private static void add(EnumMap<Kit, Integer> counts, Kit kind, int n) {
        counts.put(kind, Math.addExact(counts.get(kind), n));
    }

    private static boolean readStack(ItemStack stack, EnumMap<Kit, Integer> counts) {
        if (stack == null) return false;
        if (stack.isEmpty()) return true;
        int n = stack.getCount();
        // A malformed/oversized stack is not silently interpreted as useful supply.
        if (n <= 0 || n > stack.getMaxStackSize() || n > 99) return false;
        if (stack.is(ItemTags.PLANKS) || stack.is(ItemTags.WOOL) || stack.is(ItemTags.LOGS)
            || stack.is(Items.COBBLESTONE) || stack.is(Items.STONE) || stack.is(Items.DIRT)) add(counts, Kit.SHELTER, n);
        if (stack.is(ItemTags.BEDS)) add(counts, Kit.BED, n);
        if (stack.is(Items.TORCH) || stack.is(Items.SOUL_TORCH) || stack.is(Items.LANTERN)
            || stack.is(Items.SOUL_LANTERN) || stack.is(Items.CAMPFIRE) || stack.is(Items.SOUL_CAMPFIRE)) add(counts, Kit.LIGHT, n);
        if (simpleMeal(stack) && stack.has(DataComponents.FOOD)) add(counts, Kit.SIMPLE_MEAL, n);
        else if (stack.has(DataComponents.FOOD)) add(counts, Kit.OTHER_EDIBLE, n);
        if (stack.is(Items.CHEST) || stack.is(Items.TRAPPED_CHEST) || stack.is(Items.BARREL)
            || stack.getItem() instanceof BlockItem b && b.getBlock() instanceof ShulkerBoxBlock) add(counts, Kit.STORAGE, n);
        if (stack.is(Items.CAMPFIRE) || stack.is(Items.SOUL_CAMPFIRE) || stack.is(Items.FURNACE)
            || stack.is(Items.SMOKER)) add(counts, Kit.COOKING, n);
        return true;
    }

    private static boolean simpleMeal(ItemStack s) {
        return s.is(Items.BREAD) || s.is(Items.APPLE) || s.is(Items.BAKED_POTATO)
            || s.is(Items.CARROT) || s.is(Items.BEETROOT) || s.is(Items.MELON_SLICE)
            || s.is(Items.COOKED_BEEF) || s.is(Items.COOKED_PORKCHOP) || s.is(Items.COOKED_MUTTON)
            || s.is(Items.COOKED_CHICKEN) || s.is(Items.COOKED_RABBIT) || s.is(Items.COOKED_COD)
            || s.is(Items.COOKED_SALMON) || s.is(Items.PUMPKIN_PIE) || s.is(Items.MUSHROOM_STEW)
            || s.is(Items.RABBIT_STEW) || s.is(Items.BEETROOT_SOUP);
    }

    /** One accepted private guide response per live actor per server tick; bounded transient map. */
    private static final class CommandGate {
        private static final int CAP = 256, TTL_TICKS = 200;
        private final HashMap<UUID, Integer> last = new HashMap<>();
        private MinecraftServer owner;
        boolean allow(MinecraftServer server, ServerPlayer player) {
            if (!live(server, player, player.connection)) return false;
            if (owner == null) owner = server;
            if (owner != server) return false;
            int now = server.getTickCount();
            // No persistent actor roster: remove disconnected and expired entries on use;
            // clear obsolete epochs across the server int tick wrap without overflow arithmetic.
            last.entrySet().removeIf(e -> now < e.getValue() || (long) now - e.getValue() >= TTL_TICKS
                || server.getPlayerList().getPlayer(e.getKey()) == null);
            UUID id = player.getUUID();
            Integer prior = last.get(id);
            if (prior != null && prior == now) return false;
            if (prior == null && last.size() >= CAP) return false;
            last.put(id, now);
            return true;
        }
    }

    /**
     * Register once during the host's normal command registration, only if explicitly enabled.
     * Literal branches: no target names, selectors, arguments, or access to other inventories.
     */
    public static void register(CommandDispatcher<CommandSourceStack> dispatcher) {
        Objects.requireNonNull(dispatcher);
        if (dispatcher.getRoot().getChild(COMMAND) != null) throw new IllegalStateException("camp command already registered");
        var gate = new CommandGate();
        dispatcher.register(Commands.literal(COMMAND)
            .requires(s -> s.getPlayer() != null && !(s.getPlayer() instanceof FakePlayer))
            .executes(c -> menu(c.getSource(), gate))
            .then(Commands.literal("preparer")
                .then(Commands.literal("court").executes(c -> prepare(c.getSource(), gate, Plan.SHORT)))
                .then(Commands.literal("bivouac").executes(c -> prepare(c.getSource(), gate, Plan.BIVOUAC)))
                .then(Commands.literal("expose").executes(c -> prepare(c.getSource(), gate, Plan.EXPOSED))))
            .then(Commands.literal("halte").executes(c -> advice(c.getSource(), gate,
                "Halte libre : choisissez un endroit accessible et sûr, installez votre abri ou votre feu si vous le souhaitez. Gardez une possibilité de retour.",
                "Vous pouvez préparer le repas, laisser le camp avec accord ou le démonter vous-mêmes. Aucune construction, réinitialisation ou progression automatique.")))
            .then(Commands.literal("repartir").executes(c -> advice(c.getSource(), gate,
                "Reprise libre : revérifiez ce que vous emportez, récupérez ce que vous voulez garder et choisissez de continuer ou de rentrer.",
                "Les joueurs absents peuvent reprendre plus tard selon les règles de votre sortie. Ni téléportation ni obligation de dormir.")))
            .then(Commands.literal("foyer").executes(c -> advice(c.getSource(), gate,
                "Foyer : utilisez vos ateliers, cuisine, coffres et salle des cartes à votre convenance. Préparez un repas, rangez du matériel ou invitez vos amis à une activité.",
                "Pour un compagnon apprivoisé, choisissez l'attente ou le suivi dans Minecraft. Ne modifiez pas sans accord les animaux et biens des autres. Rien n'est exigé chaque jour."))));
    }

    private static ServerPlayer actor(CommandSourceStack src, CommandGate gate) {
        var p = src.getPlayer();
        return p != null && src.getEntity() == p && src.getLevel() == p.serverLevel()
            && live(src.getServer(), p, p.connection) && gate.allow(src.getServer(), p) ? p : null;
    }

    private static void say(ServerPlayer p, String line) { p.sendSystemMessage(Component.literal(line)); }
    private static Component choice(String title, String path) {
        return Component.literal("[" + title + "]").withStyle(ChatFormatting.AQUA)
            .withStyle(s -> s.withClickEvent(new ClickEvent(ClickEvent.Action.RUN_COMMAND, PREFIX + path)));
    }
    private static void choices(ServerPlayer p) {
        p.sendSystemMessage(Component.literal("")
            .append(choice("Sortie courte", " preparer court")).append("  ")
            .append(choice("Bivouac", " preparer bivouac")).append("  ")
            .append(choice("Terrain exposé", " preparer expose")));
        p.sendSystemMessage(Component.literal("")
            .append(choice("Faire halte", " halte")).append("  ")
            .append(choice("Repartir", " repartir")).append("  ")
            .append(choice("Retour au foyer", " foyer")));
    }
    private static int menu(CommandSourceStack src, CommandGate gate) {
        var p = actor(src, gate);
        if (p == null) return 0;
        say(p, "Guide pratique de campement : choisissez votre intention. Aucun prérequis, récompense ou contrôle de progression.");
        choices(p);
        return 1;
    }
    private static int advice(CommandSourceStack src, CommandGate gate, String... lines) {
        var p = actor(src, gate);
        if (p == null) return 0;
        for (String line : lines) say(p, line);
        choices(p);
        return 1;
    }
    private static String stock(Snapshot s, Kit kit) {
        int n = s.count(kit);
        return n == 0 ? "non repéré dans vos poches" : n + " repéré(s)";
    }
    private static String nextChoice(Plan plan, Snapshot s) {
        return switch (plan) {
            case SHORT -> s.count(Kit.SIMPLE_MEAL) == 0 || s.count(Kit.LIGHT) == 0
                ? "Si vous prolongez la sortie, vérifiez un repas simple et de quoi éclairer. Le couchage et le stockage peuvent rester au foyer."
                : "Repas simples et lumière repérés. Si vous rentrez vite, le couchage et le stockage peuvent rester au foyer.";
            case BIVOUAC -> s.count(Kit.SHELTER) == 0
                ? "Aucun matériau d'abri usuel repéré : choisissez un refuge déjà accessible ou préparez ce que vous souhaitez emporter. Le lit reste facultatif."
                : s.count(Kit.COOKING) == 0
                    ? "Matériaux d'abri repérés : choisissez votre halte. Si vous voulez cuisiner, emportez un équipement ou utilisez une installation accessible."
                    : "Abri et équipement de cuisine repérés : choisissez votre halte, vérifiez nourriture et combustible, sans obligation d'y passer la nuit.";
            case EXPOSED -> s.count(Kit.SHELTER) == 0 || s.count(Kit.LIGHT) == 0
                ? "Si vous voulez éviter une halte exposée, privilégiez un refuge accessible ou emportez de quoi vous couvrir et éclairer. Faire demi-tour reste possible."
                : "Abri et lumière repérés : choisissez un site de repli, gardez de quoi revenir et vérifiez les réserves avec votre groupe.";
        };
    }
    private static int prepare(CommandSourceStack src, CommandGate gate, Plan plan) {
        var p = actor(src, gate);
        if (p == null) return 0;
        var current = readOwn(src.getServer(), p, p.connection);
        if (current.isEmpty()) {
            say(p, "Lecture des poches indisponible. Vous restez libre de préparer et de repartir.");
            choices(p);
            return 1; // Never returns a quantity or readiness result to a command caller.
        }
        Snapshot s = current.get();
        say(p, switch (plan) {
            case SHORT -> "Sortie courte : privilégiez ce que vous pouvez rapporter et prévoyez un retour simple.";
            case BIVOUAC -> "Bivouac : prévoyez de quoi vous abriter, éclairer, manger et reprendre la route.";
            case EXPOSED -> "Terrain exposé : prévoyez un abri de repli, une lumière accessible et des vivres supplémentaires si besoin.";
        });
        say(p, "Abri — " + stock(s, Kit.SHELTER) + " (matériaux usuels, quantité à vérifier selon votre choix)."
            + " Couchage — " + stock(s, Kit.BED) + (plan == Plan.SHORT ? " (facultatif)." : " (facultatif selon la halte)."));
        say(p, "Éclairage — " + stock(s, Kit.LIGHT) + ". Repas simples — " + stock(s, Kit.SIMPLE_MEAL)
            + ". Autres comestibles non évalués — " + stock(s, Kit.OTHER_EDIBLE) + ".");
        say(p, "Stockage — " + stock(s, Kit.STORAGE) + " (contenu non lu). Cuisine — " + stock(s, Kit.COOKING)
            + " (fonctionnement et combustible à vérifier)." );
        say(p, nextChoice(plan, s));
        say(p, "Lecture indicative de votre inventaire principal et main secondaire, limitée aux équipements repérables."
            + " Les catégories peuvent se recouper ; ni coffre déployé, ni réserve commune, ni garantie de sécurité."
            + " Emportez uniquement ce qui vous paraît utile.");
        choices(p);
        return 1;
    }
}
