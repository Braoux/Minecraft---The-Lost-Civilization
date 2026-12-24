package fr.tlc.expedition.core;

import dev.ryanhcode.sable.Sable;
import dev.ryanhcode.sable.api.sublevel.SubLevelContainer;
import dev.ryanhcode.sable.sublevel.ServerSubLevel;
import dev.ryanhcode.sable.sublevel.plot.LevelPlot;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.chunk.LevelChunk;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.util.FakePlayer;
import java.util.HashSet;
import java.util.IdentityHashMap;
import java.util.Map;
import java.util.Set;
import java.util.List;
import java.util.UUID;

/** Locked, server-thread-only candidate for bounded grounded presence aboard
 * the reviewed #407 Sable cabin. No event registration, network, movement,
 * role assignment, safe handoff, contribution, campaign credit or player log.
 * A future host must bind the actual reviewed fixture body from its own
 * archive/identity authority; never accept that identity from a client. */
final class CrewSablePresenceAdapter {
    private static final boolean ACTIVATION=false;
    private static final int MAX_SERVER_PLAYERS=64, MAX_LOADED_BODIES=128;
    private static final int MAX_DECK_CHUNKS=4,MAX_BLOCK_ENTITY_KEYS=4096;
    private final ServerLevel level;
    private final MinecraftServer server;
    private final UUID session,vehicle;
    private final ServerSubLevel body;

    CrewSablePresenceAdapter(ServerLevel level,UUID session,ServerSubLevel reviewedBody){
        this.level=java.util.Objects.requireNonNull(level);this.server=level.getServer();
        this.session=java.util.Objects.requireNonNull(session);this.body=java.util.Objects.requireNonNull(reviewedBody);
        if(!server.isSameThread()||body.getLevel()!=level||body.isRemoved())throw new IllegalArgumentException("crew body scope");
        this.vehicle=java.util.Objects.requireNonNull(body.getUniqueId());
        if(vehicle.equals(session)||vehicle.equals(new UUID(0,0)))throw new IllegalArgumentException("crew body identity");
    }
    private CrewPresenceObservation refused(CrewPresenceObservation.Status why){return CrewPresenceObservation.unavailable(why);}
    private boolean hostScope(){return server.isSameThread()&&server.isDedicatedServer()&&server.usesAuthentication()
        &&server.enforceSecureProfile()&&server.getLevel(level.dimension())==level;}
    private boolean liveBody(){
        if(body.isRemoved()||body.getLevel()!=level||!vehicle.equals(body.getUniqueId()))return false;
        var c=SubLevelContainer.getContainer(level);
        if(c==null||c.getLevel()!=level||c.getAllSubLevels().size()>MAX_LOADED_BODIES
            ||c.getSubLevel(vehicle)!=body||body.getPlot().getSubLevel()!=body)return false;
        return true;
    }
    private boolean livePlayer(ServerPlayer p){
        return p!=null&&!(p instanceof FakePlayer)&&p.serverLevel()==level&&p.isAlive()&&!p.isRemoved()
            &&p.connection!=null&&p.connection.player==p&&p.connection.isAcceptingMessages()
            &&server.getPlayerList().getPlayer(p.getUUID())==p&&p.getGameProfile().getId().equals(p.getUUID());
    }
    private static boolean finite(double... values){for(double v:values)if(!Double.isFinite(v))return false;return true;}
    private static boolean normalBox(AABB b){return b!=null&&finite(b.minX,b.minY,b.minZ,b.maxX,b.maxY,b.maxZ)
        &&b.minX<b.maxX&&b.minY<b.maxY&&b.minZ<b.maxZ&&b.maxX-b.minX<=1&&b.maxZ-b.minZ<=1&&b.maxY-b.minY<=2.1;}
    /** Inspect only an already allocated/loaded chunk of this exact body.
     * `LevelPlot.getChunk` is a lookup; never use Level.getChunk or allocate
     * a chunk. LevelChunk.getBlockEntity(CHECK) may still promote pending
     * data; use the read-only union of live and pending block-entity keys.
     * Cache this native union once per actual chunk within the current sample. */
    private CrewDeckPresence.Cell readCell(LevelPlot plot,BlockPos center,int x,int y,int z,
            Map<LevelChunk,Set<BlockPos>> blockEntityKeys){
        BlockPos at=center.offset(x,y,z);ChunkPos global=new ChunkPos(at);
        if(plot.getSubLevel()!=body||!plot.contains(global))return CrewDeckPresence.Cell.OTHER_OR_UNAVAILABLE;
        ChunkPos local=plot.toLocal(global);
        if(plot.getChunkHolder(local)==null)return CrewDeckPresence.Cell.OTHER_OR_UNAVAILABLE;
        LevelChunk chunk=plot.getChunk(local);
        if(chunk==null||chunk.getLevel()!=level||!chunk.getPos().equals(global))return CrewDeckPresence.Cell.OTHER_OR_UNAVAILABLE;
        Set<BlockPos> keys=blockEntityKeys.get(chunk);
        if(keys==null){
            // Live roster has a cheap public count; the native union also
            // includes pending NBT and is checked immediately after lookup.
            if(blockEntityKeys.size()>=MAX_DECK_CHUNKS||chunk.getBlockEntities().size()>MAX_BLOCK_ENTITY_KEYS)
                throw new IllegalStateException("crew block entity roster bound");
            keys=chunk.getBlockEntitiesPos();
            if(keys==null||keys.size()>MAX_BLOCK_ENTITY_KEYS)throw new IllegalStateException("crew block entity roster bound");
            for(BlockPos key:keys)if(key==null||key instanceof BlockPos.MutableBlockPos
                ||(key.getX()>>4)!=global.x||(key.getZ()>>4)!=global.z
                ||key.getY()<level.getMinBuildHeight()||key.getY()>=level.getMaxBuildHeight())
                throw new IllegalStateException("crew block entity roster scope");
            blockEntityKeys.put(chunk,keys);
        }
        var state=chunk.getBlockState(at);
        if(y==0&&state.is(Blocks.SPRUCE_PLANKS)&&!keys.contains(at))return CrewDeckPresence.Cell.SPRUCE_FLOOR;
        if(y>0&&state.isAir()&&!keys.contains(at))return CrewDeckPresence.Cell.AIR;
        return CrewDeckPresence.Cell.OTHER_OR_UNAVAILABLE;
    }
    private boolean geometryMatchesBody(ServerPlayer p,Map<LevelChunk,Set<BlockPos>> blockEntityKeys){
        // Sable's packet mixin can set tracking from client plot coordinates;
        // its ServerPlayer collision early-return also sets grounded flags
        // from tracking without running the native collision solver. Neither
        // field is independent contact evidence. They are rejection hints
        // only; the useful observation is actual server pose plus deck blocks.
        if(!livePlayer(p)||p.isSpectator()||p.isPassenger()||p.isVehicle()||p.getVehicle()!=null
            ||p.getAbilities().flying||p.isFallFlying()||p.isSwimming()||p.isSleeping()||!p.onGround()
            ||Sable.HELPER.getContaining(p)!=null||Sable.HELPER.getTrackingSubLevel(p)!=body)return false;
        var plot=body.getPlot();var center=plot.getCenterBlock();var pose=body.logicalPose();
        var scale=pose.scale();var up=pose.transformNormal(new Vec3(0,1,0));
        if(!finite(scale.x(),scale.y(),scale.z(),up.x,up.y,up.z)
            ||Math.abs(scale.x()-1)>.0001||Math.abs(scale.y()-1)>.0001||Math.abs(scale.z()-1)>.0001||up.y<.94)return false;
        var box=p.getBoundingBox();if(!normalBox(box))return false;
        // Conservative envelope: inverse-transform all eight corners, not
        // only the feet or a global AABB enclosing the moving vessel.
        double lx=Double.POSITIVE_INFINITY,ly=lx,lz=lx,hx=Double.NEGATIVE_INFINITY,hy=hx,hz=hx;
        for(double x:new double[]{box.minX,box.maxX})for(double y:new double[]{box.minY,box.maxY})for(double z:new double[]{box.minZ,box.maxZ}){
            Vec3 local=pose.transformPositionInverse(new Vec3(x,y,z)).subtract(center.getX(),center.getY(),center.getZ());
            if(!finite(local.x,local.y,local.z))return false;
            lx=Math.min(lx,local.x);ly=Math.min(ly,local.y);lz=Math.min(lz,local.z);
            hx=Math.max(hx,local.x);hy=Math.max(hy,local.y);hz=Math.max(hz,local.z);
        }
        double feet=pose.transformPositionInverse(p.position()).y-center.getY();
        return CrewDeckPresence.supported(new CrewDeckPresence.Box(lx,ly,lz,hx,hy,hz),feet,
            (x,y,z)->readCell(plot,center,x,y,z,blockEntityKeys));
    }

    /** No enabled production path. A private future probe may measure
     * geometry just before a trusted server-thread observation; no caching
     * across packets/ticks or reconnects. Model presence remains unavailable
     * and safeHandoff must come from a separate native control gate. */
    CrewPresenceObservation sample(CrewVoyageRoles.Fence expected){
        if(!ACTIVATION)return refused(CrewPresenceObservation.Status.DISABLED);
        try{
            if(!hostScope()||expected==null||!session.equals(expected.session())||!vehicle.equals(expected.vehicle()))return refused(CrewPresenceObservation.Status.REFUSED);
            if(!liveBody())return refused(CrewPresenceObservation.Status.REFUSED);
            long tick=level.getGameTime();if(tick<0)return refused(CrewPresenceObservation.Status.REFUSED);
            var players=server.getPlayerList().getPlayers();if(players.size()>MAX_SERVER_PLAYERS)return refused(CrewPresenceObservation.Status.REFUSED);
            var present=new HashSet<UUID>();
            Map<LevelChunk,Set<BlockPos>> blockEntityKeys=new IdentityHashMap<>();
            for(ServerPlayer p:List.copyOf(players))if(geometryMatchesBody(p,blockEntityKeys)){
                if(!present.add(p.getUUID())||present.size()>CrewVoyageRoles.MAX_ABOARD)return refused(CrewPresenceObservation.Status.REFUSED);
            }
            if(!hostScope()||!liveBody()||level.getGameTime()!=tick)return refused(CrewPresenceObservation.Status.REFUSED);
            return CrewPresenceObservation.geometry(tick,expected,present);
        }catch(RuntimeException|LinkageError refused){return refused(CrewPresenceObservation.Status.REFUSED);}
    }
}
