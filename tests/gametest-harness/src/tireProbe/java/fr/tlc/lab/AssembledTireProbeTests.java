package fr.tlc.lab;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.component.DataComponentType;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;

@GameTestHolder("tlc_gametest")
@PrefixGameTestTemplate(false)
public final class AssembledTireProbeTests {
    private static final ResourceLocation MOUNT = ResourceLocation.parse("offroad:wheel_mount");
    private static final ResourceLocation TIRE = ResourceLocation.parse("offroad:tire");
    private static final ResourceLocation ENGINE = ResourceLocation.parse("simulated:white_portable_engine");
    private static final String SABLE = "dev.ryanhcode.sable.";
    private static final String OFFROAD = "dev.ryanhcode.offroad.";
    private static final int OBSERVATION_TICK = 10;
    private static final int[][] WHEELS = {{0, 0}, {2, 0}, {0, 2}, {2, 2}};

    @GameTest(template = "tire_probe_pad", timeoutTicks = 35)
    public static void originalTiresSurviveAssembly(GameTestHelper helper) throws ReflectiveOperationException {
        ServerLevel level = helper.getLevel();
        BlockPos first = PadTests.templateOrigin(helper).offset(1, 1, 1);
        BlockPos anchor = helper.absolutePos(first);
        helper.assertTrue(helper.absolutePos(first.east()).equals(anchor.east())
                && helper.absolutePos(first.south()).equals(anchor.south()), "fixture must use Rotation.NONE");
        Class<?> wheelClass = Class.forName(OFFROAD + "content.blocks.wheel_mount.WheelMountBlockEntity");
        Class<?> componentClass = Class.forName(OFFROAD + "index.OffroadDataComponents");
        Object field = componentClass.getField("TIRE").get(null);
        helper.assertTrue(field instanceof DataComponentType<?>, "unexpected Offroad tire component");
        var component = (DataComponentType<?>) field;
        var tireItem = BuiltInRegistries.ITEM.get(TIRE);
        helper.assertTrue(TIRE.equals(BuiltInRegistries.ITEM.getKey(tireItem)), "offroad:tire missing");
        var mount = BuiltInRegistries.BLOCK.get(MOUNT);
        var engine = BuiltInRegistries.BLOCK.get(ENGINE);
        helper.assertTrue(MOUNT.equals(BuiltInRegistries.BLOCK.getKey(mount))
                && ENGINE.equals(BuiltInRegistries.BLOCK.getKey(engine)), "Core rig blocks missing");
        List<BlockPos> blocks = new ArrayList<>();
        List<ItemStack> originals = new ArrayList<>();
        for (int[] wheel : WHEELS) {
            BlockPos rel = first.offset(wheel[0], 0, wheel[1]);
            helper.assertBlockPresent(Blocks.AIR, rel);
            helper.setBlock(rel, mount.defaultBlockState()
                    .setValue(BlockStateProperties.HORIZONTAL_FACING, facing(wheel)));
            BlockEntity entity = exactMount(helper, wheelClass, helper.getBlockEntity(rel));
            var inventory = wheelClass.getMethod("getInventory").invoke(entity);
            var slot = inventory.getClass().getField("slot").get(inventory);
            ItemStack tire = new ItemStack(tireItem);
            helper.assertTrue(tire.has(component), "stock tire lacks the recognized component");
            slot.getClass().getMethod("setStack", ItemStack.class).invoke(slot, tire.copy());
            wheelClass.getMethod("onStackChanged").invoke(entity);
            entity.setChanged();
            var installed = (ItemStack) wheelClass.getMethod("getHeldItem").invoke(entity);
            helper.assertTrue(ItemStack.matches(tire, installed), "original tire was not installed exactly");
            originals.add(installed.copy());
            blocks.add(helper.absolutePos(rel));
        }
        for (int z = 0; z < 3; z++) {
            BlockPos rel = first.offset(1, 0, z);
            helper.assertBlockPresent(Blocks.AIR, rel);
            helper.setBlock(rel, z == 2 ? engine.defaultBlockState()
                    .setValue(BlockStateProperties.HORIZONTAL_FACING, Direction.EAST)
                    .setValue(BlockStateProperties.LIT, false) : Blocks.OAK_PLANKS.defaultBlockState());
            blocks.add(helper.absolutePos(rel));
        }

        Class<?> box = Class.forName(SABLE + "companion.math.BoundingBox3i");
        Class<?> bounds = Class.forName(SABLE + "companion.math.BoundingBox3ic");
        Object area = box.getConstructor(int.class, int.class, int.class, int.class, int.class, int.class)
                .newInstance(anchor.getX(), anchor.getY(), anchor.getZ(),
                        anchor.getX() + 2, anchor.getY(), anchor.getZ() + 2);
        Class<?> assembly = Class.forName(SABLE + "api.SubLevelAssemblyHelper");
        Object rig = assembly.getMethod("assembleBlocks", ServerLevel.class, BlockPos.class, Iterable.class, bounds)
                .invoke(null, level, anchor, blocks, area);
        helper.assertTrue(rig != null && rig.getClass().getName().equals(SABLE + "sublevel.ServerSubLevel"),
                "assembly did not return a ServerSubLevel");
        Class<?> type = rig.getClass();
        UUID uuid = (UUID) type.getMethod("getUniqueId").invoke(rig);
        helper.assertTrue(uuid != null && type.getMethod("getLevel").invoke(rig) == level,
                "invalid rig identity or dimension");
        Object plot = type.getMethod("getPlot").invoke(rig);
        BlockPos mapped = (BlockPos) plot.getClass().getMethod("getCenterBlock").invoke(plot);
        helper.assertTrue(!mapped.equals(anchor), "assembly did not remap anchor");
        helper.runAtTickTime(OBSERVATION_TICK, () -> {
            try {
                helper.assertTrue(uuid.equals(type.getMethod("getUniqueId").invoke(rig))
                        && !(boolean) type.getMethod("isRemoved").invoke(rig), "rig replaced or removed");
                helper.assertTrue(mapped.equals(plot.getClass().getMethod("getCenterBlock").invoke(
                        type.getMethod("getPlot").invoke(rig))), "rig plot changed");
                var mappedEngine = level.getBlockState(mapped.offset(1, 0, 2));
                helper.assertTrue(mappedEngine.is(engine)
                        && mappedEngine.getValue(BlockStateProperties.HORIZONTAL_FACING) == Direction.EAST
                        && !mappedEngine.getValue(BlockStateProperties.LIT), "invalid unpowered mapped engine");
                for (int i = 0; i < WHEELS.length; i++) {
                    int[] wheel = WHEELS[i];
                    BlockPos at = mapped.offset(wheel[0], 0, wheel[1]);
                    var state = level.getBlockState(at);
                    helper.assertTrue(state.is(mount) && state.getValue(BlockStateProperties.HORIZONTAL_FACING)
                            == facing(wheel), "mapped mount or orientation differs: " + i);
                    BlockEntity entity = exactMount(helper, wheelClass, level.getBlockEntity(at));
                    var observed = (ItemStack) wheelClass.getMethod("getHeldItem").invoke(entity);
                    helper.assertTrue(observed.has(component) && ItemStack.matches(originals.get(i), observed),
                            "mounted tire differs at relocated slot " + i);
                }
                System.out.printf("TLC_TIRE_RETENTION tick=%d uuid=%s original_tires=4%n", OBSERVATION_TICK, uuid);
                helper.succeed();
            } catch (ReflectiveOperationException e) {
                throw new IllegalStateException("Pinned Core public API failed", e);
            }
        });
    }

    private static Direction facing(int[] wheel) {
        return wheel[0] == 0 ? Direction.WEST : Direction.EAST;
    }

    private static BlockEntity exactMount(GameTestHelper helper, Class<?> expected, BlockEntity entity) {
        helper.assertTrue(entity != null && entity.getClass() == expected, "expected exact Offroad mount entity");
        return entity;
    }
}
