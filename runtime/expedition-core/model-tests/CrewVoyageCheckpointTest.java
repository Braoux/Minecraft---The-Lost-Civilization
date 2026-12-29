package fr.tlc.expedition.core;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HexFormat;
import java.util.Map;
import java.util.EnumMap;
import java.util.List;
import java.util.Set;
import java.util.UUID;
import static fr.tlc.expedition.core.CrewVoyageRoles.*;
import static fr.tlc.expedition.core.CrewVoyageRoles.Role.*;
import static fr.tlc.expedition.core.CrewVoyageRoles.Phase.*;
import static fr.tlc.expedition.core.CrewVoyageRoles.Result.*;

/** Synthetic observations only. CLI write/read separately exercise bytes across JVMs. */
public final class CrewVoyageCheckpointTest {
    private static int checks;
    private static UUID id(long v){return new UUID(0,v);}
    private static final UUID A=id(1),B=id(2),C=id(3),D=id(4), E=id(5);
    private static final UUID WORLD=id(100),SESSION=id(101),VEHICLE=id(102);
    private static final CrewVoyageCheckpointCodec.Scope SCOPE=new CrewVoyageCheckpointCodec.Scope(WORLD,SESSION,VEHICLE);
    private static final Set<UUID> CREW=Set.of(A,B,C,D);
    private static final UUID[] ACTORS={A,B,C,D};
    private static Fence f(CrewVoyageRoles v){return v.snapshot().fence();}
    private static void confirmAll(CrewVoyageRoles v){
        var clear=v.observeOperationalClearance(f(v),Set.of(),100);
        check(clear==APPLIED||clear==DUPLICATE);
        for(var e:v.snapshot().owners().entrySet())
            check(v.setReadiness(f(v),e.getValue(),e.getKey(),true,100)==APPLIED);
        check(v.observeOperationalClearance(f(v),Set.of(),100)==DUPLICATE); // synthetic refresh after final vote
    }
    private static void check(boolean b){checks++;if(!b)throw new AssertionError("checkpoint check "+checks);}
    private static CrewVoyageRoles fresh(Mode mode){return new CrewVoyageRoles(SESSION,VEHICLE,mode);}
    private static void claimTeam(CrewVoyageRoles v){
        check(v.observe(f(v),CREW,true)==APPLIED);
        for(int i=0;i<4;i++)check(v.claim(f(v),ACTORS[i],Role.values()[i])==APPLIED);
        confirmAll(v);check(v.beginOrResume(f(v),100)==APPLIED);
        check(v.observeOperationalClearance(f(v),Set.of(),100)==DUPLICATE); // fresh synthetic credit after fence change
    }
    private static CrewVoyageRoles credited(){
        var v=fresh(Mode.TEAM);claimTeam(v);
        for(int i=0;i<4;i++)check(v.observeContribution(f(v),ACTORS[i],Role.values()[i],id(200+i),100)==APPLIED);
        return v;
    }
    private static Checkpoint sampleCheckpoint(){
        var v=credited();return v.checkpoint(f(v)).orElseThrow();
    }
    private interface Operation {void run()throws Exception;}
    private static void refused(Operation op)throws Exception{
        checks++;try{op.run();throw new AssertionError("unexpected accepted checkpoint");}
        catch(IOException|IllegalArgumentException|NullPointerException expected){}
    }
    private static byte[] resign(byte[] raw)throws Exception{
        int end=raw.length-32;
        var digest=MessageDigest.getInstance("SHA-256").digest(Arrays.copyOf(raw,end));
        System.arraycopy(digest,0,raw,end,32);return raw;
    }
    private static void checkRecovery(Checkpoint c){
        var r=CrewVoyageRoles.recover(SESSION,VEHICLE,c);
        check(r.snapshot().phase()==PAUSED_UNCREDITED&&!r.snapshot().safe()
            &&r.snapshot().owners().isEmpty()&&r.snapshot().aboard()==0&&r.pendingExchange().isEmpty()
            &&r.snapshot().operationalState()==CrewVoyageRoles.OperationalState.UNVERIFIED);
        check(r.snapshot().observedRoles().size()==4&&r.snapshot().distinctContributors()==4);
        check(r.beginOrResume(f(r),100)==REFUSED&&r.modelComplete(f(r),true,100)==REFUSED);
        check(r.observe(f(r),Set.of(A,B,C),true)==APPLIED);
        check(r.claim(f(r),A,DRIVER)==APPLIED&&r.claim(f(r),B,ENGINEER)==APPLIED
            &&r.claim(f(r),C,NAVIGATION)==APPLIED);
        check(r.beginOrResume(f(r),100)==REFUSED&&r.modelComplete(f(r),true,100)==REFUSED);
        check(r.observe(f(r),CREW,false)==APPLIED);
        check(r.claim(f(r),D,OPERATIONS)==APPLIED&&r.beginOrResume(f(r),100)==REFUSED);
        check(r.observe(f(r),CREW,true)==APPLIED);confirmAll(r);check(r.beginOrResume(f(r),100)==APPLIED);
        check(r.observeOperationalClearance(f(r),Set.of(),100)==DUPLICATE);
        for(int i=0;i<4;i++)check(r.observeContribution(f(r),ACTORS[i],Role.values()[i],id(200+i),100)==DUPLICATE);
        check(r.modelComplete(f(r),false,100)==REFUSED);
        check(r.modelComplete(f(r),true,100)==APPLIED); // synthetic arrival only, no campaign effect
        check(r.checkpoint(f(r)).isEmpty());
    }
    private static void codecTests()throws Exception{
        var v=credited();var cp=v.checkpoint(f(v)).orElseThrow();
        var raw=CrewVoyageCheckpointCodec.encode(SCOPE,cp);
        check(raw.length==224&&Arrays.equals(raw,CrewVoyageCheckpointCodec.encode(SCOPE,cp)));
        check(HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(raw))
            .equals("a8f436a71b3c5231849adda9aa6ad0ba1689682277b389ae38a3a1b37d0b80b3")); // old v1 golden bytes
        check(CrewVoyageCheckpointCodec.decode(SCOPE,raw).equals(cp));
        for(var scope:List.of(new CrewVoyageCheckpointCodec.Scope(E,SESSION,VEHICLE),
                new CrewVoyageCheckpointCodec.Scope(WORLD,E,VEHICLE),
                new CrewVoyageCheckpointCodec.Scope(WORLD,SESSION,E)))
            refused(()->CrewVoyageCheckpointCodec.decode(scope,raw));
        refused(()->CrewVoyageCheckpointCodec.encode(new CrewVoyageCheckpointCodec.Scope(WORLD,E,VEHICLE),cp));
        refused(()->CrewVoyageCheckpointCodec.decode(SCOPE,null));
        refused(()->CrewVoyageCheckpointCodec.decode(SCOPE,Arrays.copyOf(raw,raw.length-1)));
        refused(()->CrewVoyageCheckpointCodec.decode(SCOPE,new byte[CrewVoyageCheckpointCodec.MAX_BYTES+1]));
        var badHash=raw.clone();badHash[20]^=1;refused(()->CrewVoyageCheckpointCodec.decode(SCOPE,badHash));
        var badMagic=raw.clone();badMagic[0]^=1;refused(()->CrewVoyageCheckpointCodec.decode(SCOPE,resign(badMagic)));
        var badVersion=raw.clone();badVersion[9]=2;refused(()->CrewVoyageCheckpointCodec.decode(SCOPE,resign(badVersion)));
        var badCount=raw.clone();badCount[58]=127;refused(()->CrewVoyageCheckpointCodec.decode(SCOPE,resign(badCount)));
        var badRole=raw.clone();badRole[60+32]=9;refused(()->CrewVoyageCheckpointCodec.decode(SCOPE,resign(badRole)));
        var repeated=raw.clone();System.arraycopy(repeated,60,repeated,60+33,16);
        refused(()->CrewVoyageCheckpointCodec.decode(SCOPE,resign(repeated)));
        var extra=Arrays.copyOf(raw,raw.length+1);refused(()->CrewVoyageCheckpointCodec.decode(SCOPE,resign(extra)));
        refused(()->CrewVoyageRoles.recover(E,VEHICLE,cp));
        refused(()->CrewVoyageRoles.recover(SESSION,E,cp));
        var duplicate=new ArrayList<>(cp.ledger());duplicate.add(cp.ledger().getFirst());
        refused(()->new Checkpoint(SESSION,VEHICLE,duplicate));
        check(cp.extendsPrior(cp)&&cp.extendsPrior(new Checkpoint(SESSION,VEHICLE,cp.ledger().subList(0,2))));
        check(!new Checkpoint(SESSION,VEHICLE,cp.ledger().subList(0,2)).extendsPrior(cp));
        check(!new Checkpoint(SESSION,E,cp.ledger()).extendsPrior(cp));
        var reversed=new ArrayList<>(cp.ledger());java.util.Collections.reverse(reversed);
        check(!new Checkpoint(SESSION,VEHICLE,reversed).extendsPrior(cp));
        try{cp.ledger().clear();throw new AssertionError("mutable ledger");}catch(UnsupportedOperationException ok){checks++;}
        checkRecovery(cp);
    }
    private static void lifecycleTests()throws Exception{
        var v=fresh(Mode.TEAM);Fence origin=f(v);check(v.checkpoint(origin).isEmpty());claimTeam(v);
        check(v.observeContribution(f(v),A,DRIVER,id(300),100)==APPLIED);
        var saved=v.checkpoint(f(v)).orElseThrow();Fence checkpointFence=f(v);
        check(v.offerExchange(f(v),A,DRIVER,ENGINEER)==APPLIED&&v.checkpoint(f(v)).isEmpty());
        check(v.cancelExchange(f(v),B)==APPLIED);
        check(v.observe(f(v),CREW,false)==APPLIED&&v.checkpoint(f(v)).isEmpty());
        check(v.observe(f(v),Set.of(A,B,D),false)==APPLIED&&v.checkpoint(f(v)).isEmpty());
        check(v.observe(f(v),Set.of(A,B,D),true)==APPLIED&&v.checkpoint(f(v)).isPresent());
        check(v.checkpoint(checkpointFence).isEmpty()); // stale fence
        var restored=CrewVoyageRoles.recover(SESSION,VEHICLE,saved);
        check(f(restored).revision()==0&&f(restored).session().equals(origin.session())
            &&!f(restored).incarnation().equals(origin.incarnation()));
        check(restored.observe(origin,CREW,true)==REFUSED); // same revision, wrong incarnation
        check(restored.observe(checkpointFence,CREW,true)==REFUSED);
        claimTeam(restored);check(restored.observeContribution(f(restored),A,DRIVER,id(300),100)==DUPLICATE);
        check(restored.modelComplete(f(restored),true,100)==REFUSED); // only one historical contribution
        check(restored.observeContribution(f(restored),B,ENGINEER,id(301),100)==APPLIED);
        var now=restored.checkpoint(f(restored)).orElseThrow();check(now.extendsPrior(saved));
        check(saved.ledger().size()==1&&now.ledger().size()==2); // immutable prior
        var solo=fresh(Mode.PRACTICE);check(solo.observe(f(solo),Set.of(A),true)==APPLIED);
        check(solo.claim(f(solo),A,DRIVER)==APPLIED&&solo.checkpoint(f(solo)).isEmpty());
        // Saturation survives a checkpoint; replay cannot free capacity.
        var cap=fresh(Mode.TEAM);claimTeam(cap);
        for(int i=0;i<MAX_OBSERVATIONS;i++)check(cap.observeContribution(f(cap),A,DRIVER,id(10000+i),100)==APPLIED);
        var data=CrewVoyageCheckpointCodec.encode(SCOPE,cap.checkpoint(f(cap)).orElseThrow());
        check(data.length==CrewVoyageCheckpointCodec.MAX_BYTES);
        var again=CrewVoyageRoles.recover(SESSION,VEHICLE,CrewVoyageCheckpointCodec.decode(SCOPE,data));
        claimTeam(again);check(again.observeContribution(f(again),A,DRIVER,id(10000),100)==DUPLICATE);
        check(again.observeContribution(f(again),B,ENGINEER,id(99999),100)==REFUSED);
        check(again.modelComplete(f(again),true,100)==REFUSED);
    }
    private static void completionTests()throws Exception{
        var v=credited();var prior=v.checkpoint(f(v)).orElseThrow();Fence active=f(v);
        check(v.completionForSave(active).isEmpty());
        check(v.observeContribution(f(v),A,DRIVER,id(900),100)==APPLIED);
        check(v.modelComplete(f(v),false,100)==REFUSED&&v.completionForSave(f(v)).isEmpty());
        check(v.modelComplete(f(v),true,100)==APPLIED); // model only, synthetic proof
        var terminal=f(v);var completion=v.completionForSave(terminal).orElseThrow();
        check(v.checkpoint(terminal).isEmpty()&&v.completionForSave(active).isEmpty());
        check(v.completionForSave(new Fence(SESSION,VEHICLE,id(999),terminal.revision())).isEmpty());
        check(v.completionForSave(null).isEmpty()&&v.completionForSave(f(fresh(Mode.PRACTICE))).isEmpty());
        var practice=fresh(Mode.PRACTICE);check(practice.completionForSave(f(practice)).isEmpty());
        check(v.completionForSave(new Fence(E,VEHICLE,terminal.incarnation(),terminal.revision())).isEmpty()
            &&v.completionForSave(new Fence(SESSION,E,terminal.incarnation(),terminal.revision())).isEmpty());
        check(v.completionForSave(terminal).orElseThrow().equals(completion)&&completion.extendsPrior(prior));
        check(completion.ledger().size()==5&&completion.matchingEvents().equals(Map.of(DRIVER,id(200),ENGINEER,id(201),NAVIGATION,id(202),OPERATIONS,id(203))));
        check(!completion.extendsPrior(new Checkpoint(SESSION,E,prior.ledger())));
        check(!completion.extendsPrior(new Checkpoint(SESSION,VEHICLE,List.of(prior.ledger().getLast()))));
        check(v.beginOrResume(terminal,100)==REFUSED&&v.modelComplete(terminal,true,100)==REFUSED
            &&v.observeContribution(terminal,A,DRIVER,id(999),100)==REFUSED&&v.completionForSave(terminal).orElseThrow().equals(completion));
        try{completion.ledger().clear();throw new AssertionError("mutable terminal ledger");}catch(UnsupportedOperationException ok){checks++;}
        try{completion.matchingEvents().clear();throw new AssertionError("mutable terminal selection");}catch(UnsupportedOperationException ok){checks++;}
        var raw=CrewVoyageCheckpointCodec.encodeCompletion(SCOPE,completion);
        var activeRaw=CrewVoyageCheckpointCodec.encode(SCOPE,prior);
        check(raw.length==60+5*33+64+32&&Arrays.equals(raw,CrewVoyageCheckpointCodec.encodeCompletion(SCOPE,completion)));
        check(CrewVoyageCheckpointCodec.decodeCompletion(SCOPE,raw).equals(completion));
        refused(()->CrewVoyageCheckpointCodec.decode(SCOPE,raw));
        refused(()->CrewVoyageCheckpointCodec.decodeCompletion(SCOPE,activeRaw));
        for(var scope:List.of(new CrewVoyageCheckpointCodec.Scope(E,SESSION,VEHICLE),new CrewVoyageCheckpointCodec.Scope(WORLD,E,VEHICLE),new CrewVoyageCheckpointCodec.Scope(WORLD,SESSION,E))){
            refused(()->CrewVoyageCheckpointCodec.decodeCompletion(scope,raw));
        }
        refused(()->CrewVoyageCheckpointCodec.encodeCompletion(new CrewVoyageCheckpointCodec.Scope(WORLD,E,VEHICLE),completion));
        refused(()->CrewVoyageCheckpointCodec.decodeCompletion(SCOPE,null));
        refused(()->CrewVoyageCheckpointCodec.decodeCompletion(SCOPE,Arrays.copyOf(raw,raw.length-1)));
        refused(()->CrewVoyageCheckpointCodec.decodeCompletion(SCOPE,new byte[CrewVoyageCheckpointCodec.MAX_TERMINAL_BYTES+1]));
        var badHash=raw.clone();badHash[20]^=1;refused(()->CrewVoyageCheckpointCodec.decodeCompletion(SCOPE,badHash));
        var badMagic=raw.clone();badMagic[0]^=1;refused(()->CrewVoyageCheckpointCodec.decodeCompletion(SCOPE,resign(badMagic)));
        var badVersion=raw.clone();badVersion[9]=2;refused(()->CrewVoyageCheckpointCodec.decodeCompletion(SCOPE,resign(badVersion)));
        var badCount=raw.clone();badCount[58]=127;refused(()->CrewVoyageCheckpointCodec.decodeCompletion(SCOPE,resign(badCount)));
        var badRole=raw.clone();badRole[60+32]=9;refused(()->CrewVoyageCheckpointCodec.decodeCompletion(SCOPE,resign(badRole)));
        var duplicated=raw.clone();System.arraycopy(duplicated,60,duplicated,60+33,16);refused(()->CrewVoyageCheckpointCodec.decodeCompletion(SCOPE,resign(duplicated)));
        int events=60+5*33;
        var wrongRole=raw.clone();System.arraycopy(wrongRole,events+16,wrongRole,events,16);refused(()->CrewVoyageCheckpointCodec.decodeCompletion(SCOPE,resign(wrongRole)));
        var noncanonical=raw.clone();System.arraycopy(noncanonical,60+4*33,noncanonical,events,16);refused(()->CrewVoyageCheckpointCodec.decodeCompletion(SCOPE,resign(noncanonical)));
        var missing=raw.clone();Arrays.fill(missing,events,events+16,(byte)0);refused(()->CrewVoyageCheckpointCodec.decodeCompletion(SCOPE,resign(missing)));
        refused(()->CrewVoyageCheckpointCodec.decodeCompletion(SCOPE,resign(Arrays.copyOf(raw,raw.length+1))));
        // A replaced former participant's earlier contribution remains in
        // the ledger but cannot be selected as one of the final four.
        var replaced=fresh(Mode.TEAM);
        check(replaced.observe(f(replaced),Set.of(A,B,C,E),true)==APPLIED);
        UUID[] firstCrew={A,B,C,E};
        for(int i=0;i<4;i++)check(replaced.claim(f(replaced),firstCrew[i],Role.values()[i])==APPLIED);
        confirmAll(replaced);check(replaced.beginOrResume(f(replaced),100)==APPLIED);
        check(replaced.observeOperationalClearance(f(replaced),Set.of(),100)==DUPLICATE);
        for(int i=0;i<4;i++)check(replaced.observeContribution(f(replaced),firstCrew[i],Role.values()[i],id(400+i),100)==APPLIED);
        check(replaced.observe(f(replaced),CREW,true)==APPLIED&&replaced.snapshot().phase()==PAUSED_UNCREDITED);
        check(replaced.claim(f(replaced),D,OPERATIONS)==APPLIED);
        confirmAll(replaced);check(replaced.beginOrResume(f(replaced),100)==APPLIED);
        check(replaced.observeOperationalClearance(f(replaced),Set.of(),100)==DUPLICATE);
        check(replaced.modelComplete(f(replaced),true,100)==REFUSED);
        check(replaced.observeContribution(f(replaced),D,OPERATIONS,id(404),100)==APPLIED);
        check(replaced.modelComplete(f(replaced),true,100)==APPLIED);
        var changedCrew=replaced.completionForSave(f(replaced)).orElseThrow();
        check(changedCrew.ledger().size()==5&&changedCrew.matchingEvents().get(OPERATIONS).equals(id(404))
            &&changedCrew.ledger().stream().anyMatch(x->x.event().equals(id(403))&&x.actor().equals(E)));
        // Swapping current owners does not rewrite a historical causal role.
        var swapped=credited();
        check(swapped.offerExchange(f(swapped),A,DRIVER,ENGINEER)==APPLIED&&swapped.acceptExchange(f(swapped),B)==APPLIED);
        check(swapped.snapshot().owners().get(DRIVER).equals(B));
        check(swapped.observeOperationalClearance(f(swapped),Set.of(),100)==DUPLICATE);
        check(swapped.modelComplete(f(swapped),true,100)==APPLIED);
        check(swapped.completionForSave(f(swapped)).orElseThrow().matchingEvents().equals(Map.of(DRIVER,id(200),ENGINEER,id(201),NAVIGATION,id(202),OPERATIONS,id(203))));
        // First driver A would leave no distinct engineer; backtrack to B.
        List<Contribution> backtrack=List.of(new Contribution(id(10),A,DRIVER),new Contribution(id(11),A,ENGINEER),
            new Contribution(id(12),B,DRIVER),new Contribution(id(13),C,NAVIGATION),new Contribution(id(14),D,OPERATIONS),new Contribution(id(15),B,DRIVER));
        var witness=new EnumMap<Role,UUID>(Role.class);witness.put(DRIVER,id(12));witness.put(ENGINEER,id(11));witness.put(NAVIGATION,id(13));witness.put(OPERATIONS,id(14));
        var selected=new Completion(SESSION,VEHICLE,backtrack,witness);
        check(CrewVoyageCheckpointCodec.decodeCompletion(SCOPE,CrewVoyageCheckpointCodec.encodeCompletion(SCOPE,selected)).equals(selected));
        witness.put(DRIVER,id(10));refused(()->new Completion(SESSION,VEHICLE,backtrack,witness)); // actor reused
        witness.put(DRIVER,id(15));refused(()->new Completion(SESSION,VEHICLE,backtrack,witness)); // alternate later equivalent event
        witness.put(DRIVER,id(12));witness.remove(OPERATIONS);refused(()->new Completion(SESSION,VEHICLE,backtrack,witness));
        check(selected.matchingEvents().get(DRIVER).equals(id(12))&&selected.matchingEvents().size()==4);
        var maxLedger=new ArrayList<>(completion.ledger());
        for(int i=maxLedger.size();i<MAX_OBSERVATIONS;i++)maxLedger.add(new Contribution(id(10000+i),A,DRIVER));
        var maximal=new Completion(SESSION,VEHICLE,maxLedger,completion.matchingEvents());
        var maxRaw=CrewVoyageCheckpointCodec.encodeCompletion(SCOPE,maximal);
        check(maxRaw.length==CrewVoyageCheckpointCodec.MAX_TERMINAL_BYTES&&CrewVoyageCheckpointCodec.decodeCompletion(SCOPE,maxRaw).equals(maximal));
        maxLedger.add(new Contribution(id(99999),A,DRIVER));refused(()->new Completion(SESSION,VEHICLE,maxLedger,completion.matchingEvents()));
    }
    public static void main(String[] args)throws Exception{
        if(args.length==2&&args[0].equals("--write")){
            var bytes=CrewVoyageCheckpointCodec.encode(SCOPE,sampleCheckpoint());
            Files.write(Path.of(args[1]),bytes,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE);
            System.out.println("TLC_CREW_CHECKPOINT_WRITE_SYNTHETIC bytes="+bytes.length);
        }else if(args.length==2&&args[0].equals("--read")){
            var raw=Files.readAllBytes(Path.of(args[1]));
            checkRecovery(CrewVoyageCheckpointCodec.decode(SCOPE,raw));
            System.out.println("TLC_CREW_CHECKPOINT_READ_SYNTHETIC checks="+checks);
        }else if(args.length==0){codecTests();lifecycleTests();completionTests();System.out.println("CrewVoyageCheckpointTest "+checks+" synthetic checks");}
        else throw new IllegalArgumentException("invalid test mode");
    }
}
