package fr.tlc.lab;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.fml.ModList;

import java.util.List;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;

@GameTestHolder("tlc_gametest")
@PrefixGameTestTemplate(false)
public final class EngineFuelProbeTests {
    private static final ResourceLocation ENGINE_ID =
            ResourceLocation.fromNamespaceAndPath("simulated", "white_portable_engine");
    private static final int OBSERVATION_TICK = 20;
    private static final List<String> EXPECTED_CORE = List.of(
            "create", "sable", "aeronautics_bundled", "flywheel", "ponder",
            "sablecompanion", "veil", "aeronautics", "offroad", "simulated");

    @GameTest(template = "placement_pad", timeoutTicks = 40)
    public static void portableEngineAcceptsCoalAndLights(GameTestHelper helper) {
        assertCoreDiscovery(helper);
        BlockPos enginePos = PadTests.templateOrigin(helper).east();
        BlockState initial = placeEngine(helper, enginePos);
        var handler = helper.getLevel().getCapability(
                Capabilities.ItemHandler.BLOCK, helper.absolutePos(enginePos), null);
        helper.assertTrue(handler != null, "portable engine item capability absent");
        helper.assertTrue(handler.getSlots() > 0 && handler.getStackInSlot(0).isEmpty(),
                "fuel slot 0 absent or not empty");
        ItemStack remainder = handler.insertItem(0, new ItemStack(Items.COAL), false);
        helper.assertTrue(remainder.isEmpty(), "portable engine rejected coal in slot 0");
        assertLitAtObservation(helper, enginePos, initial, true);
    }

    @GameTest(template = "placement_pad", timeoutTicks = 40)
    public static void portableEngineWithoutCoalStaysOff(GameTestHelper helper) {
        BlockPos enginePos = PadTests.templateOrigin(helper).east();
        BlockState initial = placeEngine(helper, enginePos);
        var handler = helper.getLevel().getCapability(
                Capabilities.ItemHandler.BLOCK, helper.absolutePos(enginePos), null);
        helper.assertTrue(handler != null, "control engine item capability absent");
        helper.assertTrue(handler.getSlots() > 0 && handler.getStackInSlot(0).isEmpty(),
                "control engine has no empty fuel slot 0");
        assertLitAtObservation(helper, enginePos, initial, false);
    }

    private static void assertCoreDiscovery(GameTestHelper helper) {
        var loaded = EXPECTED_CORE.stream().filter(ModList.get()::isLoaded).toList();
        helper.assertTrue(loaded.equals(EXPECTED_CORE), "Core mods discovered: " + loaded);
        System.out.println("TLC_FUEL_CORE_IDS=" + String.join(",", loaded));
    }

    private static BlockState placeEngine(GameTestHelper helper, BlockPos enginePos) {
        helper.assertBlockPresent(Blocks.AIR, enginePos);
        var engine = BuiltInRegistries.BLOCK.get(ENGINE_ID);
        helper.assertTrue(engine != Blocks.AIR && ENGINE_ID.equals(BuiltInRegistries.BLOCK.getKey(engine)),
                "expected Simulated portable engine is not in this runtime");
        BlockState state = engine.defaultBlockState();
        helper.assertTrue(state.hasProperty(BlockStateProperties.LIT), "engine has no LIT property");
        if (state.hasProperty(BlockStateProperties.HORIZONTAL_FACING)) {
            state = state.setValue(BlockStateProperties.HORIZONTAL_FACING, Direction.EAST);
        } else {
            helper.assertTrue(state.hasProperty(BlockStateProperties.FACING), "engine has no facing property");
            state = state.setValue(BlockStateProperties.FACING, Direction.EAST);
        }
        state = state.setValue(BlockStateProperties.LIT, false);
        helper.setBlock(enginePos, state);
        helper.assertTrue(helper.getBlockState(enginePos).equals(state), "unexpected placed engine state");
        return state;
    }

    private static void assertLitAtObservation(GameTestHelper helper, BlockPos enginePos, BlockState initial, boolean expected) {
        helper.runAtTickTime(OBSERVATION_TICK, () -> {
            BlockState actual = helper.getBlockState(enginePos);
            helper.assertTrue(actual.equals(initial.setValue(BlockStateProperties.LIT, expected)),
                    expected ? "coal-fed engine not lit at observation" : "unfuelled engine unexpectedly lit or changed");
            System.out.printf("TLC_FUEL_OBSERVATION tick=%d coal=%s lit=%s%n", OBSERVATION_TICK,
                    expected, actual.getValue(BlockStateProperties.LIT));
            helper.succeed();
        });
    }
}
