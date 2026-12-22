package fr.tlc.expedition.core;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import static fr.tlc.expedition.core.CampaignFacts.*;
import static fr.tlc.expedition.core.CampaignFacts.Result.*;

public final class CampaignFactsTest {
    private static final UUID S=id(1), OTHER=id(2);
    private static final String A="fact-red", B="fact-blue", C="fact-weight",
        OUT="fact-marked", OUT2="fact-recorded", EFFECT="effect-marker", EFFECT2="effect-record";
    private static final String MARK="event-mark", RECORD="event-record";
    private static int checks;
    private static UUID id(long n){return new UUID(0,n);}
    private static void is(Object actual,Object expected){
        if(!java.util.Objects.equals(actual,expected))throw new AssertionError("case "+checks+": "+actual+" != "+expected);
        checks++;
    }
    private static void bad(Runnable test){
        try{test.run();}catch(IllegalArgumentException|NullPointerException expected){checks++;return;}
        throw new AssertionError("accepted malformed input");
    }
    private static Requested req(long n,String event,int occurrence){return new Requested(S,id(n),event,occurrence);}
    private static Witnessed witness(long n,String fact){return new Witnessed(S,fact,id(n));}
    private static Settled observed(Proposal p,long proof){return new Settled(p,EffectWitness.VERIFIED_EFFECT,id(proof));}
    private static Settled noEffect(Proposal p,long proof){return new Settled(p,EffectWitness.VERIFIED_NO_EFFECT,id(proof));}
    private static Catalog catalog(){
        var x=new Rule(MARK,EFFECT,1,List.of(List.of(A,C),List.of(B,C)),Set.of(OUT));
        var y=new Rule(RECORD,EFFECT2,2,List.of(List.of(OUT)),Set.of(OUT2));
        return new Catalog(1,Set.of(A,B,C),Set.of(EFFECT,EFFECT2),Map.of(MARK,x,RECORD,y));
    }

    private static void alternativesAndOneShot(){
        var cat=catalog();
        var book=new CampaignFacts(S,cat);
        var r=req(11,MARK,0);
        is(book.request(r),NOT_ELIGIBLE);
        is(book.snapshot().ledger().size(),0);
        is(book.admitPositive(witness(100,B)),APPLIED);  // Alternate route, no first route.
        is(book.admitPositive(witness(100,B)),REPLAY);
        is(book.admitPositive(witness(100,C)),REFUSED);
        is(book.admitPositive(new Witnessed(OTHER,C,id(101))),REFUSED);
        is(book.admitPositive(witness(104,OUT)),REFUSED); // Derived facts are not witnessable shortcuts.
        is(book.request(r),NOT_ELIGIBLE);
        is(book.admitPositive(witness(101,C)),APPLIED);
        is(book.eligible(),List.of(MARK));
        is(book.pending(),List.of());
        is(book.positiveFacts(),Set.of(B,C)); // Eligibility has no side effects.
        is(book.request(new Requested(OTHER,id(11),MARK,0)),REFUSED);
        is(book.request(r),PROPOSED);
        var pending=book.pending().getFirst();
        is(pending.request(),r);
        is(book.positiveFacts(),Set.of(B,C));
        is(book.request(r),REPLAY);
        is(book.request(req(11,RECORD,0)),REFUSED);
        is(book.request(req(12,MARK,0)),OCCUPIED);
        is(book.request(req(12,RECORD,0)),NOT_ELIGIBLE);
        is(book.settle(observed(new Proposal(S,r,EFFECT2),201)),REFUSED);
        is(book.settle(observed(new Proposal(OTHER,new Requested(OTHER,id(11),MARK,0),EFFECT),201)),REFUSED);
        is(book.settle(new Settled(pending,EffectWitness.UNKNOWN,null)),UNCERTAIN);
        var saved=book.snapshot();
        book=CampaignFacts.restore(cat,S,saved);
        is(book.pending(),List.of(pending)); // Requires reconciliation, no redispatch.
        is(book.request(r),REPLAY);
        is(book.settle(observed(pending,100)),REFUSED);
        is(book.settle(observed(pending,201)),APPLIED);
        is(book.admitPositive(witness(201,A)),REFUSED);
        is(book.positiveFacts(),Set.of(B,C,OUT));
        is(book.eligible(),List.of(RECORD));
        is(book.settle(observed(pending,201)),REPLAY);
        is(book.settle(observed(pending,202)),REFUSED);
        is(book.settle(noEffect(pending,203)),REFUSED);
        is(book.pending(),List.of());
        is(book.rearm(new Rearmed(r)),REFUSED);
        is(book.request(req(12,MARK,0)),OCCUPIED);
        is(CampaignFacts.restore(cat,S,book.snapshot()).positiveFacts(),book.positiveFacts());
    }

    private static void relaunchRearmAndMigration(){
        var cat=catalog();var book=new CampaignFacts(S,cat);
        book.admitPositive(witness(51,A));book.admitPositive(witness(52,C));
        var mark=req(66,MARK,0);book.request(mark);
        var p=book.pending().getFirst();
        is(book.settle(noEffect(p,80)),APPLIED);
        is(book.positiveFacts(),Set.of(A,C));
        is(book.request(mark),REPLAY);
        is(book.request(req(67,MARK,0)),PROPOSED);
        var retry=book.pending().getFirst();
        is(book.settle(observed(retry,80)),REFUSED); // No reuse of another receipt proof.
        is(book.settle(observed(retry,81)),APPLIED);
        var original=req(68,RECORD,0);
        is(book.request(req(69,RECORD,1)),REFUSED);
        is(book.request(original),PROPOSED);
        is(book.rearm(new Rearmed(original)),REFUSED);
        is(book.settle(observed(book.pending().getFirst(),82)),APPLIED);
        is(book.rearm(new Rearmed(original)),APPLIED);
        is(book.rearm(new Rearmed(original)),REPLAY);
        is(book.request(req(69,RECORD,1)),PROPOSED);
        var save=book.snapshot();

        var extra=new Rule("event-survey","effect-survey",1,List.of(List.of(OUT2)),Set.of("fact-surveyed"));
        var next=new Catalog(2,Set.of(A,B,C),Set.of(EFFECT,EFFECT2,"effect-survey"),
            Map.of(MARK,cat.rules().get(MARK),RECORD,cat.rules().get(RECORD),extra.event(),extra));
        var reordered=new Catalog(1,Set.of(C,B,A),Set.of(EFFECT2,EFFECT),
            Map.of(RECORD,cat.rules().get(RECORD),MARK,new Rule(MARK,EFFECT,1,List.of(List.of(C,B),List.of(C,A)),Set.of(OUT))));
        is(reordered.identity(),cat.identity());
        var alteredGrant=new Rule(MARK,EFFECT,1,List.of(List.of(A,C),List.of(B,C)),Set.of(OUT,"fact-extra"));
        var sameRevisionDifferent=new Catalog(1,Set.of(A,B,C),Set.of(EFFECT,EFFECT2),
            Map.of(MARK,alteredGrant,RECORD,cat.rules().get(RECORD)));
        var alteredRoute=new Rule(MARK,EFFECT,1,List.of(List.of(A),List.of(B,C)),Set.of(OUT));
        var sameRevisionRoute=new Catalog(1,Set.of(A,B,C),Set.of(EFFECT,EFFECT2),
            Map.of(MARK,alteredRoute,RECORD,cat.rules().get(RECORD)));
        is(sameRevisionDifferent.identity().equals(cat.identity()),false);
        is(sameRevisionRoute.identity().equals(cat.identity()),false);
        bad(()->CampaignFacts.restore(sameRevisionDifferent,S,save));
        bad(()->CampaignFacts.restore(sameRevisionRoute,S,save));
        bad(()->CampaignFacts.migrate(sameRevisionDifferent,next,S,save));
        bad(()->CampaignFacts.restore(cat,S,new Snapshot(SCHEMA,1,"0".repeat(64),S,save.ledger())));
        bad(()->new Snapshot(SCHEMA,1,"invalid",S,save.ledger()));
        var moved=CampaignFacts.migrate(cat,next,S,save);
        is(save.ledger(),moved.ledger());
        is(moved.catalogIdentity(),next.identity());
        var changed=CampaignFacts.restore(next,S,moved);
        is(changed.pending(),book.pending());
        is(changed.eligible(),List.of(extra.event()));
        is(changed.settle(observed(changed.pending().getFirst(),83)),APPLIED);
        is(changed.rearm(new Rearmed(req(69,RECORD,1))),REFUSED);
        bad(()->CampaignFacts.restore(cat,S,moved));
        bad(()->CampaignFacts.restore(next,OTHER,moved));
        var rewritten=new Rule(MARK,EFFECT,2,List.of(List.of(A,C),List.of(B,C)),Set.of(OUT));
        var incompatible=new Catalog(2,Set.of(A,B,C),Set.of(EFFECT,EFFECT2),
            Map.of(MARK,rewritten,RECORD,cat.rules().get(RECORD)));
        bad(()->CampaignFacts.migrate(cat,incompatible,S,save));
        var corrupt=new ArrayList<>(save.ledger());corrupt.add(corrupt.getFirst());
        bad(()->CampaignFacts.restore(cat,S,new Snapshot(SCHEMA,1,cat.identity(),S,corrupt)));
        bad(()->CampaignFacts.restore(cat,S,new Snapshot(SCHEMA,1,cat.identity(),S,List.of(req(60,MARK,0)))));
        bad(()->CampaignFacts.restore(cat,S,new Snapshot(SCHEMA,1,cat.identity(),S,List.of(new Witnessed(OTHER,B,id(71))))));
        bad(()->CampaignFacts.restore(cat,S,new Snapshot(SCHEMA,1,cat.identity(),S,List.of(observed(p,234)))));
        bad(()->new Snapshot(2,1,cat.identity(),S,save.ledger()));
        // Definition validation independent of positive outcomes.
        bad(()->new Rule(MARK,EFFECT,1,List.of(List.of(A,A)),Set.of(OUT)));
        bad(()->new Rule(MARK,EFFECT,1,List.of(List.of(A,B),List.of(B,A)),Set.of(OUT)));
        var cyclic=new Rule(MARK,EFFECT,1,List.of(List.of(OUT2),List.of(A)),Set.of(OUT));
        bad(()->new Catalog(2,Set.of(A,B,C),Set.of(EFFECT,EFFECT2),Map.of(MARK,cyclic,RECORD,cat.rules().get(RECORD))));
        bad(()->new Catalog(2,Set.of(A,B,C,OUT),Set.of(EFFECT,EFFECT2),cat.rules()));
        var dangling=new Rule(MARK,EFFECT,1,List.of(List.of("fact-not-declared")),Set.of(OUT));
        bad(()->new Catalog(2,Set.of(A,B,C),Set.of(EFFECT),Map.of(MARK,dangling)));
        bad(()->new Catalog(2,Set.of(A,B,C),Set.of(),cat.rules()));
    }

    private static void capacity(){
        var x=new Rule(MARK,EFFECT,1,List.of(List.of()),Set.of(OUT));
        var y=new Rule(RECORD,EFFECT2,1,List.of(List.of()),Set.of(OUT2));
        var book=new CampaignFacts(S,new Catalog(1,Set.of(A),Set.of(EFFECT,EFFECT2),Map.of(RECORD,y,MARK,x)));
        is(book.eligible(),List.of(MARK,RECORD));
        is(book.snapshot().ledger().size(),0);
        for(int i=0;i<MAX_LEDGER/2-1;i++){
            is(book.request(req(1000+i,MARK,0)),PROPOSED);
            is(book.settle(noEffect(book.pending().getFirst(),2000+i)),APPLIED);
        }
        is(book.request(req(9000,RECORD,0)),PROPOSED);
        is(book.admitPositive(witness(3000,A)),CAPACITY);
        is(book.request(req(9001,MARK,0)),CAPACITY);
        is(book.settle(observed(book.pending().getFirst(),9500)),APPLIED);
        is(book.snapshot().ledger().size(),MAX_LEDGER);
        is(book.positiveFacts(),Set.of(OUT2));
        is(book.request(req(9000,RECORD,0)),REPLAY);
    }

    public static void main(String[] args){
        alternativesAndOneShot();
        relaunchRearmAndMigration();
        capacity();
        System.out.println("CampaignFactsTest PASS "+checks+" checks");
    }
}
