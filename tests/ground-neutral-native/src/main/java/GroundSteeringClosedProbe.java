package fr.tlc.playlab;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.ComparatorBlockEntity;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.ChunkPos;
import net.neoforged.neoforge.capabilities.Capabilities;
import dev.ryanhcode.sable.sublevel.ServerSubLevel;
import dev.ryanhcode.offroad.content.blocks.wheel_mount.WheelMountBlockEntity;
import dev.simulated_team.simulated.content.blocks.steering_wheel.SteeringWheelBlock;
import dev.simulated_team.simulated.content.blocks.steering_wheel.SteeringWheelBlockEntity;
import com.simibubi.create.content.redstone.link.RedstoneLinkBlockEntity;

/** Independent fresh corrected B body; compare with immutable actual A
 * run 51594032757. The only fixture difference is two comparator facings
 * changed before assembly. Exact finite BE target + native hold method,
 * no packet, actor, engine power, body edits, forced signal or neighbor update.
 */
final class GroundSteeringClosedProbe {
    private static final String[] STAGES={"newp","newn","direct0","ramp0"};
    private final NeutralTrace trace;
    private float rampStart;
    private boolean rampNeeded;
    private int rampInputs;
    private final ServerLevel level;
    private final ServerSubLevel rig;
    private final UUID identity;
    private final BlockPos center;
    private final SteeringWheelBlockEntity wheel;
    private final int limit;
    private final float amount;
    private final Map<GroundPlan.Cell,BlockState> expected=new LinkedHashMap<>();
    private int stage=0,ticks=0,rows=0;
    private boolean released;
    private String gate="probe_initial";
    String gate(){return gate;}
    private static void must(boolean yes){if(!yes)throw new IllegalStateException("steering guard");}
    GroundSteeringClosedProbe(ServerLevel l,Object body,BlockPos mapped)throws ReflectiveOperationException{
        level=l;must(body instanceof ServerSubLevel);rig=(ServerSubLevel)body;identity=rig.getUniqueId();center=mapped;
        must(level.getBlockEntity(center.offset(1,3,0)) instanceof SteeringWheelBlockEntity);
        wheel=(SteeringWheelBlockEntity)level.getBlockEntity(center.offset(1,3,0));
        limit=wheel.angleInput.getValue();must(limit>=45&&limit<=360);amount=limit/2f;
        // Already verified by original GroundWitness before construction.
        // Freeze all actual original block states; only dynamic powered bits
        // and the two intentional comparator facings may vary thereafter.
        for(var c:GroundPlan.CELLS){
            BlockPos at=p(c.x(),c.y(),c.z());
            must(level.getChunkSource().getChunkNow(at.getX()>>4,at.getZ()>>4)!=null);
            must(expected.put(c,level.getBlockState(at))==null);
        }
        must(expected.size()==53);
        guard();
        must(wheel.targetAngleToUpdate==0f&&Math.abs(wheel.getAngle())<.99f);
        must(level.getBlockEntity(p(0,0,-2)) instanceof WheelMountBlockEntity&&level.getBlockEntity(p(2,0,-2)) instanceof WheelMountBlockEntity);
        trace=new NeutralTrace(level,wheel,(WheelMountBlockEntity)level.getBlockEntity(p(0,0,-2)),(WheelMountBlockEntity)level.getBlockEntity(p(2,0,-2)));
    }
    void close(){trace.close();}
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
    private void guard(){
        gate="scope";
        must(level.getServer().isSameThread()&&level.players().isEmpty()&&level.getServer().getPlayerList().getPlayers().isEmpty()
            &&!rig.isRemoved()&&identity.equals(rig.getUniqueId())&&rig.getLevel()==level&&center.equals(rig.getPlot().getCenterBlock()));
        gate="identity";var container=GroundWitness.container(level);
        must(container.bodies().size()==1&&container.bodies().get(0)==rig&&container.occupied().cardinality()==1);
        gate="body_bounds";var b=rig.boundingBox();double[] v={b.minX(),b.minY(),b.minZ(),b.maxX(),b.maxY(),b.maxZ()};
        for(double n:v)must(Double.isFinite(n));
        for(int i=0;i<3;i++)must(v[i]<v[i+3]&&v[i+3]-v[i]<=12);
        must(v[0]>=-16&&v[3]<=16&&v[1]>=-60&&v[4]<=-49&&v[2]>=-46&&v[5]<=46);
        gate="wheel_identity";must(level.getBlockEntity(p(1,3,0))==wheel&&wheel.angleInput.getValue()==limit);
        gate="exact_states";
        for(var c:GroundPlan.CELLS){
            BlockPos at=p(c.x(),c.y(),c.z());
            must(level.getChunkSource().getChunkNow(at.getX()>>4,at.getZ()>>4)!=null);
            BlockState actual=level.getBlockState(at),original=expected.get(c);
            must(original!=null&&!actual.isAir()&&actual.getBlock()==original.getBlock());
            for(var key:original.getProperties()){
                if(key.getName().equals("powered")&&(!c.channel().isEmpty()||c.role().equals("steering_comparator")))continue;
                must(Objects.equals(original.getValue(key),actual.getValue(key)));
            }
        }
        gate="brakes";for(int x:new int[]{0,2})for(int z:new int[]{-2,2})
            must(level.getSignal(p(x,1,z),Direction.UP)==15);
        gate="empty_fuel";var inv=level.getCapability(Capabilities.ItemHandler.BLOCK,p(0,0,1),null);
        must(inv!=null&&inv.getSlots()==1&&inv.getStackInSlot(0).isEmpty());
        gate="comparator_facing";must(level.getBlockState(p(0,3,0)).is(Blocks.COMPARATOR)&&level.getBlockState(p(2,3,0)).is(Blocks.COMPARATOR));
        must(level.getBlockState(p(0,3,0)).getValue(BlockStateProperties.HORIZONTAL_FACING)==Direction.EAST);
        must(level.getBlockState(p(2,3,0)).getValue(BlockStateProperties.HORIZONTAL_FACING)==Direction.WEST);
    }
    private float target(){return switch(stage){case 0->amount;case 1->-amount;default->0f;};}
    private void input(float angle){
        gate="native_input";must(Float.isFinite(angle)&&Math.abs(angle)<=limit);
        // Same state write and hold method used by pinned native C2S handler;
        // bypasses authentication only in this strict zero-actor fresh diagnostic.
        wheel.targetAngleToUpdate=angle;
        // Real recenter while still holding. Release only after observed neutral.
        wheel.startHolding();
    }
    private void sample()throws ReflectiveOperationException{
        gate="sample";must(wheel.targetAngleToUpdate==target()&&Float.isFinite(wheel.getAngle()));
        var block=(SteeringWheelBlock)level.getBlockState(p(1,3,0)).getBlock();
        // Lateral analog argument is comparator's *input-facing* direction.
        int a=signal(block.getAnalogOutputSignalFrom(level.getBlockState(p(1,3,0)),level,p(1,3,0),Direction.EAST));
        int b=signal(block.getAnalogOutputSignalFrom(level.getBlockState(p(1,3,0)),level,p(1,3,0),Direction.WEST));
        NeutralTrace.Snapshot t=trace.snapshot();
        System.out.println("TLC_GROUND_NEUTRAL_ROW stage="+STAGES[stage]+" sample="+(ticks-(stage==3?238:98))
            +" limit="+limit+" target="+Float.toHexString(target())+" angle="+Float.toHexString(wheel.getAngle())
            +" analog="+ints(a,b)+" comparator="+ints(comparator(0),comparator(2))
            +" tx="+ints(signal(link(-1,3,0).getSignal()),signal(link(3,3,0).getSignal()))
            +" rx="+ints(signal(link(0,0,-3).getReceivedSignal()),signal(link(0,0,-1).getReceivedSignal()),
                signal(link(2,0,-3).getReceivedSignal()),signal(link(2,0,-1).getReceivedSignal()))
            +" native="+ints(nativeInput(0),nativeInput(2))+" cached="+ints(cached(0),cached(2))+" brakes=15,15,15,15"
            +" held="+(wheel.held?1:0)+" target_internal="+Float.toHexString(wheel.targetAngle)
            +" network_speed="+Float.toHexString(wheel.getSpeed())+" logical_speed="+Float.toHexString(wheel.getLogicalSpeed())
            +" generated_speed="+Float.toHexString(wheel.getGeneratedSpeed())
            +" elapsed="+t.elapsed()+" tick_head="+t.tickHead()+" tick_return="+t.tickReturn()
            +" update_head="+t.updateHead()+" update_return="+t.updateReturn()+" zero_update="+t.zeroUpdate()
            +" front_calls="+ints(t.frontLeft(),t.frontRight())+" offthread_calls="+ints(t.offLeft(),t.offRight())
            +" inuse="+ints(t.minUse(),t.maxUse(),t.nowUse())
            +" natural_last="+ints(t.lastLeft(),t.lastRight())
            +" update_arg="+Float.toHexString(t.lastRequested())+" update_internal="+Float.toHexString(t.lastInternal())
            +" plot_tickable="+(level.getChunkSource().isPositionTicking(ChunkPos.asLong(p(1,3,0).getX()>>4,p(1,3,0).getZ()>>4))?1:0)
            +" ramp_inputs="+rampInputs);
        rows++;
    }
    boolean tick()throws ReflectiveOperationException{
        must(stage<STAGES.length);
        guard();
        if(ticks==0){
            trace.begin();
            if(stage<3)input(target()); // same exact B step inputs
            else{
                rampStart=wheel.getAngle();must(Float.isFinite(rampStart)&&Math.abs(rampStart)<=limit);
                rampNeeded=!released&&Math.abs(rampStart)>=.99f;
            }
        }
        // Six distinct incremental mouse-equivalent targets, no direct update/tick.
        // If actual wheel already settled, no nonzero ramp input.
        if(stage==3&&rampNeeded&&ticks%20==0&&ticks<120){
            float next=rampStart*(5-ticks/20)/6f;
            if(wheel.targetAngleToUpdate!=next){input(next);rampInputs++;}
        }
        ++ticks;
        // Never release at an intermediate target, and never force recenter.
        if(stage>=2&&!released&&ticks>=10&&wheel.targetAngleToUpdate==0f&&wheel.targetAngle==0f
            &&Math.abs(wheel.getAngle())<.99f&&wheel.getSpeed()==0f&&wheel.getLogicalSpeed()==0f&&wheel.getGeneratedSpeed()==0f){
            gate="native_neutral_release";wheel.stopHolding();released=true;
        }
        int end=stage==3?240:100;
        if(ticks>=end-2&&ticks<=end)sample();
        if(ticks==end){stage++;ticks=0;}
        if(stage==STAGES.length){
            gate="complete";must(rows==12&&wheel.targetAngleToUpdate==0f);
            // Actual physical neutral is separately reported, never fabricated.
            return true;
        }
        return false;
    }
}
