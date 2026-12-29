package fr.tlc.expedition.core;

import java.util.HashSet;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.atomic.AtomicReference;
import static fr.tlc.expedition.core.CrewVoyageRoles.Mode.*;
import static fr.tlc.expedition.core.CrewVoyageRoles.Phase.*;
import static fr.tlc.expedition.core.CrewVoyageRoles.Result.*;
import static fr.tlc.expedition.core.CrewVoyageRoles.Role.*;

/** Synthetic UUIDs and assumed observations only: no game/native actors. */
public final class CrewVoyageRolesTest {
    private static int checks;
    private static UUID id(long x){return new UUID(0,x);}
    private static final UUID A=id(1),B=id(2),C=id(3),D=id(4),E=id(5);
    private static final Set<UUID> CREW=Set.of(A,B,C,D);
    private static CrewVoyageRoles fresh(CrewVoyageRoles.Mode mode){return new CrewVoyageRoles(id(50),id(60),mode);}
    private static void check(boolean yes){checks++;if(!yes)throw new AssertionError("check "+checks);}
    private static CrewVoyageRoles.Fence f(CrewVoyageRoles v){return v.snapshot().fence();}
    private static CrewVoyageRoles team(){
        var v=fresh(TEAM);check(v.observe(f(v),CREW,true)==APPLIED);
        check(v.claim(f(v),A,DRIVER)==APPLIED);check(v.claim(f(v),B,ENGINEER)==APPLIED);
        check(v.claim(f(v),C,NAVIGATION)==APPLIED);check(v.claim(f(v),D,OPERATIONS)==APPLIED);
        check(v.beginOrResume(f(v))==APPLIED);return v;
    }
    private static void concurrentClaim() throws Exception {
        var v=fresh(TEAM);check(v.observe(f(v),CREW,true)==APPLIED);
        var stamp=f(v);var ready=new CountDownLatch(2);var go=new CountDownLatch(1);
        var left=new AtomicReference<CrewVoyageRoles.Result>();var right=new AtomicReference<CrewVoyageRoles.Result>();
        Thread a=new Thread(()->{try{ready.countDown();go.await();left.set(v.claim(stamp,A,DRIVER));}catch(InterruptedException ex){throw new AssertionError();}});
        Thread b=new Thread(()->{try{ready.countDown();go.await();right.set(v.claim(stamp,B,DRIVER));}catch(InterruptedException ex){throw new AssertionError();}});
        a.start();b.start();ready.await();go.countDown();a.join();b.join();
        check((left.get()==APPLIED&&right.get()==REFUSED)||(right.get()==APPLIED&&left.get()==REFUSED));
        check(v.snapshot().owners().size()==1&&f(v).revision()==stamp.revision()+1);
        check(v.claim(stamp,C,NAVIGATION)==REFUSED);
    }
    public static void main(String[] args) throws Exception {
        concurrentClaim();
        var v=team();var start=f(v);
        check(v.claim(f(v),A,ENGINEER)==REFUSED);check(v.release(f(v),A,ENGINEER)==REFUSED);
        check(v.claim(f(v),E,ENGINEER)==REFUSED);
        check(v.observeContribution(f(v),A,DRIVER,id(101))==APPLIED);
        check(v.observeContribution(f(v),A,DRIVER,id(101))==DUPLICATE);
        check(v.observeContribution(f(v),B,ENGINEER,id(101))==DUPLICATE);
        check(v.observeContribution(f(v),E,ENGINEER,id(102))==REFUSED);
        check(v.snapshot().observedRoles().equals(Set.of(DRIVER))&&v.snapshot().distinctContributors()==1);
        check(v.offerExchange(f(v),A,DRIVER,ENGINEER)==APPLIED);
        var offered=f(v);check(v.snapshot().owners().get(DRIVER).equals(A));
        check(v.acceptExchange(offered,A)==REFUSED);check(v.acceptExchange(offered,E)==REFUSED);
        check(v.acceptExchange(start,B)==REFUSED);check(v.acceptExchange(offered,B)==APPLIED);
        check(v.acceptExchange(offered,B)==REFUSED);
        check(v.snapshot().owners().get(DRIVER).equals(B)&&v.snapshot().owners().get(ENGINEER).equals(A));
        check(v.observeContribution(start,A,DRIVER,id(102))==REFUSED);
        check(v.observeContribution(f(v),A,ENGINEER,id(101))==DUPLICATE);
        check(v.observeContribution(f(v),A,ENGINEER,id(102))==APPLIED);
        check(v.observeContribution(f(v),C,NAVIGATION,id(103))==APPLIED);
        check(v.observeContribution(f(v),D,OPERATIONS,id(104))==APPLIED);
        check(v.snapshot().observedRoles().size()==4&&v.snapshot().distinctContributors()==3);
        var beforeRead=v.snapshot();
        check(v.complementaryRecordForHolder(f(v),A).orElseThrow()==false);
        check(v.complementaryRecordForHolder(f(v),E).isEmpty());
        check(v.complementaryRecordForHolder(start,A).isEmpty());
        check(v.snapshot().equals(beforeRead));
        check(v.modelComplete(f(v),true)==REFUSED); // four roles, only three contributors
        check(v.observeContribution(f(v),B,DRIVER,id(105))==APPLIED);
        check(v.complementaryRecordForHolder(f(v),A).orElseThrow());
        check(v.modelComplete(f(v),false)==REFUSED); // no independent arrival observation
        check(v.modelComplete(f(v),true)==APPLIED); // matching B driver, A engineer, C/D remain
        check(v.snapshot().phase()==MODEL_COMPLETE && v.modelComplete(f(v),true)==REFUSED);
        check(v.complementaryRecordForHolder(f(v),A).isEmpty());
        check(v.observeContribution(f(v),B,DRIVER,id(106))==REFUSED);

        var w=team();check(w.observe(f(w),CREW,false)==APPLIED); // moving; pilot handoff refused
        check(w.release(f(w),A,DRIVER)==REFUSED);check(w.offerExchange(f(w),A,DRIVER,ENGINEER)==REFUSED);
        check(w.offerExchange(f(w),B,ENGINEER,NAVIGATION)==APPLIED);var pending=f(w);
        check(w.offerExchange(pending,D,OPERATIONS,NAVIGATION)==REFUSED);
        check(w.acceptExchange(pending,D)==REFUSED);check(w.cancelExchange(pending,D)==REFUSED);
        check(w.cancelExchange(pending,C)==APPLIED);check(w.acceptExchange(pending,C)==REFUSED);
        check(w.offerExchange(f(w),B,ENGINEER,NAVIGATION)==APPLIED);pending=f(w);
        check(w.observe(f(w),Set.of(A,B,D),false)==APPLIED); // recipient left; revocation
        check(w.snapshot().phase()==PAUSED_UNCREDITED && !w.snapshot().owners().containsKey(NAVIGATION));
        check(w.pendingExchange().isEmpty());check(w.acceptExchange(pending,C)==REFUSED);
        check(w.complementaryRecordForHolder(f(w),B).isEmpty());
        check(w.observe(pending,CREW,true)==REFUSED); // stale rejoin cannot restore
        check(w.observeContribution(f(w),B,ENGINEER,id(200))==REFUSED);
        check(w.beginOrResume(f(w))==REFUSED);
        check(w.observe(f(w),CREW,true)==APPLIED); // actual new presence, no role restoration
        check(!w.snapshot().owners().containsKey(NAVIGATION));
        check(w.beginOrResume(f(w))==REFUSED);check(w.claim(f(w),C,NAVIGATION)==APPLIED);
        check(w.beginOrResume(f(w))==APPLIED);
        check(w.offerExchange(f(w),B,ENGINEER,NAVIGATION)==APPLIED);
        check(w.acceptExchange(f(w),C)==APPLIED);
        check(w.snapshot().owners().get(ENGINEER).equals(C));
        check(w.release(f(w),C,ENGINEER)==APPLIED&&w.snapshot().phase()==PAUSED_UNCREDITED);
        check(w.claim(f(w),C,ENGINEER)==APPLIED&&w.beginOrResume(f(w))==APPLIED);
        check(w.observe(f(w),Set.of(B,C,D),false)==APPLIED); // driver disconnect while moving
        check(w.snapshot().phase()==PAUSED_UNCREDITED&&!w.snapshot().owners().containsKey(DRIVER));
        check(w.observe(f(w),CREW,false)==APPLIED);check(w.claim(f(w),A,DRIVER)==REFUSED);
        check(w.observe(f(w),CREW,true)==APPLIED);check(w.claim(f(w),A,DRIVER)==APPLIED);
        check(w.beginOrResume(f(w))==APPLIED);
        check(w.observe(f(w),null,true)==REFUSED&&w.snapshot().owners().isEmpty()&&w.snapshot().phase()==PAUSED_UNCREDITED);

        // Preserve evidence through voluntary handoff/disconnect, while never assigning
        // a rejoined actor's old role implicitly or accepting an old event again.
        var retained=team();check(retained.observeContribution(f(retained),A,DRIVER,id(401))==APPLIED);
        var old=f(retained);check(retained.observe(f(retained),Set.of(B,C,D),false)==APPLIED);
        check(retained.observe(f(retained),CREW,true)==APPLIED);check(retained.claim(f(retained),A,DRIVER)==APPLIED);
        check(retained.beginOrResume(f(retained))==APPLIED);
        check(retained.observeContribution(old,A,DRIVER,id(402))==REFUSED);
        check(retained.observeContribution(f(retained),A,DRIVER,id(401))==DUPLICATE);
        check(retained.snapshot().observedRoles().equals(Set.of(DRIVER)));
        // Four distinct historical contributors but a three-person matching: A did
        // only driver and engineer, B/C both navigation, D operations.
        var hall=team();check(hall.observeContribution(f(hall),A,DRIVER,id(410))==APPLIED);
        check(hall.offerExchange(f(hall),A,DRIVER,ENGINEER)==APPLIED);check(hall.acceptExchange(f(hall),B)==APPLIED);
        check(hall.observeContribution(f(hall),A,ENGINEER,id(411))==APPLIED);
        check(hall.observeContribution(f(hall),C,NAVIGATION,id(412))==APPLIED);
        check(hall.offerExchange(f(hall),B,DRIVER,NAVIGATION)==APPLIED);check(hall.acceptExchange(f(hall),C)==APPLIED);
        check(hall.observeContribution(f(hall),B,NAVIGATION,id(413))==APPLIED);
        check(hall.observeContribution(f(hall),D,OPERATIONS,id(414))==APPLIED);
        check(hall.snapshot().observedRoles().size()==4&&hall.snapshot().distinctContributors()==4);
        check(hall.modelComplete(f(hall),true)==REFUSED);
        check(hall.observeContribution(f(hall),C,DRIVER,id(415))==APPLIED);
        check(hall.modelComplete(f(hall),true)==APPLIED);

        var solo=fresh(PRACTICE);check(solo.observe(f(solo),Set.of(A),true)==APPLIED);
        for(var role:CrewVoyageRoles.Role.values()){
            check(solo.claim(f(solo),A,role)==APPLIED);check(solo.beginOrResume(f(solo))==REFUSED);
            check(solo.observeContribution(f(solo),A,role,id(500+role.ordinal()))==REFUSED);
            check(solo.release(f(solo),A,role)==APPLIED);
        }
        check(solo.modelComplete(f(solo),true)==REFUSED);check(solo.snapshot().observedRoles().isEmpty());
        var cap=team();for(int i=0;i<CrewVoyageRoles.MAX_OBSERVATIONS;i++) check(cap.observeContribution(f(cap),A,DRIVER,id(10000+i))==APPLIED);
        check(cap.observeContribution(f(cap),A,DRIVER,id(10000))==DUPLICATE);
        check(cap.observeContribution(f(cap),A,DRIVER,id(99999))==REFUSED);
        check(cap.observe(f(cap),Set.of(B,C,D),false)==APPLIED); // cap cannot obstruct revocation
        var wrongVehicle=new CrewVoyageRoles.Fence(id(50),id(61),f(cap).incarnation(),f(cap).revision());
        check(cap.observe(wrongVehicle,CREW,true)==REFUSED);
        var wrongSession=new CrewVoyageRoles.Fence(id(51),id(60),f(cap).incarnation(),f(cap).revision());
        check(cap.claim(wrongSession,A,DRIVER)==REFUSED);
        var tooMany=new HashSet<UUID>();for(int i=0;i<9;i++)tooMany.add(id(800+i));
        check(cap.observe(f(cap),tooMany,true)==REFUSED&&cap.snapshot().aboard()==0);
        try{w.snapshot().owners().put(DRIVER,A);throw new AssertionError();}catch(UnsupportedOperationException ok){checks++;}
        System.out.println("CrewVoyageRolesTest passed "+checks+" synthetic checks (no game or actors)");
    }
}
