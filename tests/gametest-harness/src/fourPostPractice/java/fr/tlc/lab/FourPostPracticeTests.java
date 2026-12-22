package fr.tlc.lab;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.entity.BarrelBlockEntity;
import net.minecraft.world.level.block.piston.PistonBaseBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.AttachFace;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;

/** Synthetic four-post bench; no registration of actions, vehicle, quest or player. */
@GameTestHolder("tlc_gametest")
@PrefixGameTestTemplate(false)
public final class FourPostPracticeTests {
    private static final String PAD="four_post_practice_pad";
    private static final BlockPos SWITCH=p(5,1,1), LINE=p(5,1,2), GAP=p(5,1,3), PISTON=p(5,1,4);
    private static final BlockPos REST=p(5,1,5), SCREEN=p(5,1,6);
    private static final BlockPos REF_A=p(9,1,0), REF_B=p(9,1,6), WITNESS=p(9,1,4);
    private static final BlockPos RESERVE=p(0,1,8), SAMPLE=p(2,1,8), RETAINED=p(4,1,8);
    private static final List<BlockPos> A=List.of(p(1,1,4),p(1,1,3),p(1,1,2),p(1,1,1),p(1,1,0),p(2,1,0),p(3,1,0));
    private static final List<BlockPos> B=List.of(p(1,1,4),p(1,1,5),p(1,1,6),p(2,1,6),p(3,1,6));
    private enum Route { A, B }
    private record Fixture(ServerLevel level,BlockPos origin,BarrelBlockEntity supply,
                           BarrelBlockEntity sample,BarrelBlockEntity kept) {
        BlockPos at(BlockPos r){return origin.offset(r.getX(),r.getY(),r.getZ());}
        BlockState state(BlockPos r){return level.getBlockState(at(r));}
        boolean exact(BlockPos r,Block b){return state(r)==b.defaultBlockState();}
        void set(BlockPos r,BlockState next){
            must(level.setBlock(at(r),next,Block.UPDATE_ALL),"vanilla write refused");
        }
    }
    private static BlockPos p(int x,int y,int z){return new BlockPos(x,y,z);}
    private static void must(boolean yes,String why){if(!yes)throw new AssertionError(why);}
    private static boolean same(ItemStack a,ItemStack b){return a.isEmpty()?b.isEmpty():!b.isEmpty()
        &&a.getCount()==b.getCount()&&ItemStack.isSameItemSameComponents(a,b);}
    private static BarrelBlockEntity barrel(ServerLevel level,BlockPos at){
        if(level.getBlockEntity(at) instanceof BarrelBlockEntity b&&b.getLootTable()==null&&b.getContainerSize()==27)return b;
        throw new AssertionError("template barrel absent");
    }
    private static Fixture baseline(GameTestHelper h,boolean provision){
        var level=h.getLevel();must(level.getServer().isSameThread(),"server thread");
        var rel=PadTests.templateOrigin(h);var o=h.absolutePos(rel);
        must(h.absolutePos(rel.east()).equals(o.east())&&h.absolutePos(rel.south()).equals(o.south()),"rotation NONE");
        for(int z=0;z<9;z++)for(int x=0;x<11;x++){
            must(level.hasChunkAt(o.offset(x,0,z)),"unloaded template");
            for(int y=0;y<4;y++){
                var r=p(x,y,z);
                Block expected=y==0?Blocks.STONE:r.equals(SWITCH)?Blocks.LEVER:r.equals(PISTON)?Blocks.STICKY_PISTON:
                    r.equals(REST)?Blocks.STONE:r.equals(REF_A)?Blocks.WHITE_WOOL:r.equals(REF_B)?Blocks.BLACK_WOOL:
                    r.equals(WITNESS)?Blocks.BRICKS:r.equals(RESERVE)||r.equals(SAMPLE)||r.equals(RETAINED)?Blocks.BARREL:Blocks.AIR;
                must(level.getBlockState(o.offset(x,y,z)).is(expected),"unexpected initial template block");
            }
        }
        var f=new Fixture(level,o,barrel(level,o.offset(0,1,8)),barrel(level,o.offset(2,1,8)),barrel(level,o.offset(4,1,8)));
        must(f.supply()!=f.sample()&&f.supply()!=f.kept()&&f.sample()!=f.kept(),"dedicated distinct barrels");
        must(f.state(SWITCH).getValue(LeverBlock.FACE)==AttachFace.FLOOR&&f.state(SWITCH).getValue(LeverBlock.FACING)==Direction.NORTH&&!f.state(SWITCH).getValue(LeverBlock.POWERED)
            &&f.state(PISTON).getValue(PistonBaseBlock.FACING)==Direction.SOUTH&&!f.state(PISTON).getValue(PistonBaseBlock.EXTENDED),"template orientation/power");
        for(var b:List.of(f.supply(),f.sample(),f.kept()))for(int i=0;i<b.getContainerSize();i++)
            must(b.getItem(i).isEmpty(),"unexpected initial inventory");
        if(provision)f.supply().setItem(0,new ItemStack(Items.REDSTONE));
        f.sample().setItem(0,new ItemStack(Items.PAPER));
        f.kept().setItem(1,new ItemStack(Items.DIRT));
        f.set(LINE,Blocks.REDSTONE_WIRE.defaultBlockState());
        return f;
    }
    private static void pilot(Fixture f,boolean on){
        var s=f.state(SWITCH);must(s.is(Blocks.LEVER)&&s.getValue(LeverBlock.POWERED)!=on,"pilot precondition");
        // Programmatic lever state, with normal neighbor updates; no simulated player.
        f.set(SWITCH,s.setValue(LeverBlock.POWERED,on));
        // LeverBlock.pull normally notifies both the lever and its attachment support.
        f.level().updateNeighborsAt(f.at(SWITCH),Blocks.LEVER);
        f.level().updateNeighborsAt(f.at(SWITCH.below()),Blocks.LEVER);
    }
    private static boolean systems(Fixture f){
        if(!f.exact(GAP,Blocks.AIR)||!same(f.supply().getItem(0),new ItemStack(Items.REDSTONE)))return false;
        f.set(GAP,Blocks.REDSTONE_WIRE.defaultBlockState());
        must(f.state(GAP).is(Blocks.REDSTONE_WIRE)&&same(f.supply().getItem(0),new ItemStack(Items.REDSTONE)),"wire or exact stock changed");
        f.supply().setItem(0,ItemStack.EMPTY);f.supply().setChanged();
        return true;
    }
    private static AABB body(BlockPos feet){
        return new AABB(feet.getX()+.2,feet.getY(),feet.getZ()+.2,feet.getX()+.8,feet.getY()+1.8,feet.getZ()+.8);
    }
    private static boolean clear(Fixture f,List<BlockPos> path){
        BlockPos prev=null;
        for(var r:path){
            var n=f.at(r);
            if(!f.exact(r.below(),Blocks.STONE)||!f.level().noCollision(body(n)))return false;
            if(prev!=null&&(Math.abs(prev.getX()-n.getX())+Math.abs(prev.getZ()-n.getZ())!=1
                ||prev.getY()!=n.getY()||!f.level().noCollision(body(prev).minmax(body(n)))))return false;
            prev=n;
        }
        return true;
    }
    private static boolean navigable(Fixture f,Route route){
        var forward=route==Route.A?A:B;var back=new ArrayList<>(forward);Collections.reverse(back);
        return clear(f,forward)&&clear(f,back);
    }
    private static BlockPos firstHit(Fixture f, Route route){
        var path=route==Route.A?A:B;var from=f.at(path.getLast());var to=f.at(route==Route.A?REF_A:REF_B);
        var hit=f.level().clip(new ClipContext(new Vec3(from.getX()+.5,from.getY()+.55,from.getZ()+.5),
            new Vec3(to.getX()+.5,to.getY()+.55,to.getZ()+.5),ClipContext.Block.COLLIDER,ClipContext.Fluid.NONE,CollisionContext.empty()));
        return hit.getType()==HitResult.Type.BLOCK?hit.getBlockPos():null;
    }
    private static boolean validReading(Fixture f,Route route){
        return navigable(f,route)&&f.at(route==Route.A?REF_A:REF_B).equals(firstHit(f,route));
    }
    private static boolean operations(Fixture f,Route route,boolean retain){
        // No fabricated sample on reject, occlusion, or replay.
        if(!retain||!validReading(f,route)||!same(f.sample().getItem(0),new ItemStack(Items.PAPER))
          ||!f.kept().getItem(0).isEmpty())return false;
        ItemStack paper=f.sample().getItem(0).copy();
        f.sample().setItem(0,ItemStack.EMPTY);f.kept().setItem(0,paper);
        f.sample().setChanged();f.kept().setChanged();
        must(f.sample().getItem(0).isEmpty()&&same(f.kept().getItem(0),new ItemStack(Items.PAPER)),"sample transfer state");
        return true;
    }
    private static void witness(Fixture f,boolean retained){
        must(f.exact(WITNESS,Blocks.BRICKS)&&f.exact(REF_A,Blocks.WHITE_WOOL)&&f.exact(REF_B,Blocks.BLACK_WOOL)
            &&same(f.kept().getItem(1),new ItemStack(Items.DIRT)),"independent witness");
        must(same(f.sample().getItem(0),retained?ItemStack.EMPTY:new ItemStack(Items.PAPER))
          &&same(f.kept().getItem(0),retained?new ItemStack(Items.PAPER):ItemStack.EMPTY),"sample conservation");
        for(int i=1;i<27;i++)must(f.supply().getItem(i).isEmpty()&&f.sample().getItem(i).isEmpty(),"unrelated stock changed");
        for(int i=2;i<27;i++)must(f.kept().getItem(i).isEmpty(),"unrelated retained slot changed");
    }
    @GameTest(template=PAD,timeoutTicks=80)
    public static void fourPostsChangeTheSameObservationAndSample(GameTestHelper h){
        var f=baseline(h,true);
        must(validReading(f,Route.A)&&validReading(f,Route.B),"initial reference lines");
        pilot(f,true);
        h.runAfterDelay(12,()->{
            must(f.state(LINE).getValue(RedStoneWireBlock.POWER)>0&&f.exact(GAP,Blocks.AIR)
                &&!f.state(PISTON).getValue(PistonBaseBlock.EXTENDED)&&validReading(f,Route.B),"pilot pulse without systems");
            must(systems(f),"one systems allocation");
            h.runAfterDelay(12,()->{
                must(f.supply().getItem(0).isEmpty()&&!systems(f)&&f.state(GAP).getValue(RedStoneWireBlock.POWER)>0
                    &&f.state(PISTON).getValue(PistonBaseBlock.EXTENDED)&&f.exact(SCREEN,Blocks.STONE),"genuine powered extension");
                must(f.at(SCREEN).equals(firstHit(f,Route.B))&&navigable(f,Route.B)&&validReading(f,Route.A),"local block not lost route");
                must(!operations(f,Route.B,true)&&!operations(f,Route.A,false),"blocked or rejected reading retained");witness(f,false);
                pilot(f,false);
                h.runAfterDelay(12,()->{
                    must(!f.state(PISTON).getValue(PistonBaseBlock.EXTENDED)&&f.exact(REST,Blocks.STONE)
                         &&f.exact(SCREEN,Blocks.AIR)&&f.state(LINE).getValue(RedStoneWireBlock.POWER)==0
                         &&f.state(GAP).getValue(RedStoneWireBlock.POWER)==0&&validReading(f,Route.B),"genuine sticky retraction");
                    must(operations(f,Route.B,true)&&!operations(f,Route.B,true),"explicit selection/replay");
                    witness(f,true);must(f.supply().getItem(0).isEmpty(),"allocated stock restored unexpectedly");
                    System.out.println("TLC_FOUR_POSTS COUPLED_REHEARSAL_OK");h.succeed();
                });
            });
        });
    }
    @GameTest(template=PAD,timeoutTicks=40)
    public static void fourPostsCanDeclineWithoutReserveOrReceipt(GameTestHelper h){
        var f=baseline(h,false);must(!systems(f),"empty reserve installed a link");pilot(f,true);
        h.runAfterDelay(12,()->{
            must(f.supply().getItem(0).isEmpty()&&f.exact(GAP,Blocks.AIR)&&f.exact(REST,Blocks.STONE)
                &&!f.state(PISTON).getValue(PistonBaseBlock.EXTENDED)&&validReading(f,Route.A)&&validReading(f,Route.B),
                "empty reserve mutated structure");
            must(f.state(LINE).getValue(RedStoneWireBlock.POWER)>0,"pilot pulse absent in decline case");
            must(!systems(f)&&f.exact(GAP,Blocks.AIR)&&!f.state(PISTON).getValue(PistonBaseBlock.EXTENDED)&&f.supply().getItem(0).isEmpty(),"powered empty reserve caused mutation");
            must(!operations(f,Route.A,false),"decline created receipt");witness(f,false);
            pilot(f,false);
            h.runAfterDelay(12,()->{
                must(f.state(LINE).getValue(RedStoneWireBlock.POWER)==0&&f.exact(GAP,Blocks.AIR)
                     &&!f.state(PISTON).getValue(PistonBaseBlock.EXTENDED)&&navigable(f,Route.A)&&navigable(f,Route.B),"decline return/idle");
                witness(f,false);
                System.out.println("TLC_FOUR_POSTS DECLINE_NO_SAMPLE_OK");h.succeed();
            });
        });
    }
}
