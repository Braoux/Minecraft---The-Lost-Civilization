package fr.tlc.trainhabitable;
import java.util.ArrayList;
import java.util.List;
public final class TrainHabitablePlanTest {
    public static void main(String[] args){
        var body=TrainHabitablePlan.body();
        if(body.size()!=204)throw new AssertionError("body");
        if(!body.equals(TrainHabitablePlan.body()))throw new AssertionError("determinism");
        long controls=body.stream().filter(c->c.block().equals("create:controls")).count();
        long conductors=body.stream().filter(c->c.block().equals("create:blaze_burner")).count();
        long seats=body.stream().filter(c->c.block().equals("create:white_seat")).count();
        if(controls!=2||conductors!=2||seats!=4)throw new AssertionError("roles");
        var bad=new ArrayList<>(body);bad.removeFirst();
        try{TrainHabitablePlan.verify(bad);throw new AssertionError("missing accepted");}catch(IllegalArgumentException expected){}
        bad=new ArrayList<>(body);bad.add(body.getFirst());
        try{TrainHabitablePlan.verify(bad);throw new AssertionError("duplicate accepted");}catch(IllegalArgumentException expected){}
        // Same count but block the boarding aisle: reject geometric obstruction.
        bad=new ArrayList<>(body);bad.removeFirst();bad.add(new TrainHabitablePlan.Cell(new TrainHabitablePlan.Point(5,3,0),"minecraft:stone",java.util.Map.of()));
        try{TrainHabitablePlan.verify(bad);throw new AssertionError("aisle blockage accepted");}catch(IllegalArgumentException expected){}
        System.out.println("TLC_HABITABLE_TRAIN_PLAN_OK body=204 aisle=9 controls=2 conductors=2 seats=4");
    }
}
