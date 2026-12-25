package fr.tlc.expedition.core;

import com.simibubi.create.content.contraptions.actors.seat.SeatBlock;
import com.simibubi.create.content.contraptions.actors.seat.SeatEntity;
import dev.ryanhcode.sable.api.sublevel.ServerSubLevelContainer;
import dev.ryanhcode.sable.api.sublevel.SubLevelContainer;
import dev.ryanhcode.sable.sublevel.ServerSubLevel;
import dev.ryanhcode.sable.sublevel.plot.LevelPlot;
import dev.ryanhcode.sable.sublevel.plot.PlotChunkHolder;
import java.util.Objects;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.ServerGamePacketListenerImpl;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.LevelChunk;
import net.neoforged.neoforge.common.util.FakePlayer;

/** Locked observation of one actual reciprocal native mount, not free-deck
 * presence, a crew roster, an authority token, or any control capability. */
final class CrewSeatMountObservation implements AutoCloseable {
    private static final boolean ACTIVATION=false;
    private static final int MAX_PLOT_LOADED_CHUNKS=128;
    enum Status { DISABLED, REFUSED, EXACT_NATIVE_MOUNT_OBSERVED }
    private final ServerLevel level;
    private final MinecraftServer server;
    private final Thread lane;
    private final UUID session,bodyId,actorId,seatId;
    private final long epoch;
    private final ServerSubLevel body;
    private final ServerSubLevelContainer container;
    private final LevelPlot plot;
    private final ServerPlayer actor;
    private final ServerGamePacketListenerImpl listener;
    private final SeatEntity seat;
    private final BlockPos position;
    private final BlockState expectedSeatState;
    private final ResourceLocation expectedSeatBlockId;
    private boolean closed,sampling;
    private Loaded anchor;

    /** Future owner supplies exact installed seat cell/state, current native
     * body/actor/seat/listener references and independent session epoch.
     * The owner must close before a disconnect, dismount, unload, body/seat
     * replacement or scope transition, even if a loss is never sampled.
     * No discovery, seat creation, registration or caller is provided. */
    CrewSeatMountObservation(ServerLevel level,UUID session,long epoch,
            ServerSubLevel body,ServerPlayer actor,ServerGamePacketListenerImpl listener,
            SeatEntity seat,BlockPos position,BlockState expectedSeatState,ResourceLocation expectedSeatBlockId){
        if(!ACTIVATION)throw new IllegalStateException("mount observation disabled");
        this.level=Objects.requireNonNull(level);this.server=level.getServer();this.lane=Thread.currentThread();
        this.session=Objects.requireNonNull(session);this.epoch=epoch;
        this.body=Objects.requireNonNull(body);this.actor=Objects.requireNonNull(actor);
        this.listener=Objects.requireNonNull(listener);this.seat=Objects.requireNonNull(seat);
        this.position=Objects.requireNonNull(position).immutable();
        this.expectedSeatState=Objects.requireNonNull(expectedSeatState);
        this.expectedSeatBlockId=Objects.requireNonNull(expectedSeatBlockId);
        if(!server.isSameThread()||epoch<0||session.equals(new UUID(0,0)))
            throw new IllegalArgumentException("mount scope");
        this.bodyId=Objects.requireNonNull(body.getUniqueId());
        this.actorId=Objects.requireNonNull(actor.getUUID());
        this.seatId=Objects.requireNonNull(seat.getUUID());
        var zero=new UUID(0,0);
        if(bodyId.equals(zero)||actorId.equals(zero)||seatId.equals(zero)
            ||actorId.equals(seatId))
            throw new IllegalArgumentException("mount identity");
        this.container=Objects.requireNonNull(SubLevelContainer.getContainer(level));
        this.plot=Objects.requireNonNull(body.getPlot());
        if(!live())throw new IllegalArgumentException("mount identity");
    }
    private boolean live(){
        if(closed||Thread.currentThread()!=lane)return false;
        try{
            if(!server.isSameThread()||!server.isDedicatedServer()||!server.usesAuthentication()
                ||!server.enforceSecureProfile()||server.getLevel(level.dimension())!=level
                ||SubLevelContainer.getContainer(level)!=container||container.getLevel()!=level
                ||body.getLevel()!=level||body.isRemoved()||!bodyId.equals(body.getUniqueId())
                ||container.getSubLevel(bodyId)!=body||body.getPlot()!=plot||plot.getSubLevel()!=body
                ||actor instanceof FakePlayer||actor.isRemoved()||!actor.isAlive()
                ||actor.isSpectator()||actor.isCreative()||actor.level()!=level
                ||!actorId.equals(actor.getUUID())||actor.getGameProfile()==null
                ||!actorId.equals(actor.getGameProfile().getId())||server.getPlayerList().getPlayer(actorId)!=actor
                ||level.getEntity(actorId)!=actor||level.getEntity(actor.getId())!=actor
                ||actor.connection!=listener||listener.player!=actor||!listener.isAcceptingMessages()
                ||actor.hasDisconnected()||seat.getClass()!=SeatEntity.class||seat.isRemoved()
                ||!seat.isAlive()||seat.level()!=level||!seatId.equals(seat.getUUID())
                ||level.getEntity(seatId)!=seat||level.getEntity(seat.getId())!=seat
                ||!position.equals(seat.blockPosition())||!container.inBounds(position)){
                closed=true;return false;
            }
            return true;
        }catch(RuntimeException|LinkageError refused){closed=true;return false;}
    }
    private record Loaded(PlotChunkHolder holder,LevelChunk chunk){
        @Override public String toString(){return "Loaded[redacted]";}
    }
    private static boolean same(Loaded a,Loaded b){
        return a!=null&&b!=null&&a.holder()==b.holder()&&a.chunk()==b.chunk();
    }
    private Loaded read(){
        var global=new ChunkPos(position);
        if(!plot.contains(global)||container.getPlot(global)!=plot
            ||plot.getLoadedChunks().size()>MAX_PLOT_LOADED_CHUNKS)return null;
        var holder=plot.getChunkHolder(plot.toLocal(global));
        if(holder==null||!plot.getLoadedChunks().contains(holder))return null;
        var chunk=holder.getChunk();
        if(chunk==null||holder.getTickingChunk()!=chunk||chunk.getLevel()!=level
            ||!chunk.getPos().equals(global))return null;
        var loaded=new Loaded(holder,chunk);
        if(anchor!=null&&!same(anchor,loaded))return null;
        var state=chunk.getBlockState(position);
        var block=state.getBlock();
        var type=seat.getType();
        var seatType=ResourceLocation.fromNamespaceAndPath("create","seat");
        if(state!=expectedSeatState||block.getClass()!=SeatBlock.class
            ||!"create".equals(expectedSeatBlockId.getNamespace())
            ||!expectedSeatBlockId.equals(BuiltInRegistries.BLOCK.getKey(block))
            ||BuiltInRegistries.BLOCK.getOptional(expectedSeatBlockId).orElse(null)!=block
            ||!seatType.equals(BuiltInRegistries.ENTITY_TYPE.getKey(type))
            ||BuiltInRegistries.ENTITY_TYPE.getOptional(seatType).orElse(null)!=type
            ||actor.getVehicle()!=seat||!seat.hasPassenger(actor))return null;
        var riders=seat.getPassengers();
        if(riders.size()!=1||riders.get(0)!=actor)return null;
        if(anchor==null)anchor=loaded;
        return loaded;
    }
    /** Result is a current observation only; never consume it as membership,
     * free-walking presence or authorization. Exact expected session and epoch
     * are supplied independently by the future owner and checked twice. */
    Status sample(UUID expectedSession,long expectedEpoch,long expectedTick){
        if(Thread.currentThread()!=lane||closed)return Status.REFUSED;
        if(!ACTIVATION)return Status.DISABLED;
        if(sampling)return Status.REFUSED;
        if(!session.equals(expectedSession)||epoch!=expectedEpoch){closed=true;return Status.REFUSED;}
        sampling=true;
        try{
            if(!live()||expectedTick<0||level.getGameTime()!=expectedTick){closed=true;return Status.REFUSED;}
            var first=read();
            if(first==null||!live()||level.getGameTime()!=expectedTick){closed=true;return Status.REFUSED;}
            var second=read();
            if(!same(first,second)||!live()||level.getGameTime()!=expectedTick){closed=true;return Status.REFUSED;}
            return Status.EXACT_NATIVE_MOUNT_OBSERVED;
        }catch(RuntimeException|LinkageError refused){closed=true;return Status.REFUSED;}
        finally{sampling=false;}
    }
    @Override public void close(){if(Thread.currentThread()==lane)closed=true;}
}
