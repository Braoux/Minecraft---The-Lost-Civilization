package fr.tlc.lab;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;

/** Synthetic block-only observations, not player perception, content or motion. */
@GameTestHolder("tlc_gametest")
@PrefixGameTestTemplate(false)
public final class MaterialObservationProbeTests {
    private static final String PAD = "material_observation_probe_pad";
    private static final int FLAGS = Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE;
    private static final BlockPos MARK_A=p(8,1,1),MARK_B=p(8,1,5),WITNESS=p(7,1,3);
    private static final BlockPos SCREEN=p(5,1,5);
    private static final List<BlockPos> A=List.of(p(1,1,3),p(1,1,2),p(1,1,1),p(2,1,1),p(3,1,1));
    private static final List<BlockPos> B=List.of(p(1,1,3),p(1,1,4),p(1,1,5),p(2,1,5),p(3,1,5));
    private record Fixture(ServerLevel level,BlockPos origin) {
        BlockPos at(BlockPos rel){return origin.offset(rel.getX(),rel.getY(),rel.getZ());}
        boolean exact(BlockPos rel,Block block){return level.getBlockState(at(rel))==block.defaultBlockState();}
        void set(BlockPos rel,Block block){
            must(level.setBlock(at(rel),block.defaultBlockState(),FLAGS),"fixture mutation");
            must(exact(rel,block),"fixture result");
        }
    }
    private static BlockPos p(int x,int y,int z){return new BlockPos(x,y,z);}
    private static void must(boolean yes,String reason){if(!yes)throw new AssertionError(reason);}

    // Geometry from immutable generated template, not established by writing expected results in the test.
    private static Fixture baseline(GameTestHelper h){
        var level=h.getLevel();must(level.getServer().isSameThread(),"server thread");
        var rel=PadTests.templateOrigin(h);var at=h.absolutePos(rel);
        must(h.absolutePos(rel.east()).equals(at.east())&&h.absolutePos(rel.south()).equals(at.south()),"rotation NONE");
        var f=new Fixture(level,at);
        for(int z=0;z<7;z++)for(int x=0;x<11;x++){
            must(level.hasChunkAt(f.at(p(x,0,z))),"fixture chunk not loaded");
            for(int y=0;y<4;y++){
                var relPos=p(x,y,z);
                Block expected=y==0?Blocks.STONE:relPos.equals(MARK_A)?Blocks.WHITE_WOOL:
                    relPos.equals(MARK_B)?Blocks.BLACK_WOOL:relPos.equals(WITNESS)?Blocks.BRICKS:Blocks.AIR;
                must(f.exact(relPos,expected),"template baseline differs");
            }
        }
        return f;
    }
    private static AABB body(BlockPos feet){
        return new AABB(feet.getX()+0.2,feet.getY(),feet.getZ()+0.2,
            feet.getX()+0.8,feet.getY()+1.8,feet.getZ()+0.8);
    }
    private static boolean clear(Fixture f,List<BlockPos> path){
        BlockPos prev=null;
        for(var rel:path){
            var feet=f.at(rel);
            if(!f.exact(rel.below(),Blocks.STONE)||!f.level().noCollision(body(feet)))return false;
            if(prev!=null){
                int dx=Math.abs(feet.getX()-prev.getX()),dz=Math.abs(feet.getZ()-prev.getZ());
                if(feet.getY()!=prev.getY()||dx+dz!=1||!f.level().noCollision(body(prev).minmax(body(feet))))return false;
            }
            prev=feet;
        }
        return true;
    }
    private static boolean roundTrip(Fixture f,List<BlockPos> path){
        var back=new ArrayList<>(path);Collections.reverse(back);
        return clear(f,path)&&clear(f,back);
    }
    private static BlockHitResult line(Fixture f,List<BlockPos> access,BlockPos target){
        var eyes=f.at(access.getLast());var aim=f.at(target);
        return f.level().clip(new ClipContext(new Vec3(eyes.getX()+.5,eyes.getY()+.55,eyes.getZ()+.5),
             new Vec3(aim.getX()+.5,aim.getY()+.55,aim.getZ()+.5),
             ClipContext.Block.COLLIDER,ClipContext.Fluid.NONE,CollisionContext.empty()));
    }
    private static boolean hits(Fixture f,List<BlockPos> path,BlockPos aim,BlockPos first){
        var hit=line(f,path,aim);
        return hit.getType()==HitResult.Type.BLOCK&&hit.getBlockPos().equals(f.at(first));
    }
    private static void unaffected(Fixture f){
        must(f.exact(MARK_A,Blocks.WHITE_WOOL)&&hits(f,A,MARK_A,MARK_A)&&roundTrip(f,A),"point A changed");
        must(f.exact(WITNESS,Blocks.BRICKS)&&hits(f,List.of(A.getFirst()),WITNESS,WITNESS),"independent physical witness changed");
    }
    @GameTest(template=PAD,timeoutTicks=20)
    public static void syntheticObservationsHaveSeparateAccessAndReturn(GameTestHelper h){
        var f=baseline(h);unaffected(f);
        must(hits(f,B,MARK_B,MARK_B)&&roundTrip(f,B),"point B not initially legible");
        System.out.println("TLC_MATERIAL_OBSERVATION BASELINE_OK");h.succeed();
    }
    @GameTest(template=PAD,timeoutTicks=20)
    public static void syntheticLocalScreenDistinctFromMissingTarget(GameTestHelper h){
        var f=baseline(h);must(hits(f,B,MARK_B,MARK_B),"no initial B line");
        f.set(SCREEN,Blocks.STONE);
        must(hits(f,B,MARK_B,SCREEN)&&f.exact(MARK_B,Blocks.BLACK_WOOL),"screen is not first hit or erased target");
        must(roundTrip(f,B),"screen should not obstruct access");
        unaffected(f);
        f.set(SCREEN,Blocks.AIR);
        must(hits(f,B,MARK_B,MARK_B),"line did not recover after screen removal");
        f.set(MARK_B,Blocks.AIR);
        must(line(f,B,MARK_B).getType()==HitResult.Type.MISS&&f.exact(SCREEN,Blocks.AIR),"absent target no longer distinguishable");
        unaffected(f);must(roundTrip(f,B),"target should not change access");
        f.set(MARK_B,Blocks.BLACK_WOOL);
        must(hits(f,B,MARK_B,MARK_B),"B restoration control failed");
        System.out.println("TLC_MATERIAL_OBSERVATION SCREEN_VS_ABSENCE_OK");h.succeed();
    }
    @GameTest(template=PAD,timeoutTicks=20)
    public static void syntheticReferenceFailureIsIndependent(GameTestHelper h){
        var f=baseline(h);unaffected(f);
        must(hits(f,B,MARK_B,MARK_B)&&roundTrip(f,B),"initial B");
        f.set(WITNESS,Blocks.AIR);
        must(line(f,List.of(A.getFirst()),WITNESS).getType()==HitResult.Type.MISS,"missing witness not a native miss");
        must(hits(f,A,MARK_A,MARK_A)&&hits(f,B,MARK_B,MARK_B),"reference failure changed the other readings");
        must(roundTrip(f,A)&&roundTrip(f,B),"reference failure changed access");
        f.set(WITNESS,Blocks.BRICKS);
        unaffected(f);must(hits(f,B,MARK_B,MARK_B),"B after recovery");
        System.out.println("TLC_MATERIAL_OBSERVATION REFERENCE_CONTROL_OK");h.succeed();
    }
    @GameTest(template=PAD,timeoutTicks=20)
    public static void syntheticAccessRejectsCollisionAndMissingSupport(GameTestHelper h){
        var f=baseline(h);must(roundTrip(f,B),"B initial access");
        var feet=p(2,1,5);
        f.set(feet,Blocks.STONE);
        must(!roundTrip(f,B)&&hits(f,B,MARK_B,MARK_B),"collision did not independently invalidate access");
        unaffected(f);
        f.set(feet,Blocks.AIR);
        must(roundTrip(f,B),"collision recovery");
        f.set(feet.below(),Blocks.AIR);
        must(!roundTrip(f,B)&&hits(f,B,MARK_B,MARK_B),"absent support did not independently invalidate access");
        unaffected(f);
        f.set(feet.below(),Blocks.STONE);
        must(roundTrip(f,B),"support recovery");
        System.out.println("TLC_MATERIAL_OBSERVATION ACCESS_CONTROLS_OK");h.succeed();
    }
}
