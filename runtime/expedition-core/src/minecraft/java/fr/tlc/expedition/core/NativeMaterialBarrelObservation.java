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
import fr.tlc.expedition.core.FundingTransferRecovery.Slot;
import fr.tlc.expedition.core.MaterialTransportObservation.DedicatedBarrelPair;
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

/** Inactive private observation only: the legacy path reads counts, the
 * composed path also fingerprints the actual stack. Neither establishes
 * outside witness, operation authority, ledger/receipt, mutation, registration or discovery. */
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
    private record Read(Loaded loaded,BlockState state,Barrel barrel,List<Slot> fingerprinted){
        private Read{fingerprinted=List.copyOf(fingerprinted);}
    }
    private record Captured(Snapshot snapshot,DedicatedBarrelPair pair){
        @Override public String toString(){return "MaterialBarrelCapture[redacted]";}
    }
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
    private Read read(BarrelBlockEntity b,BlockPos pos,UUID id,int selected,boolean sourceSide,
            Set<ItemStack> seenStacks,NativePlainMasonryComponents codec,long tick){
        if(codec!=null&&!fingerprintScope(codec,tick))return null;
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
        if(codec!=null&&!fingerprintReadLive(l,state,b,pos,codec,tick))return null;
        if(b.getLootTable()!=null||b.getContainerSize()!=SLOTS)return null;
        if(codec!=null&&!fingerprintReadLive(l,state,b,pos,codec,tick))return null;
        if(b.getMaxStackSize()!=64)return null;
        List<Cell> cells=new ArrayList<>(SLOTS);
        List<Slot> exact=new ArrayList<>(SLOTS);
        for(int i=0;i<SLOTS;i++){
            if(codec!=null&&!fingerprintReadLive(l,state,b,pos,codec,tick))return null;
            if(b.getLootTable()!=null){closed=true;return null;}
            var stack=b.getItem(i);
            if(codec!=null){
                if(!fingerprintReadLive(l,state,b,pos,codec,tick))return null;
                if(b.getLootTable()!=null){closed=true;return null;}
            }
            if(stack.isEmpty()){
                cells.add(new Cell(i,null,0));
                if(codec!=null)exact.add(new Slot(id,i,64,null,null,0));
                continue;
            }
            if(!seenStacks.add(stack))return null; // disallow aliased mutable nonempty stacks across both barrels
            Item nativeItem=stack.getItem();var item=material(nativeItem);int count=stack.getCount();
            // Refuse all patched/non-default components and non-plain stack limits.
            if(item==null||!stack.getComponentsPatch().isEmpty()||stack.getMaxStackSize()!=64||count<1||count>64)return null;
            if(codec!=null){
                // Fingerprint the actual stack in this very read, never a
                // reconstructed exemplar or a hash of the material name.
                if(!fingerprintReadLive(l,state,b,pos,codec,tick))return null;
                var observed=codec.fingerprint(stack,scope.epoch());
                // Codec calls can change validity. No extra getter on a
                // stale holder, BE, state, tick, lane, epoch or codec.
                if(!fingerprintReadLive(l,state,b,pos,codec,tick))return null;
                if(observed.isEmpty())return null;
                if(b.getLootTable()!=null){closed=true;return null;}
                var stillHeld=b.getItem(i);
                if(!fingerprintReadLive(l,state,b,pos,codec,tick))return null;
                if(b.getLootTable()!=null){closed=true;return null;}
                if(stillHeld!=stack||stack.isEmpty()||stack.getItem()!=nativeItem||stack.getCount()!=count
                    ||!stack.getComponentsPatch().isEmpty()||stack.getMaxStackSize()!=64)return null;
                String key=switch(item){
                    case STONE->"minecraft:stone";case COBBLESTONE->"minecraft:cobblestone";
                    case STONE_BRICKS->"minecraft:stone_bricks";case POLISHED_ANDESITE->"minecraft:polished_andesite";
                };
                exact.add(new Slot(id,i,64,key,observed.get().digest(),count));
            }
            cells.add(new Cell(i,item,count));
        }
        if(codec!=null&&!fingerprintReadLive(l,state,b,pos,codec,tick))return null;
        if(b.getLootTable()!=null){closed=true;return null;}
        return new Read(l,state,new Barrel(id,selected,cells),exact);
    }
    /** On the admitted composed path, scope loss is terminal. Called
     * before accessing the next barrel, not only after an entire capture. */
    private boolean fingerprintScope(NativePlainMasonryComponents codec,long tick){
        if(!live()||level.getGameTime()!=tick||!codec.matchesScope(server,scope.epoch())
            ||!live()||level.getGameTime()!=tick){
            closed=true;return false;
        }
        return true;
    }
    /** Bounded identity/no-loot fence around both inventory getters and
     * codec invocation. No inventory getter here, no new holder or chunk. */
    private boolean fingerprintReadLive(Loaded expected,BlockState state,BarrelBlockEntity barrel,BlockPos pos,
            NativePlainMasonryComponents codec,long tick){
        if(!fingerprintScope(codec,tick))return false;
        var now=loaded(pos);
        if(!sameLoaded(expected,now)||barrel.isRemoved()||barrel.getClass()!=BarrelBlockEntity.class
            ||now.chunk().getBlockEntities().get(pos)!=barrel||now.chunk().getBlockState(pos)!=state
            ||barrel.getBlockState()!=state||barrel.getLootTable()!=null){
            closed=true;return false;
        }
        return fingerprintScope(codec,tick);
    }
    private static boolean same(Read a,Read b){return a!=null&&b!=null&&sameLoaded(a.loaded(),b.loaded())&&a.state()==b.state()&&a.barrel().equals(b.barrel())&&a.fingerprinted().equals(b.fingerprinted());}
    /** Owner provides exact current scope, tick, monotone ordinal and independent
     * unique witness reference. This result is only selected+rest slots of two
     * known barrels; never a complete transport Frame or recovery Physical. */
    Optional<Snapshot> sample(MaterialTransportObservation.Scope expected,long tick,long ordinal,UUID witness){
        return capture(expected,tick,ordinal,witness,null).map(Captured::snapshot);
    }

    /** Explicit composition of the two already locked readers. The complete
     * observed slots are now typed, but the outside-boundary observation and
     * independent authorized operation/transfer witness are still absent.
     * Never fall back to un-fingerprinted counts on any codec refusal. */
    Optional<DedicatedBarrelPair> sampleFingerprinted(MaterialTransportObservation.Scope expected,long tick,
            long ordinal,UUID witness,NativePlainMasonryComponents codec){
        if(codec==null)return Optional.empty();
        return capture(expected,tick,ordinal,witness,codec).flatMap(c->Optional.ofNullable(c.pair()));
    }

    private Optional<Captured> capture(MaterialTransportObservation.Scope expected,long tick,long ordinal,UUID witness,
            NativePlainMasonryComponents codec){
        if(Thread.currentThread()!=lane||closed||!ACTIVATION||sampling||!scope.equals(expected)
            ||tick<0||tick<lastTick||ordinal<0||ordinal<=lastOrdinal||!validId(witness)
            ||witnesses.contains(witness)||witnesses.size()>=MAX_SAMPLES)return Optional.empty();
        sampling=true;
        try{
            if(!live()||tick!=level.getGameTime()||(codec!=null&&!codec.matchesScope(server,scope.epoch())))return Optional.empty();
            // Burn the admitted witness/ordinal/tick before ANY actual inventory read: no replay after failure.
            witnesses.add(witness);lastOrdinal=ordinal;lastTick=tick;
            Set<ItemStack> firstStacks=Collections.newSetFromMap(new IdentityHashMap<>());
            var a=read(source,sourcePos,sourceId,sourceSelected,true,firstStacks,codec,tick);if(closed||(codec!=null&&a==null))return Optional.empty();
            var b=read(destination,destinationPos,destinationId,destinationSelected,false,firstStacks,codec,tick);
            if((codec!=null&&!fingerprintScope(codec,tick))||!live()||level.getGameTime()!=tick||a==null||b==null)
                return Optional.empty();
            Set<ItemStack> lastStacks=Collections.newSetFromMap(new IdentityHashMap<>());
            var c=read(source,sourcePos,sourceId,sourceSelected,true,lastStacks,codec,tick);if(closed||(codec!=null&&c==null))return Optional.empty();
            var d=read(destination,destinationPos,destinationId,destinationSelected,false,lastStacks,codec,tick);
            if((codec!=null&&!fingerprintScope(codec,tick))||!live()||level.getGameTime()!=tick||!same(a,c)||!same(b,d))
                return Optional.empty();
            DedicatedBarrelPair pair=null;
            if(codec!=null){
                if(a.fingerprinted().size()!=SLOTS||b.fingerprinted().size()!=SLOTS)return Optional.empty();
                var slots=new ArrayList<Slot>(SLOTS*2);
                slots.addAll(a.fingerprinted());slots.addAll(b.fingerprinted());
                pair=new DedicatedBarrelPair(scope,tick,ordinal,witness,sourceId,sourceSelected,destinationId,destinationSelected,slots);
                if(!fingerprintScope(codec,tick)||!fingerprintReadLive(c.loaded(),c.state(),source,sourcePos,codec,tick)
                    ||!fingerprintReadLive(d.loaded(),d.state(),destination,destinationPos,codec,tick)
                    ||!fingerprintScope(codec,tick))return Optional.empty();
            }
            return Optional.of(new Captured(new Snapshot(scope,tick,ordinal,witness,a.barrel(),b.barrel()),pair));
        }catch(RuntimeException|LinkageError failure){closed=true;return Optional.empty();}
        finally{sampling=false;}
    }
    @Override public void close(){if(Thread.currentThread()==lane)closed=true;}
}
