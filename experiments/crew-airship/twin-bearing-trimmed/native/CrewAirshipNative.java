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
@Mod("tlc_crew_airship_twin_bearing_trimmed_proof")
public final class CrewAirshipNative {
    private static final boolean ACTIVATION=false;
    private static final String P="tlc.crewair.qa.", WORLD="tlc-crew-airship-twin-bearing-trimmed", S="dev.ryanhcode.sable.";
    private static final String FIXTURE_SHA="e421f78a47e8f8ccb0e84a6e808d53af8599ceeb523d60735df1b4360bbb10ee";
    private static final String BURNER="dev.eriksonn.aeronautics.content.blocks.hot_air.hot_air_burner.HotAirBurnerBlockEntity";
    private static final String BALLOON="dev.eriksonn.aeronautics.content.blocks.hot_air.balloon.ServerBalloon";
    private static final long SEED=4071202026L;
    private static final BlockPos ANCHOR=new BlockPos(0,80,40);
    private static final ChunkPos FORCED=new ChunkPos(ANCHOR);
    private static final int ASSEMBLY_RPM=16, LAB_RPM=128;
    private static final String BEARING="dev.eriksonn.aeronautics.content.blocks.propeller.bearing.propeller_bearing.PropellerBearingBlockEntity", ROTOR="dev.eriksonn.aeronautics.content.blocks.propeller.bearing.contraption.PropellerBearingContraptionEntity";
    // Flat owned flight arena (near origin); exact preflight plus continuous transformed hull checks.
    private static final int XMIN=-35,XMAX=35,ZMIN=-100,ZMAX=100,YMIN=79,YMAX=155;
    private static final TicketType<ChunkPos> T=TicketType.create("tlc_crew_airship",Comparator.comparingLong(ChunkPos::toLong));
    private record Cell(BlockPos pos,BlockState exact,boolean powerMutable){}
    private record Frame(Vec3 center,Vec3 forward,double up,double angular,double vy,double vx,double vz,double gas,double lift,double filled,int capacity,double left,double right,double rawLeft,double rawRight,double thrustLeft,double thrustRight,double airLeft,double airRight,double flowLeft,double flowRight,double motorLeft,double motorRight,double pressure){}
    private final Map<BlockPos,Cell> cells=new LinkedHashMap<>();
    private final Set<BlockPos> rotorCells=new HashSet<>();
    private final Map<Integer,Entity> rotors=new LinkedHashMap<>();
    private final Map<Integer,UUID> rotorIds=new LinkedHashMap<>();
    private boolean rotorsActive=false;private int motorRpm=ASSEMBLY_RPM;
    private final Set<ChunkPos> chunks=new LinkedHashSet<>();
    private DedicatedServer server; private ServerLevel level; private Path root;private String mode,nonce;
    private Object container,body; private MethodHandle loaded,occupied; private UUID id; private BlockPos plot; private int slot;
    private long began,at,phaseAt;private int phase,stable,cruiseSamples;private boolean finished,scoped,ownedForced;
    private Frame baseline,hoverStart,cruiseStart,stopStart,landingStart,landedReference,groundStart,rotorRest;private Vec3 lastStop,localCom;private double neutralGas,mass,strength;private int knob=-1;
    private String stage="scope";
    public CrewAirshipNative(){if(ACTIVATION&&Boolean.getBoolean(P+"armed")){NeoForge.EVENT_BUS.addListener(this::started);NeoForge.EVENT_BUS.addListener(this::tick);NeoForge.EVENT_BUS.addListener(this::login);}}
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
             &&WORLD.equals(p.levelName)&&"127.0.0.1".equals(p.serverIp)&&"127.0.0.1".equals(server.getLocalIp())&&p.serverPort==0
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
        Path f=root.resolve("crew-airship-twin-bearing-trimmed-fixture.json");must(Files.isRegularFile(f,LinkOption.NOFOLLOW_LINKS)&&Files.size(f)<150_000);byte[] raw=Files.readAllBytes(f);must(HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(raw)).equals(FIXTURE_SHA));
        var o=JsonParser.parseString(new String(raw,StandardCharsets.UTF_8)).getAsJsonObject();must(!o.get("activation").getAsBoolean()&&o.get("schema").getAsInt()==2&&o.get("blocks").getAsInt()==740&&o.get("prior_twin_sha256").getAsString().equals("28a227856f0c923cf66f7b6f55419523e8ee6dbc01638de063edb56d64e0b3ee")&&o.get("native_arm_gate").getAsDouble()==.05&&o.get("prior_balanced_sha256").getAsString().equals("127bf13f533179e39631dc0d0176e6d3c33c7412f451eb8cca34654a52982182")&&o.get("rotor_cells_each").getAsInt()==13&&o.get("native_sail_power_each_expected").getAsInt()==12&&o.get("fixed_parent_cells_after_native_rotor_assembly").getAsInt()==714);
        for(var item:o.getAsJsonArray("cells")){var row=item.getAsJsonObject();var pos=new BlockPos(row.get("x").getAsInt(),row.get("y").getAsInt(),row.get("z").getAsInt());String v=row.get("state").getAsString();must(Math.abs(pos.getX())<=12&&pos.getY()>=0&&pos.getY()<=12&&Math.abs(pos.getZ())<=7);Cell c=new Cell(pos,expected(v),v.startsWith("minecraft:lever[")||v.startsWith("create:clutch[")||v.startsWith("aeronautics:adjustable_burner["));must(cells.put(pos,c)==null);}
        must(cells.size()==740);
        for(int x:new int[]{-9,9}){rotorCells.add(new BlockPos(x,5,-2));for(int d=1;d<=3;d++){rotorCells.add(new BlockPos(x+d,5,-2));rotorCells.add(new BlockPos(x-d,5,-2));rotorCells.add(new BlockPos(x,5+d,-2));rotorCells.add(new BlockPos(x,5-d,-2));}}
        must(rotorCells.size()==26&&cells.keySet().containsAll(rotorCells));
    }
    private void started(ServerStartedEvent e){if(!(e.getServer() instanceof DedicatedServer d))return;server=d;level=d.overworld();try{
        scope();mode=System.getProperty(P+"mode","");nonce=System.getProperty(P+"nonce","");root=Path.of(System.getProperty(P+"root",""));must(Set.of("seed","cold").contains(mode)&&nonce.matches("[0-9a-f]{32}")&&root.isAbsolute()&&root.normalize().equals(root)&&root.toRealPath().equals(root)&&root.getFileName().toString().equals(WORLD+"-"+nonce)&&Path.of("").toRealPath().equals(root));
        must(root.resolve(WORLD).toRealPath().equals(root.resolve(WORLD))&&server.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize().equals(root.resolve(WORLD)));
        Path seal=root.resolve(".tlc-seal");String expected="TLC_CREW_AIRSHIP "+mode+" "+nonce+"\n";must(Files.isRegularFile(seal,LinkOption.NOFOLLOW_LINKS)&&Files.size(seal)==expected.length()&&Files.readString(seal,StandardCharsets.US_ASCII).equals(expected));
        scoped=true;stage="fixture";loadFixture();
        if(mode.equals("seed")){must(!Files.exists(root.resolve(".body"),LinkOption.NOFOLLOW_LINKS));level.getGameRules().getRule(GameRules.RULE_DOMOBSPAWNING).set(false,server);level.getGameRules().getRule(GameRules.RULE_DOFIRETICK).set(false,server);}else{
            Path marker=root.resolve(".body");must(Files.isRegularFile(marker,LinkOption.NOFOLLOW_LINKS)&&Files.size(marker)<60);String value=Files.readString(marker,StandardCharsets.US_ASCII);String[] parts=value.split(" ");must(parts.length==2);id=UUID.fromString(parts[0]);slot=Integer.parseInt(parts[1].trim());must(value.equals(id+" "+slot+"\n")&&slot>=0&&slot<1048576);}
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
    private boolean matches(Cell c,BlockState actual){if(!actual.is(c.exact.getBlock()))return false;for(var p:c.exact.getProperties()){if(c.powerMutable&&p==BlockStateProperties.POWERED)continue;if(!actual.hasProperty(p)||!actual.getValue(p).equals(c.exact.getValue(p)))return false;}return true;}
    private void set(BlockPos p,BlockState b){must(level.getBlockState(p).isAir());must(level.setBlockAndUpdate(p,b));}
    private static String kind(Cell c){
        String id=BuiltInRegistries.BLOCK.getKey(c.exact.getBlock()).toString();
        return switch(id){case "minecraft:lever"-> c.pos.getX()==0?"heat_control":"prop_control";case "aeronautics:adjustable_burner"->"burner";case "aeronautics:white_envelope"->"envelope";case "aeronautics:propeller_bearing"->"propeller";case "create:white_sail"->"sail";case "create:creative_motor"->"motor";case "create:clutch"->"clutch";case "minecraft:spruce_planks"->"hull";default->"workstation";};
    }
    private void motorSettings(BlockPos origin,int rpm)throws Exception{
        for(int x:new int[]{-9,9}){
            stage="setup_motor_type";var p=origin.offset(x,5,1);var motor=level.getBlockEntity(p);
            must(motor!=null&&motor.getClass().getName().equals("com.simibubi.create.content.kinetics.motor.CreativeMotorBlockEntity"));
            // Create 6.0.10 converts a positive knob to signed speed using facing axis.
            // NORTH is negative Z; both stock source motors must therefore report -LAB_RPM.
            stage="setup_motor_facing";must(level.getBlockState(p).getValue(BlockStateProperties.FACING)==net.minecraft.core.Direction.NORTH);
            stage="setup_motor_knob";var knob=motor.getClass().getField("generatedSpeed").get(motor);call(knob,"setValue",int.class,rpm);must(num(knob,"getValue")==rpm);
            stage="setup_motor_signed";must(num(motor,"getGeneratedSpeed")==-rpm);
        }
        motorRpm=rpm;System.out.println("TLC_CREWAIR_SETUP_MOTORS knob="+rpm+" generated="+(-rpm)+" count=2");
    }
    private void seedSetup()throws Exception{
        stage="setup_container";nativeContainer();stage="setup_empty";must(bodies().isEmpty()&&slots().isEmpty());preflight();
        // Place support/main solids before adjacent lever states; never use external force.
        for(Cell c:cells.values())if(!(c.exact.getBlock() instanceof LeverBlock)){stage="setup_place_"+kind(c);set(ANCHOR.offset(c.pos),c.exact);}
        for(Cell c:cells.values())if(c.exact.getBlock() instanceof LeverBlock){BlockPos p=ANCHOR.offset(c.pos);stage="setup_support_"+kind(c);must(c.exact.canSurvive(level,p));stage="setup_place_"+kind(c);set(p,c.exact);}
        for(Cell c:cells.values()){stage="setup_state_"+kind(c);must(matches(c,level.getBlockState(ANCHOR.offset(c.pos))));}
        motorSettings(ANCHOR,ASSEMBLY_RPM);stage="setup_area";Class<?> bci=Class.forName(S+"companion.math.BoundingBox3ic");Object area=Class.forName(S+"companion.math.BoundingBox3i").getConstructor(int.class,int.class,int.class,int.class,int.class,int.class).newInstance(-12,80,33,12,92,47);
        List<BlockPos> source=cells.keySet().stream().map(ANCHOR::offset).toList();stage="setup_assemble";body=Class.forName(S+"api.SubLevelAssemblyHelper").getMethod("assembleBlocks",ServerLevel.class,BlockPos.class,Iterable.class,bci).invoke(null,level,ANCHOR,source,area);
        stage="setup_identity";must(body!=null&&body.getClass().getName().equals(S+"sublevel.ServerSubLevel"));id=(UUID)call(body,"getUniqueId");plot=(BlockPos)call(call(body,"getPlot"),"getCenterBlock");must(id!=null&&!plot.equals(ANCHOR));slot=slots().nextSetBit(0);verifyBody();
        stage="setup_source_clear";for(BlockPos b:source)must(level.getBlockState(b).isAir());
        stage="setup_convention";for(Cell c:cells.values()){Vec3 l=Vec3.atCenterOf(plot.offset(c.pos)),w=transform(l);must(w.distanceTo(Vec3.atCenterOf(ANCHOR.offset(c.pos)))<=.005);}
        System.out.println("TLC_CREWAIR_ASSEMBLED cells=740 parent=1 workstations=4");
    }
    private void verifyBody()throws Exception{must(bodies().size()==1&&bodies().getFirst()==body&&slots().cardinality()==1&&slots().get(slot)&&id.equals(call(body,"getUniqueId"))&&call(body,"getLevel")==level&&!Boolean.TRUE.equals(call(body,"isRemoved"))&&plot.equals(call(call(body,"getPlot"),"getCenterBlock")));}
    private Vec3 transform(Vec3 local)throws Exception{Object pose=call(body,"logicalPose");return (Vec3)call(pose,"transformPosition",Vec3.class,local);}
    private void toggle(BlockPos rel,boolean powered){BlockPos p=plot.offset(rel);BlockState s=level.getBlockState(p);must(s.getBlock() instanceof LeverBlock);if(s.getValue(BlockStateProperties.POWERED)!=powered)((LeverBlock)s.getBlock()).pull(s,level,p,null);must(level.getBlockState(p).getValue(BlockStateProperties.POWERED)==powered);}
    private double pressureAt(Vec3 p)throws Exception{
        Class<?> dim=Class.forName(S+"physics.config.dimension_physics.DimensionPhysicsData"),vc=Class.forName("org.joml.Vector3dc"),v=Class.forName("org.joml.Vector3d");Object at=v.getConstructor(double.class,double.class,double.class).newInstance(p.x,p.y,p.z);double pressure=((Number)dim.getMethod("getAirPressure",net.minecraft.world.level.Level.class,vc).invoke(null,level,at)).doubleValue();must(Double.isFinite(pressure)&&pressure>0);return pressure;
    }
    private void massBalance(String label){
        must(Set.of("PRE_BALANCE","BALANCE").contains(label));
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
            System.out.printf(Locale.ROOT,"TLC_CREWAIR_%s mass=%.3f com_x=%.3f com_y=%.3f com_z=%.3f arm=%.3f%n",label,mass,x,y,z,arm);must(arm<=.05);
        }catch(Throwable failure){throw abiFailure(failure);}
    }
    private void forceBalance(Frame f,boolean mark){
        // Positive actual native thrust values are already checked at this gate.
        // Force-weighted block-center line measured transverse to native NORTH.
        double sum=f.thrustLeft+f.thrustRight;must(sum>0&&localCom!=null);
        double lineX=(-8.5*f.thrustLeft+9.5*f.thrustRight)/sum;
        double arm=Math.hypot(lineX-localCom.x,5.5-localCom.y);must(Double.isFinite(arm));
        if(mark||arm>.05)System.out.printf(Locale.ROOT,"TLC_CREWAIR_FORCE_BALANCE tick=%d line_x=%.3f arm=%.3f%n",level.getGameTime()-at,lineX,arm);
        must(arm<=.05);
    }
    private void heatTarget(double total)throws Exception{
        int target=(int)Math.round(total/2.0);must(target>=1&&target<=500);if(target==knob)return;
        for(int z:new int[]{-3,3}){var b=level.getBlockEntity(plot.offset(0,5,z));must(b!=null&&b.getClass().getName().equals(BURNER));Object k=null;for(Object o:(Collection<?>)call(b,"getAllBehaviours"))if(o.getClass().getName().equals("dev.eriksonn.aeronautics.content.blocks.hot_air.hot_air_burner.HotAirBurnerValueBehaviour")){must(k==null);k=o;}must(k!=null);call(k,"setValue",int.class,target);must(num(k,"getValue")==target);}knob=target;
    }
    private void trim(Frame f,Frame target)throws Exception{trimToHeight(f,target.center.y);}
    private void trimToHeight(Frame f,double targetY)throws Exception{
        neutralGas=HeatTrim.neutral(mass,strength,f.pressure);
        int k=HeatTrim.knob(mass,strength,f.pressure,f.center.y-targetY,f.vy,f.filled,f.capacity);
        heatTarget(2.0*k);
    }
    private void hoverObservation(Frame f,Frame target){
        System.out.printf(Locale.ROOT,"TLC_CREWAIR_HOVER_OBS tick=%d delta_y=%.3f drift=%.3f vy=%.3f up=%.3f angular=%.3f gas=%.2f fill=%.2f neutral=%.2f target=%d stable=%d%n",level.getGameTime()-at,f.center.y-target.center.y,horizontal(f,target),f.vy,f.up,f.angular,f.gas,f.filled,neutralGas,knob*2,stable);
    }
    private void heat(boolean on){for(int z:new int[]{-3,3})toggle(new BlockPos(0,4,z),on);}
    private void thrust(boolean on){for(int x:new int[]{-9,9})toggle(new BlockPos(x,4,0),!on);}
    private Vec3 lowestOccupied(Object pose,boolean includeRotorSweep)throws Exception{
        // A rigid affine native pose transforms a full cell's lowest corner by
        // choosing each axis endpoint according to its world-Y sign. Four native
        // transforms supply the basis; every actual occupied cell is then tested.
        var method=pose.getClass().getMethod("transformPosition",Vec3.class);
        Vec3 p=new Vec3(plot.getX(),plot.getY(),plot.getZ());
        Vec3 o=(Vec3)method.invoke(pose,p),ex=((Vec3)method.invoke(pose,p.add(1,0,0))).subtract(o),ey=((Vec3)method.invoke(pose,p.add(0,1,0))).subtract(o),ez=((Vec3)method.invoke(pose,p.add(0,0,1))).subtract(o);
        Vec3 low=null;for(Cell c:cells.values()){if(rotorsActive&&rotorCells.contains(c.pos))continue;
            double x=c.pos.getX()+(ex.y<0?1:0),y=c.pos.getY()+(ey.y<0?1:0),z=c.pos.getZ()+(ez.y<0?1:0);
            Vec3 w=o.add(ex.scale(x)).add(ey.scale(y)).add(ez.scale(z));must(Double.isFinite(w.x)&&Double.isFinite(w.y)&&Double.isFinite(w.z));if(low==null||w.y<low.y)low=w;
        }
        if(includeRotorSweep&&rotorsActive){double r=Math.hypot(3.5,.5);for(int x:new int[]{-9,9}){double a=x+.5+(ex.y<0?r:-r),b=5.5+(ey.y<0?r:-r),c=-1.5+(ez.y<0?.5:-.5);Vec3 w=o.add(ex.scale(a)).add(ey.scale(b)).add(ez.scale(c));must(Double.isFinite(w.y));if(low==null||w.y<low.y)low=w;}}
        must(low!=null);return low;
    }
    private boolean floorContact()throws Exception{
        Object pose=call(body,"logicalPose");Vec3 low=lowestOccupied(pose,false);
        return low.y>=YMIN+.94&&low.y<=YMIN+1.10&&level.getBlockState(new BlockPos((int)Math.floor(low.x),YMIN,(int)Math.floor(low.z))).is(Blocks.STONE);
    }
    private void hull(String phaseStage,Object pose)throws Exception{
        double coarse=Double.POSITIVE_INFINITY;
        // Keep original full outer horizontal/top safety envelope unchanged.
        stage=phaseStage+"_hull_outer";
        for(int x:new int[]{-13,14})for(int y:new int[]{0,13})for(int z:new int[]{-13,14}){Vec3 w=transform(new Vec3(plot.getX()+x,plot.getY()+y,plot.getZ()+z));must(Double.isFinite(w.x)&&Double.isFinite(w.y)&&Double.isFinite(w.z)&&w.x>=XMIN+1&&w.x<=XMAX&&w.z>=ZMIN+1&&w.z<=ZMAX&&w.y<=YMAX-1);coarse=Math.min(coarse,w.y);}
        stage=phaseStage+"_hull_floor";
        if(coarse>=YMIN+.94)return;
        if(!phaseStage.startsWith("land_")&&!phaseStage.startsWith("rotor_")&&!phaseStage.equals("cold"))must(false);
        Vec3 low=lowestOccupied(pose,true);double occupied=low.y;
        // Report only floor-relative distances. Same lower bound, now applied to
        // actual occupied full-cell corners where the empty bounding corner fails.
        if((level.getGameTime()-phaseAt)%20==0||occupied<YMIN+.94)System.out.printf(Locale.ROOT,"TLC_CREWAIR_%s_HULL_FLOOR coarse=%.3f occupied=%.3f%n",phaseStage.startsWith("rotor_")?"ROTOR":"LAND",coarse-(YMIN+1),occupied-(YMIN+1));
        must(occupied>=YMIN+.94);
    }
    private void landObservation(String label,Frame f,double targetY,boolean contact){
        must(label.equals("APPROACH")||label.equals("SETTLE"));
        System.out.printf(Locale.ROOT,"TLC_CREWAIR_LAND_%s_OBS tick=%d delta_y=%.3f vy=%.3f speed=%.3f up=%.3f angular=%.3f gas=%.2f fill=%.2f target_y=%.3f contact=%d stable=%d%n",label,level.getGameTime()-at,f.center.y-baseline.center.y,f.vy,Math.hypot(f.vx,f.vz),f.up,f.angular,f.gas,f.filled,targetY-baseline.center.y,contact?1:0,stable);
    }
    private Object bearing(int x)throws Exception{var b=level.getBlockEntity(plot.offset(x,5,-1));must(b!=null&&b.getClass().getName().equals(BEARING)&&call(b,"getBlockDirection")==net.minecraft.core.Direction.NORTH);return b;}
    private Entity moved(Object b){try{Class<?> bc=Class.forName(BEARING),rc=Class.forName(ROTOR);var l=MethodHandles.publicLookup();return (Entity)l.findVirtual(bc,"getMovedContraption",MethodType.methodType(rc)).invoke(b);}catch(Throwable e){throw abiFailure(e);}}
    private Entity verifyRotor(int x,Entity e)throws Exception{
        String previousStage=stage;stage="rotor_child_identity";Object b=bearing(x);must(e!=null&&e.getClass().getName().equals(ROTOR)&&e.isAlive()&&e.level()==level&&e.getPassengers().isEmpty()&&level.getEntity(e.getUUID())==e&&moved(b)==e&&Boolean.TRUE.equals(call(b,"isRunning")));
        stage="rotor_child_owner";try{Class<?> rc=Class.forName(ROTOR),bc=Class.forName(BEARING);Object owner=MethodHandles.publicLookup().findVirtual(rc,"getBearingEntity",MethodType.methodType(bc)).invoke(e);must(owner==b);}catch(Throwable failure){throw abiFailure(failure);}
        stage="rotor_child_sail";must(((Number)b.getClass().getField("totalSailPower").get(b)).doubleValue()==12);
        stage="rotor_child_map";Object c=call(e,"getContraption");var blocks=(Map<?,?>)call(c,"getBlocks");must(blocks.size()==13);
        BlockPos hub=new BlockPos(x,5,-2);for(BlockPos p:rotorCells){if(Math.abs(p.getX()-x)>3)continue;
            Object info=blocks.get(p.subtract(hub));must(info instanceof net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate.StructureBlockInfo);var q=(net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate.StructureBlockInfo)info;must(q.state().equals(cells.get(p).exact)&&level.getBlockState(plot.offset(p)).isAir());
        }
        stage=previousStage;return e;
    }
    private void verifyMapped(boolean active)throws Exception{
        for(Cell c:cells.values()){BlockState b=level.getBlockState(plot.offset(c.pos));if(active&&rotorCells.contains(c.pos))must(b.isAir());else must(matches(c,b));}
        if(active){must(rotors.size()==2&&rotorIds.size()==2);for(int x:new int[]{-9,9}){Entity e=verifyRotor(x,rotors.get(x));must(e.getUUID().equals(rotorIds.get(x)));}}
    }
    private void verifyEntities(){verifyEntities(false);}
    private void verifyEntities(boolean restoring){
        Set<Entity> observed=new HashSet<>(level.getEntitiesOfClass(Entity.class,new AABB(XMIN,YMIN,ZMIN,XMAX+1,YMAX+1,ZMAX+1)));
        if(plot!=null)observed.addAll(level.getEntitiesOfClass(Entity.class,new AABB(plot.getX()-20,plot.getY()-4,plot.getZ()-20,plot.getX()+21,plot.getY()+20,plot.getZ()+21)));
        Set<Entity> expected=new HashSet<>(rotors.values());for(Entity e:observed)must(expected.contains(e));
        for(Entity e:expected)must((restoring||e.isAlive())&&level.getEntity(e.getUUID())==e);
    }
    private void configureBearings()throws Exception{for(int x:new int[]{-9,9}){Object b=bearing(x);must(moved(b)==null&&!Boolean.TRUE.equals(call(b,"isRunning")));Object knob=call(b,"getThrustDirectionOption");call(knob,"setValue",int.class,1);must(num(knob,"getValue")==1);}}
    private void acquireRotorPair(long dt)throws Exception{
        for(int x:new int[]{-9,9}){Object b=bearing(x);Entity e=moved(b);if(e==null){if(dt==20&&Math.abs(num(b,"getSpeed"))>.1)call(b,"setAssembleNextTick",boolean.class,true);continue;}
            e=verifyRotor(x,e);Entity previous=rotors.putIfAbsent(x,e);must(previous==null||previous==e);rotorIds.putIfAbsent(x,e.getUUID());must(rotorIds.get(x).equals(e.getUUID()));}
        must(new HashSet<>(rotors.values()).size()==rotors.size()&&new HashSet<>(rotorIds.values()).size()==rotorIds.size());verifyEntities();
    }
    /** Create source MAP is a capacity cache, not necessarily a roster of active generators. */
    private boolean liveKinetic(Object o){return o instanceof net.minecraft.world.level.block.entity.BlockEntity be&&be.getLevel()==level&&level.getBlockEntity(be.getBlockPos())==be;}
    private double sourceCapacity(Object network,Class<?> k,Map<?,?> sources,Object be)throws Exception{
        if(!sources.containsKey(be))return 0;
        must(sources.get(be) instanceof Number);double base=((Number)sources.get(be)).doubleValue();must(Double.isFinite(base)&&base>=0);
        double actual=((Number)call(network,"getActualCapacityOf",k,be)).doubleValue();must(Double.isFinite(actual)&&actual>=0);return actual;
    }
    private void stressWitness(boolean print)throws Exception{
        String previousStage=stage;stage="rotor_stress_abi";Class<?> k=Class.forName("com.simibubi.create.content.kinetics.base.KineticBlockEntity");Set<Object> ids=new HashSet<>();double totalCapacity=0,totalStress=0,totalBearing=0;
        for(int x:new int[]{-9,9}){
            stage="rotor_stress_type";Object b=bearing(x),m=level.getBlockEntity(plot.offset(x,5,1)),clutch=level.getBlockEntity(plot.offset(x,5,0));must(k.isInstance(b)&&k.isInstance(m)&&k.isInstance(clutch)&&liveKinetic(b)&&liveKinetic(m)&&liveKinetic(clutch)&&Boolean.TRUE.equals(call(b,"hasNetwork"))&&Boolean.TRUE.equals(call(m,"hasNetwork"))&&!Boolean.TRUE.equals(call(b,"isOverStressed"))&&!Boolean.TRUE.equals(call(m,"isOverStressed")));
            must(m.getClass().getName().equals("com.simibubi.create.content.kinetics.motor.CreativeMotorBlockEntity")&&clutch.getClass().getName().equals("com.simibubi.create.content.kinetics.transmission.ClutchBlockEntity"));
            stage="rotor_stress_network";Object id=k.getField("network").get(m);must(id!=null&&id.equals(k.getField("network").get(b))&&ids.add(id));Object n=call(m,"getOrCreateNetwork");must(n!=null&&id.equals(n.getClass().getField("id").get(n)));
            stage="rotor_stress_members";String side=x<0?"left":"right";
            var members=(Map<?,?>)n.getClass().getField("members").get(n);var sources=(Map<?,?>)n.getClass().getField("sources").get(n);must(members.size()<=12&&sources.size()<=12);
            Set<?> expected=Set.of(m,b,clutch);boolean cachedBearing=sources.containsKey(b);boolean exact=members.keySet().equals(expected)&&(sources.keySet().equals(Set.of(m))||sources.keySet().equals(Set.of(m,b)))&&id.equals(k.getField("network").get(clutch))&&!Boolean.TRUE.equals(call(clutch,"isOverStressed"))&&num(n,"getSize")==3;
            double motorGenerated=num(m,"getGeneratedSpeed"),bearingGenerated=num(b,"getGeneratedSpeed"),clutchGenerated=num(clutch,"getGeneratedSpeed");
            boolean motorSource=Boolean.TRUE.equals(call(m,"isSource")),bearingSource=Boolean.TRUE.equals(call(b,"isSource")),clutchSource=Boolean.TRUE.equals(call(clutch,"isSource"));
            double motorCapacity=sourceCapacity(n,k,sources,m),bearingCapacity=sourceCapacity(n,k,sources,b),clutchCapacity=sourceCapacity(n,k,sources,clutch);
            // Driven propeller bearing assemble() calls updateGeneratedRotation(),
            // native applyNewSpeed(0) with hasSource() stores a zero-capacity key.
            // It is NOT a second generator. Permit only this exact owned role.
            boolean roles=motorSource&&motorGenerated==-motorRpm&&motorCapacity>0&&!bearingSource&&bearingGenerated==0&&bearingCapacity==0&&(!cachedBearing||((Number)sources.get(b)).doubleValue()==0)&&!clutchSource&&clutchGenerated==0&&clutchCapacity==0&&!sources.containsKey(clutch);
            if(print||!exact||!roles){
                System.out.printf(Locale.ROOT,"TLC_CREWAIR_ROTOR_NETWORK side=%s members=%d sources=%d exact=%d roles=%d%n",side,members.size(),sources.size(),exact?1:0,roles?1:0);
                System.out.printf(Locale.ROOT,"TLC_CREWAIR_ROTOR_SOURCE side=%s role=motor cached=%d generator=%d generated=%.2f capacity=%.2f%n",side,sources.containsKey(m)?1:0,motorSource?1:0,motorGenerated,motorCapacity);
                System.out.printf(Locale.ROOT,"TLC_CREWAIR_ROTOR_SOURCE side=%s role=bearing cached=%d generator=%d generated=%.2f capacity=%.2f%n",side,cachedBearing?1:0,bearingSource?1:0,bearingGenerated,bearingCapacity);
                System.out.printf(Locale.ROOT,"TLC_CREWAIR_ROTOR_SOURCE side=%s role=clutch cached=%d generator=%d generated=%.2f capacity=%.2f%n",side,sources.containsKey(clutch)?1:0,clutchSource?1:0,clutchGenerated,clutchCapacity);
            }
            must(exact&&roles);
            stage="rotor_stress_values";double capacity=0,bearingStress=((Number)call(n,"getActualStressOf",k,b)).doubleValue(),stress=0;
            for(Object source:sources.keySet())capacity+=sourceCapacity(n,k,sources,source);
            for(Object member:members.keySet())stress+=((Number)call(n,"getActualStressOf",k,member)).doubleValue();must(Double.isFinite(capacity)&&Double.isFinite(stress)&&Double.isFinite(bearingStress)&&capacity==motorCapacity&&capacity>0&&bearingStress>0&&stress>=bearingStress&&stress<=capacity&&!Boolean.TRUE.equals(call(b,"isOverStressed"))&&!Boolean.TRUE.equals(call(m,"isOverStressed"))&&!Boolean.TRUE.equals(call(clutch,"isOverStressed")));
            totalCapacity+=capacity;totalStress+=stress;totalBearing+=bearingStress;
            if(print)System.out.printf(Locale.ROOT,"TLC_CREWAIR_ROTOR_NETWORK_FINAL side=%s members=3 sources=%d generators=1 capacity=%.2f stress=%.2f bearing=%.2f%n",side,sources.size(),capacity,stress,bearingStress);
        }
        if(print)System.out.printf(Locale.ROOT,"TLC_CREWAIR_ROTOR_STRESS capacity=%.2f stress=%.2f bearing=%.2f%n",totalCapacity,totalStress,totalBearing);stage=previousStage;
    }
    private boolean restoredPair()throws Exception{
        boolean pendingRemoval=false;
        for(int x:new int[]{-9,9}){Object b=bearing(x);Entity e=moved(b);if(e!=null){must(rotors.get(x)==verifyRotor(x,e));continue;}
            must(!Boolean.TRUE.equals(call(b,"isRunning")));Entity before=rotors.get(x);
            if(before!=null&&level.getEntity(before.getUUID())!=null){must(!before.isAlive());pendingRemoval=true;continue;}
            rotors.remove(x);for(BlockPos p:rotorCells)if(Math.abs(p.getX()-x)<=3)must(matches(cells.get(p),level.getBlockState(plot.offset(p))));
        }
        verifyEntities(pendingRemoval);if(!rotors.isEmpty())return false;rotorsActive=false;verifyMapped(false);must(rotorIds.size()==2);return true;
    }
    private Frame sample(boolean heat,boolean moving)throws Exception{
        String phaseStage=stage;stage=phaseStage+"_body";verifyBody();stage=phaseStage+"_cells";verifyMapped(rotorsActive);
        stage=phaseStage+"_pose";
        Object pose=call(body,"logicalPose");Vec3 scale=vector(call(pose,"scale"));must(scale.distanceTo(new Vec3(1,1,1))<.001);
        Vec3 center=transform(Vec3.atCenterOf(plot)),up=transform(Vec3.atCenterOf(plot.above())).subtract(center).normalize(),forward=transform(Vec3.atCenterOf(plot.north())).subtract(center).normalize();must(Double.isFinite(center.x)&&Double.isFinite(center.y)&&Double.isFinite(center.z)&&up.y>.65);
        hull(phaseStage,pose);
        stage=phaseStage+"_actors";verifyEntities();
        stage=phaseStage+"_handle";var handleClass=Class.forName(S+"api.physics.handle.RigidBodyHandle");var vec=Class.forName("org.joml.Vector3d");Object handle=handleClass.getMethod("of",Class.forName(S+"sublevel.ServerSubLevel")).invoke(null,body);must(handle!=null&&Boolean.TRUE.equals(call(handle,"isValid")));double angular=vector(call(handle,"getAngularVelocity",vec,vec.getConstructor().newInstance())).length();Vec3 velocity=vector(call(handle,"getLinearVelocity",vec,vec.getConstructor().newInstance()));double vy=velocity.y;
        stage=phaseStage+"_burner";double gas=0;Object balloon=null;int associations=0;for(int z:new int[]{-3,3}){var b=level.getBlockEntity(plot.offset(0,5,z));must(b!=null&&b.getClass().getName().equals(BURNER));double signal=num(b,"getSignalStrength"),out=num(b,"getGasOutput");must(heat?signal==15&&out>0:signal==0&&out==0);gas+=out;Object q=call(b,"getBalloon");if(q!=null){associations++;must(q.getClass().getName().equals(BALLOON)&&Boolean.TRUE.equals(call(q,"isValid")));if(balloon==null)balloon=q;else must(q==balloon);}}
        stage=phaseStage+"_balloon";int cap=balloon==null?0:(int)num(balloon,"getCapacity");double lift=balloon==null?0:num(balloon,"getTotalLift"),filled=balloon==null?0:num(balloon,"getTotalFilledVolume");if(balloon!=null){must(cap>0&&filled>=0&&filled<=cap+.01&&lift>=0&&((Collection<?>)call(balloon,"getHeaters")).size()<=2);if(associations!=2)cap=0;else must(((Collection<?>)call(balloon,"getHeaters")).size()==2);}
        double[] rpm=new double[2],raw=new double[2],force=new double[2],airflow=new double[2],scaleFlow=new double[2],motor=new double[2];int i=0;
        for(int x:new int[]{-9,9}){
            stage=phaseStage+"_clutch";must(level.getBlockState(plot.offset(x,5,0)).getValue(BlockStateProperties.POWERED)==!moving);
            stage=phaseStage+"_motor";var m=level.getBlockEntity(plot.offset(x,5,1));must(m!=null&&m.getClass().getName().equals("com.simibubi.create.content.kinetics.motor.CreativeMotorBlockEntity"));motor[i]=num(m,"getGeneratedSpeed");must(motor[i]==-motorRpm);
            stage=phaseStage+"_prop";var b=level.getBlockEntity(plot.offset(x,5,-1));must(b!=null&&b.getClass().getName().equals(BEARING)&&call(b,"getBlockDirection")==net.minecraft.core.Direction.NORTH);if(!rotorsActive)must(moved(b)==null&&!Boolean.TRUE.equals(call(b,"isRunning")));
            stage=phaseStage+"_prop_read";rpm[i]=num(b,"getSpeed");raw[i]=num(b,"getThrust");force[i]=num(b,"getScaledThrust");airflow[i]=num(b,"getAirflow");scaleFlow[i]=num(b,"getAirflowScaling");double p=num(b,"getCurrentAirPressure");must(p>=0&&scaleFlow[i]>=0&&scaleFlow[i]<=1);i++;
        }
        stage=phaseStage+"_pressure";double air=pressureAt(transform(Vec3.atCenterOf(plot.offset(0,8,0))));stage=phaseStage;
        return new Frame(center,forward,up.y,angular,vy,velocity.x,velocity.z,gas,lift,filled,cap,rpm[0],rpm[1],raw[0],raw[1],force[0],force[1],airflow[0],airflow[1],scaleFlow[0],scaleFlow[1],motor[0],motor[1],air);
    }
    private static double aligned(Frame a,Frame target){Vec3 d=a.center.subtract(target.center);return d.x*target.forward.x+d.z*target.forward.z;}
    private void motionObservation(String label,Frame f,Frame target){
        must(label.equals("CRUISE")||label.equals("STOP")||label.equals("ROTOR"));
        double speed=f.vx*target.forward.x+f.vz*target.forward.z;
        System.out.printf(Locale.ROOT,"TLC_CREWAIR_%s_OBS tick=%d delta_y=%.3f up=%.3f angular=%.3f forward=%.3f speed=%.3f motor_left=%.2f motor_right=%.2f rpm_left=%.2f rpm_right=%.2f raw_left=%.3f raw_right=%.3f thrust_left=%.3f thrust_right=%.3f airflow_left=%.3f airflow_right=%.3f scale_left=%.3f scale_right=%.3f%n",label,level.getGameTime()-at,f.center.y-target.center.y,f.up,f.angular,aligned(f,target),speed,f.motorLeft,f.motorRight,f.left,f.right,f.rawLeft,f.rawRight,f.thrustLeft,f.thrustRight,f.airLeft,f.airRight,f.flowLeft,f.flowRight);
    }
    private void mark(String msg,Frame f){System.out.printf(Locale.ROOT,"TLC_CREWAIR_%s tick=%d capacity=%d gas=%.2f fill=%.2f lift=%.2f up=%.3f rpm_left=%.2f rpm_right=%.2f thrust_left=%.3f thrust_right=%.3f pressure=%.4f%n",msg,level.getGameTime()-at,f.capacity,f.gas,f.filled,f.lift,f.up,f.left,f.right,f.thrustLeft,f.thrustRight,f.pressure);}
    private static double horizontal(Frame a,Frame b){return Math.hypot(a.center.x-b.center.x,a.center.z-b.center.z);}
    private void next(int n){phase=n;phaseAt=level.getGameTime();stable=0;}
    private void tick(ServerTickEvent.Post e){if(!scoped||finished||e.getServer()!=server)return;try{
        guard();long now=level.getGameTime(),dt=now-phaseAt;if(phase==0){if(dt<100)return;stage="chunks";for(var c:chunks)must(level.hasChunk(c.x,c.z));if(mode.equals("cold")){motorRpm=LAB_RPM;stage="cold";nativeContainer();stage="cold";must(bodies().size()==1&&slots().cardinality()==1&&slots().get(slot));body=bodies().getFirst();must(id.equals(call(body,"getUniqueId")));plot=(BlockPos)call(call(body,"getPlot"),"getCenterBlock");stage="cold";verifyBody();for(Cell c:cells.values())must(matches(c,level.getBlockState(plot.offset(c.pos))));Frame f=sample(false,false);must(Math.abs(f.left)<.01&&Math.abs(f.right)<.01&&f.up>=.94&&Math.abs(f.vy)<=.10&&Math.hypot(f.vx,f.vz)<=.10&&floorContact());System.out.println("TLC_CREWAIR_COLD parent=1 cells=740 rotors_restored=26 actors=0");finish(true);return;}stage="setup";seedSetup();next(8);return;}
        if(phase==1){stage="idle";if(dt<40)return;baseline=sample(false,false);massBalance("BALANCE");System.out.printf(Locale.ROOT,"TLC_CREWAIR_MASS mass=%.3f%n",mass);stage="idle";mark("IDLE",baseline);must(baseline.pressure>0);Object burner=level.getBlockEntity(plot.offset(0,5,-3));strength=num(call(burner,"getLiftingGasType"),"getLiftStrength");must(strength>0);neutralGas=mass/(strength*baseline.pressure);must(neutralGas>0&&neutralGas*1.08<455);System.out.printf(Locale.ROOT,"TLC_CREWAIR_TRIM neutral_gas=%.3f strength=%.3f%n",neutralGas,strength);heatTarget(neutralGas*1.08);heat(true);next(2);return;}
        if(phase==2){stage="fill";if(dt<10)return;Frame f=sample(true,false);if(dt%20==0)mark("FILL",f);must(dt<1800);if(f.capacity>0)must(f.capacity*strength*f.pressure>mass*1.02);if(f.capacity>0&&f.filled>0&&f.lift>0&&f.center.y-baseline.center.y>=3){mark("LIFT",f);hoverStart=f;stage="hover_trim";trim(f,hoverStart);next(3);}return;}
        if(phase==3){stage="hover";Frame f=sample(true,false);if(f.up>=.94&&f.angular<=.25&&Math.abs(f.center.y-hoverStart.center.y)<=2&&horizontal(f,hoverStart)<=2)stable++;else stable=0;if(dt%5==0){stage="hover_trim";trim(f,hoverStart);}if(dt%20==0)hoverObservation(f,hoverStart);stage="hover_timeout";must(dt<600);if(stable>=100){mark("HOVER",f);thrust(true);cruiseStart=f;next(4);}return;}
        if(phase==4){stage="cruise";if(dt<20)return;Frame f=sample(true,true);
            if(dt%20==0)motionObservation("CRUISE",f,cruiseStart);
            stage="cruise_tilt";must(f.up>=.94);stage="cruise_altitude";must(Math.abs(f.center.y-cruiseStart.center.y)<=4);
            stage="cruise_angular";must(f.angular<=.3);stage="cruise_rpm";must(Math.abs(f.left)>.1&&Math.abs(f.right)>.1&&f.left*f.right>0);
            stage="cruise_stress";stressWitness(dt%20==0);stage="cruise_raw";must(f.rawLeft<-.01&&f.rawRight<-.01);stage="cruise_thrust";must(f.thrustLeft>.01&&f.thrustRight>.01);stage="cruise_balance";forceBalance(f,dt%20==0);
            if(dt%5==0){stage="cruise_trim";trim(f,cruiseStart);}if(dt%20==0){cruiseSamples++;mark("CRUISE",f);}
            if(dt>=160){double forward=aligned(f,cruiseStart),distance=horizontal(cruiseStart,f),mean=forward/(dt/20.0);stage="cruise_distance";must(dt==160&&cruiseSamples>=8&&forward>=48);stage="cruise_speed";must(mean>=6);stage="cruise_direction";must(distance>0&&forward>=distance*.9);System.out.printf(Locale.ROOT,"TLC_CREWAIR_SPEED_RESULT forward=%.3f span_ticks=160 mean=%.3f alignment=%.3f%n",forward,mean,forward/distance);thrust(false);next(5);stopStart=f;mark("TRANSLATION",f);}return;}
        if(phase==5){stage="stop";if(dt<20)return;Frame f=sample(true,false);
            if(dt%20==0)motionObservation("STOP",f,stopStart);
            stage="stop_rpm";must(Math.abs(f.left)<.01&&Math.abs(f.right)<.01);stage="stop_tilt";must(f.up>=.94);stage="stop_altitude";must(Math.abs(f.center.y-stopStart.center.y)<=3);
            if(dt%5==0){stage="stop_trim";trim(f,stopStart);}if(dt%20==0){if(dt>=120){stage="stop_stationary";must(lastStop!=null&&lastStop.distanceTo(f.center)<=1);stage="stop_force";must(Math.abs(f.rawLeft)<.05&&Math.abs(f.rawRight)<.05&&Math.abs(f.thrustLeft)<.05&&Math.abs(f.thrustRight)<.05);mark("STOP",f);landingStart=f;next(6);}lastStop=f.center;}return;}
        if(phase==6){stage="land_approach";Frame f=sample(true,false);
            stage="land_approach_stability";must(dt<900&&f.up>=.94&&f.angular<=.25&&f.center.y-baseline.center.y>=-.15);
            double targetY=Math.max(baseline.center.y,landingStart.center.y-.03*dt);
            stage="land_approach_clearance";double clearance=lowestOccupied(call(body,"logicalPose"),false).y-(YMIN+1);
            must(Double.isFinite(clearance)&&clearance>=-.06);
            // Never chase a near-floor overspeed. Keep actual clearance and
            // velocity gates; normal native trim brakes a moderately fast descent.
            if(clearance<=.65){stage="land_approach_speed";must(f.vy>=-.50);}
            if(dt%5==0){
                stage="land_approach_trim";neutralGas=HeatTrim.neutral(mass,strength,f.pressure);
                boolean finalStep=clearance>.20&&clearance<=.65&&Math.abs(f.vy)<=.20&&Math.hypot(f.vx,f.vz)<=.15&&f.filled>=neutralGas*.97;
                if(finalStep){
                    // Quantized stock scroll values: one whole knob increment
                    // below the rounded-down neutral knob, never a gas-state write.
                    int bias=Math.max(1,(int)Math.floor(neutralGas/2)-1);heatTarget(2.0*bias);
                    if(dt%20==0)System.out.printf(Locale.ROOT,"TLC_CREWAIR_LAND_FINAL_TRIM tick=%d clearance=%.3f vy=%.3f neutral=%.2f target=%d%n",level.getGameTime()-at,clearance,f.vy,neutralGas,2*bias);
                }else trimToHeight(f,targetY);
            }
            // Approach within a small gap of the actual native occupied hull
            // and floor at low vertical speed; only then cut gas.
            boolean near=clearance<=.20&&f.center.y-baseline.center.y<=.20&&Math.abs(f.vy)<=.20&&Math.hypot(f.vx,f.vz)<=.15;
            if(near)stable++;else stable=0;
            if(dt%20==0)landObservation("APPROACH",f,targetY,false);
            if(stable>=20){stage="land_approach_near";System.out.println("TLC_CREWAIR_LAND_NEAR_FLOOR stable=20");heat(false);next(7);}return;}
        if(phase==7){stage="land_settle";Frame f=sample(false,false);
            stage="land_settle_stability";must(dt<900&&f.up>=.94&&f.angular<=.25&&f.center.y-baseline.center.y>=-.15);
            stage="land_settle_contact";boolean contact=floorContact();boolean resting=contact&&f.center.y-baseline.center.y<=.5&&Math.abs(f.vy)<=.10&&Math.hypot(f.vx,f.vz)<=.10&&f.lift*f.pressure<=mass*.97;
            if(resting){if(stable==0)landedReference=f;if(horizontal(f,landedReference)<=.5)stable++;else{stable=0;landedReference=null;}}else{stable=0;landedReference=null;}
            if(dt%20==0)landObservation("SETTLE",f,baseline.center.y,contact);
            if(stable>=100){stage="land_settle_final";verifyBody();must(contact&&f.gas==0&&Math.abs(f.left)<.01&&Math.abs(f.right)<.01);mark("LANDED",f);rotorRest=f;stage="rotor_slowdown";for(int x:new int[]{-9,9})call(bearing(x),"startDisassemblySlowdown");next(12);}return;}
        if(phase==8){stage="rotor_pre";if(dt<40)return;groundStart=sample(false,false);massBalance("PRE_BALANCE");stage="rotor_configure";configureBearings();thrust(true);next(9);return;}
        if(phase==9){stage="rotor_assemble";must(dt<80);if(dt<5)return;acquireRotorPair(dt);if(rotors.size()==2){rotorsActive=true;verifyMapped(true);verifyBody();System.out.println("TLC_CREWAIR_ROTORS_ASSEMBLED children=2 sails_each=12 cells_each=13 fixed=714");massBalance("BALANCE");next(10);}return;}
        if(phase==10){stage="rotor_spin";if(dt<30)return;Frame f=sample(false,true);motionObservation("ROTOR",f,groundStart);stage="rotor_spin_pose";must(f.up>=.94&&f.angular<=.25&&Math.abs(f.center.y-groundStart.center.y)<=.5&&horizontal(f,groundStart)<=4);stage="rotor_spin_rpm";must(Math.abs(f.left)>.1&&Math.abs(f.right)>.1);stage="rotor_spin_thrust";must(f.rawLeft<-.01&&f.rawRight<-.01&&f.thrustLeft>.01&&f.thrustRight>.01);stage="rotor_stress";stressWitness(true);stage="rotor_force_balance";forceBalance(f,true);mark("ROTOR_SPIN",f);thrust(false);next(11);return;}
        if(phase==11){stage="rotor_coast";must(dt<180);if(dt<40)return;Frame f=sample(false,false);must(f.up>=.94&&Math.abs(f.center.y-groundStart.center.y)<=.5&&horizontal(f,groundStart)<=8);if(Math.abs(f.rawLeft)<.05&&Math.abs(f.rawRight)<.05&&Math.abs(f.thrustLeft)<.05&&Math.abs(f.thrustRight)<.05){mark("ROTOR_COAST",f);motorSettings(plot,LAB_RPM);next(1);}return;}
        if(phase==12){stage="rotor_restore";must(dt<240);verifyBody();if(restoredPair()){Frame f=sample(false,false);must(f.up>=.94&&Math.abs(f.vy)<=.10&&Math.hypot(f.vx,f.vz)<=.10&&horizontal(f,rotorRest)<=.5&&floorContact());System.out.println("TLC_CREWAIR_ROTORS_RESTORED cells=26 children=0 fixed=740");Files.writeString(root.resolve(".body"),id+" "+slot+"\n",StandardCharsets.US_ASCII,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE);System.out.println("TLC_CREWAIR_SEED parent=1 cells=740 rotors_restored=26 actors=0");finish(true);}return;}
        }catch(Exception failure){finish(false);}}
    private void finish(boolean ok){if(finished)return;finished=true;
        if(scoped){
            if(!ok&&body!=null&&plot!=null&&server.getPlayerList().getPlayerCount()==0){try{verifyBody();thrust(false);heat(false);}catch(Exception ignored){}}
            // Remove only the exact chunk that this run demonstrably owned. On an
            // unexpected topology refuse rather than clearing someone else's state.
            String failureStage=stage;try{releaseForced();}catch(Exception failure){ok=false;failureStage="forced_release";}stage=failureStage;
        }
        System.out.println(ok?"TLC_CREWAIR_PASS mode="+mode:"TLC_CREWAIR_REFUSED stage="+stage+" phase="+phase);
        if(scoped){try{for(var c:chunks)level.getChunkSource().removeRegionTicket(T,c,2,c);}finally{server.halt(false);}}
    }
}
