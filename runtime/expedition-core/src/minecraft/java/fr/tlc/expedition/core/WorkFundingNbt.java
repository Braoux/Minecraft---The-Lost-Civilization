package fr.tlc.expedition.core;

import java.util.*;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.Tag;
import static fr.tlc.expedition.core.WorkFundingLedger.*;

/** Strict, bounded NBT model codec only; no storage or receipt authority. */
public final class WorkFundingNbt {
    private WorkFundingNbt() {}

    public static CompoundTag encode(WorkFundingLedger ledger) {
        Objects.requireNonNull(ledger);
        var root = new CompoundTag();
        root.putInt("version", 1);
        root.putString("phase", ledger.phase().name());
        var plan = new CompoundTag();
        plan.putString("work", ledger.plan().workId().toString());
        plan.putString("digest", ledger.plan().exactDigest());
        var bill = new ListTag();
        new TreeMap<>(ledger.plan().bill()).forEach((item, amount) -> {
            var row = new CompoundTag(); row.putString("item", item); row.putInt("amount", amount); bill.add(row);
        });
        plan.put("bill", bill); root.put("plan", plan);
        var deposits = new ListTag();
        new TreeMap<>(ledger.deposits()).values().forEach(d -> deposits.add(receipt(d.receiptId(), d.workId(),
            d.planDigest(), d.contributor(), d.item(), d.amount())));
        root.put("deposits", deposits);
        var returns = new ListTag();
        new TreeMap<>(ledger.returns()).values().forEach(r -> {
            var row = receipt(r.receiptId(), r.workId(), r.planDigest(), r.contributor(), r.item(), r.amount());
            row.putString("deposit", r.depositId().toString()); returns.add(row);
        });
        root.put("returns", returns);
        return root;
    }

    public static WorkFundingLedger decode(CompoundTag root, Plan expected) {
        need(expected != null);
        keys(root, "version", "phase", "plan", "deposits", "returns");
        need(integer(root, "version") == 1);
        var phase = Phase.valueOf(string(root, "phase", 32));
        need(root.get("plan") instanceof CompoundTag);
        var planTag = root.getCompound("plan");
        keys(planTag, "work", "digest", "bill");
        var bill = new HashMap<String,Integer>();
        for (Tag tag : list(planTag, "bill", MAX_MATERIALS)) {
            var row = row(tag); keys(row, "item", "amount");
            need(bill.putIfAbsent(string(row, "item", 128), integer(row, "amount")) == null);
        }
        var plan = new Plan(uuid(planTag, "work"), string(planTag, "digest", 64), bill);
        need(expected.equals(plan));
        var deposits = new HashMap<UUID,Deposit>();
        var rawDeposits = list(root, "deposits", MAX_RECEIPTS);
        var rawReturns = list(root, "returns", rawDeposits.size());
        for (Tag tag : rawDeposits) {
            var row = row(tag); keys(row, "receipt", "work", "digest", "contributor", "item", "amount");
            var id = uuid(row, "receipt");
            var d = new Deposit(id, uuid(row, "work"), string(row, "digest", 64), uuid(row, "contributor"),
                string(row, "item", 128), integer(row, "amount"));
            need(deposits.putIfAbsent(id, d) == null);
        }
        var returns = new HashMap<UUID,ReturnReceipt>();
        for (Tag tag : rawReturns) {
            var row = row(tag); keys(row, "receipt", "work", "digest", "deposit", "contributor", "item", "amount");
            var id = uuid(row, "receipt");
            var r = new ReturnReceipt(id, uuid(row, "work"), string(row, "digest", 64), uuid(row, "deposit"),
                uuid(row, "contributor"), string(row, "item", 128), integer(row, "amount"));
            need(returns.putIfAbsent(id, r) == null);
        }
        return new WorkFundingLedger(plan, phase, deposits, returns);
    }

    private static CompoundTag receipt(UUID id, UUID work, String digest, UUID contributor, String item, int amount) {
        var row = new CompoundTag(); row.putString("receipt", id.toString()); row.putString("work", work.toString());
        row.putString("digest", digest); row.putString("contributor", contributor.toString());
        row.putString("item", item); row.putInt("amount", amount); return row;
    }
    private static void need(boolean valid) { if (!valid) throw new IllegalArgumentException("invalid funding NBT"); }
    private static void keys(CompoundTag tag, String... names) {
        need(tag != null && tag.getAllKeys().equals(Set.of(names)));
    }
    private static String string(CompoundTag tag, String key, int max) {
        need(tag.contains(key, Tag.TAG_STRING));
        String s = tag.getString(key); need(!s.isEmpty() && s.length() <= max); return s;
    }
    private static int integer(CompoundTag tag, String key) {
        need(tag.contains(key, Tag.TAG_INT)); return tag.getInt(key);
    }
    private static UUID uuid(CompoundTag tag, String key) {
        String s = string(tag, key, 36); var id = UUID.fromString(s); need(s.equals(id.toString())); return id;
    }
    private static ListTag list(CompoundTag tag, String key, int max) {
        Tag raw = tag.get(key); need(raw instanceof ListTag);
        var values = (ListTag) raw;
        need(values.size() <= max && (values.getElementType() == Tag.TAG_COMPOUND
            || values.isEmpty() && values.getElementType() == Tag.TAG_END));
        return values;
    }
    private static CompoundTag row(Tag t) { need(t instanceof CompoundTag); return (CompoundTag)t; }
}
