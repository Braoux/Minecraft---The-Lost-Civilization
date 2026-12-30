import fr.tlc.expedition.core.TrialClock;import java.util.*;import static java.lang.System.out;
public class TrialClockTest{
 static int n=0;static final TrialClock.Value O=TrialClock.Value.A,N=TrialClock.Value.B,U=TrialClock.Value.UNKNOWN;
 static TrialClock.Frame f(long t,TrialClock.Value a,TrialClock.Value b){return new TrialClock.Frame(t,a,b);}
 static void c(boolean v,String m){if(!v)throw new AssertionError(m);n++;}
 public static void main(String[] args){
  var x=new TrialClock(new UUID(0,1),3);var src=TrialClock.Post.FIRST;var dst=TrialClock.Post.SECOND;
  x.advance(f(0,O,O));x.advance(f(0,O,O));x.advance(f(1,O,O));c(x.witness(f(1,O,O),src,O).isEmpty(),"duplicate not stable");x.advance(f(2,O,O));var a=x.witness(f(2,O,O),src,O).orElseThrow();c(a.phase()==0,"phase0");c(x.witness(f(2,O,O),dst,O).orElseThrow().equals(a),"same phase");c(x.witness(f(2,N,O),src,N).isEmpty(),"current frame change rejected");c(x.witness(f(2,O,O),dst,N).isEmpty(),"mismatched value");c(x.witness(f(1,O,O),dst,O).isEmpty(),"stale");
  x.advance(f(3,N,O));c(x.witness(f(3,N,O),src,N).isEmpty(),"propagation unstable");x.advance(f(4,N,N));x.advance(f(5,N,N));x.advance(f(6,N,N));c(x.witness(f(6,N,N),dst,N).orElseThrow().phase()==1,"phase1 after settle");
  x.advance(f(7,O,N));x.advance(f(8,O,O));x.advance(f(9,O,O));x.advance(f(10,O,O));c(x.witness(f(10,O,O),src,O).orElseThrow().phase()==2,"phase2");
  x.advance(f(11,U,O));c(x.witness(f(11,U,O),dst,O).isEmpty(),"unknown");x.advance(f(12,N,N));x.advance(f(13,N,N));x.advance(f(14,N,N));c(x.witness(f(14,N,N),dst,N).orElseThrow().phase()==4,"gap not consecutive");
  x.advance(f(20,N,N));x.advance(f(21,N,N));x.advance(f(22,N,N));c(x.witness(f(22,N,N),src,N).orElseThrow().phase()==6,"tick gap");
  x.advance(f(21,N,N));c(x.witness(f(22,N,N),src,N).isEmpty(),"out-of-order invalidates");x.advance(f(23,N,N));x.advance(f(24,N,N));x.advance(f(25,N,N));c(x.witness(f(25,N,N),src,N).orElseThrow().phase()==8,"new epoch");
  var y=new TrialClock(new UUID(0,2),2);y.advance(f(0,O,O));y.advance(f(1,O,O));c(!y.witness(f(1,O,O),src,O).orElseThrow().trial().equals(a.trial()),"trial identity");y.advance(f(2,N,O));y.advance(f(3,N,O));c(y.witness(f(3,N,O),dst,O).isPresent(),"stable mismatch is evidence not false");c(y.witness(f(3,N,O),dst,U).isEmpty(),"unknown witness");
  var transientClock=new TrialClock(new UUID(0,3),3);transientClock.advance(f(0,O,O));transientClock.advance(f(1,O,O));transientClock.advance(f(2,O,O));
  transientClock.advance(f(3,N,O));transientClock.advance(f(4,O,O));transientClock.advance(f(5,O,O));transientClock.advance(f(6,O,O));c(transientClock.witness(f(6,O,O),src,O).orElseThrow().phase()==1,"only qualified phases, not physical transitions");
  // Synthetic independent-reference continuity, no native holder claims.
  var reference=new TrialClock.ReferenceContinuity();var h=new Object();var chunk=new Object();
  c(reference.maySample(0)&&reference.observe(0,h,chunk,true),"initial reference");
  c(reference.observe(0,h,chunk,true),"same reference");
  c(!reference.observe(0,h,chunk,false)&&!reference.maySample(0)&&!reference.observe(0,h,chunk,true),"loss latched same tick");
  c(!reference.maySample(1)&&!reference.observe(1,h,chunk,true),"next tick unknown even recovery");
  c(reference.observe(2,h,chunk,true),"fresh exact candidate after quarantine");
  Object sameNameA=new String("holder"),sameNameB=new String("holder");
  c(!reference.observe(2,sameNameA,chunk,true),"holder replacement same tick");
  c(!reference.maySample(3)&&reference.observe(4,sameNameA,chunk,true),"replacement quarantined");
  c(!reference.observe(4,sameNameB,chunk,true),"holder compared by identity not equality");
  c(!reference.maySample(5)&&reference.observe(6,sameNameB,chunk,true),"new holder recovery");
  var otherChunk=new Object();c(!reference.observe(6,sameNameB,otherChunk,true)&&!reference.maySample(7),"chunk replacement independent holder");
  c(reference.observe(8,sameNameB,otherChunk,true),"new chunk recovery");
  c(!reference.observe(8,null,null,false)&&!reference.maySample(9)&&reference.observe(10,h,chunk,true),"unavailable scope recovery new control");
  c(!reference.observe(9,h,chunk,true)&&!reference.maySample(11),"rollback permanently retires");
  var retired=new TrialClock.ReferenceContinuity();c(retired.observe(0,h,chunk,true),"owner scope initially current");
  retired.retire();c(!retired.maySample(1)&&!retired.observe(1,h,chunk,true),"observed global scope retirement sticky");
  var badReference=new TrialClock.ReferenceContinuity();c(!badReference.maySample(-1)&&!badReference.observe(0,h,chunk,true),"negative retires");
  var gapReference=new TrialClock.ReferenceContinuity();c(gapReference.observe(1,h,chunk,true)&&!gapReference.observe(1,h,chunk,false)
    &&!gapReference.maySample(100)&&gapReference.observe(101,h,chunk,true),"quarantine spans skipped ticks");
  // Model effect of a loss observed during a nonmutating preview: clock has
  // already advanced known at t=1, no immediate advance call in the preview.
  var ctrl=new TrialClock.ReferenceContinuity();var calibrated=new TrialClock(new UUID(0,4),2);
  for(int t=0;t<=1;t++){c(ctrl.observe(t,h,chunk,true),"initial control frame");calibrated.advance(f(t,O,N));}
  var old=calibrated.witness(f(1,O,N),src,O).orElseThrow();
  c(!ctrl.observe(1,h,chunk,false),"observed failure after initial clock frame");
  c(!ctrl.maySample(2),"next authoritative advance must be UNKNOWN");calibrated.advance(f(2,U,U));
  c(calibrated.witness(f(2,O,N),src,O).isEmpty(),"no witness from old phase");
  c(ctrl.observe(3,h,chunk,true),"fresh reference");calibrated.advance(f(3,O,N));
  c(calibrated.witness(f(3,O,N),src,O).isEmpty(),"quiet window restarts");
  c(ctrl.observe(4,h,chunk,true),"second fresh reference");calibrated.advance(f(4,O,N));
  c(!calibrated.witness(f(4,O,N),src,O).orElseThrow().equals(old),"new phase after reference recovery");
  out.println("PASS "+n+" Java assertions");
 }
}
