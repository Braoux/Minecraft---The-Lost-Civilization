package fr.tlc.expedition.core;
import java.util.UUID;
import static fr.tlc.expedition.core.SharedPhaseNotes.*;
import static fr.tlc.expedition.core.TrialClock.*;
public final class ScopedAudienceProof {
    static int checks;
    static void yes(boolean condition){if(!condition)throw new AssertionError();checks++;}
    public static void main(String[] args){
        var trial=new UUID(1,1);var id=new UUID(2,2);
        var r1=new AudienceStamp(trial,id,1);var r2=new AudienceStamp(trial,id,2);
        var fence=new AudienceRevisionFence(trial);
        yes(fence.observe(r1).isPresent()&&fence.observe(r2).isPresent()&&fence.observe(r1).isEmpty());
        yes(fence.observe(r2).isPresent()&&fence.observe(new AudienceStamp(new UUID(999,999),id,100)).isEmpty());
        for(int i=1;i<AudienceRevisionFence.MAX_AUDIENCES;i++)
            yes(fence.observe(new AudienceStamp(trial,new UUID(0,i),0)).isPresent());
        yes(fence.observe(new AudienceStamp(trial,new UUID(0,9999),0)).isEmpty());
        yes(fence.observe(r1).isEmpty()&&fence.observe(r2).isPresent());
        var a=new UUID(10,1);var b=new UUID(10,2);var x=new Object();var y=new Object();var z=new Object();
        var m=new SharedPhaseNotes(trial);
        yes(m.connect(a,x)==Change.CHANGED&&m.connect(b,y)==Change.CHANGED);
        var token=new Token(trial,0);
        var old=m.offer(a,x,token,Post.FIRST,Value.A,5,0,r1).orElseThrow();
        var p=m.preview(a,x,old,r1,5).orElseThrow();
        yes(p.projection().value()==Value.A&&p.projection().audience().equals(r1));
        yes(m.sharedScoped(b,y,r1).orElseThrow().isEmpty());
        yes(m.confirm(a,x,old,6)==Change.REFUSED);
        yes(m.confirmScoped(a,x,old,r1,6)==Change.REFUSED);
        yes(!m.markPresented(a,y,old,p,r1,6)&&!m.markPresented(a,x,old,p,r2,6));
        yes(m.markPresented(a,x,old,p,r1,6)&&m.confirmScoped(a,x,old,r1,6)==Change.REFUSED);
        yes(m.confirmScoped(a,x,old,r2,7)==Change.REFUSED&&m.confirmScoped(a,x,old,r1,7)==Change.CHANGED);
        yes(m.shared(b,y).orElseThrow().isEmpty()&&m.sharedScoped(b,y,r2).orElseThrow().isEmpty());
        yes(m.sharedScoped(b,y,r1).orElseThrow().size()==1);
        var pending=m.offer(a,x,token,Post.SECOND,Value.B,8,1,r1).orElseThrow();
        var receipt=m.preview(a,x,pending,r1,8).orElseThrow();
        m.reconcileAudience(a,x,null,9);
        yes(!m.markPresented(a,x,pending,receipt,r1,10));
        yes(m.sharedScoped(b,y,r1).orElseThrow().size()==1);
        var fresh=m.offer(a,x,token,Post.SECOND,Value.B,11,2,r2).orElseThrow();
        yes(!m.markPresented(a,x,fresh,receipt,r2,11));
        var freshView=m.preview(a,x,fresh,r2,11).orElseThrow();
        yes(m.markPresented(a,x,fresh,freshView,r2,11)&&m.confirmScoped(a,x,fresh,r2,12)==Change.CHANGED);
        yes(m.sharedScoped(b,y,r2).orElseThrow().getFirst().first().isEmpty());
        yes(m.sharedScoped(b,y,r1).orElseThrow().getFirst().second().isEmpty());
        var exp=m.offer(a,x,token,Post.FIRST,Value.A,20,3,r2).orElseThrow();
        yes(m.preview(a,x,exp,r2,1220).isPresent()&&m.preview(a,x,exp,r2,1221).isEmpty());
        yes(m.confirmScoped(a,x,exp,r2,1221)==Change.EXPIRED);
        var stale=m.offer(a,x,token,Post.FIRST,Value.A,1222,4,r2).orElseThrow();
        var staleView=m.preview(a,x,stale,r2,1222).orElseThrow();
        yes(m.disconnect(a,x)==Change.CHANGED&&m.connect(a,z)==Change.CHANGED);
        yes(!m.markPresented(a,z,stale,staleView,r2,1223));
        yes(m.forget(a,z)==Change.CHANGED&&m.sharedScoped(b,y,r1).orElseThrow().isEmpty()
            &&m.sharedScoped(b,y,r2).orElseThrow().isEmpty());

        var coord=new PhaseObservationCoordinator(trial,2);
        coord.connect(a,x);coord.advance(new Frame(0,Value.A,Value.B));
        coord.advance(new Frame(1,Value.A,Value.B));
        var caught=coord.captureScoped(a,x,Post.FIRST,Value.A,1,r1).offer().orElseThrow();
        var foreign=new AudienceStamp(new UUID(999,999),id,1);
        yes(coord.captureScoped(a,x,Post.SECOND,Value.UNKNOWN,1,foreign).status()==PhaseObservationCoordinator.Status.REFUSED);
        var view=coord.previewScoped(a,x,caught,r1,1).orElseThrow();
        yes(coord.markPresentedScoped(a,x,caught,view,r1,1));
        coord.advance(new Frame(1,Value.UNKNOWN,Value.UNKNOWN));
        coord.advance(new Frame(2,Value.A,Value.B));
        yes(coord.confirmScoped(a,x,caught,r1,2)==Change.REFUSED);
        System.out.println("ScopedAudienceProof PASS "+checks+" checks");
    }
}
