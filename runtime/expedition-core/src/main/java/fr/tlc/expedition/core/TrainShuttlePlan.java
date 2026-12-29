package fr.tlc.expedition.core;

import java.util.ArrayList;
import java.util.List;
import java.util.Objects;

/** Finite itinerary for the existing two-station habitable Create fixture.
 * No train, position, runtime, route or permission is observed or inferred. */
public record TrainShuttlePlan(Station departure, int legs, int boardingSeconds,
        int turnaroundSeconds, int arrivalSeconds) {
    public enum Station { A, B;
        public Station opposite(){return this==A?B:A;}
    }
    public record Stop(Station station,int dwellSeconds) {
        public Stop { Objects.requireNonNull(station); checkDwell(dwellSeconds); }
    }
    public TrainShuttlePlan {
        Objects.requireNonNull(departure);
        if(legs<1||legs>4)throw new IllegalArgumentException("shuttle legs");
        checkDwell(boardingSeconds);checkDwell(turnaroundSeconds);checkDwell(arrivalSeconds);
    }
    private static void checkDwell(int seconds){
        if(seconds<10||seconds>60)throw new IllegalArgumentException("shuttle dwell");
    }
    /** Includes the selected boarding station, every alternating arrival and
     * the final dwell; no implicit cycle or skipped stop. */
    public List<Stop> stops(){
        var stops=new ArrayList<Stop>(legs+1);
        var station=departure;
        stops.add(new Stop(station,boardingSeconds));
        for(int i=1;i<=legs;i++){
            station=station.opposite();
            stops.add(new Stop(station,i==legs?arrivalSeconds:turnaroundSeconds));
        }
        return List.copyOf(stops);
    }
    public Station terminus(){return legs%2==0?departure:departure.opposite();}
    /** Planned stationary time only; not a trip duration/ETA or an automatic departure. */
    public int declaredDwellSeconds(){return boardingSeconds+(legs-1)*turnaroundSeconds+arrivalSeconds;}
}
