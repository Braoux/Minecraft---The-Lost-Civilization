import fr.tlc.expedition.core.*;
import java.util.*;
import static fr.tlc.expedition.core.TrialClock.*;
import static fr.tlc.expedition.core.SharedPhaseNotes.*;
import static fr.tlc.expedition.core.PhaseObservationCoordinator.*;

public final class PhaseObservationCoordinatorTest {
    private static int checks;
    private static void need(boolean yes){checks++;if(!yes)throw new AssertionError("check "+checks);}
    private static UUID id(int n){return new UUID(0,n);}
    private static void frame(PhaseObservationCoordinator c,long t,Value a,Value b){c.advance(new Frame(t,a,b));}
    private static Offer sample(PhaseObservationCoordinator c,UUID a,Object k,Post p,Value v,long t){
        var capture=c.capture(a,k,p,v,t);need(capture.status()==Status.QUALIFIED);
        return capture.offer().orElseThrow();
    }
    private static void confirm(PhaseObservationCoordinator c,UUID a,Object k,Offer offer,long t){
        need(c.confirm(a,k,offer,t)==Change.CHANGED);
    }

    public static void main(String[] args){
        var c=new PhaseObservationCoordinator(id(100),2);
        var a=id(1);var b=id(2);var k=new Object();var l=new Object();
        need(c.shared(a,k).isEmpty());
        need(c.connect(a,k)==Change.CHANGED&&c.connect(b,l)==Change.CHANGED);
        need(c.connect(b,k)==Change.REFUSED);
        need(c.capture(a,k,Post.FIRST,Value.A,0).status()==Status.REFUSED);
        frame(c,0,Value.A,Value.B);
        need(c.capture(a,k,Post.FIRST,Value.A,0).status()==Status.UNQUALIFIED);
        frame(c,1,Value.A,Value.B);
        var first=sample(c,a,k,Post.FIRST,Value.A,1);
        need(c.shared(a,k).orElseThrow().isEmpty());
        need(c.capture(a,l,Post.FIRST,Value.B,1).status()==Status.REFUSED);
        need(c.capture(a,k,Post.FIRST,Value.A,0).status()==Status.REFUSED);
        need(c.capture(a,k,null,Value.UNKNOWN,1).status()==Status.REFUSED);
        need(c.confirm(a,k,first,2)==Change.REFUSED); // no advancing host frame at 2 yet
        confirm(c,a,k,first,1);
        var second=sample(c,b,l,Post.SECOND,Value.B,1);
        confirm(c,b,l,second,1);
        need(c.shared(a,k).orElseThrow().getFirst().comparison()==Comparison.TWO_POSTS_SAME_PHASE);
        need(c.shared(a,k).orElseThrow().getFirst().first().equals(Set.of(Value.A)));
        // A current unknown attempt supersedes an offer in the same tick.
        var obsolete=sample(c,a,k,Post.FIRST,Value.A,1);
        need(c.capture(a,k,Post.FIRST,Value.UNKNOWN,1).status()==Status.UNQUALIFIED);
        need(c.confirm(a,k,obsolete,1)==Change.REFUSED);
        // A current mismatched measurement is not a qualified witness.
        obsolete=sample(c,a,k,Post.FIRST,Value.A,1);
        need(c.capture(a,k,Post.FIRST,Value.B,1).status()==Status.UNQUALIFIED);
        need(c.confirm(a,k,obsolete,1)==Change.REFUSED);
        // An older prepared reading may be deliberately shared, never combined with a newer phase.
        var historical=sample(c,a,k,Post.SECOND,Value.B,1);
        frame(c,2,Value.B,Value.A);frame(c,3,Value.B,Value.A);
        var current=sample(c,b,l,Post.FIRST,Value.B,3);
        confirm(c,a,k,historical,3);
        confirm(c,b,l,current,3);
        need(c.shared(a,k).orElseThrow().size()==2);
        need(c.shared(a,k).orElseThrow().getLast().comparison()==Comparison.INCOMPLETE);
        // A conflicting repeated frame invalidates clock qualification, no new offer from the old value.
        frame(c,3,Value.A,Value.A);
        need(c.capture(b,l,Post.FIRST,Value.B,3).status()==Status.UNQUALIFIED);
        frame(c,4,Value.B,Value.A);
        need(c.capture(b,l,Post.FIRST,Value.B,4).status()==Status.UNQUALIFIED);
        frame(c,5,Value.B,Value.A);
        var later=sample(c,b,l,Post.SECOND,Value.A,5);
        // Gap invalidates clock too. A new local unqualified capture revokes the old pending offer.
        frame(c,8,Value.B,Value.A);
        need(c.capture(b,l,Post.SECOND,Value.A,8).status()==Status.UNQUALIFIED);
        need(c.confirm(b,l,later,8)==Change.REFUSED);
        frame(c,9,Value.B,Value.A);
        var fresh=sample(c,b,l,Post.SECOND,Value.A,9);
        need(c.disconnect(b,l)==Change.CHANGED);
        need(c.shared(b,l).isEmpty());
        var newer=new Object();need(c.connect(b,newer)==Change.CHANGED);
        need(c.confirm(b,newer,fresh,9)==Change.REFUSED);
        need(c.shared(b,newer).orElseThrow().size()==2);
        need(c.withdraw(a,k,first.phase(),Post.FIRST)==Change.CHANGED);
        need(c.shared(b,newer).orElseThrow().getFirst().comparison()==Comparison.INCOMPLETE);
        need(c.forget(b,newer)==Change.CHANGED);
        need(c.shared(a,k).orElseThrow().size()==1);
        need(c.forget(a,k)==Change.CHANGED&&c.shared(a,k).orElseThrow().isEmpty());
        // A provider gap leaves an earlier intentional reading historical; it does not invent a fresh sample.
        var historicalHost=new PhaseObservationCoordinator(id(300),2);
        need(historicalHost.connect(a,k)==Change.CHANGED);
        frame(historicalHost,0,Value.A,Value.A);frame(historicalHost,1,Value.A,Value.A);
        var h=sample(historicalHost,a,k,Post.FIRST,Value.A,1);
        frame(historicalHost,2,Value.UNKNOWN,Value.UNKNOWN);
        confirm(historicalHost,a,k,h,2);
        need(historicalHost.capture(a,k,Post.SECOND,Value.UNKNOWN,2).status()==Status.UNQUALIFIED);
        need(historicalHost.shared(a,k).orElseThrow().getFirst().second().isEmpty());

        // A handle from a different host-owned coordinator cannot be confirmed here.
        var foreign=new PhaseObservationCoordinator(id(200),2);
        need(foreign.connect(a,k)==Change.CHANGED);
        frame(foreign,8,Value.A,Value.A);frame(foreign,9,Value.A,Value.A);
        var alien=sample(foreign,a,k,Post.FIRST,Value.A,9);
        need(c.confirm(a,k,alien,9)==Change.REFUSED);
        var local=sample(c,a,k,Post.SECOND,Value.A,9);
        need(c.confirm(a,k,alien,9)==Change.REFUSED);
        confirm(c,a,k,local,9);
        // Connection cap is bounded by the table; refusal does not register hidden connections.
        var cap=new PhaseObservationCoordinator(id(300),2);
        for(int i=0;i<MAX_CONNECTIONS;i++)need(cap.connect(id(1000+i),new Object())==Change.CHANGED);
        var denied=new Object();need(cap.connect(id(9000),denied)==Change.CAPACITY);
        frame(cap,0,Value.A,Value.A);frame(cap,1,Value.A,Value.A);
        need(cap.capture(id(9000),denied,Post.FIRST,Value.A,1).status()==Status.REFUSED);
        System.out.println("PhaseObservationCoordinator: "+checks+" checks passed (offline synthetic)");
    }
}
