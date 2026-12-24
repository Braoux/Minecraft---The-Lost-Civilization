package fr.tlc.unified;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import net.minecraft.server.level.ServerLevel;

/** Two real, zero-actor readbacks. No fixture mutation, routing or player owner. */
final class StockTransitClosed {
    private StockTransitClosed(){}
    private record PointResult(String station,String role,StockTransitWitness.Check standing,StockTransitWitness.Check oversize){
        boolean safe(){return standing==StockTransitWitness.Check.OK&&oversize==StockTransitWitness.Check.BODY;}
    }
    static void prove(ServerLevel level,int sample,boolean emit){
        if(level==null||!level.getServer().isSameThread()||!level.players().isEmpty()
            ||!level.getServer().getPlayerList().getPlayers().isEmpty()||(sample!=1&&sample!=2)||emit!=(sample==2))
            throw new IllegalStateException("stock transit scope");
        List<PointResult> all=new ArrayList<>();
        for(var station:StockTransitWitness.Station.values()){
            String id=station.name().toLowerCase(Locale.ROOT);
            verify(level,station.pad,id,"pad",sample,all);
            verify(level,station.entry,id,"entry",sample,all);
            verify(level,station.exit,id,"return",sample,all);
        }
        if(all.size()!=27)throw new IllegalStateException("stock transit count");
        boolean sable=false,foreign=false;
        try{sable=StockTransitWitness.closedSableNegative(level);}catch(RuntimeException refused){}
        try{foreign=StockTransitWitness.closedForeignNegative(level);}catch(RuntimeException refused){}
        if(!all.stream().allMatch(PointResult::safe)||!sable||!foreign){
            // Report the whole bounded matrix in a failed run so an isolated
            // blocked station does not hide the status of unrelated endpoints.
            for(var p:all)System.out.printf(Locale.ROOT,"TLC_UNIFIED_CORE_STOCK_TRANSIT_OBSERVED station=%s point=%s sample=%d standing=%s oversize=%s status=%s%n",
                p.station,p.role,sample,p.standing,p.oversize,p.safe()?"SAFE":"REFUSED");
            if(!sable)System.out.printf(Locale.ROOT,"TLC_UNIFIED_CORE_STOCK_TRANSIT_NEGATIVE_REFUSED family=sable sample=%d%n",sample);
            if(!foreign)System.out.printf(Locale.ROOT,"TLC_UNIFIED_CORE_STOCK_TRANSIT_NEGATIVE_REFUSED family=foreign sample=%d%n",sample);
            throw new IllegalStateException("stock transit matrix refused");
        }
        // Only after every point and actual-native negative witness passes.
        if(emit){
            for(var p:all)System.out.printf(Locale.ROOT,"TLC_UNIFIED_CORE_STOCK_TRANSIT_POINT station=%s point=%s samples=2 body_refusals=2 dry=1%n",p.station,p.role);
            System.out.println("TLC_UNIFIED_CORE_STOCK_TRANSIT_PASS points=27 samples=2 sable_overlap_refusals=6 foreign_origin_refusals=6 players=0 routes=0");
        }
    }
    private static void verify(ServerLevel level,StockTransitWitness.Point p,String id,String role,int sample,List<PointResult> all){
        StockTransitWitness.Check good,bad;
        try{good=StockTransitWitness.closedPoint(level,p);}catch(RuntimeException refused){good=StockTransitWitness.Check.NATIVE_ERROR;}
        try{bad=StockTransitWitness.check(level,p,null,StockTransitWitness.standing(p).move(.75,0,0));}
        catch(RuntimeException refused){bad=StockTransitWitness.Check.NATIVE_ERROR;}
        all.add(new PointResult(id,role,good,bad));
    }
}
