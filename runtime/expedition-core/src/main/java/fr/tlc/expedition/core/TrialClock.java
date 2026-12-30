package fr.tlc.expedition.core;
import java.util.*;
/** Pure prototype. No Minecraft state, player identity, coordinates, storage or effect. */
public final class TrialClock {
 public enum Value { A,B,UNKNOWN }
 public enum Post { FIRST,SECOND }
 public record Frame(long tick,Value first,Value second){public Frame{Objects.requireNonNull(first);Objects.requireNonNull(second);if(tick<0)throw new IllegalArgumentException("tick");}boolean known(){return first!=Value.UNKNOWN&&second!=Value.UNKNOWN;}}
 public record Token(UUID trial,long phase){public Token{Objects.requireNonNull(trial);if(phase<0)throw new IllegalArgumentException("phase");}}
 /** Pure continuity latch for an explicitly installed physical reference.
  * Opaque anchor identity and exact-state result come from an independent
  * native owner, not from a client or this class. Any observed loss in a
  * tick remains unknown for that tick; a rollback retires this latch. */
 public static final class ReferenceContinuity {
  private long highTick=-1;private boolean failed,closed,unknownNext;
  private Object holder,chunk;
  public boolean maySample(long tick){
   if(closed)return false;
   if(tick<0||tick<highTick){retire();return false;}
   // The next actual sampled tick must also be unknown. A failed preview
   // can be nonmutating in the adapter; this ensures the authoritative
   // advance cannot silently keep an old qualified phase after recovery.
   if(tick>highTick){highTick=tick;failed=unknownNext;unknownNext=false;}
   return !failed;
  }
  public boolean observe(long tick,Object currentHolder,Object currentChunk,boolean exactReference){
   if(!maySample(tick))return false;
   if(currentHolder==null||currentChunk==null){holder=null;chunk=null;return fail();}
   boolean changed=holder!=null&&(holder!=currentHolder||chunk!=currentChunk);
   holder=currentHolder;chunk=currentChunk;
   return changed||!exactReference?fail():true;
  }
  private boolean fail(){failed=true;unknownNext=true;return false;}
  /** Owner-observed scope loss; never reuse an old reference owner. */
  public void retire(){closed=true;holder=null;chunk=null;}
 }
 private final UUID trial;private final int quietTicks;private Frame last;private Frame candidate;private Frame stable;private long phase=-1;private int count;private boolean gap;
 public TrialClock(UUID trial,int quietTicks){this.trial=Objects.requireNonNull(trial);if(quietTicks<2||quietTicks>40)throw new IllegalArgumentException("quietTicks");this.quietTicks=quietTicks;}
 private static boolean same(Frame a,Frame b){return a!=null&&b!=null&&a.first==b.first&&a.second==b.second;}
 private void invalidate(boolean discontinuity){if(discontinuity&&(phase>=0||stable!=null))gap=true;candidate=null;stable=null;count=0;}
 /** Only a consecutive sequence of known server samples can produce an opaque phase. Phase IDs enumerate qualified phases, not all physical transitions; a short known transient can be omitted. Caller must collect one authoritative frame per tick before any witness. */
 public void advance(Frame f){
  Objects.requireNonNull(f);
  if(last!=null&&f.tick<=last.tick){if(f.tick==last.tick&&same(f,last))return;invalidate(true);return;}
  if(last!=null&&f.tick-last.tick!=1)invalidate(true);
  last=f;if(!f.known()){invalidate(true);return;}
  if(!same(f,candidate)){candidate=f;count=1;stable=null;return;}
  if(count<quietTicks)count++;
  if(count==quietTicks&&stable==null){phase=Math.addExact(phase,gap?2:1);gap=false;stable=f;}
  else if(stable!=null)stable=f;
 }
 /** A local observation is bound only when the current server fact pair matches the qualified phase.
  * Caller must authenticate player and local sight. Never expose the other value or use this as a quest gate.
  */
 public Optional<Token> witness(Frame current,Post post,Value measured){
  if(current==null||post==null||measured==null||measured==Value.UNKNOWN||stable==null||last==null||current.tick!=last.tick||!same(current,stable)||!current.known())return Optional.empty();
  if((post==Post.FIRST?current.first:current.second)!=measured)return Optional.empty();
  return Optional.of(new Token(trial,phase));
 }
}
