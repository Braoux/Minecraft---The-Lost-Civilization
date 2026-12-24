package fr.tlc.unified;

import java.util.UUID;
import java.util.List;
import java.util.Optional;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.level.block.entity.ComparatorBlockEntity;
import dev.ryanhcode.sable.sublevel.ServerSubLevel;
import dev.simulated_team.simulated.content.blocks.steering_wheel.SteeringWheelBlock;
import dev.simulated_team.simulated.content.blocks.steering_wheel.SteeringWheelBlockEntity;
import dev.ryanhcode.offroad.content.blocks.wheel_mount.WheelMountBlockEntity;
import com.simibubi.create.content.redstone.link.RedstoneLinkBlockEntity;

/** Native read-only server observation; no synthetic steering, neighbor
 * notifications, packets, getSteeringSignal() (which calls sendData), mutations,
 * player positions or identity in output. The caller must be the scoped owner.
 * One sample is diagnostic only; compare after a steady dwell, both turns and neutral.
 */
final class GroundSteeringWitness {
    record Sample(float target,float physicalAngle,int configuredLimit,
                  List<Integer> analogWestEast,List<Integer> comparatorsWestEast,
                  List<Integer> transmitWestEast,List<Integer> receiveFrontFour,
                  List<Integer> cachedNativeFrontSignals,List<Integer> brakeSignals){}
    private GroundSteeringWitness(){}
    static Optional<Sample> read(ServerLevel l,UUID trustedStockId){
        try{
            if(l==null||trustedStockId==null||!l.getServer().isSameThread())return Optional.empty();
            ServerSubLevel rig=null;
            for(Object candidate:GroundWitness.container(l).bodies()){
                if(candidate instanceof ServerSubLevel b&&trustedStockId.equals(b.getUniqueId())){
                    if(rig!=null||b.isRemoved()||b.getLevel()!=l)return Optional.empty();
                    rig=b;
                }
            }
            if(rig==null)return Optional.empty();
            var box=rig.boundingBox();
            double[] bounds={box.minX(),box.minY(),box.minZ(),box.maxX(),box.maxY(),box.maxZ()};
            for(double n:bounds)if(!Double.isFinite(n))return Optional.empty();
            for(int i=0;i<3;i++)if(bounds[i]>=bounds[i+3])return Optional.empty();
            if(!StockPlayerAccess.contains(StockTransitWitness.Station.GROUND,new AABB(bounds[0],bounds[1],bounds[2],bounds[3],bounds[4],bounds[5])))return Optional.empty();
            BlockPos center=rig.getPlot().getCenterBlock(),wheel=center.offset(1,3,0);
            for(var c:GroundPlan.CELLS){
                BlockPos p=center.offset(c.x(),c.y(),c.z());
                if(l.getChunkSource().getChunkNow(p.getX()>>4,p.getZ()>>4)==null)return Optional.empty();
            }
            if(!(l.getBlockEntity(wheel) instanceof SteeringWheelBlockEntity be)||!(l.getBlockState(wheel).getBlock() instanceof SteeringWheelBlock block))return Optional.empty();
            float target=be.targetAngleToUpdate,angle=be.getAngle();int limit=be.angleInput.getValue();
            if(!Float.isFinite(angle)||!VehicleInputBounds.steering(target,limit))return Optional.empty();
            var a=List.of(signal(block.getAnalogOutputSignalFrom(l.getBlockState(wheel),l,wheel,Direction.WEST)),
                signal(block.getAnalogOutputSignalFrom(l.getBlockState(wheel),l,wheel,Direction.EAST)));
            var comp=List.of(comparator(l,center.offset(0,3,0)),comparator(l,center.offset(2,3,0)));
            var tx=List.of(signal(link(l,center.offset(-1,3,0)).getSignal()),signal(link(l,center.offset(3,3,0)).getSignal()));
            var rx=List.of(signal(link(l,center.offset(0,0,-3)).getReceivedSignal()),signal(link(l,center.offset(0,0,-1)).getReceivedSignal()),
                signal(link(l,center.offset(2,0,-3)).getReceivedSignal()),signal(link(l,center.offset(2,0,-1)).getReceivedSignal()));
            var cached=List.of(wheelSignal(l,center.offset(0,0,-2)),wheelSignal(l,center.offset(2,0,-2)));
            var brakes=List.of(signal(l.getSignal(center.offset(0,1,-2),Direction.UP)),signal(l.getSignal(center.offset(2,1,-2),Direction.UP)),
                signal(l.getSignal(center.offset(0,1,2),Direction.UP)),signal(l.getSignal(center.offset(2,1,2),Direction.UP)));
            return Optional.of(new Sample(target,angle,limit,a,comp,tx,rx,cached,brakes));
        }catch(ReflectiveOperationException|RuntimeException refused){return Optional.empty();}
    }
    private static int signal(int n){if(n<0||n>15)throw new IllegalStateException("signal");return n;}
    private static int comparator(ServerLevel l,BlockPos p){
        if(!(l.getBlockEntity(p) instanceof ComparatorBlockEntity e))throw new IllegalStateException("comparator");
        return signal(e.getOutputSignal());
    }
    private static RedstoneLinkBlockEntity link(ServerLevel l,BlockPos p){
        if(!(l.getBlockEntity(p) instanceof RedstoneLinkBlockEntity e))throw new IllegalStateException("link");
        return e;
    }
    private static int wheelSignal(ServerLevel l,BlockPos p)throws ReflectiveOperationException{
        if(!(l.getBlockEntity(p) instanceof WheelMountBlockEntity e))throw new IllegalStateException("mount");
        var f=WheelMountBlockEntity.class.getDeclaredField("lastServerSteeringSignal");
        if(f.getType()!=int.class||!f.trySetAccessible())throw new IllegalStateException("steering field");
        int value=f.getInt(e);if(value< -15||value>15)throw new IllegalStateException("steering signal");
        return value;
    }
}
