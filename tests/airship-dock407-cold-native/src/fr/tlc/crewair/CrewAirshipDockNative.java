package fr.tlc.crewair;

import com.google.gson.JsonParser;
import java.nio.charset.StandardCharsets;
import java.lang.invoke.MethodHandle;
import java.lang.invoke.MethodHandles;
import java.lang.invoke.MethodType;
import java.lang.reflect.Field;
import dev.simulated_team.simulated.content.blocks.docking_connector.DockingConnectorBlockEntity;
import dev.simulated_team.simulated.content.blocks.docking_connector.DockingConnectorBlock;
import dev.simulated_team.simulated.service.SimConfigService;
import dev.ryanhcode.sable.api.physics.constraint.FixedConstraintHandle;
import org.joml.Vector3d;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;
import net.minecraft.core.BlockPos;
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
@Mod("tlc_crew_airship_dock_cold_proof")
public final class CrewAirshipDockNative {
    private static final boolean ACTIVATION=true;
    private static final String P="tlc.crewair.dock.cold.qa.", WORLD="tlc-crew-airship-dock-cold-407", S="dev.ryanhcode.sable.";
    private static final String FIXTURE_SHA="127bf13f533179e39631dc0d0176e6d3c33c7412f451eb8cca34654a52982182";
    private static final String BURNER="dev.eriksonn.aeronautics.content.blocks.hot_air.hot_air_burner.HotAirBurnerBlockEntity";
    private static final String BALLOON="dev.eriksonn.aeronautics.content.blocks.hot_air.balloon.ServerBalloon";
    private static final long SEED=4071202026L;
    private static final BlockPos ANCHOR=new BlockPos(0,80,40);
    private static final ChunkPos FORCED=new ChunkPos(ANCHOR);
    private static final BlockPos ROOF_DOCK=new BlockPos(0,13,0), ROOF_LEVER=new BlockPos(1,13,0);
    private static final BlockPos QUAY=new BlockPos(0,100,40), QUAY_LEVER=new BlockPos(0,101,41);
    private static final ResourceLocation DOCK=ResourceLocation.parse("simulated:docking_connector");
    private static final ResourceLocation PAIRED=ResourceLocation.parse("simulated:paired_docking_connector");
    private static final int LAB_RPM=256;
    // Flat owned flight arena (near origin); exact preflight plus continuous transformed hull checks.
    private static final int XMIN=-35,XMAX=35,ZMIN=-100,ZMAX=100,YMIN=79,YMAX=155;
    private static final TicketType<ChunkPos> T=TicketType.create("tlc_crew_airship",Comparator.comparingLong(ChunkPos::toLong));
    private record Cell(BlockPos pos,BlockState exact,boolean powerMutable){}
    private record Frame(Vec3 center,Vec3 forward,double up,double angular,double vy,double vx,double vz,double gas,double lift,double filled,int capacity,double left,double right,double rawLeft,double rawRight,double thrustLeft,double thrustRight,double airLeft,double airRight,double flowLeft,double flowRight,double motorLeft,double motorRight,double pressure){}
    private final Map<BlockPos,Cell> cells=new LinkedHashMap<>();
    private final Set<ChunkPos> chunks=new LinkedHashSet<>();
    private DedicatedServer server; private ServerLevel level; private Path root;private String mode,nonce;
    private Object container,body; private MethodHandle loaded,occupied; private UUID id; private BlockPos plot; private int slot;
    private long began,at,phaseAt;private int phase,stable,cruiseSamples;private boolean finished,scoped,ownedForced;
    private Frame baseline,hoverStart,cruiseStart,stopStart;private Vec3 lastStop,localCom;private double neutralGas,mass,strength;private int knob=-1;
    private String stage="scope";
    private DockingConnectorBlockEntity roof,quay;
    private Field dockHandle,virtualLock;
    private FixedConstraintHandle heldHandle;
    private Vec3 dockCenter;
    private Frame releaseStart;
    private double maxDockDrift,maxImpulse,minFilledRatio=1,minActualLiftRatio=1;
    private int loadedTicks;
    private double baseY;private Vec3 savedCenter,savedForward,savedUp;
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
        for(int x=-1;x<=1;x++){
            BlockPos p=new BlockPos(x,12,0);
            must(cells.put(p,new Cell(p,Blocks.SPRUCE_PLANKS.defaultBlockState(),false))==null);
        }
        must(cells.put(ROOF_DOCK,new Cell(ROOF_DOCK,expected("simulated:docking_connector[facing=up,powered=false]"),true))==null);
        must(cells.put(ROOF_LEVER,new Cell(ROOF_LEVER,expected("minecraft:lever[face=floor,facing=north,powered=false]"),true))==null);
        must(cells.size()==692);
    }
    private void started(ServerStartedEvent e){if(!(e.getServer() instanceof DedicatedServer d))return;server=d;level=d.overworld();try{
        scope();mode=System.getProperty(P+"mode","");nonce=System.getProperty(P+"nonce","");root=Path.of(System.getProperty(P+"root",""));must(Set.of("seed","cold").contains(mode)&&nonce.matches("[0-9a-f]{32}")&&root.isAbsolute()&&root.normalize().equals(root)&&root.toRealPath().equals(root)&&root.getFileName().toString().equals(WORLD+"-"+nonce)&&Path.of("").toRealPath().equals(root));
        must(root.resolve(WORLD).toRealPath().equals(root.resolve(WORLD))&&server.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize().equals(root.resolve(WORLD)));
        Path seal=root.resolve(".tlc-seal");String expected="TLC_CREW_AIRSHIP "+mode+" "+nonce+"\n";must(Files.isRegularFile(seal,LinkOption.NOFOLLOW_LINKS)&&Files.size(seal)==expected.length()&&Files.readString(seal,StandardCharsets.US_ASCII).equals(expected));
        scoped=true;stage="fixture";loadFixture();
        if(mode.equals("seed")){
            must(!Files.exists(root.resolve(".body"),LinkOption.NOFOLLOW_LINKS));
            level.getGameRules().getRule(GameRules.RULE_DOMOBSPAWNING).set(false,server);
            level.getGameRules().getRule(GameRules.RULE_DOFIRETICK).set(false,server);
        }else{
            Path marker=root.resolve(".body");
            must(Files.isRegularFile(marker,LinkOption.NOFOLLOW_LINKS)&&Files.size(marker)<512);
            String raw=Files.readString(marker,StandardCharsets.US_ASCII);String[] a=raw.trim().split(" ");
            must(a.length==12);id=UUID.fromString(a[0]);slot=Integer.parseInt(a[1]);baseY=Double.valueOf(a[2]);
            savedCenter=new Vec3(Double.valueOf(a[3]),Double.valueOf(a[4]),Double.valueOf(a[5]));
            savedForward=new Vec3(Double.valueOf(a[6]),Double.valueOf(a[7]),Double.valueOf(a[8]));
            savedUp=new Vec3(Double.valueOf(a[9]),Double.valueOf(a[10]),Double.valueOf(a[11]));
            must(slot>=0&&slot<1048576&&Double.isFinite(baseY)&&baseY>=79&&baseY<=82
                &&Double.isFinite(savedCenter.x)&&Double.isFinite(savedCenter.y)&&Double.isFinite(savedCenter.z)
                &&savedCenter.y-baseY>=2&&Math.abs(savedForward.length()-1)<.001&&Math.abs(savedUp.length()-1)<.001
                &&Math.abs(savedForward.dot(savedUp))<.001&&savedUp.y>=.94&&raw.equals(checkpointText(savedCenter,savedForward,savedUp)));
        }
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
        // Fixed overhead mast placed before the hull exists or its pose is sampled.
        stage="fixed_quay";
        for(int y=80;y<=101;y++)set(new BlockPos(13,y,40),Blocks.SPRUCE_PLANKS.defaultBlockState());
        for(int x=0;x<13;x++)set(new BlockPos(x,101,40),Blocks.SPRUCE_PLANKS.defaultBlockState());
        set(QUAY,expected("simulated:docking_connector[facing=down,powered=false]"));
        var lever=expected("minecraft:lever[face=wall,facing=south,powered=false]");
        must(lever.canSurvive(level,QUAY_LEVER));set(QUAY_LEVER,lever);
        System.out.println("TLC_AIRDOCK_QUAY_PREBUILT fixed=1 powered=0 height_variant=2");
    }
    private boolean matches(Cell c,BlockState actual){if(!actual.is(c.exact.getBlock()))return false;for(var p:c.exact.getProperties()){if(c.powerMutable&&p==BlockStateProperties.POWERED)continue;
        // Exact stock connector tick changes EXTENDED only; do not make other
        // cells/properties mutable. Native extension/pair/retraction checked below.
        if(c.pos.equals(ROOF_DOCK)&&p==DockingConnectorBlock.EXTENDED)continue;
        if(!actual.hasProperty(p)||!actual.getValue(p).equals(c.exact.getValue(p)))return false;}return true;}
    private void set(BlockPos p,BlockState b){must(level.getBlockState(p).isAir());must(level.setBlockAndUpdate(p,b));}
    private static String kind(Cell c){
        String id=BuiltInRegistries.BLOCK.getKey(c.exact.getBlock()).toString();
        return switch(id){case "minecraft:lever"-> c.pos.equals(ROOF_LEVER)?"dock_control":c.pos.getX()==0?"heat_control":"prop_control";case "aeronautics:adjustable_burner"->"burner";case "aeronautics:white_envelope"->"envelope";case "aeronautics:wooden_propeller"->"propeller";case "create:creative_motor"->"motor";case "create:clutch"->"clutch";case "minecraft:spruce_planks"->"hull";default->"workstation";};
    }
    private void motorSettings()throws Exception{
        for(int x:new int[]{-7,7}){
            stage="setup_motor_type";var p=ANCHOR.offset(x,5,1);var motor=level.getBlockEntity(p);
            must(motor!=null&&motor.getClass().getName().equals("com.simibubi.create.content.kinetics.motor.CreativeMotorBlockEntity"));
            // Create 6.0.10 converts a positive knob to signed speed using facing axis.
            // NORTH is negative Z; both stock source motors must therefore report -LAB_RPM.
            stage="setup_motor_facing";must(level.getBlockState(p).getValue(BlockStateProperties.FACING)==net.minecraft.core.Direction.NORTH);
            stage="setup_motor_knob";var knob=motor.getClass().getField("generatedSpeed").get(motor);call(knob,"setValue",int.class,LAB_RPM);must(num(knob,"getValue")==LAB_RPM);
            stage="setup_motor_signed";must(num(motor,"getGeneratedSpeed")==-LAB_RPM);
        }
        System.out.println("TLC_CREWAIR_SETUP_MOTORS knob="+LAB_RPM+" generated="+(-LAB_RPM)+" count=2");
    }
    private void seedSetup()throws Exception{
        stage="setup_container";nativeContainer();stage="setup_empty";must(bodies().isEmpty()&&slots().isEmpty());preflight();
        // Place support/main solids before adjacent lever states; never use external force.
        for(Cell c:cells.values())if(!(c.exact.getBlock() instanceof LeverBlock)){stage="setup_place_"+kind(c);set(ANCHOR.offset(c.pos),c.exact);}
        for(Cell c:cells.values())if(c.exact.getBlock() instanceof LeverBlock){BlockPos p=ANCHOR.offset(c.pos);stage="setup_support_"+kind(c);must(c.exact.canSurvive(level,p));stage="setup_place_"+kind(c);set(p,c.exact);}
        for(Cell c:cells.values()){stage="setup_state_"+kind(c);must(matches(c,level.getBlockState(ANCHOR.offset(c.pos))));}
        motorSettings();stage="setup_area";Class<?> bci=Class.forName(S+"companion.math.BoundingBox3ic");Object area=Class.forName(S+"companion.math.BoundingBox3i").getConstructor(int.class,int.class,int.class,int.class,int.class,int.class).newInstance(-7,80,33,7,93,47);
        List<BlockPos> source=cells.keySet().stream().map(ANCHOR::offset).toList();stage="setup_assemble";body=Class.forName(S+"api.SubLevelAssemblyHelper").getMethod("assembleBlocks",ServerLevel.class,BlockPos.class,Iterable.class,bci).invoke(null,level,ANCHOR,source,area);
        stage="setup_identity";must(body!=null&&body.getClass().getName().equals(S+"sublevel.ServerSubLevel"));id=(UUID)call(body,"getUniqueId");plot=(BlockPos)call(call(body,"getPlot"),"getCenterBlock");must(id!=null&&!plot.equals(ANCHOR));slot=slots().nextSetBit(0);verifyBody();
        stage="setup_source_clear";for(BlockPos b:source)must(level.getBlockState(b).isAir());
        stage="setup_convention";for(Cell c:cells.values()){Vec3 l=Vec3.atCenterOf(plot.offset(c.pos)),w=transform(l);must(w.distanceTo(Vec3.atCenterOf(ANCHOR.offset(c.pos)))<=.005);}
        bindDock();
        System.out.println("TLC_AIRDOCK_HULL_ASSEMBLED cells=692 original=687 roof_delta=5 actors=0");
        System.out.println("TLC_CREWAIR_ASSEMBLED cells=692 parent=1 workstations=4");
    }
    private void bindDock()throws Exception{
        stage="dock_abi";
        must(level.getBlockEntity(plot.offset(ROOF_DOCK)) instanceof DockingConnectorBlockEntity
             &&level.getBlockEntity(QUAY) instanceof DockingConnectorBlockEntity);
        roof=(DockingConnectorBlockEntity)level.getBlockEntity(plot.offset(ROOF_DOCK));
        quay=(DockingConnectorBlockEntity)level.getBlockEntity(QUAY);
        dockHandle=DockingConnectorBlockEntity.class.getDeclaredField("constraintHandle");
        virtualLock=DockingConnectorBlockEntity.class.getDeclaredField("virtualLock");
        must(dockHandle.getType()==FixedConstraintHandle.class&&virtualLock.getType()==boolean.class
             &&dockHandle.trySetAccessible()&&virtualLock.trySetAccessible());
        dockIdentity();
        var cfg=SimConfigService.INSTANCE.server().physics;
        double angle=cfg.dockingConnectorAngleTolerance.get(),distance=cfg.dockingConnectorDistanceTolerance.get(),
            force=cfg.dockingConnectorStrength.get();
        must(angle==20.0&&distance==.5&&force==1000.0);
        System.out.println("TLC_AIRDOCK_CONFIG_STOCK angle=20 distance=0.5 strength=1000");
    }
    private static String vectorText(Vec3 v){
        return Double.toHexString(v.x)+" "+Double.toHexString(v.y)+" "+Double.toHexString(v.z);
    }
    private Vec3 actualUp()throws Exception{
        return transform(Vec3.atCenterOf(plot.above())).subtract(transform(Vec3.atCenterOf(plot))).normalize();
    }
    private String checkpointText(Vec3 center,Vec3 forward,Vec3 up){
        return id+" "+slot+" "+Double.toHexString(baseY)+" "+vectorText(center)+" "
            +vectorText(forward)+" "+vectorText(up)+"\n";
    }
    private double savedBasisDelta(Frame f)throws Exception{
        double delta=Math.max(f.forward.distanceTo(savedForward),actualUp().distanceTo(savedUp));
        must(Double.isFinite(delta)&&delta<=.08);return delta;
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
        double sum=f.thrustLeft+f.thrustRight;must(sum>0&&localCom!=null);
        double lineX=(-6.5*f.thrustLeft+7.5*f.thrustRight)/sum;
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
    private void thrust(boolean on){for(int x:new int[]{-7,7})toggle(new BlockPos(x,4,0),!on);}
    private Frame sample(boolean heat,boolean moving)throws Exception{
        String phaseStage=stage;stage=phaseStage+"_body";verifyBody();stage=phaseStage+"_cells";for(Cell c:cells.values())must(matches(c,level.getBlockState(plot.offset(c.pos))));
        stage=phaseStage+"_pose";
        Object pose=call(body,"logicalPose");Vec3 scale=vector(call(pose,"scale"));must(scale.distanceTo(new Vec3(1,1,1))<.001);
        Vec3 center=transform(Vec3.atCenterOf(plot)),up=transform(Vec3.atCenterOf(plot.above())).subtract(center).normalize(),forward=transform(Vec3.atCenterOf(plot.north())).subtract(center).normalize();must(Double.isFinite(center.x)&&Double.isFinite(center.y)&&Double.isFinite(center.z)&&up.y>.65);
        // Full convex bounding box corners keep all fixture cells inside owned clear volume.
        stage=phaseStage+"_hull";for(int x:new int[]{-7,8})for(int y:new int[]{0,16})for(int z:new int[]{-7,8}){Vec3 w=transform(new Vec3(plot.getX()+x,plot.getY()+y,plot.getZ()+z));must(w.x>=XMIN+1&&w.x<=XMAX&&w.z>=ZMIN+1&&w.z<=ZMAX&&w.y>=YMIN+.94&&w.y<=YMAX-1);}
        stage=phaseStage+"_actors";must(level.getEntitiesOfClass(Entity.class,new AABB(XMIN,YMIN,ZMIN,XMAX+1,YMAX+1,ZMAX+1)).isEmpty());
        stage=phaseStage+"_handle";var handleClass=Class.forName(S+"api.physics.handle.RigidBodyHandle");var vec=Class.forName("org.joml.Vector3d");Object handle=handleClass.getMethod("of",Class.forName(S+"sublevel.ServerSubLevel")).invoke(null,body);must(handle!=null&&Boolean.TRUE.equals(call(handle,"isValid")));double angular=vector(call(handle,"getAngularVelocity",vec,vec.getConstructor().newInstance())).length();Vec3 velocity=vector(call(handle,"getLinearVelocity",vec,vec.getConstructor().newInstance()));double vy=velocity.y;
        stage=phaseStage+"_burner";double gas=0;Object balloon=null;int associations=0;for(int z:new int[]{-3,3}){var b=level.getBlockEntity(plot.offset(0,5,z));must(b!=null&&b.getClass().getName().equals(BURNER));double signal=num(b,"getSignalStrength"),out=num(b,"getGasOutput");must(heat?signal==15&&out>0:signal==0&&out==0);gas+=out;Object q=call(b,"getBalloon");if(q!=null){associations++;must(q.getClass().getName().equals(BALLOON)&&Boolean.TRUE.equals(call(q,"isValid")));if(balloon==null)balloon=q;else must(q==balloon);}}
        stage=phaseStage+"_balloon";int cap=balloon==null?0:(int)num(balloon,"getCapacity");double lift=balloon==null?0:num(balloon,"getTotalLift"),filled=balloon==null?0:num(balloon,"getTotalFilledVolume");if(balloon!=null){must(cap>0&&filled>=0&&filled<=cap+.01&&lift>=0&&((Collection<?>)call(balloon,"getHeaters")).size()<=2);if(associations!=2)cap=0;else must(((Collection<?>)call(balloon,"getHeaters")).size()==2);}
        double[] rpm=new double[2],raw=new double[2],force=new double[2],airflow=new double[2],scaleFlow=new double[2],motor=new double[2];int i=0;
        for(int x:new int[]{-7,7}){
            stage=phaseStage+"_clutch";must(level.getBlockState(plot.offset(x,5,0)).getValue(BlockStateProperties.POWERED)==!moving);
            stage=phaseStage+"_motor";var m=level.getBlockEntity(plot.offset(x,5,1));must(m!=null&&m.getClass().getName().equals("com.simibubi.create.content.kinetics.motor.CreativeMotorBlockEntity"));motor[i]=num(m,"getGeneratedSpeed");must(motor[i]==-LAB_RPM);
            stage=phaseStage+"_prop";var b=level.getBlockEntity(plot.offset(x,5,-1));must(b!=null&&b.getClass().getName().equals("dev.eriksonn.aeronautics.content.blocks.propeller.small.wooden.WoodenPropellerBlockEntity")&&call(b,"getBlockDirection")==net.minecraft.core.Direction.NORTH);
            stage=phaseStage+"_prop_read";rpm[i]=num(b,"getSpeed");raw[i]=num(b,"getThrust");force[i]=num(b,"getScaledThrust");airflow[i]=num(b,"getAirflow");scaleFlow[i]=num(b,"getAirflowScaling");double p=num(b,"getCurrentAirPressure");must(p>=0&&scaleFlow[i]>=0&&scaleFlow[i]<=1);i++;
        }
        stage=phaseStage+"_pressure";double air=pressureAt(transform(Vec3.atCenterOf(plot.offset(0,8,0))));stage=phaseStage;
        return new Frame(center,forward,up.y,angular,vy,velocity.x,velocity.z,gas,lift,filled,cap,rpm[0],rpm[1],raw[0],raw[1],force[0],force[1],airflow[0],airflow[1],scaleFlow[0],scaleFlow[1],motor[0],motor[1],air);
    }
    private static double aligned(Frame a,Frame target){Vec3 d=a.center.subtract(target.center);return d.x*target.forward.x+d.z*target.forward.z;}
    private void motionObservation(String label,Frame f,Frame target){
        must(label.equals("CRUISE")||label.equals("STOP"));
        double speed=f.vx*target.forward.x+f.vz*target.forward.z;
        System.out.printf(Locale.ROOT,"TLC_CREWAIR_%s_OBS tick=%d delta_y=%.3f up=%.3f angular=%.3f forward=%.3f speed=%.3f motor_left=%.2f motor_right=%.2f rpm_left=%.2f rpm_right=%.2f raw_left=%.3f raw_right=%.3f thrust_left=%.3f thrust_right=%.3f airflow_left=%.3f airflow_right=%.3f scale_left=%.3f scale_right=%.3f%n",label,level.getGameTime()-at,f.center.y-target.center.y,f.up,f.angular,aligned(f,target),speed,f.motorLeft,f.motorRight,f.left,f.right,f.rawLeft,f.rawRight,f.thrustLeft,f.thrustRight,f.airLeft,f.airRight,f.flowLeft,f.flowRight);
    }
    private void mark(String msg,Frame f){System.out.printf(Locale.ROOT,"TLC_CREWAIR_%s tick=%d capacity=%d gas=%.2f fill=%.2f lift=%.2f up=%.3f rpm_left=%.2f rpm_right=%.2f thrust_left=%.3f thrust_right=%.3f pressure=%.4f%n",msg,level.getGameTime()-at,f.capacity,f.gas,f.filled,f.lift,f.up,f.left,f.right,f.thrustLeft,f.thrustRight,f.pressure);}
    private static double horizontal(Frame a,Frame b){return Math.hypot(a.center.x-b.center.x,a.center.z-b.center.z);}
    private void dockIdentity(){
        must(roof!=null&&quay!=null&&level.getBlockEntity(plot.offset(ROOF_DOCK))==roof
            &&level.getBlockEntity(QUAY)==quay&&roof.getLatestSubLevel()==body&&quay.getLatestSubLevel()==null);
        must(roof.getBlockState().getValue(BlockStateProperties.FACING)==net.minecraft.core.Direction.UP
            &&quay.getBlockState().getValue(BlockStateProperties.FACING)==net.minecraft.core.Direction.DOWN
            &&level.getBlockState(QUAY_LEVER).is(Blocks.LEVER));
        for(int y=80;y<=101;y++)must(level.getBlockState(new BlockPos(13,y,40)).is(Blocks.SPRUCE_PLANKS));
        for(int x=0;x<13;x++)must(level.getBlockState(new BlockPos(x,101,40)).is(Blocks.SPRUCE_PLANKS));
    }
    private FixedConstraintHandle roofHandle()throws IllegalAccessException{return (FixedConstraintHandle)dockHandle.get(roof);}
    private static boolean valid(FixedConstraintHandle h){return h!=null&&h.isValid();}
    private boolean freeDock()throws IllegalAccessException{
        return !roof.isLocked()&&!quay.isLocked()&&!roof.hasOtherConnector()&&!quay.hasOtherConnector()
            &&!valid(roofHandle())&&!valid((FixedConstraintHandle)dockHandle.get(quay));
    }
    private double tipGap()throws Exception{return transform(roof.getTipPosition()).distanceTo(quay.getTipPosition());}
    private boolean docked()throws Exception{
        var roofFront=level.getBlockState(plot.offset(ROOF_DOCK).above());
        var quayFront=level.getBlockState(QUAY.below());
        return roof.isLocked()&&quay.isLocked()&&roof.isFeetExtended()&&quay.isFeetExtended()
            &&roof.getBlockState().getValue(DockingConnectorBlock.EXTENDED)&&quay.getBlockState().getValue(DockingConnectorBlock.EXTENDED)
            &&roof.getOtherConnector()==quay&&quay.getOtherConnector()==roof
            &&roof.otherConnectorSubLevelId==null&&id.equals(quay.otherConnectorSubLevelId)
            &&valid(roofHandle())&&!virtualLock.getBoolean(roof)
            &&PAIRED.equals(BuiltInRegistries.BLOCK.getKey(roofFront.getBlock()))
            &&PAIRED.equals(BuiltInRegistries.BLOCK.getKey(quayFront.getBlock()))
            &&roofFront.getValue(BlockStateProperties.FACING)==net.minecraft.core.Direction.DOWN
            &&quayFront.getValue(BlockStateProperties.FACING)==net.minecraft.core.Direction.UP;
    }
    private void quayPower(boolean on){
        var s=level.getBlockState(QUAY_LEVER);must(s.getBlock() instanceof LeverBlock&&server.isSameThread()&&level.players().isEmpty());
        if(s.getValue(BlockStateProperties.POWERED)!=on)((LeverBlock)s.getBlock()).pull(s,level,QUAY_LEVER,null);
        must(level.getBlockState(QUAY_LEVER).getValue(BlockStateProperties.POWERED)==on);
    }
    private void flightAtDock(Frame f,Frame target)throws Exception{
        dockIdentity();must(f.center.y-baseY>=2&&f.up>=.94&&f.angular<=.25
            &&Math.abs(f.left)<.01&&Math.abs(f.right)<.01&&Math.abs(f.rawLeft)<.05&&Math.abs(f.rawRight)<.05
            &&Math.abs(f.thrustLeft)<.05&&Math.abs(f.thrustRight)<.05
            &&horizontal(f,target)<=2&&Math.abs(f.center.y-target.center.y)<=2);
        quayClearance(true);
    }
    /** Conservative transformed 8-corner enclosure of the complete original
     * source roster (x=-7..7, y=0..13, z=-7..7). No source-solid cell can touch
     * the fixed tower at x=13, static connector at y=100 or beam at y=101.
     * The separately verified native paired extension is the only allowed
     * contact; in suspended phases all source-solid bottom faces clear floor.
     */
    private void quayClearance(boolean suspended)throws Exception{
        double maxX=-Double.MAX_VALUE,maxY=-Double.MAX_VALUE,minY=Double.MAX_VALUE;
        for(int x:new int[]{-7,8})for(int y:new int[]{0,14})for(int z:new int[]{-7,8}){
            Vec3 w=transform(new Vec3(plot.getX()+x,plot.getY()+y,plot.getZ()+z));
            must(Double.isFinite(w.x)&&Double.isFinite(w.y)&&Double.isFinite(w.z));
            maxX=Math.max(maxX,w.x);maxY=Math.max(maxY,w.y);minY=Math.min(minY,w.y);
        }
        // Clearance relative to the actual relocated fixed paired-extension
        // voxel at QUAY.below(). Same 0.03 block clearance as V1.
        double freeBelow=QUAY.getY()-1-maxY;
        if(!(maxX<12.97&&freeBelow>.03&&(!suspended||minY>YMIN+1.5))){
            System.out.printf(Locale.ROOT,"TLC_AIRDOCK_CLEARANCE_DIAG free_below=%.4f free_tower=%.4f floor_clear=%.4f tip_delta_y=%.4f%n",
                freeBelow,13-maxX,minY-(YMIN+1),transform(roof.getTipPosition()).y-quay.getTipPosition().y);
            must(false);
        }
    }
    private double dockHold(Frame f)throws Exception{
        flightAtDock(f,hoverStart);
        must(docked()&&roofHandle()==heldHandle&&tipGap()<=.5&&f.center.y-baseY>=2&&f.up>=.94&&f.angular<=.25
            &&Math.abs(f.vy)<.2&&Math.hypot(f.vx,f.vz)<.2);
        maxDockDrift=Math.max(maxDockDrift,f.center.distanceTo(dockCenter));must(maxDockDrift<=.20);
        Vector3d linear=new Vector3d(),angular=new Vector3d();
        heldHandle.getJointImpulses(linear,angular);double impulse=linear.length();
        must(Double.isFinite(impulse)&&Double.isFinite(angular.length()));
        return impulse;
    }
    private void dockDiag(Frame f)throws Exception{
        System.out.printf(Locale.ROOT,"TLC_AIRDOCK_DIAG phase=%d gap=%.4f delta_y=%.4f up=%.4f gas_ratio=%.4f roofExt=%d quayExt=%d roofLock=%d quayLock=%d handle=%d%n",
            phase,tipGap(),f.center.y-baseY,f.up,f.filled/Math.max(1,neutralGas),roof.isExtended()?1:0,quay.isExtended()?1:0,roof.isLocked()?1:0,quay.isLocked()?1:0,valid(roofHandle())?1:0);
    }
    private void next(int n){phase=n;phaseAt=level.getGameTime();stable=0;}
    private void tick(ServerTickEvent.Post e){if(!scoped||finished||e.getServer()!=server)return;try{
        guard();long now=level.getGameTime(),dt=now-phaseAt;
        if(phase==0){
            if(dt<100)return;stage="chunks";for(var c:chunks)must(level.hasChunk(c.x,c.z));
            if(mode.equals("cold")){
                stage="cold_body";nativeContainer();
                must(bodies().size()==1&&slots().cardinality()==1&&slots().get(slot));
                body=bodies().getFirst();must(id.equals(call(body,"getUniqueId")));plot=(BlockPos)call(call(body,"getPlot"),"getCenterBlock");
                verifyBody();for(Cell c:cells.values())must(matches(c,level.getBlockState(plot.offset(c.pos))));
                bindDock();must(roof.powered&&quay.powered);massBalance();
                Object burner=level.getBlockEntity(plot.offset(0,5,-3));strength=num(call(burner,"getLiftingGasType"),"getLiftStrength");must(strength>0);
                next(10);return;
            }
            stage="setup";seedSetup();next(1);return;
        }
        if(phase==1){
            stage="idle";if(dt<40)return;baseline=sample(false,false);baseY=baseline.center.y;massBalance();
            must(freeDock()&&!roof.powered&&!quay.powered);stage="idle";mark("IDLE",baseline);must(baseline.pressure>0);
            Object burner=level.getBlockEntity(plot.offset(0,5,-3));strength=num(call(burner,"getLiftingGasType"),"getLiftStrength");must(strength>0);
            neutralGas=mass/(strength*baseline.pressure);must(neutralGas>0&&neutralGas*1.08<455);
            heatTarget(neutralGas*1.08);heat(true);next(2);return;
        }
        if(phase==2){
            stage="fill";if(dt<10)return;Frame f=sample(true,false);stage="fill_quay_clearance";quayClearance(false);must(freeDock()&&!roof.powered&&!quay.powered);
            if(dt%20==0)mark("FILL",f);must(dt<1800);if(f.capacity>0)must(f.capacity*strength*f.pressure>mass*1.02);
            if(f.capacity>0&&f.filled>0&&f.lift>0&&f.center.y-baseY>=3){
                mark("LIFT",f);hoverStart=f;stage="hover_trim";trim(f,hoverStart);next(3);
            }return;
        }
        if(phase==3){
            stage="hover";Frame f=sample(true,false);stage="hover_quay_clearance";quayClearance(true);must(freeDock()&&!roof.powered&&!quay.powered);
            if(f.up>=.94&&f.angular<=.25&&Math.abs(f.center.y-hoverStart.center.y)<=2&&horizontal(f,hoverStart)<=2)stable++;else stable=0;
            if(dt%5==0){stage="hover_trim";trim(f,hoverStart);}if(dt%20==0)hoverObservation(f,hoverStart);
            stage="hover_timeout";must(dt<600);
            if(stable>=100){flightAtDock(f,hoverStart);mark("HOVER",f);
                System.out.printf(Locale.ROOT,"TLC_AIRDOCK_VERTICAL_HOVER_PASS gap=%.4f delta_y=%.4f ticks=100%n",tipGap(),f.center.y-baseY);
                must(tipGap()<=2.0);quayPower(true);next(4);
            }return;
        }
        if(phase==4){
            stage="dock_single_power";Frame f=sample(true,false);flightAtDock(f,hoverStart);must(freeDock()&&!roof.powered);
            if(dt%5==0)trim(f,hoverStart);if(dt%20==0)dockDiag(f);
            if(quay.isExtended()){if(++stable>=20){System.out.println("TLC_AIRDOCK_SINGLE_POWER_PASS pair=0");toggle(ROOF_LEVER,true);next(5);}}else stable=0;
            must(dt<=100);return;
        }
        if(phase==5){
            stage="dock_capture";Frame f=sample(true,false);flightAtDock(f,hoverStart);if(dt%5==0)trim(f,hoverStart);if(dt%20==0)dockDiag(f);
            if(docked()){
                heldHandle=roofHandle();dockCenter=f.center;maxDockDrift=0;maxImpulse=0;minFilledRatio=1;
                System.out.printf(Locale.ROOT,"TLC_AIRDOCK_LOCK_PASS gap=%.5f delta_y=%.4f reciprocal=1 handle_valid=1 virtual=0%n",tipGap(),f.center.y-baseY);
                neutralGas=HeatTrim.neutral(mass,strength,f.pressure);heatTarget(neutralGas*.90);next(6);
            }else must(dt<=140);return;
        }
        if(phase==6){
            stage="dock_loaded_hold";Frame f=sample(true,false);double impulse=dockHold(f);neutralGas=HeatTrim.neutral(mass,strength,f.pressure);
            var ratio=f.filled/neutralGas;double liftRatio=f.lift*f.pressure/mass;
            if(dt%20==0)dockDiag(f);
            if(ratio<=.97&&liftRatio>0&&liftRatio<=.97){
                loadedTicks++;minFilledRatio=Math.min(minFilledRatio,ratio);minActualLiftRatio=Math.min(minActualLiftRatio,liftRatio);
                maxImpulse=Math.max(maxImpulse,impulse);
            }else{loadedTicks=0;minFilledRatio=1;minActualLiftRatio=1;maxImpulse=0;}
            must(dt<=240);
            if(loadedTicks>=40){
                must(maxImpulse>1e-6);
                System.out.printf(Locale.ROOT,"TLC_AIRDOCK_LOADED_HOLD_PASS ticks=%d fill_ratio_min=%.4f lift_ratio_min=%.4f drift=%.6f impulse=%.6f%n",loadedTicks,minFilledRatio,minActualLiftRatio,maxDockDrift,maxImpulse);
                heatTarget(neutralGas*1.04);next(7);
            }return;
        }
        if(phase==7){
            stage="restore_buoyancy";Frame f=sample(true,false);dockHold(f);
            neutralGas=HeatTrim.neutral(mass,strength,f.pressure);var ratio=f.filled/neutralGas;double liftRatio=f.lift*f.pressure/mass;
            if(dt%20==0)dockDiag(f);
            if(ratio>=.99&&ratio<=1.12&&liftRatio>=.99&&liftRatio<=1.12&&Math.abs(f.vy)<.15){
                if(++stable>=20){
                    if(mode.equals("seed")){
                        stage="checkpoint";verifyBody();must(docked()&&roofHandle()==heldHandle&&f.center.y-baseY>=2);
                        Files.writeString(root.resolve(".body"),checkpointText(f.center,f.forward,actualUp()),StandardCharsets.US_ASCII,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE);
                        System.out.println("TLC_AIRDOCK_COLD_SEED_PASS locked=1 body=1 safe_buoyancy=1 actors=0");
                        finish(true);return;
                    }
                    throw new IllegalStateException("unexpected cold phase");
                }
            }else stable=0;
            must(dt<=240);return;
        }
        if(phase==8){
            stage="dock_release";Frame f=sample(true,false);flightAtDock(f,releaseStart);if(dt%5==0)trim(f,releaseStart);
            if(freeDock()){
                must(!heldHandle.isValid());toggle(ROOF_LEVER,false);System.out.println("TLC_AIRDOCK_RELEASE_PASS handle_invalid=1 reciprocal=0");next(9);
            }else must(dt<=100);return;
        }
        if(phase==9){
            stage="release_hover";Frame f=sample(true,false);flightAtDock(f,releaseStart);must(freeDock());if(dt%5==0)trim(f,releaseStart);
            if(roof.isRetracted()&&quay.isRetracted()
                &&!roof.getBlockState().getValue(DockingConnectorBlock.EXTENDED)&&!quay.getBlockState().getValue(DockingConnectorBlock.EXTENDED)
                &&level.getBlockState(plot.offset(ROOF_DOCK).above()).isAir()&&level.getBlockState(QUAY.below()).isAir()&&f.up>=.94&&f.angular<=.25&&horizontal(f,releaseStart)<=1
                &&Math.abs(f.center.y-releaseStart.center.y)<=1){stable++;}else stable=0;
            must(dt<=180);
            if(stable>=40){
                must(mode.equals("cold"));
                System.out.println("TLC_AIRDOCK_COLD_PROOF_PASS same_body=1 relocked=1 safe_release=1 hover_after=1 cells=692 actors=0 pilot=0");
                finish(true);
            }return;
        }
        if(phase==10){
            stage="cold_relock";Frame f=sample(true,false);dockIdentity();quayClearance(true);
            must(f.center.distanceTo(savedCenter)<=.20&&f.up>=.94&&f.angular<=.25
                &&f.center.y-baseY>=2&&Math.abs(f.left)<.01&&Math.abs(f.right)<.01);double basis=savedBasisDelta(f);
            if(dt%20==0)dockDiag(f);
            if(docked()&&f.capacity==455&&f.lift>0&&f.filled>0){
                heldHandle=roofHandle();dockCenter=f.center;hoverStart=f;maxDockDrift=0;
                neutralGas=HeatTrim.neutral(mass,strength,f.pressure);heatTarget(neutralGas*1.04);
                System.out.printf(Locale.ROOT,"TLC_AIRDOCK_COLD_RELOCK_PASS same_body=1 reciprocal=1 handle_valid=1 saved_drift=%.6f basis_delta=%.6f%n",f.center.distanceTo(savedCenter),basis);
                next(11);
            }else must(dt<=180);return;
        }
        if(phase==11){
            stage="cold_hold";Frame f=sample(true,false);dockHold(f);must(f.center.distanceTo(savedCenter)<=.20);savedBasisDelta(f);
            neutralGas=HeatTrim.neutral(mass,strength,f.pressure);double ratio=f.filled/neutralGas,liftRatio=f.lift*f.pressure/mass;
            if(ratio>=.99&&ratio<=1.12&&liftRatio>=.99&&liftRatio<=1.12&&Math.abs(f.vy)<.15){
                if(++stable>=40){
                    System.out.println("TLC_AIRDOCK_COLD_HOLD_PASS ticks=40 same_body=1 handle_valid=1");
                    quayPower(false);releaseStart=f;next(8);
                }
            }else stable=0;
            must(dt<=240);return;
        }
        }catch(Exception failure){
            if(roof!=null&&quay!=null&&baseline!=null)try{
                double gap=tipGap();if(Double.isFinite(gap))System.out.printf(Locale.ROOT,"TLC_AIRDOCK_FAIL_DIAG phase=%d gap=%.4f roof_power=%d quay_power=%d roof_ext=%d quay_ext=%d roof_lock=%d quay_lock=%d handle=%d%n",
                    phase,gap,roof.powered?1:0,quay.powered?1:0,roof.isExtended()?1:0,quay.isExtended()?1:0,roof.isLocked()?1:0,quay.isLocked()?1:0,valid(roofHandle())?1:0);
            }catch(Exception ignored){}
            finish(false);
        }}
    private void finish(boolean ok){if(finished)return;finished=true;
        if(scoped){
            if(!ok&&body!=null&&plot!=null&&server.getPlayerList().getPlayerCount()==0){try{verifyBody();thrust(false);heat(false);}catch(Exception ignored){}}
            // Remove only the exact chunk that this run demonstrably owned. On an
            // unexpected topology refuse rather than clearing someone else's state.
            String failureStage=stage;try{releaseForced();}catch(Exception failure){ok=false;failureStage="forced_release";}stage=failureStage;
        }
        System.out.println(ok?"TLC_CREWAIR_PASS mode="+mode:"TLC_CREWAIR_REFUSED stage="+stage+" phase="+phase);
        if(scoped){for(var c:chunks)level.getChunkSource().removeRegionTicket(T,c,2,c);}
    }
}
