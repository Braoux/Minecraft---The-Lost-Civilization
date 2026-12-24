package fr.tlc.playlab;

import java.lang.reflect.Field;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LeverBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.capabilities.Capabilities;
import dev.ryanhcode.sable.sublevel.ServerSubLevel;
import dev.ryanhcode.offroad.content.blocks.wheel_mount.WheelMountBlockEntity;
import dev.simulated_team.simulated.content.blocks.portable_engine.PortableEngineBlockEntity;
import dev.simulated_team.simulated.content.blocks.steering_wheel.SteeringWheelBlockEntity;
import com.simibubi.create.content.kinetics.base.KineticBlockEntity;
import com.simibubi.create.content.kinetics.base.IRotate;
import com.simibubi.create.content.kinetics.simpleRelays.ICogWheel;

/** Real native powered trajectory, fresh closed actor-free stock only.
 * One coal via native item capability; ordinary Vanilla lever pull with null
 * actor is precisely LeverBlock's server use method. Steering target + hold
 * matches native handler, no packet, forced signal, impulse, wake or tick.
 * Actual pose/heading measured read-only, no absolute positions in report.
 */
final class GroundMotionProbe {
    private static final String[] STAGES={"fuel","release","straight","left","right","neutral","brake"};
    private static final int[] MAX_TICKS={40,20,40,60,60,60,40};
    private final ServerLevel level;
    private final ServerSubLevel rig;
    private final UUID identity;
    private final BlockPos center,leverPos,enginePos,wheelPos;
    private final SteeringWheelBlockEntity wheel;
    private final PortableEngineBlockEntity engine;
    private final WheelMountBlockEntity[] mounts=new WheelMountBlockEntity[4];
    private final KineticBlockEntity input,axle;
    private final Map<GroundPlan.Cell,BlockState> expected=new LinkedHashMap<>();
    private final Field cached,emptyTime,capacityField,stressField;
    private final int limit;
    private int stage=0,ticks=0,rows=0,straightGood=0,motorStable=0;
    private float stableGenerated,approvedGenerated;
    private boolean fuelInserted,releaseStarted,neutralReleased,brakeRequested;
    private String gate="probe_initial",result="completed";
    private Frame previous;
    private double stageDistance;
    private record Frame(Vec3 center,double hx,double hz){}
    String gate(){return gate;}
    String result(){return result;}
    private static void must(boolean yes){if(!yes)throw new IllegalStateException("motion guard");}
    GroundMotionProbe(ServerLevel l,Object body,BlockPos mapped)throws ReflectiveOperationException{
        level=l;must(body instanceof ServerSubLevel);rig=(ServerSubLevel)body;identity=rig.getUniqueId();center=mapped;
        leverPos=p(1,3,3);enginePos=p(0,1,1);wheelPos=p(1,3,0);
        must(level.getBlockEntity(wheelPos) instanceof SteeringWheelBlockEntity&&level.getBlockEntity(enginePos) instanceof PortableEngineBlockEntity);
        wheel=(SteeringWheelBlockEntity)level.getBlockEntity(wheelPos);engine=(PortableEngineBlockEntity)level.getBlockEntity(enginePos);
        int n=0;for(int z:new int[]{-2,2})for(int x:new int[]{0,2}){
            must(level.getBlockEntity(p(x,0,z)) instanceof WheelMountBlockEntity);
            mounts[n++]=(WheelMountBlockEntity)level.getBlockEntity(p(x,0,z));
        }
        must(level.getBlockEntity(p(1,1,1)) instanceof KineticBlockEntity&&level.getBlockEntity(p(1,0,2)) instanceof KineticBlockEntity);
        input=(KineticBlockEntity)level.getBlockEntity(p(1,1,1));axle=(KineticBlockEntity)level.getBlockEntity(p(1,0,2));
        cached=WheelMountBlockEntity.class.getDeclaredField("lastServerSteeringSignal");
        emptyTime=ServerLevel.class.getDeclaredField("emptyTime");
        must(cached.getType()==int.class&&cached.trySetAccessible()&&emptyTime.getType()==int.class&&emptyTime.trySetAccessible());
        capacityField=KineticBlockEntity.class.getDeclaredField("capacity");stressField=KineticBlockEntity.class.getDeclaredField("stress");
        must(capacityField.getType()==float.class&&stressField.getType()==float.class&&capacityField.trySetAccessible()&&stressField.trySetAccessible());
        limit=wheel.angleInput.getValue();must(limit>=45&&limit<=360);
        for(var c:GroundPlan.CELLS){
            BlockPos at=p(c.x(),c.y(),c.z());must(level.getChunkSource().getChunkNow(at.getX()>>4,at.getZ()>>4)!=null);
            must(expected.put(c,level.getBlockState(at))==null);
        }
        must(expected.size()==53);guard();
        must(brakeMask(15)==15&&wheel.targetAngleToUpdate==0f&&Math.abs(wheel.getAngle())<.99f&&engine.getCurrentBurnTime()==0);
        previous=frame();
    }
    private BlockPos p(int x,int y,int z){return center.offset(x,y,z);}
    private static boolean finite(Vec3 v){return v!=null&&Double.isFinite(v.x)&&Double.isFinite(v.y)&&Double.isFinite(v.z);}
    private static String h(double n){must(Double.isFinite(n));return Double.toHexString(n);}
    private static String ints(int... a){return Arrays.toString(a).replace("[","").replace("]","").replace(" ","");}
    private Frame frame(){
        Vec3 pos=rig.logicalPose().transformPosition(Vec3.atCenterOf(center));
        Vec3 forward=rig.logicalPose().transformNormal(new Vec3(0,0,-1));
        must(finite(pos)&&finite(forward));double len=Math.hypot(forward.x,forward.z);must(len>=.8&&len<=1.2&&Math.abs(forward.y)<=.4);
        return new Frame(pos,forward.x/len,forward.z/len);
    }
    private void guard()throws ReflectiveOperationException{
        gate="scope";
        must(level.getServer().isSameThread()&&level.players().isEmpty()&&level.getServer().getPlayerList().getPlayers().isEmpty()
            &&!rig.isRemoved()&&identity.equals(rig.getUniqueId())&&rig.getLevel()==level&&center.equals(rig.getPlot().getCenterBlock()));
        gate="track_eligibility";must(level.getForcedChunks().size()==32&&emptyTime.getInt(level)==0);
        for(int x=-2;x<=1;x++)for(int z=-4;z<=3;z++)must(level.getForcedChunks().contains(ChunkPos.asLong(x,z))
            &&level.getChunkSource().getChunkNow(x,z)!=null&&level.getChunkSource().isPositionTicking(ChunkPos.asLong(x,z)));
        gate="identity";var container=GroundWitness.container(level);
        must(container.bodies().size()==1&&container.bodies().get(0)==rig&&container.occupied().cardinality()==1);
        gate="bounds";var b=rig.boundingBox();double[] v={b.minX(),b.minY(),b.minZ(),b.maxX(),b.maxY(),b.maxZ()};
        for(double q:v)must(Double.isFinite(q));
        for(int i=0;i<3;i++)must(v[i]<v[i+3]&&v[i+3]-v[i]<=12);
        must(v[0]>=-19&&v[3]<=19&&v[1]>=-60&&v[4]<=-49&&v[2]>=-49&&v[5]<=49);
        gate="exact_states";
        int cell=0;
        for(var c:GroundPlan.CELLS){
            BlockPos at=p(c.x(),c.y(),c.z());
            stateCheck(level.getChunkSource().getChunkNow(at.getX()>>4,at.getZ()>>4)!=null,cell,c,"chunk","unloaded","loaded","absent");
            BlockState actual=level.getBlockState(at),original=expected.get(c);
            stateCheck(original!=null&&!actual.isAir()&&original.getBlock()==actual.getBlock(),cell,c,"block","identity","same","different");
            for(var key:original.getProperties()){
                if(key.getName().equals("powered")&&(!c.channel().isEmpty()||c.role().equals("steering_comparator")||c.role().equals("brake_lever")))continue;
                // Exact native engine tick sets LIT=true only after fuel is acquired;
                // at acquisition tick burn may be 1600 with generatedSpeed=0 and LIT=false.
                // Preserve facing, registry identity and all other 53-cell properties.
                if(key==BlockStateProperties.LIT&&c.role().equals("engine")&&at.equals(enginePos)){
                    boolean lit=actual.getValue(BlockStateProperties.LIT);
                    boolean valid=(!lit||(fuelInserted&&engine.getCurrentBurnTime()>0))
                        &&(engine.getGeneratedSpeed()==0f||lit);
                    stateCheck(valid,cell,c,"lit","engine_transition",valid?"valid":"fuel_or_speed",""+lit);
                    continue;
                }
                Object want=original.getValue(key),got=actual.getValue(key);
                stateCheck(Objects.equals(want,got),cell,c,key.getName(),"property",String.valueOf(want),String.valueOf(got));
            }
            cell++;
        }
        gate="native_gear_survival";
        var large=level.getBlockState(p(1,1,1));var small=level.getBlockState(p(1,0,2));
        must(ICogWheel.isLargeCog(large)&&ICogWheel.isSmallCog(small)
            &&large.getValue(BlockStateProperties.AXIS)==Direction.Axis.X&&small.getValue(BlockStateProperties.AXIS)==Direction.Axis.X
            &&large.canSurvive(level,p(1,1,1))&&small.canSurvive(level,p(1,0,2)));
        gate="native_identity";
        must(level.getBlockEntity(wheelPos)==wheel&&wheel.angleInput.getValue()==limit&&level.getBlockEntity(enginePos)==engine
            &&level.getBlockEntity(p(1,1,1))==input&&level.getBlockEntity(p(1,0,2))==axle);
        int i=0;for(int z:new int[]{-2,2})for(int x:new int[]{0,2})must(level.getBlockEntity(p(x,0,z))==mounts[i++]);
        var inv=level.getCapability(Capabilities.ItemHandler.BLOCK,enginePos,null);must(inv!=null&&inv.getSlots()==1);
        ItemStack fuel=inv.getStackInSlot(0);must(fuel.isEmpty()||(fuel.is(Items.COAL)&&fuel.getCount()==1));
        must(!engine.isCurrentFuelInfinite()&&!engine.isSuperHeated()&&engine.getCurrentBurnTime()>=0&&engine.getCurrentBurnTime()<=1600);
        must(Float.isFinite(wheel.targetAngleToUpdate)&&Float.isFinite(wheel.targetAngle)&&Float.isFinite(wheel.getAngle()));
    }
    private static String token(String s){return s!=null&&s.matches("[a-z0-9_-]{1,32}")?s:"other";}
    private static void stateCheck(boolean ok,int cell,GroundPlan.Cell c,String prop,String reason,String expected,String observed){
        if(ok)return;
        // Only one bounded fixed-cell diagnostic; never positions, full state,
        // entity identity, arbitrary strings or external logs.
        System.out.println("TLC_GROUND_SPEED_F_STATE_REFUSED cell="+cell+" role="+token(c.role())+" property="+token(prop)
            +" reason="+token(reason)+" expected="+token(expected)+" observed="+token(observed));
        throw new IllegalStateException("motion state guard");
    }
    private boolean engineLit(){
        var s=level.getBlockState(enginePos);must(s.hasProperty(BlockStateProperties.LIT));
        return s.getValue(BlockStateProperties.LIT);
    }
    private boolean nearLimit(){
        var b=rig.boundingBox();return b.minX()<-14||b.maxX()>14||b.minZ()<-44||b.maxZ()>44;
    }
    private int brakeMask(int value){
        int n=0,i=0;for(int z:new int[]{-2,2})for(int x:new int[]{0,2}){
            int s=level.getSignal(p(x,1,z),Direction.UP);must(s>=0&&s<=15);
            if(s==value)n|=1<<i;i++;
        }return n;
    }
    private boolean powered(){
        var s=level.getBlockState(leverPos);must(s.is(Blocks.LEVER));return s.getValue(BlockStateProperties.POWERED);
    }
    private void brake(boolean on){
        var s=level.getBlockState(leverPos);
        must(s.getBlock() instanceof LeverBlock&&level.getServer().isSameThread()&&level.players().isEmpty()&&level.getServer().getPlayerList().getPlayers().isEmpty());
        if(s.getValue(BlockStateProperties.POWERED)!=on)((LeverBlock)s.getBlock()).pull(s,level,leverPos,null);
        must(powered()==on);
    }
    void emergencyBrake(){
        try{
            if(level.getServer().isSameThread()&&level.players().isEmpty()&&level.getServer().getPlayerList().getPlayers().isEmpty()
                &&!rig.isRemoved()&&identity.equals(rig.getUniqueId())&&center.equals(rig.getPlot().getCenterBlock())
                &&level.getBlockEntity(wheelPos)==wheel&&level.getChunkSource().getChunkNow(leverPos.getX()>>4,leverPos.getZ()>>4)!=null)brake(true);
        }catch(RuntimeException ignored){}
    }
    private void fuel(){
        gate="native_fuel";must(!fuelInserted&&powered()&&brakeMask(15)==15&&engine.getCurrentBurnTime()==0);
        var inv=level.getCapability(Capabilities.ItemHandler.BLOCK,enginePos,null);must(inv!=null&&inv.getSlots()==1&&inv.getStackInSlot(0).isEmpty());
        var coal=new ItemStack(Items.COAL,1);must(inv.insertItem(0,coal,true).isEmpty());
        must(inv.insertItem(0,coal,false).isEmpty());fuelInserted=true;
    }
    private float networkValue(Field f){
        try{float v=f.getFloat(engine);must(Float.isFinite(v)&&v>=0f);return v;}
        catch(ReflectiveOperationException ex){throw new IllegalStateException("native stress field");}
    }
    private boolean overStressed(){
        return engine.isOverStressed()||input.isOverStressed()||axle.isOverStressed()||mounts[2].isOverStressed()||mounts[3].isOverStressed();
    }
    private boolean motor(){
        float g=engine.getGeneratedSpeed(),m=engine.getSpeed(),a=input.getSpeed(),b=axle.getSpeed();
        float cap=networkValue(capacityField),stress=networkValue(stressField);
        return engine.getCurrentBurnTime()>0&&engineLit()&&Math.abs(g)==32f
            &&(approvedGenerated==0f||g==approvedGenerated)&&g==m&&m==a&&b==-2f*a
            &&IRotate.StressImpact.isEnabled()&&!overStressed()&&stress>0f&&cap>=stress
            &&mounts[0].getSpeed()==0f&&mounts[1].getSpeed()==0f&&mounts[2].getSpeed()==b&&mounts[3].getSpeed()==b;
    }
    private float target(){return stage==3?limit/4f:stage==4?-limit/4f:0f;}
    private void steer(float t){
        gate="native_steering";must(Float.isFinite(t)&&Math.abs(t)<=limit&&motor()&&!powered());
        wheel.targetAngleToUpdate=t;wheel.startHolding();
    }
    private int nativeInput(int x){
        int n=level.getSignal(p(x,0,-3),Direction.NORTH),s=level.getSignal(p(x,0,-1),Direction.SOUTH);must(n>=0&&n<=15&&s>=0&&s<=15);
        return x==0?n-s:s-n;
    }
    private int cache(int index)throws ReflectiveOperationException{int i=cached.getInt(mounts[index]);must(i>=-15&&i<=15);return i;}
    private boolean steeringSettled()throws ReflectiveOperationException{
        float t=target();int want=stage==3?-4:stage==4?4:0;
        return wheel.targetAngleToUpdate==t&&wheel.targetAngle==t&&Math.abs(wheel.getAngle()-t)<.99f
            &&nativeInput(0)==want&&nativeInput(2)==want&&cache(0)==want&&cache(1)==want;
    }
    private void stop(String why){
        if(stage==6)return;
        result=why;stage=6;ticks=0;stageDistance=0;gate="native_brake";
        brake(true);brakeRequested=true;
    }
    private void next(){stage++;ticks=0;stageDistance=0;}
    private void row(double distance,double yaw,double forward,double lateral,boolean good)throws ReflectiveOperationException{
        int signedL=nativeInput(0),signedR=nativeInput(2),cl=cache(0),cr=cache(1);
        System.out.println("TLC_GROUND_SPEED_F_ROW stage="+STAGES[stage]+" tick="+ticks+" qualified="+(good?1:0)
            +" step="+h(distance)+" yaw="+h(yaw)+" forward="+h(forward)+" lateral="+h(lateral)
            +" speed="+h(distance*20)+" fuel="+engine.getCurrentBurnTime()+" lit="+(engineLit()?1:0)+" steady="+motorStable+" generated="+h(engine.getGeneratedSpeed())+" engine="+h(engine.getSpeed())
            +" input="+h(input.getSpeed())+" axle="+h(axle.getSpeed())+" stress_enabled="+(IRotate.StressImpact.isEnabled()?1:0)
            +" capacity="+h(networkValue(capacityField))+" stress="+h(networkValue(stressField))+" overstress="+(overStressed()?1:0)+" rpm="+h(mounts[0].getSpeed())+","+h(mounts[1].getSpeed())+","+h(mounts[2].getSpeed())+","+h(mounts[3].getSpeed())
            +" limit="+limit+" brake15="+brakeMask(15)+" brake0="+brakeMask(0)+" target="+h(wheel.targetAngleToUpdate)+" internal="+h(wheel.targetAngle)+" angle="+h(wheel.getAngle())
            +" held="+(wheel.held?1:0)+" native="+ints(signedL,signedR)+" cached="+ints(cl,cr)+" eligible=1");
        rows++;must(rows<=320);
    }
    boolean tick()throws ReflectiveOperationException{
        guard();gate="motion_frame";Frame now=frame();Vec3 d=now.center.subtract(previous.center);
        double distance=Math.hypot(d.x,d.z),yaw=Math.atan2(previous.hx*now.hz-previous.hz*now.hx,previous.hx*now.hx+previous.hz*now.hz);
        double forward=d.x*previous.hx+d.z*previous.hz,lateral=d.x*previous.hz-d.z*previous.hx;
        must(Double.isFinite(distance)&&Double.isFinite(yaw)&&Double.isFinite(forward)&&Double.isFinite(lateral)&&Math.abs(d.y)<=.35);
        previous=now;
        if(stage>0&&stage<6&&(nearLimit()||distance>.40||Math.abs(yaw)>.35)){stop("safety_brake");}
        if(stage<6&&distance>.60){emergencyBrake();throw new IllegalStateException("speed guard");}
        if(ticks==0){
            if(stage==0)fuel();
            if(stage==1){gate="native_brake_release";must(motor()&&powered()&&brakeMask(15)==15);brake(false);releaseStarted=true;}
            if(stage>=3&&stage<=5)steer(target());
            if(stage==6&&!brakeRequested){gate="native_brake";brake(true);brakeRequested=true;}
        }
        ++ticks;stageDistance+=distance;
        boolean good=false;
        if(stage>=2&&stage<=5){
            if(!motor()||powered()||brakeMask(0)!=15){row(distance,yaw,forward,lateral,false);stop("drive_lost");return false;}
            good=steeringSettled();
            if(stage==5&&good&&!neutralReleased&&wheel.getSpeed()==0f&&wheel.getLogicalSpeed()==0f&&wheel.getGeneratedSpeed()==0f){
                wheel.stopHolding();neutralReleased=true;
            }
            if(stage==5)good&=neutralReleased&&!wheel.held;
            if(stage==2&&good)straightGood++;
        }
        if(stage==6)good=powered()&&brakeMask(15)==15&&distance<=.01&&Math.abs(yaw)<=.015;
        if(stage==0){
            // Three consecutive same-sign native engine+input+axle+rear samples.
            // No speed, burn, block state or ticker forcing.
            if(motor()){
                float g=engine.getGeneratedSpeed();
                motorStable=(g==stableGenerated)?motorStable+1:1;
                stableGenerated=g;
            }else{motorStable=0;stableGenerated=0f;}
        }
        row(distance,yaw,forward,lateral,good);
        if(stage==0){
            if(motorStable>=3){approvedGenerated=stableGenerated;next();return false;}
            if(ticks>=MAX_TICKS[0]){stop("engine_not_ready");return false;}
        }else if(stage==1){
            if(brakeMask(0)==15&&ticks>=3){next();return false;}
            if(ticks>=MAX_TICKS[1]){stop("brake_release_unsettled");return false;}
        }else if(stage==2&&ticks==MAX_TICKS[2]){
            if(stageDistance<.5||straightGood<20){stop("straight_unsettled");return false;}
            next();
        }else if(stage>=3&&stage<=5&&ticks==MAX_TICKS[stage]){
            if(stage==5)stop("completed");else next();
        }else if(stage==6&&ticks==MAX_TICKS[6]){
            gate="motion_done";must(powered());return true;
        }
        return false;
    }
}
