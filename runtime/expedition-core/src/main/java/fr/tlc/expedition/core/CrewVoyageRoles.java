package fr.tlc.expedition.core;

import java.util.EnumMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;

/**
 * Pure, session-local contract for four complementary vehicle functions (#120).
 * It neither authenticates a caller nor controls a vehicle. A future native
 * adapter must supply authenticated actors, physical presence, safe handoff and
 * actual causal observations on the owning server thread. No callback here
 * grants campaign credit, grants items, teleports, or substitutes native evidence.
 */
public final class CrewVoyageRoles {
    public enum Role { DRIVER, ENGINEER, NAVIGATION, OPERATIONS }
    public enum Mode { PRACTICE, TEAM }
    public enum Phase { PREPARATION, ACTIVE, PAUSED_UNCREDITED, MODEL_COMPLETE }
    public enum Result { APPLIED, REFUSED, DUPLICATE }
    /** Generic model interlock only. These categories are owner-observed
     * conditions, never inferred from an RPM, item count or player assertion. */
    public enum OperationalBlocker { PROPULSION, RESOURCE, NAVIGATION, MISSION_SYSTEM, OTHER }
    public enum OperationalState { UNVERIFIED, INHIBITED, CLEARED }
    public static final int MAX_ABOARD=8, MAX_OBSERVATIONS=1024;
    public static final long READY_TICKS=2400;
    /** Session stays stable across a checkpoint; incarnation never grants authority across a restart. */
    public record Fence(UUID session, UUID vehicle, UUID incarnation, long revision) {}
    /** Internal causal evidence, server-side only; never export actors or events in a player report. */
    public record Contribution(UUID event,UUID actor,Role role) {
        public Contribution {
            Objects.requireNonNull(event);Objects.requireNonNull(actor);Objects.requireNonNull(role);
        }
    }
    private static List<Contribution> checkedLedger(UUID session,UUID vehicle,List<Contribution> ledger){
        Objects.requireNonNull(session);Objects.requireNonNull(vehicle);
        if(ledger.size()>MAX_OBSERVATIONS)throw new IllegalArgumentException("crew checkpoint bound");
        var stable=List.copyOf(ledger);
        Set<UUID> seen=new HashSet<>();
        for(var item:stable)if(!seen.add(item.event()))throw new IllegalArgumentException("duplicate crew event");
        return stable;
    }
    /** Safe checkpoint only: no owners, presence, offer, safety or credited terminal state. */
    public record Checkpoint(UUID session,UUID vehicle,List<Contribution> ledger) {
        public Checkpoint {ledger=checkedLedger(session,vehicle,ledger);}
        /** External storage must still enforce exact prior digest and save boundary. */
        public boolean extendsPrior(Checkpoint prior){
            return prior!=null&&session.equals(prior.session)&&vehicle.equals(prior.vehicle)
                &&ledger.size()>=prior.ledger.size()&&ledger.subList(0,prior.ledger.size()).equals(prior.ledger);
        }
    }
    /** Historical terminal MODEL evidence, never a recoverable checkpoint or
     * proof of a real arrival. The four selected event references already
     * belong to the same causal ledger; no separate player/role ledger. */
    public record Completion(UUID session,UUID vehicle,List<Contribution> ledger,Map<Role,UUID> matchingEvents){
        public Completion{
            ledger=checkedLedger(session,vehicle,ledger);
            if(matchingEvents==null||matchingEvents.size()!=Role.values().length)
                throw new IllegalArgumentException("invalid crew completion");
            var byId=new LinkedHashMap<UUID,Contribution>();
            for(var c:ledger)byId.put(c.event(),c);
            var actors=new HashSet<UUID>();
            var chosen=new EnumMap<Role,UUID>(Role.class);
            for(Role role:Role.values()){
                UUID event=matchingEvents.get(role);
                var c=event==null?null:byId.get(event);
                if(c==null||c.role()!=role||!actors.add(c.actor()))
                    throw new IllegalArgumentException("invalid crew completion");
                chosen.put(role,event);
            }
            var canonical=new EnumMap<Role,UUID>(Role.class);
            if(!selectMatchingEvents(ledger,Role.values(),0,new HashSet<>(),actors,canonical)||!canonical.equals(chosen))
                throw new IllegalArgumentException("noncanonical crew completion");
            matchingEvents=Map.copyOf(chosen);
        }
        /** Historical prefix only; exact prior digest, world save and terminal
         * authority still require an independent owner transaction. */
        public boolean extendsPrior(Checkpoint prior){
            return prior!=null&&session.equals(prior.session())&&vehicle.equals(prior.vehicle())
                &&ledger.size()>=prior.ledger().size()&&ledger.subList(0,prior.ledger().size()).equals(prior.ledger());
        }
        @Override public String toString(){return "CrewCompletion[redacted]";}
    }
    public record Offer(UUID proposer, Role from, UUID recipient, Role to, Fence fence) {}
    /** Internal authority snapshot, not an exportable player report. */
    public record Snapshot(Fence fence,Phase phase,boolean safe,Map<Role,UUID> owners,Mode mode,
                           int aboard, Set<Role> observedRoles, int distinctContributors, boolean pendingExchange,OperationalState operationalState) {}

    private final UUID session,vehicle,incarnation=UUID.randomUUID();
    private final Mode mode;
    private long revision;
    private Phase phase=Phase.PREPARATION;
    private boolean safe;
    private Set<UUID> aboard=Set.of();
    private final EnumMap<Role,UUID> owners=new EnumMap<>(Role.class);
    private final EnumMap<Role,Set<UUID>> contributions=new EnumMap<>(Role.class);
    private final Map<UUID,Contribution> observations=new LinkedHashMap<>();
    private Offer offer;
    // Voluntary preparation only; never checkpointed, exported or inferred
    // from presence or assignment. A change of physical authority clears it.
    private final EnumMap<Role,Long> readyTicks=new EnumMap<>(Role.class);
    // Per-incarnation high-water. Never reset by a vote, refusal, phase,
    // ownership change or invalidation. The native owner supplies this tick.
    // No persistence or transfer to a recovered incarnation.
    private long ownerTickHighWater=-1;
    // Not persisted: recovery has unknown operational status and must obtain
    // fresh, independently verified complete native checks before resuming.
    private OperationalState operational=OperationalState.UNVERIFIED;
    private final Set<OperationalBlocker> latchedBlockers=java.util.EnumSet.noneOf(OperationalBlocker.class);
    private long clearanceTick=-1;

    public CrewVoyageRoles(UUID session,UUID vehicle,Mode mode){
        this.session=Objects.requireNonNull(session);this.vehicle=Objects.requireNonNull(vehicle);this.mode=Objects.requireNonNull(mode);
        for (Role r:Role.values()) contributions.put(r,new HashSet<>());
    }
    private Fence fence(){return new Fence(session,vehicle,incarnation,revision);}
    private boolean current(Fence expected){return fence().equals(expected) && phase!=Phase.MODEL_COMPLETE && revision<Long.MAX_VALUE;}
    private void changed(){revision++;offer=null;readyTicks.clear();clearanceTick=-1;}
    private boolean owns(UUID actor,Role role){return actor!=null && role!=null && aboard.contains(actor) && actor.equals(owners.get(role));}
    private boolean full(){return owners.size()==Role.values().length && aboard.containsAll(owners.values()) && new HashSet<>(owners.values()).size()==4;}
    private boolean driverSafe(Role a,Role b){return safe || (a!=Role.DRIVER && b!=Role.DRIVER);}
    public synchronized Snapshot snapshot(){
        Set<Role> roles=new HashSet<>();contributions.forEach((role, actors)->{if(!actors.isEmpty())roles.add(role);});
        Set<UUID> actors=new HashSet<>();contributions.values().forEach(actors::addAll);
        return new Snapshot(fence(),phase,safe,Map.copyOf(owners),mode,aboard.size(),Set.copyOf(roles),actors.size(),offer!=null,operational);
    }
    public synchronized Optional<Offer> pendingExchange(){return Optional.ofNullable(offer);}

    /** Package-private, personal read for the existing voluntary board only.
     * Categories come from the already recorded contributions, never from
     * the actor's current role. This is historical model data (including safe
     * checkpoints), not current participation, readiness or native evidence.
     * The caller still owes independent exact actor/presence authorization;
     * aboard in this model is not that proof. Terminal model reads are allowed
     * as before; no revision, offer, ledger or ownership is changed. */
    synchronized Optional<Set<Role>> recordedRolesForPresentActor(Fence expected,UUID actor){
        if(expected==null||actor==null||!fence().equals(expected)||!aboard.contains(actor))
            return Optional.empty();
        Set<Role> own=new HashSet<>();
        for(Role role:Role.values())if(contributions.get(role).contains(actor))own.add(role);
        return Optional.of(Set.copyOf(own));
    }

    /** Adapter submits an authoritative complete aboard set plus current safe-handoff observation.
     * A stale callback cannot restore a revoked role. Disconnect immediately revokes only absent owners.
     * Invalid current input withdraws authority (no stale live roster); stale input cannot change state.
     */
    public synchronized Result observe(Fence expected,Set<UUID> present,boolean safeHandoff){
        if(!current(expected))return Result.REFUSED;
        if(present==null||present.size()>MAX_ABOARD||present.stream().anyMatch(Objects::isNull)){
            aboard=Set.of();safe=false;owners.clear();if(phase==Phase.ACTIVE)phase=Phase.PAUSED_UNCREDITED;
            changed();return Result.REFUSED;
        }
        Set<UUID> next=Set.copyOf(present);
        if (aboard.equals(next)&&safe==safeHandoff)return Result.DUPLICATE;
        aboard=next;safe=safeHandoff;
        boolean lost=owners.entrySet().removeIf(e->!aboard.contains(e.getValue()));
        if(lost && phase==Phase.ACTIVE)phase=Phase.PAUSED_UNCREDITED;
        changed();return Result.APPLIED;
    }
    /** Claim an empty role, not someone else's. A reconnect grants nothing implicitly. */
    public synchronized Result claim(Fence expected,UUID actor,Role role){
        if(!current(expected)||actor==null||role==null||!aboard.contains(actor)||owners.containsKey(role)||owners.containsValue(actor)||!driverSafe(role,role))return Result.REFUSED;
        owners.put(role,actor);changed();return Result.APPLIED;
    }
    /** A voluntary release is distinct from a disconnect; driver releases only in safe handoff state. */
    public synchronized Result release(Fence expected,UUID actor,Role role){
        if(!current(expected)||!owns(actor,role)||!driverSafe(role,role))return Result.REFUSED;
        owners.remove(role);if(phase==Phase.ACTIVE)phase=Phase.PAUSED_UNCREDITED;
        changed();return Result.APPLIED;
    }
    /** Voluntary atomic move to an empty role while preparing/reorganizing.
     * Never surrender the original role if the target has ceased to be vacant.
     * The same driver handoff guard applies to both the old and new role. */
    public synchronized Result moveToVacant(Fence expected,UUID actor,Role from,Role to){
        if(!current(expected)||(phase!=Phase.PREPARATION&&phase!=Phase.PAUSED_UNCREDITED)
                ||to==null||from==to||!owns(actor,from)||owners.containsKey(to)||!driverSafe(from,to))
            return Result.REFUSED;
        owners.remove(from);owners.put(to,actor);changed();return Result.APPLIED;
    }
    /** Only the actual holder can offer exchange. One offer at a time; no ownership changes yet. */
    public synchronized Result offerExchange(Fence expected,UUID actor,Role from,Role to){
        UUID peer=to==null?null:owners.get(to);
        if(!current(expected)||offer!=null||from==to||!owns(actor,from)||!owns(peer,to)||!driverSafe(from,to))return Result.REFUSED;
        changed();offer=new Offer(actor,from,peer,to,fence());return Result.APPLIED;
    }
    /** Acceptance by the other current holder is explicit and swaps both roles atomically. */
    public synchronized Result acceptExchange(Fence expected,UUID actor){
        if(!current(expected)||offer==null||!offer.fence().equals(expected)||!offer.recipient().equals(actor)
            ||!owns(offer.proposer(),offer.from())||!owns(actor,offer.to())||!driverSafe(offer.from(),offer.to()))return Result.REFUSED;
        owners.put(offer.from(),actor);owners.put(offer.to(),offer.proposer());changed();return Result.APPLIED;
    }
    public synchronized Result cancelExchange(Fence expected,UUID actor){
        if(!current(expected)||offer==null||actor==null||(!actor.equals(offer.proposer())&&!actor.equals(offer.recipient())))return Result.REFUSED;
        changed();return Result.APPLIED;
    }
    /** Voluntary suspension of the credited-team model, by one exact present
     * current holder. Never a brake, safe-handoff assertion or role release.
     * Keep all assignments and recorded contributions; stop accepting new
     * contribution events until the existing owner explicitly resumes. The
     * future host independently authenticates the real actor and presence. */
    public synchronized Result pauseCredited(Fence expected,UUID actor,Role role){
        if(!current(expected)||mode!=Mode.TEAM||phase!=Phase.ACTIVE||!owns(actor,role))return Result.REFUSED;
        phase=Phase.PAUSED_UNCREDITED;changed();return Result.APPLIED;
    }
    /** An unavailable/discontinuous observation never clears previously
     * latched blockers or grants authority. A credited active voyage becomes
     * suspended while all physical activities remain outside this model. */
    private void loseOperationalEvidence(){
        operational=OperationalState.UNVERIFIED;clearanceTick=-1;
        if(phase==Phase.ACTIVE)phase=Phase.PAUSED_UNCREDITED;
        changed();
    }

    /** The caller already authenticated current model authority. An observed
     * backwards native tick is a discontinuity: invalidate prompts,
     * operational clearance and confirmations, preserve the high-water. */
    private boolean acceptOwnerTick(long tick){
        if(tick<0||tick<ownerTickHighWater){
            loseOperationalEvidence();return false;
        }
        ownerTickHighWater=tick;
        return true;
    }

    /** Copy one bounded, complete enum set before touching the latch.
     * Invalid input is unknown, never partial clearing or a clear report. */
    private static Set<OperationalBlocker> checkedBlockers(Set<OperationalBlocker> supplied){
        if(supplied==null)return null;
        try{
            int cap=OperationalBlocker.values().length,size=supplied.size(),seen=0;
            if(size<0||size>cap)return null;
            var result=java.util.EnumSet.noneOf(OperationalBlocker.class);
            for(Object entry:supplied){
                if(++seen>cap||!(entry instanceof OperationalBlocker blocker)||!result.add(blocker))return null;
            }
            return seen==size?result:null;
        }catch(RuntimeException invalid){return null;}
    }

    /** Trusted server owner only: genuine observed blockers on exact body and
     * fence. Empty, invalid or unavailable report never means cleared. Known
     * blockers accumulate until an independent complete resolution check.
     * No contribution, damage, resource consumption or physical stop. */
    public synchronized Result observeOperationalBlockers(Fence expected,Set<OperationalBlocker> observed,long tick){
        if(!current(expected)||mode!=Mode.TEAM)return Result.REFUSED;
        if(!acceptOwnerTick(tick))return Result.REFUSED;
        var copy=checkedBlockers(observed);
        if(copy==null||copy.isEmpty()){
            loseOperationalEvidence();return Result.REFUSED;
        }
        boolean added=latchedBlockers.addAll(copy);
        if(!added&&operational==OperationalState.INHIBITED)return Result.DUPLICATE;
        operational=OperationalState.INHIBITED;clearanceTick=-1;
        if(phase==Phase.ACTIVE)phase=Phase.PAUSED_UNCREDITED;
        changed();return Result.APPLIED;
    }

    /** Trusted owner explicitly invalidates interrupted/unavailable or
     * replaced native operational evidence, even when known set is empty. */
    public synchronized Result invalidateOperationalEvidence(Fence expected,long tick){
        if(!current(expected)||mode!=Mode.TEAM)return Result.REFUSED;
        if(!acceptOwnerTick(tick))return Result.REFUSED;
        loseOperationalEvidence();return Result.APPLIED;
    }

    /** Trusted owner attests fresh complete operational checks AND the actual
     * resolution of every latched blocker on the exact current vehicle.
     * Unavailable checks, mere absence of a report or user assertions cannot
     * call this. Resolved categories come from independent native evidence;
     * they must equal the full latched set, never a partial resolution.
     * A same-state fresh check refreshes tick without forcing new votes.
     * No auto-resume, no resource or safety/arrival evidence inferred. */
    public synchronized Result observeOperationalClearance(Fence expected,Set<OperationalBlocker> resolved,long tick){
        if(!current(expected)||mode!=Mode.TEAM)return Result.REFUSED;
        if(!acceptOwnerTick(tick))return Result.REFUSED;
        var copy=checkedBlockers(resolved);
        if(copy==null||!latchedBlockers.equals(copy)){
            loseOperationalEvidence();return Result.REFUSED;
        }
        if(operational==OperationalState.CLEARED){clearanceTick=tick;return Result.DUPLICATE;}
        operational=OperationalState.CLEARED;latchedBlockers.clear();
        changed();clearanceTick=tick;return Result.APPLIED;
    }

    /** Four voluntary confirmations, bound to the exact current assignments,
     * same preparation generation and owner tick. No movement, vote disclosure,
     * automatic resumption or other player's confirmation. A role/presence/
     * safety/exchange/phase change clears all choices. A vote alone advances
     * only the fence and expires its operational clearance tick, preserving
     * the other confirmations and operational status. */
    public synchronized Result setReadiness(Fence expected,UUID actor,Role role,boolean ready,long tick){
        if(!current(expected)||mode!=Mode.TEAM||(phase!=Phase.PREPARATION&&phase!=Phase.PAUSED_UNCREDITED)
            ||!owns(actor,role))return Result.REFUSED;
        if(!acceptOwnerTick(tick))return Result.REFUSED;
        if(!ready){
            if(readyTicks.remove(role)==null)return Result.DUPLICATE;
            revision++;clearanceTick=-1;return Result.APPLIED;
        }
        if(!safe||!full()||offer!=null||operational!=OperationalState.CLEARED)return Result.REFUSED;
        var prior=readyTicks.put(role,tick);
        if(prior!=null&&prior==tick)return Result.DUPLICATE;
        revision++;clearanceTick=-1;return Result.APPLIED;
    }

    /** Trusted owner invalidation if a connection/presence authority is
     * replaced or discontinuous even when the subsequent UUID set is equal.
     * This is not a new grant; callers must separately revoke physical
     * ownership/presence when appropriate. Never restores readiness. */
    public synchronized Result invalidateReadiness(Fence expected){
        if(!current(expected)||mode!=Mode.TEAM||(phase!=Phase.PREPARATION&&phase!=Phase.PAUSED_UNCREDITED))
            return Result.REFUSED;
        // An empty map does not mean there are no outstanding UI prompts.
        // Advance the fence and clear any exchange even in that case.
        changed();return Result.APPLIED;
    }

    /** Explicit trusted owner decision to begin/resume the credited-team
     * model only after four fresh voluntary readiness choices and its
     * independently verified physical conditions/decision are satisfied.
     * Tick is supplied by the actual owner, never the player. No movement. */
    public synchronized Result beginOrResume(Fence expected,long tick){
        if(!current(expected)||mode!=Mode.TEAM||(phase!=Phase.PREPARATION&&phase!=Phase.PAUSED_UNCREDITED))
            return Result.REFUSED;
        if(!acceptOwnerTick(tick))return Result.REFUSED;
        if(!safe||!full()||offer!=null||operational!=OperationalState.CLEARED||clearanceTick!=tick||readyTicks.size()!=Role.values().length
            ||readyTicks.values().stream().anyMatch(t->t>tick||tick-t>READY_TICKS))return Result.REFUSED;
        phase=Phase.ACTIVE;changed();return Result.APPLIED;
    }
    /** Model one causal fact accepted by future trusted native adapter. Its event ID
     * is session-local and one-use across all roles; no native action performed here.
     * A generation change revokes old authorization but never rewrites past evidence.
     * Credit requires independently observed operational clearance on this
     * exact owner tick and current fence; a standing status is not enough.
     * A forward stale-tick refusal creates no event and does not infer a
     * physical fault. Actual observation loss is independently invalidated.
     */
    public synchronized Result observeContribution(Fence expected,UUID actor,Role role,UUID event,long nativeTick){
        if(!current(expected)||phase!=Phase.ACTIVE||mode!=Mode.TEAM||!full()||!owns(actor,role)||event==null)return Result.REFUSED;
        if(!acceptOwnerTick(nativeTick)||operational!=OperationalState.CLEARED||clearanceTick!=nativeTick)return Result.REFUSED;
        if(observations.containsKey(event))return Result.DUPLICATE;
        if(observations.size()>=MAX_OBSERVATIONS)return Result.REFUSED;
        record(new Contribution(event,actor,role));return Result.APPLIED;
    }
    private void record(Contribution c){
        observations.put(c.event(),c);contributions.get(c.role()).add(c.actor());
    }

    /** Snapshot only after the trusted native adapter observed safe handoff. The
     * caller must fence the actual world save and the checkpoint together. This
     * does not stop or save Minecraft and must never be driven by a client.
     */
    public synchronized Optional<Checkpoint> checkpoint(Fence expected){
        if(!current(expected)||mode!=Mode.TEAM||!safe||offer!=null
            ||(phase!=Phase.ACTIVE&&phase!=Phase.PAUSED_UNCREDITED))return Optional.empty();
        return Optional.of(new Checkpoint(session,vehicle,List.copyOf(observations.values())));
    }

    /** Restore only an independently selected checkpoint of this session/vehicle.
     * New authority incarnation, revision zero, no live claims or safe status;
     * historical evidence alone cannot resume or grant credit. A trusted host
     * must ensure one live model, same saved world, genuine presence and safe
     * re-entry. Never use as an automatic fallback on missing/corrupt state.
     */
    public static CrewVoyageRoles recover(UUID session,UUID vehicle,Checkpoint checkpoint){
        if(checkpoint==null||!checkpoint.session().equals(session)||!checkpoint.vehicle().equals(vehicle))
            throw new IllegalArgumentException("wrong crew checkpoint identity");
        var recovered=new CrewVoyageRoles(session,vehicle,Mode.TEAM);
        recovered.phase=Phase.PAUSED_UNCREDITED;
        for(var c:checkpoint.ledger())recovered.record(c);
        return recovered;
    }

    /** Assignment-independent matching: four different currently aboard role holders
     * must have made four different complementary contributions, possibly before swaps.
     * One actor contributing to all posts can never satisfy this matching.
     */
    private boolean matching(Role[] roles,int at,Set<UUID> used,Set<UUID> crew){
        if(at==roles.length)return true;
        for(UUID a:contributions.get(roles[at])) if(crew.contains(a)&&used.add(a)){
            if(matching(roles,at+1,used,crew))return true;
            used.remove(a);
        }
        return false;
    }
    /** Deterministically select the first usable witness per distinct actor
     * in actual ledger order, backtracking over at most the four terminal
     * crew members per role. No new event, claim, authority or arrival fact. */
    private static boolean selectMatchingEvents(Iterable<Contribution> ledger,Role[] roles,int at,Set<UUID> used,Set<UUID> crew,EnumMap<Role,UUID> chosen){
        if(at==roles.length)return true;
        Role role=roles[at];var tried=new HashSet<UUID>();
        for(var c:ledger){
            UUID actor=c.actor();
            if(c.role()!=role||!crew.contains(actor)||!tried.add(actor)||!used.add(actor))continue;
            chosen.put(role,c.event());
            if(selectMatchingEvents(ledger,roles,at+1,used,crew,chosen))return true;
            chosen.remove(role);used.remove(actor);
        }
        return false;
    }
    /** Terminal historical receipt only. All live authority was frozen by
     * MODEL_COMPLETE; no callers may reopen it as an active checkpoint.
     * Exact terminal fence selects an existing model result, not a proof of
     * current physical state, independent arrival or actual world save. */
    public synchronized Optional<Completion> completionForSave(Fence expected){
        if(expected==null||!fence().equals(expected)||mode!=Mode.TEAM||phase!=Phase.MODEL_COMPLETE
            ||!safe||!full()||offer!=null)return Optional.empty();
        var selected=new EnumMap<Role,UUID>(Role.class);
        if(!selectMatchingEvents(observations.values(),Role.values(),0,new HashSet<>(),Set.copyOf(owners.values()),selected))
            return Optional.empty();
        return Optional.of(new Completion(session,vehicle,List.copyOf(observations.values()),selected));
    }
    /** Voluntary aggregate debrief for a current holder only. This returns
     * only whether the four-person matching predicate is satisfied, never
     * individual evidence, physical arrival, safety, or permission to finish.
     * The owner must independently authorize disclosure of this aggregate.
     * A false result can change after another genuine contribution. */
    synchronized Optional<Boolean> complementaryRecordForHolder(Fence expected, UUID actor){
        if(!current(expected)||mode!=Mode.TEAM||phase!=Phase.ACTIVE||actor==null
            ||!aboard.contains(actor)||!owners.containsValue(actor)||!full())return Optional.empty();
        return Optional.of(matching(Role.values(),0,new HashSet<>(),Set.copyOf(owners.values())));
    }

    /** Call only at an observed safe arrival after independent native route/return evidence.
     * Even MODEL_COMPLETE is purely hypothetical and never an unlock.
     * The owner must independently refresh operational evidence on the same
     * native tick and current fence, even after an apparent safe arrival.
     */
    public synchronized Result modelComplete(Fence expected,boolean arrivalObserved,long nativeTick){
        if(!current(expected)||mode!=Mode.TEAM||phase!=Phase.ACTIVE||!safe||!arrivalObserved||!full())return Result.REFUSED;
        if(!acceptOwnerTick(nativeTick)||operational!=OperationalState.CLEARED||clearanceTick!=nativeTick
            ||!matching(Role.values(),0,new HashSet<>(),Set.copyOf(owners.values())))return Result.REFUSED;
        phase=Phase.MODEL_COMPLETE;changed();return Result.APPLIED;
    }
}
