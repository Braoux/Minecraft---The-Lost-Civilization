package fr.tlc.lab;

import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.world.level.block.Blocks;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;

@GameTestHolder("tlc_gametest")
@PrefixGameTestTemplate(false)
public final class PadTests {
    @GameTest(template = "placement_pad", timeoutTicks = 20)
    public static void boundedPlacement(GameTestHelper helper) {
        BlockPos pad = new BlockPos(0, 0, 0);
        BlockPos target = new BlockPos(1, 0, 0);
        BlockPos witness = new BlockPos(2, 0, 0);
        helper.assertBlockPresent(Blocks.STONE, pad);
        helper.assertBlockPresent(Blocks.AIR, target);
        helper.assertBlockPresent(Blocks.AIR, witness);
        helper.setBlock(target, Blocks.OAK_PLANKS);
        helper.assertBlockPresent(Blocks.OAK_PLANKS, target);
        helper.assertBlockPresent(Blocks.STONE, pad);
        helper.assertBlockPresent(Blocks.AIR, witness);
        helper.succeed();
    }
}
