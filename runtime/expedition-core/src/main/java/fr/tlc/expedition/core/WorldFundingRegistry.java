package fr.tlc.expedition.core;

import java.util.*;

/**
 * Pure immutable index shared by all work orders in a declared world.
 * All receipts, scope and expected revision are supplied by a trusted host.
 * No disk, physical movement, concurrency primitive or authority to build.
 */
public record WorldFundingRegistry(UUID worldId, long revision, Map<UUID, Entry> works) {
    public static final int MAX_ORDERS = 64;
    public enum ReceiptKind { DEPOSIT, RETURN }

    public record Entry(String dimension, WorkFundingLedger ledger) {
        public Entry {
            need(validDimension(dimension) && ledger != null, "entry");
        }
    }

    public record ReceiptBinding(UUID workId, String dimension, ReceiptKind kind) {}

    private static void need(boolean condition, String reason) {
        if (!condition) throw new IllegalArgumentException(reason);
    }
    private static boolean validDimension(String id) {
        return id != null && id.length() <= 128 && id.matches("[a-z0-9_.-]+:[a-z0-9_./-]+");
    }

    public WorldFundingRegistry {
        need(worldId != null && revision >= 0 && works != null && works.size() <= MAX_ORDERS, "registry bounds");
        var receipts = new HashSet<UUID>();
        long minRevision=0, maxRevision=0;
        for (var entry : works.entrySet()) {
            var value=entry.getValue();
            need(value != null && value.ledger.plan().workId().equals(entry.getKey()), "work binding");
            // Include returned/terminal work: no silently recycled identifiers.
            for (var receipt : value.ledger.deposits().keySet()) need(receipts.add(receipt),"duplicate receipt across work");
            for (var receipt : value.ledger.returns().keySet()) need(receipts.add(receipt),"duplicate receipt across work");
            // V1 never removes work or receipts: each order has exactly one provision, one mutation per receipt,
            // one transition out of FUNDING, and possibly an earlier prepare before a full order requests return.
            var ledger=value.ledger;
            long min=1L+ledger.deposits().size()+ledger.returns().size()
                +(ledger.phase()==WorkFundingLedger.Phase.FUNDING?0:1);
            boolean mayHavePrepared=(ledger.phase()==WorkFundingLedger.Phase.RETURNING
                ||ledger.phase()==WorkFundingLedger.Phase.RETURNED)&&ledger.depositedTotals().equals(ledger.plan().bill());
            minRevision+=min;
            maxRevision+=min+(mayHavePrepared?1:0);
        }
        need(revision>=minRevision && revision<=maxRevision,"impossible revision for V1 snapshot");
        works = Map.copyOf(works);
    }

    public static WorldFundingRegistry open(UUID worldId) {
        return new WorldFundingRegistry(worldId,0,Map.of());
    }

    public Optional<ReceiptBinding> receiptOwner(UUID receipt) {
        need(receipt != null, "receipt required");
        for (var e : works.entrySet()) {
            var v=e.getValue();
            if (v.ledger.deposits().containsKey(receipt))
                return Optional.of(new ReceiptBinding(e.getKey(),v.dimension,ReceiptKind.DEPOSIT));
            if (v.ledger.returns().containsKey(receipt))
                return Optional.of(new ReceiptBinding(e.getKey(),v.dimension,ReceiptKind.RETURN));
        }
        return Optional.empty();
    }

    /** Fail closed even for an identical retry on a stale base: refresh first. */
    private void check(UUID expectedWorld, long expectedRevision) {
        need(worldId.equals(expectedWorld) && revision==expectedRevision,"stale or wrong world");
    }

    private Entry locate(String dimension, WorkFundingLedger.Plan plan) {
        need(plan != null && validDimension(dimension), "scope");
        var entry=works.get(plan.workId());
        need(entry != null && entry.dimension.equals(dimension) && entry.ledger.plan().equals(plan),"wrong work, dimension or plan");
        return entry;
    }

    private WorldFundingRegistry replace(UUID key, Entry old, Entry value) {
        if (value.equals(old)) return this;
        need(revision<Long.MAX_VALUE,"revision exhausted");
        var next=new HashMap<>(works); next.put(key,value);
        return new WorldFundingRegistry(worldId,revision+1,next);
    }

    /** Provision a new work explicitly. Identical replay never resets an existing order. */
    public WorldFundingRegistry provision(UUID expectedWorld, long expectedRevision, String dimension,
                                            WorkFundingLedger.Plan plan) {
        check(expectedWorld,expectedRevision);
        need(plan != null && validDimension(dimension),"scope");
        var old=works.get(plan.workId());
        if (old!=null) {
            locate(dimension,plan);
            return this;
        }
        need(works.size()<MAX_ORDERS,"work limit");
        return replace(plan.workId(),null,new Entry(dimension,WorkFundingLedger.open(plan)));
    }

    public WorldFundingRegistry recordVerifiedDeposit(UUID expectedWorld,long expectedRevision,String dimension,
            WorkFundingLedger.Plan plan,WorkFundingLedger.Deposit receipt) {
        check(expectedWorld,expectedRevision);
        var entry=locate(dimension,plan);
        need(receipt != null,"receipt required");
        // Cross-work identity and kind are checked before delegating the exact replay to the ledger.
        var owner=receiptOwner(receipt.receiptId());
        if (owner.isPresent()) need(owner.get().equals(new ReceiptBinding(plan.workId(),dimension,ReceiptKind.DEPOSIT)),
                                   "receipt belongs to another order or kind");
        return replace(plan.workId(),entry,new Entry(dimension,entry.ledger.recordVerifiedDeposit(receipt)));
    }

    /** Funding exact is ready to propose, never permission to build. */
    public WorldFundingRegistry prepareProposal(UUID expectedWorld,long expectedRevision,String dimension,
            WorkFundingLedger.Plan plan) {
        check(expectedWorld,expectedRevision);
        var entry=locate(dimension,plan);
        return replace(plan.workId(),entry,new Entry(dimension,entry.ledger.prepareProposal()));
    }

    public WorldFundingRegistry requestReturn(UUID expectedWorld,long expectedRevision,String dimension,
            WorkFundingLedger.Plan plan) {
        check(expectedWorld,expectedRevision);
        var entry=locate(dimension,plan);
        return replace(plan.workId(),entry,new Entry(dimension,entry.ledger.requestReturn()));
    }

    public WorldFundingRegistry recordVerifiedReturn(UUID expectedWorld,long expectedRevision,String dimension,
            WorkFundingLedger.Plan plan,WorkFundingLedger.ReturnReceipt receipt) {
        check(expectedWorld,expectedRevision);
        var entry=locate(dimension,plan);
        need(receipt != null,"receipt required");
        var owner=receiptOwner(receipt.receiptId());
        if (owner.isPresent()) need(owner.get().equals(new ReceiptBinding(plan.workId(),dimension,ReceiptKind.RETURN)),
                                   "receipt belongs to another order or kind");
        // Ledger validates exact contributor, material, amount and original deposit.
        return replace(plan.workId(),entry,new Entry(dimension,entry.ledger.recordVerifiedReturn(receipt)));
    }
}
