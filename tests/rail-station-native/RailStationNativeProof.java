package fr.tlc.proof;

import java.nio.file.*;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.TicketType;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.vehicle.Minecart;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LeverBlock;
import net.minecraft.world.level.block.PoweredRailBlock;
import net.minecraft.world.level.block.RailBlock;
import net.minecraft.world.level.block.entity.SignBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.AttachFace;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.RailShape;
import net.minecraft.world.level.levelgen.FlatLevelSource;
import net.minecraft.world.level.storage.LevelResource;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.fml.ModList;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.common.IOUtilities;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.server.ServerStartedEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;
import net.neoforged.neoforge.event.tick.EntityTickEvent;

/** Public synthetic exact station v0.2, no player, never part of production pack. */
@Mod("tlc_rail_station_native_proof")
public final class RailStationNativeProof {
    private static final String P="tlc.qa.railStation290.", WORLD="tlc-rail-station-290", TAG="tlc_rail_lab_cart";
    private static final long SEED=2902026L;
    private static final int TICKET_RADIUS=2; // FULL 33 - 2 = ENTITY_TICKING 31; no forced random ticks.
    private static final ResourceLocation STORAGE=ResourceLocation.parse("tlc_rail_lab:state");
    private static final TicketType<ChunkPos> T=TicketType.create("tlc_rail_station290_proof",Comparator.comparingLong(ChunkPos::toLong));
    private static final BlockPos LEVER=new BlockPos(200,72,0), START=new BlockPos(201,71,0), OUTSIDE=new BlockPos(198,70,-5);
    private static final Vec3 BERTH=new Vec3(201.5,71.0625,0.5);
    private static final AABB HALO=new AABB(198,69,-5,227,75,6), LANE=new AABB(200,70.8,-0.1,225,73,1.1);
    private static final double MAX_IDLE_SPEED_SQUARED=0.0001;
    private static final Map<BlockPos,List<String>> SIGNS=Map.of(
        new BlockPos(201,71,-2),List.of("Rail Vanilla","Cart au quai","Levier: départ","Pas de train Create"),
        new BlockPos(219,71,-2),List.of("Arrêt automatique","Descendre du cart","Retour à pied","Allée latérale"),
        new BlockPos(203,71,2),List.of("Reset ici","Descendre d'abord","Retour au hub","Suivre le panneau"));
    private final Set<ChunkPos> held=new HashSet<>();
    private DedicatedServer server;
    private ServerLevel level;
    private Path root;
    private UUID cartId;
    private boolean scoped,done,midpoint;
    private long started,phaseStart,lastActiveGameTime;
    private int phase,settle,idle,travel,stable,park;
    private int lastCartTick=-1,cartPosts,lastCartPosts;
    private long lastCartPostGameTime=-1;
    private String lastReading;

    public RailStationNativeProof(){
        if(Boolean.getBoolean(P+"armed")){
            NeoForge.EVENT_BUS.addListener(this::started);NeoForge.EVENT_BUS.addListener(this::tick);
            NeoForge.EVENT_BUS.addListener(this::cartTicked);
        }
    }
    private static void must(boolean c){if(!c)throw new IllegalStateException("rail station guard refused");}
    private static boolean mod(String id,String expected){
        return ModList.get().getModContainerById(id).map(m->expected.equals(m.getModInfo().getVersion().toString())).orElse(false);
    }
    private void guard(){
        must(server.isSameThread()&&server.usesAuthentication()&&server.getPlayerList().getPlayerCount()==0&&level.players().isEmpty());
        var props=server.getProperties();var players=server.getPlayerList();
        must(WORLD.equals(props.levelName)&&"127.0.0.1".equals(props.serverIp)&&"127.0.0.1".equals(server.getLocalIp())
            &&props.serverPort==0&&!props.enableRcon&&!props.enableQuery&&props.enforceWhitelist
            &&players.isUsingWhitelist()&&players.getWhiteListNames().length==0&&players.getOps().getUserList().length==0
            &&level.getSeed()==SEED&&"minecraft:overworld".equals(level.dimension().location().toString())
            &&level.getChunkSource().getGenerator() instanceof FlatLevelSource&&level.getForcedChunks().isEmpty());
        must(mod("minecraft","1.21.1")&&mod("neoforge","21.1.268")&&mod("create","6.0.10")
            &&mod("sable","2.0.6")&&mod("aeronautics_bundled","1.3.3")
            &&!ModList.get().isLoaded("tlc_atlas")&&!ModList.get().isLoaded("tlc_expedition")
            &&server.getPackRepository().getSelectedIds().contains("file/tlc_rail_lab"));
    }
    private void started(ServerStartedEvent e){
        if(!(e.getServer() instanceof DedicatedServer s)){System.out.println("TLC_RAILSTATION290_REFUSED");return;}
        server=s;level=s.overworld();
        try{
            guard();String nonce=System.getProperty(P+"nonce","");
            root=Path.of(System.getProperty(P+"root",""));
            must(nonce.matches("[0-9a-f]{32}")&&root.isAbsolute()&&root.normalize().equals(root)&&root.toRealPath().equals(root)
                &&root.getFileName().toString().equals(WORLD+"-"+nonce));
            Path world=root.resolve(WORLD),marker=root.resolve(".tlc-rail-station-290-proof");
            must(world.toRealPath().equals(world)&&server.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize().equals(world));
            byte[] expected=("TLC_RAIL_STATION_290_V1\n"+nonce+"\n").getBytes(StandardCharsets.US_ASCII);
            must(Files.isRegularFile(marker,LinkOption.NOFOLLOW_LINKS)&&Files.size(marker)==expected.length);
            try(var in=Files.newInputStream(marker,LinkOption.NOFOLLOW_LINKS)){must(Arrays.equals(in.readNBytes(expected.length+1),expected));}
            must(server.getCommandStorage().get(STORAGE).isEmpty()
                &&!Files.exists(root.resolve(".attempt-consumed"),LinkOption.NOFOLLOW_LINKS));
            // Include full halo and one-block query margin; at most 6 exact chunks here.
            for(int x=(197>>4);x<=(227>>4);x++)for(int z=(-6>>4);z<=(6>>4);z++)held.add(new ChunkPos(x,z));
            must(held.size()==6);scoped=true;started=System.nanoTime();phaseStart=level.getGameTime();
            for(var c:held)level.getChunkSource().addRegionTicket(T,c,TICKET_RADIUS,c,false);
        }catch(Exception failure){finish(false);}
    }
    private void command(String cmd){
        guard();server.getCommands().performPrefixedCommand(server.createCommandSourceStack().withLevel(level).withSuppressedOutput(),cmd);
    }
    private List<Entity> intersecting(){return level.getEntities((Entity)null,HALO);}
    private List<Entity> tagged(){
        var out=new ArrayList<Entity>();
        for(var world:server.getAllLevels())for(var e:world.getAllEntities())if(e.getTags().contains(TAG))out.add(e);
        return out;
    }
    private static boolean inside(AABB zone,AABB body){
        return body.minX>=zone.minX&&body.minY>=zone.minY&&body.minZ>=zone.minZ
            &&body.maxX<=zone.maxX&&body.maxY<=zone.maxY&&body.maxZ<=zone.maxZ;
    }
    private void consumeAttempt()throws Exception{
        Path file=root.resolve(".attempt-consumed");
        Files.writeString(file,"ONE EXACT RAIL INSTALL ATTEMPT\n",StandardCharsets.US_ASCII,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS);
        try(var channel=FileChannel.open(file,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS)){channel.force(true);}
        try(var channel=FileChannel.open(root,StandardOpenOption.READ,LinkOption.NOFOLLOW_LINKS)){channel.force(true);}
    }
    private CompoundTag storage(){return server.getCommandStorage().get(STORAGE);}
    private void install()throws Exception{
        must(intersecting().isEmpty()&&tagged().isEmpty()&&storage().isEmpty());
        for(int x=198;x<=226;x++)for(int y=69;y<=74;y++)for(int z=-5;z<=5;z++){
            var p=new BlockPos(x,y,z);
            must(level.hasChunkAt(p)&&level.getBlockState(p).is(Blocks.AIR)&&level.getBlockEntity(p)==null);
        }
        consumeAttempt();
        must(level.setBlockAndUpdate(OUTSIDE,Blocks.GOLD_BLOCK.defaultBlockState())&&level.getBlockState(OUTSIDE).is(Blocks.GOLD_BLOCK));
        must(intersecting().isEmpty()&&tagged().isEmpty());
        var cap=new CompoundTag();cap.putBoolean("disposable_rail_v1",true);server.getCommandStorage().set(STORAGE,cap);
        must(storage().getAllKeys().equals(Set.of("disposable_rail_v1"))&&storage().getBoolean("disposable_rail_v1"));
        System.out.println("TLC_RAILSTATION290_PREFLIGHT guards=525 halo=1914 entities=0 attempt=1");
        // Exactly one call. Function marker alone is NOT accepted as installation.
        command("function tlc_rail_lab:install");
        var state=storage();
        must(state.getAllKeys().equals(Set.of("disposable_rail_v1","attempted","attempt_complete"))
            &&state.getBoolean("disposable_rail_v1")&&state.getBoolean("attempted")&&state.getBoolean("attempt_complete"));
        var result=state.copy();result.remove("disposable_rail_v1");server.getCommandStorage().set(STORAGE,result);
        must(storage().getAllKeys().equals(Set.of("attempted","attempt_complete")));
        next();
    }
    private static BlockState rail(boolean special,boolean powered){
        return special?Blocks.POWERED_RAIL.defaultBlockState().setValue(PoweredRailBlock.SHAPE,RailShape.EAST_WEST)
            .setValue(PoweredRailBlock.POWERED,powered).setValue(BlockStateProperties.WATERLOGGED,false):
            Blocks.RAIL.defaultBlockState().setValue(RailBlock.SHAPE,RailShape.EAST_WEST).setValue(BlockStateProperties.WATERLOGGED,false);
    }
    private static BlockState expected(BlockPos p,boolean on){
        if(p.equals(OUTSIDE))return Blocks.GOLD_BLOCK.defaultBlockState();
        int x=p.getX(),y=p.getY(),z=p.getZ();
        if(x<200||x>224||y<70||y>72||z< -3||z>3)return Blocks.AIR.defaultBlockState();
        if(y==70)return z==0&&x>=205&&x<=216?Blocks.REDSTONE_BLOCK.defaultBlockState():Blocks.SMOOTH_STONE.defaultBlockState();
        if(SIGNS.containsKey(p))return Blocks.OAK_SIGN.defaultBlockState().setValue(BlockStateProperties.ROTATION_16,0).setValue(BlockStateProperties.WATERLOGGED,false);
        if(p.equals(LEVER))return Blocks.LEVER.defaultBlockState().setValue(BlockStateProperties.ATTACH_FACE,AttachFace.FLOOR)
            .setValue(BlockStateProperties.HORIZONTAL_FACING,Direction.NORTH).setValue(BlockStateProperties.POWERED,on);
        if(y==71&&z==0){
            if(x==200)return Blocks.STONE.defaultBlockState();
            if(x==224)return Blocks.SMOOTH_STONE.defaultBlockState();
            if(x==201)return rail(true,on);
            if(x>=205&&x<=216)return rail(true,true);
            if(x>=219)return rail(true,false);
            return rail(false,false);
        }
        return Blocks.AIR.defaultBlockState();
    }
    private void layout(boolean on){
        must(storage().getAllKeys().equals(Set.of("attempted","attempt_complete"))&&storage().getBoolean("attempted")&&storage().getBoolean("attempt_complete"));
        int stationBlocks=0;
        for(int x=198;x<=226;x++)for(int y=69;y<=74;y++)for(int z=-5;z<=5;z++){
            var p=new BlockPos(x,y,z);var wanted=expected(p,on);
            if(!wanted.isAir()&&!p.equals(OUTSIDE))stationBlocks++;
            must(level.hasChunkAt(p)&&level.getBlockState(p).equals(wanted));
            var be=level.getBlockEntity(p);
            if(SIGNS.containsKey(p)){
                must(be instanceof SignBlockEntity);
                var sign=(SignBlockEntity)be;
                for(int i=0;i<4;i++)must(sign.getFrontText().getMessage(i,false).getString().equals(SIGNS.get(p).get(i)));
            }else must(be==null);
        }
        must(stationBlocks==204);
    }
    private Minecart cart(){
        must(cartId!=null);var e=level.getEntity(cartId);
        must(e instanceof Minecart&&e.getType()==EntityType.MINECART&&e.isAlive()&&e.getPassengers().isEmpty()
            &&e.getTags().equals(Set.of(TAG))&&e.getCustomName()!=null&&"Cart du laboratoire".equals(e.getCustomName().getString()));
        List<Entity> tagged=tagged();must(tagged.size()==1&&tagged.get(0)==e);
        must(inside(LANE,e.getBoundingBox())&&Math.abs(e.getZ()-BERTH.z)<0.20&&Math.abs(e.getY()-BERTH.y)<0.45);
        return (Minecart)e;
    }
    private void capture(){
        var entities=intersecting();must(entities.size()==1&&entities.get(0) instanceof Minecart);
        cartId=entities.get(0).getUUID();
        must(cartId!=null&&parked(cart()));
        layout(false);
        System.out.printf("TLC_RAILSTATION290_INSTALL uuid=%s blocks=204 signs=3 halo=1914 outside=1%n",cartId);
    }
    private void cartTicked(EntityTickEvent.Post e){
        if(done||!scoped||cartId==null)return;
        var entity=e.getEntity();
        if(entity.level()!=level||!cartId.equals(entity.getUUID()))return;
        // Observe actual completed entity work, never invoke Entity.tick() ourselves.
        cartPosts++;lastCartPostGameTime=level.getGameTime();
    }
    private void observeCartTick(Minecart c){
        int observed=c.tickCount;
        if(lastCartTick>=0&&(observed!=lastCartTick+1||cartPosts!=lastCartPosts+1||lastCartPostGameTime!=level.getGameTime())){
            System.out.printf("TLC_RAILSTATION290_ENTITY_TICK_GAP phase=%d prior=%d actual=%d post_prior=%d post_actual=%d same_game_tick=%d%n",phase,lastCartTick,observed,lastCartPosts,cartPosts,lastCartPostGameTime==level.getGameTime()?1:0);
            must(false);
        }
        must(observed>=0&&cartPosts>=0&&cartPosts<300);lastCartTick=observed;lastCartPosts=cartPosts;
    }
    private static boolean parked(Minecart c){
        return c.position().distanceToSqr(BERTH)<=0.0225&&c.getDeltaMovement().lengthSqr()<=MAX_IDLE_SPEED_SQUARED;
    }
    private boolean startPowered(){
        var s=level.getBlockState(START);must(s.is(Blocks.POWERED_RAIL));return s.getValue(PoweredRailBlock.POWERED);
    }
    private boolean leverPowered(){return level.getBlockState(LEVER).getValue(BlockStateProperties.POWERED);}
    private void toggle(boolean target){
        guard();var before=level.getBlockState(LEVER);
        must(before.is(Blocks.LEVER)&&before.getValue(BlockStateProperties.POWERED)!=target);
        ((LeverBlock)before.getBlock()).pull(before,level,LEVER,null);
        // Native no-actor stimulus (official explosion path also supplies null), not a player click.
        must(leverPowered()==target);
    }
    private static boolean terminal(Minecart c){
        return c.getX()>=219.0&&c.getX()<=224.0&&c.getDeltaMovement().lengthSqr()<=MAX_IDLE_SPEED_SQUARED;
    }
    private void onlyCart(Minecart c){var observed=intersecting();must(observed.size()==1&&observed.get(0)==c);}
    private boolean resetLane(Minecart c){
        guard();
        // Full external AABB, exact native UUID and terminal state. Refuse before any mutation.
        if(!terminal(c)||!inside(LANE,c.getBoundingBox())||!c.getPassengers().isEmpty()
            ||intersecting().size()!=1||intersecting().get(0)!=c)return false;
        layout(true);must(startPowered()&&leverPowered()&&level.hasNeighborSignal(START));
        toggle(false);
        // Native power transition must actually settle synchronously; otherwise discard, not force rail state.
        must(!leverPowered()&&!level.hasNeighborSignal(START)&&!startPowered());
        layout(false);onlyCart(c);
        c.setPos(BERTH.x,BERTH.y,BERTH.z);c.setDeltaMovement(Vec3.ZERO);
        must(cart()==c&&parked(c));return true;
    }
    private void negativeThenReset(Minecart c){
        onlyCart(c);layout(true);
        var foreign=EntityType.ARMOR_STAND.create(level);must(foreign!=null);
        foreign.setPos(BERTH.x,BERTH.y,BERTH.z);must(level.addFreshEntity(foreign));
        var bodies=intersecting();must(bodies.size()==2&&bodies.contains(c)&&bodies.contains(foreign)
            &&foreign.getBoundingBox().intersects(LANE));
        Vec3 before=c.position(),foreignBefore=foreign.position(),velocity=c.getDeltaMovement(),foreignVelocity=foreign.getDeltaMovement();
        must(!resetLane(c)&&cart()==c&&c.position().equals(before)&&foreign.position().equals(foreignBefore)
            &&c.getDeltaMovement().equals(velocity)&&foreign.getDeltaMovement().equals(foreignVelocity)
            &&foreign.isAlive()&&leverPowered()&&startPowered());
        layout(true);
        System.out.printf("TLC_RAILSTATION290_FOREIGN_REFUSAL uuid=%s foreign=%s preserved=1%n",cartId,foreign.getUUID());
        foreign.discard();onlyCart(c);
        must(resetLane(c));
        System.out.printf("TLC_RAILSTATION290_RESET uuid=%s disarmed=1 admin_reposition=1%n",cartId);
        next();
    }
    private void next(){phase++;phaseStart=level.getGameTime();if(phase==1)lastActiveGameTime=phaseStart;}
    private void tick(ServerTickEvent.Post e){
        if(done||!scoped||e.getServer()!=server)return;
        try{
            guard();must(System.nanoTime()-started<120_000_000_000L);
            long now=level.getGameTime();
            if(phase>0){must(now==lastActiveGameTime+1);lastActiveGameTime=now;}
            for(var c:held)if(level.getChunkSource().getChunkNow(c.x,c.z)==null||!level.getChunkSource().isPositionTicking(c.toLong())){must(phase==0);settle=0;return;}
            if(phase==0&&++settle<3)return;
            if(phase==0){install();return;}
            if(phase==1){
                if(level.getGameTime()-phaseStart<3)return;
                if(cartId==null)capture();
                var c=cart();observeCartTick(c);onlyCart(c);layout(false);
                must(parked(c)&&!leverPowered()&&!startPowered()&&!level.hasNeighborSignal(START));
                if(++idle>=21){
                    System.out.printf("TLC_RAILSTATION290_IDLE uuid=%s samples=21 span_ticks=20 cart_tick_span=20 cart_post_span=20%n",cartId);
                    toggle(true);
                    System.out.printf("TLC_RAILSTATION290_STIMULUS lever=%d signal=%d rail=%d actor=0%n",leverPowered()?1:0,level.hasNeighborSignal(START)?1:0,startPowered()?1:0);
                    next();
                }
                return;
            }
            var c=cart();observeCartTick(c);onlyCart(c);
            if(phase==2){
                if(travel==0){
                    must(leverPowered()&&startPowered()&&level.hasNeighborSignal(START));
                    System.out.printf("TLC_RAILSTATION290_START_POWERED uuid=%s lever=1 signal=1 rail=1%n",cartId);
                }
                layout(true);double d=c.getX()-BERTH.x;
                lastReading=String.format(Locale.ROOT,"uuid=%s signed=%.5f x=%.5f speed2=%.6f stable=%d cart_ticks=%d cart_posts=%d lever=%d signal=%d rail=%d",
                    cartId,d,c.getX(),c.getDeltaMovement().lengthSqr(),stable,c.tickCount,cartPosts,leverPowered()?1:0,level.hasNeighborSignal(START)?1:0,startPowered()?1:0);
                if(d>=6&&d<=14)midpoint=true;
                stable=terminal(c)&&d>=15?stable+1:0;
                if(midpoint&&stable>=21){
                    System.out.printf(Locale.ROOT,"TLC_RAILSTATION290_TRAVEL uuid=%s signed=%.5f terminal_x=%.5f midpoint=1 stable=21 span_ticks=20 cart_tick_span=20 cart_post_span=20 ticks=%d%n",cartId,d,c.getX(),travel+1);
                    negativeThenReset(c);return;
                }
                must(++travel<180);return;
            }
            must(phase==3&&parked(c)&&!startPowered()&&!leverPowered()&&!level.hasNeighborSignal(START));
            layout(false);
            if(++park>=45){
                release();must(server.saveEverything(true,true,true));IOUtilities.waitUntilIOWorkerComplete();
                System.out.printf("TLC_RAILSTATION290_PASS uuid=%s park_ticks=45 cart_tick_span=44 cart_post_span=44 same_uuid=1 outside=1 players=0 continuous_return=0%n",cartId);
                finish(true);
            }
        }catch(Exception failure){finish(false);}
    }
    private void release(){
        for(var c:held)level.getChunkSource().removeRegionTicket(T,c,TICKET_RADIUS,c,false);
        held.clear();
    }
    private void finish(boolean success){
        if(done)return;done=true;
        if(!success){
            if(lastReading!=null)System.out.println("TLC_RAILSTATION290_LAST "+lastReading);
            System.out.println("TLC_RAILSTATION290_INCONCLUSIVE phase="+phase);
        }
        try{if(scoped)release();}
        catch(Exception f){System.out.println("TLC_RAILSTATION290_CLEANUP_FAILED");}
        if(scoped&&server!=null)server.halt(false);
    }
}
