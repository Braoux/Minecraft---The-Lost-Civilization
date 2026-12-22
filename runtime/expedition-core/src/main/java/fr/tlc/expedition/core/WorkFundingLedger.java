package fr.tlc.expedition.core;

import java.util.*;

/**
 * Pure immutable accounting for one quoted work plan. A receipt is an input
 * verified by the host, never an instruction to debit, pay or alter blocks.
 * The server adapter must persist actual inventory events and this snapshot
 * atomically or reconcile them; this model alone provides neither guarantee.
 */
public record WorkFundingLedger(Plan plan, Phase phase, Map<UUID, Deposit> deposits,
                                Map<UUID, ReturnReceipt> returns) {
    public static final int MAX_UNITS = 4096, MAX_MATERIALS = 32, MAX_RECEIPTS = 256;
    public enum Phase { FUNDING, READY_TO_PROPOSE, RETURNING, RETURNED }

    private static void need(boolean condition, String reason) {
        if (!condition) throw new IllegalArgumentException(reason);
    }
    private static boolean pin(String digest) {
        return digest != null && digest.matches("[0-9a-f]{64}");
    }
    private static boolean material(String id) {
        return id != null && id.length() <= 128 && id.matches("[a-z0-9_.-]+:[a-z0-9_./-]+");
    }
    private static boolean units(int quantity) { return quantity >= 1 && quantity <= MAX_UNITS; }

    public record Plan(UUID workId, String exactDigest, Map<String, Integer> bill) {
        public Plan {
            need(workId != null && pin(exactDigest) && bill != null && !bill.isEmpty() && bill.size() <= MAX_MATERIALS, "plan");
            int total = 0;
            for (var entry : bill.entrySet()) {
                need(material(entry.getKey()) && entry.getValue() != null && units(entry.getValue()), "bill");
                total = Math.addExact(total, entry.getValue());
            }
            need(total <= MAX_UNITS, "total bill");
            bill = Collections.unmodifiableMap(new TreeMap<>(bill));
        }
    }

    /** One actual host-verified material deposit into the isolated work escrow. */
    public record Deposit(UUID receiptId, UUID workId, String planDigest, UUID contributor, String item, int amount) {
        public Deposit {
            need(receiptId != null && workId != null && pin(planDigest) && contributor != null && material(item) && units(amount), "deposit");
        }
    }

    /** One actual host-verified exact return of an earlier deposit to its contributor. */
    public record ReturnReceipt(UUID receiptId, UUID workId, String planDigest, UUID depositId, UUID contributor,
                                String item, int amount) {
        public ReturnReceipt {
            need(receiptId != null && workId != null && pin(planDigest) && depositId != null && contributor != null && material(item)
                 && units(amount) && !receiptId.equals(depositId), "return");
        }
    }

    public WorkFundingLedger {
        need(plan != null && phase != null && deposits != null && returns != null
             && deposits.size() <= MAX_RECEIPTS && returns.size() <= deposits.size(), "snapshot bounds");
        var totals = new TreeMap<String,Integer>();
        for (var e : deposits.entrySet()) {
            var d = e.getValue();
            need(d != null && d.receiptId.equals(e.getKey()) && plan.workId.equals(d.workId) && plan.exactDigest.equals(d.planDigest)
                 && plan.bill.containsKey(d.item), "deposit binding");
            totals.merge(d.item, d.amount, Math::addExact);
            need(totals.get(d.item) <= plan.bill.get(d.item), "overfunded");
        }
        var returnedDeposits = new HashSet<UUID>();
        for (var e : returns.entrySet()) {
            var r = e.getValue();
            need(r != null && r.receiptId.equals(e.getKey()) && !deposits.containsKey(e.getKey())
                 && plan.workId.equals(r.workId) && plan.exactDigest.equals(r.planDigest) && returnedDeposits.add(r.depositId), "return binding");
            var d = deposits.get(r.depositId);
            need(d != null && d.contributor.equals(r.contributor) && d.item.equals(r.item) && d.amount == r.amount,
                 "return differs from deposit");
        }
        switch (phase) {
            case FUNDING -> need(returns.isEmpty(), "funding has returns");
            case READY_TO_PROPOSE -> need(returns.isEmpty() && totals.equals(plan.bill), "not fully funded");
            case RETURNING -> need(returns.size() < deposits.size(), "nothing left to return");
            case RETURNED -> need(returns.size() == deposits.size(), "unreturned deposit");
        }
        deposits = Map.copyOf(deposits);
        returns = Map.copyOf(returns);
    }

    public static WorkFundingLedger open(Plan plan) {
        return new WorkFundingLedger(plan, Phase.FUNDING, Map.of(), Map.of());
    }

    public Map<String,Integer> depositedTotals() {
        var totals = new TreeMap<String,Integer>();
        deposits.values().forEach(d -> totals.merge(d.item, d.amount, Math::addExact));
        return Collections.unmodifiableMap(totals);
    }

    public Map<UUID,Deposit> unreturned() {
        var pending = new TreeMap<>(deposits);
        returns.values().forEach(r -> pending.remove(r.depositId));
        return Collections.unmodifiableMap(pending);
    }

    /** Redelivery of an identical receipt is a no-op, even after a state transition. */
    public WorkFundingLedger recordVerifiedDeposit(Deposit receipt) {
        need(receipt != null, "deposit required");
        var prior = deposits.get(receipt.receiptId);
        if (prior != null) {
            need(prior.equals(receipt), "contradictory deposit receipt");
            return this;
        }
        need(phase == Phase.FUNDING && !returns.containsKey(receipt.receiptId), "cannot accept deposit");
        var next = new HashMap<>(deposits); next.put(receipt.receiptId, receipt);
        return new WorkFundingLedger(plan, phase, next, returns);
    }

    /** Funding exact is only ready to propose a verified work order, never permission to build. */
    public WorkFundingLedger prepareProposal() {
        if (phase == Phase.READY_TO_PROPOSE) return this;
        need(phase == Phase.FUNDING && depositedTotals().equals(plan.bill), "not fully funded");
        return new WorkFundingLedger(plan, Phase.READY_TO_PROPOSE, deposits, returns);
    }

    /** No external payment happens here; outstanding deposits remain explicit debts. */
    public WorkFundingLedger requestReturn() {
        if (phase == Phase.RETURNING || phase == Phase.RETURNED) return this;
        return new WorkFundingLedger(plan, deposits.isEmpty() ? Phase.RETURNED : Phase.RETURNING, deposits, returns);
    }

    public WorkFundingLedger recordVerifiedReturn(ReturnReceipt receipt) {
        need(receipt != null, "return required");
        var prior = returns.get(receipt.receiptId);
        if (prior != null) {
            need(prior.equals(receipt), "contradictory return receipt");
            return this;
        }
        need(phase == Phase.RETURNING && !deposits.containsKey(receipt.receiptId), "cannot record return");
        var next = new HashMap<>(returns); next.put(receipt.receiptId, receipt);
        return new WorkFundingLedger(plan, next.size() == deposits.size() ? Phase.RETURNED : Phase.RETURNING,
                                     deposits, next);
    }
}
