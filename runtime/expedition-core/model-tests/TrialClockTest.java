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
  out.println("PASS "+n+" Java assertions");
 }
}
