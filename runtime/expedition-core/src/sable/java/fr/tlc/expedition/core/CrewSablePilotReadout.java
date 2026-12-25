package fr.tlc.expedition.core;

import com.simibubi.create.content.kinetics.transmission.ClutchBlock;
import dev.ryanhcode.sable.api.sublevel.ServerSubLevelContainer;
import dev.ryanhcode.sable.api.sublevel.SubLevelContainer;
import dev.ryanhcode.sable.sublevel.ServerSubLevel;
import dev.ryanhcode.sable.sublevel.plot.LevelPlot;
import dev.ryanhcode.sable.sublevel.plot.PlotChunkHolder;
import java.util.ArrayList;
import java.util.List;
import java.util.Objects;
import java.util.Optional;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LeverBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.AttachFace;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.chunk.LevelChunk;

/** Inactive exact two-pair control block-state observation. No input,
 * command, route, signal injection, vehicle interaction or safety authority. */
final class CrewSablePilotReadout implements AutoCloseable {
    private static final boolean ACTIVATION=false;
    private static final int MAX_PLOT_LOADED_CHUNKS=128;
    enum Status { DISABLED, REFUSED, UNKNOWN, OBSERVED }
    record Pair(boolean leverPowered,boolean clutchPowered){
        @Override public String toString(){return "PilotPair[redacted]";}
        String line(String label){return label+" — POWERED levier : "+word(leverPowered)+" ; POWERED embrayage : "+word(clutchPowered)+".";}
    }
    record Reading(Status status,Optional<Pair> a,Optional<Pair> b){
        Reading{
            Objects.requireNonNull(status);Objects.requireNonNull(a);Objects.requireNonNull(b);
            if((status==Status.OBSERVED)!=a.isPresent()||a.isPresent()!=b.isPresent())throw new IllegalArgumentException("pilot reading");
        }
        /** Proposed private text only. No output dispatch. The real host
         * independently verifies the current actor, listener, crew fence,
         * genuine chosen gesture and actual authorized installed pairs. */
        List<String> privateLines(){
            if(status!=Status.OBSERVED)return List.of("États des deux commandes indéterminés — aucune valeur confirmée.");
            return List.of("Relevé ponctuel des états de blocs des deux paires sélectionnées.",
                a.orElseThrow().line("Paire A"),b.orElseThrow().line("Paire B"),
                "Ces états ne prouvent ni signal transmis, liaison, traction, virage, frein, arrêt, fonctionnement ou sécurité.");
        }
        @Override public String toString(){return "PilotReading[redacted]";}
    }
    private static String word(boolean powered){return powered?"actif":"inactif";}
    private static Reading unavailable(Status status){return new Reading(status,Optional.empty(),Optional.empty());}
    private final ServerLevel level;
    private final MinecraftServer server;
    private final Thread lane;
    private final UUID session,vehicle;
    private final ServerSubLevel body;
    private final ServerSubLevelContainer container;
    private final LevelPlot plot;
    private final List<BlockPos> positions;
    private final Loaded[] anchors=new Loaded[4];
    private boolean closed,sampling;

    /** The trusted future vehicle owner identifies the installed cabin lever
     * and matching clutch of each intended pair first. These positions are
     * never player arguments; no proof of topology or direction is inferred.
     * The disabled path resolves no native handles/property/registry. */
    static Optional<CrewSablePilotReadout> open(ServerLevel level,UUID session,ServerSubLevel body,
            BlockPos leverA,BlockPos clutchA,BlockPos leverB,BlockPos clutchB){
        if(!ACTIVATION)return Optional.empty();
        try{return Optional.of(new CrewSablePilotReadout(level,session,body,leverA,clutchA,leverB,clutchB));}
        catch(RuntimeException|LinkageError refused){return Optional.empty();}
    }
    private CrewSablePilotReadout(ServerLevel level,UUID session,ServerSubLevel body,
            BlockPos leverA,BlockPos clutchA,BlockPos leverB,BlockPos clutchB){
        if(!ACTIVATION)throw new IllegalStateException("pilot disabled");
        this.level=Objects.requireNonNull(level);this.server=level.getServer();
        this.lane=Thread.currentThread();this.session=Objects.requireNonNull(session);
        this.body=Objects.requireNonNull(body);
        if(!server.isSameThread()||!server.isDedicatedServer()||!server.usesAuthentication()
            ||!server.enforceSecureProfile()||server.getLevel(level.dimension())!=level)
            throw new IllegalArgumentException("pilot scope");
        this.vehicle=Objects.requireNonNull(body.getUniqueId());
        this.container=Objects.requireNonNull(SubLevelContainer.getContainer(level));
        this.plot=Objects.requireNonNull(body.getPlot());
        this.positions=List.of(Objects.requireNonNull(leverA).immutable(),Objects.requireNonNull(clutchA).immutable(),
            Objects.requireNonNull(leverB).immutable(),Objects.requireNonNull(clutchB).immutable());
        for(int i=0;i<positions.size();i++)for(int j=0;j<i;j++)if(positions.get(i).equals(positions.get(j)))
            throw new IllegalArgumentException("pilot selection");
        if(session.equals(vehicle)||session.equals(new UUID(0,0))||vehicle.equals(new UUID(0,0))||!globalLive())
            throw new IllegalArgumentException("pilot identity");
    }
    private boolean globalLive(){
        if(Thread.currentThread()!=lane||closed)return false;
        try{
            if(!server.isSameThread()||!server.isDedicatedServer()||!server.usesAuthentication()
                ||!server.enforceSecureProfile()||server.getLevel(level.dimension())!=level
                ||SubLevelContainer.getContainer(level)!=container||container.getLevel()!=level
                ||body.getLevel()!=level||body.isRemoved()||!vehicle.equals(body.getUniqueId())
                ||container.getSubLevel(vehicle)!=body||body.getPlot()!=plot||plot.getSubLevel()!=body){closed=true;return false;}
            for(var p:positions)if(level.isOutsideBuildHeight(p)||!container.inBounds(p)){closed=true;return false;}
            return true;
        }catch(RuntimeException|LinkageError refused){closed=true;return false;}
    }
    private record Loaded(PlotChunkHolder holder,LevelChunk chunk){
        @Override public String toString(){return "PilotLoaded[redacted]";}
    }
    private record Point(Loaded loaded,BlockState exact,boolean powered){
        @Override public String toString(){return "PilotPoint[redacted]";}
    }
    private static boolean sameLoaded(Loaded a,Loaded b){return a!=null&&b!=null&&a.holder()==b.holder()&&a.chunk()==b.chunk();}
    private Loaded loaded(BlockPos p){
        var global=new ChunkPos(p);
        if(!plot.contains(global)||container.getPlot(global)!=plot||plot.getLoadedChunks().size()>MAX_PLOT_LOADED_CHUNKS)return null;
        var holder=plot.getChunkHolder(plot.toLocal(global));
        if(holder==null||!plot.getLoadedChunks().contains(holder))return null;
        var chunk=holder.getChunk();
        return chunk!=null&&holder.getTickingChunk()==chunk&&chunk.getLevel()==level&&chunk.getPos().equals(global)?new Loaded(holder,chunk):null;
    }
    private Point point(int i){
        var pos=positions.get(i);var current=loaded(pos);
        if(current==null||(anchors[i]!=null&&!sameLoaded(anchors[i],current))){closed=true;return null;}
        // Read exactly one already loaded block state, no BE, capability,
        // signal query, neighbour traversal, physics or World getBlockState.
        var state=current.chunk().getBlockState(pos);var block=state.getBlock();boolean lever=i%2==0;
        var id=lever?ResourceLocation.fromNamespaceAndPath("minecraft","lever"):ResourceLocation.fromNamespaceAndPath("create","clutch");
        if(!id.equals(BuiltInRegistries.BLOCK.getKey(block))||BuiltInRegistries.BLOCK.getOptional(id).orElse(null)!=block
            ||!state.hasProperty(BlockStateProperties.POWERED)) {closed=true;return null;}
        if(lever){
            if(block!=Blocks.LEVER||block.getClass()!=LeverBlock.class||LeverBlock.POWERED!=BlockStateProperties.POWERED
                ||!state.hasProperty(LeverBlock.FACE)||!state.hasProperty(LeverBlock.FACING)
                ||state.getValue(LeverBlock.FACE)!=AttachFace.WALL||state.getValue(LeverBlock.FACING)!=Direction.SOUTH){closed=true;return null;}
        }else if(block.getClass()!=ClutchBlock.class||ClutchBlock.POWERED!=BlockStateProperties.POWERED
            ||ClutchBlock.AXIS!=BlockStateProperties.AXIS||!state.hasProperty(BlockStateProperties.AXIS)||state.getValue(BlockStateProperties.AXIS)!=Direction.Axis.Z){closed=true;return null;}
        if(anchors[i]==null)anchors[i]=current;
        return new Point(current,state,state.getValue(BlockStateProperties.POWERED));
    }
    private List<Point> read(){
        var out=new ArrayList<Point>(4);
        for(int i=0;i<4;i++){if(!globalLive())return null;var p=point(i);if(p==null)return null;out.add(p);}
        return List.copyOf(out);
    }
    private static boolean same(List<Point>a,List<Point>b){
        if(a==null||b==null||a.size()!=4||b.size()!=4)return false;
        for(int i=0;i<4;i++){var x=a.get(i);var y=b.get(i);
            if(!sameLoaded(x.loaded(),y.loaded())||x.exact()!=y.exact()||x.powered()!=y.powered())return false;}
        return true;
    }
    /** Same exact loaded references and four states at two checkpoints in
     * the requested tick. No claim that a block-only selection establishes
     * identity across same-state replacement or continuous authority. */
    Reading sample(long expectedTick){
        if(!ACTIVATION)return unavailable(Status.DISABLED);
        if(Thread.currentThread()!=lane||closed||sampling||!globalLive())return unavailable(Status.REFUSED);
        sampling=true;
        try{
            long tick=level.getGameTime();if(tick<0||tick!=expectedTick)return unavailable(Status.REFUSED);
            var first=read();if(!globalLive()||level.getGameTime()!=tick)return unavailable(Status.REFUSED);
            if(first==null)return unavailable(Status.UNKNOWN);
            var last=read();if(!globalLive()||level.getGameTime()!=tick)return unavailable(Status.REFUSED);
            return same(first,last)?new Reading(Status.OBSERVED,Optional.of(new Pair(last.get(0).powered(),last.get(1).powered())),
                Optional.of(new Pair(last.get(2).powered(),last.get(3).powered()))):unavailable(Status.UNKNOWN);
        }catch(RuntimeException|LinkageError refused){closed=true;return unavailable(Status.REFUSED);}
        finally{sampling=false;}
    }
    @Override public void close(){if(Thread.currentThread()==lane)closed=true;}
}
