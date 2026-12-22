import fr.tlc.expedition.core.FundingTransferRecovery;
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
    public static void main(String[] args) {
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
        System.out.println("FundingTransferRecovery: "+assertions+" assertions passed");
    }
}
