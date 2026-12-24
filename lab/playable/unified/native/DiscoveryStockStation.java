package fr.tlc.unified;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;

/** Exact neutral layout from NeutralDiscoveryFixture, relocated only.
 * No interaction manager, player, spawn, quest or canonical content. */
final class DiscoveryStockStation {
    private static final int X=-1792,Y=-60,Z=1024;
    private static BlockPos p(int x,int z){return new BlockPos(X+x,Y,Z+z);}
    private static final Map<BlockPos,BlockState> EXPECTED=Map.of(
        p(-4,-2),Blocks.EMERALD_BLOCK.defaultBlockState(),p(-2,-2),Blocks.LAPIS_BLOCK.defaultBlockState(),
        p(0,-2),Blocks.DIAMOND_BLOCK.defaultBlockState(),p(2,-2),Blocks.REDSTONE_BLOCK.defaultBlockState(),
        p(-8,8),Blocks.IRON_BLOCK.defaultBlockState(),p(8,8),Blocks.GOLD_BLOCK.defaultBlockState(),
        p(4,-2),Blocks.COPPER_BLOCK.defaultBlockState(),p(6,-2),Blocks.BOOKSHELF.defaultBlockState());
    private static void must(boolean v){if(!v)throw new IllegalStateException("discovery stock refused");}
    static void sample(ServerLevel l,boolean installed){
        must(l.getServer().isSameThread()&&l.getServer().getPlayerList().getPlayers().isEmpty()&&l.players().isEmpty()&&l.getForcedChunks().isEmpty());
        for(int x=-10;x<=10;x++)for(int z=-7;z<=10;z++){
            BlockPos foot=p(x,z);var chunk=l.getChunkSource().getChunkNow(foot.getX()>>4,foot.getZ()>>4);
            must(chunk!=null&&chunk.getBlockState(foot.below()).equals(Blocks.GRASS_BLOCK.defaultBlockState()));
            for(int y=0;y<3;y++){
                BlockPos q=foot.above(y);
                must(chunk.getBlockState(q).equals(installed?EXPECTED.getOrDefault(q,Blocks.AIR.defaultBlockState()):Blocks.AIR.defaultBlockState()));
                must(chunk.getBlockEntity(q)==null);
            }
        }
        must(l.getEntitiesOfClass(Entity.class,new AABB(X-10,Y,Z-7,X+11,Y+3,Z+11)).isEmpty());
    }
    static void install(ServerLevel l){
        sample(l,false);
        for(var e:EXPECTED.entrySet())must(l.setBlock(e.getKey(),e.getValue(),Block.UPDATE_ALL));
        sample(l,true);
    }
}
