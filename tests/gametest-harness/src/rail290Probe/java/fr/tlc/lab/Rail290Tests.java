package fr.tlc.lab;

import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.vehicle.Minecart;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.PoweredRailBlock;
import net.minecraft.world.level.block.RailBlock;
import net.minecraft.world.level.block.state.properties.RailShape;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;

@GameTestHolder("tlc_gametest")
@PrefixGameTestTemplate(false)
public final class Rail290Tests {
    private static final int LOW=3, HIGH=23, FIRST_SAMPLE=3, LAST_SAMPLE=200;
    private static final int IDLE_END=22, TRAVEL_END=155, STOP_SAMPLES=10;
    private static final double MAX_IDLE_SPEED_SQUARED=0.0001;

    private record Lane(BlockPos origin, int z, boolean east, UUID cart) {
        BlockPos at(int x,int y) { return origin.offset(x,y,z); }
        int start() { return east ? LOW : HIGH; }
        Vec3 berth() { return Vec3.atBottomCenterOf(at(start(),1)).add(0,0.0625,0); }
        AABB swept() { return new AABB(at(LOW-1,1)).minmax(new AABB(at(HIGH+1,2))).inflate(0.10); }
        double progress(Entity e) { return (east ? 1 : -1)*(e.getX()-berth().x); }
        boolean terminal(Entity e) { double x=e.getX()-origin.getX();return east ? x>=19 && x<=24 : x>=3 && x<=8; }
        boolean boosted(int x) { return x>=10 && x<=16; }
        boolean brake(int x) { return east ? x>=19 : x<=7; }
    }

    @GameTest(template="rail290_pad", timeoutTicks=220)
    public static void mirroredTravelThenReset(GameTestHelper h) {
        ServerLevel level=h.getLevel();
        BlockPos origin=h.absolutePos(PadTests.templateOrigin(h));
        h.assertTrue(h.getTestRotation()==net.minecraft.world.level.block.Rotation.NONE,"rotation");
        h.assertTrue(level.getServer().getPlayerList().getPlayers().isEmpty(),"test requires no players");
        // Template contains only stone floor and explicit air above. Prove owned volumes before editing.
        for(int z=0;z<11;z++)for(int x=0;x<27;x++){
            h.assertTrue(level.getBlockState(origin.offset(x,0,z)).is(Blocks.STONE),"unexpected floor");
            for(int y=1;y<=3;y++)h.assertTrue(level.isEmptyBlock(origin.offset(x,y,z)),"unexpected occupancy");
        }
        BlockPos outside=origin.offset(13,1,5);
        level.setBlockAndUpdate(outside,Blocks.GOLD_BLOCK.defaultBlockState());
        Lane a=place(h,origin,2,true), b=place(h,origin,8,false);
        h.assertTrue(!a.cart().equals(b.cart()),"cart identity reused");
        int[] stable={0,0};
        boolean[] midpoint={false,false};
        boolean[] reset={false};
        for(int j=FIRST_SAMPLE;j<=LAST_SAMPLE;j++){
            final int t=j;
            h.runAtTickTime(t,()->{
                h.assertTrue(level.getServer().getPlayerList().getPlayers().isEmpty()&&level.getBlockState(outside).is(Blocks.GOLD_BLOCK),"outside witness or player");
                Lane[] lanes={a,b};
                for(int k=0;k<2;k++){
                    Lane lane=lanes[k];
                    Minecart cart=cart(h,lane);
                    h.assertTrue(inside(lane.swept(),cart.getBoundingBox()),"cart left lane");
                    h.assertTrue(Math.abs(cart.getZ()-lane.berth().z)<0.20
                        &&Math.abs(cart.getY()-lane.berth().y)<0.45,"lateral or vertical escape");
                    if(t<=IDLE_END){
                        h.assertTrue(parked(cart,lane),"unpowered control drift");
                        if(t==IDLE_END){
                            h.assertTrue(!power(level,lane,lane.start()),"unexpected start power");
                            level.setBlockAndUpdate(lane.at(lane.start(),0),Blocks.REDSTONE_BLOCK.defaultBlockState());
                        }
                    }else if(!reset[0]){
                        h.assertTrue(power(level,lane,lane.start()),"start rail never powered");
                        h.assertTrue(!power(level,lane,lane.east()?HIGH:LOW),"terminal rail powered");
                        double d=lane.progress(cart);
                        if(d>=6 && d<=14)midpoint[k]=true;
                        stable[k]=lane.terminal(cart)&&d>=15&&cart.getDeltaMovement().lengthSqr()<=MAX_IDLE_SPEED_SQUARED
                            ? stable[k]+1 : 0;
                    }else h.assertTrue(parked(cart,lane)&&!power(level,lane,lane.start()),"reset did not persist");
                }
                if(t==TRAVEL_END){
                    h.assertTrue(midpoint[0]&&midpoint[1]&&stable[0]>=STOP_SAMPLES&&stable[1]>=STOP_SAMPLES,
                        "native travel, midpoint or stable braking not witnessed");
                    System.out.println("TLC_RAIL290_TRAVEL same_uuid=2 directions=2 idle_then_power=1 stable_stop=2");
                    Entity foreign=EntityType.ARMOR_STAND.create(level);
                    h.assertTrue(foreign!=null,"negative witness unavailable");
                    foreign.setPos(a.berth().x,a.berth().y,a.berth().z);
                    h.assertTrue(level.addFreshEntity(foreign),"negative witness not placed");
                    track(h,a);
                    Vec3 saved=cart(h,a).position();
                    h.assertTrue(!resetLane(h,a)&&cart(h,a).position().equals(saved)
                        && power(level,a,a.start())&&!foreign.isRemoved(),"foreign occupancy not respected");
                    track(h,a);
                    foreign.discard();
                    h.assertTrue(resetLane(h,a)&&resetLane(h,b),"clean reset refused");
                    reset[0]=true;
                }
                if(t==LAST_SAMPLE){
                    h.assertTrue(reset[0],"reset not performed");
                    System.out.println("TLC_RAIL290_PASS same_uuid_reset=2 foreign_refused=1 return_continuous=0 players=0");
                    h.succeed();
                }
            });
        }
    }

    private static Lane place(GameTestHelper h,BlockPos origin,int z,boolean east){
        ServerLevel l=h.getLevel();
        Minecart c=EntityType.MINECART.create(l);
        h.assertTrue(c!=null,"cart factory");
        Lane lane=new Lane(origin,z,east,c.getUUID());
        h.assertTrue(l.getEntities((Entity)null,lane.swept()).isEmpty(),"fixture lane occupied");
        for(int x=LOW;x<=HIGH;x++){
            boolean poweredRail=x==lane.start()||lane.boosted(x)||lane.brake(x);
            if(lane.boosted(x))l.setBlockAndUpdate(lane.at(x,0),Blocks.REDSTONE_BLOCK.defaultBlockState());
            l.setBlockAndUpdate(lane.at(x,1),poweredRail
                ? Blocks.POWERED_RAIL.defaultBlockState().setValue(PoweredRailBlock.SHAPE,RailShape.EAST_WEST)
                : Blocks.RAIL.defaultBlockState().setValue(RailBlock.SHAPE,RailShape.EAST_WEST));
        }
        for(int x:new int[]{LOW-1,HIGH+1})l.setBlockAndUpdate(lane.at(x,1),Blocks.STONE.defaultBlockState());
        track(h,lane);
        c.setPos(lane.berth().x,lane.berth().y,lane.berth().z);
        h.assertTrue(l.addFreshEntity(c),"cart did not spawn");
        return lane;
    }

    private static Minecart cart(GameTestHelper h,Lane lane){
        Entity e=h.getLevel().getEntity(lane.cart());
        h.assertTrue(e instanceof Minecart&&e.isAlive()&&e.getPassengers().isEmpty(),"cart absent or occupied");
        return (Minecart)e;
    }

    private static boolean inside(AABB zone,AABB body){
        return body.minX>=zone.minX&&body.minY>=zone.minY&&body.minZ>=zone.minZ
            &&body.maxX<=zone.maxX&&body.maxY<=zone.maxY&&body.maxZ<=zone.maxZ;
    }

    private static boolean parked(Minecart cart,Lane lane){
        return cart.position().distanceToSqr(lane.berth())<=0.0225
            &&cart.getDeltaMovement().lengthSqr()<=MAX_IDLE_SPEED_SQUARED;
    }
    private static boolean power(ServerLevel l,Lane lane,int x){
        var s=l.getBlockState(lane.at(x,1));
        return s.is(Blocks.POWERED_RAIL)&&s.getValue(PoweredRailBlock.POWERED);
    }

    private static void track(GameTestHelper h,Lane lane){
        ServerLevel l=h.getLevel();
        for(int x=LOW;x<=HIGH;x++){
            var rail=l.getBlockState(lane.at(x,1));
            boolean special=x==lane.start()||lane.boosted(x)||lane.brake(x);
            h.assertTrue(special ? rail.is(Blocks.POWERED_RAIL)&&rail.getValue(PoweredRailBlock.SHAPE)==RailShape.EAST_WEST
                : rail.is(Blocks.RAIL)&&rail.getValue(RailBlock.SHAPE)==RailShape.EAST_WEST,"rail shape/type changed");
            var floor=l.getBlockState(lane.at(x,0));
            h.assertTrue(lane.boosted(x) ? floor.is(Blocks.REDSTONE_BLOCK)
                : x==lane.start() ? (floor.is(Blocks.STONE)||floor.is(Blocks.REDSTONE_BLOCK)) : floor.is(Blocks.STONE),"rail support changed");
            h.assertTrue(l.isEmptyBlock(lane.at(x,2)),"rail clearance");
        }
        for(int x:new int[]{LOW-1,HIGH+1})h.assertTrue(l.getBlockState(lane.at(x,1)).is(Blocks.STONE),"buffer changed");
    }
    private static boolean resetLane(GameTestHelper h,Lane lane){
        ServerLevel l=h.getLevel();
        Minecart cart=cart(h,lane);
        if(!lane.terminal(cart)||!inside(lane.swept(),cart.getBoundingBox())
            ||cart.getDeltaMovement().lengthSqr()>MAX_IDLE_SPEED_SQUARED
            ||!l.getEntities((Entity)null,lane.swept()).stream().allMatch(e->e==cart))return false;
        track(h,lane);
        if(!l.getBlockState(lane.at(lane.start(),0)).is(Blocks.REDSTONE_BLOCK)||!power(l,lane,lane.start()))return false;
        l.setBlockAndUpdate(lane.at(lane.start(),0),Blocks.STONE.defaultBlockState());
        h.assertTrue(!power(l,lane,lane.start()),"reset did not disarm");
        cart.setPos(lane.berth().x,lane.berth().y,lane.berth().z);
        cart.setDeltaMovement(Vec3.ZERO);
        return true;
    }
}
