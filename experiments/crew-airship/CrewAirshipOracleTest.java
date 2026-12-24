import java.util.*;
public class CrewAirshipOracleTest {
 static List<CrewAirshipOracle.Frame> frames(int start,int count,double y,double dx,double rpm,boolean tracked){
  var ret=new ArrayList<CrewAirshipOracle.Frame>();for(int i=0;i<count;i++)ret.add(new CrewAirshipOracle.Frame(start+i*20,dx*i,y,0,.98,.05,rpm,rpm,100,100,455,1,0,tracked));return ret;
 }
 public static void main(String[] args){
  var fill=frames(0,3,0,0,0,true);var hover=frames(60,6,4,0,0,true);var cruise=frames(180,9,4,6,32,true);var stop=frames(360,6,4,0,0,true);
  var a=CrewAirshipOracle.evaluate(fill,hover,cruise,stop);if(!a.filled()||!a.held()||!a.cruise()||!a.stop()||!a.tracked())throw new AssertionError("positive synthetic control");
  if(CrewAirshipOracle.evaluate(fill,hover,frames(180,9,4,1,32,true),stop).cruise())throw new AssertionError("slow false positive");
  if(CrewAirshipOracle.evaluate(fill,hover,frames(180,9,4,6,32,false),stop).tracked())throw new AssertionError("tracking false positive");
  if(CrewAirshipOracle.evaluate(fill,frames(60,6,1,0,0,true),cruise,stop).held())throw new AssertionError("no lift false positive");
  try {CrewAirshipOracle.evaluate(fill,hover,cruise,List.of(stop.getFirst()));throw new AssertionError("missing samples");}catch(IllegalArgumentException expected){}
  System.out.println("TLC_CREW_AIRSHIP_SYNTHETIC_5_PASS");
 }
}
