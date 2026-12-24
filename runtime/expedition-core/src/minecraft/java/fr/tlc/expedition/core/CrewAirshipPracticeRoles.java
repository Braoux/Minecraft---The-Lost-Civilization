package fr.tlc.expedition.core;

import dev.ryanhcode.sable.Sable;
import dev.ryanhcode.sable.api.physics.handle.RigidBodyHandle;
import dev.ryanhcode.sable.api.sublevel.SubLevelContainer;
import dev.ryanhcode.sable.sublevel.ServerSubLevel;
import java.util.HashSet;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.network.chat.Component;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.fml.ModList;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import org.joml.Vector3d;
import org.joml.Vector3dc;

/**
 * Source-locked practice-only workstations on the exact candidate crew airship.
 * No event subscription, no host registration, no physical vehicle control,
 * no unlock/credit/export. The closed 0-actor native proof must NOT instantiate
 * this class. A reviewed local player host could explicitly wire the methods.
 *
 * Sable 2.0.6's ServerPlayer tracking/onGround/collision flags are packet-derived,
 * not independent contact evidence. A current server ray against existing real
 * deck geometry is required. This is a conservative interaction guard, not
 * a claim of continuous physical locomotion or adversarial movement security.
 */
public final class CrewAirshipPracticeRoles {
    private static final boolean ACTIVATION=false;
    private static final String WORLD="tlc-crew-airship";
    private static final int MAX_PLAYERS=4, DWELL=20;
    private record Station(CrewVoyageRoles.Role role,Block block){}
    private static final Map<BlockPos,Station> STATIONS=Map.of(
        new BlockPos(2,1,-5),new Station(CrewVoyageRoles.Role.DRIVER,Blocks.LECTERN),
        new BlockPos(-2,1,-5),new Station(CrewVoyageRoles.Role.NAVIGATION,Blocks.CARTOGRAPHY_TABLE),
        new BlockPos(-2,1,5),new Station(CrewVoyageRoles.Role.ENGINEER,Blocks.BARREL),
        new BlockPos(2,1,5),new Station(CrewVoyageRoles.Role.OPERATIONS,Blocks.CRAFTING_TABLE));
    private final DedicatedServer server;
    private final ServerLevel level;
    private final UUID vehicle;
    private final BlockPos plot;
    private final CrewVoyageRoles roles;
    private long motionTick=Long.MIN_VALUE;
    private Vec3 lastCenter;
    private int stillTicks;
    private boolean closed;

    private CrewAirshipPracticeRoles(DedicatedServer server,ServerLevel level,UUID vehicle,BlockPos verifiedPlot,UUID session){
        this.server=server;this.level=level;this.vehicle=vehicle;this.plot=verifiedPlot.immutable();
        roles=new CrewVoyageRoles(session,vehicle,CrewVoyageRoles.Mode.PRACTICE);
    }
    /** Only a future exact native owner, with verified body/plot, can call this.
     * No env, command or input can toggle activation. No auto-registration.
     */
    static Optional<CrewAirshipPracticeRoles> create(DedicatedServer server,ServerLevel level,UUID vehicle,BlockPos verifiedPlot,UUID session){
        if(!ACTIVATION||server==null||level==null||vehicle==null||verifiedPlot==null||session==null)return Optional.empty();
        var owner=new CrewAirshipPracticeRoles(server,level,vehicle,verifiedPlot,session);
        try{return owner.scope()&&owner.body()!=null?Optional.of(owner):Optional.empty();}
        catch(RuntimeException ignored){return Optional.empty();}
    }
    private static boolean mod(String id,String expected){return ModList.get().getModContainerById(id).map(m->expected.equals(m.getModInfo().getVersion().toString())).orElse(false);}
    private boolean scope(){
        var list=server.getPlayerList();var props=server.getProperties();
        return ACTIVATION&&!closed&&server.isSameThread()&&server.overworld()==level&&WORLD.equals(props.levelName)
            &&server.usesAuthentication()&&props.onlineMode&&props.enforceSecureProfile&&server.enforceSecureProfile()
            &&props.enforceWhitelist&&server.isEnforceWhitelist()&&list.isUsingWhitelist()&&list.getOps().getUserList().length==0
            &&"127.0.0.1".equals(props.serverIp)&&"127.0.0.1".equals(server.getLocalIp())&&!props.enableRcon&&!props.enableQuery
            &&list.getPlayerCount()<=MAX_PLAYERS&&list.getWhiteListNames().length<=MAX_PLAYERS
            &&mod("minecraft","1.21.1")&&mod("neoforge","21.1.268")&&mod("create","6.0.10")&&mod("sable","2.0.6")&&mod("aeronautics_bundled","1.3.3");
    }
    private ServerSubLevel body(){
        var container=SubLevelContainer.getContainer(level);
        if(container==null||container.getLevel()!=level||container.getLoadedCount()!=1||container.getOccupancy().cardinality()!=1)return null;
        if(!(container.getSubLevel(vehicle) instanceof ServerSubLevel b)||b.isRemoved()||b.getLevel()!=level||!vehicle.equals(b.getUniqueId())||!plot.equals(b.getPlot().getCenterBlock()))return null;
        return b;
    }
    private boolean authentic(ServerPlayer p){
        var list=server.getPlayerList();
        // Exact stock class (reject FakePlayer and unknown alternate subclasses),
        // actual live authenticated list membership, no spectator/creative/OP, no seat.
        return p!=null&&p.getClass()==ServerPlayer.class&&p.getServer()==server&&p.serverLevel()==level
            &&p.connection!=null&&p.connection.isAcceptingMessages()&&p.isAlive()&&!p.isRemoved()
            &&p.gameMode.getGameModeForPlayer()==GameType.ADVENTURE&&!p.isPassenger()&&!p.isSpectator()&&!p.isCreative()
            &&p.getUUID().equals(p.getGameProfile().getId())&&list.getPlayer(p.getUUID())==p
            &&list.isWhiteListed(p.getGameProfile())&&!list.isOp(p.getGameProfile())&&!p.hasPermissions(2);
    }
    private static boolean finite(Vec3 p){return p!=null&&Double.isFinite(p.x)&&Double.isFinite(p.y)&&Double.isFinite(p.z);}
    private static boolean finite(Vector3dc p){return p!=null&&Double.isFinite(p.x())&&Double.isFinite(p.y())&&Double.isFinite(p.z());}
    static boolean clearDeck(int x,int z){return Math.abs(z)<=5&&Math.abs(x)<=2&&(Math.abs(z)<5||Math.abs(x)<=1);}
    private boolean ownedBlock(ServerSubLevel b,BlockPos pos,Block expected){return Sable.HELPER.getContaining(level,pos)==b&&level.getBlockState(pos).is(expected);}
    private boolean poseShape(ServerSubLevel b){
        var pose=b.logicalPose();var scale=pose.scale();var up=pose.transformPosition(Vec3.atCenterOf(plot.above())).subtract(pose.transformPosition(Vec3.atCenterOf(plot)));
        return finite(scale)&&Math.abs(scale.x()-1)<.001&&Math.abs(scale.y()-1)<.001&&Math.abs(scale.z()-1)<.001&&finite(up)&&up.y>.98&&Math.abs(up.length()-1)<.002;
    }
    // Sable's raycast maps world endpoints into each real sublevel plot and returns
    // the actual first block in plot coords. Verify against exact expected plot.
    private BlockHitResult ray(ServerPlayer p,Vec3 from,Vec3 to){return level.clip(new ClipContext(from,to,ClipContext.Block.COLLIDER,ClipContext.Fluid.NONE,p));}
    private boolean onDeck(ServerPlayer p,ServerSubLevel b){
        if(!authentic(p)||!poseShape(b)||Sable.HELPER.getTrackingSubLevel(p)!=b)return false;
        Vec3 world=p.position();if(!finite(world)||Sable.HELPER.getContaining(level,world)!=null)return false;
        var pose=b.logicalPose();Vec3 local=pose.transformPositionInverse(world);if(!finite(local))return false;
        Vec3 r=local.subtract(plot.getX(),plot.getY(),plot.getZ());
        if(Math.abs(r.y-1)>.075)return false;
        int x=(int)Math.floor(r.x),z=(int)Math.floor(r.z);if(!clearDeck(x,z))return false;
        // Margin is deliberately restrictive around the edge of a cell so that
        // the practice guard cannot treat reaching from outside the deck as aboard.
        for(double dx:new double[]{-.30,.30})for(double dz:new double[]{-.30,.30}){
            int cx=(int)Math.floor(r.x+dx),cz=(int)Math.floor(r.z+dz);if(!clearDeck(cx,cz))return false;
            BlockPos foot=plot.offset(cx,0,cz);
            if(!ownedBlock(b,foot,Blocks.SPRUCE_PLANKS)||!level.getBlockState(foot.above()).isAir()||!level.getBlockState(foot.above(2)).isAir())return false;
        }
        BlockPos support=plot.offset(x,0,z);
        Vec3 from=pose.transformPosition(local.add(0,.15,0)),to=pose.transformPosition(local.add(0,-.22,0));
        if(!finite(from)||!finite(to)||Sable.HELPER.getContaining(level,from)!=null||Sable.HELPER.getContaining(level,to)!=null)return false;
        BlockHitResult h=ray(p,from,to);
        return h!=null&&h.getType()==HitResult.Type.BLOCK&&support.equals(h.getBlockPos())&&h.getDirection()==Direction.UP&&ownedBlock(b,support,Blocks.SPRUCE_PLANKS);
    }
    private boolean reach(ServerPlayer p,ServerSubLevel b,BlockPos target,Station station){
        if(!ownedBlock(b,target,station.block())||!onDeck(p,b))return false;
        Vec3 from=p.getEyePosition(),to=b.logicalPose().transformPosition(Vec3.atCenterOf(target));
        if(!finite(from)||!finite(to)||Sable.HELPER.getContaining(level,from)!=null||Sable.HELPER.getContaining(level,to)!=null
            ||from.distanceTo(to)>Math.min(3.0,p.blockInteractionRange()))return false;
        BlockHitResult h=ray(p,from,to);return h!=null&&h.getType()==HitResult.Type.BLOCK&&target.equals(h.getBlockPos())&&ownedBlock(b,target,station.block());
    }
    // Safe handoff is more restrictive than momentary speed: actual native body
    // motion, level attitude, low launch deck and 20 consecutive stable ticks.
    private boolean safeHandoff(ServerSubLevel b){
        long now=level.getGameTime();var handle=RigidBodyHandle.of(b);Vec3 center=b.logicalPose().transformPosition(Vec3.atCenterOf(plot));
        boolean safe=handle!=null&&handle.isValid()&&poseShape(b)&&finite(center)&&center.y>=80.0&&center.y<=81.0;
        if(safe){var v=handle.getLinearVelocity(new Vector3d());var w=handle.getAngularVelocity(new Vector3d());safe=finite(v)&&finite(w)&&v.lengthSquared()<=.08*.08&&w.lengthSquared()<=.02*.02;}
        if(now!=motionTick){
            stillTicks=safe&&lastCenter!=null&&now==motionTick+1&&lastCenter.distanceTo(center)<=.025?Math.min(DWELL,stillTicks+1):0;
            motionTick=now;lastCenter=safe?center:null;
        }
        if(!safe){stillTicks=0;lastCenter=null;}
        return safe&&stillTicks==DWELL;
    }
    private void withdraw(){stillTicks=0;lastCenter=null;motionTick=Long.MIN_VALUE;roles.observe(roles.snapshot().fence(),Set.of(),false);}
    /** Server owner invokes once per Post tick and before handling real gesture. */
    private ServerSubLevel refresh(){
        if(!server.isSameThread())return null;
        try{
            if(!scope()){withdraw();return null;}ServerSubLevel b=body();if(b==null||!poseShape(b)){withdraw();return null;}
            var present=new HashSet<UUID>();for(var p:server.getPlayerList().getPlayers())if(onDeck(p,b))present.add(p.getUUID());
            roles.observe(roles.snapshot().fence(),present,safeHandoff(b));return b;
        }catch(RuntimeException refused){withdraw();return null;}
    }
    void onServerTick(){refresh();}
    void close(){if(server.isSameThread()){withdraw();closed=true;}}
    private static boolean gesture(ServerPlayer p){return p.isShiftKeyDown()&&p.getMainHandItem().isEmpty()&&p.getOffhandItem().isEmpty();}
    private static void hint(ServerPlayer p,String text){p.displayClientMessage(Component.literal(text),true);}
    private static String label(CrewVoyageRoles.Role r){return switch(r){case DRIVER->"pilotage";case NAVIGATION->"navigation";case ENGINEER->"ingénierie";case OPERATIONS->"opérations";};}
    private void claimOrExchange(ServerPlayer p,CrewVoyageRoles.Role desired){
        var snap=roles.snapshot();UUID actor=p.getUUID();var pending=roles.pendingExchange();
        if(pending.isPresent()&&pending.get().recipient().equals(actor)&&pending.get().from()==desired){
            hint(p,roles.acceptExchange(snap.fence(),actor)==CrewVoyageRoles.Result.APPLIED?"Échange de postes accepté.":"Échange refusé; vérifiez la mise en sécurité.");return;
        }
        var current=snap.owners().entrySet().stream().filter(e->e.getValue().equals(actor)).map(Map.Entry::getKey).findFirst();
        if(current.isEmpty()){
            hint(p,roles.claim(snap.fence(),actor,desired)==CrewVoyageRoles.Result.APPLIED?"Poste d'essai : "+label(desired):"Poste indisponible ou échange non sûr.");return;
        }
        if(current.get()==desired){hint(p,"Poste d'essai déjà occupé par vous.");return;}
        if(roles.offerExchange(snap.fence(),actor,current.get(),desired)==CrewVoyageRoles.Result.APPLIED){
            hint(p,"Échange proposé.");var other=server.getPlayerList().getPlayer(snap.owners().get(desired));
            if(authentic(other))hint(other,"Échange proposé : accroupi, clic droit au poste "+label(current.get())+".");
        }else hint(p,"Échange indisponible; libérez votre poste si nécessaire.");
    }
    /** Right-click sneak empty hands = claim/offer/accept; ordinary interactions unchanged. */
    void right(PlayerInteractEvent.RightClickBlock e){
        if(!ACTIVATION||!(e.getEntity() instanceof ServerPlayer p)||e.getHand()!=InteractionHand.MAIN_HAND||e.getLevel()!=level||!gesture(p))return;
        Station station=STATIONS.get(e.getPos().subtract(plot));if(station==null)return;
        try {
            ServerSubLevel b=refresh();if(b==null||!reach(p,b,e.getPos(),station))return;
            e.setCanceled(true);e.setCancellationResult(InteractionResult.SUCCESS);claimOrExchange(p,station.role());
        }catch(RuntimeException refused){if(server.isSameThread())withdraw();}
    }
    /** Left-click START on own exact station, sneak empty hands = release.
     * Separate gesture makes duplicate right-click packets incapable of toggling release.
     */
    void left(PlayerInteractEvent.LeftClickBlock e){
        if(!ACTIVATION||!(e.getEntity() instanceof ServerPlayer p)||e.getAction()!=PlayerInteractEvent.LeftClickBlock.Action.START||e.getLevel()!=level||!gesture(p))return;
        Station station=STATIONS.get(e.getPos().subtract(plot));if(station==null)return;
        try {
            ServerSubLevel b=refresh();if(b==null||!reach(p,b,e.getPos(),station))return;
            e.setCanceled(true);var snap=roles.snapshot();
            hint(p,roles.release(snap.fence(),p.getUUID(),station.role())==CrewVoyageRoles.Result.APPLIED?"Poste d'essai libéré.":"Libération refusée; vérifiez la mise en sécurité.");
        }catch(RuntimeException refused){if(server.isSameThread())withdraw();}
    }
}
