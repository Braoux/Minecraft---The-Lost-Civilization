package fr.tlc.expedition.core;
import java.util.*;import java.util.function.Function;
/** Purged per actual connection, never persisted. */
public final class RecentObservation{
 public record Sample(Object connection,ObservationJournalState.Observation observation,int tick){public Sample{Objects.requireNonNull(connection);Objects.requireNonNull(observation);}}
 private final Map<UUID,Sample> samples=new HashMap<>();
 public void clear(){samples.clear();}
 public boolean forget(UUID id){return samples.remove(id)!=null;}
 public boolean offer(UUID id,Object connection,ObservationJournalState.Observation reading,int tick){if(id==null)return false;forget(id);if(connection==null||reading==null||tick<0||samples.size()>=ObservationJournalState.MAX_ACTORS)return false;samples.put(id,new Sample(connection,reading,tick));return true;}
 private boolean valid(Sample s,Object c,int now){return c==s.connection&&now>=s.tick&&(long)now-s.tick<=1200;}
 public Optional<Sample> peek(UUID id,Object conn,int now){var s=samples.get(id);if(s==null)return Optional.empty();if(!valid(s,conn,now)){forget(id);return Optional.empty();}return Optional.of(s);}
 public void purge(int now,Function<UUID,Object> current){samples.entrySet().removeIf(e->!valid(e.getValue(),current.apply(e.getKey()),now));}
}
