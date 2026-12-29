package fr.tlc.expedition.core;

import java.util.List;
import static fr.tlc.expedition.core.TrainShuttlePlan.*;

public final class TrainShuttlePlanTest {
    private static int checks;
    private static void check(boolean b){checks++;if(!b)throw new AssertionError("check "+checks);}
    private static void reject(Runnable r){boolean rejected=false;try{r.run();}catch(IllegalArgumentException|NullPointerException expected){rejected=true;}check(rejected);}
    public static void main(String[] args){
        var historic=new TrainShuttlePlan(Station.A,2,20,20,10);
        check(historic.stops().equals(List.of(new Stop(Station.A,20),new Stop(Station.B,20),new Stop(Station.A,10))));
        check(historic.terminus()==Station.A&&historic.declaredDwellSeconds()==50);
        for(var departure:Station.values())for(int legs=1;legs<=4;legs++){
            var plan=new TrainShuttlePlan(departure,legs,10,35,60);
            var stops=plan.stops();
            check(stops.size()==legs+1&&stops.getFirst().station()==departure&&stops.getFirst().dwellSeconds()==10);
            check(stops.getLast().station()==plan.terminus()&&stops.getLast().dwellSeconds()==60);
            check(plan.declaredDwellSeconds()==70+(legs-1)*35);
            for(int i=1;i<stops.size();i++){
                check(stops.get(i).station()==stops.get(i-1).station().opposite());
                if(i<legs)check(stops.get(i).dwellSeconds()==35);
            }
            check(plan.stops().equals(stops));
            try{stops.clear();throw new AssertionError("mutable stops");}catch(UnsupportedOperationException ok){check(true);}
        }
        for(int invalid:new int[]{Integer.MIN_VALUE,-1,0,5,Integer.MAX_VALUE})reject(()->new TrainShuttlePlan(Station.A,invalid,10,20,30));
        for(int invalid:new int[]{Integer.MIN_VALUE,-1,0,9,61,Integer.MAX_VALUE}){
            reject(()->new TrainShuttlePlan(Station.B,2,invalid,20,30));
            reject(()->new TrainShuttlePlan(Station.B,2,10,invalid,30));
            reject(()->new TrainShuttlePlan(Station.B,2,10,20,invalid));
            reject(()->new Stop(Station.A,invalid));
        }
        reject(()->new TrainShuttlePlan(null,2,10,20,30));reject(()->new Stop(null,20));
        var max=new TrainShuttlePlan(Station.B,4,60,60,60);
        check(max.declaredDwellSeconds()==300&&max.stops().size()==5&&max.terminus()==Station.B);
        System.out.println("TrainShuttlePlanTest "+checks+" checks");
    }
}
