package fr.tlc.expedition.core;
import java.util.*;
/** Pure prototype. No Minecraft state, player identity, coordinates, storage or effect. */
public final class TrialClock {
 public enum Value { A,B,UNKNOWN }
 public enum Post { FIRST,SECOND }
 public record Frame(long tick,Value first,Value second){public Frame{Objects.requireNonNull(first);Objects.requireNonNull(second);if(tick<0)throw new IllegalArgumentException("tick");}boolean known(){return first!=Value.UNKNOWN&&second!=Value.UNKNOWN;}}
 public record Token(UUID trial,long phase){public Token{Objects.requireNonNull(trial);if(phase<0)throw new IllegalArgumentException("phase");}}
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
