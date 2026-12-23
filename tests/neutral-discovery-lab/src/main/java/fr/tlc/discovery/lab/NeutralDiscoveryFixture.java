package fr.tlc.discovery.lab;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;

/** Neutral synthetic fixture, no canonical dimensions/locations/content.
 * Only a separate trusted host may call install on a fresh isolated flat copy. */
public final class NeutralDiscoveryFixture {
    private NeutralDiscoveryFixture(){}
    public static final int Y=-60;
    private static BlockPos p(int x,int z){return new BlockPos(x,Y,z);}
    public static NeutralDiscoveryLab.Cells cells(){return new NeutralDiscoveryLab.Cells(
        p(-4,-2),p(-2,-2),p(0,-2),p(2,-2),p(-8,8),p(8,8),p(4,-2),p(6,-2));}
    public static BlockPos spawn(){return p(0,-5);}
    private static Map<BlockPos,BlockState> expected(){
        var c=cells();return Map.of(c.join(),Blocks.EMERALD_BLOCK.defaultBlockState(),c.propose(),Blocks.LAPIS_BLOCK.defaultBlockState(),
          c.agree(),Blocks.DIAMOND_BLOCK.defaultBlockState(),c.leave(),Blocks.REDSTONE_BLOCK.defaultBlockState(),
          c.a(),Blocks.IRON_BLOCK.defaultBlockState(),c.b(),Blocks.GOLD_BLOCK.defaultBlockState(),
          c.publicConfirm(),Blocks.COPPER_BLOCK.defaultBlockState(),c.publicRead(),Blocks.BOOKSHELF.defaultBlockState());
    }
    private static void need(boolean v){if(!v)throw new IllegalStateException("neutral fixture refused");}
    public static void verify(ServerLevel l){
        need(l.getServer().isSameThread());
        for(int x=-10;x<=10;x++)for(int z=-7;z<=10;z++){
            BlockPos foot=p(x,z);var chunk=l.getChunkSource().getChunkNow(x>>4,z>>4);
            need(chunk!=null&&chunk.getBlockState(foot.below())==Blocks.GRASS_BLOCK.defaultBlockState());
            for(int y=0;y<3;y++){
                BlockPos q=foot.above(y);need(chunk.getBlockState(q)==expected().getOrDefault(q,Blocks.AIR.defaultBlockState()));
                need(chunk.getBlockEntity(q)==null);
            }
        }
    }
    public static void preflight(ServerLevel l){
        need(l.getServer().isSameThread()&&l.getServer().getPlayerList().getPlayers().isEmpty()&&l.players().isEmpty());
        // FULL proof before any mutation; do not generate or force-load chunks.
        for(int x=-10;x<=10;x++)for(int z=-7;z<=10;z++){
            BlockPos foot=p(x,z);var chunk=l.getChunkSource().getChunkNow(x>>4,z>>4);
            need(chunk!=null&&chunk.getBlockState(foot.below())==Blocks.GRASS_BLOCK.defaultBlockState());
            for(int y=0;y<3;y++){
                BlockPos q=foot.above(y);need(chunk.getBlockState(q).isAir()&&chunk.getBlockEntity(q)==null);
            }
        }
        var box=new net.minecraft.world.phys.AABB(-10,Y,-7,11,Y+3,11);
        need(l.getEntitiesOfClass(net.minecraft.world.entity.Entity.class,box).isEmpty());
    }
    public static void install(ServerLevel l){
        preflight(l);
        for(var e:expected().entrySet())need(l.setBlock(e.getKey(),e.getValue(),Block.UPDATE_ALL));
        verify(l);
        l.setDefaultSpawnPos(spawn(),0);
        need(l.getSharedSpawnPos().equals(spawn()));
    }
}
