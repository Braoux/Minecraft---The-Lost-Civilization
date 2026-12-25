package fr.tlc.expedition.core;

import com.simibubi.create.content.kinetics.base.IRotate;
import com.simibubi.create.content.kinetics.base.KineticBlockEntity;
import dev.eriksonn.aeronautics.content.blocks.propeller.small.wooden.WoodenPropellerBlockEntity;
import dev.ryanhcode.sable.api.sublevel.ServerSubLevelContainer;
import dev.ryanhcode.sable.api.sublevel.SubLevelContainer;
import dev.ryanhcode.sable.sublevel.ServerSubLevel;
import dev.ryanhcode.sable.sublevel.plot.LevelPlot;
import dev.ryanhcode.sable.sublevel.plot.PlotChunkHolder;
import dev.simulated_team.simulated.content.blocks.portable_engine.PortableEngineBlockEntity;
import java.lang.reflect.Field;
import java.lang.reflect.Modifier;
import java.util.ArrayList;
import java.util.List;
import java.util.Objects;
import java.util.Optional;
import java.util.OptionalInt;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.chunk.LevelChunk;

/** Inactive read-only native machine instrument for the two exact selected
 * propulsion branches of a single reviewed Sable body. No event, route,
 * inventory, loading, control, motion or output dispatch. */
final class CrewSableEngineerReadout implements AutoCloseable {
    private static final boolean ACTIVATION=false;
    private static final int MAX_PLOT_LOADED_CHUNKS=128;
    private static final ResourceLocation ENGINE=ResourceLocation.fromNamespaceAndPath("simulated","white_portable_engine");
    private static final ResourceLocation PROPELLER=ResourceLocation.fromNamespaceAndPath("aeronautics","wooden_propeller");
    enum Status { DISABLED, REFUSED, UNKNOWN, OBSERVED }
    enum CacheStatus { DISABLED, NETWORK_NOT_OBSERVED, UNKNOWN, OBSERVED }

    /** Values reported by each exact KBE's native network cache, not a
     * measurement of physical power, a fresh stress computation, or a sum. */
    record NetworkValues(float stress,float capacity,boolean overStressed){
        @Override public String toString(){return "NetworkValues[redacted]";}
    }
    record NetworkCache(CacheStatus status,Optional<NetworkValues> values){
        NetworkCache{
            Objects.requireNonNull(status);Objects.requireNonNull(values);
            if((status==CacheStatus.OBSERVED)!=values.isPresent())throw new IllegalArgumentException("network cache");
        }
        private String text(){
            return switch(status){
                case DISABLED -> "contrainte Create désactivée";
                case NETWORK_NOT_OBSERVED -> "identifiant réseau non observé";
                case UNKNOWN -> "cache SU indéterminé";
                case OBSERVED -> Float.toString(values.orElseThrow().stress())+" / "+Float.toString(values.orElseThrow().capacity())+" SU (cache natif), surcharge signalée : "+yes(values.orElseThrow().overStressed());
            };
        }
        @Override public String toString(){return "NetworkCache[redacted]";}
    }
    record Branch(float engineRpm,float propellerRpm,boolean lit,OptionalInt currentBurnTicks,
                  boolean infiniteFuel,boolean superheated,NetworkCache engineCache,NetworkCache propellerCache){
        Branch{
            Objects.requireNonNull(currentBurnTicks);Objects.requireNonNull(engineCache);Objects.requireNonNull(propellerCache);
            if(infiniteFuel==currentBurnTicks.isPresent())throw new IllegalArgumentException("fuel state");
        }
        private List<String> lines(String label){
            return List.of(label+" — moteur : "+Float.toString(engineRpm)+" RPM Create ; hélice : "+Float.toString(propellerRpm)+" RPM Create",
                "LIT natif : "+yes(lit)+" ; "+(infiniteFuel?"combustible courant marqué non fini par le moteur":
                    "compteur de combustion courant : "+currentBurnTicks.orElseThrow()+" ticks")+" ; mode superchauffé natif : "+yes(superheated),
                "Cache moteur : "+engineCache.text(),"Cache hélice : "+propellerCache.text());
        }
        @Override public String toString(){return "Branch[redacted]";}
    }
    record Reading(Status status,boolean frozen,Optional<Branch> a,Optional<Branch> b){
        Reading{
            Objects.requireNonNull(status);Objects.requireNonNull(a);Objects.requireNonNull(b);
            if((status==Status.OBSERVED)!=a.isPresent()||a.isPresent()!=b.isPresent())throw new IllegalArgumentException("machine readout");
        }
        /** Only France-localized display content. A future host must enforce
         * a genuine current individual gesture, actor/listener and owner fence
         * independently before private delivery; no direct dispatch here. */
        List<String> privateLines(){
            if(status!=Status.OBSERVED)return List.of("Relevé machines indisponible — aucune valeur confirmée.");
            var lines=new ArrayList<String>(12);
            lines.add("Relevé ponctuel des deux machines (RPM signés du réseau Create).");
            if(frozen)lines.add("Gel des ticks signalé : le RPM effectif natif peut être nul.");
            lines.addAll(a.orElseThrow().lines("Branche A"));lines.addAll(b.orElseThrow().lines("Branche B"));
            lines.add("Le compteur courant n'est ni une réserve totale ni une autonomie. Les caches SU ne s'additionnent pas.");
            lines.add("Aucun état de vol, panne, protection ou permission de départ n'est déduit.");
            return List.copyOf(lines);
        }
        @Override public String toString(){return "EngineerReading[redacted]";}
    }
    private static String yes(boolean value){return value?"oui":"non";}
    private static Reading unavailable(Status status){return new Reading(status,false,Optional.empty(),Optional.empty());}

    private final ServerLevel level;
    private final MinecraftServer server;
    private final Thread lane;
    private final UUID session,vehicle;
    private final ServerSubLevel body;
    private final ServerSubLevelContainer container;
    private final LevelPlot plot;
    private final List<Slot> slots;
    private final Loaded[] anchors=new Loaded[4];
    private boolean closed,sampling;

    private record Slot(KineticBlockEntity entity,BlockPos pos,ResourceLocation id,Class<?> type){
        @Override public String toString(){return "MachineSlot[redacted]";}
    }
    private record Loaded(PlotChunkHolder holder,LevelChunk chunk){
        @Override public String toString(){return "MachineLoaded[redacted]";}
    }
    private record MachineSample(Loaded loaded,BlockState state,float rpm,Long network,
            NetworkCache cache,boolean lit,int burn,boolean infinite,boolean superheated){
        @Override public String toString(){return "MachineSample[redacted]";}
    }
    private record Sample(boolean frozen,boolean stressEnabled,List<MachineSample> machines){
        @Override public String toString(){return "MachineSampleSet[redacted]";}
    }
    private record StressFields(Field stress,Field capacity){}

    /** A future trusted host identifies real installed branch relationships
     * and actual reviewed body/fixture first. A/B names only identify this
     * ordered selection: no direction, connectivity, or mechanic role is
     * inferred. Constructor inputs are never player-supplied. */
    CrewSableEngineerReadout(ServerLevel level,UUID session,ServerSubLevel body,
            PortableEngineBlockEntity engineA,WoodenPropellerBlockEntity propellerA,
            PortableEngineBlockEntity engineB,WoodenPropellerBlockEntity propellerB){
        this.level=Objects.requireNonNull(level);this.server=level.getServer();
        this.lane=Thread.currentThread();this.session=Objects.requireNonNull(session);
        this.body=Objects.requireNonNull(body);
        if(!server.isSameThread()||!server.isDedicatedServer()||!server.usesAuthentication()
            ||!server.enforceSecureProfile()||server.getLevel(level.dimension())!=level)
            throw new IllegalArgumentException("machine scope");
        this.vehicle=Objects.requireNonNull(body.getUniqueId());
        this.container=Objects.requireNonNull(SubLevelContainer.getContainer(level));
        this.plot=Objects.requireNonNull(body.getPlot());
        this.slots=List.of(slot(engineA,ENGINE,PortableEngineBlockEntity.class),slot(propellerA,PROPELLER,WoodenPropellerBlockEntity.class),
            slot(engineB,ENGINE,PortableEngineBlockEntity.class),slot(propellerB,PROPELLER,WoodenPropellerBlockEntity.class));
        if(session.equals(vehicle)||session.equals(new UUID(0,0))||vehicle.equals(new UUID(0,0))||!globalLive())
            throw new IllegalArgumentException("machine identity");
        for(int i=0;i<slots.size();i++)for(int j=0;j<i;j++)
            if(slots.get(i).entity()==slots.get(j).entity()||slots.get(i).pos().equals(slots.get(j).pos()))
                throw new IllegalArgumentException("machine selection");
    }
    private static Slot slot(KineticBlockEntity entity,ResourceLocation id,Class<?> type){
        Objects.requireNonNull(entity);
        if(entity.getClass()!=type)throw new IllegalArgumentException("machine type");
        return new Slot(entity,entity.getBlockPos().immutable(),id,type);
    }
    private boolean globalLive(){
        if(Thread.currentThread()!=lane||closed)return false;
        try{
            if(!server.isSameThread()||!server.isDedicatedServer()||!server.usesAuthentication()
                ||!server.enforceSecureProfile()||server.getLevel(level.dimension())!=level
                ||SubLevelContainer.getContainer(level)!=container||container.getLevel()!=level
                ||body.getLevel()!=level||body.isRemoved()||!vehicle.equals(body.getUniqueId())
                ||container.getSubLevel(vehicle)!=body||body.getPlot()!=plot||plot.getSubLevel()!=body){closed=true;return false;}
            for(var slot:slots){var be=slot.entity();
                if(be.getClass()!=slot.type()||be.isRemoved()||be.getLevel()!=level||!slot.pos().equals(be.getBlockPos())
                    ||!container.inBounds(slot.pos())){closed=true;return false;}
            }
            return true;
        }catch(RuntimeException|LinkageError refused){closed=true;return false;}
    }
    private Loaded loaded(Slot slot){
        var global=new ChunkPos(slot.pos());
        if(!plot.contains(global)||container.getPlot(global)!=plot)return null;
        if(plot.getLoadedChunks().size()>MAX_PLOT_LOADED_CHUNKS)return null;
        var holder=plot.getChunkHolder(plot.toLocal(global));
        if(holder==null||!plot.getLoadedChunks().contains(holder))return null;
        var chunk=holder.getChunk();
        return chunk!=null&&holder.getTickingChunk()==chunk&&chunk.getLevel()==level&&chunk.getPos().equals(global)?new Loaded(holder,chunk):null;
    }
    private static boolean sameLoaded(Loaded a,Loaded b){return a!=null&&b!=null&&a.holder()==b.holder()&&a.chunk()==b.chunk();}
    private BlockState exactState(int index,Loaded current){
        var slot=slots.get(index);var be=slot.entity();
        if(current==null||(anchors[index]!=null&&!sameLoaded(anchors[index],current))||current.chunk().getBlockEntities().get(slot.pos())!=be
            ||be.isRemoved()){closed=true;return null;}
        var state=current.chunk().getBlockState(slot.pos());var block=state.getBlock();
        if(state!=be.getBlockState()||!slot.id().equals(BuiltInRegistries.BLOCK.getKey(block))
            ||BuiltInRegistries.BLOCK.getOptional(slot.id()).orElse(null)!=block){closed=true;return null;}
        if(index%2==0&&!state.hasProperty(BlockStateProperties.LIT)){closed=true;return null;}
        if(anchors[index]==null)anchors[index]=current;
        return state;
    }
    /** These two fields are the exact historical native readback fields.
     * No calculated getter (which may mutate native cached values), network
     * acquisition, stress recomputation, or generic reflection fallback. */
    private static Field cacheField(String name)throws ReflectiveOperationException{
        Field f=KineticBlockEntity.class.getDeclaredField(name);
        if(f.getDeclaringClass()!=KineticBlockEntity.class||f.getType()!=float.class||Modifier.isStatic(f.getModifiers())
            ||!f.trySetAccessible())throw new IllegalAccessException("machine cache unavailable");
        return f;
    }
    private static NetworkCache readCache(KineticBlockEntity be,Long network,boolean enabled,StressFields fields)throws IllegalAccessException{
        if(!enabled)return new NetworkCache(CacheStatus.DISABLED,Optional.empty());
        if(network==null)return new NetworkCache(CacheStatus.NETWORK_NOT_OBSERVED,Optional.empty());
        if(fields==null)return new NetworkCache(CacheStatus.UNKNOWN,Optional.empty());
        float stress=fields.stress().getFloat(be),capacity=fields.capacity().getFloat(be);
        boolean over=be.isOverStressed();
        if(!Float.isFinite(stress)||!Float.isFinite(capacity)||stress<0||capacity<0||over!=(capacity<stress))
            return new NetworkCache(CacheStatus.UNKNOWN,Optional.empty());
        return new NetworkCache(CacheStatus.OBSERVED,Optional.of(new NetworkValues(stress,capacity,over)));
    }
    private Sample read(StressFields fields)throws IllegalAccessException{
        boolean frozen=level.tickRateManager().isFrozen();
        boolean enabled=IRotate.StressImpact.isEnabled();
        var machines=new ArrayList<MachineSample>(4);
        for(int i=0;i<slots.size();i++){
            if(!globalLive())return null;
            var slot=slots.get(i);var be=slot.entity();var chunk=loaded(slot);var state=exactState(i,chunk);
            if(state==null)return null;
            float rpm=be.getSpeed();Long network=be.network;
            if(!Float.isFinite(rpm)||be.hasNetwork()!=(network!=null))return null;
            var cache=readCache(be,network,enabled,fields);
            boolean lit=false,infinite=false,superheated=false;int burn=0;
            if(i%2==0){var engine=(PortableEngineBlockEntity)be;
                lit=state.getValue(BlockStateProperties.LIT);burn=engine.getCurrentBurnTime();
                infinite=engine.isCurrentFuelInfinite();superheated=engine.isSuperHeated();
                if(burn<0)return null;
            }
            machines.add(new MachineSample(chunk,state,rpm,network,cache,lit,burn,infinite,superheated));
        }
        return new Sample(frozen,enabled,List.copyOf(machines));
    }
    private static boolean same(Sample a,Sample b){
        if(a==null||b==null||a.frozen()!=b.frozen()||a.stressEnabled()!=b.stressEnabled())return false;
        for(int i=0;i<4;i++){var x=a.machines().get(i);var y=b.machines().get(i);
            if(!sameLoaded(x.loaded(),y.loaded())||x.state()!=y.state()||Float.compare(x.rpm(),y.rpm())!=0
                ||!Objects.equals(x.network(),y.network())||!x.cache().equals(y.cache())||x.lit()!=y.lit()
                ||x.burn()!=y.burn()||x.infinite()!=y.infinite()||x.superheated()!=y.superheated())return false;
        }
        return true;
    }
    private static Branch branch(Sample s,int i){var e=s.machines().get(i);var p=s.machines().get(i+1);
        return new Branch(e.rpm(),p.rpm(),e.lit(),e.infinite()?OptionalInt.empty():OptionalInt.of(e.burn()),e.infinite(),e.superheated(),e.cache(),p.cache());}

    /** Same exact loaded references, states, native quantities and current
     * tick at two owner-lane checkpoints. No authority or continuity proof. */
    Reading sample(long expectedTick){
        if(Thread.currentThread()!=lane||closed)return unavailable(Status.REFUSED);
        if(!ACTIVATION)return unavailable(Status.DISABLED);
        if(sampling||!globalLive())return unavailable(Status.REFUSED);
        sampling=true;
        try{
            long tick=level.getGameTime();if(tick<0||tick!=expectedTick)return unavailable(Status.REFUSED);
            StressFields fields=null;
            try{fields=new StressFields(cacheField("stress"),cacheField("capacity"));}
            catch(ReflectiveOperationException inaccessible){/* only cache unavailable */}
            var first=read(fields);
            if(!globalLive()||level.getGameTime()!=tick)return unavailable(Status.REFUSED);
            var last=read(fields);
            if(!globalLive()||level.getGameTime()!=tick)return unavailable(Status.REFUSED);
            return same(first,last)?new Reading(Status.OBSERVED,last.frozen(),Optional.of(branch(last,0)),Optional.of(branch(last,2))):unavailable(Status.UNKNOWN);
        }catch(ReflectiveOperationException|RuntimeException|LinkageError refused){closed=true;return unavailable(Status.REFUSED);}
        finally{sampling=false;}
    }
    @Override public void close(){if(Thread.currentThread()==lane)closed=true;}
}
