package fr.tlc.lab;

import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BarrelBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;

/** Inert one-block fixture; not a transaction, permission check or placement API. */
@GameTestHolder("tlc_gametest")
@PrefixGameTestTemplate(false)
public final class ReconstructionProbeTests {
    private static final String PAD = "reconstruction_probe_pad";
    private static final int FLAGS = Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE;
    private record Cells(BlockPos target, BlockPos foundation, BlockPos witness, BlockPos reserve) {
        static Cells at(BlockPos origin) {
            var t = origin.offset(2, 1, 1);
            return new Cells(t, t.below(), origin.offset(3, 1, 1), origin.offset(0, 1, 0));
        }
    }

    private static BlockPos origin(GameTestHelper h) {
        BlockPos relative = PadTests.templateOrigin(h), anchor = h.absolutePos(relative);
        require(h.absolutePos(relative.east()).equals(anchor.east())
             && h.absolutePos(relative.south()).equals(anchor.south()), "fixture must use Rotation.NONE");
        return anchor;
    }

    private static boolean exact(ServerLevel level, BlockPos pos, Block block) {
        return level.getBlockState(pos) == block.defaultBlockState();
    }

    private static boolean plainStone(ItemStack stack) {
        return !stack.isEmpty() && ItemStack.isSameItemSameComponents(stack, new ItemStack(Items.STONE));
    }

    private static boolean sameStack(ItemStack a, ItemStack b) {
        return a.isEmpty() ? b.isEmpty() : !b.isEmpty()
            && a.getCount() == b.getCount() && ItemStack.isSameItemSameComponents(a, b);
    }

    private static void require(boolean good, String message) {
        if (!good) throw new AssertionError(message);
    }

    // Synchronous server-thread call within this private GameTest only.
    // No repair or compensating world write on an inconsistent postcondition.
    private static boolean placeOne(ServerLevel level, BlockPos origin) {
        require(level.getServer().isSameThread(), "not the server thread");
        var c = Cells.at(origin);
        if (!level.hasChunkAt(c.target()) || !level.hasChunkAt(c.foundation())
            || !level.hasChunkAt(c.witness()) || !level.hasChunkAt(c.reserve())) return false;
        if (!exact(level, c.target(), Blocks.AIR) || !exact(level, c.foundation(), Blocks.STONE)
            || !exact(level, c.witness(), Blocks.AIR) || !exact(level, c.reserve(), Blocks.BARREL)
            || !(level.getBlockEntity(c.reserve()) instanceof BarrelBlockEntity barrel)) return false;
        ItemStack before = barrel.getItem(0).copy();
        if (!plainStone(before)) return false;
        ItemStack bystander = barrel.getItem(1).copy();
        BlockState reserveBefore = level.getBlockState(c.reserve());
        require(level.setBlock(c.target(), Blocks.STONE.defaultBlockState(), FLAGS),
            "inert placement returned false after preflight");
        require(exact(level, c.target(), Blocks.STONE) && exact(level, c.foundation(), Blocks.STONE)
            && exact(level, c.witness(), Blocks.AIR) && level.getBlockState(c.reserve()) == reserveBefore
            && level.getBlockEntity(c.reserve()) == barrel && sameStack(barrel.getItem(0), before)
            && sameStack(barrel.getItem(1), bystander), "unexpected state after inert placement; no compensation attempted");
        int remaining = before.getCount() - 1;
        ItemStack after = before.copy();
        after.shrink(1);
        barrel.setItem(0, remaining == 0 ? ItemStack.EMPTY : after);
        barrel.setChanged();
        require((remaining == 0 ? barrel.getItem(0).isEmpty()
                : plainStone(barrel.getItem(0)) && barrel.getItem(0).getCount() == remaining)
            && sameStack(barrel.getItem(1), bystander)
            && exact(level, c.target(), Blocks.STONE) && exact(level, c.foundation(), Blocks.STONE)
            && exact(level, c.witness(), Blocks.AIR) && level.getBlockState(c.reserve()) == reserveBefore
            && level.getBlockEntity(c.reserve()) == barrel, "unexpected final reserve or footprint");
        return true;
    }

    private static BarrelBlockEntity setup(ServerLevel level, Cells c, ItemStack stack) {
        require(exact(level, c.target(), Blocks.AIR) && exact(level, c.foundation(), Blocks.STONE)
            && exact(level, c.witness(), Blocks.AIR) && exact(level, c.reserve(), Blocks.AIR), "bad template");
        require(level.setBlock(c.reserve(), Blocks.BARREL.defaultBlockState(), FLAGS), "reserve setup failed");
        if (!(level.getBlockEntity(c.reserve()) instanceof BarrelBlockEntity barrel)) throw new AssertionError("no barrel");
        barrel.setItem(0, stack);
        barrel.setItem(1, new ItemStack(Items.DIRT, 2));
        return barrel;
    }

    private static void untouched(ServerLevel level, Cells c, BarrelBlockEntity barrel, ItemStack expected) {
        require(exact(level, c.reserve(), Blocks.BARREL) && level.getBlockEntity(c.reserve()) == barrel
            && sameStack(barrel.getItem(0), expected) && sameStack(barrel.getItem(1), new ItemStack(Items.DIRT, 2)),
            "reserve or bystander stack changed");
    }

    @GameTest(template = PAD, timeoutTicks = 20)
    public static void drawsOneOnlyAndRejectsReplay(GameTestHelper h) {
        var level = h.getLevel(); var origin = origin(h); var c = Cells.at(origin);
        var barrel = setup(level, c, new ItemStack(Items.STONE, 2));
        require(placeOne(level, origin), "expected placement");
        require(exact(level, c.target(), Blocks.STONE) && exact(level, c.foundation(), Blocks.STONE)
            && exact(level, c.witness(), Blocks.AIR), "placement evidence mismatch");
        untouched(level, c, barrel, new ItemStack(Items.STONE));
        require(!placeOne(level, origin), "replay accepted");
        untouched(level, c, barrel, new ItemStack(Items.STONE));
        require(exact(level, c.target(), Blocks.STONE) && exact(level, c.foundation(), Blocks.STONE)
            && exact(level, c.witness(), Blocks.AIR), "replay changed footprint");
        System.out.println("TLC_RECONSTRUCTION_PROBE_PASS draws-one-and-rejects-replay");
        h.succeed();
    }

    @GameTest(template = PAD, timeoutTicks = 20)
    public static void rejectsEmptyWrongAndCustomizedStock(GameTestHelper h) {
        var level = h.getLevel(); var origin = origin(h); var c = Cells.at(origin);
        var barrel = setup(level, c, ItemStack.EMPTY);
        var named = new ItemStack(Items.STONE);
        named.set(DataComponents.CUSTOM_NAME, Component.literal("fixture"));
        for (ItemStack stock : new ItemStack[]{ItemStack.EMPTY, new ItemStack(Items.DIRT, 2), named}) {
            barrel.setItem(0, stock.copy());
            require(!placeOne(level, origin), "invalid stock accepted");
            untouched(level, c, barrel, stock);
            require(exact(level, c.target(), Blocks.AIR) && exact(level, c.foundation(), Blocks.STONE)
                && exact(level, c.witness(), Blocks.AIR), "invalid stock changed footprint");
        }
        barrel.setItem(0, new ItemStack(Items.STONE));
        require(placeOne(level, origin) && exact(level, c.target(), Blocks.STONE), "last item placement failed");
        untouched(level, c, barrel, ItemStack.EMPTY);
        System.out.println("TLC_RECONSTRUCTION_PROBE_PASS rejects-invalid-stock");
        h.succeed();
    }

    @GameTest(template = PAD, timeoutTicks = 20)
    public static void refusesLateTargetConflict(GameTestHelper h) {
        var level = h.getLevel(); var origin = origin(h); var c = Cells.at(origin);
        var stock = new ItemStack(Items.STONE, 2);
        var barrel = setup(level, c, stock.copy());
        require(level.setBlock(c.target(), Blocks.DIRT.defaultBlockState(), FLAGS), "conflict setup failed");
        require(!placeOne(level, origin), "late conflict overwritten");
        untouched(level, c, barrel, stock);
        require(exact(level, c.target(), Blocks.DIRT) && exact(level, c.foundation(), Blocks.STONE)
            && exact(level, c.witness(), Blocks.AIR), "late conflict changed footprint");
        System.out.println("TLC_RECONSTRUCTION_PROBE_PASS refuses-late-target");
        h.succeed();
    }

    @GameTest(template = PAD, timeoutTicks = 20)
    public static void refusesFoundationAndWitnessDivergence(GameTestHelper h) {
        var level = h.getLevel(); var origin = origin(h); var c = Cells.at(origin);
        var stock = new ItemStack(Items.STONE, 2);
        var barrel = setup(level, c, stock.copy());
        require(level.setBlock(c.foundation(), Blocks.DIRT.defaultBlockState(), FLAGS), "foundation setup failed");
        require(!placeOne(level, origin), "invalid foundation accepted");
        untouched(level, c, barrel, stock);
        require(exact(level, c.target(), Blocks.AIR) && exact(level, c.foundation(), Blocks.DIRT)
            && exact(level, c.witness(), Blocks.AIR), "foundation refusal changed footprint");
        require(level.setBlock(c.foundation(), Blocks.STONE.defaultBlockState(), FLAGS), "reset failed");
        require(level.setBlock(c.witness(), Blocks.DIRT.defaultBlockState(), FLAGS), "witness setup failed");
        require(!placeOne(level, origin), "invalid witness accepted");
        untouched(level, c, barrel, stock);
        require(exact(level, c.target(), Blocks.AIR) && exact(level, c.foundation(), Blocks.STONE)
            && exact(level, c.witness(), Blocks.DIRT), "witness refusal changed footprint");
        System.out.println("TLC_RECONSTRUCTION_PROBE_PASS refuses-foundation-and-witness");
        h.succeed();
    }
}
