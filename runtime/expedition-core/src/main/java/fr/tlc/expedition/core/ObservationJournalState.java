package fr.tlc.expedition.core;
import java.util.*;
/** Historical unordered observations, explicitly not a synchronized trial or a causal inference. */
public final class ObservationJournalState {
 public static final int MAX_ACTORS=256;
 public enum Observation { FIRST_A(1),FIRST_B(2),SECOND_A(4),SECOND_B(8); public final int bit;Observation(int n){bit=n;} }
 public enum Change { CHANGED,UNCHANGED,REFUSED,NOT_OPEN }
 public record Entry(int personal,int shared){public Entry{if(personal<1||personal>15||shared<0||shared>15||(shared&~personal)!=0)throw new IllegalArgumentException("entry");}}
 private final Map<UUID,Entry> entries=new HashMap<>();
 public ObservationJournalState(){}
 public ObservationJournalState(Map<UUID,Entry> snapshot){if(snapshot==null||snapshot.size()>MAX_ACTORS||snapshot.entrySet().stream().anyMatch(x->x.getKey()==null||x.getValue()==null))throw new IllegalArgumentException("snapshot");entries.putAll(snapshot);}
 public Map<UUID,Entry> snapshot(){return Map.copyOf(entries);}
 public Optional<Entry> read(UUID actor){return Optional.ofNullable(entries.get(actor));}
 public Change record(UUID actor,Observation value){if(actor==null||value==null)return Change.REFUSED;var e=entries.get(actor);if(e==null&&entries.size()>=MAX_ACTORS)return Change.REFUSED;int m=(e==null?0:e.personal)|value.bit;if(e!=null&&e.personal==m)return Change.UNCHANGED;entries.put(actor,new Entry(m,e==null?0:e.shared));return Change.CHANGED;}
 public Change publish(UUID actor,boolean confirmed){if(!confirmed)return Change.REFUSED;var e=entries.get(actor);if(e==null)return Change.NOT_OPEN;if(e.personal==e.shared)return Change.UNCHANGED;entries.put(actor,new Entry(e.personal,e.personal));return Change.CHANGED;}
 /** Explicit edit of a private entry. A previously shared bit cannot be
  * silently deleted; withdraw its historical sharing first. A private edit
  * never changes another actor's data or any separate phase-share table. */
 public Change erasePrivate(UUID actor,Observation value){
  if(actor==null||value==null)return Change.REFUSED;
  var e=entries.get(actor);if(e==null)return Change.NOT_OPEN;
  if((e.personal&value.bit)==0)return Change.UNCHANGED;
  if((e.shared&value.bit)!=0)return Change.REFUSED;
  int next=e.personal&~value.bit;
  if(next==0)entries.remove(actor);else entries.put(actor,new Entry(next,e.shared));
  return Change.CHANGED;
 }
 public Change withdraw(UUID actor){var e=entries.get(actor);if(e==null)return Change.NOT_OPEN;if(e.shared==0)return Change.UNCHANGED;entries.put(actor,new Entry(e.personal,0));return Change.CHANGED;}
 public Change forget(UUID actor){return entries.remove(actor)==null?Change.NOT_OPEN:Change.CHANGED;}
 public int commons(){int v=0;for(var e:entries.values())v|=e.shared;return v;}
}
