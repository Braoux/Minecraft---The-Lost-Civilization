import fr.tlc.expedition.core.*;
import java.util.*;
import static fr.tlc.expedition.core.TrialClock.*;
import static fr.tlc.expedition.core.SharedPhaseNotes.*;

public final class SharedPhaseNotesTest {
    static int checks;
    static void need(boolean yes){checks++;if(!yes)throw new AssertionError("check "+checks);}
    static UUID id(int n){return new UUID(0,n);}
    static Offer offer(SharedPhaseNotes notes,UUID actor,Object c,Token t,Post p,Value v,long tick){
        return notes.offer(actor,c,t,p,v,tick,tick).orElseThrow();
    }
    static List<View> shared(SharedPhaseNotes notes,UUID actor,Object c){return notes.shared(actor,c).orElseThrow();}
    public static void main(String[] args){
        var trial=id(100);var a=id(1);var b=id(2);var c=new Object();var d=new Object();
        var p=new Token(trial,1);var q=new Token(trial,2);var other=new Token(id(200),1);
        var notes=new SharedPhaseNotes(trial);
        need(notes.shared(a,c).isEmpty());
        need(notes.connect(a,c)==Change.CHANGED);
        need(notes.connect(b,d)==Change.CHANGED);
        need(notes.connect(b,c)==Change.REFUSED);
        var one=offer(notes,a,c,p,Post.FIRST,Value.A,5);
        var two=offer(notes,b,d,p,Post.SECOND,Value.B,6);
        need(shared(notes,a,c).isEmpty()); // no automatically published values
        need(notes.confirm(b,d,one,7)==Change.REFUSED);
        need(notes.confirm(a,d,one,7)==Change.REFUSED);
        need(notes.confirm(a,c,one,4)==Change.REFUSED);
        need(notes.confirm(a,c,one,7)==Change.CHANGED);
        need(notes.confirm(a,c,one,8)==Change.REFUSED);
        need(shared(notes,a,c).getFirst().comparison()==Comparison.INCOMPLETE);
        need(shared(notes,a,c).getFirst().second().isEmpty());
        need(notes.confirm(b,d,two,9)==Change.CHANGED);
        var view=shared(notes,a,c).getFirst();
        need(view.comparison()==Comparison.TWO_POSTS_SAME_PHASE);
        need(view.first().equals(Set.of(Value.A))&&view.second().equals(Set.of(Value.B)));
        try{view.first().clear();throw new AssertionError();}catch(UnsupportedOperationException ok){checks++;}
        need(notes.disconnect(b,d)==Change.CHANGED);
        need(notes.shared(b,d).isEmpty());
        need(shared(notes,a,c).getFirst().comparison()==Comparison.TWO_POSTS_SAME_PHASE); // voluntary share survives absence
        var e=new Object();need(notes.connect(b,e)==Change.CHANGED);
        need(notes.shared(b,d).isEmpty());
        need(notes.withdraw(b,d,1,Post.SECOND)==Change.REFUSED);
        need(notes.withdraw(b,e,1,Post.SECOND)==Change.CHANGED);
        need(shared(notes,a,c).getFirst().comparison()==Comparison.INCOMPLETE);
        // Same actor can share the second post, phase must still match.
        var old=offer(notes,a,c,p,Post.SECOND,Value.B,10);
        var fresh=offer(notes,a,c,p,Post.SECOND,Value.B,11);
        need(notes.confirm(a,c,old,12)==Change.REFUSED);
        need(notes.offer(a,c,other,Post.SECOND,Value.A,13,13).isEmpty()); // foreign trial does not erase
        need(notes.unknown(a,d,13,13)==Change.REFUSED);
        need(notes.unknown(a,c,10,10)==Change.REFUSED);
        need(notes.confirm(a,c,fresh,13)==Change.CHANGED);
        need(shared(notes,a,c).getFirst().comparison()==Comparison.TWO_POSTS_SAME_PHASE);
        // Share a first-post value in a later phase; never fill its missing second from phase 1.
        var next=offer(notes,a,c,q,Post.FIRST,Value.A,14);
        need(notes.offer(a,c,p,Post.SECOND,Value.A,15,15).isEmpty()); // older phase cannot supersede
        need(notes.confirm(a,c,next,15)==Change.CHANGED);
        need(shared(notes,a,c).size()==2&&shared(notes,a,c).getLast().comparison()==Comparison.INCOMPLETE);
        var conflicting=offer(notes,b,e,q,Post.FIRST,Value.B,16);
        need(notes.confirm(b,e,conflicting,17)==Change.CHANGED);
        need(shared(notes,a,c).getLast().comparison()==Comparison.AMBIGUOUS);
        need(shared(notes,a,c).getLast().first().equals(Set.of(Value.A,Value.B)));
        need(notes.withdraw(b,e,2,Post.FIRST)==Change.CHANGED);
        need(shared(notes,a,c).getLast().comparison()==Comparison.INCOMPLETE);
        // Retraction also invalidates a prepared confirmation for that key.
        var retract=offer(notes,a,c,q,Post.FIRST,Value.A,16);
        need(notes.withdraw(a,c,2,Post.FIRST)==Change.CHANGED);
        need(notes.confirm(a,c,retract,17)==Change.REFUSED);
        need(shared(notes,a,c).size()==1);
        // Ordered events in one tick: legitimate unknown supersedes; old ordinal cannot purge.
        var sameTick=notes.offer(b,e,q,Post.FIRST,Value.A,18,18).orElseThrow();
        need(notes.unknown(b,e,18,18)==Change.REFUSED);
        need(notes.unknown(b,e,18,19)==Change.CHANGED);
        need(notes.confirm(b,e,sameTick,18)==Change.REFUSED);
        var invalidated=notes.offer(b,e,q,Post.FIRST,Value.A,19,20).orElseThrow();
        need(notes.unknown(b,e,19,21)==Change.CHANGED);
        need(notes.confirm(b,e,invalidated,20)==Change.REFUSED);
        var stale=notes.offer(b,e,q,Post.FIRST,Value.A,20,22).orElseThrow();
        need(notes.confirm(b,e,stale,20+OFFER_TTL+1)==Change.EXPIRED);
        var offered=offer(notes,b,e,q,Post.FIRST,Value.A,20+OFFER_TTL+2);
        var newer=new Object();need(notes.connect(b,newer)==Change.CHANGED);
        need(notes.confirm(b,newer,offered,20+OFFER_TTL+3)==Change.REFUSED);
        need(notes.disconnect(b,e)==Change.REFUSED);
        need(notes.forget(a,c)==Change.CHANGED);
        need(shared(notes,a,c).isEmpty());
        need(notes.forget(a,c)==Change.NOT_OPEN);

        // A qualified clock produces witnesses for the exact observed post. No causal inference.
        var clock=new TrialClock(trial,2);
        var frame0=new Frame(0,Value.A,Value.B);var frame1=new Frame(1,Value.A,Value.B);
        clock.advance(frame0);clock.advance(frame1);
        var qualified=clock.witness(frame1,Post.FIRST,Value.A).orElseThrow();
        need(clock.witness(frame1,Post.FIRST,Value.B).isEmpty());
        var qualifiedNotes=new SharedPhaseNotes(trial);var cc=new Object();var dd=new Object();
        need(qualifiedNotes.connect(a,cc)==Change.CHANGED&&qualifiedNotes.connect(b,dd)==Change.CHANGED);
        var firstOffer=offer(qualifiedNotes,a,cc,qualified,Post.FIRST,Value.A,1);
        // Share after phase changes; it remains a historical phase reading, not simultaneity.
        clock.advance(new Frame(2,Value.B,Value.A));
        var frame3=new Frame(3,Value.B,Value.A);clock.advance(frame3);
        var newerPhase=clock.witness(frame3,Post.SECOND,Value.A).orElseThrow();
        var laterOffer=offer(qualifiedNotes,b,dd,newerPhase,Post.SECOND,Value.A,3);
        need(qualifiedNotes.confirm(a,cc,firstOffer,4)==Change.CHANGED);
        need(qualifiedNotes.confirm(b,dd,laterOffer,4)==Change.CHANGED);
        need(shared(qualifiedNotes,a,cc).size()==2&&shared(qualifiedNotes,a,cc).stream().allMatch(v->v.comparison()==Comparison.INCOMPLETE));
        // Two people may share the same reading; withdrawing one does not erase the other's consent.
        clock.advance(new Frame(4,Value.B,Value.A));var frame5=new Frame(5,Value.B,Value.A);clock.advance(frame5);
        var same=offer(qualifiedNotes,a,cc,clock.witness(frame5,Post.SECOND,Value.A).orElseThrow(),Post.SECOND,Value.A,5);
        need(qualifiedNotes.confirm(a,cc,same,6)==Change.CHANGED);
        need(qualifiedNotes.withdraw(b,dd,newerPhase.phase(),Post.SECOND)==Change.CHANGED);
        need(shared(qualifiedNotes,a,cc).getLast().second().equals(Set.of(Value.A)));

        // Hard bounded model: capacity refusal does not delete accepted shares or bypass consent.
        var cap=new SharedPhaseNotes(trial);var conn=new Object();
        need(cap.connect(a,conn)==Change.CHANGED);
        for(int i=0;i<MAX_SHARED_KEYS;i++){
            Offer o=offer(cap,a,conn,new Token(trial,i),Post.FIRST,Value.A,i);
            need(cap.confirm(a,conn,o,i)==Change.CHANGED);
        }
        var over=offer(cap,a,conn,new Token(trial,MAX_SHARED_KEYS),Post.FIRST,Value.B,MAX_SHARED_KEYS);
        need(cap.confirm(a,conn,over,MAX_SHARED_KEYS)==Change.CAPACITY);
        var newSameTick=cap.offer(a,conn,new Token(trial,MAX_SHARED_KEYS),Post.SECOND,Value.B,MAX_SHARED_KEYS,MAX_SHARED_KEYS+1).orElseThrow();
        need(cap.confirm(a,conn,over,MAX_SHARED_KEYS)==Change.REFUSED);
        need(cap.confirm(a,conn,newSameTick,MAX_SHARED_KEYS)==Change.CAPACITY);
        need(shared(cap,a,conn).size()==MAX_SHARED_KEYS);
        need(cap.withdraw(a,conn,0,Post.FIRST)==Change.CHANGED);
        need(cap.confirm(a,conn,newSameTick,MAX_SHARED_KEYS+1)==Change.CHANGED);
        need(shared(cap,a,conn).size()==MAX_SHARED_KEYS);
        for(int i=1;i<MAX_CONNECTIONS;i++)need(cap.connect(id(1000+i),new Object())==Change.CHANGED);
        need(cap.connect(id(9999),new Object())==Change.CAPACITY);
        var restarted=new SharedPhaseNotes(trial);need(restarted.shared(a,conn).isEmpty());
        need(restarted.connect(a,conn)==Change.CHANGED&&shared(restarted,a,conn).isEmpty()); // no historical persistence
        System.out.println("SharedPhaseNotes: "+checks+" checks passed (offline synthetic)");
    }
}
