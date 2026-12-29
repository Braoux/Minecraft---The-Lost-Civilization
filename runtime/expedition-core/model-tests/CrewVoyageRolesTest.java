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
    private static void confirmAll(CrewVoyageRoles v){confirmAll(v,100);}
    private static void clear(CrewVoyageRoles v,long tick){
        var result=v.observeOperationalClearance(f(v),Set.of(),tick);
        check(result==APPLIED||result==DUPLICATE);
    }
    private static void confirmAll(CrewVoyageRoles v,long tick){
        clear(v,tick);
        for(var e:v.snapshot().owners().entrySet())
            check(v.setReadiness(f(v),e.getValue(),e.getKey(),true,tick)==APPLIED);
        clear(v,tick); // final vote changed fence, refresh exact final scope
    }
    private static void check(boolean yes){checks++;if(!yes)throw new AssertionError("check "+checks);}
    private static CrewVoyageRoles.Fence f(CrewVoyageRoles v){return v.snapshot().fence();}
    private static CrewVoyageRoles team(){
        var v=fresh(TEAM);check(v.observe(f(v),CREW,true)==APPLIED);
        check(v.claim(f(v),A,DRIVER)==APPLIED);check(v.claim(f(v),B,ENGINEER)==APPLIED);
        check(v.claim(f(v),C,NAVIGATION)==APPLIED);check(v.claim(f(v),D,OPERATIONS)==APPLIED);
        confirmAll(v);check(v.beginOrResume(f(v),100)==APPLIED);clear(v,100);return v;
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
    private static void readiness(){
        var v=fresh(TEAM);
        check(v.observe(f(v),CREW,true)==APPLIED);
        check(v.claim(f(v),A,DRIVER)==APPLIED);
        check(v.setReadiness(f(v),A,DRIVER,true,10)==REFUSED); // incomplete team
        check(v.claim(f(v),B,ENGINEER)==APPLIED);
        check(v.claim(f(v),C,NAVIGATION)==APPLIED);
        check(v.claim(f(v),D,OPERATIONS)==APPLIED);
        var pre=f(v);
        check(v.beginOrResume(pre,100)==REFUSED);
        check(v.setReadiness(pre,E,DRIVER,true,100)==REFUSED);
        check(v.setReadiness(pre,A,ENGINEER,true,100)==REFUSED);
        check(v.setReadiness(pre,A,DRIVER,true,100)==REFUSED); // no operational clearance
        clear(v,100);pre=f(v);
        check(v.setReadiness(pre,A,DRIVER,true,100)==APPLIED);
        check(v.setReadiness(pre,B,ENGINEER,true,100)==REFUSED); // old prompt
        check(v.setReadiness(f(v),B,ENGINEER,true,100)==APPLIED);
        check(v.setReadiness(f(v),C,NAVIGATION,true,100)==APPLIED);
        check(v.beginOrResume(f(v),100)==REFUSED);
        check(v.setReadiness(f(v),D,OPERATIONS,true,100)==APPLIED);
        check(v.snapshot().phase()==PREPARATION); // no automatic start
        long expired=100+CrewVoyageRoles.READY_TICKS+1;
        check(v.beginOrResume(f(v),expired)==REFUSED); // failure still advances high-water
        var beforeRollback=f(v);
        check(v.beginOrResume(beforeRollback,expired-1)==REFUSED); // cannot resurrect expired votes
        check(!beforeRollback.equals(f(v))); // observed backwards clock invalidates old prompts
        check(v.setReadiness(f(v),A,DRIVER,true,expired-1)==REFUSED);
        check(v.beginOrResume(f(v),expired)==REFUSED); // discarded all old votes
        confirmAll(v,expired);
        long now=expired+1;
        check(v.setReadiness(f(v),A,DRIVER,false,now)==APPLIED);
        check(v.beginOrResume(f(v),now-1)==REFUSED); // withdrawal recorded watermark
        check(v.beginOrResume(f(v),now)==REFUSED);
        confirmAll(v,now);
        check(v.offerExchange(f(v),A,DRIVER,ENGINEER)==APPLIED);
        check(v.beginOrResume(f(v),now)==REFUSED);
        check(v.setReadiness(f(v),A,DRIVER,true,now)==REFUSED); // pending exchange
        var pending=f(v);
        check(v.invalidateReadiness(pending)==APPLIED); // empty readiness, but exchange/prompt pending
        check(v.pendingExchange().isEmpty());
        check(v.cancelExchange(pending,A)==REFUSED);
        check(v.setReadiness(pending,A,DRIVER,true,now)==REFUSED);
        var emptyPrompt=f(v);
        check(v.invalidateReadiness(emptyPrompt)==APPLIED); // even empty with no exchange
        check(v.setReadiness(emptyPrompt,A,DRIVER,true,now)==REFUSED); // same UUID discontinuity
        check(v.beginOrResume(f(v),now-1)==REFUSED); // watermark survives change and invalidation
        check(v.beginOrResume(f(v),now)==REFUSED);
        confirmAll(v,now);
        var invalidated=f(v);
        check(v.invalidateReadiness(invalidated)==APPLIED);
        check(v.invalidateReadiness(invalidated)==REFUSED);
        check(v.beginOrResume(f(v),now)==REFUSED); // same UUID set, new connection authority
        confirmAll(v,now);
        check(v.observe(f(v),CREW,false)==APPLIED);
        check(v.observe(f(v),CREW,true)==APPLIED);
        check(v.beginOrResume(f(v),now)==REFUSED); // no ABA resurrection
        confirmAll(v,now);
        now+=CrewVoyageRoles.READY_TICKS;
        check(v.beginOrResume(f(v),now)==REFUSED); // clearance must be same tick
        clear(v,now);
        check(v.beginOrResume(f(v),now)==APPLIED); // inclusive exact expiry boundary
        check(v.setReadiness(f(v),B,ENGINEER,false,now)==REFUSED);
        check(v.pauseCredited(f(v),B,ENGINEER)==APPLIED);
        check(v.beginOrResume(f(v),now-1)==REFUSED); // watermark through active/pause
        check(v.beginOrResume(f(v),now)==REFUSED); // new vote after pause
        confirmAll(v,now);
        check(v.observe(f(v),Set.of(A,B,C),true)==APPLIED);
        check(v.observe(f(v),CREW,true)==APPLIED);
        check(v.claim(f(v),D,OPERATIONS)==APPLIED);
        check(v.beginOrResume(f(v),now)==REFUSED);
        confirmAll(v,now);
        check(v.beginOrResume(f(v),now)==APPLIED);
    }
    private static void operationalInterlock(){
        var v=team();
        check(v.observeContribution(f(v),A,DRIVER,id(900),100)==APPLIED);
        var active=f(v);
        check(v.observeOperationalBlockers(active,Set.of(CrewVoyageRoles.OperationalBlocker.RESOURCE),101)==APPLIED);
        check(v.snapshot().phase()==PAUSED_UNCREDITED&&v.snapshot().operationalState()==CrewVoyageRoles.OperationalState.INHIBITED);
        check(v.snapshot().owners().size()==4&&v.snapshot().observedRoles().equals(Set.of(DRIVER)));
        check(v.observeContribution(f(v),B,ENGINEER,id(901),101)==REFUSED);
        check(v.modelComplete(f(v),true,101)==REFUSED);
        check(v.observeOperationalClearance(active,Set.of(CrewVoyageRoles.OperationalBlocker.RESOURCE),101)==REFUSED); // stale callback
        check(v.setReadiness(f(v),A,DRIVER,true,101)==REFUSED);
        check(v.observeOperationalBlockers(f(v),Set.of(CrewVoyageRoles.OperationalBlocker.PROPULSION),102)==APPLIED);
        check(v.observeOperationalBlockers(f(v),Set.of(CrewVoyageRoles.OperationalBlocker.PROPULSION),102)==DUPLICATE);
        check(v.observeOperationalClearance(f(v),Set.of(CrewVoyageRoles.OperationalBlocker.RESOURCE),102)==REFUSED); // not all repaired
        check(v.snapshot().operationalState()==CrewVoyageRoles.OperationalState.UNVERIFIED);
        check(v.observeOperationalBlockers(f(v),Set.of(),103)==REFUSED); // empty not cleared
        check(v.observeOperationalClearance(f(v),Set.of(),103)==REFUSED); // unknown retains latched blockers
        check(v.observeOperationalClearance(f(v),Set.of(CrewVoyageRoles.OperationalBlocker.RESOURCE,CrewVoyageRoles.OperationalBlocker.PROPULSION),104)==APPLIED);
        check(v.snapshot().phase()==PAUSED_UNCREDITED); // no automatic resume
        check(v.beginOrResume(f(v),104)==REFUSED); // fresh confirmations still needed
        confirmAll(v,104);
        check(v.beginOrResume(f(v),105)==REFUSED); // stale clearance not sufficient
        clear(v,105);check(v.beginOrResume(f(v),105)==APPLIED);clear(v,105);
        check(v.observeContribution(f(v),A,DRIVER,id(900),105)==DUPLICATE); // historic contribution retained
        check(v.invalidateOperationalEvidence(f(v),106)==APPLIED);
        check(v.snapshot().phase()==PAUSED_UNCREDITED&&v.snapshot().operationalState()==CrewVoyageRoles.OperationalState.UNVERIFIED);
        var checkpoint=v.checkpoint(f(v)).orElseThrow();
        var recovered=CrewVoyageRoles.recover(v.snapshot().fence().session(),v.snapshot().fence().vehicle(),checkpoint);
        check(recovered.snapshot().operationalState()==CrewVoyageRoles.OperationalState.UNVERIFIED);
        check(v.observeOperationalClearance(f(v),Set.of(),105)==REFUSED); // clock rollback
        check(v.observeOperationalClearance(f(v),Set.of(),106)==APPLIED);
        confirmAll(v,106);check(v.beginOrResume(f(v),106)==APPLIED);
        var practice=fresh(PRACTICE);
        check(practice.observeOperationalClearance(f(practice),Set.of(),100)==REFUSED);
    }
    private static void freshOperationalCredit(){
        var v=team();
        // team() refreshes once after start; later owner tick must first refresh again.
        check(v.observeContribution(f(v),A,DRIVER,id(920),101)==REFUSED);
        check(v.snapshot().phase()==ACTIVE&&v.snapshot().observedRoles().isEmpty());
        clear(v,101);
        check(v.observeContribution(f(v),A,DRIVER,id(920),101)==APPLIED);
        check(v.observeContribution(f(v),B,ENGINEER,id(921),101)==APPLIED);
        check(v.observeContribution(f(v),C,NAVIGATION,id(922),101)==APPLIED);
        check(v.observeContribution(f(v),D,OPERATIONS,id(923),101)==APPLIED);
        check(v.modelComplete(f(v),true,102)==REFUSED); // standing CLEARED not enough even at arrival
        check(v.observeContribution(f(v),A,DRIVER,id(920),102)==REFUSED); // duplicate too, no fresh tick
        check(v.snapshot().phase()==ACTIVE);
        // Same-tick role change invalidates fence clearance even if role is
        // exchanged back and all four historical contributors still match.
        check(v.offerExchange(f(v),B,ENGINEER,NAVIGATION)==APPLIED);
        check(v.acceptExchange(f(v),C)==APPLIED);
        check(v.observeContribution(f(v),B,NAVIGATION,id(924),102)==REFUSED);
        check(v.modelComplete(f(v),true,102)==REFUSED);
        clear(v,102);
        check(v.observeContribution(f(v),B,NAVIGATION,id(924),102)==APPLIED);
        check(v.modelComplete(f(v),true,102)==APPLIED);

        var badClock=team();
        check(badClock.observeContribution(f(badClock),A,DRIVER,id(930),101)==REFUSED);
        check(badClock.observeContribution(f(badClock),A,DRIVER,id(930),100)==REFUSED);
        check(badClock.snapshot().phase()==PAUSED_UNCREDITED&&badClock.snapshot().operationalState()==CrewVoyageRoles.OperationalState.UNVERIFIED);
        check(badClock.snapshot().observedRoles().isEmpty());
        clear(badClock,101);confirmAll(badClock,101);check(badClock.beginOrResume(f(badClock),101)==APPLIED);
        check(badClock.observeContribution(f(badClock),A,DRIVER,id(930),101)==REFUSED); // same tick but begin changed fence
        clear(badClock,101);check(badClock.observeContribution(f(badClock),A,DRIVER,id(930),101)==APPLIED);
        check(badClock.invalidateOperationalEvidence(f(badClock),102)==APPLIED);
        check(badClock.modelComplete(f(badClock),true,102)==REFUSED);
        check(badClock.observeContribution(f(badClock),B,ENGINEER,id(931),102)==REFUSED);
        var terminal=team();
        check(terminal.observeContribution(f(terminal),A,DRIVER,id(940),100)==APPLIED);
        check(terminal.observeContribution(f(terminal),B,ENGINEER,id(941),100)==APPLIED);
        check(terminal.observeContribution(f(terminal),C,NAVIGATION,id(942),100)==APPLIED);
        check(terminal.observeContribution(f(terminal),D,OPERATIONS,id(943),100)==APPLIED);
        check(terminal.modelComplete(f(terminal),true,101)==REFUSED);
        check(terminal.modelComplete(f(terminal),true,100)==REFUSED);
        check(terminal.snapshot().phase()==PAUSED_UNCREDITED&&terminal.snapshot().observedRoles().size()==4);

    }
    private static void readinessClearanceFence(){
        var v=fresh(TEAM);
        check(v.observe(f(v),CREW,true)==APPLIED);
        check(v.claim(f(v),A,DRIVER)==APPLIED&&v.claim(f(v),B,ENGINEER)==APPLIED);
        check(v.claim(f(v),C,NAVIGATION)==APPLIED&&v.claim(f(v),D,OPERATIONS)==APPLIED);
        clear(v,100);
        for(var e:v.snapshot().owners().entrySet())check(v.setReadiness(f(v),e.getValue(),e.getKey(),true,100)==APPLIED);
        check(v.beginOrResume(f(v),100)==REFUSED); // old clearance, four current votes
        clear(v,100);
        var beforeDuplicate=f(v);
        check(v.setReadiness(beforeDuplicate,A,DRIVER,true,100)==DUPLICATE&&f(v).equals(beforeDuplicate));
        check(v.setReadiness(f(v),A,DRIVER,false,100)==APPLIED);
        check(v.beginOrResume(f(v),100)==REFUSED);
        check(v.setReadiness(f(v),A,DRIVER,true,100)==APPLIED);
        check(v.beginOrResume(f(v),100)==REFUSED); // new vote still needs fresh exact-fence clearance
        clear(v,100);
        var freshFence=f(v);
        check(v.setReadiness(freshFence,A,DRIVER,true,100)==DUPLICATE&&f(v).equals(freshFence));
        check(v.beginOrResume(f(v),100)==APPLIED); // others retained; duplicate didn't invalidate

        var expired=fresh(TEAM);
        check(expired.observe(f(expired),CREW,true)==APPLIED);
        check(expired.claim(f(expired),A,DRIVER)==APPLIED&&expired.claim(f(expired),B,ENGINEER)==APPLIED);
        check(expired.claim(f(expired),C,NAVIGATION)==APPLIED&&expired.claim(f(expired),D,OPERATIONS)==APPLIED);
        confirmAll(expired,100);
        long late=100+CrewVoyageRoles.READY_TICKS+1;
        clear(expired,late);
        check(expired.beginOrResume(f(expired),late)==REFUSED); // fresh clearance, expired votes
        confirmAll(expired,late);
        check(expired.beginOrResume(f(expired),late)==APPLIED);
    }
    public static void main(String[] args) throws Exception {
        concurrentClaim();readiness();operationalInterlock();freshOperationalCredit();readinessClearanceFence();
        var v=team();var start=f(v);
        check(v.claim(f(v),A,ENGINEER)==REFUSED);check(v.release(f(v),A,ENGINEER)==REFUSED);
        check(v.claim(f(v),E,ENGINEER)==REFUSED);
        check(v.observeContribution(f(v),A,DRIVER,id(101),100)==APPLIED);
        check(v.observeContribution(f(v),A,DRIVER,id(101),100)==DUPLICATE);
        check(v.observeContribution(f(v),B,ENGINEER,id(101),100)==DUPLICATE);
        check(v.observeContribution(f(v),E,ENGINEER,id(102),100)==REFUSED);
        check(v.snapshot().observedRoles().equals(Set.of(DRIVER))&&v.snapshot().distinctContributors()==1);
        check(v.offerExchange(f(v),A,DRIVER,ENGINEER)==APPLIED);
        var offered=f(v);check(v.snapshot().owners().get(DRIVER).equals(A));
        check(v.acceptExchange(offered,A)==REFUSED);check(v.acceptExchange(offered,E)==REFUSED);
        check(v.acceptExchange(start,B)==REFUSED);check(v.acceptExchange(offered,B)==APPLIED);
        check(v.acceptExchange(offered,B)==REFUSED);
        check(v.snapshot().owners().get(DRIVER).equals(B)&&v.snapshot().owners().get(ENGINEER).equals(A));
        check(v.observeContribution(start,A,DRIVER,id(102),100)==REFUSED);
        clear(v,100);check(v.observeContribution(f(v),A,ENGINEER,id(101),100)==DUPLICATE);
        check(v.observeContribution(f(v),A,ENGINEER,id(102),100)==APPLIED);
        check(v.observeContribution(f(v),C,NAVIGATION,id(103),100)==APPLIED);
        check(v.observeContribution(f(v),D,OPERATIONS,id(104),100)==APPLIED);
        check(v.snapshot().observedRoles().size()==4&&v.snapshot().distinctContributors()==3);
        var beforeRead=v.snapshot();
        check(v.complementaryRecordForHolder(f(v),A).orElseThrow()==false);
        check(v.complementaryRecordForHolder(f(v),E).isEmpty());
        check(v.complementaryRecordForHolder(start,A).isEmpty());
        check(v.snapshot().equals(beforeRead));
        check(v.modelComplete(f(v),true,100)==REFUSED); // four roles, only three contributors
        check(v.observeContribution(f(v),B,DRIVER,id(105),100)==APPLIED);
        check(v.complementaryRecordForHolder(f(v),A).orElseThrow());
        check(v.modelComplete(f(v),false,100)==REFUSED); // no independent arrival observation
        check(v.modelComplete(f(v),true,100)==APPLIED); // matching B driver, A engineer, C/D remain
        check(v.snapshot().phase()==MODEL_COMPLETE && v.modelComplete(f(v),true,100)==REFUSED);
        check(v.complementaryRecordForHolder(f(v),A).isEmpty());
        check(v.observeContribution(f(v),B,DRIVER,id(106),100)==REFUSED);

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
        check(w.observeContribution(f(w),B,ENGINEER,id(200),100)==REFUSED);
        check(w.beginOrResume(f(w),100)==REFUSED);
        check(w.observe(f(w),CREW,true)==APPLIED); // actual new presence, no role restoration
        check(!w.snapshot().owners().containsKey(NAVIGATION));
        check(w.beginOrResume(f(w),100)==REFUSED);check(w.claim(f(w),C,NAVIGATION)==APPLIED);
        confirmAll(w);check(w.beginOrResume(f(w),100)==APPLIED);
        check(w.offerExchange(f(w),B,ENGINEER,NAVIGATION)==APPLIED);
        check(w.acceptExchange(f(w),C)==APPLIED);
        check(w.snapshot().owners().get(ENGINEER).equals(C));
        check(w.release(f(w),C,ENGINEER)==APPLIED&&w.snapshot().phase()==PAUSED_UNCREDITED);
        check(w.claim(f(w),C,ENGINEER)==APPLIED);confirmAll(w);check(w.beginOrResume(f(w),100)==APPLIED);
        check(w.observe(f(w),Set.of(B,C,D),false)==APPLIED); // driver disconnect while moving
        check(w.snapshot().phase()==PAUSED_UNCREDITED&&!w.snapshot().owners().containsKey(DRIVER));
        check(w.observe(f(w),CREW,false)==APPLIED);check(w.claim(f(w),A,DRIVER)==REFUSED);
        check(w.observe(f(w),CREW,true)==APPLIED);check(w.claim(f(w),A,DRIVER)==APPLIED);
        confirmAll(w);check(w.beginOrResume(f(w),100)==APPLIED);
        check(w.observe(f(w),null,true)==REFUSED&&w.snapshot().owners().isEmpty()&&w.snapshot().phase()==PAUSED_UNCREDITED);

        // Preserve evidence through voluntary handoff/disconnect, while never assigning
        // a rejoined actor's old role implicitly or accepting an old event again.
        var retained=team();check(retained.observeContribution(f(retained),A,DRIVER,id(401),100)==APPLIED);
        var old=f(retained);check(retained.observe(f(retained),Set.of(B,C,D),false)==APPLIED);
        check(retained.observe(f(retained),CREW,true)==APPLIED);check(retained.claim(f(retained),A,DRIVER)==APPLIED);
        confirmAll(retained);check(retained.beginOrResume(f(retained),100)==APPLIED);
        check(retained.observeContribution(old,A,DRIVER,id(402),100)==REFUSED);
        clear(retained,100);check(retained.observeContribution(f(retained),A,DRIVER,id(401),100)==DUPLICATE);
        check(retained.snapshot().observedRoles().equals(Set.of(DRIVER)));
        // Four distinct historical contributors but a three-person matching: A did
        // only driver and engineer, B/C both navigation, D operations.
        var hall=team();check(hall.observeContribution(f(hall),A,DRIVER,id(410),100)==APPLIED);
        check(hall.offerExchange(f(hall),A,DRIVER,ENGINEER)==APPLIED);check(hall.acceptExchange(f(hall),B)==APPLIED);
        clear(hall,100);check(hall.observeContribution(f(hall),A,ENGINEER,id(411),100)==APPLIED);
        check(hall.observeContribution(f(hall),C,NAVIGATION,id(412),100)==APPLIED);
        check(hall.offerExchange(f(hall),B,DRIVER,NAVIGATION)==APPLIED);check(hall.acceptExchange(f(hall),C)==APPLIED);
        clear(hall,100);check(hall.observeContribution(f(hall),B,NAVIGATION,id(413),100)==APPLIED);
        check(hall.observeContribution(f(hall),D,OPERATIONS,id(414),100)==APPLIED);
        check(hall.snapshot().observedRoles().size()==4&&hall.snapshot().distinctContributors()==4);
        check(hall.modelComplete(f(hall),true,100)==REFUSED);
        check(hall.observeContribution(f(hall),C,DRIVER,id(415),100)==APPLIED);
        check(hall.modelComplete(f(hall),true,100)==APPLIED);

        var solo=fresh(PRACTICE);check(solo.observe(f(solo),Set.of(A),true)==APPLIED);
        for(var role:CrewVoyageRoles.Role.values()){
            check(solo.claim(f(solo),A,role)==APPLIED);check(solo.beginOrResume(f(solo),100)==REFUSED);
            check(solo.observeContribution(f(solo),A,role,id(500+role.ordinal()),100)==REFUSED);
            check(solo.release(f(solo),A,role)==APPLIED);
        }
        check(solo.modelComplete(f(solo),true,100)==REFUSED);check(solo.snapshot().observedRoles().isEmpty());
        var cap=team();for(int i=0;i<CrewVoyageRoles.MAX_OBSERVATIONS;i++) check(cap.observeContribution(f(cap),A,DRIVER,id(10000+i),100)==APPLIED);
        check(cap.observeContribution(f(cap),A,DRIVER,id(10000),100)==DUPLICATE);
        check(cap.observeContribution(f(cap),A,DRIVER,id(99999),100)==REFUSED);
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
