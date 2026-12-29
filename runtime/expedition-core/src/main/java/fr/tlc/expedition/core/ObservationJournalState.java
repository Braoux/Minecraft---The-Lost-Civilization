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
 /** Canonical explicit selection; no range, wildcard, duplicate or reordered
  * category can be interpreted as another edit. No observation is created. */
 public static OptionalInt privateSelection(String text){
  if(text==null||text.length()<3||text.length()>15)return OptionalInt.empty();
  String[] words=text.split(" ",-1);if(words.length<2||words.length>8||words.length%2!=0)return OptionalInt.empty();
  int mask=0,previous=0;
  for(int i=0;i<words.length;i+=2){
   String pair=words[i]+" "+words[i+1];
   int bit=switch(pair){case "1 a"->1;case "1 b"->2;case "2 a"->4;case "2 b"->8;default->0;};
   if(bit<=previous)return OptionalInt.empty();
   mask|=bit;previous=bit;
  }
  return OptionalInt.of(mask);
 }
 public static Optional<String> privateSelectionText(int mask){
  if(mask<1||mask>15)return Optional.empty();
  var names=new ArrayList<String>(4);
  for(var o:Observation.values())if((mask&o.bit)!=0)
   names.add(switch(o){case FIRST_A->"1 a";case FIRST_B->"1 b";case SECOND_A->"2 a";case SECOND_B->"2 b";});
  return Optional.of(String.join(" ",names));
 }
 /** Plain editable book page for an explicitly selected subset of confirmed
  * private categories. No identity, phase, shared value or ordering inference. */
 public static Optional<String> privateBookPage(int available,int selected){
  if(available<0||available>15||selected<1||selected>15||(available&selected)!=selected)return Optional.empty();
  var text=new StringBuilder("Mes lectures gardées\nSans chronologie ni conclusion.\n");
  for(var o:Observation.values())if((selected&o.bit)!=0)
   text.append(switch(o){case FIRST_A->"Poste 1 : lecture A";case FIRST_B->"Poste 1 : lecture B";case SECOND_A->"Poste 2 : lecture A";case SECOND_B->"Poste 2 : lecture B";}).append('\n');
  return Optional.of(text.append("Copie personnelle éditable.").toString());
 }
 /** Atomic selection: any absent or currently marked shared selected category
  * refuses the entire multi-edit. Historical single selection semantics stay. */
 public Change erasePrivateSelection(UUID actor,int mask){
  if(actor==null||mask<1||mask>15)return Change.REFUSED;
  if(Integer.bitCount(mask)==1)for(var o:Observation.values())if(o.bit==mask)return erasePrivate(actor,o);
  var e=entries.get(actor);
  if(e==null||(e.personal&mask)!=mask||(e.shared&mask)!=0)return Change.REFUSED;
  int next=e.personal&~mask;
  if(next==0)entries.remove(actor);else entries.put(actor,new Entry(next,e.shared));
  return Change.CHANGED;
 }
 /** Internal model restoration of a previously removed selection. Caller
  * must prove the exact prior removal/current revision and own authority.
  * Any overlap or capacity refusal leaves all categories intact. */
 public Change restorePrivateSelection(UUID actor,int mask){
  if(actor==null||mask<1||mask>15)return Change.REFUSED;
  var e=entries.get(actor);
  if(e==null&&entries.size()>=MAX_ACTORS)return Change.REFUSED;
  if(e!=null&&(e.personal&mask)!=0)return Change.REFUSED;
  entries.put(actor,new Entry((e==null?0:e.personal)|mask,e==null?0:e.shared));
  return Change.CHANGED;
 }
 public Change withdraw(UUID actor){var e=entries.get(actor);if(e==null)return Change.NOT_OPEN;if(e.shared==0)return Change.UNCHANGED;entries.put(actor,new Entry(e.personal,0));return Change.CHANGED;}
 public Change forget(UUID actor){return entries.remove(actor)==null?Change.NOT_OPEN:Change.CHANGED;}
 public int commons(){int v=0;for(var e:entries.values())v|=e.shared;return v;}
}
