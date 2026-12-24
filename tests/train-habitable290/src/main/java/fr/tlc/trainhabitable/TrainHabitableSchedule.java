package fr.tlc.trainhabitable;

import com.simibubi.create.AllDataComponents;
import com.simibubi.create.AllItems;
import com.simibubi.create.content.trains.entity.CarriageContraption;
import com.simibubi.create.content.trains.entity.Train;
import com.simibubi.create.content.trains.schedule.Schedule;
import com.simibubi.create.content.trains.schedule.ScheduleEntry;
import com.simibubi.create.content.trains.schedule.ScheduleItem;
import com.simibubi.create.content.trains.schedule.condition.ScheduledDelay;
import com.simibubi.create.content.trains.schedule.condition.TimedWaitCondition;
import com.simibubi.create.content.trains.schedule.destination.DestinationInstruction;
import net.minecraft.core.HolderLookup;
import net.minecraft.world.item.ItemStack;
import java.util.List;

/** Stock Create 6.0.10 schedule artifact. No runtime entrypoint; no actor,
 * artificial motion, seat manipulation, command, or automatic activation.
 * The player may give the supplied schedule to the onboard native conductor.
 */
public final class TrainHabitableSchedule {
    private static final boolean CLOSED_PROBE_ACTIVE=false;
    private TrainHabitableSchedule(){}
    private static ScheduleEntry entry(String exactStation,int dwellSeconds){
        if(!List.of(TrainHabitablePlan.STATION_A,TrainHabitablePlan.STATION_B).contains(exactStation)
            ||dwellSeconds<10||dwellSeconds>60)throw new IllegalArgumentException("station or dwell");
        var destination=new DestinationInstruction();
        destination.getData().putString("Text",exactStation);
        var delay=new ScheduledDelay();
        delay.getData().putInt("Value",dwellSeconds);
        delay.getData().putInt("TimeUnit",TimedWaitCondition.TimeUnit.SECONDS.ordinal());
        return new ScheduleEntry(destination,List.of(List.of(delay)));
    }
    public static Schedule schedule(){
        // Start at A: hold for boarding. Trip is finite, not a runaway loop.
        // At B dwell, return to A, finish after final dwell.
        return new Schedule(List.of(entry(TrainHabitablePlan.STATION_A,20),
            entry(TrainHabitablePlan.STATION_B,20),entry(TrainHabitablePlan.STATION_A,10)),false,0);
    }
    public static ItemStack stockItem(HolderLookup.Provider registries){
        ItemStack item=AllItems.SCHEDULE.asStack();
        item.set(AllDataComponents.TRAIN_SCHEDULE,schedule().write(registries));
        if(!isExact(item,registries))throw new IllegalStateException("schedule readback");
        return item;
    }
    public static boolean isExact(ItemStack item,HolderLookup.Provider registries){
        if(item==null||item.getCount()!=1||!AllItems.SCHEDULE.isIn(item))return false;
        Schedule decoded=ScheduleItem.getSchedule(registries,item);
        return decoded!=null&&decoded.write(registries).equals(schedule().write(registries));
    }
    public static boolean nativeReady(Train train,CarriageContraption car){
        return train!=null&&car!=null&&!train.derailed&&!train.invalid&&train.doubleEnded
            &&train.carriages.size()==1&&car.hasForwardControls()&&car.hasBackwardControls()
            &&Boolean.TRUE.equals(car.blockConductors.getFirst())&&Boolean.TRUE.equals(car.blockConductors.getSecond())
            &&train.hasForwardConductor()&&train.hasBackwardConductor()
            &&train.runtime.getSchedule()==null&&train.navigation.destination==null
            &&Math.abs(train.speed)<.0001&&Math.abs(train.targetSpeed)<.0001;
    }
    /** Optional closed-world probe only; caller must separately pin exact
     * disposable root, zero actors, station identity, graph and body. Never
     * invoked by play. Native schedule drives real Navigation, not setPos.
     */
    static void startClosedProbe(Train train,CarriageContraption car){
        if(!CLOSED_PROBE_ACTIVE||!nativeReady(train,car)
            ||train.getCurrentStation()==null
            ||!TrainHabitablePlan.STATION_A.equals(train.getCurrentStation().name))throw new IllegalStateException("closed probe");
        train.runtime.setSchedule(schedule(),true);
    }
}
