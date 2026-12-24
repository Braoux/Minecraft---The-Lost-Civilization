package fr.tlc.playlab;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.ComparatorBlockEntity;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.neoforged.neoforge.capabilities.Capabilities;
import dev.ryanhcode.sable.sublevel.ServerSubLevel;
import dev.ryanhcode.offroad.content.blocks.wheel_mount.WheelMountBlockEntity;
import dev.simulated_team.simulated.content.blocks.steering_wheel.SteeringWheelBlock;
import dev.simulated_team.simulated.content.blocks.steering_wheel.SteeringWheelBlockEntity;
import com.simibubi.create.content.redstone.link.RedstoneLinkBlockEntity;

/** Paired A/B in one freshly assembled actual #289 Sable body. Tested target
 * injection is the same finite BE field write + native hold method as exact
 * SteeringWheelPacket, but no packet, player, steering UI, engine or movement.
 * Only two comparator facings change between A and B. No forced comparator
 * update, receiver signal injection, fake physical steering or synthetic actor.
 */
final class GroundSteeringClosedProbe {
    private static final String[] STAGES={"oldp","oldn","old0","newp","newn","new0"};
    private final ServerLevel level;
    private final ServerSubLevel rig;
    private final UUID identity;
    private final BlockPos center;
    private final SteeringWheelBlockEntity wheel;
    private final int limit;
    private final float amount;
    private int stage=0,ticks=0,rows=0;
    private static void must(boolean yes){if(!yes)throw new IllegalStateException("steering guard");}
    GroundSteeringClosedProbe(ServerLevel l,Object body,BlockPos mapped){
        level=l;must(body instanceof ServerSubLevel);rig=(ServerSubLevel)body;identity=rig.getUniqueId();center=mapped;
        must(level.getBlockEntity(center.offset(1,3,0)) instanceof SteeringWheelBlockEntity);
        wheel=(SteeringWheelBlockEntity)level.getBlockEntity(center.offset(1,3,0));
        limit=wheel.angleInput.getValue();must(limit>=45&&limit<=360);amount=limit/2f;
        guard(false);
        must(wheel.targetAngleToUpdate==0f&&Math.abs(wheel.getAngle())<.99f);
    }
    private BlockPos p(int x,int y,int z){return center.offset(x,y,z);}
    private static int signal(int n){must(n>=0&&n<=15);return n;}
    private String ints(int... values){return Arrays.toString(values).replace("[","").replace("]","").replace(" ","");}
    private RedstoneLinkBlockEntity link(int x,int y,int z){
        must(level.getBlockEntity(p(x,y,z)) instanceof RedstoneLinkBlockEntity);
        return (RedstoneLinkBlockEntity)level.getBlockEntity(p(x,y,z));
    }
    private int comparator(int x){
        must(level.getBlockEntity(p(x,3,0)) instanceof ComparatorBlockEntity);
        return signal(((ComparatorBlockEntity)level.getBlockEntity(p(x,3,0))).getOutputSignal());
    }
    private int cached(int x)throws ReflectiveOperationException{
        must(level.getBlockEntity(p(x,0,-2)) instanceof WheelMountBlockEntity);
        var e=(WheelMountBlockEntity)level.getBlockEntity(p(x,0,-2));var f=WheelMountBlockEntity.class.getDeclaredField("lastServerSteeringSignal");
        must(f.getType()==int.class&&f.trySetAccessible());int value=f.getInt(e);must(value>=-15&&value<=15);return value;
    }
    private int nativeInput(int x){
        // W mount: clockwise=N and counterclockwise=S; E mount: opposite.
        int north=signal(level.getSignal(p(x,0,-3),Direction.NORTH));
        int south=signal(level.getSignal(p(x,0,-1),Direction.SOUTH));
        return x==0?north-south:south-north;
    }
    private void guard(boolean corrected){
        must(level.getServer().isSameThread()&&level.players().isEmpty()&&level.getServer().getPlayerList().getPlayers().isEmpty()
            &&!rig.isRemoved()&&identity.equals(rig.getUniqueId())&&rig.getLevel()==level&&center.equals(rig.getPlot().getCenterBlock()));
        var container=GroundWitness.container(level);
        must(container.bodies().size()==1&&container.bodies().get(0)==rig&&container.occupied().cardinality()==1);
        var b=rig.boundingBox();double[] v={b.minX(),b.minY(),b.minZ(),b.maxX(),b.maxY(),b.maxZ()};
        for(double n:v)must(Double.isFinite(n));
        for(int i=0;i<3;i++)must(v[i]<v[i+3]&&v[i+3]-v[i]<=12);
        must(v[0]>=-16&&v[3]<=16&&v[1]>=-60&&v[4]<=-49&&v[2]>=-46&&v[5]<=46);
        must(level.getBlockEntity(p(1,3,0))==wheel&&wheel.angleInput.getValue()==limit);
        for(var c:GroundPlan.CELLS){
            BlockPos at=p(c.x(),c.y(),c.z());
            must(level.getChunkSource().getChunkNow(at.getX()>>4,at.getZ()>>4)!=null&&!level.getBlockState(at).isAir());
        }
        for(int x:new int[]{0,2})for(int z:new int[]{-2,2})
            must(level.getSignal(p(x,1,z),Direction.UP)==15);
        var inv=level.getCapability(Capabilities.ItemHandler.BLOCK,p(0,0,1),null);
        must(inv!=null&&inv.getSlots()==1&&inv.getStackInSlot(0).isEmpty());
        must(level.getBlockState(p(0,3,0)).is(Blocks.COMPARATOR)&&level.getBlockState(p(2,3,0)).is(Blocks.COMPARATOR));
        must(level.getBlockState(p(0,3,0)).getValue(BlockStateProperties.HORIZONTAL_FACING)==(corrected?Direction.EAST:Direction.WEST));
        must(level.getBlockState(p(2,3,0)).getValue(BlockStateProperties.HORIZONTAL_FACING)==(corrected?Direction.WEST:Direction.EAST));
    }
    private void rotateTwo(){
        guard(false);must(Math.abs(wheel.getAngle())<.99f&&wheel.targetAngleToUpdate==0f);
        var west=level.getBlockState(p(0,3,0));var east=level.getBlockState(p(2,3,0));
        must(!west.getValue(BlockStateProperties.POWERED)&&!east.getValue(BlockStateProperties.POWERED));
        must(level.setBlock(p(0,3,0),west.setValue(BlockStateProperties.HORIZONTAL_FACING,Direction.EAST),3));
        must(level.setBlock(p(2,3,0),east.setValue(BlockStateProperties.HORIZONTAL_FACING,Direction.WEST),3));
        guard(true);
    }
    private float target(){return switch(stage%3){case 0->amount;case 1->-amount;default->0f;};}
    private void input(){
        float angle=target();must(Float.isFinite(angle)&&Math.abs(angle)<=limit);
        // Same state write and hold method used by pinned native C2S handler;
        // bypasses authentication only in this strict zero-actor fresh diagnostic.
        wheel.targetAngleToUpdate=angle;
        if(angle==0f)wheel.stopHolding();else wheel.startHolding();
    }
    private void sample()throws ReflectiveOperationException{
        must(wheel.targetAngleToUpdate==target()&&Float.isFinite(wheel.getAngle()));
        var block=(SteeringWheelBlock)level.getBlockState(p(1,3,0)).getBlock();
        // Lateral analog argument is comparator's *input-facing* direction.
        int a=signal(block.getAnalogOutputSignalFrom(level.getBlockState(p(1,3,0)),level,p(1,3,0),Direction.EAST));
        int b=signal(block.getAnalogOutputSignalFrom(level.getBlockState(p(1,3,0)),level,p(1,3,0),Direction.WEST));
        System.out.println("TLC_GROUND_STEERING_ROW stage="+STAGES[stage]+" sample="+(ticks-98)
            +" limit="+limit+" target="+Float.toHexString(target())+" angle="+Float.toHexString(wheel.getAngle())
            +" analog="+ints(a,b)+" comparator="+ints(comparator(0),comparator(2))
            +" tx="+ints(signal(link(-1,3,0).getSignal()),signal(link(3,3,0).getSignal()))
            +" rx="+ints(signal(link(0,0,-3).getReceivedSignal()),signal(link(0,0,-1).getReceivedSignal()),
                signal(link(2,0,-3).getReceivedSignal()),signal(link(2,0,-1).getReceivedSignal()))
            +" native="+ints(nativeInput(0),nativeInput(2))+" cached="+ints(cached(0),cached(2))+" brakes=15,15,15,15");
        rows++;
    }
    boolean tick()throws ReflectiveOperationException{
        must(stage<STAGES.length);
        if(stage==3&&ticks==0)rotateTwo();
        guard(stage>=3);
        if(ticks==0)input(); // one input, not periodic forced comparator notification
        ++ticks;
        if(ticks>=98&&ticks<=100)sample();
        if(ticks==100){stage++;ticks=0;}
        if(stage==STAGES.length){
            must(rows==18&&wheel.targetAngleToUpdate==0f&&Math.abs(wheel.getAngle())<.99f);
            return true;
        }
        return false;
    }
}
