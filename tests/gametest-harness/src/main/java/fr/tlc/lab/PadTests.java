package fr.tlc.lab;

import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.StructureBlockEntity;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;

@GameTestHolder("tlc_gametest")
@PrefixGameTestTemplate(false)
public final class PadTests {
    @GameTest(template = "placement_pad", timeoutTicks = 20)
    public static void boundedPlacement(GameTestHelper helper) {
        BlockPos pad = templateOrigin(helper);
        BlockPos target = pad.east();
        BlockPos witness = target.east();
        helper.assertBlockPresent(Blocks.STONE, pad);
        helper.assertBlockPresent(Blocks.AIR, target);
        helper.assertBlockPresent(Blocks.AIR, witness);
        helper.setBlock(target, Blocks.OAK_PLANKS);
        helper.assertBlockPresent(Blocks.OAK_PLANKS, target);
        helper.assertBlockPresent(Blocks.STONE, pad);
        helper.assertBlockPresent(Blocks.AIR, witness);
        helper.succeed();
    }

    static BlockPos templateOrigin(GameTestHelper helper) {
        // Helper coordinates are relative to the controller, not the NBT placement origin.
        helper.assertBlockPresent(Blocks.STRUCTURE_BLOCK, BlockPos.ZERO);
        if (!(helper.getBlockEntity(BlockPos.ZERO) instanceof StructureBlockEntity controller)) {
            throw new IllegalStateException("GameTest structure controller missing");
        }
        return controller.getStructurePos();
    }
}
