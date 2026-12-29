package fr.tlc.expedition.core;

import java.util.ArrayList;
import java.util.List;
import java.util.Objects;
import java.util.Optional;
import java.util.OptionalInt;
import java.util.Set;
import java.util.UUID;

/**
 * Read-only participant projection of one existing ledger. Trusted host must
 * authorize the exact discovered quote and establish the authoritative
 * registry snapshot. Does not authenticate, attest receipts, grant consent or mutate.
 */
public final class WorkFundingBoard {
    private WorkFundingBoard() {}

    public record PersonalMaterial(String material, int quote, int deposited,
                                   int returned, int notReturned) {}

    /** Only generated where the site permits aggregation and every actual
     * contributor represented by the ledger has independently opted in. */
    public record CollectiveMaterial(String material, int deposited, int returned,
                                     int notReturned, OptionalInt missingToFund) {}

    public record Collective(WorkFundingLedger.Phase phase, List<CollectiveMaterial> materials) {
        public Collective { materials = List.copyOf(materials); }
    }

    /** No actor/receipt/work/world IDs, digest, dimension, names, locations,
     * individual contributions of others, or author text. */
    public record View(List<PersonalMaterial> materials, Optional<Collective> collective) {
        public View {
            materials = List.copyOf(materials);
            Objects.requireNonNull(collective);
        }
    }

    /** A difference between already read-authorized exact quotes, never
     * stock, receipts, outstanding amounts, costs or a transfer suggestion.
     * Zero means absent from that quote alone. */
    public record QuoteDifference(String material,int first,int second){
        public int delta(){return second-first;}
    }

    /** Caller must independently authorize BOTH detailed quote reads and
     * validate their exact current plans/common purpose. No registry or
     * ledger read, identities, or grant inference occurs in this helper. */
    public static Optional<List<QuoteDifference>> differences(WorkFundingLedger.Plan first,
            WorkFundingLedger.Plan second){
        if(first==null||second==null||first.workId().equals(second.workId())
            ||first.exactDigest().equals(second.exactDigest()))return Optional.empty();
        var materials=new java.util.TreeSet<String>(first.bill().keySet());
        materials.addAll(second.bill().keySet());
        if(materials.size()>2*WorkFundingLedger.MAX_MATERIALS)return Optional.empty();
        var rows=new ArrayList<QuoteDifference>(materials.size());
        for(String id:materials){
            int a=first.bill().getOrDefault(id,0),b=second.bill().getOrDefault(id,0);
            if(a!=b)rows.add(new QuoteDifference(id,a,b));
        }
        return Optional.of(List.copyOf(rows));
    }

    /** Authenticated actor and current per-work/public grants are server inputs.
     * Missing or mismatched entry returns empty, never an empty ledger. */
    public static Optional<View> project(WorldFundingRegistry registry,
            UUID expectedWorld, String expectedDimension, WorkFundingLedger.Plan exactPlan,
            UUID authenticatedActor, boolean actorMayReadAggregate, Set<UUID> aggregateGrants) {
        if (registry == null || expectedWorld == null || expectedDimension == null ||
            exactPlan == null || authenticatedActor == null || aggregateGrants == null ||
            aggregateGrants.size() > WorkFundingLedger.MAX_RECEIPTS ||
            !registry.worldId().equals(expectedWorld)) return Optional.empty();
        var entry = registry.works().get(exactPlan.workId());
        if (entry == null || !entry.dimension().equals(expectedDimension) ||
            !entry.ledger().plan().equals(exactPlan)) return Optional.empty();
        var ledger = entry.ledger();
        final Set<UUID> grants;
        try { grants = Set.copyOf(aggregateGrants); }
        catch (NullPointerException invalid) { return Optional.empty(); }
        // Historical returns count as well: removing a grant must not expose
        // earlier contribution amounts through the historical aggregate.
        boolean collectiveVisible = actorMayReadAggregate && ledger.deposits().values()
            .stream().allMatch(deposit -> grants.contains(deposit.contributor()));

        var personal = new ArrayList<PersonalMaterial>(exactPlan.bill().size());
        var shared = new ArrayList<CollectiveMaterial>(exactPlan.bill().size());
        var totals = ledger.depositedTotals();
        for (var material : exactPlan.bill().entrySet()) {
            String id = material.getKey();
            int ownDeposit = 0, ownReturned = 0, allReturned = 0;
            for (var d : ledger.deposits().values()) {
                if (d.contributor().equals(authenticatedActor) && d.item().equals(id))
                    ownDeposit += d.amount();
            }
            for (var r : ledger.returns().values()) {
                if (!r.item().equals(id)) continue;
                if (r.contributor().equals(authenticatedActor)) ownReturned += r.amount();
                if (collectiveVisible) allReturned += r.amount();
            }
            personal.add(new PersonalMaterial(id, material.getValue(), ownDeposit,
                ownReturned, ownDeposit - ownReturned));
            if (collectiveVisible) {
                int allDeposited = totals.getOrDefault(id, 0);
                boolean financing = ledger.phase() == WorkFundingLedger.Phase.FUNDING ||
                    ledger.phase() == WorkFundingLedger.Phase.READY_TO_PROPOSE;
                // After cancellation, a funding shortfall has no actionable
                // meaning; keep absent rather than presenting a new quote.
                shared.add(new CollectiveMaterial(id, allDeposited, allReturned,
                    allDeposited - allReturned,
                    financing ? OptionalInt.of(material.getValue() - allDeposited)
                              : OptionalInt.empty()));
            }
        }
        Optional<Collective> collective = collectiveVisible
            ? Optional.of(new Collective(ledger.phase(), shared)) : Optional.empty();
        return Optional.of(new View(personal, collective));
    }
}
