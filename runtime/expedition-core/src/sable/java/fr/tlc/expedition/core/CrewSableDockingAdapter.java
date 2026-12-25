package fr.tlc.expedition.core;

import dev.ryanhcode.sable.api.physics.constraint.FixedConstraintHandle;
import dev.ryanhcode.sable.api.sublevel.ServerSubLevelContainer;
import dev.ryanhcode.sable.api.sublevel.SubLevelContainer;
import dev.ryanhcode.sable.sublevel.ServerSubLevel;
import dev.ryanhcode.sable.physics.impl.rapier.constraint.fixed.RapierFixedConstraintHandle;
import dev.ryanhcode.sable.sublevel.plot.LevelPlot;
import dev.ryanhcode.sable.sublevel.plot.PlotChunkHolder;
import dev.simulated_team.simulated.content.blocks.docking_connector.DockingConnectorBlockEntity;
import java.lang.reflect.Field;
import java.lang.reflect.Modifier;
import java.util.Objects;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ChunkHolder;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.chunk.LevelChunk;

/** Inactive private native observation of an exact known mobile/static pair.
 * This is neither a dock safety witness nor any crew/boarding/movement gate.
 * No event, registration, client input, discovery, loading or world mutation. */
final class CrewSableDockingAdapter implements AutoCloseable {
    private static final boolean ACTIVATION=false;
    private static final ResourceLocation CONNECTOR=ResourceLocation.fromNamespaceAndPath("simulated","docking_connector");
    private static final int MAX_PLOT_LOADED_CHUNKS=128;
    enum Status { DISABLED, UNKNOWN, REFUSED, NATIVE_FIXED_HANDLE_OBSERVED }
    private final ServerLevel level;
    private final MinecraftServer server;
    private final Thread lane;
    private final UUID session,vehicle;
    private final ServerSubLevel body;
    private final ServerSubLevelContainer container;
    private final LevelPlot plot;
    private final DockingConnectorBlockEntity moving,fixed;
    private final BlockPos movingPos,fixedPos;
    private boolean closed, sampling;
    // Sticky observed loaded identities. Never rebound after a missing or
    // replaced holder/chunk/connector, even if a later read restores values.
    private Loaded movingAnchor,fixedAnchor;

    /** The future trusted owner independently identifies the actual reviewed
     * current body and two installed connectors, not by player-supplied IDs.
     * It must close on this lane before replacement/unload, even if not observed. */
    CrewSableDockingAdapter(ServerLevel level,UUID session,ServerSubLevel body,
            DockingConnectorBlockEntity moving,DockingConnectorBlockEntity fixed){
        this.level=Objects.requireNonNull(level);this.server=level.getServer();
        this.lane=Thread.currentThread();this.session=Objects.requireNonNull(session);
        this.body=Objects.requireNonNull(body);this.moving=Objects.requireNonNull(moving);
        this.fixed=Objects.requireNonNull(fixed);
        if(!server.isSameThread()||!server.isDedicatedServer()||!server.usesAuthentication()
            ||!server.enforceSecureProfile()||server.getLevel(level.dimension())!=level||moving==fixed)
            throw new IllegalArgumentException("docking scope");
        this.vehicle=Objects.requireNonNull(body.getUniqueId());
        this.container=Objects.requireNonNull(SubLevelContainer.getContainer(level));
        this.plot=Objects.requireNonNull(body.getPlot());
        this.movingPos=moving.getBlockPos().immutable();this.fixedPos=fixed.getBlockPos().immutable();
        if(session.equals(vehicle)||session.equals(new UUID(0,0))||vehicle.equals(new UUID(0,0))||movingPos.equals(fixedPos)
            ||moving.getLevel()!=level||fixed.getLevel()!=level||!globalLive())
            throw new IllegalArgumentException("docking identity");
    }
    private boolean globalLive(){
        if(Thread.currentThread()!=lane||closed)return false;
        try{
            if(!server.isSameThread()||!server.isDedicatedServer()||!server.usesAuthentication()
                ||!server.enforceSecureProfile()||server.getLevel(level.dimension())!=level
                ||SubLevelContainer.getContainer(level)!=container||container.getLevel()!=level
                ||body.getLevel()!=level||body.isRemoved()||!vehicle.equals(body.getUniqueId())
                ||container.getSubLevel(vehicle)!=body||body.getPlot()!=plot||plot.getSubLevel()!=body
                ||moving.isRemoved()||fixed.isRemoved()||moving.getLevel()!=level||fixed.getLevel()!=level
                ||!movingPos.equals(moving.getBlockPos())||!fixedPos.equals(fixed.getBlockPos())
                ||!container.inBounds(movingPos)||container.inBounds(fixedPos)){
                closed=true;return false;
            }
            return true;
        }catch(RuntimeException|LinkageError refused){closed=true;return false;}
    }
    private record Loaded(ChunkHolder holder,LevelChunk chunk){
        @Override public String toString(){return "DockingLoaded[redacted]";}
    }
    private static boolean sameLoaded(Loaded a,Loaded b){
        return a!=null&&b!=null&&a.holder()==b.holder()&&a.chunk()==b.chunk();
    }
    private Loaded movingChunk(){
        var global=new ChunkPos(movingPos);
        if(!plot.contains(global)||container.getPlot(global)!=plot)return null;
        var local=plot.toLocal(global);
        PlotChunkHolder holder=plot.getChunkHolder(local);
        if(holder==null||plot.getLoadedChunks().size()>MAX_PLOT_LOADED_CHUNKS
            ||!plot.getLoadedChunks().contains(holder))return null;
        LevelChunk chunk=holder.getChunk();
        return chunk!=null&&holder.getTickingChunk()==chunk&&chunk.getLevel()==level&&chunk.getPos().equals(global)?new Loaded(holder,chunk):null;
    }
    private Loaded fixedChunk(){
        var global=new ChunkPos(fixedPos);
        if(container.inBounds(global))return null;
        // Direct visible-holder map lookup and already-ticking future getNow,
        // not getChunkNow (which also updates cache), getChunk or getBlockEntity.
        var holder=level.getChunkSource().chunkMap.getVisibleChunkIfPresent(global.toLong());
        if(holder==null||holder instanceof PlotChunkHolder)return null;
        LevelChunk chunk=holder.getTickingChunk();
        return chunk!=null&&chunk.getLevel()==level&&chunk.getPos().equals(global)?new Loaded(holder,chunk):null;
    }
    private BlockState exactConnector(LevelChunk chunk,BlockPos pos,DockingConnectorBlockEntity expected){
        if(chunk==null||expected.getClass()!=DockingConnectorBlockEntity.class
            ||chunk.getBlockEntities().get(pos)!=expected||expected.isRemoved()){
            closed=true;return null;
        }
        var state=chunk.getBlockState(pos);
        var block=state.getBlock();
        if(state!=expected.getBlockState()||!state.hasProperty(BlockStateProperties.POWERED)
            ||!CONNECTOR.equals(BuiltInRegistries.BLOCK.getKey(block))
            ||BuiltInRegistries.BLOCK.getOptional(CONNECTOR).orElse(null)!=block){
            closed=true;return null;
        }
        // Ordinary loss of power/lock/validity is not identity loss.
        return state;
    }
    /** Only the two exact historical provider fields, never any write or
     * general reflective fallback. The future host must independently pin
     * provider bytes/loader; no other ABI can authorize this read. */
    private static Field readField(String name,Class<?> type)throws ReflectiveOperationException{
        Field f=DockingConnectorBlockEntity.class.getDeclaredField(name);
        if(f.getDeclaringClass()!=DockingConnectorBlockEntity.class||f.getType()!=type||Modifier.isStatic(f.getModifiers())
            ||!f.trySetAccessible())throw new IllegalAccessException("docking witness unavailable");
        return f;
    }
    private record Sample(LevelChunk movingChunk,LevelChunk fixedChunk,BlockState movingState,
                          BlockState fixedState,FixedConstraintHandle handle){
        @Override public String toString(){return "DockingSample[redacted]";}
    }
    private Sample read(Field handleField,Field virtualField)throws IllegalAccessException{
        var a=movingChunk();var b=fixedChunk();
        if(a==null||b==null||a.holder()==b.holder()||a.chunk()==b.chunk()
            ||(movingAnchor!=null&&!sameLoaded(movingAnchor,a))||(fixedAnchor!=null&&!sameLoaded(fixedAnchor,b))){
            closed=true;return null;
        }
        var aState=exactConnector(a.chunk(),movingPos,moving);var bState=exactConnector(b.chunk(),fixedPos,fixed);
        if(aState==null||bState==null||moving.getLatestSubLevel()!=body||fixed.getLatestSubLevel()!=null){
            closed=true;return null;
        }
        if(movingAnchor==null)movingAnchor=a;
        if(fixedAnchor==null)fixedAnchor=b;
        if(!aState.getValue(BlockStateProperties.POWERED)||!bState.getValue(BlockStateProperties.POWERED)
            ||!moving.isLocked()||!fixed.isLocked()||!moving.isExtended()||!fixed.isExtended()
            ||!moving.isFeetExtended()||!fixed.isFeetExtended()
            ||!fixedPos.equals(moving.otherConnectorPosition)||!movingPos.equals(fixed.otherConnectorPosition)
            ||moving.otherConnectorSubLevelId!=null||!vehicle.equals(fixed.otherConnectorSubLevelId)
            ||virtualField.getBoolean(moving))return null;
        var handle=(FixedConstraintHandle)handleField.get(moving);
        return handle!=null&&handle.getClass()==RapierFixedConstraintHandle.class&&handle.isValid()?new Sample(a.chunk(),b.chunk(),aState,bState,handle):null;
    }
    private static boolean same(Sample a,Sample b){
        return a!=null&&b!=null&&a.movingChunk()==b.movingChunk()&&a.fixedChunk()==b.fixedChunk()
            &&a.movingState()==b.movingState()&&a.fixedState()==b.fixedState()&&a.handle()==b.handle();
    }
    /** Refusal/absence does not mean unlocked, and positive means only that
     * this exact native handle and reciprocal fields were seen twice in one
     * server tick. Neither timestamps/pose nor the handle leave the adapter.
     * This primitive has no crew authority/fence parameter. The real owner
     * verifies the current session/incarnation/revision and actor independently
     * before any later use; no caller wired. */
    Status sample(){
        if(Thread.currentThread()!=lane||closed)return Status.REFUSED;
        if(!ACTIVATION)return Status.DISABLED;
        if(sampling||!globalLive())return Status.REFUSED;
        sampling=true;
        try{
            long tick=level.getGameTime();if(tick<0)return Status.REFUSED;
            Field handle=readField("constraintHandle",FixedConstraintHandle.class);
            Field virtual=readField("virtualLock",boolean.class);
            var first=read(handle,virtual);
            if(!globalLive()||level.getGameTime()!=tick)return Status.REFUSED;
            var last=read(handle,virtual);
            if(!globalLive()||level.getGameTime()!=tick)return Status.REFUSED;
            return same(first,last)?Status.NATIVE_FIXED_HANDLE_OBSERVED:Status.UNKNOWN;
        }catch(ReflectiveOperationException|RuntimeException|LinkageError refused){
            closed=true;return Status.REFUSED;
        }finally{sampling=false;}
    }
    @Override public void close(){if(Thread.currentThread()==lane)closed=true;}
}
