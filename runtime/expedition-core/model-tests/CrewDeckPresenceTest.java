package fr.tlc.expedition.core;

import java.util.UUID;
import java.util.Set;

/** Synthetic predicate/model checks only; no Minecraft, players, native
 * collision, physics or authentication exercised. */
public final class CrewDeckPresenceTest {
    private static int checks;
    private static void must(boolean v){checks++;if(!v)throw new AssertionError("deck presence test "+checks);}
    private static CrewDeckPresence.Box box(double x,double y,double z){return new CrewDeckPresence.Box(x,y,z,x+.6,y+1.8,z+.6);}
    private static final CrewDeckPresence.ReadCell EMPTY=(x,y,z)->y==0?CrewDeckPresence.Cell.SPRUCE_FLOOR:CrewDeckPresence.Cell.AIR;
    public static void main(String[] args){
        must(CrewDeckPresence.supported(box(-.3,1,-.3),1,EMPTY));
        must(CrewDeckPresence.supported(box(1.2,.95,3.8),1.02,EMPTY));
        must(!CrewDeckPresence.supported(box(2.5,1,0),1,EMPTY));
        must(!CrewDeckPresence.supported(box(-2.01,1,0),1,EMPTY));
        must(!CrewDeckPresence.supported(box(0,1,5.5),1,EMPTY));
        must(!CrewDeckPresence.supported(box(0,1,-5.01),1,EMPTY));
        must(!CrewDeckPresence.supported(box(0,1.3,0),1.3,EMPTY));
        must(!CrewDeckPresence.supported(box(0,.7,0),.8,EMPTY));
        must(!CrewDeckPresence.supported(box(0,1,0),1.11,EMPTY));
        must(!CrewDeckPresence.supported(box(Double.NaN,1,0),1,EMPTY));
        must(!CrewDeckPresence.supported(box(0,1,0),Double.NaN,EMPTY));
        must(!CrewDeckPresence.supported(new CrewDeckPresence.Box(0,1,0,0,2.8,.6),1,EMPTY));
        must(!CrewDeckPresence.supported(new CrewDeckPresence.Box(0,1,0,.6,3.26,.6),1,EMPTY));
        must(!CrewDeckPresence.supported(new CrewDeckPresence.Box(0,1,0,1.51,2.8,.6),1,EMPTY));
        must(!CrewDeckPresence.supported(box(-.3,1,-.3),1,(x,y,z)-> x==-1&&z==-1&&y==0?CrewDeckPresence.Cell.OTHER_OR_UNAVAILABLE:EMPTY.read(x,y,z)));
        must(!CrewDeckPresence.supported(box(-.3,1,-.3),1,(x,y,z)-> x==0&&z==0&&y==2?CrewDeckPresence.Cell.OTHER_OR_UNAVAILABLE:EMPTY.read(x,y,z)));
        must(!CrewDeckPresence.supported(box(-.3,1,-.3),1,(x,y,z)->null));
        // Even a tiny positive overlap with a blocked adjacent cell refuses.
        must(!CrewDeckPresence.supported(new CrewDeckPresence.Box(.4,1,0,Math.nextUp(1.0),2.8,.6),1,
            (x,y,z)->x==1&&y==2?CrewDeckPresence.Cell.OTHER_OR_UNAVAILABLE:EMPTY.read(x,y,z)));
        must(CrewDeckPresence.supported(new CrewDeckPresence.Box(.4,1,0,1.0,2.8,.6),1,
            (x,y,z)->x==1?CrewDeckPresence.Cell.OTHER_OR_UNAVAILABLE:EMPTY.read(x,y,z)));
        // A 4-corner footprint has four actual support cells and all occupied
        // headroom; readers must never be called outside the authored deck.
        int[] reads={0};must(CrewDeckPresence.supported(box(-.3,1,-.3),1,(x,y,z)->{
            must(x>=-1&&x<=0&&z>=-1&&z<=0&&y>=0&&y<=2);reads[0]++;return EMPTY.read(x,y,z);
        }));must(reads[0]==12);
        // Model contract: presence without independently measured safety must
        // never give DRIVER or begin credit. Invalid sample withdraws roster.
        var a=UUID.randomUUID();var roles=new CrewVoyageRoles(UUID.randomUUID(),UUID.randomUUID(),CrewVoyageRoles.Mode.TEAM);
        must(roles.observe(roles.snapshot().fence(),Set.of(a),false)==CrewVoyageRoles.Result.APPLIED);
        must(roles.claim(roles.snapshot().fence(),a,CrewVoyageRoles.Role.DRIVER)==CrewVoyageRoles.Result.REFUSED);
        must(roles.beginOrResume(roles.snapshot().fence(),100)==CrewVoyageRoles.Result.REFUSED);
        must(roles.claim(roles.snapshot().fence(),a,CrewVoyageRoles.Role.ENGINEER)==CrewVoyageRoles.Result.APPLIED);
        must(roles.observe(roles.snapshot().fence(),null,false)==CrewVoyageRoles.Result.REFUSED);
        must(roles.snapshot().aboard()==0&&roles.snapshot().owners().isEmpty());
        var fence=roles.snapshot().fence();var candidates=new java.util.HashSet<UUID>();candidates.add(a);
        var obs=CrewPresenceObservation.geometry(42,fence,candidates);candidates.clear();
        must(obs.currentFor(fence,42)&&obs.aboardCandidates()==1&&obs.geometryCandidates(fence,42).equals(Set.of(a)));
        must(obs.geometryCandidates(fence,43)==null&&obs.presentForModel()==null&&!obs.toString().contains(a.toString()));
        var stale=new CrewVoyageRoles.Fence(fence.session(),fence.vehicle(),fence.incarnation(),fence.revision()+1);
        must(!obs.currentFor(stale,42)&&obs.geometryCandidates(stale,42)==null);
        var disabled=CrewPresenceObservation.unavailable(CrewPresenceObservation.Status.DISABLED);
        must(disabled.aboardCandidates()==0&&disabled.geometryCandidates(fence,42)==null&&disabled.presentForModel()==null);
        var over=new java.util.HashSet<UUID>();for(int i=0;i<9;i++)over.add(UUID.randomUUID());
        try{CrewPresenceObservation.geometry(42,fence,over);must(false);}catch(IllegalArgumentException correct){must(true);}
        try{obs.geometryCandidates(fence,42).clear();must(false);}catch(UnsupportedOperationException correct){must(true);}
        System.out.println("TLC_CREW_DECK_SYNTHETIC_PASS checks="+checks+" native=0 players=0");
    }
}
