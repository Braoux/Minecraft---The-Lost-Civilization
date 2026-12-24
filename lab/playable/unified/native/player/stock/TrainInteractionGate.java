package fr.tlc.unified;

import com.simibubi.create.content.trains.entity.CarriageContraption;
import com.simibubi.create.content.trains.entity.CarriageContraptionEntity;
import com.simibubi.create.content.contraptions.actors.trainControls.ControlsServerHandler;
import fr.tlc.trainhabitable.TrainHabitablePlan;
import fr.tlc.trainhabitable.TrainHabitableSchedule;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;

/** Stock-only guard for Create 6.0.10's actual custom packets. No synthetic
 * actor, direct movement, schedule invocation, storage mutation or event proof.
 * Must be transformed and qualified in the exact native host before release. */
public final class TrainInteractionGate {
    private static final boolean TRAIN_PACKET_GATE_ACTIVE=false;
    private static UnifiedPlayerHost owner;
    private record Control(CarriageContraptionEntity entity,BlockPos pos){}
    private record Pending(Object packet,UUID actor,int target,BlockPos pos){}
    private static Pending pending;
    private static final Map<UUID,Control> controls=new HashMap<>();
    private static final Set<Integer> KEYS=Set.of(0,1,2,3,4,5);
    private static final List<TrainHabitablePlan.Point> CONTROLS=List.of(new TrainHabitablePlan.Point(2,3,-1),new TrainHabitablePlan.Point(8,3,1));
    private static final List<TrainHabitablePlan.Point> CONDUCTORS=List.of(new TrainHabitablePlan.Point(3,3,-1),new TrainHabitablePlan.Point(7,3,1));
    private static final List<TrainHabitablePlan.Point> BARRELS=List.of(TrainHabitablePlan.SCHEDULE_BARREL,TrainHabitablePlan.SUPPLY_BARREL);
    private TrainInteractionGate(){}
    static void bind(UnifiedPlayerHost host){if(owner!=null||!controls.isEmpty())throw new IllegalStateException("train gate owner");owner=Objects.requireNonNull(host);}
    private static CarriageContraptionEntity target(ServerPlayer actor,int id){
        return TRAIN_PACKET_GATE_ACTIVE&&owner!=null?owner.trainPacketTarget(actor,id):null;
    }
    private static boolean exactPoint(CarriageContraption cc,BlockPos pos,List<TrainHabitablePlan.Point> points){
        return pos!=null&&points.stream().anyMatch(q->StockReadback.localPoint(cc,q).equals(pos));
    }
    private static boolean reach(ServerPlayer p,CarriageContraptionEntity e,BlockPos pos){
        return pos!=null&&e.canInteractWithBlock(p,pos,0.0)&&p.getOffhandItem().isEmpty();
    }
    private static boolean stopped(CarriageContraptionEntity e){
        var t=e.getCarriage().train;return Math.abs(t.speed)<.0001&&Math.abs(t.targetSpeed)<.0001;
    }
    private static boolean atA(CarriageContraptionEntity e){
        var s=e.getCarriage().train.getCurrentStation();return s!=null&&TrainHabitablePlan.STATION_A.equals(s.name);
    }
    private static boolean exactSchedule(CarriageContraptionEntity e,ServerPlayer p){
        var s=e.getCarriage().train.runtime.getSchedule();
        return s!=null&&s.write(p.registryAccess()).equals(TrainHabitableSchedule.schedule().write(p.registryAccess()));
    }
    /** Outside this exact stock owner, do not change any Create installation.
     * In the owned lab unknown Create contraption packets fail closed, not a
     * blanket Adventure exception for the hub or other stock/crew vehicles. */
    public static boolean interaction(Object packet,ServerPlayer p,int entityId,BlockPos pos,Direction face,InteractionHand hand){
        if(owner==null)return true;
        pending=null;
        try{
            var e=target(p,entityId);
            if(e==null||face==null||hand!=InteractionHand.MAIN_HAND||!reach(p,e,pos)||!(e.getContraption() instanceof CarriageContraption cc))return false;
            ItemStack held=p.getMainHandItem();var t=e.getCarriage().train;
            if(exactPoint(cc,pos,CONTROLS)){
                boolean ok=held.isEmpty()&&t.runtime.getSchedule()==null&&e.getControllingPlayer().map(p.getUUID()::equals).orElse(true);
                if(ok)pending=new Pending(packet,p.getUUID(),entityId,pos.immutable());
                return ok;
            }
            if(exactPoint(cc,pos,CONDUCTORS)){
                if(e.getControllingPlayer().isPresent()||!stopped(e))return false;
                if(t.runtime.getSchedule()==null)return atA(e)&&TrainHabitableSchedule.isExact(held,p.registryAccess());
                return held.isEmpty()&&exactSchedule(e,p)&&((t.runtime.paused&&!t.runtime.completed)||(t.runtime.completed&&atA(e)));
            }
            if(exactPoint(cc,pos,BARRELS)){
                return cc.getStorage().getAllItemStorages().containsKey(pos)&&(held.isEmpty()||TrainHabitableSchedule.isExact(held,p.registryAccess())
                    ||(held.is(Items.COAL)&&held.getCount()<=3)||(held.is(Items.BREAD)&&held.getCount()<=8));
            }
            return false;
        }catch(RuntimeException refused){return false;}
    }
    public static void afterInteraction(Object packet,ServerPlayer p,int entityId,BlockPos pos){
        if(owner==null||!TRAIN_PACKET_GATE_ACTIVE)return;
        var accepted=pending;pending=null;
        if(accepted==null||accepted.packet!=packet||!accepted.actor.equals(p.getUUID())||accepted.target!=entityId||!accepted.pos.equals(pos))return;
        try{
            var e=target(p,entityId);
            if(e==null||!(e.getContraption() instanceof CarriageContraption cc)||!exactPoint(cc,pos,CONTROLS))return;
            if(e.getControllingPlayer().filter(p.getUUID()::equals).isPresent())controls.put(p.getUUID(),new Control(e,pos.immutable()));
            else clear(p.getUUID());
        }catch(RuntimeException refused){owner.trainPacketFault();}
    }
    public static boolean input(ServerPlayer p,int entityId,BlockPos pos,List<Integer> keys,boolean press,boolean stop){
        if(owner==null)return true;
        try{
            var e=target(p,entityId);var c=controls.get(p.getUUID());
            if(e==null||c==null||c.entity!=e||!c.pos.equals(pos)||!(e.getContraption() instanceof CarriageContraption cc)
                ||!exactPoint(cc,pos,CONTROLS)||!reach(p,e,pos)||!p.getMainHandItem().isEmpty()
                ||e.getControllingPlayer().filter(p.getUUID()::equals).isEmpty()||e.getCarriage().train.runtime.getSchedule()!=null
                ||keys==null||keys.size()>6||keys.stream().anyMatch(k->k==null||!KEYS.contains(k))||new HashSet<>(keys).size()!=keys.size())return false;
            if(stop){
                if(press)return false;
                // Remove only this controller's received native keys before
                // letting Create execute its own legitimate stop action.
                ControlsServerHandler.receivedInputs.get(e.level()).remove(p.getUUID());
                controls.remove(p.getUUID());
            }
            return true;
        }catch(RuntimeException refused){return false;}
    }
    private static void clear(UUID id){
        var c=controls.remove(id);if(c==null)return;
        ControlsServerHandler.receivedInputs.get(c.entity.level()).remove(id);
        if(c.entity.getControllingPlayer().filter(id::equals).isPresent())c.entity.stopControlling(c.pos);
    }
    static void sweep(UnifiedPlayerHost host){
        if(owner!=host)return;
        for(var id:List.copyOf(controls.keySet())){
            var c=controls.get(id);if(c==null)continue;
            var p=c.entity.level().getPlayerByUUID(id);
            if(!(p instanceof ServerPlayer sp)||target(sp,c.entity.getId())!=c.entity
                ||!reach(sp,c.entity,c.pos)||!sp.getMainHandItem().isEmpty()
                ||c.entity.getControllingPlayer().filter(id::equals).isEmpty())clear(id);
        }
    }
    static void unbind(UnifiedPlayerHost host){
        if(owner!=host)return;
        // The owned server is stopping/refusing; a failed native cleanup is
        // not treated as successful interaction or report. Stop path still runs.
        for(var id:List.copyOf(controls.keySet()))try{clear(id);}catch(RuntimeException ignored){}
        pending=null;owner=null;
    }
}
