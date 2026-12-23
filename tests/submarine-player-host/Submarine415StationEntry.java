package fr.tlc.playlab;

import java.lang.invoke.*;
import java.nio.file.*;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.TicketType;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.levelgen.FlatLevelSource;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.SignBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.Property;
import net.minecraft.world.level.storage.LevelResource;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.fml.ModList;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.server.ServerStoppingEvent;
import net.neoforged.neoforge.event.server.ServerStartedEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/** Source-only #415 ordinary dedicated synthetic no-player station probe. No client gameplay activation. */
@Mod("tlc_sub415_station_host")
public final class Submarine415StationEntry {
    private static final String WORLD="tlc-sub415-station", SABLE="dev.ryanhcode.sable.", P="tlc.playerlab.sub415.";
    private static final long SEED=4152026L;
    private static final TicketType<ChunkPos> T=TicketType.create("tlc_sub415_station_host",Comparator.comparingLong(ChunkPos::toLong));
    private static final String SEAL="TLC_SUB415_STATION_SOURCE_ONLY_V1:852b45ec5bf46066167bfcef14d19f5f426c5c3dd3c25d1a3d95b3ffee6a9fba\n";
    private static final BlockPos ANCHOR=new BlockPos(0,-32,-10);
    private record Box(int x0,int y0,int z0,int x1,int y1,int z1,String state) {}
    private record Cell(int x,int y,int z,String state) { BlockPos pos(){return new BlockPos(x,y,z);} }
    private record Board(int x,int y,int z,String[] lines) { BlockPos pos(){return new BlockPos(x,y,z);} }
    private static final Box[] STATIC={
        new Box(-17,-48,-17,17,-48,17,"minecraft:stone"),
        new Box(-17,-47,-17,-17,-32,17,"minecraft:stone"),
        new Box(17,-47,-17,17,-32,17,"minecraft:stone"),
        new Box(-16,-47,-17,16,-32,-17,"minecraft:stone"),
        new Box(-16,-47,17,16,-32,17,"minecraft:stone"),
        new Box(-4,-32,-23,4,-32,-18,"minecraft:stone_bricks"),
        new Box(-1,-32,-17,1,-32,-14,"minecraft:stone_bricks"),
        new Box(-6,-32,-31,6,-32,-24,"minecraft:stone_bricks"),
        new Box(-1,-32,-24,1,-32,-23,"minecraft:stone_bricks"),
        new Box(-17,-31,-16,-17,-31,16,"minecraft:stone_brick_wall"),
        new Box(17,-31,-16,17,-31,16,"minecraft:stone_brick_wall"),
        new Box(-16,-31,17,16,-31,17,"minecraft:stone_brick_wall"),
        new Box(-16,-31,-17,-2,-31,-17,"minecraft:stone_brick_wall"),
        new Box(2,-31,-17,16,-31,-17,"minecraft:stone_brick_wall"),
        new Box(-17,-31,0,-17,-31,0,"minecraft:stone"),
        new Box(17,-31,0,17,-31,0,"minecraft:stone"),
        new Box(-16,-47,0,-16,-31,0,"minecraft:ladder[facing=east,waterlogged=false]"),
        new Box(16,-47,0,16,-31,0,"minecraft:ladder[facing=west,waterlogged=false]"),
        new Box(-22,-32,-17,-18,-32,17,"minecraft:stone_bricks"),
        new Box(18,-32,-17,22,-32,17,"minecraft:stone_bricks"),
        new Box(-22,-32,-18,-5,-32,-18,"minecraft:stone_bricks"),
        new Box(5,-32,-18,22,-32,-18,"minecraft:stone_bricks"),
    };
    private static final Cell[] HULL={
        new Cell(-3,-32,-13,"minecraft:iron_block"),
        new Cell(-3,-32,-12,"minecraft:iron_block"),
        new Cell(-3,-32,-11,"minecraft:iron_block"),
        new Cell(-3,-32,-10,"minecraft:iron_block"),
        new Cell(-3,-32,-9,"minecraft:iron_block"),
        new Cell(-3,-32,-8,"minecraft:iron_block"),
        new Cell(-3,-32,-7,"minecraft:iron_block"),
        new Cell(-3,-31,-13,"minecraft:iron_block"),
        new Cell(-3,-31,-12,"minecraft:iron_block"),
        new Cell(-3,-31,-11,"minecraft:iron_block"),
        new Cell(-3,-31,-10,"minecraft:iron_block"),
        new Cell(-3,-31,-9,"minecraft:iron_block"),
        new Cell(-3,-31,-8,"minecraft:iron_block"),
        new Cell(-3,-31,-7,"minecraft:iron_block"),
        new Cell(-3,-30,-13,"minecraft:iron_block"),
        new Cell(-3,-30,-12,"minecraft:iron_block"),
        new Cell(-3,-30,-11,"minecraft:glass"),
        new Cell(-3,-30,-10,"minecraft:glass"),
        new Cell(-3,-30,-9,"minecraft:glass"),
        new Cell(-3,-30,-8,"minecraft:iron_block"),
        new Cell(-3,-30,-7,"minecraft:iron_block"),
        new Cell(-3,-29,-13,"minecraft:iron_block"),
        new Cell(-3,-29,-12,"minecraft:iron_block"),
        new Cell(-3,-29,-11,"minecraft:iron_block"),
        new Cell(-3,-29,-10,"minecraft:iron_block"),
        new Cell(-3,-29,-9,"minecraft:iron_block"),
        new Cell(-3,-29,-8,"minecraft:iron_block"),
        new Cell(-3,-29,-7,"minecraft:iron_block"),
        new Cell(-3,-28,-13,"minecraft:iron_block"),
        new Cell(-3,-28,-12,"minecraft:iron_block"),
        new Cell(-3,-28,-11,"minecraft:iron_block"),
        new Cell(-3,-28,-10,"minecraft:iron_block"),
        new Cell(-3,-28,-9,"minecraft:iron_block"),
        new Cell(-3,-28,-8,"minecraft:iron_block"),
        new Cell(-3,-28,-7,"minecraft:iron_block"),
        new Cell(-2,-32,-13,"minecraft:iron_block"),
        new Cell(-2,-32,-12,"minecraft:iron_block"),
        new Cell(-2,-32,-11,"minecraft:iron_block"),
        new Cell(-2,-32,-10,"minecraft:iron_block"),
        new Cell(-2,-32,-9,"minecraft:iron_block"),
        new Cell(-2,-32,-8,"minecraft:iron_block"),
        new Cell(-2,-32,-7,"minecraft:iron_block"),
        new Cell(-2,-31,-13,"create_submarine:ballast_vent"),
        new Cell(-2,-31,-12,"create:fluid_pipe[north=true,south=true,east=false,west=false,up=false,down=false,waterlogged=false]"),
        new Cell(-2,-31,-11,"create_submarine:pump_controller[facing=south,seized=false]"),
        new Cell(-2,-31,-10,"create:fluid_pipe[north=true,south=true,east=false,west=false,up=false,down=false,waterlogged=false]"),
        new Cell(-2,-31,-9,"create_submarine:ballast_tank[bottom=true,top=true]"),
        new Cell(-2,-31,-7,"minecraft:iron_block"),
        new Cell(-2,-30,-13,"minecraft:iron_block"),
        new Cell(-2,-30,-10,"create:creative_motor[facing=south]"),
        new Cell(-2,-30,-9,"create:clutch[axis=z,powered=true]"),
        new Cell(-2,-30,-8,"create:gearshift[axis=z,powered=false]"),
        new Cell(-2,-30,-7,"create:shaft[axis=z]"),
        new Cell(-2,-30,-6,"create_submarine:submarine_propeller[facing=south,reversed=false]"),
        new Cell(-2,-29,-13,"minecraft:iron_block"),
        new Cell(-2,-29,-9,"minecraft:lever[face=floor,facing=north,powered=true]"),
        new Cell(-2,-29,-8,"minecraft:lever[face=floor,facing=north,powered=false]"),
        new Cell(-2,-29,-7,"minecraft:iron_block"),
        new Cell(-2,-28,-13,"minecraft:iron_block"),
        new Cell(-2,-28,-12,"minecraft:iron_block"),
        new Cell(-2,-28,-11,"minecraft:iron_block"),
        new Cell(-2,-28,-10,"minecraft:iron_block"),
        new Cell(-2,-28,-9,"minecraft:iron_block"),
        new Cell(-2,-28,-8,"minecraft:iron_block"),
        new Cell(-2,-28,-7,"minecraft:iron_block"),
        new Cell(-1,-32,-13,"minecraft:iron_block"),
        new Cell(-1,-32,-12,"minecraft:iron_block"),
        new Cell(-1,-32,-11,"minecraft:iron_block"),
        new Cell(-1,-32,-10,"minecraft:iron_block"),
        new Cell(-1,-32,-9,"minecraft:iron_block"),
        new Cell(-1,-32,-8,"minecraft:iron_block"),
        new Cell(-1,-32,-7,"minecraft:iron_block"),
        new Cell(-1,-31,-13,"minecraft:iron_block"),
        new Cell(-1,-31,-11,"create:cogwheel[axis=z]"),
        new Cell(-1,-31,-10,"create:clutch[axis=z,powered=true]"),
        new Cell(-1,-31,-9,"create:creative_motor[facing=north]"),
        new Cell(-1,-31,-8,"create:red_seat"),
        new Cell(-1,-31,-7,"minecraft:iron_block"),
        new Cell(-1,-30,-13,"minecraft:iron_block"),
        new Cell(-1,-30,-12,"create_submarine:creative_oxygenator"),
        new Cell(-1,-30,-10,"minecraft:lever[face=floor,facing=north,powered=true]"),
        new Cell(-1,-30,-9,"create_submarine:barometer[facing=east]"),
        new Cell(-1,-30,-7,"minecraft:iron_block"),
        new Cell(-1,-29,-13,"minecraft:iron_block"),
        new Cell(-1,-29,-7,"minecraft:iron_block"),
        new Cell(-1,-28,-13,"minecraft:iron_block"),
        new Cell(-1,-28,-12,"minecraft:iron_block"),
        new Cell(-1,-28,-11,"minecraft:iron_block"),
        new Cell(-1,-28,-10,"minecraft:iron_block"),
        new Cell(-1,-28,-9,"minecraft:iron_block"),
        new Cell(-1,-28,-8,"minecraft:iron_block"),
        new Cell(-1,-28,-7,"minecraft:iron_block"),
        new Cell(0,-32,-13,"minecraft:iron_block"),
        new Cell(0,-32,-12,"minecraft:iron_block"),
        new Cell(0,-32,-11,"minecraft:iron_block"),
        new Cell(0,-32,-10,"minecraft:iron_block"),
        new Cell(0,-32,-9,"minecraft:iron_block"),
        new Cell(0,-32,-8,"minecraft:iron_block"),
        new Cell(0,-32,-7,"minecraft:iron_block"),
        new Cell(0,-31,-13,"minecraft:oak_door[facing=north,half=lower,hinge=left,open=false,powered=false]"),
        new Cell(0,-31,-7,"minecraft:iron_block"),
        new Cell(0,-30,-13,"minecraft:oak_door[facing=north,half=upper,hinge=left,open=false,powered=false]"),
        new Cell(0,-30,-7,"minecraft:iron_block"),
        new Cell(0,-29,-13,"minecraft:iron_block"),
        new Cell(0,-29,-7,"minecraft:iron_block"),
        new Cell(0,-28,-13,"minecraft:iron_block"),
        new Cell(0,-28,-12,"minecraft:iron_block"),
        new Cell(0,-28,-11,"minecraft:iron_block"),
        new Cell(0,-28,-10,"minecraft:iron_block"),
        new Cell(0,-28,-9,"minecraft:iron_block"),
        new Cell(0,-28,-8,"minecraft:iron_block"),
        new Cell(0,-28,-7,"minecraft:iron_block"),
        new Cell(1,-32,-13,"minecraft:iron_block"),
        new Cell(1,-32,-12,"minecraft:iron_block"),
        new Cell(1,-32,-11,"minecraft:iron_block"),
        new Cell(1,-32,-10,"minecraft:iron_block"),
        new Cell(1,-32,-9,"minecraft:iron_block"),
        new Cell(1,-32,-8,"minecraft:iron_block"),
        new Cell(1,-32,-7,"minecraft:iron_block"),
        new Cell(1,-31,-13,"minecraft:iron_block"),
        new Cell(1,-31,-11,"create:cogwheel[axis=z]"),
        new Cell(1,-31,-10,"create:clutch[axis=z,powered=true]"),
        new Cell(1,-31,-9,"create:creative_motor[facing=north]"),
        new Cell(1,-31,-8,"create:red_seat"),
        new Cell(1,-31,-7,"minecraft:iron_block"),
        new Cell(1,-30,-13,"minecraft:iron_block"),
        new Cell(1,-30,-12,"create_submarine:command_sub[facing=south]"),
        new Cell(1,-30,-10,"minecraft:lever[face=floor,facing=north,powered=true]"),
        new Cell(1,-30,-7,"minecraft:iron_block"),
        new Cell(1,-29,-13,"minecraft:iron_block"),
        new Cell(1,-29,-7,"minecraft:iron_block"),
        new Cell(1,-28,-13,"minecraft:iron_block"),
        new Cell(1,-28,-12,"minecraft:iron_block"),
        new Cell(1,-28,-11,"minecraft:iron_block"),
        new Cell(1,-28,-10,"minecraft:iron_block"),
        new Cell(1,-28,-9,"minecraft:iron_block"),
        new Cell(1,-28,-8,"minecraft:iron_block"),
        new Cell(1,-28,-7,"minecraft:iron_block"),
        new Cell(2,-32,-13,"minecraft:iron_block"),
        new Cell(2,-32,-12,"minecraft:iron_block"),
        new Cell(2,-32,-11,"minecraft:iron_block"),
        new Cell(2,-32,-10,"minecraft:iron_block"),
        new Cell(2,-32,-9,"minecraft:iron_block"),
        new Cell(2,-32,-8,"minecraft:iron_block"),
        new Cell(2,-32,-7,"minecraft:iron_block"),
        new Cell(2,-31,-13,"create_submarine:ballast_vent"),
        new Cell(2,-31,-12,"create:fluid_pipe[north=true,south=true,east=false,west=false,up=false,down=false,waterlogged=false]"),
        new Cell(2,-31,-11,"create_submarine:pump_controller[facing=south,seized=false]"),
        new Cell(2,-31,-10,"create:fluid_pipe[north=true,south=true,east=false,west=false,up=false,down=false,waterlogged=false]"),
        new Cell(2,-31,-9,"create_submarine:ballast_tank[bottom=true,top=true]"),
        new Cell(2,-31,-7,"minecraft:iron_block"),
        new Cell(2,-30,-13,"minecraft:iron_block"),
        new Cell(2,-30,-10,"create:creative_motor[facing=south]"),
        new Cell(2,-30,-9,"create:clutch[axis=z,powered=true]"),
        new Cell(2,-30,-8,"create:gearshift[axis=z,powered=false]"),
        new Cell(2,-30,-7,"create:shaft[axis=z]"),
        new Cell(2,-30,-6,"create_submarine:submarine_propeller[facing=south,reversed=false]"),
        new Cell(2,-29,-13,"minecraft:iron_block"),
        new Cell(2,-29,-9,"minecraft:lever[face=floor,facing=north,powered=true]"),
        new Cell(2,-29,-8,"minecraft:lever[face=floor,facing=north,powered=false]"),
        new Cell(2,-29,-7,"minecraft:iron_block"),
        new Cell(2,-28,-13,"minecraft:iron_block"),
        new Cell(2,-28,-12,"minecraft:iron_block"),
        new Cell(2,-28,-11,"minecraft:iron_block"),
        new Cell(2,-28,-10,"minecraft:iron_block"),
        new Cell(2,-28,-9,"minecraft:iron_block"),
        new Cell(2,-28,-8,"minecraft:iron_block"),
        new Cell(2,-28,-7,"minecraft:iron_block"),
        new Cell(3,-32,-13,"minecraft:iron_block"),
        new Cell(3,-32,-12,"minecraft:iron_block"),
        new Cell(3,-32,-11,"minecraft:iron_block"),
        new Cell(3,-32,-10,"minecraft:iron_block"),
        new Cell(3,-32,-9,"minecraft:iron_block"),
        new Cell(3,-32,-8,"minecraft:iron_block"),
        new Cell(3,-32,-7,"minecraft:iron_block"),
        new Cell(3,-31,-13,"minecraft:iron_block"),
        new Cell(3,-31,-12,"minecraft:iron_block"),
        new Cell(3,-31,-11,"minecraft:iron_block"),
        new Cell(3,-31,-10,"minecraft:iron_block"),
        new Cell(3,-31,-9,"minecraft:iron_block"),
        new Cell(3,-31,-8,"minecraft:iron_block"),
        new Cell(3,-31,-7,"minecraft:iron_block"),
        new Cell(3,-30,-13,"minecraft:iron_block"),
        new Cell(3,-30,-12,"minecraft:iron_block"),
        new Cell(3,-30,-11,"minecraft:glass"),
        new Cell(3,-30,-10,"minecraft:glass"),
        new Cell(3,-30,-9,"minecraft:glass"),
        new Cell(3,-30,-8,"minecraft:iron_block"),
        new Cell(3,-30,-7,"minecraft:iron_block"),
        new Cell(3,-29,-13,"minecraft:iron_block"),
        new Cell(3,-29,-12,"minecraft:iron_block"),
        new Cell(3,-29,-11,"minecraft:iron_block"),
        new Cell(3,-29,-10,"minecraft:iron_block"),
        new Cell(3,-29,-9,"minecraft:iron_block"),
        new Cell(3,-29,-8,"minecraft:iron_block"),
        new Cell(3,-29,-7,"minecraft:iron_block"),
        new Cell(3,-28,-13,"minecraft:iron_block"),
        new Cell(3,-28,-12,"minecraft:iron_block"),
        new Cell(3,-28,-11,"minecraft:iron_block"),
        new Cell(3,-28,-10,"minecraft:iron_block"),
        new Cell(3,-28,-9,"minecraft:iron_block"),
        new Cell(3,-28,-8,"minecraft:iron_block"),
        new Cell(3,-28,-7,"minecraft:iron_block"),
    };
    private static final Board[] BOARDS={
        new Board(-3,-31,-27,new String[]{"TLC / SOUS-MARIN","Profil LAB","Candidat LAB","Quai ->"}),
        new Board(-3,-31,-20,new String[]{"QUAI","Montez à sec","Fermez la porte","Arrêt initial"}),
        new Board(3,-31,-20,new String[]{"Écran : cible","Cible limitée","Leviers pompes","Propuls. arrêt"}),
        new Board(3,-31,-27,new String[]{"RETOUR / RESET","Sortie à sec","Reset : attente","Pas en plongée"}),
    };
    private static final Map<BlockPos,BlockState> fixed=new LinkedHashMap<>();
    private static final Set<BlockPos> water=new LinkedHashSet<>(), ladderWet=new LinkedHashSet<>();
    private static DedicatedServer server;
    private static ServerLevel level;
    private static Object container, body;
    private static MethodHandle loads,occupied,transform,inverse,sealedAt;
    private static UUID identity;
    private static UUID expectedCold;
    private static BlockPos center;
    private static String stage="inactive",family="none",operation="phase";
    private static int completed;
    private static int phase,elapsed;
    private static boolean mappedMotorReady;
    private static long lastTick,waitStart;
    private static Path root;
    private static String nonce;
    private static boolean scoped,released,cold;
    private static final Set<ChunkPos> held=new LinkedHashSet<>();
    public Submarine415StationEntry(){
        NeoForge.EVENT_BUS.addListener(Submarine415StationEntry::onStart);
        NeoForge.EVENT_BUS.addListener(Submarine415StationEntry::tick);
        NeoForge.EVENT_BUS.addListener(Submarine415StationEntry::stopping);
    }
    private static void need(boolean b){if(!b)throw new IllegalStateException("guard refused");}
    private static Object call(Object o,String n) throws ReflectiveOperationException{return o.getClass().getMethod(n).invoke(o);}
    private static <T extends Comparable<T>> BlockState property(BlockState s,Property<T> p,String v){return s.setValue(p,p.getValue(v).orElseThrow());}
    private static BlockState state(String text){
        int i=text.indexOf('[');ResourceLocation id=ResourceLocation.parse(i<0?text:text.substring(0,i));
        Block b=BuiltInRegistries.BLOCK.get(id);need(BuiltInRegistries.BLOCK.getKey(b).equals(id));
        BlockState s=b.defaultBlockState();
        if(i>=0)for(String spec:text.substring(i+1,text.length()-1).split(",")){
            String[] pair=spec.split("=");Property<?> p=b.getStateDefinition().getProperty(pair[0]);need(p!=null);s=property(s,p,pair[1]);
        }
        return s;
    }
    private static void begin(String name){stage=name;family="none";operation="phase";completed=0;}
    private static String familyOf(BlockState s){
        String id=BuiltInRegistries.BLOCK.getKey(s.getBlock()).toString();
        return switch(id){
            case "minecraft:stone" -> "stone"; case "minecraft:stone_bricks" -> "stone_bricks";
            case "minecraft:stone_brick_wall" -> "wall"; case "minecraft:ladder" -> "ladder"; case "minecraft:oak_sign" -> "sign";
            case "minecraft:water" -> "water"; case "minecraft:iron_block" -> "iron"; case "minecraft:glass" -> "glass"; case "minecraft:oak_door" -> "door";
            case "minecraft:lever" -> "lever"; case "create:fluid_pipe" -> "pipe"; case "create:cogwheel" -> "cog";
            case "create:clutch" -> "clutch"; case "create:gearshift" -> "gearshift"; case "create:shaft" -> "shaft";
            case "create:red_seat" -> "seat"; case "create:creative_motor" -> "motor";
            case "create_submarine:ballast_vent" -> "vent"; case "create_submarine:pump_controller" -> "pump";
            case "create_submarine:ballast_tank" -> "tank"; case "create_submarine:submarine_propeller" -> "prop";
            case "create_submarine:command_sub" -> "panel"; case "create_submarine:creative_oxygenator" -> "oxygenator";
            case "create_submarine:barometer" -> "barometer"; default -> "other";
        };
    }
    private static void putFixture(BlockPos p,BlockState wanted){
        family=familyOf(wanted);operation="pre_air";exactAir(p);operation="set";
        need(level.setBlock(p,wanted,Block.UPDATE_CLIENTS|Block.UPDATE_KNOWN_SHAPE));operation="readback";
        need(level.getBlockState(p).equals(wanted));completed++;
    }
    private static void resolveWalls(){
        // Native canonical shape, derived from the exact complete planned neighborhood,
        // not arbitrary readback. Update only the 127 connected vanilla boundary walls.
        List<BlockPos> walls=new ArrayList<>();for(var e:fixed.entrySet())if(e.getValue().is(Blocks.STONE_BRICK_WALL))walls.add(e.getKey());
        need(walls.size()==127);family="wall";operation="canonical";
        for(BlockPos p:walls){
            BlockState initial=Blocks.STONE_BRICK_WALL.defaultBlockState();
            need(level.getBlockState(p).is(Blocks.STONE_BRICK_WALL));
            BlockState resolved=Block.updateFromNeighbourShapes(initial,level,p);
            need(resolved.is(Blocks.STONE_BRICK_WALL)&&!resolved.getValue(BlockStateProperties.WATERLOGGED));
            if(!level.getBlockState(p).equals(resolved))need(level.setBlock(p,resolved,Block.UPDATE_ALL));
        }
        // Fresh second derivation after all native connections are present. No repair loop.
        for(BlockPos p:walls){
            BlockState resolved=Block.updateFromNeighbourShapes(Blocks.STONE_BRICK_WALL.defaultBlockState(),level,p);
            need(resolved.is(Blocks.STONE_BRICK_WALL)&&!resolved.getValue(BlockStateProperties.WATERLOGGED)
                &&level.getBlockState(p).equals(resolved));fixed.put(p,resolved);completed++;
        }
    }
    private static void verifyHullShape(){
        // Only observe each exact authored dry hull state under its complete neighborhood.
        // Never learn expected mod state by copying readback or replace a divergent pipe/door.
        for(Cell c:HULL)if(!motor(c)){
            BlockState planned=state(c.state);family=familyOf(planned);operation="canonical";
            need(level.getBlockState(c.pos()).equals(planned));
            need(Block.updateFromNeighbourShapes(planned,level,c.pos()).equals(planned));completed++;
        }
    }
    private static void put(BlockPos p,BlockState wanted){
        family=familyOf(wanted);operation="pre_air";need(level.getBlockState(p).isAir());operation="set";
        need(level.setBlock(p,wanted,Block.UPDATE_CLIENTS));operation="readback";need(level.getBlockState(p).equals(wanted));completed++;
    }
    private static boolean mod(String id,String version){return ModList.get().getModContainerById(id).map(m->m.getModInfo().getVersion().toString().equals(version)).orElse(false);}
    private static void guardServer(){
        need(server!=null&&level!=null&&server.isSameThread()&&server.usesAuthentication()&&level.dimension().equals(Level.OVERWORLD));
        var p=server.getProperties();var players=server.getPlayerList();
        need(WORLD.equals(p.levelName)&&p.serverPort==0&&"127.0.0.1".equals(p.serverIp)&&"127.0.0.1".equals(server.getLocalIp())
             &&!p.enableRcon&&!p.enableQuery&&!p.enableStatus&&!p.enableJmxMonitoring&&p.enforceWhitelist&&players.isUsingWhitelist()
             &&players.getOps().getUserList().length==0&&players.getWhiteListNames().length==0&&p.maxPlayers==1
             &&level.getSeed()==SEED&&level.getChunkSource().getGenerator() instanceof FlatLevelSource&&level.getForcedChunks().isEmpty()
             &&server.getDefaultGameType()==GameType.CREATIVE
             &&!Boolean.getBoolean("neoforge.gameTestServer")&&!Boolean.getBoolean("neoforge.enableGameTest")
             &&mod("minecraft","1.21.1")&&mod("neoforge","21.1.268")&&mod("create","6.0.10")&&mod("sable","2.0.6")
             &&mod("aeronautics_bundled","1.3.3")&&mod("create_submarine","3.4.8")&&mod("create_high_seas","0.1.2")
             &&mod("tlc_sub415_station_host","0.1.0")&&!ModList.get().isLoaded("tlc_gametest")
             &&!ModList.get().isLoaded("tlc_atlas")&&!ModList.get().isLoaded("tlc_expedition")&&!ModList.get().isLoaded("sodium"));
    }
    private static void noActors(){
        need(server.getPlayerList().getPlayerCount()==0&&level.players().isEmpty()&&level.getEntities((Entity)null,new AABB(-23,-49,-32,23,-25,18)).isEmpty());
    }
    private static boolean liveChunks(){
        if(held.size()!=16)return false;
        for(var c:held)if(level.getChunkSource().getChunkNow(c.x,c.z)==null||!level.getChunkSource().isPositionTicking(c.toLong()))return false;
        return true;
    }
    private static void release(){
        if(released)return;released=true;
        for(var c:held)level.getChunkSource().removeRegionTicket(T,c,2,c,false);
        held.clear();
    }
    private static String exact(Path p,int limit)throws java.io.IOException{
        need(p.toRealPath().equals(p)&&Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS)&&Files.size(p)<=limit);
        try(var in=Files.newInputStream(p,LinkOption.NOFOLLOW_LINKS)){byte[] b=in.readNBytes(limit+1);need(b.length<=limit);return new String(b,StandardCharsets.US_ASCII);}
    }
    private static void journal(Path p,String value)throws java.io.IOException{
        Files.writeString(p,value,StandardCharsets.US_ASCII,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS);
        try(var f=FileChannel.open(p,StandardOpenOption.WRITE)){f.force(true);}
        try(var f=FileChannel.open(root,StandardOpenOption.READ)){f.force(true);}
    }
    private static void stopping(ServerStoppingEvent e){if(e.getServer()==server&&scoped)release();}
    private static void exactAir(BlockPos p){need(level.getBlockState(p).isAir()&&level.getBlockEntity(p)==null);}
    // The same exact-air predicate, with bounded diagnostic enums only.
    private static void witnessedAir(BlockPos p,String gate){
        family="none";operation=gate+"_air";
        BlockState observed=level.getBlockState(p);
        if(!observed.isAir()){
            operation=gate+(observed.is(Blocks.WATER)?"_water":observed.is(Blocks.LAVA)?"_lava":"_other");
            need(false);
        }
        operation=gate+"_be";need(level.getBlockEntity(p)==null);
    }
    private static boolean motor(Cell c){return c.state.startsWith("create:creative_motor[");}
    private static void buildMaps(){
        for(Box b:STATIC)for(int x=b.x0;x<=b.x1;x++)for(int y=b.y0;y<=b.y1;y++)for(int z=b.z0;z<=b.z1;z++)
            fixed.put(new BlockPos(x,y,z),state(b.state));
        for(int x=-16;x<=16;x++)for(int y=-47;y<=-32;y++)for(int z=-16;z<=16;z++){
            BlockPos p=new BlockPos(x,y,z);BlockState s=fixed.get(p);
            if(s==null)water.add(p);else if(s.is(Blocks.LADDER))ladderWet.add(p);
        }
        need(fixed.size()==4117&&water.size()==17383&&ladderWet.size()==32&&HULL.length==203&&BOARDS.length==4);
        Set<BlockPos> hull=new HashSet<>();for(Cell c:HULL)need(hull.add(c.pos())&&!fixed.containsKey(c.pos()));
        for(Board b:BOARDS)need(!fixed.containsKey(b.pos())&&!hull.contains(b.pos())&&fixed.get(b.pos().below()).is(Blocks.STONE_BRICKS));
    }
    private static void dryRing(){
        for(int y=-47;y<=-32;y++)for(int x=-18;x<=18;x++)for(int z=-18;z<=18;z++){
            if(Math.abs(x)!=18&&Math.abs(z)!=18)continue;
            BlockPos p=new BlockPos(x,y,z);if(!fixed.containsKey(p))witnessedAir(p,"ring");
        }
    }
    private static void exactSource(boolean motors){
        for(Cell c:HULL){family=familyOf(state(c.state));operation="source_readback";
            if(!motors&&motor(c)){operation="motor_absent";exactAir(c.pos());continue;}
            need(level.getBlockState(c.pos()).equals(state(c.state)));}
    }
    private static void exactFixed(boolean wet){
        for(var e:fixed.entrySet()){
            BlockState s=e.getValue();if(wet&&ladderWet.contains(e.getKey()))s=s.setValue(BlockStateProperties.WATERLOGGED,true);
            family=familyOf(s);operation="fixed_readback";need(level.getBlockState(e.getKey()).equals(s));
        }
        family="sign";operation="sign_readback";
        for(Board b:BOARDS){
            need(level.getBlockEntity(b.pos()) instanceof SignBlockEntity);
            SignBlockEntity sign=(SignBlockEntity)level.getBlockEntity(b.pos());
            for(int i=0;i<4;i++)need(sign.getFrontText().getMessage(i,false).getString().equals(b.lines[i]));
        }
        witnessedAir(new BlockPos(4,-31,-28),"reset");
    }
    private static void installBoard(Board b){
        putFixture(b.pos(),state("minecraft:oak_sign[rotation=0,waterlogged=false]"));
        operation="sign_be";need(level.getBlockEntity(b.pos()) instanceof SignBlockEntity);
        SignBlockEntity sign=(SignBlockEntity)level.getBlockEntity(b.pos());
        var text=sign.getFrontText();for(int i=0;i<4;i++)text=text.setMessage(i,Component.literal(b.lines[i]));
        operation="sign_text";sign.setText(text,true);sign.setChanged();
        for(int i=0;i<4;i++)need(sign.getFrontText().getMessage(i,false).getString().equals(b.lines[i]));
    }
    private static void notifyCells(boolean motors){
        for(Cell c:HULL)if(motors||!motor(c)){
            family=familyOf(level.getBlockState(c.pos()));operation="notify";
            level.updateNeighborsAt(c.pos(),level.getBlockState(c.pos()).getBlock());completed++;
        }
    }
    private static BlockPos at(BlockPos base,int x,int y,int z){return base.offset(x,y,z);}
    private static BlockEntity entity(BlockPos p,String id,String name){
        need(level.getBlockState(p).is(state(id).getBlock()));
        BlockEntity b=level.getBlockEntity(p);need(b!=null&&b.getClass().getSimpleName().equals(name)
           &&b.getClass().getName().startsWith("com.maxenonyme.createsubmarine."));
        return b;
    }
    private static double number(Object b,String method,Class<?> result) throws Throwable{
        Object v=MethodHandles.publicLookup().findVirtual(b.getClass(),method,MethodType.methodType(result)).invoke(b);
        need(v instanceof Number);double n=((Number)v).doubleValue();need(Double.isFinite(n));return n;
    }
    private static void authorPanelTarget() throws Throwable{
        family="panel";operation="panel_author_target";
        var panel=entity(at(ANCHOR,1,2,-2),"create_submarine:command_sub[facing=south]","CommandSubBlockEntity");
        // Exact Deep Seas 3.4.8 stock defaults target=20, speed mode=1
        // (.66 preset), autopilot false; pump demand is distinct from preset.
        // Set only the authored zero-target configuration via native save/read,
        // before any tick/assembly, never invoke player apply() or fake an actor.
        need(number(panel,"activeTarget",int.class)==20&&number(panel,"pumpCommand",int.class)==0
             &&number(panel,"pumpRate",float.class)==(double)0.66f);
        var tag=panel.saveWithoutMetadata(level.registryAccess());
        need(tag.getInt("TargetDepth")==20&&tag.getInt("SpeedMode")==1&&!tag.getBoolean("Autopilot"));
        tag.putInt("TargetDepth",0);
        panel.loadWithComponents(tag,level.registryAccess());panel.setChanged();
        need(number(panel,"activeTarget",int.class)==0&&number(panel,"pumpCommand",int.class)==0
             &&number(panel,"pumpRate",float.class)==(double)0.66f);
    }
    private static void stopped(BlockPos base,boolean motors) throws Throwable{
        stopped(base,motors,true);
    }
    private static boolean stopped(BlockPos base,boolean motors,boolean requireMotorNetwork) throws Throwable{
        boolean networkReady=true;
        for(int side:new int[]{-1,1}){
            BlockPos pump=at(base,2*side,1,-1),tank=at(base,2*side,1,1),cog=at(base,side,1,-1);
            family="pump";operation="pump_be";BlockEntity p=entity(pump,"create_submarine:pump_controller[facing=south,seized=false]","PumpControllerBlockEntity");
            family="tank";operation="tank_be";BlockEntity t=entity(tank,"create_submarine:ballast_tank[bottom=true,top=true]","BallastTankBlockEntity");
            family="pump";operation="pump_zero";need(number(p,"getSpeed",float.class)==0);
            family="tank";operation="tank_zero";need(number(t,"getClusterTotalAmount",int.class)==0);
            operation="tank_capacity";need(number(t,"getClusterTotalCapacity",int.class)>0);
            family="cog";operation="cog_zero";need(level.getBlockState(cog).is(state("create:cogwheel[axis=z]").getBlock()));
            need(number(level.getBlockEntity(cog),"getSpeed",float.class)==0);
            family="clutch";operation="clutch_powered";for(BlockPos cl:new BlockPos[]{at(base,side,1,0),at(base,2*side,2,1)}){
                need(level.getBlockState(cl).is(state("create:clutch[axis=z,powered=true]").getBlock())
                     &&level.getBlockState(cl).getValue(BlockStateProperties.POWERED));
                // The clutch itself may report input-side rotation; inspect, do not infer downstream motion.
                number(level.getBlockEntity(cl),"getSpeed",float.class);
            }
            family="lever";operation="lever_powered";for(BlockPos lever:new BlockPos[]{at(base,side,2,0),at(base,2*side,3,1)}){
                need(level.getBlockState(lever).is(Blocks.LEVER)&&level.getBlockState(lever).getValue(BlockStateProperties.POWERED));
            }
            family="prop";operation="prop_zero";BlockEntity prop=entity(at(base,2*side,2,4),"create_submarine:submarine_propeller[facing=south,reversed=false]","SubmarinePropellerBlockEntity");
            need(number(prop,"getThrust",double.class)==0&&call(prop,"isActive") instanceof Boolean);
            family="gearshift";operation="shaft_zero";for(BlockPos cp:new BlockPos[]{at(base,2*side,2,2),at(base,2*side,2,3)})
                need(number(level.getBlockEntity(cp),"getSpeed",float.class)==0);
            family="motor";operation="motor_generated";if(motors)for(BlockPos mp:new BlockPos[]{at(base,side,1,1),at(base,2*side,2,0)}){
                need(level.getBlockState(mp).is(state("create:creative_motor[facing=north]").getBlock()));
                need(Math.abs(number(level.getBlockEntity(mp),"getGeneratedSpeed",float.class))>0);
                operation="motor_network";
                boolean active=Math.abs(number(level.getBlockEntity(mp),"getSpeed",float.class))>0;
                networkReady &= active;
                if(requireMotorNetwork)need(active);
                operation="motor_generated";
            }
        }
        family="panel";operation="panel_target";var panel=entity(at(base,1,2,-2),"create_submarine:command_sub[facing=south]","CommandSubBlockEntity");
        // Read only; never use apply(), forged payload, fake actor or target setter.
        need(number(panel,"activeTarget",int.class)==0);
        operation="panel_command";need(number(panel,"pumpCommand",int.class)==0);
        operation="panel_rate";need(number(panel,"pumpRate",float.class)==(double)0.66f);
        return networkReady;
    }
    private static void lookupContainer() throws Throwable{
        var lookup=MethodHandles.publicLookup();Class<?> base=Class.forName(SABLE+"api.sublevel.SubLevelContainer");
        Class<?> type=Class.forName(SABLE+"api.sublevel.ServerSubLevelContainer");
        container=lookup.findStatic(base,"getContainer",MethodType.methodType(type,ServerLevel.class)).invoke(level);
        loads=lookup.findVirtual(base,"getAllSubLevels",MethodType.methodType(List.class));
        occupied=lookup.findVirtual(base,"getOccupancy",MethodType.methodType(BitSet.class));
        need(container!=null&&lookup.findVirtual(type,"getLevel",MethodType.methodType(ServerLevel.class)).invoke(container)==level);
    }
    private static void freshContainer() throws Throwable{
        lookupContainer();
        need(((List<?>)loads.invoke(container)).isEmpty()&&((BitSet)occupied.invoke(container)).cardinality()==0);
    }
    private static boolean coldBody() throws Throwable{
        lookupContainer();
        List<?> bodies=(List<?>)loads.invoke(container);
        int occupancy=((BitSet)occupied.invoke(container)).cardinality();
        need(bodies.size()<=1&&occupancy==1);
        if(bodies.isEmpty())return false;
        body=bodies.getFirst();need(body.getClass().getName().equals(SABLE+"sublevel.ServerSubLevel"));
        identity=(UUID)call(body,"getUniqueId");need(expectedCold.equals(identity));
        center=(BlockPos)call(call(body,"getPlot"),"getCenterBlock");need(!center.equals(ANCHOR));identity();
        Class<?> pose=Class.forName(SABLE+"companion.math.Pose3dc");
        transform=MethodHandles.publicLookup().findVirtual(pose,"transformPosition",MethodType.methodType(Vec3.class,Vec3.class));
        inverse=MethodHandles.publicLookup().findVirtual(pose,"transformPositionInverse",MethodType.methodType(Vec3.class,Vec3.class));
        return true;
    }
    // Deep Seas 3.4.8 mixes LevelChunk.getBlockState: a recognized sealed
    // cabin's real water may be exposed as AIR. Read storage directly from
    // an already loaded section (same read path as its realBlockState).
    private static BlockState stored(BlockPos p){
        var chunk=level.getChunkSource().getChunkNow(p.getX()>>4,p.getZ()>>4);
        need(chunk!=null);int index=chunk.getSectionIndex(p.getY());
        var sections=chunk.getSections();need(index>=0&&index<sections.length);
        var section=sections[index];need(section!=null);
        return section.getBlockState(p.getX()&15,p.getY()&15,p.getZ()&15);
    }
    private static void storedWater(BlockPos p) throws Throwable{
        family="water";operation="storage_water_read";
        BlockState actual=stored(p);
        if(!actual.is(Blocks.WATER)){
            operation=actual.isAir()?"storage_water_air":actual.is(Blocks.LAVA)?"storage_water_lava":"storage_water_other";
            need(false);
        }
        operation="storage_water_projection";
        BlockState projected=level.getBlockState(p);
        if(projected.is(Blocks.WATER))return;
        need(projected.isAir());
        operation="storage_water_sealed_identity";need(identity!=null);
        if(sealedAt==null){
            Class<?> tracker=Class.forName("com.maxenonyme.createsubmarine.submarine.compartment.CompartmentTracker");
            sealedAt=MethodHandles.publicLookup().findStatic(tracker,"findSealedSublevel",
                MethodType.methodType(UUID.class,Level.class,BlockPos.class));
        }
        // AIR is acceptable only as this body's native projection, never as
        // physical missing water. No tellTruth or global/threadlocal change.
        need(identity.equals(sealedAt.invoke(level,p)));
    }
    private static void basinWater() throws Throwable{
        int count=0;for(BlockPos p:water){storedWater(p);count++;}
        operation="storage_water_count";need(count==17383);
    }
    private static void coldFixed() throws Throwable{
        // Read-only canonical derivation, unlike the authored dry wall update.
        family="wall";operation="cold_wall_shape";
        for(var e:fixed.entrySet())if(e.getValue().is(Blocks.STONE_BRICK_WALL)){
            BlockState expected=Block.updateFromNeighbourShapes(Blocks.STONE_BRICK_WALL.defaultBlockState(),level,e.getKey());
            need(expected.is(Blocks.STONE_BRICK_WALL)&&!expected.getValue(BlockStateProperties.WATERLOGGED));
            e.setValue(expected);
        }
        exactFixed(true);dryRing();
        basinWater();
    }
    private static void identity() throws Throwable{
        need(((List<?>)loads.invoke(container)).size()==1&&((List<?>)loads.invoke(container)).get(0)==body
             &&((BitSet)occupied.invoke(container)).cardinality()==1&&identity.equals(call(body,"getUniqueId"))
             &&Boolean.FALSE.equals(call(body,"isRemoved"))&&level==call(body,"getLevel")
             &&center.equals(call(call(body,"getPlot"),"getCenterBlock")));
    }
    private static void assemble() throws Throwable{
        freshContainer();List<BlockPos> cells=Arrays.stream(HULL).map(Cell::pos).toList();
        Class<?> bci=Class.forName(SABLE+"companion.math.BoundingBox3ic");
        Object area=Class.forName(SABLE+"companion.math.BoundingBox3i")
            .getConstructor(int.class,int.class,int.class,int.class,int.class,int.class)
            .newInstance(-3,-32,-13,3,-28,-6);
        body=Class.forName(SABLE+"api.SubLevelAssemblyHelper").getMethod("assembleBlocks",ServerLevel.class,BlockPos.class,Iterable.class,bci)
            .invoke(null,level,ANCHOR,cells,area);
        need(body!=null&&body.getClass().getName().equals(SABLE+"sublevel.ServerSubLevel"));
        identity=(UUID)call(body,"getUniqueId");center=(BlockPos)call(call(body,"getPlot"),"getCenterBlock");
        need(identity!=null&&!center.equals(ANCHOR));identity();
        Class<?> pose=Class.forName(SABLE+"companion.math.Pose3dc");
        transform=MethodHandles.publicLookup().findVirtual(pose,"transformPosition",MethodType.methodType(Vec3.class,Vec3.class));
        inverse=MethodHandles.publicLookup().findVirtual(pose,"transformPositionInverse",MethodType.methodType(Vec3.class,Vec3.class));
        for(Cell c:HULL)exactAir(c.pos());
        // Sable just reconstructed moved BEs; Create motor initialization
        // and network attachment run on native ticks. Keep every downstream
        // zero/interlock and generated output gate, but never claim mapped
        // network readiness before the later bounded wet tick witness.
        mappedCorners(true);stopped(center,true,false);
    }
    private static void mappedCorners(boolean initial) throws Throwable{
        family="none";operation="mapped_identity";identity();operation="mapped_pose";Object pose=call(body,"logicalPose");int count=0;
        for(Cell c:HULL){
            operation="mapped_cell";BlockPos local=center.offset(c.pos().subtract(ANCHOR));need(level.getBlockState(local).equals(state(c.state)));operation="mapped_corner";
            for(int x=0;x<=1;x++)for(int y=0;y<=1;y++)for(int z=0;z<=1;z++){
                Vec3 l=new Vec3(local.getX()+x,local.getY()+y,local.getZ()+z);
                Vec3 w=(Vec3)transform.invoke(pose,l);
                need(Double.isFinite(w.x)&&Double.isFinite(w.y)&&Double.isFinite(w.z));
                need(w.x>=-15&&w.x<=16&&w.z>=-15&&w.z<=16&&w.y>=-47.05&&w.y<=-25);
                if(initial)need(w.distanceTo(new Vec3(c.x+x,c.y+y,c.z+z))<=0.005
                    &&((Vec3)inverse.invoke(pose,w)).distanceTo(l)<=0.005);
                count++;
            }
        }
        operation="mapped_count";need(count==1624);
    }
    private static void fill() throws Throwable {
        // Same host tick as assembly; no unsupported dry body dwell. No forced position.
        exactFixed(false);
        for(BlockPos p:water)exactAir(p);
        for(BlockPos p:ladderWet)need(level.getBlockState(p).equals(fixed.get(p)));
        for(BlockPos p:water)put(p,Blocks.WATER.defaultBlockState());
        for(BlockPos p:ladderWet){
            BlockState wet=fixed.get(p).setValue(BlockStateProperties.WATERLOGGED,true);
            need(level.setBlock(p,wet,Block.UPDATE_ALL));need(level.getBlockState(p).equals(wet));
        }
        basinWater();
        exactFixed(true);dryRing();
    }
    private static void refuse(Throwable t){
        if(t instanceof VirtualMachineError v)throw v;if(t instanceof ThreadDeath d)throw d;
        System.out.println("TLC_SUB415_STATION_REFUSED stage="+stage+" family="+family+" op="+operation+" completed="+completed); phase=-1;
        if(server!=null){if(scoped)release();server.halt(false);}
    }
    private static void onStart(ServerStartedEvent event){
        if(!Boolean.getBoolean(P+"armed"))return;
        try{
            stage="host_guard";need(server==null&&event.getServer() instanceof DedicatedServer);
            server=(DedicatedServer)event.getServer();level=server.overworld();guardServer();noActors();
            nonce=System.getProperty(P+"nonce","");root=Path.of(System.getProperty(P+"root",""));
            need(nonce.matches("[0-9a-f]{32}")&&root.isAbsolute()&&root.normalize().equals(root)&&root.toRealPath().equals(root)
                 &&root.getFileName().toString().equals(WORLD+"-"+nonce)&&Path.of(".").toRealPath().equals(root));
            Path w=root.resolve(WORLD);need(w.toRealPath().equals(w)&&server.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize().equals(w));
            cold=Boolean.getBoolean(P+"cold");
            Path seal=root.resolve(".tlc-sub415-source-seal"),attempt=root.resolve(".tlc-sub415-attempt");
            if(cold){
                String receipt=exact(root.resolve(".tlc-sub415-expected-identity"),100);
                need(receipt.matches("TLC_SUB415_IDENTITY_V1\\n[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\\n"));
                expectedCold=UUID.fromString(receipt.split("\n")[1]);
            }else need(!Files.exists(root.resolve(".tlc-sub415-expected-identity"),LinkOption.NOFOLLOW_LINKS));
            need(exact(seal,160).equals(SEAL+nonce+"\n")&&!Files.exists(attempt,LinkOption.NOFOLLOW_LINKS));
            buildMaps();if(cold)lookupContainer();else freshContainer();scoped=true;
            // Consume exact attempt durably BEFORE even requesting fresh region tickets.
            journal(attempt,"TLC_SUB415_STATION_ATTEMPT_V1\n"+nonce+"\n");
            for(int x=-2;x<=1;x++)for(int z=-2;z<=1;z++)held.add(new ChunkPos(x,z));
            need(held.size()==16);
            for(var c:held)level.getChunkSource().addRegionTicket(T,c,2,c,false);
            phase=cold?5:4;elapsed=0;waitStart=level.getGameTime();lastTick=Long.MIN_VALUE;
            System.out.println(cold?"TLC_SUB415_COLD_ARMED tickets=16 players=0":"TLC_SUB415_HOST_ARMED tickets=16 players=0");
        }catch(Throwable failure){refuse(failure);}
    }
    private static void installDry() throws Throwable{
        begin("dry_preflight");dryRing();
        for(BlockPos p:fixed.keySet())exactAir(p);for(BlockPos p:water)exactAir(p);
        for(Cell c:HULL)exactAir(c.pos());for(Board b:BOARDS){exactAir(b.pos());exactAir(b.pos().above());}
        for(BlockPos p:List.of(new BlockPos(0,-31,-28),new BlockPos(0,-30,-28),new BlockPos(0,-31,-14),new BlockPos(0,-30,-14),new BlockPos(4,-31,-28)))exactAir(p);
        begin("dry_static_write");for(var e:fixed.entrySet())putFixture(e.getKey(),e.getValue());need(completed==4117);
        begin("dry_static_shape");resolveWalls();need(completed==127);
        begin("dry_sign_write");for(Board b:BOARDS)installBoard(b);need(completed==4);
        begin("dry_hull_write");for(Cell c:Arrays.stream(HULL).sorted(Comparator.comparingInt(Cell::y)).toList())if(!motor(c))putFixture(c.pos(),state(c.state));need(completed==199);
        begin("dry_hull_shape");verifyHullShape();need(completed==199);
        begin("dry_panel_setup");authorPanelTarget();
        begin("dry_neighbor_notify");notifyCells(false);need(completed==199);phase=1;elapsed=0;
    }
    private static void tick(ServerTickEvent.Post event){
        if(phase<=0||!scoped)return;
        try{
            need(event.getServer()==server);guardServer();noActors();long now=level.getGameTime();
            need(lastTick==Long.MIN_VALUE?(now>=waitStart&&now<=waitStart+1):now==lastTick+1);lastTick=now;
            if(phase==5){
                begin("cold_chunk_wait");need(now-waitStart<=200);
                if(!liveChunks()||!coldBody())return;
                begin("cold_geometry");coldFixed();
                for(Cell c:HULL){
                    if(water.contains(c.pos()))storedWater(c.pos());
                    else {
                        family="none";operation="cold_source_storage_air";need(stored(c.pos()).isAir());
                        witnessedAir(c.pos(),"cold_source_aircell");
                    }
                }
                mappedCorners(false);stopped(center,true,false);
                System.out.println("TLC_SUB415_COLD_BODY_PASS cells=203 same_uuid=1 corners=1624 water=17383");
                phase=6;elapsed=0;return;
            }
            if(phase==6){
                need(liveChunks());elapsed++;
                begin("cold_motor_warm");identity();mappedCorners(false);coldFixed();
                if(stopped(center,true,false)){
                    System.out.println("TLC_SUB415_COLD_MOTORS_READY motors=4 generated_nonzero=1 network_nonzero=1 downstream_zero=1");
                    phase=7;elapsed=0;
                }else{family="motor";operation="motor_network_warm";need(elapsed<40);}
                return;
            }
            if(phase==7){
                need(liveChunks());elapsed++;
                begin("cold_observation");identity();mappedCorners(false);coldFixed();stopped(center,true);
                if(elapsed==21){
                    System.out.println("TLC_SUB415_COLD_PASS samples=21 same_uuid=1 corners=1624 storage_water=17383 players=0 dive=0 player_ready=0 reset=0");
                    phase=0;release();server.halt(false);
                }
                return;
            }
            if(phase==4){stage="chunk_wait";if(!liveChunks()){need(now-waitStart<=200);return;}freshContainer();installDry();return;}
            need(liveChunks());elapsed++;
            if(phase==1&&elapsed==40){
                begin("dry_no_motor");exactFixed(false);exactSource(false);stopped(ANCHOR,false);
                System.out.println("TLC_SUB415_DRY_NO_MOTOR_PASS static=4117 hull=199 signs=4 pumps=2 tanks=2 target_zero=1");
                begin("dry_motor_install");for(Cell c:HULL)if(motor(c))put(c.pos(),state(c.state));
                notifyCells(true);phase=2;elapsed=0;
            }else if(phase==2&&elapsed==40){
                begin("dry_motor_stop");exactSource(true);stopped(ANCHOR,true);
                System.out.println("TLC_SUB415_DRY_MOTOR_STOP_PASS hull=203 motors=4 pump_rpm_zero=1 prop_thrust_zero=1");
                begin("assembly");assemble();System.out.println("TLC_SUB415_ASSEMBLY_PASS cells=203 corners=1624 same_uuid=1");
                begin("wet_install");fill();System.out.println("TLC_SUB415_WET_INSTALL_PASS water=17383 wet_ladders=32");
                phase=3;elapsed=0;mappedMotorReady=false;
            }else if(phase==3){
                if(!mappedMotorReady){
                    begin("wet_motor_warm");identity();mappedCorners(false);
                    boolean active=stopped(center,true,false);exactFixed(true);dryRing();
                    if(active){
                        mappedMotorReady=true;elapsed=0;
                        System.out.println("TLC_SUB415_MAPPED_MOTORS_READY motors=4 generated_nonzero=1 network_nonzero=1 downstream_zero=1");
                    }else{
                        family="motor";operation="motor_network_warm";need(elapsed<40);
                    }
                    return;
                }
                begin("wet_observation");identity();mappedCorners(false);stopped(center,true);exactFixed(true);dryRing();basinWater();
                if(elapsed==21){
                    journal(root.resolve(".tlc-sub415-identity"),"TLC_SUB415_IDENTITY_V1\n"+identity+"\n");
                    System.out.println("TLC_SUB415_STATION_SETUP_ONLY_PASS samples=21 same_uuid=1 corners=1624 storage_water=17383 players=0 dive=0 player_ready=0 reset=0");
                    phase=0;release();server.halt(false);
                }
            }
        }catch(Throwable failure){refuse(failure);}
    }
}
