package fr.tlc.unified;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.vehicle.Minecart;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BarrelBlockEntity;
import net.minecraft.world.level.block.entity.SignBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.Property;
import net.minecraft.world.level.levelgen.FlatLevelSource;
import net.minecraft.world.phys.AABB;
import net.neoforged.fml.ModList;

/**
 * #123 fictional geography stock only, disjoint subreserve of unified Discovery.
 * Reuses the existing exact relative GeographyPlan (package relocation only).
 * No event, command, player access, teleport, button handler, campaign terrain
 * or spawn mutation. The exact closed common owner must check its own seal,
 * attempt, pack, installed runtime and disposable root before invoking this
 * helper. It alone owns chunk tickets, terminal failure and export.
 */
final class GeographyStockStation {
    static final int X=-1904,Y=-60,Z=1104;
    static final int MIN_X=-11,MAX_X=11,MIN_Z=-3,MAX_Z=9,MAX_Y=5;
    static final int IDLE_SAMPLES=20;
    private static final String P="tlc.unified.qa.",WORLD="tlc-unified-core";
    private static final long SEED=5462026L;
    private static final int FLAGS=Block.UPDATE_CLIENTS|Block.UPDATE_KNOWN_SHAPE;
    enum Phase { SCOPE, CHUNKS, PREFLIGHT, PLACE, SHAPE, STOCK, SIGNS, CART,
        VERIFY_BLOCKS, VERIFY_SIGNS, VERIFY_STOCK, VERIFY_CART, VERIFY_SPAWN, IDLE }
    private Phase phase=Phase.SCOPE;
    private final ServerLevel level;
    private final BlockPos commonSpawn;
    private UUID cartId;
    private boolean quarantined,observing;
    private int samples,lastCartTick;
    private long lastGameTime;
    private final Map<BlockPos,BlockState> cells,expected;

    GeographyStockStation(ServerLevel level){
        this.level=Objects.requireNonNull(level);
        commonSpawn=level.getSharedSpawnPos();cells=plan();expected=withSigns(cells);
    }
    Phase phase(){return phase;}
    int samples(){return samples;}
    private static void must(boolean v){if(!v)throw new IllegalStateException("geography stock refused");}
    static BlockPos at(int x,int y,int z){return new BlockPos(X+x,Y+y,Z+z);}
    private static AABB envelope(){return new AABB(X+MIN_X,Y,Z+MIN_Z,X+MAX_X+1,Y+MAX_Y+1,Z+MAX_Z+1);}
    static Set<ChunkPos> chunks(){
        Set<ChunkPos> out=new HashSet<>();
        for(int x=(X+MIN_X)>>4;x<=(X+MAX_X)>>4;x++)
            for(int z=(Z+MIN_Z)>>4;z<=(Z+MAX_Z)>>4;z++)out.add(new ChunkPos(x,z));
        must(out.size()==4);return Set.copyOf(out);
    }
    private static <T extends Comparable<T>> BlockState property(BlockState s,Property<T> p,String v){
        return s.setValue(p,p.getValue(v).orElseThrow());
    }
    private static BlockState state(String text){
        int i=text.indexOf('[');ResourceLocation id=ResourceLocation.parse(i<0?text:text.substring(0,i));
        Block b=BuiltInRegistries.BLOCK.get(id);must(BuiltInRegistries.BLOCK.getKey(b).equals(id));
        BlockState s=b.defaultBlockState();
        if(i>=0)for(String spec:text.substring(i+1,text.length()-1).split(",")){
            String[] pair=spec.split("=");must(pair.length==2);
            Property<?> p=b.getStateDefinition().getProperty(pair[0]);must(p!=null);s=property(s,p,pair[1]);
        }
        return s;
    }
    private static Map<BlockPos,List<String>> signs(){
        return Map.of(at(-8,1,1),List.of("DEPART OUEST","Levier: wagon","Route: +2 niveaux","Retour a pied"),
            at(8,3,1),List.of("ARRIVEE EST","Coupe le levier","Retour wagon","Route: -2 niveaux"),
            at(-8,1,5),List.of("CHANTIER A","Reserve: 1 bloc","Bouton: essai","Cible libre"),
            at(-4,1,5),List.of("CHANTIER B","Reserve: 1 bloc","Bouton: refus","Bati a conserver"));
    }
    private static Map<BlockPos,BlockState> plan(){
        var out=new LinkedHashMap<BlockPos,BlockState>();
        for(var c:GeographyPlan.layout()){
            must(c.x()>=MIN_X&&c.x()<=MAX_X&&c.z()>=MIN_Z&&c.z()<=MAX_Z&&c.y()>=0&&c.y()<=MAX_Y);
            must(out.put(at(c.x(),c.y(),c.z()),state(c.state()))==null);
        }
        must(out.size()==490);return Collections.unmodifiableMap(out);
    }
    private static Map<BlockPos,BlockState> withSigns(Map<BlockPos,BlockState> cells){
        var out=new LinkedHashMap<>(cells);for(var p:signs().keySet())must(out.put(p,state("minecraft:oak_sign[rotation=0,waterlogged=false]"))==null);
        must(out.size()==494);return Collections.unmodifiableMap(out);
    }
    private void scope(String mode){
        phase=Phase.SCOPE;
        must(!quarantined&&Boolean.getBoolean(P+"armed")&&Set.of("seed","cold").contains(mode)
             &&mode.equals(System.getProperty(P+"mode"))&&level.getServer() instanceof DedicatedServer&&level.getServer().isSameThread());
        DedicatedServer s=(DedicatedServer)level.getServer();var p=s.getProperties();var ps=s.getPlayerList();
        must(s.overworld()==level&&level.dimension().equals(Level.OVERWORLD)&&WORLD.equals(p.levelName)&&level.getSeed()==SEED
            &&level.getChunkSource().getGenerator() instanceof FlatLevelSource&&level.getForcedChunks().isEmpty()
            &&s.usesAuthentication()&&p.onlineMode&&p.enforceSecureProfile&&ps.getPlayers().isEmpty()&&level.players().isEmpty()
            &&"127.0.0.1".equals(p.serverIp)&&"127.0.0.1".equals(s.getLocalIp())&&p.serverPort==0
            &&p.enforceWhitelist&&ps.isUsingWhitelist()&&ps.getWhiteListNames().length==0&&ps.getOps().getUserList().length==0
            &&!p.enableRcon&&!p.enableQuery&&!p.enableStatus&&!p.enableJmxMonitoring
            &&!level.getGameRules().getBoolean(GameRules.RULE_DOMOBSPAWNING)&&!level.getGameRules().getBoolean(GameRules.RULE_DOFIRETICK)
            &&!ModList.get().isLoaded("tlc_atlas")&&!ModList.get().isLoaded("tlc_expedition")
            &&s.getPackRepository().getSelectedIds().contains("file/tlc_unified_closed")
            &&commonSpawn.equals(level.getSharedSpawnPos()));
    }
    private void ready(){
        phase=Phase.CHUNKS;
        for(var c:chunks())must(level.getChunkSource().getChunkNow(c.x,c.z)!=null&&level.areEntitiesLoaded(c.toLong()));
    }
    private BlockState block(BlockPos p){
        var chunk=level.getChunkSource().getChunkNow(p.getX()>>4,p.getZ()>>4);must(chunk!=null);return chunk.getBlockState(p);
    }
    private boolean hasBlockEntity(BlockPos p){
        var chunk=level.getChunkSource().getChunkNow(p.getX()>>4,p.getZ()>>4);must(chunk!=null);return chunk.getBlockEntity(p)!=null;
    }
    private List<Entity> entities(){return level.getEntities((Entity)null,envelope(),e->true);}
    private void preflight(){
        phase=Phase.PREFLIGHT;must(entities().isEmpty());
        for(int x=MIN_X;x<=MAX_X;x++)for(int z=MIN_Z;z<=MAX_Z;z++){
            var below=at(x,-1,z);must(block(below).equals(Blocks.GRASS_BLOCK.defaultBlockState())&&!hasBlockEntity(below));
            for(int y=0;y<=MAX_Y;y++){var p=at(x,y,z);must(block(p).equals(Blocks.AIR.defaultBlockState())&&!hasBlockEntity(p));}
        }
    }
    private BarrelBlockEntity reserve(int x){
        BlockPos p=at(x,GeographyPlan.height(x)+1,7);
        must(block(p).equals(state("minecraft:barrel[facing=up,open=false]"))&&level.getBlockEntity(p) instanceof BarrelBlockEntity);
        BarrelBlockEntity barrel=(BarrelBlockEntity)level.getBlockEntity(p);
        must(barrel.getContainerSize()==27);return barrel;
    }
    private static boolean stock(BarrelBlockEntity barrel){
        if(!ItemStack.matches(barrel.getItem(0),new ItemStack(Items.STONE,1)))return false;
        for(int i=1;i<barrel.getContainerSize();i++)if(!barrel.getItem(i).isEmpty())return false;
        return true;
    }
    private void board(BlockPos p,List<String> lines){
        must(lines.size()==4&&block(p).isAir()&&!hasBlockEntity(p));
        must(level.setBlock(p,state("minecraft:oak_sign[rotation=0,waterlogged=false]"),FLAGS));
        must(level.getBlockEntity(p) instanceof SignBlockEntity);
        SignBlockEntity b=(SignBlockEntity)level.getBlockEntity(p);var t=b.getFrontText();
        for(int i=0;i<4;i++)t=t.setMessage(i,Component.literal(lines.get(i)));
        b.setText(t,true);b.setChanged();
    }
    private void verifyLayout(){
        phase=Phase.VERIFY_BLOCKS;
        for(int x=MIN_X;x<=MAX_X;x++)for(int z=MIN_Z;z<=MAX_Z;z++){
            var below=at(x,-1,z);must(block(below).equals(Blocks.GRASS_BLOCK.defaultBlockState())&&!hasBlockEntity(below));
            for(int y=0;y<=MAX_Y;y++){
                var p=at(x,y,z);BlockState want=expected.getOrDefault(p,Blocks.AIR.defaultBlockState());
                must(block(p).equals(want)&&want.hasBlockEntity()==hasBlockEntity(p));
            }
        }
        phase=Phase.VERIFY_SIGNS;
        for(var e:signs().entrySet()){
            must(level.getBlockEntity(e.getKey()) instanceof SignBlockEntity);
            SignBlockEntity sign=(SignBlockEntity)level.getBlockEntity(e.getKey());
            for(int i=0;i<4;i++)must(sign.getFrontText().getMessage(i,false).getString().equals(e.getValue().get(i)));
        }
        phase=Phase.VERIFY_STOCK;
        must(stock(reserve(-8))&&stock(reserve(-4))
            &&block(at(-8,1,8)).equals(Blocks.AIR.defaultBlockState())&&!hasBlockEntity(at(-8,1,8))
            &&block(at(-4,1,8)).equals(Blocks.OAK_PLANKS.defaultBlockState())&&!hasBlockEntity(at(-4,1,8)));
        phase=Phase.VERIFY_SPAWN;must(commonSpawn.equals(level.getSharedSpawnPos()));
    }
    private Minecart verifyCart(boolean parked){
        phase=Phase.VERIFY_CART;
        var all=entities();must(cartId!=null&&all.size()==1&&all.getFirst() instanceof Minecart);
        Minecart c=(Minecart)all.getFirst();BlockPos rail=at(-8,1,4);
        must(c.getType()==EntityType.MINECART&&c.isAlive()&&cartId.equals(c.getUUID())&&level.getEntity(cartId)==c&&!c.isVehicle()&&!c.isPassenger());
        must(Double.isFinite(c.getX())&&Double.isFinite(c.getY())&&Double.isFinite(c.getZ())
             &&Math.abs(c.getX()-rail.getX()-.5)<=.20&&Math.abs(c.getZ()-rail.getZ()-.5)<=.20
             &&c.getY()>=rail.getY()-.05&&c.getY()<=rail.getY()+.50);
        if(parked)must(Double.isFinite(c.getDeltaMovement().lengthSqr())&&c.getDeltaMovement().lengthSqr()<=.0025);
        return c;
    }
    /** Seed stock only. Owner writes exclusive synthetic UUID marker after success. */
    UUID seed(){
        scope("seed");must(cartId==null&&!observing);ready();preflight();
        quarantined=true; // terminal if any native mutation/readback fails
        phase=Phase.PLACE;for(var e:cells.entrySet())must(level.setBlock(e.getKey(),e.getValue(),FLAGS));
        phase=Phase.SHAPE;for(var e:cells.entrySet())level.updateNeighborsAt(e.getKey(),e.getValue().getBlock());
        phase=Phase.STOCK;
        for(int x:new int[]{-8,-4}){
            BarrelBlockEntity barrel=reserve(x);
            for(int i=0;i<barrel.getContainerSize();i++)must(barrel.getItem(i).isEmpty());
            barrel.setItem(0,new ItemStack(Items.STONE,1));barrel.setChanged();must(stock(barrel));
        }
        phase=Phase.SIGNS;for(var e:signs().entrySet())board(e.getKey(),e.getValue());
        phase=Phase.CART;BlockPos rail=at(-8,1,4);Minecart cart=new Minecart(EntityType.MINECART,level);
        cart.setPos(rail.getX()+.5,rail.getY()+.0625,rail.getZ()+.5);
        must(level.addFreshEntity(cart));cartId=cart.getUUID();must(!cartId.equals(new UUID(0,0)));
        verifyLayout();verifyCart(false);
        quarantined=false;return cartId;
    }
    /** Bind only the previously verified UUID from exact closed synthetic marker. */
    void cold(UUID expectedId){
        scope("cold");must(cartId==null&&!observing&&expectedId!=null&&!expectedId.equals(new UUID(0,0)));
        cartId=expectedId;
    }
    /** After owner proves entity readiness and bounded native settle, no edits. */
    void beginObservation(){
        scope(System.getProperty(P+"mode",""));must(cartId!=null&&!observing&&samples==0);ready();
        verifyLayout();verifyCart(true);observing=true;
    }
    /** Must be called after successive actual native server ticks. No fake tick,
     * motion, reset, forced chunks, player or launch; any gap is a refusal. */
    boolean sampleIdle(){
        scope(System.getProperty(P+"mode",""));must(observing&&samples<IDLE_SAMPLES);ready();
        Minecart cart=verifyCart(true);phase=Phase.IDLE;long gameTime=level.getGameTime();
        if(samples>0)must(gameTime==lastGameTime+1&&cart.tickCount==lastCartTick+1);
        lastGameTime=gameTime;lastCartTick=cart.tickCount;samples++;
        if(samples==IDLE_SAMPLES){verifyLayout();verifyCart(true);return true;}
        return false;
    }
}
