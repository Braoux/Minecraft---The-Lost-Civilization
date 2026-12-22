package fr.tlc.lab;

import java.util.*;
import java.util.function.UnaryOperator;
import fr.tlc.expedition.core.WorkFundingLedger;
import static fr.tlc.expedition.core.WorkFundingLedger.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BarrelBlockEntity;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;

/** Synthetic dedicated slots only. No permission, escrow, crash recovery or real receipts. */
@GameTestHolder("tlc_gametest")
@PrefixGameTestTemplate(false)
public final class FundingTransferProbeTests {
    private static final String PAD="reconstruction_probe_pad", ITEM="minecraft:stone";
    private static final int FLAGS=Block.UPDATE_CLIENTS|Block.UPDATE_KNOWN_SHAPE;
    private record Layout(BlockPos wallet, BlockPos escrow, BlockPos witness) {}
    private record Cells(ServerLevel level, Layout p, BarrelBlockEntity wallet, BarrelBlockEntity escrow) {}
    private enum Status { APPLIED, REPLAY, REFUSED }
    private record Outcome(Status status, WorkFundingLedger ledger) {}
    private static UUID id(long n){return new UUID(0x153,n);}
    private static void must(boolean yes){if(!yes)throw new AssertionError("funding transfer invariant");}
    private static ItemStack stone(int n){return n==0?ItemStack.EMPTY:new ItemStack(Items.STONE,n);}
    private static boolean same(ItemStack x,ItemStack y){
        return x.isEmpty()?y.isEmpty():!y.isEmpty()&&x.getCount()==y.getCount()
            &&ItemStack.isSameItemSameComponents(x,y);
    }
    private static boolean simple(ItemStack s){return s.isEmpty()||ItemStack.isSameItemSameComponents(s,stone(1));}
    private static List<ItemStack> inventory(BarrelBlockEntity b){
        var out=new ArrayList<ItemStack>(b.getContainerSize());
        for(int i=0;i<b.getContainerSize();i++)out.add(b.getItem(i).copy());
        return out;
    }
    private static boolean inventoryMatches(BarrelBlockEntity b,List<ItemStack> before,ItemStack expectedZero){
        if(before.size()!=b.getContainerSize()||!same(b.getItem(0),expectedZero))return false;
        for(int i=1;i<before.size();i++)if(!same(b.getItem(i),before.get(i)))return false;
        return true;
    }
    private static boolean loaded(ServerLevel l,Layout p){
        return l.hasChunkAt(p.wallet())&&l.hasChunkAt(p.wallet().below())&&l.hasChunkAt(p.escrow())
            &&l.hasChunkAt(p.escrow().below())&&l.hasChunkAt(p.witness());
    }
    private static boolean footprint(Cells c){
        var l=c.level();var p=c.p();
        return loaded(l,p)&&!p.wallet().equals(p.escrow())&&c.wallet()!=c.escrow()
            &&l.getBlockState(p.wallet())==Blocks.BARREL.defaultBlockState()
            &&l.getBlockState(p.escrow())==Blocks.BARREL.defaultBlockState()
            &&l.getBlockEntity(p.wallet())==c.wallet()&&l.getBlockEntity(p.escrow())==c.escrow()
            &&l.getBlockState(p.wallet().below())==Blocks.STONE.defaultBlockState()
            &&l.getBlockState(p.escrow().below())==Blocks.STONE.defaultBlockState()
            &&l.getBlockState(p.witness())==Blocks.AIR.defaultBlockState();
    }
    private static Cells setup(GameTestHelper h,ItemStack wallet,ItemStack escrow){
        var l=h.getLevel();must(l.getServer().isSameThread());
        var rel=PadTests.templateOrigin(h);var anchor=h.absolutePos(rel);
        must(h.absolutePos(rel.east()).equals(anchor.east())&&h.absolutePos(rel.south()).equals(anchor.south()));
        var p=new Layout(anchor.offset(0,1,0),anchor.offset(4,1,0),anchor.offset(2,1,1));
        must(loaded(l,p)&&l.getBlockState(p.wallet())==Blocks.AIR.defaultBlockState()
            &&l.getBlockState(p.escrow())==Blocks.AIR.defaultBlockState()
            &&l.getBlockState(p.wallet().below())==Blocks.STONE.defaultBlockState()
            &&l.getBlockState(p.escrow().below())==Blocks.STONE.defaultBlockState()
            &&l.getBlockState(p.witness())==Blocks.AIR.defaultBlockState());
        must(l.setBlock(p.wallet(),Blocks.BARREL.defaultBlockState(),FLAGS));
        must(l.setBlock(p.escrow(),Blocks.BARREL.defaultBlockState(),FLAGS));
        if(!(l.getBlockEntity(p.wallet()) instanceof BarrelBlockEntity w)
           ||!(l.getBlockEntity(p.escrow()) instanceof BarrelBlockEntity e))throw new AssertionError("barrels absent");
        w.setItem(0,wallet.copy());e.setItem(0,escrow.copy());
        w.setItem(1,new ItemStack(Items.DIRT,2));e.setItem(1,new ItemStack(Items.COBBLESTONE,3));
        var c=new Cells(l,p,w,e);must(footprint(c));return c;
    }
    private static Plan plan(){return new Plan(id(1),"a".repeat(64),Map.of(ITEM,2));}
    private static Deposit receipt(Plan p){return new Deposit(id(2),p.workId(),p.exactDigest(),id(4),ITEM,2);}
    private static ReturnReceipt refund(Plan p,Deposit d){
        return new ReturnReceipt(id(3),p.workId(),p.exactDigest(),d.receiptId(),d.contributor(),d.item(),d.amount());
    }
    private static Outcome deposit(Cells c,WorkFundingLedger cur,Deposit d,int expectedWallet,int expectedEscrow){
        if(!ITEM.equals(d.item()))return new Outcome(Status.REFUSED,cur);
        return transfer(c,cur,d.amount(),true,expectedWallet,expectedEscrow,x->x.recordVerifiedDeposit(d));
    }
    private static Outcome refund(Cells c,WorkFundingLedger cur,ReturnReceipt r,int expectedWallet,int expectedEscrow){
        if(!ITEM.equals(r.item()))return new Outcome(Status.REFUSED,cur);
        return transfer(c,cur,r.amount(),false,expectedWallet,expectedEscrow,x->x.recordVerifiedReturn(r));
    }
    private static Outcome transfer(Cells c,WorkFundingLedger cur,int count,boolean intoEscrow,
                                    int expectedWallet,int expectedEscrow,UnaryOperator<WorkFundingLedger> transition){
        must(c.level().getServer().isSameThread());
        WorkFundingLedger candidate;
        try{candidate=transition.apply(cur);}catch(IllegalArgumentException denied){return new Outcome(Status.REFUSED,cur);}
        // Exact logical replay is not a new native transfer or a proof that old inventory state still matches.
        if(candidate==cur)return new Outcome(Status.REPLAY,cur);
        if(!footprint(c))return new Outcome(Status.REFUSED,cur);
        var src=intoEscrow?c.wallet():c.escrow();var dst=intoEscrow?c.escrow():c.wallet();
        var a=inventory(src);var b=inventory(dst);var s=a.get(0);var d=b.get(0);
        int beforeSrc=s.getCount(),beforeDst=d.getCount();
        int expectedSrc=intoEscrow?expectedWallet:expectedEscrow;
        int expectedDst=intoEscrow?expectedEscrow:expectedWallet;
        int max=Math.min(dst.getMaxStackSize(),stone(1).getMaxStackSize());
        if(!simple(s)||!simple(d)||beforeSrc!=expectedSrc||beforeDst!=expectedDst||count<=0
           ||beforeSrc<count||count>max-beforeDst)return new Outcome(Status.REFUSED,cur);
        var ss=stone(beforeSrc-count);var dd=stone(beforeDst+count);
        src.setItem(0,ss);
        // If callbacks or unrelated changes surprise us, fail the test and never claim a receipt.
        must(footprint(c)&&inventoryMatches(src,a,ss)&&inventoryMatches(dst,b,d));
        dst.setItem(0,dd);src.setChanged();dst.setChanged();
        must(footprint(c)&&inventoryMatches(src,a,ss)&&inventoryMatches(dst,b,dd));
        must(src.getItem(0).getCount()+dst.getItem(0).getCount()==beforeSrc+beforeDst);
        return new Outcome(Status.APPLIED,candidate);
    }
    private static void cleanSlots(Cells c,int w,int e){
        must(footprint(c)&&same(c.wallet().getItem(0),stone(w))&&same(c.escrow().getItem(0),stone(e)));
        must(same(c.wallet().getItem(1),new ItemStack(Items.DIRT,2))
             &&same(c.escrow().getItem(1),new ItemStack(Items.COBBLESTONE,3)));
        for(int i=2;i<c.wallet().getContainerSize();i++)must(c.wallet().getItem(i).isEmpty());
        for(int i=2;i<c.escrow().getContainerSize();i++)must(c.escrow().getItem(i).isEmpty());
    }
    @GameTest(template=PAD,timeoutTicks=20)
    public static void fundingTransferDepositReturnAndReplay(GameTestHelper h){
        var c=setup(h,stone(5),stone(0));var p=plan();var d=receipt(p);var start=open(p);
        var filled=deposit(c,start,d,5,0);
        must(filled.status()==Status.APPLIED&&filled.ledger().deposits().get(d.receiptId()).equals(d));
        cleanSlots(c,3,2);
        var replay=deposit(c,filled.ledger(),d,5,0);
        must(replay.status()==Status.REPLAY&&replay.ledger()==filled.ledger());cleanSlots(c,3,2);
        var returning=filled.ledger().prepareProposal().requestReturn();var r=refund(p,d);
        var done=refund(c,returning,r,3,2);
        must(done.status()==Status.APPLIED&&done.ledger().phase()==Phase.RETURNED
             &&done.ledger().returns().get(r.receiptId()).depositId().equals(d.receiptId())
             &&done.ledger().unreturned().isEmpty());cleanSlots(c,5,0);
        var again=refund(c,done.ledger(),r,3,2);
        must(again.status()==Status.REPLAY&&again.ledger()==done.ledger());cleanSlots(c,5,0);
        System.out.println("TLC_FUNDING_TRANSFER ROUND_TRIP_OK");h.succeed();
    }
    @GameTest(template=PAD,timeoutTicks=20)
    public static void fundingTransferRefusesStockCapacityAndCustom(GameTestHelper h){
        var c=setup(h,stone(1),stone(0));var p=plan();var d=receipt(p);var start=open(p);
        var low=deposit(c,start,d,1,0);must(low.status()==Status.REFUSED&&low.ledger()==start);cleanSlots(c,1,0);
        c.wallet().setItem(0,stone(3));c.escrow().setItem(0,stone(63));
        var full=deposit(c,start,d,3,63);must(full.status()==Status.REFUSED&&full.ledger()==start);cleanSlots(c,3,63);
        c.escrow().setItem(0,ItemStack.EMPTY);
        var custom=stone(3);custom.set(DataComponents.CUSTOM_NAME,Component.literal("fixture"));
        for(var bad:List.of(new ItemStack(Items.DIRT,3),custom)){
            c.wallet().setItem(0,bad.copy());var a=inventory(c.wallet());var b=inventory(c.escrow());
            var wrong=deposit(c,start,d,3,0);must(wrong.status()==Status.REFUSED&&wrong.ledger()==start
                &&footprint(c)&&inventoryMatches(c.wallet(),a,bad)&&inventoryMatches(c.escrow(),b,ItemStack.EMPTY));
        }
        // Opposite direction must check capacity too. A synthetic successfully funded state is
        // paired with an escrow slot containing exactly its contribution.
        var funded=start.recordVerifiedDeposit(d).prepareProposal().requestReturn();
        c.wallet().setItem(0,stone(63));c.escrow().setItem(0,stone(2));
        var badReturn=refund(c,funded,refund(p,d),63,2);
        must(badReturn.status()==Status.REFUSED&&badReturn.ledger()==funded);cleanSlots(c,63,2);
        c.wallet().setItem(0,stone(0));c.escrow().setItem(0,stone(1));
        var missingReturn=refund(c,funded,refund(p,d),0,1);
        must(missingReturn.status()==Status.REFUSED&&missingReturn.ledger()==funded);cleanSlots(c,0,1);
        System.out.println("TLC_FUNDING_TRANSFER STOCK_REFUSALS_OK");h.succeed();
    }
    @GameTest(template=PAD,timeoutTicks=20)
    public static void fundingTransferRefusesStaleConflictAndWrongPhase(GameTestHelper h){
        var c=setup(h,stone(5),stone(0));var p=new Plan(id(1),"a".repeat(64),Map.of(ITEM,4));var d=receipt(p);var start=open(p);
        c.wallet().setItem(0,stone(4));
        var late=deposit(c,start,d,5,0);must(late.status()==Status.REFUSED&&late.ledger()==start);cleanSlots(c,4,0);
        must(c.level().setBlock(c.p().witness(),Blocks.DIRT.defaultBlockState(),FLAGS));
        var w=inventory(c.wallet());var e=inventory(c.escrow());
        var witness=deposit(c,start,d,4,0);
        must(witness.status()==Status.REFUSED&&witness.ledger()==start&&inventoryMatches(c.wallet(),w,stone(4))
             &&inventoryMatches(c.escrow(),e,ItemStack.EMPTY)
             &&c.level().getBlockState(c.p().witness())==Blocks.DIRT.defaultBlockState());
        must(c.level().setBlock(c.p().witness(),Blocks.AIR.defaultBlockState(),FLAGS));
        var applied=deposit(c,start,d,4,0);
        must(applied.status()==Status.APPLIED&&applied.ledger().phase()==Phase.FUNDING);cleanSlots(c,2,2);
        // Here the bill still permits two more units. A distinct valid ID with the changed contributor
        // is the positive control for a receipt-specific refusal, not merely a closed phase or ceiling.
        var conflicting=new Deposit(d.receiptId(),p.workId(),p.exactDigest(),id(99),ITEM,d.amount());
        var clash=deposit(c,applied.ledger(),conflicting,2,2);
        must(clash.status()==Status.REFUSED&&clash.ledger()==applied.ledger());cleanSlots(c,2,2);
        var second=new Deposit(id(20),p.workId(),p.exactDigest(),id(99),ITEM,2);
        var funded=deposit(c,applied.ledger(),second,2,2);
        must(funded.status()==Status.APPLIED&&funded.ledger().deposits().get(second.receiptId()).equals(second));cleanSlots(c,0,4);
        var ready=funded.ledger().prepareProposal();
        var reversedTooSoon=refund(c,ready,refund(p,d),0,4);
        must(reversedTooSoon.status()==Status.REFUSED&&reversedTooSoon.ledger()==ready);cleanSlots(c,0,4);
        var returning=ready.requestReturn();
        var wrong=new ReturnReceipt(id(3),p.workId(),p.exactDigest(),d.receiptId(),id(99),ITEM,2);
        var badReturn=refund(c,returning,wrong,0,4);
        must(badReturn.status()==Status.REFUSED&&badReturn.ledger()==returning);cleanSlots(c,0,4);
        System.out.println("TLC_FUNDING_TRANSFER CONFLICT_REFUSALS_OK");h.succeed();
    }
}
