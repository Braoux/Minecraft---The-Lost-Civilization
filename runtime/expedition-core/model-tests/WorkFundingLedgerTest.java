import fr.tlc.expedition.core.WorkFundingLedger;
import fr.tlc.expedition.core.WorkFundingLedger.*;
import java.util.*;

public final class WorkFundingLedgerTest {
    static int checks;
    static final String PIN="a".repeat(64), OTHER="b".repeat(64), STONE="minecraft:stone", DIRT="minecraft:dirt";
    static final UUID A=new UUID(0,1), B=new UUID(0,2), WORK=new UUID(2,1), OTHER_WORK=new UUID(2,2);
    static UUID id(int n){return new UUID(1,n);}
    static void yes(boolean value,String what){checks++;if(!value)throw new AssertionError(what);}
    static void reject(Runnable op,String what){checks++;try{op.run();}catch(IllegalArgumentException ex){return;}throw new AssertionError(what);}
    static Deposit d(int n,UUID who,String item,int qty){return new Deposit(id(n),WORK,PIN,who,item,qty);}
    static ReturnReceipt r(int n,Deposit deposit){return new ReturnReceipt(id(n),WORK,PIN,deposit.receiptId(),deposit.contributor(),deposit.item(),deposit.amount());}
    static WorkFundingLedger open(){return WorkFundingLedger.open(new Plan(WORK,PIN,Map.of(STONE,3,DIRT,2)));}

    public static void main(String[] args) {
        var initial=open();var one=d(1,A,STONE,1);var two=d(2,B,STONE,2);var three=d(3,B,DIRT,2);
        var partial=initial.recordVerifiedDeposit(one);
        yes(initial.deposits().isEmpty(),"immutable source");
        yes(partial.recordVerifiedDeposit(one)==partial,"idempotent deposit");
        reject(()->partial.recordVerifiedDeposit(d(1,B,STONE,1)),"contradictory receipt");
        reject(()->partial.recordVerifiedDeposit(d(4,A,STONE,3)),"overfund");
        reject(()->partial.recordVerifiedDeposit(d(4,A,"minecraft:gold_block",1)),"wrong item");
        reject(()->partial.recordVerifiedDeposit(new Deposit(id(4),WORK,OTHER,A,STONE,1)),"wrong plan");
        reject(()->partial.recordVerifiedDeposit(new Deposit(id(4),OTHER_WORK,PIN,A,STONE,1)),"wrong work");
        reject(partial::prepareProposal,"not funded");
        var ready=partial.recordVerifiedDeposit(two).recordVerifiedDeposit(three).prepareProposal();
        yes(ready.phase()==Phase.READY_TO_PROPOSE,"exact funded");
        yes(ready.depositedTotals().equals(ready.plan().bill()),"totals exact");
        yes(ready.prepareProposal()==ready,"proposal idempotent");
        yes(ready.recordVerifiedDeposit(one)==ready,"replay after proposal");
        reject(()->ready.recordVerifiedDeposit(d(4,A,STONE,1)),"closed deposits");
        reject(()->ready.recordVerifiedReturn(r(10,one)),"no unsolicited return");
        var owing=ready.requestReturn();
        yes(owing.phase()==Phase.RETURNING&&owing.unreturned().size()==3,"return debt");
        reject(()->owing.recordVerifiedReturn(new ReturnReceipt(id(10),WORK,PIN,one.receiptId(),B,one.item(),1)),"wrong contributor");
        reject(()->owing.recordVerifiedReturn(new ReturnReceipt(id(10),WORK,PIN,one.receiptId(),A,one.item(),2)),"wrong amount");
        reject(()->owing.recordVerifiedReturn(new ReturnReceipt(id(2),WORK,PIN,one.receiptId(),A,one.item(),1)),"receipt collision");
        reject(()->owing.recordVerifiedReturn(new ReturnReceipt(id(10),WORK,OTHER,one.receiptId(),A,one.item(),1)),"wrong plan return");
        reject(()->owing.recordVerifiedReturn(new ReturnReceipt(id(10),OTHER_WORK,PIN,one.receiptId(),A,one.item(),1)),"wrong work return");
        var first=owing.recordVerifiedReturn(r(10,one));
        yes(first.recordVerifiedReturn(r(10,one))==first&&first.unreturned().size()==2,"return replay");
        reject(()->first.recordVerifiedReturn(r(11,one)),"double return distinct receipt");
        reject(()->first.recordVerifiedReturn(new ReturnReceipt(id(10),WORK,PIN,two.receiptId(),B,two.item(),2)),"changed receipt");
        var finished=first.recordVerifiedReturn(r(11,two)).recordVerifiedReturn(r(12,three));
        yes(finished.phase()==Phase.RETURNED&&finished.unreturned().isEmpty(),"returned exact");
        yes(finished.requestReturn()==finished&&finished.recordVerifiedReturn(r(12,three))==finished,"terminal replay");
        yes(initial.requestReturn().phase()==Phase.RETURNED,"empty return");
        yes(partial.requestReturn().recordVerifiedReturn(r(10,one)).phase()==Phase.RETURNED,"incomplete funding can return");
        yes(new WorkFundingLedger(finished.plan(),finished.phase(),finished.deposits(),finished.returns()).equals(finished),"snapshot restore");
        reject(()->new WorkFundingLedger(ready.plan(),Phase.READY_TO_PROPOSE,partial.deposits(),Map.of()),"impossible ready");
        reject(()->new WorkFundingLedger(ready.plan(),Phase.RETURNED,ready.deposits(),first.returns()),"impossible returned");
        reject(()->new WorkFundingLedger(ready.plan(),Phase.RETURNING,finished.deposits(),finished.returns()),"impossible returning");
        reject(()->new WorkFundingLedger(ready.plan(),Phase.FUNDING,first.deposits(),first.returns()),"funding with return");
        reject(()->new WorkFundingLedger(ready.plan(),Phase.FUNDING,Map.of(id(99),one),Map.of()),"receipt id binding");
        reject(()->new WorkFundingLedger(ready.plan(),Phase.FUNDING,Map.of(id(1),d(1,A,STONE,4)),Map.of()),"overfunded restore");
        reject(()->new Plan(WORK,PIN,Map.of(STONE,4096,DIRT,1)),"bill bounds");
        reject(()->new Plan(WORK,PIN,Map.of()),"empty bill");
        reject(()->new Plan(WORK,OTHER,Map.of("INVALID",1)),"item syntax");
        reject(()->new Deposit(id(4),WORK,PIN,A,DIRT,0),"amount bound");
        var editable=new HashMap<String,Integer>();editable.put(STONE,1);
        var plan=new Plan(WORK,PIN,editable);editable.put(STONE,3);
        yes(plan.bill().get(STONE)==1,"defensive bill");
        var many=WorkFundingLedger.open(new Plan(WORK,PIN,Map.of(STONE,4096)));
        for(int i=1;i<=256;i++)many=many.recordVerifiedDeposit(d(i,A,STONE,1));
        var capped=many;reject(()->capped.recordVerifiedDeposit(d(257,A,STONE,1)),"receipt limit");
        System.out.println("WorkFundingLedger: "+checks+" assertions passed");
    }
}
