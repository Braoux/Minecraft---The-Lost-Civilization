package fr.tlc.expedition.core;

import java.io.IOException;
import java.util.Objects;
import java.util.Optional;
import java.util.UUID;
import static fr.tlc.expedition.core.CampaignFacts.*;

/**
 * Internal owner-lane admission only, without an interaction listener, public
 * endpoint, event dispatch, world mutation or secondary progression register.
 * Native authority and read-only oracle are independently installed by the
 * trusted host; neither the client nor a notebook supplies a permit or proof.
 */
final class CampaignFactAdmission {
    private static final UUID ZERO=new UUID(0,0);

    /** worldIdentity is an opaque live native world/owner identity; compare by
     * reference, never by client-supplied UUID, name, dimension or equals(). */
    record Scope(UUID campaign, String catalogIdentity, Object worldIdentity) {
        Scope {
            if(campaign==null||ZERO.equals(campaign)||catalogIdentity==null
                    ||!catalogIdentity.matches("[0-9a-f]{64}")||worldIdentity==null)
                throw new IllegalArgumentException("campaign owner scope");
        }
        @Override public String toString(){return "Scope[redacted]";}
    }

    /** Created by the independent authority from an actual authorized native
     * attempt. Caller never supplies this record directly to admit(). */
    record Permit(Scope scope, Object nativeAttempt, String fact, UUID authorization) {
        Permit {
            Objects.requireNonNull(scope);Objects.requireNonNull(nativeAttempt);
            Objects.requireNonNull(fact);
            if(authorization==null||ZERO.equals(authorization))
                throw new IllegalArgumentException("campaign authorization");
        }
        @Override public String toString(){return "Permit[redacted]";}
    }

    enum Measurement { POSITIVE, UNKNOWN, CONTRADICTORY, UNAVAILABLE }
    /** Oracle output, not a client assertion: repeat of the same positive
     * historical evidence must carry its stable native witness identity. */
    record Reading(Scope scope, UUID authorization, String fact, Measurement measurement, UUID witness) {
        Reading {
            Objects.requireNonNull(scope);Objects.requireNonNull(authorization);
            Objects.requireNonNull(fact);Objects.requireNonNull(measurement);
            if(ZERO.equals(authorization)||(measurement==Measurement.POSITIVE)!=(witness!=null)
                    ||ZERO.equals(witness))throw new IllegalArgumentException("campaign measurement");
        }
        @Override public String toString(){return "Reading[redacted]";}
    }

    interface Authority {
        /** Read-only, nonmutating and nonreentrant live binding; not an echo
         * of the incoming observation. */
        Scope scope();
        /** Decode only the opaque server-native attempt and check actual
         * actor/host/author authorization and exact allowed fact; no mutation
         * of world, owner binding or authorization and no reentry. */
        Optional<Permit> authorize(Object nativeAttempt);
        /** Recheck this exact permit and current authorization, including
         * revocation. Read-only, nonmutating, nonreentrant; no consent inferred
         * from a recorded observation. */
        boolean current(Permit permit);
    }
    interface NativeOracle {
        /** Read-only, nonmutating and nonreentrant actual live world binding. */
        Scope scope();
        /** Read-only exact native proof. The permit selects the observation;
         * it does not attest success. Nonmutating, nonreentrant; never trust
         * a client or notebook value. */
        Reading observe(Permit permit);
    }

    enum Status { APPLIED, REPLAY, REFUSED, NOT_POSITIVE, UNINITIALIZED,
        CAPACITY, CONFLICT, UNAVAILABLE, UNCERTAIN }
    /** Internal, ephemeral evidence for explicit reconciliation only. It is
     * not newly persisted and must never be projected to a player/client. */
    record Attempted(Witnessed evidence,String priorDigest) {
        Attempted {
            Objects.requireNonNull(evidence);
            if(priorDigest==null||!priorDigest.matches("[0-9a-f]{64}"))
                throw new IllegalArgumentException("campaign prior digest");
        }
        @Override public String toString(){return "Attempted[redacted]";}
    }
    record Decision(Status status,Optional<Attempted> attempted) {
        Decision {
            Objects.requireNonNull(status);Objects.requireNonNull(attempted);
            if((status==Status.APPLIED||status==Status.REPLAY||status==Status.UNCERTAIN)!=attempted.isPresent())
                throw new IllegalArgumentException("campaign admission result");
        }
        @Override public String toString(){return "Decision[status="+status+"]";}
    }

    private final CampaignSnapshotStore store;
    private final Catalog catalog;
    private final Scope expected;
    private final Authority authority;
    private final NativeOracle oracle;
    private final Thread ownerLane;
    private boolean admitting;
    // Irreversible for this instance. Never start a second append after an
    // ambiguous save, even if a later observation would otherwise be REPLAY.
    private boolean blocked;

    /** Trusted composition only. Host must serialize revocation, author/world
     * scope changes, native observation and these calls on this same lane.
     * This is not a security boundary against arbitrary JVM/server code. */
    CampaignFactAdmission(CampaignSnapshotStore store,Catalog catalog,Scope expected,
            Authority authority,NativeOracle oracle) {
        this.store=Objects.requireNonNull(store);
        this.catalog=Objects.requireNonNull(catalog);
        this.expected=Objects.requireNonNull(expected);
        this.authority=Objects.requireNonNull(authority);
        this.oracle=Objects.requireNonNull(oracle);
        ownerLane=Thread.currentThread();
        if((Object)authority==oracle||!catalog.identity().equals(expected.catalogIdentity())
                ||!same(expected,authority.scope())||!same(expected,oracle.scope()))
            throw new IllegalArgumentException("campaign owner authorities");
    }

    /**
     * Admit at most one independently authorized positive historical fact.
     * No bootstrap, dispatch, effect receipt, rearm, automatic retry or
     * recovery write. Caller supplies only an opaque native attempt identity.
     */
    Decision admit(Object nativeAttempt) {
        if(Thread.currentThread()!=ownerLane||blocked||admitting||nativeAttempt==null)
            return result(Status.REFUSED);
        admitting=true;
        try{return admitOnce(nativeAttempt);}
        finally{admitting=false;}
    }

    /** Same owner instance, store and catalogue; no independent event latch
     * that could continue appending after this instance enters UNCERTAIN. */
    boolean companionMatches(CampaignSnapshotStore candidateStore,Catalog candidateCatalog,Scope scope) {
        return Thread.currentThread()==ownerLane&&!blocked&&!admitting
                &&store==candidateStore&&catalog==candidateCatalog&&same(expected,scope);
    }
    boolean enterCompanion(CampaignSnapshotStore candidateStore,Catalog candidateCatalog,Scope scope) {
        if(!companionMatches(candidateStore,candidateCatalog,scope))return false;
        admitting=true;
        try {
            if(live())return true;
        }catch(RuntimeException|LinkageError refused){/* fail closed */}
        admitting=false;
        return false;
    }
    boolean companionLive(CampaignSnapshotStore candidateStore,Catalog candidateCatalog,Scope scope) {
        return Thread.currentThread()==ownerLane&&!blocked&&admitting
                &&store==candidateStore&&catalog==candidateCatalog&&same(expected,scope)&&live();
    }
    void leaveCompanion(boolean ambiguousSave) {
        if(Thread.currentThread()!=ownerLane||!admitting)
            throw new IllegalStateException("campaign owner lane");
        if(ambiguousSave)blocked=true;
        admitting=false;
    }

    private Decision admitOnce(Object nativeAttempt) {
        final Permit permit;
        final Reading reading;
        try {
            if(!live())return result(Status.REFUSED);
            var allowed=authority.authorize(nativeAttempt);
            if(allowed==null||allowed.isEmpty())return result(Status.REFUSED);
            permit=allowed.get();
            if(permit.nativeAttempt()!=nativeAttempt||!same(expected,permit.scope())
                    ||!catalog.witnessFacts().contains(permit.fact())||!authority.current(permit)||!live())
                return result(Status.REFUSED);
            reading=oracle.observe(permit);
            if(reading==null||!same(expected,reading.scope())||!permit.authorization().equals(reading.authorization())
                    ||!permit.fact().equals(reading.fact())||!live()||!authority.current(permit)||!live())
                return result(Status.REFUSED);
            if(reading.measurement()!=Measurement.POSITIVE)return result(Status.NOT_POSITIVE);
        }catch(RuntimeException refused){return result(Status.REFUSED);}

        final CampaignSnapshotStore.Loaded loaded;
        final CampaignFacts model;
        try {
            var existing=store.load();
            // The owner/bootstrap must initialize explicitly. No empty fallback.
            if(existing.isEmpty())return result(Status.UNINITIALIZED);
            loaded=existing.get();
            model=CampaignFacts.restore(catalog,expected.campaign(),loaded.snapshot());
        }catch(CampaignSnapshotStore.Conflict conflict){return result(Status.CONFLICT);}
        catch(IOException|RuntimeException unavailable){return result(Status.UNAVAILABLE);}

        final Attempted attempted;
        final Snapshot next;
        try {
            // Derive the journal entry here solely from the independent reading.
            var evidence=new Witnessed(expected.campaign(),permit.fact(),reading.witness());
            attempted=new Attempted(evidence,loaded.digest());
            var applied=model.admitPositive(evidence);
            if(!live()||!authority.current(permit)||!live())return result(Status.REFUSED);
            if(applied==Result.REPLAY)return result(Status.REPLAY,attempted);
            if(applied==Result.CAPACITY)return result(Status.CAPACITY);
            if(applied!=Result.APPLIED)return result(Status.REFUSED);
            next=model.snapshot();
        }catch(RuntimeException refused){return result(Status.REFUSED);}

        // All authority checks and CAS run synchronously on the trusted owner
        // lane; native/author revocation must not race outside that contract.
        boolean ambiguousSave=true;
        try {
            var committed=store.save(Optional.of(loaded.digest()),next);
            if(!committed.snapshot().equals(next))return uncertain(attempted);
            ambiguousSave=false; // known exact commit/readback
            return result(Status.APPLIED,attempted);
        }catch(CampaignSnapshotStore.Conflict conflict){
            ambiguousSave=false; // known no commit
            return result(Status.CONFLICT);
        }catch(IOException|RuntimeException|LinkageError ambiguous){return uncertain(attempted);}
        finally {
            // Do not catch fatal Errors, but never let a surviving JVM
            // resume either owner after an unclassified save outcome.
            if(ambiguousSave)blocked=true;
        }
    }

    private Decision uncertain(Attempted attempted) {
        blocked=true;
        return result(Status.UNCERTAIN,attempted);
    }

    private boolean live() {
        return Thread.currentThread()==ownerLane&&same(expected,authority.scope())&&same(expected,oracle.scope());
    }
    private static boolean same(Scope expected,Scope actual) {
        return actual!=null&&expected.campaign().equals(actual.campaign())
                &&expected.catalogIdentity().equals(actual.catalogIdentity())&&expected.worldIdentity()==actual.worldIdentity();
    }
    private static Decision result(Status status){return new Decision(status,Optional.empty());}
    private static Decision result(Status status,Attempted attempted){return new Decision(status,Optional.of(attempted));}
}
