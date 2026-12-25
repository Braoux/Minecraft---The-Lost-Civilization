package fr.tlc.expedition.core;

import java.io.IOException;
import java.util.Objects;
import java.util.Optional;
import java.util.UUID;
import static fr.tlc.expedition.core.CampaignFacts.*;
import fr.tlc.expedition.core.CampaignFactAdmission.Scope;

/**
 * Internal event-intent owner. Shares the existing fact owner lane and its
 * irreversible uncertainty latch, and the same store and ledger. No effect
 * dispatcher, world mutation, listener, network endpoint or auto retry.
 */
final class CampaignEventIntentOwner {
    private static final UUID ZERO=new UUID(0,0);

    /** Only the authority chooses the request key/event/occurrence from a
     * real explicit server-authorized action, not the incoming client. */
    record StagePermit(Scope scope,Object attempt,UUID authorization,UUID request,String event,int occurrence) {
        StagePermit {
            Objects.requireNonNull(scope);Objects.requireNonNull(attempt);Objects.requireNonNull(event);
            if(!nonzero(authorization)||!nonzero(request))throw new IllegalArgumentException("campaign stage permit");
        }
        @Override public String toString(){return "StagePermit[redacted]";}
    }
    /** Explicit owner reconciliation of one exact existing durable request. */
    record ReconcilePermit(Scope scope,Object attempt,UUID authorization,UUID request) {
        ReconcilePermit {
            Objects.requireNonNull(scope);Objects.requireNonNull(attempt);
            if(!nonzero(authorization)||!nonzero(request))throw new IllegalArgumentException("campaign reconcile permit");
        }
        @Override public String toString(){return "ReconcilePermit[redacted]";}
    }

    /** A separate explicit author decision for precisely one already verified
     * completed occurrence and current checkpoint. The trusted host chooses
     * these fields, never a client/requester. A receipt/digest alone is not consent. */
    record RearmPermit(Scope scope,Object attempt,UUID authorization,Object storeIdentity,
            Settled completed,String checkpointDigest) {
        RearmPermit {
            Objects.requireNonNull(scope);Objects.requireNonNull(attempt);Objects.requireNonNull(storeIdentity);
            Objects.requireNonNull(completed);
            if(!nonzero(authorization)||completed.outcome()!=EffectWitness.VERIFIED_EFFECT
                    ||!nonzero(completed.evidence())||checkpointDigest==null
                    ||!checkpointDigest.matches("[0-9a-f]{64}"))
                throw new IllegalArgumentException("campaign author rearm permit");
        }
        @Override public String toString(){return "RearmPermit[redacted]";}
    }
    /** Optional separately installed author authority, never implicit in stage
     * or reconciliation. Read-only, nonmutating and nonreentrant callbacks on
     * the same trusted lane. Must independently validate explicit author choice,
     * current exact store/lineage/checkpoint and provenance of the completed
     * verified occurrence, including revocation and no reuse after rollback.
     * A stale/cache-only permit or a mere matching digest is not authorization. */
    interface RearmAuthority {
        Scope scope();
        Optional<RearmPermit> authorizeRearm(Object nativeAttempt);
        boolean current(RearmPermit permit);
    }

    interface Authority {
        /** All callbacks read-only, nonmutating and nonreentrant on the
         * same owner lane. Independently validate the real authority/scope. */
        Scope scope();
        Optional<StagePermit> authorizeStage(Object nativeAttempt);
        Optional<ReconcilePermit> authorizeReconciliation(Object nativeAttempt);
        boolean current(StagePermit permit);
        boolean current(ReconcilePermit permit);
    }
    interface EffectOracle {
        Scope scope();
        /** Independently inspect actual native outcome for the exact pending
         * proposal. VERIFIED_NO_EFFECT_AND_NO_DEBIT requires independent
         * positive proof of both; inability to inspect/exception/timeout
         * is not that proof. No legacy oracle automatically qualifies.
         * All callbacks read-only, nonmutating, nonreentrant; no dispatch. */
        EffectReading observe(ReconcilePermit permit,Proposal pending);
    }
    /** Stronger oracle contract than the historical model enum; owner
     * translates only independently verified outcomes into kernel receipts. */
    enum EffectMeasurement { VERIFIED_EFFECT, VERIFIED_NO_EFFECT_AND_NO_DEBIT, UNKNOWN }
    record EffectReading(Scope scope,UUID authorization,Proposal proposal,EffectMeasurement outcome,UUID evidence) {
        EffectReading {
            Objects.requireNonNull(scope);Objects.requireNonNull(proposal);Objects.requireNonNull(outcome);
            if(!nonzero(authorization)||(outcome==EffectMeasurement.UNKNOWN)!=(evidence==null)
                    ||ZERO.equals(evidence))throw new IllegalArgumentException("campaign effect reading");
        }
        @Override public String toString(){return "EffectReading[redacted]";}
    }

    enum Status {
        STAGED_PENDING, VERIFIED_EFFECT, VERIFIED_NO_EFFECT, PENDING_UNRESOLVED,
        REPLAY_PENDING, REPLAY_EFFECT, REPLAY_NO_EFFECT, NOT_ELIGIBLE, OCCUPIED,
        CAPACITY, REFUSED, UNINITIALIZED, CONFLICT, UNAVAILABLE, UNCERTAIN,
        REARMED, REPLAY_REARMED
    }
    /** Internal ephemeral reconciliation receipt; no new persisted register. */
    record Attempted(Entry entry,String priorDigest) {
        Attempted {
            if(!(entry instanceof Requested||entry instanceof Settled||entry instanceof Rearmed)||priorDigest==null
                    ||!priorDigest.matches("[0-9a-f]{64}"))throw new IllegalArgumentException("campaign attempted entry");
        }
        @Override public String toString(){return "Attempted[redacted]";}
    }
    record Decision(Status status,Optional<Attempted> attempted) {
        Decision {
            Objects.requireNonNull(status);Objects.requireNonNull(attempted);
            if((status==Status.UNCERTAIN)!=attempted.isPresent())throw new IllegalArgumentException("campaign decision");
        }
        @Override public String toString(){return "Decision[status="+status+"]";}
    }
    /** Owner-only diagnostic result, not a workflow state or dispatch permit. */
    enum InspectionStatus { PENDING, NOT_PENDING, REFUSED, UNINITIALIZED, CONFLICT, UNAVAILABLE }
    record PendingReference(Proposal proposal,String checkpointDigest) {
        PendingReference {
            Objects.requireNonNull(proposal);
            if(checkpointDigest==null||!checkpointDigest.matches("[0-9a-f]{64}"))
                throw new IllegalArgumentException("campaign checkpoint reference");
        }
        @Override public String toString(){return "PendingReference[redacted]";}
    }
    record Inspection(InspectionStatus status,Optional<PendingReference> reference) {
        Inspection {
            Objects.requireNonNull(status);Objects.requireNonNull(reference);
            if((status==InspectionStatus.PENDING)!=reference.isPresent())
                throw new IllegalArgumentException("campaign inspection");
        }
        @Override public String toString(){return "Inspection[status="+status+"]";}
    }
    private enum Prior { PENDING, EFFECT, NO_EFFECT }
    private record Loaded(CampaignSnapshotStore.Loaded checkpoint,CampaignFacts model) {
        @Override public String toString(){return "Loaded[redacted]";}
    }
    private static final class SaveFence { boolean ambiguous; }

    private final CampaignFactAdmission lane;
    private final CampaignSnapshotStore store;
    private final Catalog catalog;
    private final Scope expected;
    private final Authority authority;
    private final EffectOracle oracle;
    private final RearmAuthority rearmAuthority;

    // Historical composition is unchanged and cannot authorize rearm.
    CampaignEventIntentOwner(CampaignFactAdmission lane,CampaignSnapshotStore store,Catalog catalog,
            Scope expected,Authority authority,EffectOracle oracle) {
        this(lane,store,catalog,expected,authority,oracle,null);
    }
    /** Explicit trusted composition only. Object inequality is a local misuse
     * guard, not proof of independently operated author authorization. */
    CampaignEventIntentOwner(CampaignFactAdmission lane,CampaignSnapshotStore store,Catalog catalog,
            Scope expected,Authority authority,EffectOracle oracle,RearmAuthority rearmAuthority) {
        this.lane=Objects.requireNonNull(lane);this.store=Objects.requireNonNull(store);
        this.catalog=Objects.requireNonNull(catalog);this.expected=Objects.requireNonNull(expected);
        this.authority=Objects.requireNonNull(authority);this.oracle=Objects.requireNonNull(oracle);
        this.rearmAuthority=rearmAuthority;
        // Same owner lineage and latch, independent actual authority and oracle.
        if((Object)authority==oracle||(rearmAuthority!=null&&((Object)rearmAuthority==authority
                ||(Object)rearmAuthority==oracle))||!lane.enterCompanion(store,catalog,expected))
            throw new IllegalArgumentException("campaign event owner binding");
        try {
            if(!live()||(rearmAuthority!=null&&!same(expected,rearmAuthority.scope())))
                throw new IllegalArgumentException("campaign event owner binding");
        }finally{lane.leaveCompanion(false);}
    }

    /** Explicitly stage one request only. STAGED_PENDING is not an effect
     * authorization, proof, dispatch ticket or client-visible condition. */
    Decision stage(Object nativeAttempt){return run(nativeAttempt,true);}

    /** Explicit read-only native reconciliation followed, only if verified,
     * by one settlement CAS. Never redispatch a pending effect. */
    Decision reconcile(Object nativeAttempt){return run(nativeAttempt,false);}

    /** Explicit author-only decision to make the next catalogue occurrence
     * eligible. Not new staging, effect dispatch, reconciliation, or a fact grant.
     * Missing separate authority denies even before entering the owner lane. */
    Decision rearm(Object nativeAttempt){
        if(rearmAuthority==null||nativeAttempt==null||!lane.enterCompanion(store,catalog,expected))
            return result(Status.REFUSED);
        var fence=new SaveFence();
        try{return rearmOnce(nativeAttempt,fence);}
        finally{lane.leaveCompanion(fence.ambiguous);}
    }

    private Decision rearmOnce(Object attempt,SaveFence fence){
        final RearmPermit permit;
        try{
            if(!rearmLive())return result(Status.REFUSED);
            var allowed=rearmAuthority.authorizeRearm(attempt);
            if(allowed==null||allowed.isEmpty())return result(Status.REFUSED);
            permit=allowed.get();
            var completed=permit.completed().proposal().request();
            if(permit.attempt()!=attempt||permit.storeIdentity()!=store||!same(expected,permit.scope())
                    ||!expected.campaign().equals(completed.scope())||!rearmCurrent(permit))
                return result(Status.REFUSED);
        }catch(RuntimeException|LinkageError refused){return result(Status.REFUSED);}
        final Loaded loaded;
        try{
            var found=load();
            if(found.isEmpty())return result(Status.UNINITIALIZED);
            loaded=found.get();
        }catch(CampaignSnapshotStore.Conflict conflict){return result(Status.CONFLICT);}
        catch(IOException|RuntimeException|LinkageError unavailable){return result(Status.UNAVAILABLE);}

        final Rearmed approval;
        final Snapshot next;
        try{
            if(!rearmCurrent(permit))return result(Status.REFUSED);
            if(!permit.checkpointDigest().equals(loaded.checkpoint().digest()))return result(Status.CONFLICT);
            var snapshot=loaded.checkpoint().snapshot();
            var completed=permit.completed().proposal().request();
            if(!completed.equals(request(snapshot,completed.request()))||prior(snapshot,completed)!=Prior.EFFECT
                    ||snapshot.ledger().stream().filter(permit.completed()::equals).count()!=1)
                return result(Status.REFUSED);
            approval=new Rearmed(completed);
            var changed=loaded.model().rearm(approval);
            if(!rearmCurrent(permit))return result(Status.REFUSED);
            if(changed==Result.REPLAY)
                return result(snapshot.ledger().stream().filter(approval::equals).count()==1
                    ?Status.REPLAY_REARMED:Status.REFUSED);
            if(changed==Result.CAPACITY)return result(Status.CAPACITY);
            if(changed!=Result.APPLIED)return result(Status.REFUSED);
            next=loaded.model().snapshot();
            if(!rearmCurrent(permit))return result(Status.REFUSED);
        }catch(RuntimeException|LinkageError refused){return result(Status.REFUSED);}
        return commit(loaded,next,approval,Status.REARMED,fence);
    }

    /** Explicit owner-only inspection before native reconciliation. Uses the
     * existing reconciliation authority; a caller cannot supply a request ID
     * or select an effect. Returned checkpoint/proposal is a historical read,
     * never proof of current pending state, safe dispatch, effect or no debit.
     * No consumer may use it to settle: reconcile() freshly reloads and uses
     * the independent actual native oracle. No save, rearm or new journal. */
    Inspection inspectPending(Object nativeAttempt) {
        if(nativeAttempt==null||!lane.enterCompanion(store,catalog,expected))
            return inspected(InspectionStatus.REFUSED);
        try{
            final ReconcilePermit permit;
            try{
                if(!live())return inspected(InspectionStatus.REFUSED);
                var allowed=authority.authorizeReconciliation(nativeAttempt);
                if(allowed==null||allowed.isEmpty())return inspected(InspectionStatus.REFUSED);
                permit=allowed.get();
                if(permit.attempt()!=nativeAttempt||!same(expected,permit.scope())||!reconcileCurrent(permit))
                    return inspected(InspectionStatus.REFUSED);
            }catch(RuntimeException refused){return inspected(InspectionStatus.REFUSED);}
            final Loaded loaded;
            try{
                var found=load();
                if(found.isEmpty())return inspected(InspectionStatus.UNINITIALIZED);
                loaded=found.get();
            }catch(CampaignSnapshotStore.Conflict conflict){return inspected(InspectionStatus.CONFLICT);}
            catch(IOException|RuntimeException unavailable){return inspected(InspectionStatus.UNAVAILABLE);}
            try{
                var snapshot=loaded.checkpoint().snapshot();
                var known=request(snapshot,permit.request());
                if(known==null||!reconcileCurrent(permit))return inspected(InspectionStatus.REFUSED);
                var state=prior(snapshot,known);
                if(state==null)return inspected(InspectionStatus.REFUSED);
                if(state!=Prior.PENDING)return inspected(InspectionStatus.NOT_PENDING);
                var pending=exactPending(loaded,known);
                if(pending.isEmpty()||!reconcileCurrent(permit))return inspected(InspectionStatus.REFUSED);
                return new Inspection(InspectionStatus.PENDING,
                    Optional.of(new PendingReference(pending.get(),loaded.checkpoint().digest())));
            }catch(RuntimeException refused){return inspected(InspectionStatus.REFUSED);}
        }finally{
            // No save attempted here. Never clear a previously blocked lane;
            // it could not have been entered and this finally cannot reopen it.
            lane.leaveCompanion(false);
        }
    }

    private static Inspection inspected(InspectionStatus status){
        return new Inspection(status,Optional.empty());
    }

    private static Optional<Proposal> exactPending(Loaded loaded,Requested known){
        var pending=loaded.model().pending().stream().filter(p->p.request().equals(known)).toList();
        return pending.size()==1?Optional.of(pending.getFirst()):Optional.empty();
    }

    private Decision run(Object attempt,boolean staging) {
        if(attempt==null||!lane.enterCompanion(store,catalog,expected))return result(Status.REFUSED);
        var fence=new SaveFence();
        try{return staging?stageOnce(attempt,fence):reconcileOnce(attempt,fence);}
        // Any exception escaping after save began but before known completion
        // still blocks the shared owner, even if a fatal Error propagates.
        finally{lane.leaveCompanion(fence.ambiguous);}
    }

    private Decision stageOnce(Object attempt,SaveFence fence) {
        final StagePermit permit;
        final Requested request;
        try {
            if(!live())return result(Status.REFUSED);
            var allowed=authority.authorizeStage(attempt);
            if(allowed==null||allowed.isEmpty())return result(Status.REFUSED);
            permit=allowed.get();
            if(permit.attempt()!=attempt||!same(expected,permit.scope())||!catalog.rules().containsKey(permit.event())
                    ||!stageCurrent(permit))return result(Status.REFUSED);
            request=new Requested(expected.campaign(),permit.request(),permit.event(),permit.occurrence());
        }catch(RuntimeException refused){return result(Status.REFUSED);}
        final Loaded loaded;
        try {
            var found=load();
            if(found.isEmpty())return result(Status.UNINITIALIZED);
            loaded=found.get();
        }catch(CampaignSnapshotStore.Conflict conflict){return result(Status.CONFLICT);}
        catch(IOException|RuntimeException unavailable){return result(Status.UNAVAILABLE);}

        final Snapshot next;
        try {
            var changed=loaded.model().request(request);
            if(!stageCurrent(permit))return result(Status.REFUSED);
            if(changed==Result.REPLAY)return replay(loaded.checkpoint().snapshot(),request);
            if(changed==Result.NOT_ELIGIBLE)return result(Status.NOT_ELIGIBLE);
            if(changed==Result.OCCUPIED)return result(Status.OCCUPIED);
            if(changed==Result.CAPACITY)return result(Status.CAPACITY);
            if(changed!=Result.PROPOSED)return result(Status.REFUSED);
            next=loaded.model().snapshot();
        }catch(RuntimeException refused){return result(Status.REFUSED);}
        return commit(loaded,next,request,Status.STAGED_PENDING,fence);
    }

    private Decision reconcileOnce(Object attempt,SaveFence fence) {
        final ReconcilePermit permit;
        try {
            if(!live())return result(Status.REFUSED);
            var allowed=authority.authorizeReconciliation(attempt);
            if(allowed==null||allowed.isEmpty())return result(Status.REFUSED);
            permit=allowed.get();
            if(permit.attempt()!=attempt||!same(expected,permit.scope())||!reconcileCurrent(permit))
                return result(Status.REFUSED);
        }catch(RuntimeException refused){return result(Status.REFUSED);}
        final Loaded loaded;
        try {
            var found=load();
            if(found.isEmpty())return result(Status.UNINITIALIZED);
            loaded=found.get();
        }catch(CampaignSnapshotStore.Conflict conflict){return result(Status.CONFLICT);}
        catch(IOException|RuntimeException unavailable){return result(Status.UNAVAILABLE);}

        final Snapshot next;
        final Settled settlement;
        final Status outcome;
        try {
            var prior=loaded.checkpoint().snapshot();
            var known=request(prior,permit.request());
            if(known==null||!reconcileCurrent(permit))return result(Status.REFUSED);
            var state=prior(prior,known);
            if(state==null)return result(Status.REFUSED);
            if(state!=Prior.PENDING)return replay(prior,known);
            // Recover only the kernel's existing exact pending proposal.
            var pending=exactPending(loaded,known);
            if(pending.isEmpty())return result(Status.REFUSED);
            var proposal=pending.get();
            var reading=oracle.observe(permit,proposal);
            if(reading==null||!same(expected,reading.scope())||!permit.authorization().equals(reading.authorization())
                    ||!proposal.equals(reading.proposal())||!reconcileCurrent(permit))return result(Status.REFUSED);
            if(reading.outcome()==EffectMeasurement.UNKNOWN)return result(Status.PENDING_UNRESOLVED);
            var verified=switch(reading.outcome()){
                case VERIFIED_EFFECT -> EffectWitness.VERIFIED_EFFECT;
                case VERIFIED_NO_EFFECT_AND_NO_DEBIT -> EffectWitness.VERIFIED_NO_EFFECT;
                case UNKNOWN -> throw new IllegalStateException("unknown effect cannot settle");
            };
            settlement=new Settled(proposal,verified,reading.evidence());
            var changed=loaded.model().settle(settlement);
            if(!reconcileCurrent(permit)||changed!=Result.APPLIED)return result(Status.REFUSED);
            next=loaded.model().snapshot();
            outcome=switch(verified){
                case VERIFIED_EFFECT -> Status.VERIFIED_EFFECT;
                case VERIFIED_NO_EFFECT -> Status.VERIFIED_NO_EFFECT;
                case UNKNOWN -> throw new IllegalStateException("unknown effect cannot settle");
            };
        }catch(RuntimeException refused){return result(Status.REFUSED);}
        return commit(loaded,next,settlement,outcome,fence);
    }

    private Optional<Loaded> load() throws IOException {
        var loaded=store.load();
        if(loaded.isEmpty())return Optional.empty(); // no bootstrap
        return Optional.of(new Loaded(loaded.get(),CampaignFacts.restore(catalog,expected.campaign(),loaded.get().snapshot())));
    }

    private Decision commit(Loaded loaded,Snapshot next,Entry entry,Status status,SaveFence fence) {
        var attempted=new Attempted(entry,loaded.checkpoint().digest());
        fence.ambiguous=true;
        try {
            var committed=store.save(Optional.of(loaded.checkpoint().digest()),next);
            if(!committed.snapshot().equals(next))return uncertain(attempted);
            fence.ambiguous=false;
            return result(status);
        }catch(CampaignSnapshotStore.Conflict conflict){
            fence.ambiguous=false;return result(Status.CONFLICT);
        }catch(IOException|RuntimeException|LinkageError ambiguous){return uncertain(attempted);}
    }

    // Existing append-only journal is the only prior-state source. A replay
    // returns prior status, not a new intention or a newly verified outcome.
    private static Requested request(Snapshot snapshot,UUID id) {
        for(var e:snapshot.ledger())if(e instanceof Requested r&&r.request().equals(id))return r;
        return null;
    }
    private static Prior prior(Snapshot snapshot,Requested request) {
        if(!request.equals(request(snapshot,request.request())))return null;
        for(var e:snapshot.ledger())if(e instanceof Settled s&&s.proposal().request().equals(request))
            return s.outcome()==EffectWitness.VERIFIED_EFFECT?Prior.EFFECT:Prior.NO_EFFECT;
        return Prior.PENDING;
    }
    private static Decision replay(Snapshot snapshot,Requested request) {
        var state=prior(snapshot,request);
        return state==null?result(Status.REFUSED):result(switch(state){
            case PENDING->Status.REPLAY_PENDING;case EFFECT->Status.REPLAY_EFFECT;case NO_EFFECT->Status.REPLAY_NO_EFFECT;
        });
    }
    private boolean rearmLive(){return rearmAuthority!=null&&live()&&same(expected,rearmAuthority.scope());}
    private boolean rearmCurrent(RearmPermit permit){return rearmLive()&&rearmAuthority.current(permit)&&rearmLive();}
    private boolean stageCurrent(StagePermit permit){return live()&&authority.current(permit)&&live();}
    private boolean reconcileCurrent(ReconcilePermit permit){return live()&&authority.current(permit)&&live();}
    private boolean live(){return lane.companionLive(store,catalog,expected)
            &&same(expected,authority.scope())&&same(expected,oracle.scope());}
    private static boolean same(Scope expected,Scope actual){
        return actual!=null&&expected.campaign().equals(actual.campaign())
                &&expected.catalogIdentity().equals(actual.catalogIdentity())&&expected.worldIdentity()==actual.worldIdentity();
    }
    private static boolean nonzero(UUID id){return id!=null&&!ZERO.equals(id);}
    private static Decision result(Status status){return new Decision(status,Optional.empty());}
    private static Decision uncertain(Attempted attempted){return new Decision(Status.UNCERTAIN,Optional.of(attempted));}
}
