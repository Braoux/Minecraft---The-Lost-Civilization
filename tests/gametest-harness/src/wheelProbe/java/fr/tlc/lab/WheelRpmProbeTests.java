package fr.tlc.lab;

import java.lang.reflect.Method;
import java.util.Locale;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;

@GameTestHolder("tlc_gametest")
@PrefixGameTestTemplate(false)
public final class WheelRpmProbeTests {
    private static final ResourceLocation ENGINE_ID = ResourceLocation.parse("simulated:white_portable_engine");
    private static final ResourceLocation MOUNT_ID = ResourceLocation.parse("offroad:wheel_mount");
    private static final String ENGINE_CLASS = "dev.simulated_team.simulated.content.blocks.portable_engine.PortableEngineBlockEntity";
    private static final String MOUNT_CLASS = "dev.ryanhcode.offroad.content.blocks.wheel_mount.WheelMountBlockEntity";
    private static final double EPS_RPM = 0.01;
    private static final int FIRST_TICK = 40;

    @GameTest(template = "placement_pad", timeoutTicks = 70)
    public static void coalTransmitsRpmToAdjacentWheelMount(GameTestHelper helper) {
        exercise(helper, true);
    }

    @GameTest(template = "placement_pad", timeoutTicks = 70)
    public static void noCoalLeavesAdjacentWheelMountStopped(GameTestHelper helper) {
        exercise(helper, false);
    }

    private static void exercise(GameTestHelper helper, boolean coal) {
        BlockPos pad = PadTests.templateOrigin(helper);
        BlockPos engine = pad.east();
        BlockPos wheel = engine.east();
        helper.assertBlockPresent(Blocks.STONE, pad);
        helper.assertBlockPresent(Blocks.AIR, engine);
        helper.assertBlockPresent(Blocks.AIR, wheel);
        helper.assertTrue(helper.absolutePos(wheel).equals(helper.absolutePos(engine).east()),
                "expected absolute-east adjacency");

        var engineBlock = BuiltInRegistries.BLOCK.get(ENGINE_ID);
        var wheelBlock = BuiltInRegistries.BLOCK.get(MOUNT_ID);
        helper.assertTrue(engineBlock != Blocks.AIR && ENGINE_ID.equals(BuiltInRegistries.BLOCK.getKey(engineBlock)),
                "expected Simulated engine missing");
        helper.assertTrue(wheelBlock != Blocks.AIR && MOUNT_ID.equals(BuiltInRegistries.BLOCK.getKey(wheelBlock)),
                "expected Offroad wheel mount missing");
        helper.setBlock(engine, engineBlock.defaultBlockState()
                .setValue(BlockStateProperties.HORIZONTAL_FACING, Direction.EAST)
                .setValue(BlockStateProperties.LIT, false));
        helper.setBlock(wheel, wheelBlock.defaultBlockState()
                .setValue(BlockStateProperties.HORIZONTAL_FACING, Direction.EAST));
        var handler = helper.getLevel().getCapability(Capabilities.ItemHandler.BLOCK, helper.absolutePos(engine), null);
        helper.assertTrue(handler != null, "portable engine has no fuel capability");
        helper.assertTrue(handler.getSlots() > 0 && handler.getStackInSlot(0).isEmpty(), "expected empty fuel slot 0");
        if (coal) {
            helper.assertTrue(handler.insertItem(0, new ItemStack(Items.COAL), false).isEmpty(), "engine rejected coal");
        }

        helper.runAtTickTime(FIRST_TICK, () -> observe(helper, pad, engine, wheel, coal, FIRST_TICK));
        helper.runAtTickTime(FIRST_TICK + 1, () -> {
            observe(helper, pad, engine, wheel, coal, FIRST_TICK + 1);
            helper.succeed();
        });
    }

    private static void observe(GameTestHelper helper, BlockPos pad, BlockPos engine, BlockPos wheel,
                                boolean coal, int tick) {
        helper.assertBlockPresent(Blocks.STONE, pad);
        var engineState = helper.getBlockState(engine);
        var wheelState = helper.getBlockState(wheel);
        helper.assertTrue(ENGINE_ID.equals(BuiltInRegistries.BLOCK.getKey(engineState.getBlock()))
                        && engineState.getValue(BlockStateProperties.HORIZONTAL_FACING) == Direction.EAST,
                "engine must retain its east-facing output");
        helper.assertTrue(MOUNT_ID.equals(BuiltInRegistries.BLOCK.getKey(wheelState.getBlock()))
                        && wheelState.getValue(BlockStateProperties.HORIZONTAL_FACING) == Direction.EAST,
                "mount must retain its east-facing tire side and west-facing rear input");
        helper.assertTrue(engineState.getValue(BlockStateProperties.LIT) == coal, "incorrect combustion state");
        double generated = publicRpm(helper.getBlockEntity(engine), ENGINE_CLASS, "getGeneratedSpeed");
        double drive = publicRpm(helper.getBlockEntity(engine), ENGINE_CLASS, "getSpeed");
        double wheelRpm = publicRpm(helper.getBlockEntity(wheel), MOUNT_CLASS, "getSpeed");

        double expected = coal ? 32.0 : 0.0;
        helper.assertTrue(Math.abs(Math.abs(generated) - expected) <= EPS_RPM,
                "unexpected generated engine RPM: " + generated);
        helper.assertTrue(Math.abs(Math.abs(drive) - expected) <= EPS_RPM,
                "unexpected actual engine RPM: " + drive);
        helper.assertTrue(Math.abs(Math.abs(wheelRpm) - expected) <= EPS_RPM
                        && Math.abs(Math.abs(wheelRpm) - Math.abs(drive)) <= EPS_RPM,
                "wheel-mount RPM differs from input RPM: " + wheelRpm + " vs " + drive);

        System.out.printf(Locale.ROOT,
                "TLC_WHEEL_OBSERVATION tick=%d coal=%s generated_rpm=%.3f engine_rpm=%.3f mount_rpm=%.3f%n",
                tick, coal, generated, drive, wheelRpm);
    }

    private static double publicRpm(BlockEntity value, String expectedClass, String accessor) {
        if (value == null || !value.getClass().getName().equals(expectedClass)) {
            throw new IllegalStateException("Expected Core block entity " + expectedClass);
        }
        try {
            Method method = value.getClass().getMethod(accessor);
            if (method.getParameterCount() != 0 || method.getReturnType() != float.class) {
                throw new IllegalStateException("Unexpected public RPM signature: " + accessor);
            }
            double rpm = ((Number) method.invoke(value)).doubleValue();
            if (!Double.isFinite(rpm)) throw new IllegalStateException("Non-finite RPM: " + accessor);
            return rpm;
        } catch (ReflectiveOperationException ex) {
            throw new IllegalStateException("Cannot read the public Core RPM accessor " + accessor, ex);
        }
    }
}
