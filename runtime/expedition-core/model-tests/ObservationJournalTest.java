import java.util.*;import fr.tlc.expedition.core.*;import static fr.tlc.expedition.core.ObservationJournalState.*;
public class ObservationJournalTest{
 static int n=0;static void check(boolean b,String m){if(!b)throw new AssertionError(m);n++;}
 public static void main(String[] args){
  var j=new ObservationJournalState();var a=UUID.randomUUID();var b=UUID.randomUUID();
  check(j.commons()==0,"empty");check(j.record(a,Observation.FIRST_A)==Change.CHANGED,"record");check(j.commons()==0,"private default");check(j.record(a,Observation.FIRST_A)==Change.UNCHANGED,"idempotent");check(j.publish(a,false)==Change.REFUSED,"confirmation");check(j.publish(a,true)==Change.CHANGED&&j.commons()==1,"publish");
  check(j.record(a,Observation.FIRST_B)==Change.CHANGED&&j.commons()==1,"snapshot no auto publish");check(j.record(b,Observation.SECOND_B)==Change.CHANGED&&j.commons()==1,"independent");check(j.publish(b,true)==Change.CHANGED&&j.commons()==9,"aggregate");
  check(j.publish(a,true)==Change.CHANGED&&j.commons()==11,"both historical states");check(j.withdraw(a)==Change.CHANGED&&j.commons()==8,"withdraw");check(j.read(a).orElseThrow().personal()==3,"private retained");check(j.forget(b)==Change.CHANGED&&j.commons()==0&&j.read(b).isEmpty(),"forget");
  var copy=new ObservationJournalState(j.snapshot());check(copy.read(a).equals(j.read(a)),"immutable roundtrip");boolean bad=false;try{new Entry(1,2);}catch(IllegalArgumentException ex){bad=true;}check(bad,"subset");bad=false;try{new Entry(16,0);}catch(IllegalArgumentException ex){bad=true;}check(bad,"mask");
  check(j.record(null,Observation.FIRST_B)==Change.REFUSED,"null ID");check(j.record(a,null)==Change.REFUSED,"null observation");var cache=new RecentObservation();Object conn=new Object(),other=new Object();check(cache.offer(a,conn,Observation.FIRST_B,1),"sample");check(cache.peek(a,conn,1201).isPresent(),"exact ttl");check(cache.peek(a,conn,1202).isEmpty(),"expired");check(cache.offer(a,conn,Observation.FIRST_B,3),"sample");check(cache.peek(a,other,4).isEmpty(),"connection scope");check(cache.offer(a,conn,Observation.FIRST_B,5),"sample");check(!cache.offer(a,conn,null,6)&&cache.peek(a,conn,6).isEmpty(),"unknown clears");
  check(cache.offer(a,conn,Observation.FIRST_B,7),"sample");check(!cache.offer(a,null,null,7)&&cache.peek(a,conn,7).isPresent(),"invalid connection cannot erase");check(!cache.offer(a,conn,null,-1)&&cache.peek(a,conn,7).isPresent(),"invalid tick cannot erase");cache.purge(8,id->null);check(cache.peek(a,conn,8).isEmpty(),"disconnect");
  var edit=new ObservationJournalState();edit.record(a,Observation.FIRST_A);edit.publish(a,true);edit.record(a,Observation.SECOND_A);edit.record(b,Observation.FIRST_B);
  check(edit.erasePrivate(a,Observation.FIRST_A)==Change.REFUSED&&edit.commons()==1,"cannot silently erase shared bit");
  check(edit.erasePrivate(a,Observation.SECOND_A)==Change.CHANGED&&edit.read(a).orElseThrow().personal()==1&&edit.commons()==1,"erase private only");
  check(edit.erasePrivate(a,Observation.SECOND_A)==Change.UNCHANGED,"erase idempotent");
  check(edit.read(b).orElseThrow().personal()==2,"other actor unchanged");
  check(edit.withdraw(a)==Change.CHANGED&&edit.erasePrivate(a,Observation.FIRST_A)==Change.CHANGED&&edit.read(a).isEmpty(),"explicit withdrawal then erase final");
  check(edit.erasePrivate(a,Observation.FIRST_A)==Change.NOT_OPEN&&edit.erasePrivate(a,null)==Change.REFUSED&&edit.erasePrivate(null,Observation.FIRST_A)==Change.REFUSED,"missing or malformed");
  var full=new ObservationJournalState();for(int i=0;i<MAX_ACTORS;i++)full.record(new UUID(0,i),Observation.FIRST_A);check(full.record(new UUID(1,0),Observation.FIRST_A)==Change.REFUSED,"capacity");check(full.record(new UUID(0,0),Observation.SECOND_B)==Change.CHANGED,"existing actor permitted");System.out.println("PASS "+n+" Java assertions");
 }
}
