package fr.tlc.lab;

import java.io.*;
import java.util.*;
import java.util.function.Consumer;
import fr.tlc.expedition.core.WorkFundingNbt;
import static fr.tlc.expedition.core.WorkFundingLedger.*;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.*;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;

@GameTestHolder("tlc_gametest")
@PrefixGameTestTemplate(false)
public final class FundingCodecProbeTests {
    private static UUID id(long n) { return new UUID(0xab, n); }
    private static void ok(boolean b) { if (!b) throw new AssertionError("funding NBT invariant"); }
    private static void bad(CompoundTag base, Plan expected, Consumer<CompoundTag> edit) {
        var copy = base.copy(); edit.accept(copy);
        try { WorkFundingNbt.decode(copy, expected); }
        catch (IllegalArgumentException ex) { return; }
        throw new AssertionError("malformed funding NBT accepted");
    }
    @GameTest(template = "placement_pad", timeoutTicks = 20)
    public static void fundingCodecRoundTrip(GameTestHelper h) throws IOException {
        String stone = "minecraft:stone", dirt = "minecraft:dirt";
        var p = new Plan(id(1), "a".repeat(64), Map.of(stone, 2, dirt, 1));
        var one = new Deposit(id(10), p.workId(), p.exactDigest(), id(3), stone, 2);
        var two = new Deposit(id(9), p.workId(), p.exactDigest(), id(4), dirt, 1);
        var returned = new ReturnReceipt(id(11), p.workId(), p.exactDigest(), one.receiptId(), id(3), stone, 2);
        var a = open(p).recordVerifiedDeposit(one).recordVerifiedDeposit(two).prepareProposal();
        var b = open(p).recordVerifiedDeposit(two).recordVerifiedDeposit(one).prepareProposal();
        ok(WorkFundingNbt.encode(a).equals(WorkFundingNbt.encode(b)));
        var partial = a.requestReturn().recordVerifiedReturn(returned);
        var out = new ByteArrayOutputStream();
        NbtIo.writeCompressed(WorkFundingNbt.encode(partial), out);
        var n = NbtIo.readCompressed(new ByteArrayInputStream(out.toByteArray()), NbtAccounter.create(65536));
        var r = WorkFundingNbt.decode(n, p);
        ok(r.equals(partial) && r.phase() == Phase.RETURNING && r.unreturned().keySet().equals(Set.of(two.receiptId())));
        ok(r.recordVerifiedReturn(returned) == r);
        var finalReceipt = new ReturnReceipt(id(12), p.workId(), p.exactDigest(), two.receiptId(), id(4), dirt, 1);
        var done = r.recordVerifiedReturn(finalReceipt);
        ok(WorkFundingNbt.decode(WorkFundingNbt.encode(done), p).phase() == Phase.RETURNED);
        bad(n,p,x->x.putString("version","1"));
        bad(n,p,x->x.putInt("version",2));
        bad(n,p,x->x.putInt("extra",1));
        bad(n,p,x->x.remove("returns"));
        bad(n,p,x->x.putString("phase","READY_TO_PROPOSE"));
        bad(n,p,x->x.putString("phase","RETURNED"));
        bad(n,p,x->x.getCompound("plan").putString("work",p.workId().toString().toUpperCase(Locale.ROOT)));
        bad(n,new Plan(p.workId(), "b".repeat(64), p.bill()),x->{});
        bad(n,p,x->x.getList("deposits",Tag.TAG_COMPOUND).getCompound(0).putString("digest","b".repeat(64)));
        bad(n,p,x->x.getList("returns",Tag.TAG_COMPOUND).getCompound(0).putInt("amount",1));
        bad(n,p,x->{ var rows=x.getCompound("plan").getList("bill",Tag.TAG_COMPOUND); rows.add(rows.getCompound(0).copy()); });
        bad(n,p,x->{ var rows=x.getList("deposits",Tag.TAG_COMPOUND); rows.add(rows.getCompound(0).copy()); });
        bad(n,p,x->{ var rows=x.getList("returns",Tag.TAG_COMPOUND); rows.add(rows.getCompound(0).copy()); });
        bad(n,p,x->{var rows=new ListTag();rows.add(StringTag.valueOf("bad"));x.put("deposits",rows);});
        bad(n,p,x->{ var rows=x.getList("deposits",Tag.TAG_COMPOUND);
            while(rows.size()<=MAX_RECEIPTS)rows.add(rows.getCompound(0).copy()); });
        System.out.println("TLC_FUNDING_CODEC_IN_MEMORY_PASS");
        h.succeed();
    }
}
