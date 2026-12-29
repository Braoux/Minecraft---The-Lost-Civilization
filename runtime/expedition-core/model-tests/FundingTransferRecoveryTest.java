import fr.tlc.expedition.core.FundingTransferRecovery;
import fr.tlc.expedition.core.MaterialTransportObservation;
import fr.tlc.expedition.core.FundingTransferIntentCodec;
import fr.tlc.expedition.core.WorldFundingRegistry;
import static fr.tlc.expedition.core.FundingTransferRecovery.*;
import static fr.tlc.expedition.core.WorkFundingLedger.*;
import java.util.*;

public final class FundingTransferRecoveryTest {
    private static int assertions;
    private static UUID id(long n){return new UUID(0x55,n);}
    private static final UUID WORLD=id(100), OTHER=id(101);
    private static final String DIM="minecraft:overworld", ITEM="minecraft:stone", COMP="b".repeat(64), WIT="c".repeat(64);
    private static Slot slot(long id,int count){return new Slot(id(id),0,64,count==0?null:ITEM,count==0?null:COMP,count);}
    private static Physical snapshot(int a,int b){return new Physical(WORLD,DIM,slot(20,a),slot(21,b),WIT);}
    private static void yes(boolean value){assertions++;if(!value)throw new AssertionError();}
    private static void rejects(Runnable r){assertions++;try{r.run();}catch(IllegalArgumentException ex){return;}throw new AssertionError("invalid accepted");}
    private static void expect(Intent i,WorldFundingRegistry registry,Physical actual,Decision d){yes(classify(i,registry,actual)==d);}
    private static void dedicatedPair(){
        var scope=new MaterialTransportObservation.Scope(WORLD,DIM,id(300),id(301),id(302),1,WIT);
        UUID src=id(310),dst=id(311),witness=id(312);
        var slots=new ArrayList<Slot>();
        for(int i=0;i<27;i++)slots.add(new Slot(src,i,64,i==5?ITEM:null,i==5?COMP:null,i==5?12:0));
        for(int i=0;i<27;i++)slots.add(new Slot(dst,i,64,i==8?ITEM:null,i==8?COMP:null,i==8?4:0));
        var pair=new MaterialTransportObservation.DedicatedBarrelPair(scope,40,1,witness,src,5,dst,8,slots);
        yes(pair.selectedSource().equals(slots.get(5))&&pair.selectedDestination().equals(slots.get(35)));
        yes(pair.unselectedSlots().size()==52&&!pair.unselectedSlots().contains(pair.selectedSource())&&!pair.unselectedSlots().contains(pair.selectedDestination()));
        yes(pair.scope().equals(scope)&&pair.tick()==40&&pair.ordinal()==1&&pair.witness().equals(witness));
        var copy=new ArrayList<>(slots);copy.set(5,new Slot(src,5,64,ITEM,COMP,1));yes(!pair.selectedSource().equals(copy.get(5)));
        boolean immutable=false;try{pair.unselectedSlots().clear();}catch(UnsupportedOperationException ok){immutable=true;}yes(immutable);
        rejects(()->new MaterialTransportObservation.DedicatedBarrelPair(scope,40,1,witness,src,5,dst,8,slots.subList(0,53)));
        rejects(()->new MaterialTransportObservation.DedicatedBarrelPair(scope,40,1,witness,src,5,src,8,slots));
        rejects(()->new MaterialTransportObservation.DedicatedBarrelPair(scope,40,1,witness,src,27,dst,8,slots));
        rejects(()->new MaterialTransportObservation.DedicatedBarrelPair(scope,-1,1,witness,src,5,dst,8,slots));
        var swapped=new ArrayList<>(slots);Collections.swap(swapped,0,1);
        rejects(()->new MaterialTransportObservation.DedicatedBarrelPair(scope,40,1,witness,src,5,dst,8,swapped));
        var alias=new ArrayList<>(slots);alias.set(27,new Slot(src,0,64,null,null,0));
        rejects(()->new MaterialTransportObservation.DedicatedBarrelPair(scope,40,1,witness,src,5,dst,8,alias));
        var notPlain=new ArrayList<>(slots);notPlain.set(5,new Slot(src,5,64,"minecraft:dirt",COMP,12));
        rejects(()->new MaterialTransportObservation.DedicatedBarrelPair(scope,40,1,witness,src,5,dst,8,notPlain));
        var missingFingerprint=new ArrayList<>(slots);missingFingerprint.set(5,new Slot(src,5,64,ITEM,"0".repeat(64),12));
        rejects(()->new MaterialTransportObservation.DedicatedBarrelPair(scope,40,1,witness,src,5,dst,8,missingFingerprint));
        var smaller=new ArrayList<>(slots);smaller.set(5,new Slot(src,5,32,ITEM,COMP,12));
        rejects(()->new MaterialTransportObservation.DedicatedBarrelPair(scope,40,1,witness,src,5,dst,8,smaller));
        // Redacted representation never exports slot identities or contents.
        yes(pair.toString().equals("DedicatedBarrelPair[redacted]"));
    }
    private static void composedTransfer(){
        // All exterior digests and slots are synthetic independent inputs;
        // equality here exercises only pure composition, never native proof.
        var scope=new MaterialTransportObservation.Scope(WORLD,DIM,id(320),id(321),id(322),1,WIT);
        UUID src=id(330),dst=id(331),witness=id(332),nextWitness=id(333);
        String outside="d".repeat(64);
        var slots=new ArrayList<Slot>();
        for(int i=0;i<27;i++)slots.add(new Slot(src,i,64,i==5?ITEM:null,i==5?COMP:null,i==5?12:0));
        for(int i=0;i<27;i++)slots.add(new Slot(dst,i,64,i==8?ITEM:null,i==8?COMP:null,i==8?4:0));
        var pair=new MaterialTransportObservation.DedicatedBarrelPair(scope,40,1,witness,src,5,dst,8,slots);
        var frame=new MaterialTransportObservation.Frame(scope,40,1,witness,MaterialTransportObservation.Sample.COMPLETE,outside,slots);
        var phys=MaterialTransportObservation.transferPhysical(pair,frame).orElseThrow();
        yes(phys.source().equals(pair.selectedSource())&&phys.destination().equals(pair.selectedDestination()));
        yes(!phys.witnessDigest().equals(outside)&&!phys.witnessDigest().equals(WIT));
        yes(MaterialTransportObservation.transferPhysical(pair,frame).orElseThrow().equals(phys));
        yes(MaterialTransportObservation.transferPhysical(pair,null).isEmpty());
        yes(MaterialTransportObservation.transferPhysical(null,frame).isEmpty());
        var unknown=new MaterialTransportObservation.Frame(scope,40,1,witness,MaterialTransportObservation.Sample.UNKNOWN,null,List.of());
        yes(MaterialTransportObservation.transferPhysical(pair,unknown).isEmpty());
        for(var bad:List.of(
            new MaterialTransportObservation.Frame(scope,40,1,witness,MaterialTransportObservation.Sample.COMPLETE,WIT,slots),
            new MaterialTransportObservation.Frame(scope,40,1,witness,MaterialTransportObservation.Sample.COMPLETE,"0".repeat(64),slots),
            new MaterialTransportObservation.Frame(scope,41,1,witness,MaterialTransportObservation.Sample.COMPLETE,outside,slots),
            new MaterialTransportObservation.Frame(scope,40,2,witness,MaterialTransportObservation.Sample.COMPLETE,outside,slots),
            new MaterialTransportObservation.Frame(scope,40,1,nextWitness,MaterialTransportObservation.Sample.COMPLETE,outside,slots),
            new MaterialTransportObservation.Frame(scope,40,1,witness,MaterialTransportObservation.Sample.COMPLETE,outside,slots.subList(0,53))))
            yes(MaterialTransportObservation.transferPhysical(pair,bad).isEmpty());
        var plan=new Plan(id(340),"a".repeat(64),Map.of(ITEM,3));
        var base=WorldFundingRegistry.open(WORLD).provision(WORLD,0,DIM,plan);
        var intent=prepareOwnDeposit(base,WORLD,base.revision(),DIM,plan,phys,id(341),id(342),ITEM,3);
        var post=new ArrayList<>(slots);post.set(5,intent.after().source());post.set(35,intent.after().destination());
        var pairAfter=new MaterialTransportObservation.DedicatedBarrelPair(scope,41,2,nextWitness,src,5,dst,8,post);
        var frameAfter=new MaterialTransportObservation.Frame(scope,41,2,nextWitness,MaterialTransportObservation.Sample.COMPLETE,outside,post);
        yes(MaterialTransportObservation.transferPhysical(pairAfter,frameAfter).orElseThrow().equals(intent.after()));
        expect(intent,intent.candidate(),MaterialTransportObservation.transferPhysical(pairAfter,frameAfter).orElseThrow(),Decision.AFTER_WITH_RECEIPT_MATCH);
        var divergent=new ArrayList<>(post);divergent.set(0,new Slot(src,0,64,ITEM,COMP,1));
        var changedPair=new MaterialTransportObservation.DedicatedBarrelPair(scope,41,2,nextWitness,src,5,dst,8,divergent);
        yes(MaterialTransportObservation.transferPhysical(changedPair,frameAfter).isEmpty()); // no mismatched component,
        // even when an owner independently supplies a matching changed frame,
        // the protected witness cannot falsely match the intended after state.
        var changedFrame=new MaterialTransportObservation.Frame(scope,41,2,nextWitness,MaterialTransportObservation.Sample.COMPLETE,outside,divergent);
        expect(intent,intent.candidate(),MaterialTransportObservation.transferPhysical(changedPair,changedFrame).orElseThrow(),Decision.SCOPE_OR_WITNESS_CONFLICT);
        var changedComponents=new ArrayList<>(divergent);changedComponents.set(0,new Slot(src,0,64,ITEM,"f".repeat(64),1));
        var componentPair=new MaterialTransportObservation.DedicatedBarrelPair(scope,41,2,nextWitness,src,5,dst,8,changedComponents);
        var componentFrame=new MaterialTransportObservation.Frame(scope,41,2,nextWitness,MaterialTransportObservation.Sample.COMPLETE,outside,changedComponents);
        yes(!MaterialTransportObservation.transferPhysical(componentPair,componentFrame).orElseThrow().witnessDigest()
            .equals(MaterialTransportObservation.transferPhysical(changedPair,changedFrame).orElseThrow().witnessDigest()));
        var outsideChanged=new MaterialTransportObservation.Frame(scope,41,2,nextWitness,MaterialTransportObservation.Sample.COMPLETE,"e".repeat(64),post);
        expect(intent,intent.candidate(),MaterialTransportObservation.transferPhysical(pairAfter,outsideChanged).orElseThrow(),Decision.SCOPE_OR_WITNESS_CONFLICT);
        var otherSelection=new MaterialTransportObservation.DedicatedBarrelPair(scope,40,1,witness,src,6,dst,8,slots);
        yes(!MaterialTransportObservation.transferPhysical(otherSelection,frame).orElseThrow().witnessDigest().equals(phys.witnessDigest()));
        var otherScope=new MaterialTransportObservation.Scope(WORLD,DIM,id(320),id(321),id(323),1,WIT);
        var frameOther=new MaterialTransportObservation.Frame(otherScope,40,1,witness,MaterialTransportObservation.Sample.COMPLETE,outside,slots);
        yes(MaterialTransportObservation.transferPhysical(pair,frameOther).isEmpty());
        var pairOther=new MaterialTransportObservation.DedicatedBarrelPair(otherScope,40,1,witness,src,5,dst,8,slots);
        yes(!MaterialTransportObservation.transferPhysical(pairOther,frameOther).orElseThrow().witnessDigest().equals(phys.witnessDigest()));
        var zeroScope=new MaterialTransportObservation.Scope(WORLD,DIM,id(320),id(321),id(322),1,"0".repeat(64));
        var zeroPair=new MaterialTransportObservation.DedicatedBarrelPair(zeroScope,40,1,witness,src,5,dst,8,slots);
        var zeroFrame=new MaterialTransportObservation.Frame(zeroScope,40,1,witness,MaterialTransportObservation.Sample.COMPLETE,outside,slots);
        yes(MaterialTransportObservation.transferPhysical(zeroPair,zeroFrame).isEmpty());

    }
    public static void main(String[] args) {
        dedicatedPair();composedTransfer();
        var plan=new Plan(id(1),"a".repeat(64),Map.of(ITEM,2));
        var base=WorldFundingRegistry.open(WORLD).provision(WORLD,0,DIM,plan);
        var d=new Deposit(id(2),plan.workId(),plan.exactDigest(),id(6),ITEM,2);
        var intent=deposit(base,snapshot(5,0),plan,d);
        yes(intent.direction()==Direction.DEPOSIT&&intent.receiptId().equals(d.receiptId())&&intent.after().equals(snapshot(3,2)));
        yes(base.works().get(plan.workId()).ledger().deposits().isEmpty());
        yes(intent.candidate().works().get(plan.workId()).ledger().deposits().get(d.receiptId()).equals(d));
        expect(intent,base,intent.before(),Decision.BEFORE_NO_RECEIPT_REVIEW);
        expect(intent,base,intent.after(),Decision.AFTER_NO_RECEIPT_RECONCILE);
        expect(intent,intent.candidate(),intent.after(),Decision.AFTER_WITH_RECEIPT_MATCH);
        expect(intent,intent.candidate(),intent.before(),Decision.BEFORE_WITH_RECEIPT_QUARANTINE);
        for(var registry:List.of(base,intent.candidate())){
            expect(intent,registry,snapshot(3,0),Decision.PARTIAL_PHYSICAL_QUARANTINE);
            expect(intent,registry,snapshot(5,2),Decision.PARTIAL_PHYSICAL_QUARANTINE);
            expect(intent,registry,snapshot(4,1),Decision.PHYSICAL_CONFLICT_QUARANTINE);
            var p=intent.after();
            expect(intent,registry,new Physical(OTHER,DIM,p.source(),p.destination(),WIT),Decision.SCOPE_OR_WITNESS_CONFLICT);
            expect(intent,registry,new Physical(WORLD,"minecraft:the_nether",p.source(),p.destination(),WIT),Decision.SCOPE_OR_WITNESS_CONFLICT);
            expect(intent,registry,new Physical(WORLD,DIM,p.source(),slot(22,2),WIT),Decision.SCOPE_OR_WITNESS_CONFLICT);
            expect(intent,registry,new Physical(WORLD,DIM,p.source(),p.destination(),"f".repeat(64)),Decision.SCOPE_OR_WITNESS_CONFLICT);
        }
        expect(intent,null,intent.after(),Decision.UNKNOWN_QUARANTINE);
        expect(intent,base,null,Decision.UNKNOWN_QUARANTINE);
        yes(classify(null,base,snapshot(5,0))==Decision.UNKNOWN_QUARANTINE);
        var otherWork=base.provision(WORLD,1,DIM,new Plan(id(3),"d".repeat(64),Map.of(ITEM,1)));
        expect(intent,otherWork,snapshot(3,2),Decision.REGISTRY_CONFLICT_QUARANTINE);
        rejects(()->deposit(base,snapshot(1,0),plan,d));
        rejects(()->deposit(base,snapshot(5,63),plan,d));
        rejects(()->deposit(base,new Physical(WORLD,DIM,new Slot(id(20),0,64,"minecraft:wood","b".repeat(64),5),slot(21,0),WIT),plan,d));
        rejects(()->deposit(base,new Physical(WORLD,DIM,slot(20,5),new Slot(id(21),0,64,ITEM,"d".repeat(64),2),WIT),plan,d));
        rejects(()->deposit(intent.candidate(),intent.after(),plan,d));
        rejects(()->deposit(base,new Physical(OTHER,DIM,slot(20,5),slot(21,0),WIT),plan,d));
        rejects(()->new Physical(WORLD,DIM,slot(20,5),new Slot(id(20),1,64,null,null,0),WIT));
        var funded=intent.candidate().prepareProposal(WORLD,2,DIM,plan);
        var r=new ReturnReceipt(id(4),plan.workId(),plan.exactDigest(),d.receiptId(),d.contributor(),ITEM,2);
        var returnBefore=new Physical(WORLD,DIM,slot(21,2),slot(20,3),WIT);
        rejects(()->refund(funded,returnBefore,plan,r,intent));
        var returning=funded.requestReturn(WORLD,3,DIM,plan);
        var back=refund(returning,returnBefore,plan,r,intent);
        yes(back.direction()==Direction.RETURN&&back.after().source().count()==0&&back.after().destination().count()==5);
        yes(back.candidate().works().get(plan.workId()).ledger().phase()==Phase.RETURNED);
        expect(back,returning,returnBefore,Decision.BEFORE_NO_RECEIPT_REVIEW);
        expect(back,returning,back.after(),Decision.AFTER_NO_RECEIPT_RECONCILE);
        expect(back,back.candidate(),back.after(),Decision.AFTER_WITH_RECEIPT_MATCH);
        expect(back,back.candidate(),returnBefore,Decision.BEFORE_WITH_RECEIPT_QUARANTINE);
        expect(back,returning,new Physical(WORLD,DIM,slot(21,0),slot(20,3),WIT),Decision.PARTIAL_PHYSICAL_QUARANTINE);
        rejects(()->refund(returning,returnBefore,plan,new ReturnReceipt(id(4),plan.workId(),plan.exactDigest(),d.receiptId(),id(999),ITEM,2),intent));
        rejects(()->refund(back.candidate(),back.after(),plan,r,intent));
        // Wrong component on same item would previously pass when the return destination was empty.
        var changedComponents=new Physical(WORLD,DIM,new Slot(id(21),0,64,ITEM,"d".repeat(64),2),slot(20,0),WIT);
        rejects(()->refund(returning,changedComponents,plan,r,intent));
        // The first fixture only supports the exact reversal of dedicated source and escrow slots.
        rejects(()->refund(returning,new Physical(WORLD,DIM,slot(22,2),slot(20,0),WIT),plan,r,intent));
        rejects(()->refund(returning,new Physical(WORLD,DIM,slot(21,2),slot(22,0),WIT),plan,r,intent));
        rejects(()->refund(returning,returnBefore,plan,r,back));
        rejects(()->refund(returning,returnBefore,plan,r,null));
        var personal=prepareOwnDeposit(base,WORLD,base.revision(),DIM,plan,snapshot(5,0),d.contributor(),d.receiptId(),ITEM,2);
        yes(personal.base().equals(intent.base())&&personal.candidate().equals(intent.candidate())&&personal.after().equals(intent.after()));
        var encoded=FundingTransferIntentCodec.encode(personal,null);
        var reopened=FundingTransferIntentCodec.restore(encoded,FundingTransferIntentCodec.commitment(encoded),base,null);
        yes(reopened.candidate().equals(personal.candidate())&&reopened.after().equals(personal.after()));
        rejects(()->prepareOwnDeposit(base,WORLD,0,DIM,plan,snapshot(5,0),d.contributor(),id(6),ITEM,2));
        rejects(()->prepareOwnDeposit(base,OTHER,base.revision(),DIM,plan,snapshot(5,0),d.contributor(),id(6),ITEM,2));
        rejects(()->prepareOwnDeposit(base,WORLD,base.revision(),DIM,plan,snapshot(5,0),null,id(6),ITEM,2));
        rejects(()->prepareOwnDeposit(base,WORLD,base.revision(),DIM,plan,snapshot(5,0),d.contributor(),id(6),ITEM,3)); // no clipping
        rejects(()->prepareOwnDeposit(base,WORLD,base.revision(),DIM,plan,snapshot(5,0),d.contributor(),id(6),"minecraft:dirt",1));
        rejects(()->prepareOwnDeposit(base,WORLD,base.revision(),DIM,plan,snapshot(5,0),d.contributor(),null,ITEM,1));
        rejects(()->prepareOwnDeposit(base,WORLD,base.revision(),DIM,plan,snapshot(1,0),d.contributor(),id(6),ITEM,2));
        rejects(()->prepareOwnDeposit(intent.candidate(),WORLD,intent.candidate().revision(),DIM,plan,intent.after(),d.contributor(),id(6),ITEM,1)); // no remainder
        var ownBack=prepareOwnRefund(returning,WORLD,returning.revision(),DIM,plan,returnBefore,d.contributor(),r.receiptId(),d.receiptId(),personal);
        yes(ownBack.candidate().equals(back.candidate())&&ownBack.after().equals(back.after()));
        var encodedReturn=FundingTransferIntentCodec.encode(ownBack,personal);
        var reopenedReturn=FundingTransferIntentCodec.restore(encodedReturn,FundingTransferIntentCodec.commitment(encodedReturn),returning,personal);
        yes(reopenedReturn.candidate().equals(ownBack.candidate())&&reopenedReturn.after().equals(ownBack.after()));
        yes(returning.works().get(plan.workId()).ledger().returns().isEmpty()); // no committed receipt
        rejects(()->prepareOwnRefund(returning,WORLD,returning.revision(),DIM,plan,returnBefore,id(999),r.receiptId(),d.receiptId(),personal));
        rejects(()->prepareOwnRefund(returning,WORLD,returning.revision()-1,DIM,plan,returnBefore,d.contributor(),r.receiptId(),d.receiptId(),personal));
        rejects(()->prepareOwnRefund(returning,WORLD,returning.revision(),DIM,plan,returnBefore,d.contributor(),d.receiptId(),d.receiptId(),personal));
        rejects(()->prepareOwnRefund(returning,WORLD,returning.revision(),DIM,plan,returnBefore,d.contributor(),r.receiptId(),id(999),personal));
        rejects(()->prepareOwnRefund(funded,WORLD,funded.revision(),DIM,plan,returnBefore,d.contributor(),r.receiptId(),d.receiptId(),personal)); // no implied cancel
        rejects(()->prepareOwnRefund(returning,WORLD,returning.revision(),DIM,plan,returnBefore,d.contributor(),r.receiptId(),d.receiptId(),null));
        rejects(()->prepareOwnRefund(returning,WORLD,returning.revision(),DIM,plan,changedComponents,d.contributor(),r.receiptId(),d.receiptId(),personal));
        rejects(()->prepareOwnRefund(back.candidate(),WORLD,back.candidate().revision(),DIM,plan,back.after(),d.contributor(),id(8),d.receiptId(),personal));
        // Two contributors: the chosen exact receipt is returned, never a
        // different contributor or the rest of the ledger.
        var teamPlan=new Plan(id(31),"a".repeat(64),Map.of(ITEM,4));
        var teamBase=WorldFundingRegistry.open(WORLD).provision(WORLD,0,DIM,teamPlan);
        UUID alice=id(32),bob=id(33),aReceipt=id(34),bReceipt=id(35);
        var aDeposit=prepareOwnDeposit(teamBase,WORLD,teamBase.revision(),DIM,teamPlan,snapshot(4,0),alice,aReceipt,ITEM,2);
        var bobBefore=new Physical(WORLD,DIM,slot(23,3),slot(24,0),WIT);
        var bDeposit=prepareOwnDeposit(aDeposit.candidate(),WORLD,aDeposit.candidate().revision(),DIM,teamPlan,bobBefore,bob,bReceipt,ITEM,2);
        var teamReturning=bDeposit.candidate().requestReturn(WORLD,bDeposit.candidate().revision(),DIM,teamPlan);
        var aliceReturnBefore=new Physical(WORLD,DIM,slot(21,2),slot(20,2),WIT);
        rejects(()->prepareOwnRefund(teamReturning,WORLD,teamReturning.revision(),DIM,teamPlan,aliceReturnBefore,alice,id(36),bReceipt,bDeposit));
        rejects(()->prepareOwnRefund(teamReturning,WORLD,teamReturning.revision(),DIM,teamPlan,aliceReturnBefore,alice,id(36),aReceipt,bDeposit));
        var own=prepareOwnRefund(teamReturning,WORLD,teamReturning.revision(),DIM,teamPlan,aliceReturnBefore,alice,id(36),aReceipt,aDeposit);
        var candidateLedger=own.candidate().works().get(teamPlan.workId()).ledger();
        yes(candidateLedger.phase()==Phase.RETURNING&&candidateLedger.unreturned().size()==1&&candidateLedger.unreturned().containsKey(bReceipt));
        yes(candidateLedger.returns().get(id(36)).contributor().equals(alice)&&candidateLedger.returns().get(id(36)).amount()==2);
        yes(teamReturning.works().get(teamPlan.workId()).ledger().unreturned().size()==2);
        rejects(()->prepareOwnRefund(own.candidate(),WORLD,own.candidate().revision(),DIM,teamPlan,aliceReturnBefore,alice,id(37),aReceipt,aDeposit)); // cannot return same receipt twice
        var bobReturnBefore=new Physical(WORLD,DIM,slot(24,2),slot(23,1),WIT);
        var bobOwn=prepareOwnRefund(own.candidate(),WORLD,own.candidate().revision(),DIM,teamPlan,bobReturnBefore,bob,id(37),bReceipt,bDeposit);
        yes(bobOwn.candidate().works().get(teamPlan.workId()).ledger().phase()==Phase.RETURNED);
        System.out.println("FundingTransferRecovery: "+assertions+" assertions passed");
    }
}
