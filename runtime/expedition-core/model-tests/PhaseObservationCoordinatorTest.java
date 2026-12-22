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
        var second=sample(c,b,l,Post.SECOND,Value.B,1);
        need(c.shared(a,k).orElseThrow().isEmpty());
        need(c.capture(a,l,Post.FIRST,Value.B,1).status()==Status.REFUSED);
        need(c.capture(a,k,Post.FIRST,Value.A,0).status()==Status.REFUSED);
        need(c.capture(a,k,null,Value.UNKNOWN,1).status()==Status.REFUSED);
        need(c.confirm(a,k,first,1)==Change.REFUSED); // capture tick has not closed
        need(c.confirm(a,k,first,2)==Change.REFUSED); // host has not advanced
        frame(c,2,Value.A,Value.B);
        confirm(c,a,k,first,2);
        confirm(c,b,l,second,2);
        need(c.shared(a,k).orElseThrow().getFirst().comparison()==Comparison.TWO_POSTS_SAME_PHASE);
        need(c.shared(a,k).orElseThrow().getFirst().first().equals(Set.of(Value.A)));
        // A current unknown attempt supersedes an offer in the same tick.
        var obsolete=sample(c,a,k,Post.FIRST,Value.A,2);
        need(c.capture(a,k,Post.FIRST,Value.UNKNOWN,2).status()==Status.UNQUALIFIED);
        frame(c,3,Value.A,Value.B);
        need(c.confirm(a,k,obsolete,3)==Change.REFUSED);
        // Current mismatched measurement invalidates pending as well.
        obsolete=sample(c,a,k,Post.FIRST,Value.A,3);
        need(c.capture(a,k,Post.FIRST,Value.B,3).status()==Status.UNQUALIFIED);
        frame(c,4,Value.A,Value.B);
        need(c.confirm(a,k,obsolete,4)==Change.REFUSED);
        // Distinct phase: a historical, unconfirmed reading can remain shareable after advancement.
        var historical=sample(c,a,k,Post.SECOND,Value.B,4);
        frame(c,5,Value.B,Value.A);frame(c,6,Value.B,Value.A);
        var current=sample(c,b,l,Post.FIRST,Value.B,6);
        confirm(c,a,k,historical,6);
        frame(c,7,Value.B,Value.A);confirm(c,b,l,current,7);
        need(c.shared(a,k).orElseThrow().size()==2);
        need(c.shared(a,k).orElseThrow().getLast().comparison()==Comparison.INCOMPLETE);
        // The entire disputed tick is rejected, including a different actor's pending share.
        var aDisputed=sample(c,a,k,Post.FIRST,Value.B,7);
        var bDisputed=sample(c,b,l,Post.SECOND,Value.A,7);
        need(c.confirm(a,k,aDisputed,7)==Change.REFUSED);
        frame(c,7,Value.A,Value.A); // changed same tick
        need(c.capture(b,l,Post.FIRST,Value.B,7).status()==Status.UNQUALIFIED);
        frame(c,8,Value.B,Value.A);
        need(c.confirm(a,k,aDisputed,8)==Change.REFUSED);
        need(c.confirm(b,l,bDisputed,8)==Change.REFUSED);
        need(c.capture(b,l,Post.FIRST,Value.B,8).status()==Status.UNQUALIFIED);
        frame(c,9,Value.B,Value.A);
        var later=sample(c,b,l,Post.SECOND,Value.A,9);
        // Gap invalidates clock; a new local unqualified capture revokes old pending.
        frame(c,12,Value.B,Value.A);
        need(c.capture(b,l,Post.SECOND,Value.A,12).status()==Status.UNQUALIFIED);
        need(c.confirm(b,l,later,12)==Change.REFUSED);
        frame(c,13,Value.B,Value.A);
        var fresh=sample(c,b,l,Post.SECOND,Value.A,13);
        need(c.disconnect(b,l)==Change.CHANGED);
        need(c.shared(b,l).isEmpty());
        var newer=new Object();need(c.connect(b,newer)==Change.CHANGED);
        frame(c,14,Value.B,Value.A);
        need(c.confirm(b,newer,fresh,14)==Change.REFUSED);
        need(c.shared(b,newer).orElseThrow().size()==2);
        need(c.withdraw(a,k,first.phase(),Post.FIRST)==Change.CHANGED);
        need(c.shared(b,newer).orElseThrow().getFirst().comparison()==Comparison.INCOMPLETE);
        need(c.forget(b,newer)==Change.CHANGED);
        need(c.shared(a,k).orElseThrow().size()==1);
        need(c.forget(a,k)==Change.CHANGED&&c.shared(a,k).orElseThrow().isEmpty());

        // Preserve historical pending capture older than a later contested tick.
        var history=new PhaseObservationCoordinator(id(500),2);
        need(history.connect(a,k)==Change.CHANGED&&history.connect(b,l)==Change.CHANGED);
        frame(history,0,Value.A,Value.A);frame(history,1,Value.A,Value.A);
        var h=sample(history,a,k,Post.FIRST,Value.A,1);
        frame(history,2,Value.A,Value.A);
        var hBad=sample(history,b,l,Post.SECOND,Value.A,2);
        frame(history,2,Value.UNKNOWN,Value.UNKNOWN);
        confirm(history,a,k,h,2);
        frame(history,3,Value.UNKNOWN,Value.UNKNOWN);
        need(history.confirm(b,l,hBad,3)==Change.REFUSED);
        need(history.capture(a,k,Post.SECOND,Value.UNKNOWN,3).status()==Status.UNQUALIFIED);
        need(history.shared(a,k).orElseThrow().getFirst().second().isEmpty());

        // A handle from a different host-owned coordinator cannot be confirmed here.
        var foreign=new PhaseObservationCoordinator(id(200),2);
        need(foreign.connect(a,k)==Change.CHANGED);
        frame(foreign,13,Value.A,Value.A);frame(foreign,14,Value.A,Value.A);
        var alien=sample(foreign,a,k,Post.FIRST,Value.A,14);
        var local=sample(c,a,k,Post.SECOND,Value.A,14);
        frame(c,15,Value.B,Value.A);
        need(c.confirm(a,k,alien,15)==Change.REFUSED);
        confirm(c,a,k,local,15);
        // Connection cap bounded by table.
        var cap=new PhaseObservationCoordinator(id(300),2);
        for(int i=0;i<MAX_CONNECTIONS;i++)need(cap.connect(id(1000+i),new Object())==Change.CHANGED);
        var denied=new Object();need(cap.connect(id(9000),denied)==Change.CAPACITY);
        frame(cap,0,Value.A,Value.A);frame(cap,1,Value.A,Value.A);
        need(cap.capture(id(9000),denied,Post.FIRST,Value.A,1).status()==Status.REFUSED);
        System.out.println("PhaseObservationCoordinator: "+checks+" checks passed (offline synthetic)");
    }
}
