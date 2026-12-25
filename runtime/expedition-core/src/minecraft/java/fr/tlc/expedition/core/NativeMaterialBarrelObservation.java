package fr.tlc.expedition.core;

import java.util.ArrayList;
import java.util.Collections;
import java.util.IdentityHashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Objects;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ChunkHolder;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BarrelBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.LevelChunk;

/** Inactive private observation only; no component digest, outside witness,
 * operation authority, ledger/receipt, mutation, event, registration or discovery. */
final class NativeMaterialBarrelObservation implements AutoCloseable {
    private static final boolean ACTIVATION=false;
    private static final int SLOTS=27, MAX_SAMPLES=128;
    private static final UUID ZERO=new UUID(0,0);
    private final ServerLevel level;
    private final MinecraftServer server;
    private final Thread lane;
    private final MaterialTransportObservation.Scope scope;
    private final UUID sourceId,destinationId;
    private final int sourceSelected,destinationSelected;
    private final BarrelBlockEntity source,destination;
    private final BlockPos sourcePos,destinationPos;
    private Loaded sourceAnchor,destinationAnchor;
    private boolean closed,sampling;
    private long lastOrdinal=-1,lastTick=-1;
    private final Set<UUID> witnesses=new HashSet<>();
    // Deliberately narrow native item identity; no synthetic component digest.
    enum PlainMaterial { STONE, COBBLESTONE, STONE_BRICKS, POLISHED_ANDESITE }
    record Cell(int index,PlainMaterial material,int count){
        Cell { if(index<0||index>=SLOTS||count<0||count>64||(count==0)!=(material==null))throw new IllegalArgumentException("slot"); }
        @Override public String toString(){return "MaterialCell[redacted]";}
    }
    record Barrel(UUID ownerId,int selected,List<Cell> slots){
        Barrel { slots=List.copyOf(slots);if(!validId(ownerId)||selected<0||selected>=SLOTS||slots.size()!=SLOTS)throw new IllegalArgumentException("barrel");
            for(int i=0;i<SLOTS;i++)if(slots.get(i).index()!=i)throw new IllegalArgumentException("slot order"); }
        @Override public String toString(){return "MaterialBarrel[redacted]";}
    }
    record Snapshot(MaterialTransportObservation.Scope scope,long tick,long ordinal,UUID witness,Barrel source,Barrel destination){
        @Override public String toString(){return "MaterialBarrelSnapshot[redacted]";}
    }
    private record Loaded(ChunkHolder holder,LevelChunk chunk){ }
    private record Read(Loaded loaded,BlockState state,Barrel barrel){ }
    private static boolean validId(UUID id){return id!=null&&!ZERO.equals(id);}
    /** Owner chooses independently attested world/site/attempt and dedicated
     * references. This constructor does not prove that authority or site scope. */
    NativeMaterialBarrelObservation(ServerLevel level,MaterialTransportObservation.Scope scope,
            UUID sourceId,BarrelBlockEntity source,int sourceSelected,
            UUID destinationId,BarrelBlockEntity destination,int destinationSelected){
        this.level=Objects.requireNonNull(level);server=level.getServer();lane=Thread.currentThread();
        this.scope=Objects.requireNonNull(scope);this.source=Objects.requireNonNull(source);this.destination=Objects.requireNonNull(destination);
        this.sourceId=sourceId;this.destinationId=destinationId;this.sourceSelected=sourceSelected;this.destinationSelected=destinationSelected;
        sourcePos=source.getBlockPos().immutable();destinationPos=destination.getBlockPos().immutable();
        if(!validId(sourceId)||!validId(destinationId)||sourceId.equals(destinationId)||source==destination||sourcePos.equals(destinationPos)
                ||sourceSelected<0||sourceSelected>=SLOTS||destinationSelected<0||destinationSelected>=SLOTS||!live())throw new IllegalArgumentException("scope");
    }
    private boolean live(){
        if(Thread.currentThread()!=lane||closed)return false;
        try{
            if(!server.isSameThread()||!server.isDedicatedServer()||!server.usesAuthentication()||!server.enforceSecureProfile()
                ||server.getLevel(level.dimension())!=level||!scope.dimension().equals(level.dimension().location().toString())
                ||source.getLevel()!=level||destination.getLevel()!=level||source.isRemoved()||destination.isRemoved()
                ||!sourcePos.equals(source.getBlockPos())||!destinationPos.equals(destination.getBlockPos())){closed=true;return false;}
            return true;
        }catch(RuntimeException|LinkageError failure){closed=true;return false;}
    }
    private Loaded loaded(BlockPos pos){
        var p=new ChunkPos(pos);
        var holder=level.getChunkSource().chunkMap.getVisibleChunkIfPresent(p.toLong());
        if(holder==null)return null;
        // Unlike getChunkNow/getChunk this only reads an already ticking future.
        LevelChunk c=holder.getTickingChunk();
        return c!=null&&c.getLevel()==level&&c.getPos().equals(p)?new Loaded(holder,c):null;
    }
    private static boolean sameLoaded(Loaded a,Loaded b){return a!=null&&b!=null&&a.holder()==b.holder()&&a.chunk()==b.chunk();}
    private static boolean exactItem(Item i,String name){
        var key=ResourceLocation.fromNamespaceAndPath("minecraft",name);
        return key.equals(BuiltInRegistries.ITEM.getKey(i))&&BuiltInRegistries.ITEM.getOptional(key).orElse(null)==i;
    }
    private static PlainMaterial material(Item i){
        // Native item identities and exact Vanilla registration, not string equivalence.
        if(i==Items.STONE&&exactItem(i,"stone"))return PlainMaterial.STONE;
        if(i==Items.COBBLESTONE&&exactItem(i,"cobblestone"))return PlainMaterial.COBBLESTONE;
        if(i==Items.STONE_BRICKS&&exactItem(i,"stone_bricks"))return PlainMaterial.STONE_BRICKS;
        if(i==Items.POLISHED_ANDESITE&&exactItem(i,"polished_andesite"))return PlainMaterial.POLISHED_ANDESITE;
        return null;
    }
    private Read read(BarrelBlockEntity b,BlockPos pos,UUID id,int selected,boolean sourceSide,Set<ItemStack> seenStacks){
        Loaded anchor=sourceSide?sourceAnchor:destinationAnchor;
        Loaded l=loaded(pos);
        if(l==null||(anchor!=null&&!sameLoaded(l,anchor))||b.getClass()!=BarrelBlockEntity.class
            ||l.chunk().getBlockEntities().get(pos)!=b||b.isRemoved()){closed=true;return null;}
        var state=l.chunk().getBlockState(pos);
        var barrelKey=ResourceLocation.fromNamespaceAndPath("minecraft","barrel");
        if(state!=b.getBlockState()||state.getBlock()!=Blocks.BARREL||!barrelKey.equals(BuiltInRegistries.BLOCK.getKey(Blocks.BARREL))
            ||BuiltInRegistries.BLOCK.getOptional(barrelKey).orElse(null)!=Blocks.BARREL){
            closed=true;return null;
        }
        if(anchor==null){if(sourceSide)sourceAnchor=l;else destinationAnchor=l;}
        // Loot must be absent BEFORE any inventory getter: RandomizableContainer
        // getItem may unpack a loot table. No getItems access or capability.
        if(b.getLootTable()!=null||b.getContainerSize()!=SLOTS||b.getMaxStackSize()!=64)return null;
        List<Cell> cells=new ArrayList<>(SLOTS);
        for(int i=0;i<SLOTS;i++){
            if(b.getLootTable()!=null){closed=true;return null;}
            var stack=b.getItem(i);
            if(stack.isEmpty()){cells.add(new Cell(i,null,0));continue;}
            if(!seenStacks.add(stack))return null; // disallow aliased mutable nonempty stacks across both barrels
            var item=material(stack.getItem());int count=stack.getCount();
            // Refuse all patched/non-default components and non-plain stack limits.
            if(item==null||!stack.getComponentsPatch().isEmpty()||stack.getMaxStackSize()!=64||count<1||count>64)return null;
            cells.add(new Cell(i,item,count));
        }
        if(b.getLootTable()!=null){closed=true;return null;}
        return new Read(l,state,new Barrel(id,selected,cells));
    }
    private static boolean same(Read a,Read b){return a!=null&&b!=null&&sameLoaded(a.loaded(),b.loaded())&&a.state()==b.state()&&a.barrel().equals(b.barrel());}
    /** Owner provides exact current scope, tick, monotone ordinal and independent
     * unique witness reference. This result is only selected+rest slots of two
     * known barrels; never a complete transport Frame or recovery Physical. */
    Optional<Snapshot> sample(MaterialTransportObservation.Scope expected,long tick,long ordinal,UUID witness){
        if(Thread.currentThread()!=lane||closed||!ACTIVATION||sampling||!scope.equals(expected)
            ||tick<0||tick<lastTick||ordinal<0||ordinal<=lastOrdinal||!validId(witness)
            ||witnesses.contains(witness)||witnesses.size()>=MAX_SAMPLES)return Optional.empty();
        sampling=true;
        try{
            if(!live()||tick!=level.getGameTime())return Optional.empty();
            // Burn the admitted witness/ordinal/tick before ANY actual inventory read: no replay after failure.
            witnesses.add(witness);lastOrdinal=ordinal;lastTick=tick;
            Set<ItemStack> firstStacks=Collections.newSetFromMap(new IdentityHashMap<>());
            var a=read(source,sourcePos,sourceId,sourceSelected,true,firstStacks);if(closed)return Optional.empty();
            var b=read(destination,destinationPos,destinationId,destinationSelected,false,firstStacks);
            if(!live()||level.getGameTime()!=tick||a==null||b==null)return Optional.empty();
            Set<ItemStack> lastStacks=Collections.newSetFromMap(new IdentityHashMap<>());
            var c=read(source,sourcePos,sourceId,sourceSelected,true,lastStacks);if(closed)return Optional.empty();
            var d=read(destination,destinationPos,destinationId,destinationSelected,false,lastStacks);
            if(!live()||level.getGameTime()!=tick||!same(a,c)||!same(b,d))return Optional.empty();
            return Optional.of(new Snapshot(scope,tick,ordinal,witness,a.barrel(),b.barrel()));
        }catch(RuntimeException|LinkageError failure){closed=true;return Optional.empty();}
        finally{sampling=false;}
    }
    @Override public void close(){if(Thread.currentThread()==lane)closed=true;}
}
