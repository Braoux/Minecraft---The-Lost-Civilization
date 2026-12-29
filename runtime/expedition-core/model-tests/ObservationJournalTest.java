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
  for(int mask=1;mask<=15;mask++)check(ObservationJournalState.privateSelection(ObservationJournalState.privateSelectionText(mask).orElseThrow()).orElseThrow()==mask,"canonical roundtrip "+mask);
  for(String invalid:List.of("","1 a 1 a","2 b 1 a","1 a  2 a","*","1 a 2 c","1 a 1 b 2 a 2 b 2 b","1 a "))
   check(ObservationJournalState.privateSelection(invalid).isEmpty(),"selection refused "+invalid);
  check(ObservationJournalState.privateSelection(null).isEmpty()&&ObservationJournalState.privateSelectionText(0).isEmpty()&&ObservationJournalState.privateSelectionText(16).isEmpty(),"invalid masks");
  for(int available=0;available<=15;available++)for(int selection=0;selection<=15;selection++){
   var page=ObservationJournalState.privateBookPage(available,selection);boolean valid=selection>0&&(available&selection)==selection;
   check(page.isPresent()==valid,"copy exact subset "+available+":"+selection);
   if(valid){var rendered=page.orElseThrow();check(rendered.length()<200&&rendered.contains("Sans chronologie ni conclusion."),"bounded no conclusion");
    String[] lines={"Poste 1 : lecture A","Poste 1 : lecture B","Poste 2 : lecture A","Poste 2 : lecture B"};
    for(int i=0;i<4;i++)check(rendered.contains(lines[i])==((selection&(1<<i))!=0),"only chosen bit");
   }
  }
  check(privateBookPage(-1,1).isEmpty()&&privateBookPage(16,1).isEmpty()&&privateBookPage(15,-1).isEmpty()&&privateBookPage(15,16).isEmpty(),"mask boundaries");
  var batch=new ObservationJournalState();batch.record(a,Observation.FIRST_A);batch.record(a,Observation.SECOND_B);batch.record(b,Observation.FIRST_B);
  var original=batch.snapshot();
  check(batch.erasePrivateSelection(a,3)==Change.REFUSED&&batch.snapshot().equals(original),"missing category refuses entire batch");
  check(batch.erasePrivateSelection(a,0)==Change.REFUSED&&batch.snapshot().equals(original),"zero mask refuses");
  check(batch.erasePrivateSelection(a,9)==Change.CHANGED&&batch.read(a).isEmpty()&&batch.read(b).orElseThrow().personal()==2,"remove exactly selected categories");
  check(batch.restorePrivateSelection(a,9)==Change.CHANGED&&batch.snapshot().equals(original),"restore same exact selection");
  check(batch.restorePrivateSelection(a,3)==Change.REFUSED&&batch.snapshot().equals(original),"overlap refuses entire restore");
  batch.publish(a,true);batch.record(a,Observation.SECOND_A);var shared=batch.snapshot();
  check(batch.erasePrivateSelection(a,5)==Change.REFUSED&&batch.snapshot().equals(shared),"shared category refuses whole edit");
  check(batch.erasePrivateSelection(a,4)==Change.CHANGED&&batch.commons()==9,"single historical behavior");
  check(batch.erasePrivateSelection(a,4)==Change.UNCHANGED,"single missing remains unchanged");
  check(batch.restorePrivateSelection(a,4)==Change.CHANGED&&batch.snapshot().equals(shared),"restore only private category");
  check(batch.erasePrivateSelection(null,5)==Change.REFUSED&&batch.restorePrivateSelection(null,5)==Change.REFUSED&&batch.snapshot().equals(shared),"invalid actor no mutation");
  var full=new ObservationJournalState();for(int i=0;i<MAX_ACTORS;i++)full.record(new UUID(0,i),Observation.FIRST_A);check(full.record(new UUID(1,0),Observation.FIRST_A)==Change.REFUSED,"capacity");check(full.restorePrivateSelection(new UUID(1,0),3)==Change.REFUSED,"batch restore capacity");check(full.record(new UUID(0,0),Observation.SECOND_B)==Change.CHANGED,"existing actor permitted");System.out.println("PASS "+n+" Java assertions");
 }
}
