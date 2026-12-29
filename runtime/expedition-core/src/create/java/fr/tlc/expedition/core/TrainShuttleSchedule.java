package fr.tlc.expedition.core;

import com.simibubi.create.AllDataComponents;
import com.simibubi.create.AllItems;
import com.simibubi.create.content.trains.schedule.Schedule;
import com.simibubi.create.content.trains.schedule.ScheduleEntry;
import com.simibubi.create.content.trains.schedule.ScheduleItem;
import com.simibubi.create.content.trains.schedule.condition.ScheduledDelay;
import com.simibubi.create.content.trains.schedule.condition.TimedWaitCondition;
import com.simibubi.create.content.trains.schedule.destination.DestinationInstruction;
import net.minecraft.core.HolderLookup;
import net.minecraft.world.item.ItemStack;
import java.util.ArrayList;
import java.util.List;
import java.util.Objects;
import java.util.Optional;

/** Future author-only Create stock schedule item; no train, actor, inventory,
 * command, station lookup, native registration or installation. */
final class TrainShuttleSchedule {
    private static final boolean ACTIVATION=false;
    private TrainShuttleSchedule(){}
    /** Only the two exact names in TrainHabitablePlan (204-cell historical fixture).
     * Actual uniqueness, graph, direction, current station and accessibility
     * need independently qualified owner evidence before any use. */
    private static String label(TrainShuttlePlan.Station station){
        return switch(station){case A -> "TLC - Gare A";case B -> "TLC - Gare B";};
    }
    private static Schedule schedule(TrainShuttlePlan plan){
        if(!ACTIVATION)throw new IllegalStateException("shuttle disabled");
        var entries=new ArrayList<ScheduleEntry>();
        for(var stop:plan.stops()){
            var destination=new DestinationInstruction();
            destination.getData().putString("Text",label(stop.station()));
            var delay=new ScheduledDelay();
            delay.getData().putInt("Value",stop.dwellSeconds());
            delay.getData().putInt("TimeUnit",TimedWaitCondition.TimeUnit.SECONDS.ordinal());
            entries.add(new ScheduleEntry(destination,List.of(List.of(delay))));
        }
        return new Schedule(List.copyOf(entries),false,0);
    }
    /** Returns only a fresh detached ItemStack. Never installs/applies it or
     * treats it as an authorization; once used, native operation is separate.
     * Future owner must independently pin graph, stock, caller and selection. */
    static Optional<ItemStack> prepare(TrainShuttlePlan plan,HolderLookup.Provider registry){
        if(!ACTIVATION||plan==null||registry==null)return Optional.empty();
        try{
            var expected=schedule(plan).write(registry);
            var item=AllItems.SCHEDULE.asStack();
            item.set(AllDataComponents.TRAIN_SCHEDULE,expected.copy());
            if(item.getCount()!=1||!AllItems.SCHEDULE.isIn(item))return Optional.empty();
            var decoded=ScheduleItem.getSchedule(registry,item);
            if(decoded==null||!Objects.equals(decoded.write(registry),expected))return Optional.empty();
            return Optional.of(item);
        }catch(RuntimeException|LinkageError refused){return Optional.empty();}
    }
}
