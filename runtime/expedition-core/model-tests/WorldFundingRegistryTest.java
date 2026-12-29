import fr.tlc.expedition.core.WorldFundingRegistry;
import fr.tlc.expedition.core.WorkFundingLedger;
import fr.tlc.expedition.core.WorkFundingBoard;
import static fr.tlc.expedition.core.WorldFundingRegistry.*;
import static fr.tlc.expedition.core.WorkFundingLedger.*;
import java.util.*;

public final class WorldFundingRegistryTest {
    private static int assertions;
    private static UUID id(long n){return new UUID(0xaa,n);}
    private static final UUID WORLD=id(100), OTHER=id(101);
    private static final String A="minecraft:overworld", B="minecraft:the_nether", STONE="minecraft:stone";
    private static void ok(boolean b){assertions++;if(!b)throw new AssertionError();}
    private static void denied(Runnable go){assertions++;try{go.run();}catch(IllegalArgumentException ex){return;}throw new AssertionError("accepted invalid");}
    private static Plan plan(long n,String hash,int amount){return new Plan(id(n),hash.repeat(64),Map.of(STONE,amount));}
    private static Deposit deposit(long n,Plan p,long actor,int qty){return new Deposit(id(n),p.workId(),p.exactDigest(),id(actor),STONE,qty);}
    private static ReturnReceipt refund(long n,Plan p,Deposit d){return new ReturnReceipt(id(n),p.workId(),p.exactDigest(),d.receiptId(),d.contributor(),d.item(),d.amount());}

    public static void main(String[] args) {
        var quoteA=new Plan(id(201),"a".repeat(64),Map.of(STONE,6,"minecraft:oak_planks",3,"minecraft:dirt",2));
        var quoteB=new Plan(id(202),"b".repeat(64),Map.of(STONE,4,"minecraft:dirt",2,"minecraft:sand",5));
        var diff=WorkFundingBoard.differences(quoteA,quoteB).orElseThrow();
        ok(diff.size()==3);
        ok(diff.get(0).equals(new WorkFundingBoard.QuoteDifference("minecraft:oak_planks",3,0))&&diff.get(0).delta()==-3);
        ok(diff.get(1).equals(new WorkFundingBoard.QuoteDifference("minecraft:sand",0,5))&&diff.get(1).delta()==5);
        ok(diff.get(2).equals(new WorkFundingBoard.QuoteDifference(STONE,6,4))&&diff.get(2).delta()==-2);
        ok(WorkFundingBoard.differences(quoteA,quoteA).isEmpty());
        ok(WorkFundingBoard.differences(quoteA,null).isEmpty());
        ok(WorkFundingBoard.differences(quoteA,new Plan(id(203),"c".repeat(64),quoteA.bill())).orElseThrow().isEmpty());
        ok(WorkFundingBoard.differences(quoteA,new Plan(id(204),quoteA.exactDigest(),quoteB.bill())).isEmpty());
        boolean immutable=false;try{diff.clear();}catch(UnsupportedOperationException expected){immutable=true;}ok(immutable);
        var p=plan(1,"a",1);var q=plan(2,"b",1);
        var d=deposit(10,p,1000,1);var e=deposit(11,q,1001,1);
        var start=WorldFundingRegistry.open(WORLD);
        ok(start.revision()==0&&start.works().isEmpty());
        denied(()->start.provision(OTHER,0,A,p));
        denied(()->start.recordVerifiedDeposit(WORLD,0,A,p,d));
        var one=start.provision(WORLD,0,A,p);
        ok(one.revision()==1&&start.works().isEmpty());
        ok(one.provision(WORLD,1,A,p)==one);
        denied(()->one.provision(WORLD,0,A,p));
        denied(()->one.provision(WORLD,1,B,p));
        denied(()->one.provision(WORLD,1,A,plan(1,"a",2)));
        var two=one.provision(WORLD,1,B,q);
        ok(two.revision()==2&&two.works().size()==2&&two.receiptOwner(d.receiptId()).isEmpty());
        denied(()->two.recordVerifiedDeposit(WORLD,2,B,p,d));
        denied(()->two.recordVerifiedDeposit(WORLD,2,A,plan(1,"a",2),d));
        denied(()->two.recordVerifiedDeposit(WORLD,2,A,p,e));
        var funded=two.recordVerifiedDeposit(WORLD,2,A,p,d);
        ok(funded.revision()==3&&two.receiptOwner(d.receiptId()).isEmpty());
        ok(funded.receiptOwner(d.receiptId()).orElseThrow().equals(new ReceiptBinding(p.workId(),A,ReceiptKind.DEPOSIT)));
        ok(funded.recordVerifiedDeposit(WORLD,3,A,p,d)==funded);
        denied(()->funded.recordVerifiedDeposit(WORLD,2,A,p,d));
        denied(()->funded.recordVerifiedDeposit(WORLD,3,A,p,deposit(10,p,999,1)));
        denied(()->funded.recordVerifiedDeposit(WORLD,3,B,q,deposit(10,q,1001,1)));
        var both=funded.recordVerifiedDeposit(WORLD,3,B,q,e);
        ok(both.revision()==4);
        var ready=both.prepareProposal(WORLD,4,A,p);
        ok(ready.revision()==5&&ready.works().get(p.workId()).ledger().phase()==Phase.READY_TO_PROPOSE);
        ok(ready.prepareProposal(WORLD,5,A,p)==ready);
        var returning=ready.requestReturn(WORLD,5,A,p);
        ok(returning.revision()==6);
        ok(returning.requestReturn(WORLD,6,A,p)==returning);
        denied(()->returning.recordVerifiedReturn(WORLD,6,A,p,refund(11,p,d)));
        denied(()->returning.recordVerifiedReturn(WORLD,6,A,p,new ReturnReceipt(id(12),p.workId(),p.exactDigest(),e.receiptId(),d.contributor(),d.item(),1)));
        var back=refund(12,p,d);var done=returning.recordVerifiedReturn(WORLD,6,A,p,back);
        ok(done.revision()==7&&done.works().get(p.workId()).ledger().phase()==Phase.RETURNED);
        ok(done.receiptOwner(back.receiptId()).orElseThrow().kind()==ReceiptKind.RETURN);
        ok(done.recordVerifiedReturn(WORLD,7,A,p,back)==done);
        ok(done.provision(WORLD,7,A,p)==done && done.works().get(p.workId()).ledger().phase()==Phase.RETURNED);
        denied(()->done.recordVerifiedReturn(WORLD,6,A,p,back));
        denied(()->done.recordVerifiedDeposit(WORLD,7,B,q,deposit(12,q,1001,1)));
        var p2=plan(3,"c",1);
        var three=done.provision(WORLD,7,B,p2);
        denied(()->three.recordVerifiedDeposit(WORLD,8,B,p2,deposit(10,p2,1001,1)));
        // A syntactically valid local ledger is not sufficient to restore a globally duplicate receipt.
        var dup=WorkFundingLedger.open(p2).recordVerifiedDeposit(deposit(12,p2,1002,1));
        var conflicting=new HashMap<>(three.works()); conflicting.put(p2.workId(),new Entry(B,dup));
        denied(()->new WorldFundingRegistry(WORLD,8,conflicting));
        denied(()->new WorldFundingRegistry(WORLD,8,Map.of(id(99),new Entry(A,WorkFundingLedger.open(p)))));
        denied(()->new Entry("bad",WorkFundingLedger.open(p)));
        var mutable=new HashMap<>(three.works());var snap=new WorldFundingRegistry(WORLD,8,mutable);mutable.clear();
        ok(snap.works().equals(three.works())&&snap.equals(three));
        denied(()->new WorldFundingRegistry(WORLD,Long.MAX_VALUE,Map.of()));
        denied(()->new WorldFundingRegistry(WORLD,0,one.works()));
        denied(()->new WorldFundingRegistry(WORLD,2,one.works()));
        denied(()->new WorldFundingRegistry(WORLD,6,three.works()));
        // Both possible histories with/without an explicit prepare before returning are representable.
        ok(new WorldFundingRegistry(WORLD,7,three.works()).works().equals(three.works()));
        denied(()->new WorldFundingRegistry(WORLD,9,three.works()));
        denied(()->new WorldFundingRegistry(WORLD,-1,Map.of()));
        var cap=WorldFundingRegistry.open(WORLD);
        for(int i=1;i<=MAX_ORDERS;i++)cap=cap.provision(WORLD,cap.revision(),A,plan(2000+i,"d",1));
        var capped=cap;denied(()->capped.provision(WORLD,capped.revision(),A,plan(3000,"d",1)));
        ok(capped.works().size()==MAX_ORDERS && capped.revision()==MAX_ORDERS);
        System.out.println("WorldFundingRegistry: "+assertions+" assertions passed");
    }
}
