package fr.tlc.unified;

import java.lang.invoke.*;
import java.nio.file.*;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.SignBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.Property;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/** Closed-only translation of exact #415 stock fixture. No player authority. */
final class SubmarineStockStation {
    private static final String SABLE="dev.ryanhcode.sable.";
    private static final int DX=1792,DZ=-1024;
    private static BlockPos world(int x,int y,int z){return new BlockPos(DX+x,y,DZ+z);}
    private static final BlockPos ANCHOR=world(0,-32,-10);
    private record Box(int x0,int y0,int z0,int x1,int y1,int z1,String state) {}
    private record Cell(int x,int y,int z,String state) { BlockPos pos(){return world(x,y,z);} }
    private record Board(int x,int y,int z,String[] lines) { BlockPos pos(){return world(x,y,z);} }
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

    private final Map<BlockPos,BlockState> fixed=new LinkedHashMap<>();
    private final Set<BlockPos> water=new LinkedHashSet<>(), ladderWet=new LinkedHashSet<>();
    private final ServerLevel level;
    private final SableLedger ledger;
    private final NavalStockStation naval;
    private final Path receipt;
    private Object body;
    private UUID identity;
    private int slot,phase,elapsed,completed;
    private BlockPos center;
    private MethodHandle transform,inverse,sealedAt;
    private String stage="inactive",family="none",operation="phase";
    private boolean mappedMotorReady;
    SubmarineStockStation(ServerLevel level,Path root,SableLedger ledger,NavalStockStation naval){
        this.level=level;this.ledger=ledger;this.naval=naval;this.receipt=root.resolve(".sub415-stock");
    }
    @FunctionalInterface private interface NativeCall {void run()throws Throwable;}
    private void guarded(NativeCall call)throws Exception{
        try{call.run();}catch(VirtualMachineError|ThreadDeath fatal){throw fatal;}
        catch(Throwable failure){throw new IllegalStateException("sub415 "+stage, failure);}
    }
    void begin()throws Exception{guarded(this::beginNative);}
    void tickSeed()throws Exception{guarded(this::tickSeedNative);}
    void tickCold()throws Exception{guarded(this::tickColdNative);}
    void verify()throws Exception{guarded(this::verifyNative);}
    boolean begun(){return phase!=0;}
    boolean ready(){return phase==8;}
    String gate(){return stage;}
    private void noActors(){
        need(level.getServer().isSameThread()&&level.players().isEmpty()&&level.getServer().getPlayerList().getPlayers().isEmpty()
            &&level.getEntities((Entity)null,new AABB(DX-23,-49,DZ-32,DX+23,-25,DZ+18)).isEmpty());
    }
    private void identity()throws Throwable{
        need(body==ledger.body(identity)&&identity.equals(call(body,"getUniqueId"))
            &&Boolean.FALSE.equals(call(body,"isRemoved"))&&level==call(body,"getLevel")
            &&center.equals(call(call(body,"getPlot"),"getCenterBlock")));
    }
    private void readBody()throws Throwable{
        body=ledger.body(identity);need(body.getClass().getName().equals(SABLE+"sublevel.ServerSubLevel"));
        center=(BlockPos)call(call(body,"getPlot"),"getCenterBlock");need(!center.equals(ANCHOR));identity();
        Class<?> pose=Class.forName(SABLE+"companion.math.Pose3dc");
        transform=MethodHandles.publicLookup().findVirtual(pose,"transformPosition",MethodType.methodType(Vec3.class,Vec3.class));
        inverse=MethodHandles.publicLookup().findVirtual(pose,"transformPositionInverse",MethodType.methodType(Vec3.class,Vec3.class));
    }
    private void beginNative()throws Throwable{
        noActors();need(phase==0&&naval.ready()&&!Files.exists(receipt,LinkOption.NOFOLLOW_LINKS));
        ledger.verify();buildMaps();installDry();
    }
    void cold()throws Exception{
        need(phase==0&&Files.isRegularFile(receipt,LinkOption.NOFOLLOW_LINKS)&&receipt.toRealPath().equals(receipt)&&Files.size(receipt)<=64);
        String raw=Files.readString(receipt,StandardCharsets.US_ASCII);String[] p=raw.split("\n",-1);
        need(p.length==3&&p[2].isEmpty());identity=UUID.fromString(p[0]);slot=Integer.parseInt(p[1]);need(raw.equals(identity+"\n"+slot+"\n"));
        ledger.bind(identity,slot);buildMaps();phase=5;
    }
    private void tickColdNative()throws Throwable{
        noActors();need(phase>=5&&phase<=7);
        if(phase==5){
            begin("cold_geometry");readBody();coldFixed();
            for(Cell c:HULL){if(water.contains(c.pos()))storedWater(c.pos());else{need(stored(c.pos()).isAir());witnessedAir(c.pos(),"cold_source_aircell");}}
            mappedCorners(false);stopped(center,true,false);
            phase=6;elapsed=0;return;
        }
        elapsed++;begin(phase==6?"cold_motor_warm":"cold_observation");
        identity();mappedCorners(false);coldFixed();
        if(phase==6){
            if(stopped(center,true,false)){
                phase=7;elapsed=0;
            }else need(elapsed<40);
        }else{
            stopped(center,true);
            if(elapsed==21){phase=8;}
        }
    }
    private void tickSeedNative()throws Throwable{
        noActors();need(phase>=1&&phase<=3);elapsed++;
        if(phase==1&&elapsed==40){
            begin("dry_no_motor");exactFixed(false);exactSource(false);stopped(ANCHOR,false);
            begin("dry_motor_install");for(Cell c:HULL)if(motor(c))put(c.pos(),state(c.state));
            notifyCells(true);phase=2;elapsed=0;
        }else if(phase==2&&elapsed==40){
            begin("dry_motor_stop");exactSource(true);stopped(ANCHOR,true);
            begin("assembly");assemble();
            begin("wet_install");fill();
            phase=3;elapsed=0;
        }else if(phase==3){
            if(!mappedMotorReady){
                begin("wet_motor_warm");identity();mappedCorners(false);
                boolean active=stopped(center,true,false);exactFixed(true);dryRing();
                if(active){mappedMotorReady=true;elapsed=0;}
                else need(elapsed<40);return;
            }
            begin("wet_observation");identity();mappedCorners(false);stopped(center,true);exactFixed(true);dryRing();basinWater();
            if(elapsed==21){
                Files.writeString(receipt,identity+"\n"+slot+"\n",StandardCharsets.US_ASCII,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS);
                try(var f=FileChannel.open(receipt,StandardOpenOption.WRITE)){f.force(true);}
                try(var f=FileChannel.open(receipt.getParent(),StandardOpenOption.READ)){f.force(true);}
                phase=8;
            }
        }
    }
    private void verifyNative()throws Throwable{
        noActors();need(ready());identity();mappedCorners(false);stopped(center,true);exactFixed(true);dryRing();basinWater();
    }
    private void need(boolean b){if(!b)throw new IllegalStateException("guard refused");}
    private Object call(Object o,String n) throws ReflectiveOperationException{return o.getClass().getMethod(n).invoke(o);}
    private <T extends Comparable<T>> BlockState property(BlockState s,Property<T> p,String v){return s.setValue(p,p.getValue(v).orElseThrow());}
    private BlockState state(String text){
        int i=text.indexOf('[');ResourceLocation id=ResourceLocation.parse(i<0?text:text.substring(0,i));
        Block b=BuiltInRegistries.BLOCK.get(id);need(BuiltInRegistries.BLOCK.getKey(b).equals(id));
        BlockState s=b.defaultBlockState();
        if(i>=0)for(String spec:text.substring(i+1,text.length()-1).split(",")){
            String[] pair=spec.split("=");Property<?> p=b.getStateDefinition().getProperty(pair[0]);need(p!=null);s=property(s,p,pair[1]);
        }
        return s;
    }
    private void begin(String name){stage=name;family="none";operation="phase";completed=0;}
    private String familyOf(BlockState s){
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
    private void putFixture(BlockPos p,BlockState wanted){
        family=familyOf(wanted);operation="pre_air";exactAir(p);operation="set";
        need(level.setBlock(p,wanted,Block.UPDATE_CLIENTS|Block.UPDATE_KNOWN_SHAPE));operation="readback";
        need(level.getBlockState(p).equals(wanted));completed++;
    }
    private void resolveWalls(){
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
    private void verifyHullShape(){
        // Only observe each exact authored dry hull state under its complete neighborhood.
        // Never learn expected mod state by copying readback or replace a divergent pipe/door.
        for(Cell c:HULL)if(!motor(c)){
            BlockState planned=state(c.state);family=familyOf(planned);operation="canonical";
            need(level.getBlockState(c.pos()).equals(planned));
            need(Block.updateFromNeighbourShapes(planned,level,c.pos()).equals(planned));completed++;
        }
    }
    private void put(BlockPos p,BlockState wanted){
        family=familyOf(wanted);operation="pre_air";need(level.getBlockState(p).isAir());operation="set";
        need(level.setBlock(p,wanted,Block.UPDATE_CLIENTS));operation="readback";need(level.getBlockState(p).equals(wanted));completed++;
    }
    private void exactAir(BlockPos p){need(level.getBlockState(p).isAir()&&level.getBlockEntity(p)==null);}
    // The same exact-air predicate, with bounded diagnostic enums only.
    private void witnessedAir(BlockPos p,String gate){
        family="none";operation=gate+"_air";
        BlockState observed=level.getBlockState(p);
        if(!observed.isAir()){
            operation=gate+(observed.is(Blocks.WATER)?"_water":observed.is(Blocks.LAVA)?"_lava":"_other");
            need(false);
        }
        operation=gate+"_be";need(level.getBlockEntity(p)==null);
    }
    private boolean motor(Cell c){return c.state.startsWith("create:creative_motor[");}
    private void buildMaps(){
        for(Box b:STATIC)for(int x=b.x0;x<=b.x1;x++)for(int y=b.y0;y<=b.y1;y++)for(int z=b.z0;z<=b.z1;z++)
            fixed.put(world(x,y,z),state(b.state));
        for(int x=-16;x<=16;x++)for(int y=-47;y<=-32;y++)for(int z=-16;z<=16;z++){
            BlockPos p=world(x,y,z);BlockState s=fixed.get(p);
            if(s==null)water.add(p);else if(s.is(Blocks.LADDER))ladderWet.add(p);
        }
        need(fixed.size()==4117&&water.size()==17383&&ladderWet.size()==32&&HULL.length==203&&BOARDS.length==4);
        Set<BlockPos> hull=new HashSet<>();for(Cell c:HULL)need(hull.add(c.pos())&&!fixed.containsKey(c.pos()));
        for(Board b:BOARDS)need(!fixed.containsKey(b.pos())&&!hull.contains(b.pos())&&fixed.get(b.pos().below()).is(Blocks.STONE_BRICKS));
    }
    private void dryRing(){
        for(int y=-47;y<=-32;y++)for(int x=-18;x<=18;x++)for(int z=-18;z<=18;z++){
            if(Math.abs(x)!=18&&Math.abs(z)!=18)continue;
            BlockPos p=world(x,y,z);if(!fixed.containsKey(p))witnessedAir(p,"ring");
        }
    }
    private void exactSource(boolean motors){
        for(Cell c:HULL){family=familyOf(state(c.state));operation="source_readback";
            if(!motors&&motor(c)){operation="motor_absent";exactAir(c.pos());continue;}
            need(level.getBlockState(c.pos()).equals(state(c.state)));}
    }
    private void exactFixed(boolean wet){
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
        witnessedAir(world(4,-31,-28),"reset");
    }
    private void installBoard(Board b){
        putFixture(b.pos(),state("minecraft:oak_sign[rotation=0,waterlogged=false]"));
        operation="sign_be";need(level.getBlockEntity(b.pos()) instanceof SignBlockEntity);
        SignBlockEntity sign=(SignBlockEntity)level.getBlockEntity(b.pos());
        var text=sign.getFrontText();for(int i=0;i<4;i++)text=text.setMessage(i,Component.literal(b.lines[i]));
        operation="sign_text";sign.setText(text,true);sign.setChanged();
        for(int i=0;i<4;i++)need(sign.getFrontText().getMessage(i,false).getString().equals(b.lines[i]));
    }
    private void notifyCells(boolean motors){
        for(Cell c:HULL)if(motors||!motor(c)){
            family=familyOf(level.getBlockState(c.pos()));operation="notify";
            level.updateNeighborsAt(c.pos(),level.getBlockState(c.pos()).getBlock());completed++;
        }
    }
    private BlockPos at(BlockPos base,int x,int y,int z){return base.offset(x,y,z);}
    private BlockEntity entity(BlockPos p,String id,String name){
        need(level.getBlockState(p).is(state(id).getBlock()));
        BlockEntity b=level.getBlockEntity(p);need(b!=null&&b.getClass().getSimpleName().equals(name)
           &&b.getClass().getName().startsWith("com.maxenonyme.createsubmarine."));
        return b;
    }
    private double number(Object b,String method,Class<?> result) throws Throwable{
        Object v=MethodHandles.publicLookup().findVirtual(b.getClass(),method,MethodType.methodType(result)).invoke(b);
        need(v instanceof Number);double n=((Number)v).doubleValue();need(Double.isFinite(n));return n;
    }
    private void authorPanelTarget() throws Throwable{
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
    private void stopped(BlockPos base,boolean motors) throws Throwable{
        stopped(base,motors,true);
    }
    private boolean stopped(BlockPos base,boolean motors,boolean requireMotorNetwork) throws Throwable{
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
    // Deep Seas 3.4.8 mixes LevelChunk.getBlockState: a recognized sealed
    // cabin's real water may be exposed as AIR. Read storage directly from
    // an already loaded section (same read path as its realBlockState).
    private BlockState stored(BlockPos p){
        var chunk=level.getChunkSource().getChunkNow(p.getX()>>4,p.getZ()>>4);
        need(chunk!=null);int index=chunk.getSectionIndex(p.getY());
        var sections=chunk.getSections();need(index>=0&&index<sections.length);
        var section=sections[index];need(section!=null);
        return section.getBlockState(p.getX()&15,p.getY()&15,p.getZ()&15);
    }
    private void storedWater(BlockPos p) throws Throwable{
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
    private void basinWater() throws Throwable{
        int count=0;for(BlockPos p:water){storedWater(p);count++;}
        operation="storage_water_count";need(count==17383);
    }
    private void coldFixed() throws Throwable{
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
    private void assemble() throws Throwable{
        ledger.verify();List<BlockPos> cells=Arrays.stream(HULL).map(Cell::pos).toList();
        Class<?> bci=Class.forName(SABLE+"companion.math.BoundingBox3ic");
        Object area=Class.forName(SABLE+"companion.math.BoundingBox3i")
            .getConstructor(int.class,int.class,int.class,int.class,int.class,int.class)
            .newInstance(DX-3,-32,DZ-13,DX+3,-28,DZ-6);
        body=Class.forName(SABLE+"api.SubLevelAssemblyHelper").getMethod("assembleBlocks",ServerLevel.class,BlockPos.class,Iterable.class,bci)
            .invoke(null,level,ANCHOR,cells,area);
        need(body!=null&&body.getClass().getName().equals(SABLE+"sublevel.ServerSubLevel"));
        identity=(UUID)call(body,"getUniqueId");center=(BlockPos)call(call(body,"getPlot"),"getCenterBlock");
        need(identity!=null&&!center.equals(ANCHOR));slot=ledger.register(body);identity();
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
    private void mappedCorners(boolean initial) throws Throwable{
        family="none";operation="mapped_identity";identity();operation="mapped_pose";Object pose=call(body,"logicalPose");int count=0;
        for(Cell c:HULL){
            operation="mapped_cell";BlockPos local=center.offset(c.pos().subtract(ANCHOR));need(level.getBlockState(local).equals(state(c.state)));operation="mapped_corner";
            for(int x=0;x<=1;x++)for(int y=0;y<=1;y++)for(int z=0;z<=1;z++){
                Vec3 l=new Vec3(local.getX()+x,local.getY()+y,local.getZ()+z);
                Vec3 w=(Vec3)transform.invoke(pose,l);
                need(Double.isFinite(w.x)&&Double.isFinite(w.y)&&Double.isFinite(w.z));
                need(w.x>=DX-15&&w.x<=DX+16&&w.z>=DZ-15&&w.z<=DZ+16&&w.y>=-47.05&&w.y<=-25);
                if(initial)need(w.distanceTo(new Vec3(DX+c.x+x,c.y+y,DZ+c.z+z))<=0.005
                    &&((Vec3)inverse.invoke(pose,w)).distanceTo(l)<=0.005);
                count++;
            }
        }
        operation="mapped_count";need(count==1624);
    }
    private void fill() throws Throwable {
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
    private void installDry() throws Throwable{
        begin("dry_preflight");dryRing();
        for(BlockPos p:fixed.keySet())exactAir(p);for(BlockPos p:water)exactAir(p);
        for(Cell c:HULL)exactAir(c.pos());for(Board b:BOARDS){exactAir(b.pos());exactAir(b.pos().above());}
        for(BlockPos p:List.of(world(0,-31,-28),world(0,-30,-28),world(0,-31,-14),world(0,-30,-14),world(4,-31,-28)))exactAir(p);
        begin("dry_static_write");for(var e:fixed.entrySet())putFixture(e.getKey(),e.getValue());need(completed==4117);
        begin("dry_static_shape");resolveWalls();need(completed==127);
        begin("dry_sign_write");for(Board b:BOARDS)installBoard(b);need(completed==4);
        begin("dry_hull_write");for(Cell c:Arrays.stream(HULL).sorted(Comparator.comparingInt(Cell::y)).toList())if(!motor(c))putFixture(c.pos(),state(c.state));need(completed==199);
        begin("dry_hull_shape");verifyHullShape();need(completed==199);
        begin("dry_panel_setup");authorPanelTarget();
        begin("dry_neighbor_notify");notifyCells(false);need(completed==199);phase=1;elapsed=0;
    }
}
