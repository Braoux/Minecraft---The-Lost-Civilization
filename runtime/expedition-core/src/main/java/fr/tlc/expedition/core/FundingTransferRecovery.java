package fr.tlc.expedition.core;

import java.util.Objects;
import java.util.UUID;
import static fr.tlc.expedition.core.WorkFundingLedger.*;

/**
 * Pure recovery classifier for a single proposed transfer between two dedicated simple slots.
 * A matching state is a witness, not proof of who caused it or permission to write/replay.
 */
public final class FundingTransferRecovery {
    private FundingTransferRecovery() {}

    public enum Direction { DEPOSIT, RETURN }
    public enum Decision {
        BEFORE_NO_RECEIPT_REVIEW,
        AFTER_NO_RECEIPT_RECONCILE,
        AFTER_WITH_RECEIPT_MATCH,
        BEFORE_WITH_RECEIPT_QUARANTINE,
        PARTIAL_PHYSICAL_QUARANTINE,
        SCOPE_OR_WITNESS_CONFLICT,
        PHYSICAL_CONFLICT_QUARANTINE,
        REGISTRY_CONFLICT_QUARANTINE,
        UNKNOWN_QUARANTINE
    }

    private static void need(boolean yes,String reason) {
        if(!yes)throw new IllegalArgumentException(reason);
    }
    private static boolean pin(String digest) {
        return digest!=null&&digest.matches("[0-9a-f]{64}");
    }
    private static boolean material(String id) {
        return id!=null&&id.length()<=128&&id.matches("[a-z0-9_.-]+:[a-z0-9_./-]+");
    }

    public record Slot(UUID containerId, int index, int capacity, String item, String componentsDigest, int count) {
        public Slot {
            need(containerId!=null&&index>=0&&index<256&&capacity>=1&&capacity<=64&&count>=0&&count<=capacity,"slot");
            need(count==0?item==null&&componentsDigest==null:material(item)&&pin(componentsDigest),"item state");
        }
        private Slot with(int count,String material,String components) {
            return new Slot(containerId,index,capacity,count==0?null:material,count==0?null:components,count);
        }
        private boolean sameIdentity(Slot other) {
            return containerId.equals(other.containerId)&&index==other.index&&capacity==other.capacity;
        }
    }

    /**
     * Host certifies exact observed scope, distinct dedicated containers and witnesses outside both slots.
     * Digest includes the independently defined rest of inventories/footprint, not the two mutable slots.
     */
    public record Physical(UUID worldId,String dimension,Slot source,Slot destination,String witnessDigest) {
        public Physical {
            need(worldId!=null&&material(dimension)&&source!=null&&destination!=null
                &&!source.containerId().equals(destination.containerId())&&pin(witnessDigest),"physical scope");
        }
    }

    /** Constructed only from an independently trusted basis plus hypothetical receipt; never persisted by this class. */
    public static final class Intent {
        private final Direction direction;
        private final UUID receiptId;
        private final Physical before, after;
        private final WorldFundingRegistry base, candidate;
        private Intent(Direction direction,UUID receiptId,Physical before,Physical after,
                       WorldFundingRegistry base,WorldFundingRegistry candidate) {
            this.direction=direction; this.receiptId=receiptId; this.before=before;this.after=after;
            this.base=base;this.candidate=candidate;
        }
        public Direction direction(){return direction;}
        public UUID receiptId(){return receiptId;}
        public Physical before(){return before;}
        public Physical after(){return after;}
        public WorldFundingRegistry base(){return base;}
        public WorldFundingRegistry candidate(){return candidate;}
    }

    public static Intent deposit(WorldFundingRegistry base,Physical before,Plan plan,Deposit proposedReceipt) {
        need(base!=null&&before!=null&&plan!=null&&proposedReceipt!=null,"missing deposit input");
        need(base.worldId().equals(before.worldId())&&base.receiptOwner(proposedReceipt.receiptId()).isEmpty(),"wrong world or reused receipt");
        var after=move(before,proposedReceipt.item(),proposedReceipt.amount());
        // This derives a hypothetical post-receipt model only; no physical action or confirmation.
        var candidate=base.recordVerifiedDeposit(before.worldId(),base.revision(),before.dimension(),plan,proposedReceipt);
        need(candidate!=base,"no fresh candidate");
        return new Intent(Direction.DEPOSIT,proposedReceipt.receiptId(),before,after,base,candidate);
    }

    public static Intent refund(WorldFundingRegistry base,Physical before,Plan plan,ReturnReceipt proposedReceipt,Intent originalDeposit) {
        need(base!=null&&before!=null&&plan!=null&&proposedReceipt!=null&&originalDeposit!=null,"missing return witness");
        need(base.worldId().equals(before.worldId())&&base.receiptOwner(proposedReceipt.receiptId()).isEmpty(),"wrong world or reused receipt");
        // Scope this first model to returning into the exact original dedicated slot, from the exact
        // escrow slot, with the original deposited components. The witness is independently trusted;
        // it must itself have been persisted/attested by the host, not manufactured from observed stock.
        need(originalDeposit.direction()==Direction.DEPOSIT&&originalDeposit.receiptId().equals(proposedReceipt.depositId())
          &&originalDeposit.before().worldId().equals(before.worldId())&&originalDeposit.before().dimension().equals(before.dimension())
          &&before.source().sameIdentity(originalDeposit.after().destination())
          &&before.destination().sameIdentity(originalDeposit.before().source()),"original deposit slots or scope");
        var oldEntry=originalDeposit.candidate().works().get(plan.workId());
        var currentEntry=base.works().get(plan.workId());
        need(oldEntry!=null&&currentEntry!=null&&oldEntry.ledger().plan().equals(plan),"original work witness");
        var oldDeposit=oldEntry.ledger().deposits().get(proposedReceipt.depositId());
        need(oldDeposit!=null&&oldDeposit.equals(currentEntry.ledger().deposits().get(proposedReceipt.depositId()))
          &&Objects.equals(before.source().item(),originalDeposit.before().source().item())
          &&Objects.equals(before.source().componentsDigest(),originalDeposit.before().source().componentsDigest()),"original deposit components");
        var after=move(before,proposedReceipt.item(),proposedReceipt.amount());
        var candidate=base.recordVerifiedReturn(before.worldId(),base.revision(),before.dimension(),plan,proposedReceipt);
        need(candidate!=base,"no fresh candidate");
        return new Intent(Direction.RETURN,proposedReceipt.receiptId(),before,after,base,candidate);
    }

    private static Physical move(Physical before,String item,int amount) {
        var s=before.source();var t=before.destination();
        need(s.count()>0&&s.item().equals(item)&&amount>0&&amount<=s.count()&&amount<=t.capacity()-t.count(),"stock or capacity");
        need(t.count()==0||(s.item().equals(t.item())&&s.componentsDigest().equals(t.componentsDigest())),"different material state");
        return new Physical(before.worldId(),before.dimension(),
          s.with(s.count()-amount,s.item(),s.componentsDigest()),
          t.with(t.count()+amount,s.item(),s.componentsDigest()),before.witnessDigest());
    }

    public static Decision classify(Intent expected,WorldFundingRegistry observedRegistry,Physical actual) {
        if(expected==null||observedRegistry==null||actual==null)return Decision.UNKNOWN_QUARANTINE;
        var before=expected.before();var after=expected.after();
        if(!before.worldId().equals(actual.worldId())||!before.dimension().equals(actual.dimension())
            ||!before.source().sameIdentity(actual.source())||!before.destination().sameIdentity(actual.destination())
            ||!before.witnessDigest().equals(actual.witnessDigest()))return Decision.SCOPE_OR_WITNESS_CONFLICT;
        boolean base=expected.base().equals(observedRegistry), candidate=expected.candidate().equals(observedRegistry);
        if(!base&&!candidate)return Decision.REGISTRY_CONFLICT_QUARANTINE;
        if(before.equals(actual))return base?Decision.BEFORE_NO_RECEIPT_REVIEW:Decision.BEFORE_WITH_RECEIPT_QUARANTINE;
        if(after.equals(actual))return base?Decision.AFTER_NO_RECEIPT_RECONCILE:Decision.AFTER_WITH_RECEIPT_MATCH;
        boolean partial=(before.source().equals(actual.source())&&after.destination().equals(actual.destination()))
                     ||(after.source().equals(actual.source())&&before.destination().equals(actual.destination()));
        return partial?Decision.PARTIAL_PHYSICAL_QUARANTINE:Decision.PHYSICAL_CONFLICT_QUARANTINE;
    }
}
