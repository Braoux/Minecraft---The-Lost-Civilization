package fr.tlc.expedition.core;

import java.util.Objects;
import java.util.Set;
import java.util.UUID;

/** Internal candidate observation, not an authority token. Pure and
 * deliberately unable to grant CrewVoyageRoles a live roster. */
final class CrewPresenceObservation {
    enum Status { DISABLED, REFUSED, GEOMETRY_ONLY }
    final Status status;
    final long tick;
    private final CrewVoyageRoles.Fence fence;
    private final Set<UUID> actors;
    private CrewPresenceObservation(Status status,long tick,CrewVoyageRoles.Fence fence,Set<UUID> actors){
        this.status=Objects.requireNonNull(status);this.tick=tick;this.fence=fence;this.actors=Set.copyOf(actors);
    }
    static CrewPresenceObservation unavailable(Status why){
        if(why==Status.GEOMETRY_ONLY)throw new IllegalArgumentException("unavailable geometry");
        return new CrewPresenceObservation(why,-1,null,Set.of());
    }
    static CrewPresenceObservation geometry(long tick,CrewVoyageRoles.Fence fence,Set<UUID> candidates){
        if(tick<0||fence==null||candidates==null||candidates.size()>CrewVoyageRoles.MAX_ABOARD||candidates.stream().anyMatch(Objects::isNull))
            throw new IllegalArgumentException("crew candidate bound");
        return new CrewPresenceObservation(Status.GEOMETRY_ONLY,tick,fence,candidates);
    }
    boolean currentFor(CrewVoyageRoles.Fence expected,long currentTick){
        return status==Status.GEOMETRY_ONLY&&tick==currentTick&&fence!=null&&fence.equals(expected);
    }
    /** Internal geometry candidates only. Never export identities or use as
     * a contribution, claim, or substitute for live authenticated contact. */
    Set<UUID> geometryCandidates(CrewVoyageRoles.Fence expected,long currentTick){
        return currentFor(expected,currentTick)?actors:null;
    }
    /** Sable 2.0.6 does not provide independent ServerPlayer collision
     * evidence. No current sample authorizes the role model. Null means
     * withdraw live authority, not a positively verified empty roster. */
    Set<UUID> presentForModel(){return null;}
    int aboardCandidates(){return actors.size();}
    @Override public String toString(){return "CrewPresence[status="+status+", candidates="+actors.size()+"]";}
}
