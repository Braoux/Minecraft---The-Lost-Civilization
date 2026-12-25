package fr.tlc.expedition.core;

import dev.ryanhcode.sable.api.sublevel.ServerSubLevelContainer;
import dev.ryanhcode.sable.api.sublevel.SubLevelContainer;
import dev.ryanhcode.sable.sublevel.ServerSubLevel;
import dev.ryanhcode.sable.sublevel.plot.LevelPlot;
import dev.ryanhcode.sable.sublevel.plot.PlotChunkHolder;
import java.lang.reflect.Field;
import java.lang.reflect.Modifier;
import java.util.IdentityHashMap;
import java.util.List;
import java.util.Objects;
import java.util.Optional;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.NonNullList;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.BarrelBlock;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BarrelBlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.LevelChunk;

/** Inactive read-only instrument for ONE exact owner-selected operations
 * barrel in a reviewed mobile body. No event, route, stock selection, load,
 * transfer, item identification, mass, balance, role or output dispatch. */
final class CrewSableCargoReadout implements AutoCloseable {
    private static final boolean ACTIVATION=false;
    private static final int CAPACITY=27,MAX_PLOT_LOADED_CHUNKS=128;
    enum Status { DISABLED, REFUSED, UNKNOWN, OBSERVED }
    record Occupancy(int occupied,int empty){
        Occupancy{if(occupied<0||occupied>CAPACITY||empty<0||empty>CAPACITY||occupied+empty!=CAPACITY)throw new IllegalArgumentException("cargo occupancy");}
        @Override public String toString(){return "CargoOccupancy[redacted]";}
    }
    record Reading(Status status,Optional<Occupancy> occupancy){
        Reading{
            Objects.requireNonNull(status);Objects.requireNonNull(occupancy);
            if((status==Status.OBSERVED)!=occupancy.isPresent())throw new IllegalArgumentException("cargo reading");
        }
        /** In-memory private text only. Future owner still independently
         * verifies the genuine current personal gesture, actor, connection,
         * exact accessible cargo and crew scope before any private dispatch. */
        List<String> privateLines(){
            if(status!=Status.OBSERVED)return List.of("Occupation du tonneau d'opérations indéterminée — aucune case confirmée.");
            var o=occupancy.orElseThrow();
            return List.of("Tonneau d'opérations — lecture ponctuelle des 27 cases.",
                "Cases occupées : "+o.occupied()+" ; cases vides selon le jeu : "+o.empty()+".",
                "Ni quantité d'objets, ni capacité de chargement restante, masse, équilibre, protection ou réserve déduits.",
                "Aucun objet, emplacement ou droit de transfert n'est réservé.");
        }
        @Override public String toString(){return "CargoReading[redacted]";}
    }
    private static Reading unavailable(Status status){return new Reading(status,Optional.empty());}

    private final ServerLevel level;
    private final MinecraftServer server;
    private final Thread lane;
    private final UUID session,vehicle;
    private final ServerSubLevel body;
    private final ServerSubLevelContainer container;
    private final LevelPlot plot;
    private final BarrelBlockEntity cargo;
    private final BlockPos position;
    private Loaded anchor;
    private boolean closed,sampling;

    /** No native access on the disabled path. The eventual trusted owner
     * first proves the actual newly selected operations cargo on this body,
     * distinct from protected historical, documentary and repair stock;
     * no inference from a position, empty state or this constructor. */
    static Optional<CrewSableCargoReadout> open(ServerLevel level,UUID session,
            ServerSubLevel body,BarrelBlockEntity cargo){
        if(!ACTIVATION)return Optional.empty();
        try{return Optional.of(new CrewSableCargoReadout(level,session,body,cargo));}
        catch(RuntimeException|LinkageError refused){return Optional.empty();}
    }
    private CrewSableCargoReadout(ServerLevel level,UUID session,ServerSubLevel body,BarrelBlockEntity cargo){
        if(!ACTIVATION)throw new IllegalStateException("cargo disabled");
        this.level=Objects.requireNonNull(level);this.server=level.getServer();
        this.lane=Thread.currentThread();this.session=Objects.requireNonNull(session);
        this.body=Objects.requireNonNull(body);this.cargo=Objects.requireNonNull(cargo);
        if(!server.isSameThread()||!server.isDedicatedServer()||!server.usesAuthentication()
            ||!server.enforceSecureProfile()||server.getLevel(level.dimension())!=level)
            throw new IllegalArgumentException("cargo scope");
        this.vehicle=Objects.requireNonNull(body.getUniqueId());
        this.container=Objects.requireNonNull(SubLevelContainer.getContainer(level));
        this.plot=Objects.requireNonNull(body.getPlot());
        this.position=cargo.getBlockPos().immutable();
        if(session.equals(vehicle)||session.equals(new UUID(0,0))||vehicle.equals(new UUID(0,0))||!globalLive())
            throw new IllegalArgumentException("cargo identity");
    }
    private boolean globalLive(){
        if(Thread.currentThread()!=lane||closed)return false;
        try{
            if(!server.isSameThread()||!server.isDedicatedServer()||!server.usesAuthentication()
                ||!server.enforceSecureProfile()||server.getLevel(level.dimension())!=level
                ||SubLevelContainer.getContainer(level)!=container||container.getLevel()!=level
                ||body.getLevel()!=level||body.isRemoved()||!vehicle.equals(body.getUniqueId())
                ||container.getSubLevel(vehicle)!=body||body.getPlot()!=plot||plot.getSubLevel()!=body
                ||cargo.getClass()!=BarrelBlockEntity.class||cargo.getType()!=BlockEntityType.BARREL||cargo.isRemoved()
                ||cargo.getLevel()!=level||!position.equals(cargo.getBlockPos())||level.isOutsideBuildHeight(position)||!container.inBounds(position)){
                closed=true;return false;
            }
            return true;
        }catch(RuntimeException|LinkageError refused){closed=true;return false;}
    }
    private record Loaded(PlotChunkHolder holder,LevelChunk chunk){
        @Override public String toString(){return "CargoLoaded[redacted]";}
    }
    private record Storage(NonNullList<?> slots,List<?> backing){
        @Override public String toString(){return "CargoStorage[redacted]";}
    }
    private record Sample(Loaded loaded,BlockState exact,Storage storage,int occupiedMask){
        @Override public String toString(){return "CargoSample[redacted]";}
    }
    private record Fields(Field items,Field backing,Class<?> exactBacking){}
    private static boolean sameLoaded(Loaded a,Loaded b){return a!=null&&b!=null&&a.holder()==b.holder()&&a.chunk()==b.chunk();}
    private Loaded loaded(){
        var global=new ChunkPos(position);
        if(!plot.contains(global)||container.getPlot(global)!=plot||plot.getLoadedChunks().size()>MAX_PLOT_LOADED_CHUNKS)return null;
        var holder=plot.getChunkHolder(plot.toLocal(global));
        if(holder==null||!plot.getLoadedChunks().contains(holder))return null;
        var chunk=holder.getChunk();
        return chunk!=null&&holder.getTickingChunk()==chunk&&chunk.getLevel()==level&&chunk.getPos().equals(global)?new Loaded(holder,chunk):null;
    }
    private BlockState exactState(Loaded current){
        if(current==null||(anchor!=null&&!sameLoaded(anchor,current))||current.chunk().getBlockEntities().get(position)!=cargo||cargo.isRemoved()){
            closed=true;return null;
        }
        var state=current.chunk().getBlockState(position);var block=state.getBlock();
        var id=ResourceLocation.fromNamespaceAndPath("minecraft","barrel");
        if(state!=cargo.getBlockState()||block!=Blocks.BARREL||!id.equals(BuiltInRegistries.BLOCK.getKey(block))
            ||BuiltInRegistries.BLOCK.getOptional(id).orElse(null)!=block||!state.hasProperty(BarrelBlock.OPEN)
            ||!state.hasProperty(BarrelBlock.FACING)||state.getValue(BarrelBlock.FACING)!=Direction.UP){closed=true;return null;}
        if(anchor==null)anchor=current;
        return state;
    }
    private boolean lootFree(){return cargo.getLootTable()==null&&cargo.getLootTableSeed()==0L;}
    /** Exact native fields and bootstrap Arrays.asList backing used by the
     * reviewed BarrelBlockEntity constructor/loadAdditional. No generic
     * getter fallback, no inventory/capability or reflective write. */
    private static Field exactField(Class<?> owner,String name,Class<?> type,boolean requireFinal)throws ReflectiveOperationException{
        Field f=owner.getDeclaredField(name);int mod=f.getModifiers();
        if(f.getDeclaringClass()!=owner||f.getType()!=type||!Modifier.isPrivate(mod)||Modifier.isStatic(mod)
            ||(Modifier.isFinal(mod)!=requireFinal)||!f.trySetAccessible())throw new IllegalAccessException("cargo fields unavailable");
        return f;
    }
    private static Fields fields()throws ReflectiveOperationException{
        return new Fields(exactField(BarrelBlockEntity.class,"items",NonNullList.class,false),
            exactField(NonNullList.class,"list",List.class,true),Class.forName("java.util.Arrays$ArrayList",false,null));
    }
    private Storage storage(Fields f)throws IllegalAccessException{
        // Never access contents if even the unexpanded loot metadata is not
        // confirmed absent. The native container getItem/isEmpty are excluded.
        if(!lootFree()||cargo.getContainerSize()!=CAPACITY)return null;
        Object raw=f.items().get(cargo);
        if(raw==null||raw.getClass()!=NonNullList.class)return null;
        var slots=(NonNullList<?>)raw;if(!lootFree())return null;
        Object list=f.backing().get(slots);
        if(list==null||list.getClass()!=f.exactBacking()||!(list instanceof List<?> backing)||!lootFree()
            ||backing.size()!=CAPACITY||slots.size()!=CAPACITY||!lootFree())return null;
        return new Storage(slots,backing);
    }
    private static boolean sameStorage(Storage a,Storage b){return a!=null&&b!=null&&a.slots()==b.slots()&&a.backing()==b.backing();}
    private Sample read(Fields f)throws IllegalAccessException{
        if(!globalLive())return null;
        var current=loaded();var state=exactState(current);
        if(state==null||state.getValue(BarrelBlock.OPEN)||!lootFree())return null;
        var storage=storage(f);if(storage==null)return null;
        // Internal refs only for a duplicate nonempty stack check. Native
        // ItemStack.isEmpty() is the sole inspection; no component, ID,
        // quantity, copy, equality-by-content or nested inventory read.
        var seen=new IdentityHashMap<ItemStack,Boolean>();int mask=0;
        for(int i=0;i<CAPACITY;i++){
            if(!globalLive()||!lootFree()||!sameStorage(storage,storage(f)))return null;
            Object value=storage.slots().get(i);
            if(!(value instanceof ItemStack stack)||stack.getClass()!=ItemStack.class||!lootFree())return null;
            if(!stack.isEmpty()){
                if(seen.put(stack,Boolean.TRUE)!=null)return null;
                mask|=1<<i;
            }
        }
        if(!globalLive())return null;
        var again=loaded();var last=exactState(again);
        if(last!=state||!sameLoaded(current,again)||!lootFree()||!sameStorage(storage,storage(f)))return null;
        return new Sample(current,state,storage,mask);
    }
    /** Same exact loaded references, storage aliases and occupancy pattern
     * at two checkpoints in the requested tick; no internal alias escapes
     * this method, no occupancy pattern or slot identity in the result. */
    Reading sample(long expectedTick){
        if(!ACTIVATION)return unavailable(Status.DISABLED);
        if(Thread.currentThread()!=lane||closed||sampling||!globalLive())return unavailable(Status.REFUSED);
        sampling=true;
        try{
            long tick=level.getGameTime();if(tick<0||tick!=expectedTick)return unavailable(Status.REFUSED);
            Fields f=fields();var first=read(f);
            if(!globalLive()||level.getGameTime()!=tick)return unavailable(Status.REFUSED);
            var last=read(f);
            if(!globalLive()||level.getGameTime()!=tick)return unavailable(Status.REFUSED);
            if(first==null||last==null||first.exact()!=last.exact()||!sameLoaded(first.loaded(),last.loaded())
                ||!sameStorage(first.storage(),last.storage())||first.occupiedMask()!=last.occupiedMask()||!lootFree())
                return unavailable(Status.UNKNOWN);
            int occupied=Integer.bitCount(last.occupiedMask());
            return new Reading(Status.OBSERVED,Optional.of(new Occupancy(occupied,CAPACITY-occupied)));
        }catch(ReflectiveOperationException|RuntimeException|LinkageError refused){closed=true;return unavailable(Status.REFUSED);}
        finally{sampling=false;}
    }
    @Override public void close(){if(Thread.currentThread()==lane)closed=true;}
}
