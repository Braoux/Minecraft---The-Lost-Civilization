package fr.tlc.unified;

import java.util.*;
import net.minecraft.core.Direction;
import net.minecraft.core.BlockPos;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;

/** Read-only player access candidate for the existing nine stock fixtures.
 * Never activates from the old player-host locks. Owner must bind exact
 * reviewed archive, closed seed/cold/readback, and all 27 point proofs first.
 * No commands, station mutation, stock reset, ticket acquisition, vehicles,
 * cross-station transfer, actor creation, event registration or auth changes. */
final class StockPlayerAccess {
    private static final boolean STOCK_ROUTES_ACTIVE=false;
    private static final boolean TARGET_TRIAL_ACTIVE=false; // Separate bounded player experiment, never a proof.
    private static final boolean HABITABLE_ROUTE_BOUND=false; // Requires fresh exact 27-point common proof.
    static final String ROUTE_PROOF_SOURCE="9db30402e9539ae92463231c18591e5ab4d6893c";
    static final String ROUTE_PROOF_RUN="51605554455";
    static final String ROUTE_PROOF_SHA="317532bdbe473a2fd0d2762785aaee9c52d9968f4464ec03e9eb1dd894482ecd";
    // Exact closed host's nine stock ticket rectangles, inclusive x0,x1,z0,z1.
    // No new arbitrary envelope or persistent forced chunk; owner alone holds tickets.
    static List<List<Integer>> fixedTicketRects(){return List.of(
        List.of(4046,4145,-22,33),List.of(-776,-760,-8,8),List.of(-770,-742,-1026,-1010),
        List.of(-1803,-1781,1016,1035),List.of(608,991,1016,1031),List.of(1760,1887,1016,1031),
        List.of(746,790,-52,52),List.of(751,785,-1045,-1003),List.of(1760,1823,-1056,-993));}
    interface Owner {
        boolean admitted(ServerLevel target);
        boolean hubReady();
        boolean stockAccessApproved(); // immutable lineage + reviewed exact route source/witness
        boolean stockFixtureReady(StockTransitWitness.Station station); // actual independently bound fixture readback
        boolean recordStock(SessionJournal.Event event,SessionJournal.Outcome result);
        void groundTransit(ServerPlayer p,boolean entering);
        boolean groundTrialCanEnter(ServerPlayer p);
    }
    private final ServerLevel level;
    private final Owner owner;
    StockPlayerAccess(ServerLevel level,Owner owner){this.level=Objects.requireNonNull(level);this.owner=Objects.requireNonNull(owner);}
    private static final Map<StockTransitWitness.Station,AABB> ROOMS=Map.of(
        StockTransitWitness.Station.GROUND,new AABB(746,-59,-52,791,-48,53),
        StockTransitWitness.Station.TRAIN,new AABB(608,-61,1016,992,-52,1032),
        StockTransitWitness.Station.CREW120,new AABB(1760,-61,1016,1888,-52,1032),
        StockTransitWitness.Station.NAVAL,new AABB(751,-59,-1045,786,-45,-1002),
        StockTransitWitness.Station.SUB415,new AABB(1769,-49,-1056,1816,-25,-1005),
        StockTransitWitness.Station.CIVILAIR,new AABB(4047,69,-21,4145,90,33),
        StockTransitWitness.Station.SPACE,new AABB(-775,64,-7,-760,75,8),
        StockTransitWitness.Station.DISCOVERY,new AABB(-1802,-61,1017,-1781,-56,1035),
        StockTransitWitness.Station.CAMP,new AABB(-770,-61,-1026,-742,-54,-1010));
    private static final Map<StockTransitWitness.Station,List<SessionJournal.Event>> EVENTS=Map.of(
        StockTransitWitness.Station.GROUND,List.of(SessionJournal.Event.GROUND_ENTER,SessionJournal.Event.GROUND_RETURN),
        StockTransitWitness.Station.TRAIN,List.of(SessionJournal.Event.TRAIN_ENTER,SessionJournal.Event.TRAIN_RETURN),
        StockTransitWitness.Station.CREW120,List.of(SessionJournal.Event.CREW120_ENTER,SessionJournal.Event.CREW120_RETURN),
        StockTransitWitness.Station.NAVAL,List.of(SessionJournal.Event.NAVAL_ENTER,SessionJournal.Event.NAVAL_RETURN),
        StockTransitWitness.Station.SUB415,List.of(SessionJournal.Event.SUB415_ENTER,SessionJournal.Event.SUB415_RETURN),
        StockTransitWitness.Station.CIVILAIR,List.of(SessionJournal.Event.CIVILAIR_ENTER,SessionJournal.Event.CIVILAIR_RETURN),
        StockTransitWitness.Station.SPACE,List.of(SessionJournal.Event.SPACE_ENTER,SessionJournal.Event.SPACE_RETURN),
        StockTransitWitness.Station.DISCOVERY,List.of(SessionJournal.Event.DISCOVERY_ENTER,SessionJournal.Event.DISCOVERY_RETURN),
        StockTransitWitness.Station.CAMP,List.of(SessionJournal.Event.CAMP_ENTER,SessionJournal.Event.CAMP_RETURN));
    private static final Map<StockTransitWitness.Station,String> LABELS=Map.of(
        StockTransitWitness.Station.GROUND,"Sol individuel",StockTransitWitness.Station.TRAIN,"Train Create",
        StockTransitWitness.Station.CREW120,"Train équipage",StockTransitWitness.Station.NAVAL,"Bateau",
        StockTransitWitness.Station.SUB415,"Sous-marin",StockTransitWitness.Station.CIVILAIR,"Vol civil",
        StockTransitWitness.Station.SPACE,"Espace (surface)",StockTransitWitness.Station.DISCOVERY,"Découvertes",
        StockTransitWitness.Station.CAMP,"Foyer et animaux");
    static boolean contains(StockTransitWitness.Station station,AABB body){return ROOMS.containsKey(station)&&TransitSafety.inside(ROOMS.get(station),body);}
    static boolean overlaps(StockTransitWitness.Station station,AABB body){return ROOMS.containsKey(station)&&body!=null&&ROOMS.get(station).intersects(body);}
    static boolean targetTrial(){return TARGET_TRIAL_ACTIVE;}
    private static boolean inScope(StockTransitWitness.Station s){
        return !TARGET_TRIAL_ACTIVE||s==StockTransitWitness.Station.GROUND||s==StockTransitWitness.Station.TRAIN;
    }
    static boolean sourceLock(){return STOCK_ROUTES_ACTIVE&&(HABITABLE_ROUTE_BOUND||TARGET_TRIAL_ACTIVE);}
    boolean enabled(){return sourceLock()&&owner.stockAccessApproved();}
    private boolean scoped(){return enabled()&&owner.admitted(level)&&level.getServer().isSameThread();}
    boolean insideRoom(ServerPlayer p){
        return enabled()&&p.level()==level&&ROOMS.entrySet().stream().filter(e->inScope(e.getKey())).anyMatch(e->TransitSafety.inside(e.getValue(),p.getBoundingBox()));
    }
    /** Bounded local recovery envelope; ordinary return uses exact exit floor.
     * Emergency hub-only move requires a separate voluntary stable-body check. */
    boolean insideWalkRecovery(ServerPlayer p){
        return enabled()&&p.level()==level&&ROOMS.entrySet().stream().filter(e->inScope(e.getKey())).map(Map.Entry::getValue).anyMatch(b->TransitSafety.inside(
            new AABB(b.minX-8,-64,b.minZ-8,b.maxX+8,b.maxY+8,b.maxZ+8),p.getBoundingBox()));
    }
    boolean acceptsLoginPosition(ServerPlayer p){return insideRoom(p)||insideWalkRecovery(p);}
    private static boolean authenticatedDismounted(ServerLevel l,ServerPlayer p){
        return TransitSafety.auth(l,p)&&p.connection.isAcceptingMessages()&&p.getOffhandItem().isEmpty()
            &&!p.isVehicle()&&p.getPassengers().isEmpty()&&p.onGround()&&!p.isSwimming()&&!p.isFallFlying()&&!p.isSleeping();
    }
    private static boolean physicallySafe(ServerLevel l,StockTransitWitness.Point point,ServerPlayer p,AABB body){
        return StockTransitWitness.check(l,point,p,body)==StockTransitWitness.Check.OK
            &&StockTransitWitness.check(l,point,p,StockTransitWitness.standing(point))==StockTransitWitness.Check.OK;
    }
    private static boolean pair(StockTransitWitness.Station station,StockTransitWitness.Point from,StockTransitWitness.Point to,boolean enter){
        return enter?from==station.pad&&to==station.entry:from==station.exit&&to==StockTransitWitness.HUB;
    }
    private boolean transfer(ServerPlayer p,StockTransitWitness.Station station,boolean enter){
        final var from=enter?station.pad:station.exit;
        final var to=enter?station.entry:StockTransitWitness.HUB;
        if(!scoped()||!inScope(station)||!owner.hubReady()||!pair(station,from,to,enter)||!authenticatedDismounted(level,p))return false;
        if(enter){if(TARGET_TRIAL_ACTIVE&&station==StockTransitWitness.Station.GROUND&&!owner.groundTrialCanEnter(p))return false;if(!owner.stockFixtureReady(station)||!physicallySafe(level,from,p,p.getBoundingBox()))return false;}
        else if(StockTransitWitness.stoodAtExit(level,station,p)!=StockTransitWitness.Check.OK)return false;
        Vec3 dest=to.center(),delta=dest.subtract(p.position());
        if(!physicallySafe(level,to,p,p.getBoundingBox().move(delta.x,delta.y,delta.z)))return false;
        // Synchronous server-thread teleport; actor only, never a body, seat,
        // passenger, vehicle, block, world, forced landing or another station.
        p.teleportTo(level,dest.x,dest.y,dest.z,180f,0f);
        if(!authenticatedDismountedAfter(p)||p.position().distanceToSqr(dest)>1e-12||!physicallySafe(level,to,p,p.getBoundingBox())){
            p.connection.disconnect(Component.literal("Transfert non vérifié. Aucun banc réinitialisé."));
            throw new IllegalStateException("stock transfer postcondition");
        }
        if(station==StockTransitWitness.Station.GROUND)owner.groundTransit(p,enter);
        return true;
    }
    /** Recovery after an ordinary fall outside a stock room. Never relocate a
     * rider, air/swimming actor or player in another dimension. Source must be
     * one exact dry standing cell, physically loaded, native collision-clear,
     * foreign- and Sable-AABB-clear. This nonstation outcome is not journal PASS. */
    boolean emergencyReturn(ServerPlayer p){
        if(!scoped()||!owner.hubReady()||insideRoom(p)||!insideWalkRecovery(p)||!p.isShiftKeyDown()
            ||!authenticatedDismounted(level,p)||!safeRecoverySource(p,p.getBoundingBox())
            ||!safeRecoverySource(p,EntityType.PLAYER.getDimensions().makeBoundingBox(p.position())))return false;
        var to=StockTransitWitness.HUB;Vec3 at=to.center(),delta=at.subtract(p.position());
        if(!physicallySafe(level,to,p,p.getBoundingBox().move(delta.x,delta.y,delta.z)))return false;
        // Same actor-only path as regular return. No fixture or vehicle state touched.
        p.teleportTo(level,at.x,at.y,at.z,180f,0f);
        if(!authenticatedDismountedAfter(p)||p.position().distanceToSqr(at)>1e-12||!physicallySafe(level,to,p,p.getBoundingBox())){
            p.connection.disconnect(Component.literal("Retour de secours non vérifié."));return false;
        }
        p.sendSystemMessage(Component.literal("Retour de secours effectué, hors résultat de station."));
        System.out.println("TLC_STOCK_ACCESS_ESCAPE_UNRECORDED reason=outside_schema");return true;
    }
    private boolean safeRecoverySource(ServerPlayer p,AABB body){
        var q=BlockPos.containing(p.position());
        if(!TransitSafety.inside(new AABB(q.getX(),q.getY(),q.getZ(),q.getX()+1,q.getY()+2,q.getZ()+1),body)
            ||Math.abs(body.minY-q.getY())>1e-6||!level.getWorldBorder().isWithinBounds(body)||!level.getForcedChunks().isEmpty())return false;
        for(int x=(q.getX()-1)>>4;x<=(q.getX()+1)>>4;x++)for(int z=(q.getZ()-1)>>4;z<=(q.getZ()+1)>>4;z++){
            long key=ChunkPos.asLong(x,z);var center=new BlockPos((x<<4)+8,q.getY(),(z<<4)+8);
            if(level.getChunkSource().getChunkNow(x,z)==null||!level.getChunkSource().isPositionTicking(key)
                ||!level.areEntitiesLoaded(key)||!level.isPositionEntityTicking(center))return false;
        }
        var floor=level.getBlockState(q.below());
        if(!floor.equals(physical(q.below()))||!floor.isFaceSturdy(level,q.below(),Direction.UP)||!floor.getFluidState().isEmpty()
            ||!level.getFluidState(q.below()).isEmpty()||level.getBlockEntity(q.below())!=null)return false;
        for(var block:List.of(q,q.above()))if(!Blocks.AIR.defaultBlockState().equals(physical(block))
            ||!level.getBlockState(block).equals(Blocks.AIR.defaultBlockState())||!level.getFluidState(block).isEmpty()||level.getBlockEntity(block)!=null)return false;
        if(!level.getEntities((Entity)null,body).stream().allMatch(e->e==p)||!level.noCollision(p,body))return false;
        try{
            var container=GroundWitness.container(level);var bodies=container.bodies();
            if(bodies.size()!=container.occupied().cardinality())return false;
            var ids=new HashSet<UUID>();String[] fields={"minX","minY","minZ","maxX","maxY","maxZ"};
            for(Object rig:bodies){
                if(rig==null||GroundWitness.call(rig,"getLevel")!=level||!Boolean.FALSE.equals(GroundWitness.call(rig,"isRemoved"))
                    ||!(GroundWitness.call(rig,"getUniqueId") instanceof UUID id)||!ids.add(id))return false;
                Object box=GroundWitness.call(rig,"boundingBox");double[] a=new double[6];
                for(int i=0;i<6;i++)a[i]=((Number)GroundWitness.call(box,fields[i])).doubleValue();
                for(int i=0;i<3;i++)if(!Double.isFinite(a[i])||!Double.isFinite(a[i+3])||a[i]>=a[i+3])return false;
                if(new AABB(a[0],a[1],a[2],a[3],a[4],a[5]).intersects(body.inflate(.25)))return false;
            }
            return true;
        }catch(ReflectiveOperationException|RuntimeException invalid){return false;}
    }
    private net.minecraft.world.level.block.state.BlockState physical(BlockPos q){
        var c=level.getChunkSource().getChunkNow(q.getX()>>4,q.getZ()>>4);if(c==null)return null;
        int i=c.getSectionIndex(q.getY());var sections=c.getSections();
        return i<0||i>=sections.length||sections[i]==null?null:sections[i].getBlockState(q.getX()&15,q.getY()&15,q.getZ()&15);
    }
    private boolean authenticatedDismountedAfter(ServerPlayer p){
        // Immediately after the native teleport onGround may be cleared until
        // end of tick; the exact floor, full body and identity are reobserved.
        return TransitSafety.auth(level,p)&&p.connection.isAcceptingMessages()&&p.getOffhandItem().isEmpty()
            &&!p.isVehicle()&&p.getPassengers().isEmpty()&&!p.isSwimming()&&!p.isFallFlying()&&!p.isSleeping();
    }
    private static String returnHint(StockTransitWitness.Station s){
        var distance=s.exit.block().subtract(s.entry.block());
        String x=distance.getX()==0?"":Math.abs(distance.getX())+" bloc(s) "+(distance.getX()>0?"est":"ouest");
        String z=distance.getZ()==0?"":Math.abs(distance.getZ())+" bloc(s) "+(distance.getZ()>0?"sud":"nord");
        return "Retour : "+x+(x.isEmpty()||z.isEmpty()?"":" et ")+z+" depuis l'arrivée ; mains vides, clic droit au centre du sol.";
    }
    /** Owner only calls this after its exact actual actor authentication. All
     * claimed stock-pad interactions are consumed, even when degraded. */
    boolean click(PlayerInteractEvent.RightClickBlock e){
        if(e.getLevel()!=level||e.getHand()!=InteractionHand.MAIN_HAND||e.getFace()!=Direction.UP
            ||!(e.getEntity() instanceof ServerPlayer p)||!scoped())return false;
        for(var station:StockTransitWitness.Station.values()){
            if(!inScope(station))continue;
            boolean enter=e.getPos().equals(station.pad.block().below());
            boolean back=e.getPos().equals(station.exit.block().below());
            if(!enter&&!back)continue;
            // No remote activation by a click from outside the exact body zone.
            var from=enter?station.pad:station.exit;
            if(!TransitSafety.inside(from.zone(),p.getBoundingBox()))return false;
            e.setCanceled(true);e.setCancellationResult(InteractionResult.SUCCESS);
            var event=EVENTS.get(station).get(enter?0:1);
            SessionJournal.Outcome result;
            try{
                // No stock reset path: crouch-click at a pad is explicitly
                // blocked and cannot silently turn into access or reset.
                boolean ok=(!enter||!p.isShiftKeyDown())&&transfer(p,station,enter);
                result=ok?SessionJournal.Outcome.PASS:SessionJournal.Outcome.BLOCKED;
                if(ok&&enter){p.sendSystemMessage(Component.literal(LABELS.get(station)+(TARGET_TRIAL_ACTIVE?" : essai expérimental, résultat non acquis. ":" : visite de banc stocké, conduite non qualifiée. ")+returnHint(station)));}
                else if(!ok){p.displayClientMessage(Component.literal(enter?"Banc en attente, occupé ou non vérifié. Aucun reset automatique.":"Retour temporairement bloqué : attendre une dalle libre, descendre du véhicule."),true);}
            }catch(RuntimeException refused){result=SessionJournal.Outcome.FAIL;}
            // Return must not strand a real actor if report writing fails.
            if(!owner.recordStock(event,result)&&p.connection.isAcceptingMessages())
                p.sendSystemMessage(Component.literal("Observation non enregistrée : rapport indisponible."));
            return true;
        }
        return false;
    }
    void showStatus(ServerPlayer p){
        if(!scoped())return;
        var ready=new ArrayList<String>();var degraded=new ArrayList<String>();
        for(var station:StockTransitWitness.Station.values()){
            boolean ok=false;try{ok=inScope(station)&&owner.stockFixtureReady(station);}catch(RuntimeException ignored){}
            (ok?ready:degraded).add(LABELS.get(station));
        }
        p.sendSystemMessage(Component.literal("Bancs consultables (stock, pas conduite) : "+(ready.isEmpty()?"aucun":String.join(", ",ready))));
        if(!degraded.isEmpty())p.sendSystemMessage(Component.literal("En attente : "+String.join(", ",degraded)));
    }
}
