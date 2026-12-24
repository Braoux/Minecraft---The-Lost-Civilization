package fr.tlc.crewair;

import com.google.gson.JsonParser;
import java.nio.charset.StandardCharsets;
import java.lang.invoke.MethodHandle;
import java.lang.invoke.MethodHandles;
import java.lang.invoke.MethodType;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.TicketType;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.*;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.levelgen.FlatLevelSource;
import net.minecraft.world.level.storage.LevelResource;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.fml.ModList;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.server.ServerStartedEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.minecraft.network.chat.Component;

/** CLOSED disposable native stock witness. No fake player, no simulated force or motion. */
@Mod("tlc_crew_airship_boost_proof")
public final class CrewAirshipDockNative {
    private static final boolean ACTIVATION=true;
    private static final String P="tlc.crewair.boost.qa.", WORLD="tlc-crew-airship-boost-407", S="dev.ryanhcode.sable.";
    private static final String FIXTURE_SHA="127bf13f533179e39631dc0d0176e6d3c33c7412f451eb8cca34654a52982182";
    private static final String BURNER="dev.eriksonn.aeronautics.content.blocks.hot_air.hot_air_burner.HotAirBurnerBlockEntity";
    private static final String BALLOON="dev.eriksonn.aeronautics.content.blocks.hot_air.balloon.ServerBalloon";
    private static final long SEED=4071202026L;
    private static final BlockPos ANCHOR=new BlockPos(0,80,40);
    private static final ChunkPos FORCED=new ChunkPos(ANCHOR);
    private static final BlockPos ROOF_DOCK=new BlockPos(0,13,0),ROOF_LEVER=new BlockPos(1,13,0);
    private static final String LINK="com.simibubi.create.content.redstone.link.";
    private static BlockPos pilot(int side){return new BlockPos(side,1,-5);}
    private static BlockPos sender(int side){return new BlockPos(side,1,-7);}
    private static BlockPos receiver(int side){return new BlockPos(side*7,3,-1);}
    private static BlockPos inverter(int side){return new BlockPos(side*7,4,0);}
    private static BlockPos clutch(int side){return new BlockPos(side*7,5,0);}
    private static final BlockPos BOOST_PILOT=new BlockPos(2,1,-4), BOOST_SENDER=new BlockPos(4,1,-4);
    private static final int[] MOTOR_X={-7,7,-11,11};
    private static BlockPos outerReceiver(int side){return new BlockPos(side*11,3,-1);}
    private static BlockPos outerInverter(int side){return new BlockPos(side*11,4,0);}
    private record Port(BlockPos position,boolean receive,int channel){}
    private static final List<Port> PORTS=List.of(new Port(sender(-1),false,-1),new Port(receiver(-1),true,-1),
        new Port(sender(1),false,1),new Port(receiver(1),true,1),new Port(BOOST_SENDER,false,0),
        new Port(outerReceiver(-1),true,0),new Port(outerReceiver(1),true,0));
    private static final int LAB_RPM=256;
    private static final int CRUISE_TICKS=480, WINDOW_TICKS=80;
    private double lastCruiseForward,previousWindowMean,lastWindowMean,baseForward,baseLateA,baseLateB;
    private Frame boostCutStart;
    private static final int PRECISION_PULSE=12;
    private final boolean precision=Boolean.getBoolean(P+"precision"), boarding=Boolean.getBoolean(P+"boarding"), ready=Boolean.getBoolean(P+"ready");
    private final Map<BlockPos,BlockState> quay=new LinkedHashMap<>();
    private List<AABB> boardHull=List.of(),boardQuay=List.of();
    private int boardClearTicks=0;
    // Flat owned flight arena (near origin); exact preflight plus continuous transformed hull checks.
    private static final int XMIN=-35,XMAX=35,ZMIN=-220,ZMAX=100,YMIN=79,YMAX=155;
    private static final TicketType<ChunkPos> T=TicketType.create("tlc_crew_airship",Comparator.comparingLong(ChunkPos::toLong));
    private record Cell(BlockPos pos,BlockState exact,boolean powerMutable){}
    private record Frame(Vec3 center,Vec3 forward,double up,double angular,double vy,double vx,double vz,double gas,double lift,double filled,int capacity,double left,double right,double rawLeft,double rawRight,double thrustLeft,double thrustRight,double airLeft,double airRight,double flowLeft,double flowRight,double motorLeft,double motorRight,double pressure, double[] rpm,double[] raw,double[] force,double[] airflow,double[] flow){}
    private final Map<BlockPos,Cell> cells=new LinkedHashMap<>();
    private final Set<ChunkPos> chunks=new LinkedHashSet<>();
    private DedicatedServer server; private ServerLevel level; private Path root;private String mode,nonce;
    private Object container,body; private MethodHandle loaded,occupied; private UUID id; private BlockPos plot; private int slot;
    private long began,at,phaseAt;private int phase,stable,cruiseSamples;private boolean finished,scoped,ownedForced;
    private Frame baseline,hoverStart,cruiseStart,stopStart;private Vec3 lastStop,localCom;private double neutralGas,mass,strength;private int knob=-1;
    private String stage="scope";
    private Frame turnStart;private Vec3 lastStable;private double leftYaw,rightYaw;
    private static final ResourceLocation LINK_ID=ResourceLocation.parse("create:redstone_link");
    public CrewAirshipDockNative(){if(ACTIVATION&&Boolean.getBoolean(P+"armed")){NeoForge.EVENT_BUS.addListener(this::started);NeoForge.EVENT_BUS.addListener(this::tick);NeoForge.EVENT_BUS.addListener(this::login);}}
    private static void must(boolean c){if(!c)throw new IllegalStateException("guard");}
    private static boolean mod(String id,String expected){return ModList.get().getModContainerById(id).map(m->expected.equals(m.getModInfo().getVersion().toString())).orElse(false);}
    private boolean forcedExact(){var actual=level.getForcedChunks();return ownedForced?actual.size()==1&&actual.contains(FORCED.toLong()):actual.isEmpty();}
    private void acquireForced(){
        must(!ownedForced&&level.getForcedChunks().isEmpty());
        // Normal vanilla forced chunk prevents empty-dimension BE tick suspension after
        // 300 ticks. One existing disposable arena chunk, never a plot or foreign chunk.
        must(level.setChunkForced(FORCED.x,FORCED.z,true));ownedForced=true;must(forcedExact());
        System.out.println("TLC_CREWAIR_FORCED_HELD owned=1 actors=0");
    }
    private void releaseForced(){
        if(!ownedForced){must(level.getForcedChunks().isEmpty());return;}
        boolean exact=forcedExact();must(level.getForcedChunks().contains(FORCED.toLong()));must(level.setChunkForced(FORCED.x,FORCED.z,false));ownedForced=false;
        must(exact&&level.getForcedChunks().isEmpty());System.out.println("TLC_CREWAIR_FORCED_RELEASED remaining=0");
    }
    private void scope(){
        var p=server.getProperties();var ps=server.getPlayerList();
        must(server.isSameThread()&&server.usesAuthentication()&&p.onlineMode&&p.enforceSecureProfile&&ps.getPlayerCount()==0&&level.players().isEmpty()
             &&WORLD.equals(p.levelName)&&"127.0.0.1".equals(p.serverIp)&&"127.0.0.1".equals(server.getLocalIp())&&p.serverPort>0
             &&!p.enableRcon&&!p.enableQuery&&!p.enableStatus&&!p.enableJmxMonitoring&&p.enforceWhitelist&&ps.isUsingWhitelist()&&ps.getWhiteListNames().length==0&&ps.getOps().getUserList().length==0
             &&level.getSeed()==SEED&&level.getChunkSource().getGenerator() instanceof FlatLevelSource&&forcedExact());
        must(mod("minecraft","1.21.1")&&mod("neoforge","21.1.268")&&mod("create","6.0.10")&&mod("sable","2.0.6")&&mod("aeronautics_bundled","1.3.3")
             &&!ModList.get().isLoaded("tlc_atlas")&&!ModList.get().isLoaded("tlc_expedition")&&!ModList.get().isLoaded("immersive_aircraft")&&!ModList.get().isLoaded("sodium")&&!ModList.get().isLoaded("create_submarine"));
    }
    private void login(PlayerEvent.PlayerLoggedInEvent e){if(scoped&&!finished){if(e.getEntity() instanceof net.minecraft.server.level.ServerPlayer p&&p.connection!=null)p.connection.disconnect(Component.literal("Laboratoire fermé."));stage="actor";finish(false);}}
    private static Object call(Object o,String name)throws ReflectiveOperationException{return o.getClass().getMethod(name).invoke(o);}
    private static Object call(Object o,String name,Class<?> p,Object v)throws ReflectiveOperationException{return o.getClass().getMethod(name,p).invoke(o,v);}
    private static double num(Object o,String name)throws ReflectiveOperationException{double d=((Number)call(o,name)).doubleValue();must(Double.isFinite(d));return d;}
    private static Vec3 vector(Object o)throws ReflectiveOperationException{return new Vec3(num(o,"x"),num(o,"y"),num(o,"z"));}
    private static <U extends Comparable<U>> BlockState property(BlockState s,Property<U> p,String value){return s.setValue(p,p.getValue(value).orElseThrow());}
    private static BlockState expected(String name){int n=name.indexOf('[');ResourceLocation k=ResourceLocation.parse(n<0?name:name.substring(0,n));Block b=BuiltInRegistries.BLOCK.get(k);must(BuiltInRegistries.BLOCK.getKey(b).equals(k));BlockState s=b.defaultBlockState();if(n>=0)for(String a:name.substring(n+1,name.length()-1).split(",")){String[] v=a.split("=",-1);must(v.length==2);var prop=b.getStateDefinition().getProperty(v[0]);must(prop!=null);s=property(s,prop,v[1]);}return s;}
    private void loadFixture()throws Exception{
        Path f=root.resolve("crew-airship-balanced-fixture.json");must(Files.isRegularFile(f,LinkOption.NOFOLLOW_LINKS)&&Files.size(f)<150_000);byte[] raw=Files.readAllBytes(f);must(HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(raw)).equals(FIXTURE_SHA));
        var o=JsonParser.parseString(new String(raw,StandardCharsets.UTF_8)).getAsJsonObject();must(!o.get("activation").getAsBoolean()&&o.get("schema").getAsInt()==2&&o.get("blocks").getAsInt()==687&&o.get("prior_fixture_sha256").getAsString().equals("cf665530da60d0a3ef0a6a5434ee5d6f036d7c3d6a8b9c18e2b83ccf52019db7"));
        for(var item:o.getAsJsonArray("cells")){var row=item.getAsJsonObject();var pos=new BlockPos(row.get("x").getAsInt(),row.get("y").getAsInt(),row.get("z").getAsInt());String v=row.get("state").getAsString();must(Math.abs(pos.getX())<=7&&pos.getY()>=0&&pos.getY()<=11&&Math.abs(pos.getZ())<=7);Cell c=new Cell(pos,expected(v),v.startsWith("minecraft:lever[")||v.startsWith("create:clutch[")||v.startsWith("aeronautics:adjustable_burner["));must(cells.put(pos,c)==null);}
        must(cells.size()==687);
        for(int x=-1;x<=1;x++){BlockPos p=new BlockPos(x,12,0);must(cells.put(p,new Cell(p,Blocks.SPRUCE_PLANKS.defaultBlockState(),false))==null);}
        must(cells.put(ROOF_DOCK,new Cell(ROOF_DOCK,expected("simulated:docking_connector[facing=up,powered=false]"),true))==null);
        must(cells.put(ROOF_LEVER,new Cell(ROOF_LEVER,expected("minecraft:lever[face=floor,facing=north,powered=false]"),true))==null);
        for(int side:new int[]{-1,1}){
            // Replace the inaccessible external clutch lever with a normally-lit
            // native inverter. No signal -> torch powers clutch -> stopped.
            BlockPos t=inverter(side);Cell old=cells.get(t);
            must(old!=null&&old.exact.getBlock() instanceof LeverBlock);
            cells.put(t,new Cell(t,expected("minecraft:redstone_torch[lit=true]"),true));
            BlockPos p=pilot(side);
            must(cells.put(p,new Cell(p,expected("minecraft:lever[face=wall,facing=south,powered=false]"),true))==null);
            p=sender(side);
            must(cells.put(p,new Cell(p,expected("create:redstone_link[facing=north,powered=false,receiver=false]"),true))==null);
            p=receiver(side);
            must(cells.put(p,new Cell(p,expected("create:redstone_link[facing=north,powered=false,receiver=true]"),true))==null);
        }
        must(cells.size()==698);
        for(int side:new int[]{-1,1}){
            for(int x=8;x<=11;x++)add(new BlockPos(side*x,3,0),"minecraft:spruce_planks",false);
            for(int x=8;x<=10;x++)add(new BlockPos(side*x,5,0),"minecraft:spruce_planks",false);
            add(new BlockPos(side*11,5,-1),"aeronautics:wooden_propeller[facing=north,reversed=true]",false);
            add(new BlockPos(side*11,5,0),"create:clutch[axis=z,powered=true]",true);
            add(new BlockPos(side*11,5,1),"create:creative_motor[facing=north]",false);
            add(outerInverter(side),"minecraft:redstone_torch[lit=true]",true);
            add(outerReceiver(side),"create:redstone_link[facing=north,powered=false,receiver=true]",true);
        }
        add(BOOST_PILOT,"minecraft:lever[face=wall,facing=west,powered=false]",true);
        add(BOOST_SENDER,"create:redstone_link[facing=east,powered=false,receiver=false]",true);
        must(cells.size()==724);
        // Exact cell connectedness and conservative visual rotor-disc clearance.
        Set<BlockPos> reached=new HashSet<>();ArrayDeque<BlockPos> todo=new ArrayDeque<>();todo.add(BlockPos.ZERO);
        while(!todo.isEmpty()){BlockPos pos=todo.remove();if(!cells.containsKey(pos)||!reached.add(pos))continue;for(Direction d:Direction.values())todo.add(pos.relative(d));}
        must(reached.size()==724);
        for(int x:MOTOR_X){
            BlockPos rotor=new BlockPos(x,5,-1);must(cells.containsKey(rotor));
            for(BlockPos b:cells.keySet())if(!b.equals(rotor)&&b.getZ()==-1){
                double dx=Math.max(0,Math.abs(b.getX()-x)-.5),dy=Math.max(0,Math.abs(b.getY()-5)-.5);
                must(dx*dx+dy*dy>=1.5*1.5-1e-8);
            }
        }
    }
    private void add(BlockPos p,String state,boolean mutable){must(cells.put(p,new Cell(p,expected(state),mutable))==null);}
    private void started(ServerStartedEvent e){if(!(e.getServer() instanceof DedicatedServer d))return;server=d;level=d.overworld();try{
        scope();must(!precision&&!boarding&&!ready);mode=System.getProperty(P+"mode","");nonce=System.getProperty(P+"nonce","");root=Path.of(System.getProperty(P+"root",""));must((mode.equals("seed")||(ready&&mode.equals("cold")))&&nonce.matches("[0-9a-f]{32}")&&root.isAbsolute()&&root.normalize().equals(root)&&root.toRealPath().equals(root)&&root.getFileName().toString().equals(WORLD+"-"+nonce)&&Path.of("").toRealPath().equals(root));
        must(root.resolve(WORLD).toRealPath().equals(root.resolve(WORLD))&&server.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize().equals(root.resolve(WORLD)));
        Path seal=root.resolve(".tlc-seal");String expected="TLC_CREW_AIRSHIP "+mode+" "+nonce+"\n";must(Files.isRegularFile(seal,LinkOption.NOFOLLOW_LINKS)&&Files.size(seal)==expected.length()&&Files.readString(seal,StandardCharsets.US_ASCII).equals(expected));
        scoped=true;stage="fixture";loadFixture();
        must(mode.equals("cold")?Files.isRegularFile(root.resolve(".body"),LinkOption.NOFOLLOW_LINKS):!Files.exists(root.resolve(".body"),LinkOption.NOFOLLOW_LINKS));
        if(mode.equals("seed")){
            level.getGameRules().getRule(GameRules.RULE_DOMOBSPAWNING).set(false,server);
            level.getGameRules().getRule(GameRules.RULE_DOFIRETICK).set(false,server);
        }else must(!level.getGameRules().getBoolean(GameRules.RULE_DOMOBSPAWNING)&&!level.getGameRules().getBoolean(GameRules.RULE_DOFIRETICK));
        for(int x=XMIN>>4;x<=XMAX>>4;x++)for(int z=ZMIN>>4;z<=ZMAX>>4;z++){ChunkPos q=new ChunkPos(x,z);chunks.add(q);level.getChunkSource().addRegionTicket(T,q,2,q,false);}
        began=System.nanoTime();at=level.getGameTime();phaseAt=at;System.out.println("TLC_CREWAIR_SCOPE mode="+mode+" actors=0");stage="forced_acquire";acquireForced();
    }catch(Exception e1){finish(false);}}
    private void guard(){scope();must(!level.getGameRules().getBoolean(GameRules.RULE_DOMOBSPAWNING)&&!level.getGameRules().getBoolean(GameRules.RULE_DOFIRETICK)&&System.nanoTime()-began<180_000_000_000L);}
    private static String category(Throwable e){
        if(e instanceof ClassNotFoundException)return "class_missing";
        if(e instanceof NoSuchMethodException||e instanceof NoSuchMethodError)return "method_missing";
        if(e instanceof IllegalAccessException||e instanceof IllegalAccessError)return "access";
        if(e instanceof java.lang.invoke.WrongMethodTypeException)return "method_type";
        if(e instanceof ClassCastException)return "type_cast";
        if(e instanceof java.lang.reflect.InvocationTargetException)return "invocation";
        if(e instanceof LinkageError)return "linkage";
        if(e instanceof IllegalStateException)return "guard";
        return "other";
    }
    private static RuntimeException abiFailure(Throwable e){if(e instanceof VirtualMachineError v)throw v;if(e instanceof ThreadDeath t)throw t;return new IllegalStateException("pinned native container ABI refused",e);}
    private List<?> bodies(){try{return (List<?>)loaded.invoke(container);}catch(Throwable e){throw abiFailure(e);}}
    private BitSet slots(){try{return (BitSet)occupied.invoke(container);}catch(Throwable e){throw abiFailure(e);}}
    private void nativeContainer(){
        // Exact already used Core ABI from GroundWitness.container: choose the
        // SERVER overload and covariant owner type without reflective enumeration
        // of client overloads/bridge returns. Still the actual world-owned container.
        try{
            stage="setup_container_classes";
            Class<?> base=Class.forName(S+"api.sublevel.SubLevelContainer");
            Class<?> serverClass=Class.forName(S+"api.sublevel.ServerSubLevelContainer");
            var lookup=MethodHandles.publicLookup();
            stage="setup_container_abi";
            var getter=lookup.findStatic(base,"getContainer",MethodType.methodType(serverClass,ServerLevel.class));
            loaded=lookup.findVirtual(base,"getAllSubLevels",MethodType.methodType(List.class));
            occupied=lookup.findVirtual(base,"getOccupancy",MethodType.methodType(BitSet.class));
            var getLevel=lookup.findVirtual(serverClass,"getLevel",MethodType.methodType(ServerLevel.class));
            stage="setup_container_get";Object c=getter.invoke(level);
            stage="setup_container_null";must(c!=null);
            stage="setup_container_type";must(serverClass.isInstance(c));
            stage="setup_container_owner";must(getLevel.invoke(c)==level);
            container=c;
            System.out.println("TLC_CREWAIR_CONTAINER_BOUND owner=overworld exact_server=1");
        }catch(Throwable e){
            if(e instanceof VirtualMachineError v)throw v;if(e instanceof ThreadDeath t)throw t;
            System.out.println("TLC_CREWAIR_CONTAINER_DIAG step="+stage+" kind="+category(e));
            throw abiFailure(e);
        }
    }
    private void preflight(){
        stage="setup_preflight_actors";must(level.getEntitiesOfClass(Entity.class,new AABB(XMIN,YMIN,ZMIN,XMAX+1,YMAX+1,ZMAX+1)).isEmpty());
        stage="setup_preflight_air";for(int x=XMIN;x<=XMAX;x++)for(int z=ZMIN;z<=ZMAX;z++)for(int y=YMIN;y<=YMAX;y++)must(level.getBlockState(new BlockPos(x,y,z)).isAir());
        // Bounded same owned world, no clearing, external actors or overwrite.
        stage="setup_floor";for(int x=XMIN;x<=XMAX;x++)for(int z=ZMIN;z<=ZMAX;z++)must(level.setBlockAndUpdate(new BlockPos(x,YMIN,z),Blocks.STONE.defaultBlockState()));
    }
    private boolean matches(Cell c,BlockState actual){if(!actual.is(c.exact.getBlock()))return false;for(var p:c.exact.getProperties()){if(c.powerMutable&&p==BlockStateProperties.POWERED)continue;
        if((c.pos.equals(inverter(-1))||c.pos.equals(inverter(1))||c.pos.equals(outerInverter(-1))||c.pos.equals(outerInverter(1)))&&p==BlockStateProperties.LIT)continue;
        if(!actual.hasProperty(p)||!actual.getValue(p).equals(c.exact.getValue(p)))return false;}return true;}
    private void set(BlockPos p,BlockState b){must(level.getBlockState(p).isAir());must(level.setBlockAndUpdate(p,b));}
    private static String kind(Cell c){
        String id=BuiltInRegistries.BLOCK.getKey(c.exact.getBlock()).toString();
        return switch(id){case "minecraft:lever"-> c.pos.equals(pilot(-1))||c.pos.equals(pilot(1))?"cab_pilot":c.pos.equals(ROOF_LEVER)?"roof_control":"heat_control";
            case "create:redstone_link"->c.pos.equals(receiver(-1))||c.pos.equals(receiver(1))?"receiver_link":"sender_link";
            case "minecraft:redstone_torch"->"inverter_torch";case "aeronautics:adjustable_burner"->"burner";case "aeronautics:white_envelope"->"envelope";case "aeronautics:wooden_propeller"->"propeller";case "create:creative_motor"->"motor";case "create:clutch"->"clutch";case "minecraft:spruce_planks"->"hull";default->"workstation";};
    }
    private void motorSettings()throws Exception{
        for(int x:MOTOR_X){
            stage="setup_motor_type";var p=ANCHOR.offset(x,5,1);var motor=level.getBlockEntity(p);
            must(motor!=null&&motor.getClass().getName().equals("com.simibubi.create.content.kinetics.motor.CreativeMotorBlockEntity"));
            // Create 6.0.10 converts a positive knob to signed speed using facing axis.
            // NORTH is negative Z; both stock source motors must therefore report -LAB_RPM.
            stage="setup_motor_facing";must(level.getBlockState(p).getValue(BlockStateProperties.FACING)==net.minecraft.core.Direction.NORTH);
            stage="setup_motor_knob";var knob=motor.getClass().getField("generatedSpeed").get(motor);call(knob,"setValue",int.class,LAB_RPM);must(num(knob,"getValue")==LAB_RPM);
            stage="setup_motor_signed";must(num(motor,"getGeneratedSpeed")==-LAB_RPM);
        }
        System.out.println("TLC_CREWAIR_SETUP_MOTORS knob="+LAB_RPM+" generated="+(-LAB_RPM)+" count=4");
    }
    private boolean attached(Cell c){
        return c.exact.getBlock() instanceof LeverBlock||c.exact.is(Blocks.REDSTONE_TORCH)
            ||LINK_ID.equals(BuiltInRegistries.BLOCK.getKey(c.exact.getBlock()));
    }
    private void seedPlace()throws Exception{
        stage="setup_container";nativeContainer();stage="setup_empty";must(bodies().isEmpty()&&slots().isEmpty());preflight();
        // Supporting blocks first; no artificial signal or physics state.
        for(Cell c:cells.values())if(!attached(c)){stage="setup_place_"+kind(c);set(ANCHOR.offset(c.pos),c.exact);}
        for(Cell c:cells.values())if(attached(c)){BlockPos p=ANCHOR.offset(c.pos);stage="setup_support_"+kind(c);
            must(c.exact.canSurvive(level,p));set(p,c.exact);}
        stage="source_link_lifecycle";initializeFreshLinks();
        if(boarding||ready){stage="board_quay_setup";placeQuay(true);}
    }
    private static Vec3 v(double x,double y,double z){return new Vec3(x,y,z);}
    private static final String[][] BOARD_SIGNS={{"DIRIGEABLE","Monte les marches","Saute le vide","A bord : 2 leviers"},{"DEPLOIEMENT","2 chauffages","2 moteurs : avance","1 moteur : tourne"}};
    private void quayCell(int x,int y,int z,BlockState state,boolean install){
        BlockPos r=new BlockPos(x,y,z);must(!cells.containsKey(r)&&quay.put(r,state)==null);
        if(install)set(ANCHOR.offset(r),state);
    }
    private void placeQuay(boolean install){
        // Static rear-center access, clear of the outboard propulsion pods; one-block gap at z=7.
        for(int z=8;z<=10;z++){quayCell(0,0,z,Blocks.SPRUCE_PLANKS.defaultBlockState(),install);quayCell(0,1,z,Blocks.SPRUCE_PLANKS.defaultBlockState(),install);}
        quayCell(0,0,11,Blocks.SPRUCE_PLANKS.defaultBlockState(),install);
        BlockState stair=expected("minecraft:spruce_stairs[facing=north,half=bottom,shape=straight,waterlogged=false]");
        quayCell(0,1,11,stair,install);quayCell(0,0,12,stair,install);
        for(int i=0;i<2;i++){
            quayCell(1,0,12+i,Blocks.OAK_SIGN.defaultBlockState(),install);
            if(!install)continue;
            var be=level.getBlockEntity(ANCHOR.offset(1,0,12+i));must(be instanceof net.minecraft.world.level.block.entity.SignBlockEntity);
            var sign=(net.minecraft.world.level.block.entity.SignBlockEntity)be;var text=new net.minecraft.world.level.block.entity.SignText();
            for(int j=0;j<4;j++)text=text.setMessage(j,Component.literal(BOARD_SIGNS[i][j]));sign.setText(text,true);sign.setChanged();
        }
        verifyQuay();
    }
    private void verifyQuay(){
        must(quay.size()==11);
        for(var e:quay.entrySet())must(level.getBlockState(ANCHOR.offset(e.getKey())).equals(e.getValue()));
        for(int i=0;i<2;i++){
            var be=level.getBlockEntity(ANCHOR.offset(1,0,12+i));must(be instanceof net.minecraft.world.level.block.entity.SignBlockEntity);
            var sign=(net.minecraft.world.level.block.entity.SignBlockEntity)be;
            for(int j=0;j<4;j++)must(sign.getFrontText().getMessage(j,false).getString().equals(BOARD_SIGNS[i][j]));
        }
    }
    private List<AABB> localCollision(BlockPos origin,Collection<BlockPos> positions){
        List<AABB> result=new ArrayList<>();
        for(BlockPos rel:positions){BlockPos p=origin.offset(rel);BlockState state=level.getBlockState(p);
            must(!state.isAir());for(AABB b:state.getCollisionShape(level,p).toAabbs())result.add(b.move(rel.getX(),rel.getY(),rel.getZ()));}
        return List.copyOf(result);
    }
    private AABB standingBox(Vec3 feet){return new AABB(feet.x-.3,feet.y+1e-6,feet.z-.3,feet.x+.3,feet.y+1.8-1e-6,feet.z+.3);}
    private void clearBox(List<AABB> boxes,Vec3 feet){
        // Vanilla standing player size as a geometric envelope only; no entity.
        for(AABB b:boxes)must(!b.intersects(standingBox(feet)));
    }
    private void supported(List<AABB> boxes,Vec3 feet){
        clearBox(boxes,feet);boolean found=false;
        for(AABB b:boxes)if(Math.abs(b.maxY-feet.y)<=1e-5&&feet.x>=b.minX&&feet.x<=b.maxX&&feet.z>=b.minZ&&feet.z<=b.maxZ){found=true;break;}
        must(found);
    }
    private void swept(List<AABB> boxes,Vec3 a,Vec3 b){
        // Exact conservative union of endpoint standing boxes for linear motion.
        AABB x=standingBox(a),y=standingBox(b),sweep=new AABB(Math.min(x.minX,y.minX),Math.min(x.minY,y.minY),Math.min(x.minZ,y.minZ),Math.max(x.maxX,y.maxX),Math.max(x.maxY,y.maxY),Math.max(x.maxZ,y.maxZ));
        for(AABB box:boxes)must(!box.intersects(sweep));
    }
    private void step(List<AABB> boxes,Vec3 a,Vec3 b){
        supported(boxes,a);supported(boxes,b);must(Math.abs(a.y-b.y)<=.500001);
        double y=Math.max(a.y,b.y);Vec3 aa=v(a.x,y,a.z),bb=v(b.x,y,b.z);
        swept(boxes,a,aa);swept(boxes,aa,bb);swept(boxes,bb,b);
    }
    private void ray(BlockPos origin,BlockPos rel,Vec3 feet,List<AABB> boxes){
        supported(boxes,feet);BlockPos target=origin.offset(rel);var state=level.getBlockState(target);must(!state.isAir());
        var shape=state.getShape(level,target);must(!shape.isEmpty());Vec3 eye=v(origin.getX()+feet.x,origin.getY()+feet.y+1.62,origin.getZ()+feet.z);
        AABB bounds=shape.bounds();Vec3 aim=v(target.getX()+(bounds.minX+bounds.maxX)/2,target.getY()+(bounds.minY+bounds.maxY)/2,target.getZ()+(bounds.minZ+bounds.maxZ)/2);
        must(eye.distanceTo(aim)<=3.5);var hit=shape.clip(eye,aim,target);must(hit!=null&&hit.getBlockPos().equals(target));double reach=eye.distanceTo(hit.getLocation());
        for(BlockPos c:cells.keySet())if(!c.equals(rel)){BlockPos p=origin.offset(c);var other=level.getBlockState(p).getShape(level,p).clip(eye,aim,p);must(other==null||eye.distanceTo(other.getLocation())>=reach-1e-6);}
    }
    private void verifyBoarding(BlockPos origin,String label)throws Exception{
        verifyQuay();List<AABB> hull=localCollision(origin,cells.keySet()),fixed=localCollision(ANCHOR,quay.keySet());
        List<BlockPos> floor=new ArrayList<>();for(int x=-2;x<=2;x++)for(int z=4;z<=14;z++)floor.add(new BlockPos(x,-1,z));
        List<AABB> combined=new ArrayList<>(hull);combined.addAll(fixed);combined.addAll(localCollision(ANCHOR,floor));
        if(label.equals("mapped")||label.equals("cold")){
            // Geometry is evaluated in the common source-relative frame only while
            // the entire real assembled hull remains aligned with the access fixture.
            double alignment=0;
            for(int x:new int[]{-7,8})for(int y:new int[]{0,14})for(int z:new int[]{-7,8}){
                Vec3 local=v(origin.getX()+x,origin.getY()+y,origin.getZ()+z),want=v(ANCHOR.getX()+x,ANCHOR.getY()+y,ANCHOR.getZ()+z);
                alignment=Math.max(alignment,transform(local).distanceTo(want));}
            System.out.printf(Locale.ROOT,"TLC_AIRBOARD_ALIGNMENT max_corner_error=%.6f%n",alignment);must(alignment<=.005);
            // Every occupied cell is a conservative full voxel for Sable's
            // clamped native collider, even when its vanilla shape is smaller.
            boardHull=fullVoxels(cells.keySet());boardQuay=fullVoxels(quay.keySet());
        }
        stage="board_stairs_"+label;
        Vec3[] steps={v(.5,0,13.5),v(.5,.5,12.82),v(.5,1,12.32),v(.5,1.5,11.82),v(.5,2,11.32),v(.5,2,10.5),v(.5,2,9.5),v(.5,2,8.5)};
        for(int i=1;i<steps.length;i++)step(combined,steps[i-1],steps[i]);
        stage="board_gap_"+label;Vec3 edge=steps[steps.length-1],rail=v(.5,2,6.5);supported(combined,edge);supported(combined,rail);
        Vec3 prev=edge;
        for(int i=1;i<=80;i++){double t=i/80.0;Vec3 next=v(.5,2+4*t*(1-t),8.5-2*t);swept(combined,prev,next);prev=next;}
        // Same reversible geometric jump, and a one-block drop into the cabin.
        stage="board_cabin_"+label;Vec3 high=v(.5,2,5.5),door=v(.5,1,5.5),middle=v(.5,1,1.5);
        swept(combined,rail,high);swept(combined,high,door);supported(combined,door);swept(combined,door,middle);supported(combined,middle);
        // Cabin return requires a one-block jump onto the hull rail (geometric
        // clearance checked separately, not a proof of a player's actual jump).
        swept(combined,door,v(.5,2.1,5.5));swept(combined,v(.5,2.1,5.5),v(.5,2.1,6.5));swept(combined,v(.5,2.1,6.5),rail);
        stage="board_controls_"+label;Vec3 front=v(.5,1,-3.5),rear=v(.5,1,4.5);
        swept(combined,middle,front);swept(combined,middle,rear);supported(combined,front);supported(combined,rear);
        for(int side:new int[]{-1,1})ray(origin,pilot(side),front,combined);
        for(int z:new int[]{-3,3}){Vec3 q=v(.5,1,z+.5);swept(combined,middle,q);ray(origin,new BlockPos(0,4,z),q,combined);}
        for(int z:new int[]{-5,5})for(int side:new int[]{-1,1}){
            Vec3 q=v(side*2+.5,1,z<0?-3.5:4.5);swept(combined,z<0?front:rear,q);ray(origin,new BlockPos(side*2,1,z),q,combined);}
        System.out.printf("TLC_AIRBOARD_GEOMETRY_PASS phase=%s hull=698 static=11 signs=2 controls=4 workstations=4 gap=1 actors=0 player=0%n",label);
    }
    private static List<AABB> fullVoxels(Collection<BlockPos> cells){
        List<AABB> out=new ArrayList<>();for(BlockPos p:cells)out.add(new AABB(p));return List.copyOf(out);
    }
    private void boardDepartureClear()throws Exception{
        must(!boardHull.isEmpty()&&!boardQuay.isEmpty());verifyBody();
        Vec3 p=v(plot.getX(),plot.getY(),plot.getZ()),o=transform(p).subtract(v(ANCHOR.getX(),ANCHOR.getY(),ANCHOR.getZ()));
        Vec3 ex=transform(p.add(1,0,0)).subtract(transform(p)),ey=transform(p.add(0,1,0)).subtract(transform(p)),ez=transform(p.add(0,0,1)).subtract(transform(p));
        must(Double.isFinite(o.x)&&Double.isFinite(o.y)&&Double.isFinite(o.z)&&Math.abs(ex.length()-1)<.001&&Math.abs(ey.length()-1)<.001&&Math.abs(ez.length()-1)<.001);
        for(AABB a:boardHull){
            // Conservative world axis-aligned enclosure of each native collision box.
            Vec3 c=o.add(ex.scale((a.minX+a.maxX)/2)).add(ey.scale((a.minY+a.maxY)/2)).add(ez.scale((a.minZ+a.maxZ)/2));
            double dx=(a.maxX-a.minX)/2,dy=(a.maxY-a.minY)/2,dz=(a.maxZ-a.minZ)/2;
            double hx=Math.abs(ex.x)*dx+Math.abs(ey.x)*dy+Math.abs(ez.x)*dz,hy=Math.abs(ex.y)*dx+Math.abs(ey.y)*dy+Math.abs(ez.y)*dz,hz=Math.abs(ex.z)*dx+Math.abs(ey.z)*dy+Math.abs(ez.z)*dz;
            AABB b=new AABB(c.x-hx,c.y-hy,c.z-hz,c.x+hx,c.y+hy,c.z+hz);
            for(AABB q:boardQuay)if(b.intersects(q)){
                double overlap=Math.min(Math.min(b.maxX,q.maxX)-Math.max(b.minX,q.minX),Math.min(Math.min(b.maxY,q.maxY)-Math.max(b.minY,q.minY),Math.min(b.maxZ,q.maxZ)-Math.max(b.minZ,q.minZ)));
                if(overlap>1e-4)System.out.printf(Locale.ROOT,"TLC_AIRBOARD_CLEARANCE_REFUSED sample=%d overlap=%.6f body_y=%.4f quay_y=%.4f%n",boardClearTicks,overlap,b.minY,q.minY);must(overlap<=1e-4);}
        }
        boardClearTicks++;if(boardClearTicks%20==0)verifyQuay();
    }
    private void bindReadyCold()throws Exception{
        nativeContainer();Path receipt=root.resolve(".body");must(Files.isRegularFile(receipt,LinkOption.NOFOLLOW_LINKS)&&Files.size(receipt)>0&&Files.size(receipt)<128);
        String text=Files.readString(receipt,StandardCharsets.US_ASCII);String[] p=text.stripTrailing().split(" ",-1);must(p.length==3&&p[1].matches("[0-9]{1,7}")&&p[2].matches("[0-9]{1,3}"));
        id=UUID.fromString(p[0]);slot=Integer.parseInt(p[1]);knob=Integer.parseInt(p[2]);must(text.equals(id+" "+slot+" "+knob+"\n")&&slot>=0&&slot<1048576&&knob>=1&&knob<=500);
        must(bodies().size()==1&&slots().cardinality()==1&&slots().get(slot));body=bodies().getFirst();must(id.equals(call(body,"getUniqueId")));
        plot=(BlockPos)call(call(body,"getPlot"),"getCenterBlock");verifyBody();
        for(BlockPos b:cells.keySet())must(level.getBlockState(ANCHOR.offset(b)).isAir());
        placeQuay(false);System.out.println("TLC_AIRREADY_BOUND same_uuid=1 same_slot=1 no_reseed=1 actors=0");
        verifyBoarding(plot,"cold");Frame f=sample(false,false,false);nativeProps(f,false,false);verifyReadySettings(f);
    }
    private void verifyReadySettings(Frame f)throws Exception{
        must(knob>=1&&knob<=500&&f.up>=.999&&Math.hypot(f.vx,f.vz)<=.05&&Math.abs(f.vy)<=.05&&f.angular<=.01&&f.gas==0&&f.filled<=.01&&f.lift<=.01);
        double err=0;for(int x:new int[]{-7,8})for(int y:new int[]{0,14})for(int z:new int[]{-7,8})err=Math.max(err,transform(v(plot.getX()+x,plot.getY()+y,plot.getZ()+z)).distanceTo(v(ANCHOR.getX()+x,ANCHOR.getY()+y,ANCHOR.getZ()+z)));
        must(err<=.005);
        must(!level.getBlockState(plot.offset(ROOF_LEVER)).getValue(BlockStateProperties.POWERED));
        var connector=level.getBlockState(plot.offset(ROOF_DOCK));must(!connector.getValue(BlockStateProperties.POWERED)&&!connector.getValue(BlockStateProperties.EXTENDED));
        for(int x:new int[]{-7,7}){
            var prop=level.getBlockEntity(plot.offset(x,5,-1));must(prop!=null&&Boolean.FALSE.equals(call(prop,"isActive"))&&num(prop,"getSpeed")==0&&num(prop,"getThrust")==0&&num(prop,"getScaledThrust")==0&&num(prop,"getAirflow")==0&&prop.getClass().getField("rotationSpeed").getFloat(prop)==0);
        }
        for(int z:new int[]{-3,3}){
            must(!level.getBlockState(plot.offset(0,4,z)).getValue(BlockStateProperties.POWERED));
            var b=level.getBlockEntity(plot.offset(0,5,z));must(b!=null&&b.getClass().getName().equals(BURNER));Object k=null;
            for(Object o:(Collection<?>)call(b,"getAllBehaviours"))if(o.getClass().getName().equals("dev.eriksonn.aeronautics.content.blocks.hot_air.hot_air_burner.HotAirBurnerValueBehaviour")){must(k==null);k=o;}
            must(k!=null&&num(k,"getValue")==knob&&num(b,"getSignalStrength")==0&&num(b,"getGasOutput")==0);
        }
        boardDepartureClear();
    }
    private Object liveLink(BlockEntity be)throws ReflectiveOperationException{
        must(be!=null&&be.getClass().getName().equals(LINK+"RedstoneLinkBlockEntity"));
        var field=be.getClass().getDeclaredField("link");must(field.trySetAccessible());return field.get(be);
    }
    private static ItemStack frequencySecond(int side){return new ItemStack(side<0?Items.BLUE_DYE:side>0?Items.RED_DYE:Items.GREEN_DYE);}
    private void initializeFreshLinks()throws Exception{
        for(Port port:PORTS){
            var be=level.getBlockEntity(ANCHOR.offset(port.position));Object link=liveLink(be);
            if(link==null){var tag=be.saveWithoutMetadata(level.registryAccess());tag.putBoolean("Transmitter",!port.receive);be.loadWithComponents(tag,level.registryAccess());link=liveLink(be);}
            must(link!=null&&Boolean.valueOf(port.receive).equals(call(link,"isListening")));be.setChanged();
        }
    }
    private void tuneLinks()throws Exception{
        for(Port port:PORTS){var be=level.getBlockEntity(ANCHOR.offset(port.position));Object link=liveLink(be);
            stage="source_link_mode";must(link!=null&&Boolean.valueOf(port.receive).equals(call(link,"isListening")));
            stage="source_link_frequency_first";var set=link.getClass().getMethod("setFrequency",boolean.class,ItemStack.class);
            set.invoke(link,true,new ItemStack(Items.COPPER_INGOT));stage="source_link_frequency_second";set.invoke(link,false,frequencySecond(port.channel));be.setChanged();
        }
    }
    private void verifyPilotAt(BlockPos center,boolean left,boolean right)throws Exception{verifyPilotAt(center,left,right,false);}
    private void verifyPilotAt(BlockPos center,boolean left,boolean right,boolean boost)throws Exception{
        must(level.getBlockState(center.offset(pilot(-1))).getValue(BlockStateProperties.POWERED)==left
            &&level.getBlockState(center.offset(pilot(1))).getValue(BlockStateProperties.POWERED)==right
            &&level.getBlockState(center.offset(BOOST_PILOT)).getValue(BlockStateProperties.POWERED)==boost);
        for(Port port:PORTS){
            boolean enabled=port.channel<0?left:port.channel>0?right:boost;
            BlockPos at=center.offset(port.position);var be=level.getBlockEntity(at);Object link=liveLink(be);
            must(link!=null&&Boolean.valueOf(port.receive).equals(call(link,"isListening")));
            Object key=call(link,"getNetworkKey");ItemStack first=(ItemStack)call(call(key,"getFirst"),"getStack"),second=(ItemStack)call(call(key,"getSecond"),"getStack");
            must(ItemStack.isSameItemSameComponents(first,new ItemStack(Items.COPPER_INGOT))
                &&ItemStack.isSameItemSameComponents(second,frequencySecond(port.channel)));
            int signal=((Number)call(be,port.receive?"getReceivedSignal":"getSignal")).intValue();
            boolean powered=level.getBlockState(at).getValue(BlockStateProperties.POWERED);
            if(signal!=(enabled?15:0)||powered!=enabled){
                System.out.printf("TLC_AIRBOOST_LINK_DIAG channel=%d receiver=%d expected=%d signal=%d power=%d%n",port.channel,port.receive?1:0,enabled?1:0,signal,powered?1:0);must(false);
            }
        }
        for(int x:MOTOR_X){boolean enabled=Math.abs(x)==11?boost:x<0?left:right;
            must(level.getBlockState(center.offset(x,4,0)).getValue(BlockStateProperties.LIT)==!enabled
                &&level.getBlockState(center.offset(x,5,0)).getValue(BlockStateProperties.POWERED)==!enabled);
        }
    }
    private void cabinGeometry(BlockPos origin,String label){
        var hull=localCollision(origin,cells.keySet());Vec3 front=v(.5,1,-3.5),rear=v(.5,1,4.5),middle=v(.5,1,1.5);
        supported(hull,front);supported(hull,rear);supported(hull,middle);swept(hull,front,middle);swept(hull,middle,rear);
        for(int side:new int[]{-1,1})ray(origin,pilot(side),front,hull);
        ray(origin,BOOST_PILOT,front,hull);
        for(int z:new int[]{-3,3}){Vec3 q=v(.5,1,z+.5);swept(hull,middle,q);ray(origin,new BlockPos(0,4,z),q,hull);}
        for(int z:new int[]{-5,5})for(int side:new int[]{-1,1}){Vec3 q=v(side*2+.5,1,z<0?-3.5:4.5);swept(hull,z<0?front:rear,q);ray(origin,new BlockPos(side*2,1,z),q,hull);}
        System.out.printf("TLC_AIRBOOST_GEOMETRY phase=%s hull=724 clear_center=1 controls=5 workstations=4 rotors=4 actors=0 player=0%n",label);
    }
    private void seedAssemble()throws Exception{
        stage="source_controls";verifyPilotAt(ANCHOR,false,false);
        for(Cell c:cells.values()){stage="setup_state_"+kind(c);must(matches(c,level.getBlockState(ANCHOR.offset(c.pos))));}
        stage="boost_source_geometry";cabinGeometry(ANCHOR,"source");
        motorSettings();stage="setup_area";Class<?> bci=Class.forName(S+"companion.math.BoundingBox3ic");Object area=Class.forName(S+"companion.math.BoundingBox3i").getConstructor(int.class,int.class,int.class,int.class,int.class,int.class).newInstance(-11,80,33,11,93,47);
        List<BlockPos> source=cells.keySet().stream().map(ANCHOR::offset).toList();stage="setup_assemble";body=Class.forName(S+"api.SubLevelAssemblyHelper").getMethod("assembleBlocks",ServerLevel.class,BlockPos.class,Iterable.class,bci).invoke(null,level,ANCHOR,source,area);
        stage="setup_identity";must(body!=null&&body.getClass().getName().equals(S+"sublevel.ServerSubLevel"));id=(UUID)call(body,"getUniqueId");plot=(BlockPos)call(call(body,"getPlot"),"getCenterBlock");must(id!=null&&!plot.equals(ANCHOR));slot=slots().nextSetBit(0);verifyBody();
        stage="setup_source_clear";for(BlockPos b:source)must(level.getBlockState(b).isAir());
        stage="setup_convention";for(Cell c:cells.values()){Vec3 l=Vec3.atCenterOf(plot.offset(c.pos)),w=transform(l);must(w.distanceTo(Vec3.atCenterOf(ANCHOR.offset(c.pos)))<=.005);}
        System.out.println("TLC_AIRBOOST_ASSEMBLED cells=724 parent=1 roof=5 controls=3 motors=4 actors=0");
    }
    private void verifyBody()throws Exception{must(bodies().size()==1&&bodies().getFirst()==body&&slots().cardinality()==1&&slots().get(slot)&&id.equals(call(body,"getUniqueId"))&&call(body,"getLevel")==level&&!Boolean.TRUE.equals(call(body,"isRemoved"))&&plot.equals(call(call(body,"getPlot"),"getCenterBlock")));}
    private Vec3 transform(Vec3 local)throws Exception{Object pose=call(body,"logicalPose");return (Vec3)call(pose,"transformPosition",Vec3.class,local);}
    private void toggle(BlockPos rel,boolean powered){BlockPos p=plot.offset(rel);BlockState s=level.getBlockState(p);must(s.getBlock() instanceof LeverBlock);if(s.getValue(BlockStateProperties.POWERED)!=powered)((LeverBlock)s.getBlock()).pull(s,level,p,null);must(level.getBlockState(p).getValue(BlockStateProperties.POWERED)==powered);}
    private double pressureAt(Vec3 p)throws Exception{
        Class<?> dim=Class.forName(S+"physics.config.dimension_physics.DimensionPhysicsData"),vc=Class.forName("org.joml.Vector3dc"),v=Class.forName("org.joml.Vector3d");Object at=v.getConstructor(double.class,double.class,double.class).newInstance(p.x,p.y,p.z);double pressure=((Number)dim.getMethod("getAirPressure",net.minecraft.world.level.Level.class,vc).invoke(null,level,at)).doubleValue();must(Double.isFinite(pressure)&&pressure>0);return pressure;
    }
    private void massBalance(){
        // Same exact native MassData ABI used in earlier #407 witness. COM is
        // expressed relative to original plot origin, not a fictional density model.
        try{
            stage="balance_com_abi";Class<?> b=Class.forName(S+"sublevel.ServerSubLevel"),mt=Class.forName(S+"api.physics.mass.MassData"),vt=Class.forName("org.joml.Vector3dc");var lookup=MethodHandles.publicLookup();
            Object tracker=lookup.findVirtual(b,"getMassTracker",MethodType.methodType(mt)).invoke(body);
            mass=(double)lookup.findVirtual(mt,"getMass",MethodType.methodType(double.class)).invoke(tracker);
            Object c=lookup.findVirtual(mt,"getCenterOfMass",MethodType.methodType(vt)).invoke(tracker);
            double x=(double)lookup.findVirtual(vt,"x",MethodType.methodType(double.class)).invoke(c)-plot.getX();
            double y=(double)lookup.findVirtual(vt,"y",MethodType.methodType(double.class)).invoke(c)-plot.getY();
            double z=(double)lookup.findVirtual(vt,"z",MethodType.methodType(double.class)).invoke(c)-plot.getZ();
            stage="balance_com_value";must(Double.isFinite(mass)&&mass>0&&mass<100000&&Double.isFinite(x)&&Double.isFinite(y)&&Double.isFinite(z)&&Math.abs(x)<=8&&y>=0&&y<=12&&Math.abs(z)<=8);localCom=new Vec3(x,y,z);
            double arm=Math.hypot(x-.5,y-5.5);stage="balance_com_line";
            System.out.printf(Locale.ROOT,"TLC_CREWAIR_BALANCE mass=%.3f com_x=%.3f com_y=%.3f com_z=%.3f arm=%.3f%n",mass,x,y,z,arm);must(arm<=.5);
        }catch(Throwable failure){throw abiFailure(failure);}
    }
    private void forceBalance(Frame f,boolean mark){
        // Positive actual native thrust values are already checked at this gate.
        // Force-weighted block-center line measured transverse to native NORTH.
        double sum=0,moment=0;for(int i=0;i<4;i++){must(f.force[i]>=-.001);sum+=f.force[i];moment+=(MOTOR_X[i]+.5)*f.force[i];}
        must(sum>0&&localCom!=null);
        double lineX=moment/sum;
        double arm=Math.hypot(lineX-localCom.x,5.5-localCom.y);must(Double.isFinite(arm));
        if(mark||arm>.5)System.out.printf(Locale.ROOT,"TLC_CREWAIR_FORCE_BALANCE tick=%d line_x=%.3f arm=%.3f%n",level.getGameTime()-at,lineX,arm);
        must(arm<=.5);
    }
    private void heatTarget(double total)throws Exception{
        int target=(int)Math.round(total/2.0);must(target>=1&&target<=500);if(target==knob)return;
        for(int z:new int[]{-3,3}){var b=level.getBlockEntity(plot.offset(0,5,z));must(b!=null&&b.getClass().getName().equals(BURNER));Object k=null;for(Object o:(Collection<?>)call(b,"getAllBehaviours"))if(o.getClass().getName().equals("dev.eriksonn.aeronautics.content.blocks.hot_air.hot_air_burner.HotAirBurnerValueBehaviour")){must(k==null);k=o;}must(k!=null);call(k,"setValue",int.class,target);must(num(k,"getValue")==target);}knob=target;
    }
    private void trim(Frame f,Frame target)throws Exception{
        neutralGas=HeatTrim.neutral(mass,strength,f.pressure);
        int k=HeatTrim.knob(mass,strength,f.pressure,f.center.y-target.center.y,f.vy,f.filled,f.capacity);
        heatTarget(2.0*k);
    }
    private void hoverObservation(Frame f,Frame target){
        System.out.printf(Locale.ROOT,"TLC_CREWAIR_HOVER_OBS tick=%d delta_y=%.3f drift=%.3f vy=%.3f up=%.3f angular=%.3f gas=%.2f fill=%.2f neutral=%.2f target=%d stable=%d%n",level.getGameTime()-at,f.center.y-target.center.y,horizontal(f,target),f.vy,f.up,f.angular,f.gas,f.filled,neutralGas,knob*2,stable);
    }
    private void heat(boolean on){for(int z:new int[]{-3,3})toggle(new BlockPos(0,4,z),on);}
    private void drive(boolean left,boolean right){toggle(pilot(-1),left);toggle(pilot(1),right);}
    private void thrust(boolean on){drive(on,on);}
    private void boost(boolean on){toggle(BOOST_PILOT,on);}
    private Frame sample(boolean heat,boolean leftDrive,boolean rightDrive)throws Exception{return sample(heat,leftDrive,rightDrive,false);}
    private Frame sample(boolean heat,boolean leftDrive,boolean rightDrive,boolean boostDrive)throws Exception{
        String phaseStage=stage;stage=phaseStage+"_body";verifyBody();stage=phaseStage+"_cells";for(Cell c:cells.values())must(matches(c,level.getBlockState(plot.offset(c.pos))));
        stage=phaseStage+"_pilot";verifyPilotAt(plot,leftDrive,rightDrive,boostDrive);
        stage=phaseStage+"_pose";
        Object pose=call(body,"logicalPose");Vec3 scale=vector(call(pose,"scale"));must(scale.distanceTo(new Vec3(1,1,1))<.001);
        Vec3 center=transform(Vec3.atCenterOf(plot)),up=transform(Vec3.atCenterOf(plot.above())).subtract(center).normalize(),forward=transform(Vec3.atCenterOf(plot.north())).subtract(center).normalize();must(Double.isFinite(center.x)&&Double.isFinite(center.y)&&Double.isFinite(center.z)&&up.y>.65);
        // Full convex bounding box corners keep all fixture cells inside owned clear volume.
        stage=phaseStage+"_hull";for(int x:new int[]{-12,13})for(int y:new int[]{0,15})for(int z:new int[]{-7,8}){Vec3 w=transform(new Vec3(plot.getX()+x,plot.getY()+y,plot.getZ()+z));must(w.x>=XMIN+1&&w.x<=XMAX&&w.z>=ZMIN+1&&w.z<=ZMAX&&w.y>=YMIN+.94&&w.y<=YMAX-1);}
        stage=phaseStage+"_actors";must(level.getEntitiesOfClass(Entity.class,new AABB(XMIN,YMIN,ZMIN,XMAX+1,YMAX+1,ZMAX+1)).isEmpty());
        stage=phaseStage+"_handle";var handleClass=Class.forName(S+"api.physics.handle.RigidBodyHandle");var vec=Class.forName("org.joml.Vector3d");Object handle=handleClass.getMethod("of",Class.forName(S+"sublevel.ServerSubLevel")).invoke(null,body);must(handle!=null&&Boolean.TRUE.equals(call(handle,"isValid")));double angular=vector(call(handle,"getAngularVelocity",vec,vec.getConstructor().newInstance())).length();Vec3 velocity=vector(call(handle,"getLinearVelocity",vec,vec.getConstructor().newInstance()));double vy=velocity.y;
        stage=phaseStage+"_burner";double gas=0;Object balloon=null;int associations=0;for(int z:new int[]{-3,3}){var b=level.getBlockEntity(plot.offset(0,5,z));must(b!=null&&b.getClass().getName().equals(BURNER));double signal=num(b,"getSignalStrength"),out=num(b,"getGasOutput");must(heat?signal==15&&out>0:signal==0&&out==0);gas+=out;Object q=call(b,"getBalloon");if(q!=null){associations++;must(q.getClass().getName().equals(BALLOON)&&Boolean.TRUE.equals(call(q,"isValid")));if(balloon==null)balloon=q;else must(q==balloon);}}
        stage=phaseStage+"_balloon";int cap=balloon==null?0:(int)num(balloon,"getCapacity");double lift=balloon==null?0:num(balloon,"getTotalLift"),filled=balloon==null?0:num(balloon,"getTotalFilledVolume");if(balloon!=null){must(cap>0&&filled>=0&&filled<=cap+.01&&lift>=0&&((Collection<?>)call(balloon,"getHeaters")).size()<=2);if(associations!=2)cap=0;else must(((Collection<?>)call(balloon,"getHeaters")).size()==2);}
        double[] rpm=new double[4],raw=new double[4],force=new double[4],airflow=new double[4],scaleFlow=new double[4],motor=new double[4];int i=0;
        for(int x:MOTOR_X){
            stage=phaseStage+"_clutch";boolean moving=Math.abs(x)==11?boostDrive:x<0?leftDrive:rightDrive;
            must(level.getBlockState(plot.offset(x,5,0)).getValue(BlockStateProperties.POWERED)==!moving);
            stage=phaseStage+"_motor";var m=level.getBlockEntity(plot.offset(x,5,1));must(m!=null&&m.getClass().getName().equals("com.simibubi.create.content.kinetics.motor.CreativeMotorBlockEntity"));motor[i]=num(m,"getGeneratedSpeed");must(motor[i]==-LAB_RPM);
            stage=phaseStage+"_prop";var b=level.getBlockEntity(plot.offset(x,5,-1));must(b!=null&&b.getClass().getName().equals("dev.eriksonn.aeronautics.content.blocks.propeller.small.wooden.WoodenPropellerBlockEntity")&&call(b,"getBlockDirection")==net.minecraft.core.Direction.NORTH);
            stage=phaseStage+"_prop_read";rpm[i]=num(b,"getSpeed");raw[i]=num(b,"getThrust");force[i]=num(b,"getScaledThrust");airflow[i]=num(b,"getAirflow");scaleFlow[i]=num(b,"getAirflowScaling");double p=num(b,"getCurrentAirPressure");must(p>=0&&scaleFlow[i]>=0&&scaleFlow[i]<=1);i++;
        }
        stage=phaseStage+"_pressure";double air=pressureAt(transform(Vec3.atCenterOf(plot.offset(0,8,0))));stage=phaseStage;
        return new Frame(center,forward,up.y,angular,vy,velocity.x,velocity.z,gas,lift,filled,cap,rpm[0],rpm[1],raw[0],raw[1],force[0],force[1],airflow[0],airflow[1],scaleFlow[0],scaleFlow[1],motor[0],motor[1],air,rpm,raw,force,airflow,scaleFlow);
    }
    private static double aligned(Frame a,Frame target){Vec3 d=a.center.subtract(target.center);return d.x*target.forward.x+d.z*target.forward.z;}
    private void motionObservation(String label,Frame f,Frame target){
        must(label.equals("CRUISE")||label.equals("STOP"));
        double speed=f.vx*target.forward.x+f.vz*target.forward.z;
        System.out.printf(Locale.ROOT,"TLC_CREWAIR_%s_OBS tick=%d delta_y=%.3f up=%.3f angular=%.3f forward=%.3f speed=%.3f motor_left=%.2f motor_right=%.2f rpm_left=%.2f rpm_right=%.2f raw_left=%.3f raw_right=%.3f thrust_left=%.3f thrust_right=%.3f airflow_left=%.3f airflow_right=%.3f scale_left=%.3f scale_right=%.3f%n",label,level.getGameTime()-at,f.center.y-target.center.y,f.up,f.angular,aligned(f,target),speed,f.motorLeft,f.motorRight,f.left,f.right,f.rawLeft,f.rawRight,f.thrustLeft,f.thrustRight,f.airLeft,f.airRight,f.flowLeft,f.flowRight);
    }
    private void mark(String msg,Frame f){System.out.printf(Locale.ROOT,"TLC_CREWAIR_%s tick=%d capacity=%d gas=%.2f fill=%.2f lift=%.2f up=%.3f rpm_left=%.2f rpm_right=%.2f thrust_left=%.3f thrust_right=%.3f pressure=%.4f%n",msg,level.getGameTime()-at,f.capacity,f.gas,f.filled,f.lift,f.up,f.left,f.right,f.thrustLeft,f.thrustRight,f.pressure);}
    private static double horizontal(Frame a,Frame b){return Math.hypot(a.center.x-b.center.x,a.center.z-b.center.z);}
    private void next(int n){phase=n;phaseAt=level.getGameTime();stable=0;}
    private static double yaw(Frame f,Frame target){
        var a=target.forward;var b=f.forward;
        double angle=Math.toDegrees(Math.atan2(a.z*b.x-a.x*b.z,a.x*b.x+a.z*b.z));
        must(Double.isFinite(angle));return angle;
    }
    private void transitionSafety()throws Exception{
        verifyBody();Vec3 center=transform(Vec3.atCenterOf(plot)),up=transform(Vec3.atCenterOf(plot.above())).subtract(center).normalize();
        must(Double.isFinite(center.x)&&Double.isFinite(center.y)&&Double.isFinite(center.z)&&up.y>=.94);
        Frame target=phase==6||phase==12?cruiseStart:(phase==8||phase==10?turnStart:stopStart);
        must(target!=null&&Math.abs(center.y-target.center.y)<=3);
        var handleClass=Class.forName(S+"api.physics.handle.RigidBodyHandle");var vec=Class.forName("org.joml.Vector3d");
        Object h=handleClass.getMethod("of",Class.forName(S+"sublevel.ServerSubLevel")).invoke(null,body);
        must(h!=null&&Boolean.TRUE.equals(call(h,"isValid"))&&vector(call(h,"getAngularVelocity",vec,vec.getConstructor().newInstance())).length()<=.3);
        var velocity=vector(call(h,"getLinearVelocity",vec,vec.getConstructor().newInstance()));must(Math.hypot(velocity.x,velocity.z)<=12);
        must(level.getEntitiesOfClass(Entity.class,new AABB(XMIN,YMIN,ZMIN,XMAX+1,YMAX+1,ZMAX+1)).isEmpty());
        for(int x:new int[]{-12,13})for(int y:new int[]{0,15})for(int z:new int[]{-7,8}){
            Vec3 w=transform(new Vec3(plot.getX()+x,plot.getY()+y,plot.getZ()+z));
            must(w.x>=XMIN+1&&w.x<=XMAX&&w.z>=ZMIN+1&&w.z<=ZMAX&&w.y>=YMIN+.94&&w.y<=YMAX-1);
        }
    }
    private void nativeProps(Frame f,boolean left,boolean right){nativeProps(f,left,right,false);}
    private void nativeProps(Frame f,boolean left,boolean right,boolean boost){
        for(int i=0;i<4;i++)if(i<2?(i==0?left:right):boost)must(Math.abs(f.rpm[i])>.1&&f.raw[i]<-.01&&f.force[i]>.01);
        else must(Math.abs(f.rpm[i])<.01&&Math.abs(f.raw[i])<.05&&Math.abs(f.force[i])<.05);
    }
    private void decay(Frame f,Frame start,long dt,int first,int end)throws Exception{
        for(int i=first;i<end;i++){
            double rawStart=Math.abs(start.raw[i]);must(rawStart<=LAB_RPM+.001);
            double bound=Math.max(.05,(LAB_RPM-(LAB_RPM-rawStart)*.85*.85)*Math.pow(.85,dt-2)+.001);
            if(Math.abs(f.rpm[i])>=.01||Math.abs(f.force[i])>=.05||Math.abs(f.raw[i])>bound)
                System.out.printf(Locale.ROOT,"TLC_AIRBOOST_DECAY_DIAG rotor=%d tick=%d rpm=%.4f raw=%.4f force=%.4f bound=%.4f%n",i,dt,f.rpm[i],f.raw[i],f.force[i],bound);
            must(Math.abs(f.rpm[i])<.01&&Math.abs(f.force[i])<.05&&Math.abs(f.raw[i])<=bound);
            if(dt>=80){must(Math.abs(f.raw[i])<.05);must(Boolean.FALSE.equals(call(level.getBlockEntity(plot.offset(MOTOR_X[i],5,-1)),"isActive")));}
        }
    }
    private static String four(double[] values){must(values.length==4);return String.format(Locale.ROOT,"%.4f,%.4f,%.4f,%.4f",values[0],values[1],values[2],values[3]);}
    private void safeMotion(Frame f,Frame target){
        must(f.up>=.94&&f.angular<=.3&&Math.abs(f.center.y-target.center.y)<=3);
    }
    private boolean stopped(Frame f,long dt){
        boolean good=dt>=80&&Math.hypot(f.vx,f.vz)<=.2&&Math.abs(f.vy)<=.2&&f.angular<=.05
            &&lastStable!=null&&lastStable.distanceTo(f.center)<=.05;
        lastStable=f.center;if(good)stable++;else stable=0;
        return stable>=40;
    }
    private void tick(ServerTickEvent.Post e){
        if(!scoped||finished||e.getServer()!=server)return;try{
            guard();long now=level.getGameTime(),dt=now-phaseAt;
            if(phase==0){if(dt<100)return;stage="chunks";for(var c:chunks)must(level.hasChunk(c.x,c.z));
                if(ready&&mode.equals("cold")){stage="ready_cold_bind";bindReadyCold();next(4);return;}
                stage="setup";seedPlace();next(1);return;}
            if(phase==1){if(dt<40)return;stage="source_link_tune";tuneLinks();next(2);return;}
            if(phase==2){if(dt<40)return;stage="source_link_check";seedAssemble();next(3);return;}
            if(phase==3){
                stage="idle";if(dt<40)return;baseline=sample(false,false,false);nativeProps(baseline,false,false);
                massBalance();mark("IDLE",baseline);
                stage="boost_mapped_geometry";cabinGeometry(plot,"mapped");
                System.out.println("TLC_AIRBOOST_LINKS_IDLE_PASS transmitters=3 receiver_zero=4 torch_lit=4 clutch_stop=4");
                must(baseline.pressure>0);Object burner=level.getBlockEntity(plot.offset(0,5,-3));
                strength=num(call(burner,"getLiftingGasType"),"getLiftStrength");must(strength>0);
                neutralGas=mass/(strength*baseline.pressure);must(neutralGas>0&&neutralGas*1.08<455);
                heatTarget(neutralGas*1.08);if(!ready)heat(true);next(4);return;
            }
            if(ready&&phase==4){
                stage="ready_rest";if(dt<40)return;Frame f=sample(false,false,false);nativeProps(f,false,false);verifyQuay();verifyReadySettings(f);
                must(dt<=120);stable++;
                if(stable>=40){
                    if(mode.equals("seed"))Files.writeString(root.resolve(".body"),id+" "+slot+" "+knob+"\n",StandardCharsets.US_ASCII,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS);
                    System.out.printf("TLC_AIRREADY_PASS mode=%s body=1 cells=698 quay=11 motors=256 knob=%d heat_off=2 drives_off=2 roof_off=1 rotors_inactive=2 rules_retained=1 stable=40 actors=0 player=0%n",mode,knob);finish(true);
                }return;
            }
            if(phase==4){
                stage="fill";if(boarding){stage="board_departure_clear";boardDepartureClear();stage="fill";}if(dt<10)return;Frame f=sample(true,false,false);nativeProps(f,false,false);
                if(dt%20==0)mark("FILL",f);must(dt<1800);if(f.capacity>0)must(f.capacity*strength*f.pressure>mass*1.02);
                if(f.capacity>0&&f.filled>0&&f.lift>0&&f.center.y-baseline.center.y>=3){
                    mark("LIFT",f);hoverStart=f;trim(f,hoverStart);next(5);
                }return;
            }
            if(phase==5){
                stage="hover";if(boarding){stage="board_departure_clear";boardDepartureClear();stage="hover";}Frame f=sample(true,false,false);nativeProps(f,false,false);
                if(f.up>=.94&&f.angular<=.25&&Math.abs(f.center.y-hoverStart.center.y)<=2&&horizontal(f,hoverStart)<=2)stable++;else stable=0;
                if(dt%5==0)trim(f,hoverStart);if(dt%20==0)hoverObservation(f,hoverStart);must(dt<600);
                if(stable>=100){mark("HOVER",f);if(boarding){
                    stage="board_departure_final";verifyQuay();must(f.center.y-baseline.center.y>=3&&boardClearTicks>=100);
                    System.out.println("TLC_AIRPILOT_HOVER_PASS ticks=100 actors=0");
                    System.out.printf(Locale.ROOT,"TLC_AIRBOARD_DEPARTURE_PASS rise=%.4f clearance_samples=%d static=11 actors=0 player=0%n",f.center.y-baseline.center.y,boardClearTicks);finish(true);return;
                }if(precision){turnStart=f;drive(true,false);next(8);}else{cruiseStart=f;thrust(true);next(6);}
                    System.out.println("TLC_AIRPILOT_HOVER_PASS ticks=100 actors=0");}return;
            }
            stage="transition";transitionSafety();
            if(phase==6){
                must(dt<=CRUISE_TICKS);
                // The exact same native redstone propagation window as the prior
                // stock bench is applied at both switch edges. Pose/hull/velocity
                // safety above continues on every tick; no velocity writes.
                if(dt<20||(dt>240&&dt<260))return;
                boolean extra=dt>240;
                stage=extra?"boost_cruise":"inner_cruise";Frame f=sample(true,true,true,extra);nativeProps(f,true,true,extra);safeMotion(f,cruiseStart);
                stage=extra?"boost_force_balance":"inner_force_balance";forceBalance(f,dt%20==0);
                if(dt%5==0)trim(f,cruiseStart);
                double forward=aligned(f,cruiseStart),distance=horizontal(cruiseStart,f),speed=f.vx*cruiseStart.forward.x+f.vz*cruiseStart.forward.z;
                must(Double.isFinite(speed)&&Math.hypot(f.vx,f.vz)<=12&&forward>=0&&forward<=240);
                if(dt%WINDOW_TICKS==0){
                    double advance=forward-lastCruiseForward,mean=advance/(WINDOW_TICKS/20.0);
                    must(advance>0&&mean<=12&&distance>0&&forward/distance>=.90&&speed>=0);
                    previousWindowMean=lastWindowMean;lastWindowMean=mean;lastCruiseForward=forward;cruiseSamples++;
                    System.out.printf(Locale.ROOT,"TLC_AIRBOOST_WINDOW band=%s ticks=%d step=%.4f cumulative=%.4f mean=%.4f native_speed=%.4f alignment=%.4f up=%.4f angular=%.4f altitude=%.4f airflow=%s scale=%s thrust=%s rpm=%s%n",extra?"boost":"inner",dt,advance,forward,mean,speed,forward/distance,f.up,f.angular,f.center.y-cruiseStart.center.y,four(f.airflow),four(f.flow),four(f.force),four(f.rpm));
                }
                if(dt==240){
                    stage="inner_plateau";must(cruiseSamples==3&&Math.abs(lastWindowMean-previousWindowMean)<=.30&&Math.abs(speed-lastWindowMean)<=.30);
                    baseForward=forward;baseLateA=previousWindowMean;baseLateB=lastWindowMean;
                    System.out.println("TLC_AIRBOOST_ENGAGE stable_inner=1 independent_channel=1 same_body=1 actors=0");boost(true);
                }
                if(dt==CRUISE_TICKS){
                    must(cruiseSamples==6);
                    System.out.printf(Locale.ROOT,"TLC_AIRBOOST_MEASURED ticks=480 windows=6 forward=%.4f base_forward=%.4f boost_forward=%.4f inner_late_a=%.4f inner_late_b=%.4f boost_late_a=%.4f boost_late_b=%.4f native_speed=%.4f target=6.0 actors=0 player=0%n",forward,baseForward,forward-baseForward,baseLateA,baseLateB,previousWindowMean,lastWindowMean,speed);
                    boostCutStart=f;boost(false);next(12);
                }return;
            }
            if(phase==12){
                must(dt<=80);
                if(dt<20)return;
                stage="boost_cut";Frame f=sample(true,true,true,false);safeMotion(f,cruiseStart);
                // Inner pair stays native and active, independent of the two outer
                // clutches. The same strict rotor-rundown limits apply to outers.
                for(int i=0;i<2;i++)must(Math.abs(f.rpm[i])>.1&&f.raw[i]<-.01&&f.force[i]>.01);
                decay(f,boostCutStart,dt,2,4);forceBalance(f,dt%20==0);if(dt%5==0)trim(f,cruiseStart);
                if(dt==80){nativeProps(f,true,true,false);System.out.println("TLC_AIRBOOST_CUT_PASS inner_active=2 outer_inactive=2 ticks=80 actors=0");stopStart=f;thrust(false);lastStable=null;next(7);}return;
            }
            if(phase==7){
                if(dt<20)return;stage="stop_4";Frame f=sample(true,false,false,false);decay(f,stopStart,dt,0,4);safeMotion(f,stopStart);
                if(dt>=80)nativeProps(f,false,false,false);if(dt%5==0)trim(f,stopStart);must(dt<=240);
                if(dt%20==0)System.out.printf(Locale.ROOT,"TLC_AIRBOOST_STOP_OBS ticks=%d horizontal_speed=%.4f vertical_speed=%.4f angular=%.4f up=%.4f rpm=%s raw=%s force=%s stable=%d%n",dt,Math.hypot(f.vx,f.vz),f.vy,f.angular,f.up,four(f.rpm),four(f.raw),four(f.force),stable);
                if(stopped(f,dt)){System.out.println("TLC_AIRBOOST_STOPPED stable=40 same_body=1 rotors_inactive=4 signals_zero=3 actors=0 player=0");finish(true);}return;
            }
            must(false);
        }catch(Exception failure){System.out.println("TLC_AIRPILOT_FAILURE_DIAG stage="+stage+" kind="+category(failure));finish(false);}
    }
    private void finish(boolean ok){if(finished)return;finished=true;
        if(scoped){
            if(!ok&&body!=null&&plot!=null&&server.getPlayerList().getPlayerCount()==0){try{verifyBody();boost(false);thrust(false);heat(false);}catch(Exception ignored){}}
            // Remove only the exact chunk that this run demonstrably owned. On an
            // unexpected topology refuse rather than clearing someone else's state.
            String failureStage=stage;try{releaseForced();}catch(Exception failure){ok=false;failureStage="forced_release";}stage=failureStage;
        }
        System.out.println(ok?"TLC_CREWAIR_PASS mode="+mode:"TLC_CREWAIR_REFUSED stage="+stage+" phase="+phase);
        if(scoped){for(var c:chunks)level.getChunkSource().removeRegionTicket(T,c,2,c);}
    }
}
