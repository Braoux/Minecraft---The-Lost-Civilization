package fr.tlc.crewair;

import com.google.gson.JsonParser;
import com.simibubi.create.api.stress.BlockStressValues;
import com.simibubi.create.content.kinetics.base.KineticBlockEntity;
import dev.simulated_team.simulated.content.blocks.portable_engine.PortableEngineBlockEntity;
import net.minecraft.core.Direction;
import net.neoforged.neoforge.capabilities.Capabilities;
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
@Mod("tlc_crew_airship_fuel_hull_proof")
public final class CrewAirshipDockNative {
    private static final boolean ACTIVATION=true;
    private static final String P="tlc.crewair.fuelhull.qa.", WORLD="tlc-crew-airship-fuel-hull-407", S="dev.ryanhcode.sable.";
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
    private static final int LAB_RPM=256;
    private static final int CRUISE_TICKS=160, WINDOW_TICKS=80;
    private double lastCruiseForward,previousWindowMean,lastWindowMean;
    private static BlockPos engine(int side){return new BlockPos(4*side,2,4);}
    private static List<BlockPos> gears(int s){return List.of(new BlockPos(4*s,2,3),new BlockPos(5*s,3,3),new BlockPos(5*s,3,2),new BlockPos(6*s,4,2),new BlockPos(6*s,4,1),new BlockPos(7*s,5,1));}
    private final int[] lastBurn={1601,1601}; private boolean fuelInserted; private int[] beforeCut;
    private java.lang.reflect.Field capacityField,stressField;
    private static final int PRECISION_PULSE=12;
    private final boolean precision=Boolean.getBoolean(P+"precision"), boarding=Boolean.getBoolean(P+"boarding"), ready=Boolean.getBoolean(P+"ready");
    private final Map<BlockPos,BlockState> quay=new LinkedHashMap<>();
    private List<AABB> boardHull=List.of(),boardQuay=List.of();
    private int boardClearTicks=0;
    // Flat owned flight arena (near origin); exact preflight plus continuous transformed hull checks.
    private static final int XMIN=-35,XMAX=35,ZMIN=-220,ZMAX=100,YMIN=79,YMAX=155;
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
            var gs=gears(side);
            for(int i=0;i<gs.size();i++){
                BlockPos gp=gs.get(i);Cell old=cells.get(gp);
                if(i==2)must(old!=null&&old.exact.is(Blocks.SPRUCE_PLANKS));
                else if(i==5)must(old!=null&&BuiltInRegistries.BLOCK.getKey(old.exact.getBlock()).toString().equals("create:creative_motor"));
                else must(old==null);
                cells.put(gp,new Cell(gp,expected(i%2==0?"create:large_cogwheel[axis=z]":"create:cogwheel[axis=z]"),false));
            }
            BlockPos ep=engine(side),support=ep.below(),pp=new BlockPos(7*side,5,-1);
            must(cells.put(ep,new Cell(ep,expected("simulated:white_portable_engine[facing=north,lit=false]"),true))==null);
            must(cells.put(support,new Cell(support,Blocks.SPRUCE_PLANKS.defaultBlockState(),false))==null);
            Cell old=cells.get(pp);must(old!=null&&BuiltInRegistries.BLOCK.getKey(old.exact.getBlock()).toString().equals("aeronautics:wooden_propeller"));
            cells.put(pp,new Cell(pp,expected("aeronautics:wooden_propeller[facing=north,reversed=false]"),false));
        }
        must(cells.size()==710);
        Set<BlockPos> linked=new HashSet<>();ArrayDeque<BlockPos> queue=new ArrayDeque<>();queue.add(cells.keySet().iterator().next());
        while(!queue.isEmpty()){BlockPos p=queue.removeFirst();if(!linked.add(p))continue;for(Direction d:Direction.values()){BlockPos n=p.relative(d);if(cells.containsKey(n)&&!linked.contains(n))queue.add(n);}}
        must(linked.size()==710&&cells.values().stream().noneMatch(c->BuiltInRegistries.BLOCK.getKey(c.exact.getBlock()).toString().equals("create:creative_motor")));
    }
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
        if((c.pos.equals(inverter(-1))||c.pos.equals(inverter(1))||c.pos.equals(engine(-1))||c.pos.equals(engine(1)))&&p==BlockStateProperties.LIT)continue;
        if(!actual.hasProperty(p)||!actual.getValue(p).equals(c.exact.getValue(p)))return false;}return true;}
    private void set(BlockPos p,BlockState b){must(level.getBlockState(p).isAir());must(level.setBlockAndUpdate(p,b));}
    private static String kind(Cell c){
        String id=BuiltInRegistries.BLOCK.getKey(c.exact.getBlock()).toString();
        return switch(id){case "minecraft:lever"-> c.pos.equals(pilot(-1))||c.pos.equals(pilot(1))?"cab_pilot":c.pos.equals(ROOF_LEVER)?"roof_control":"heat_control";
            case "create:redstone_link"->c.pos.equals(receiver(-1))||c.pos.equals(receiver(1))?"receiver_link":"sender_link";
            case "minecraft:redstone_torch"->"inverter_torch";case "aeronautics:adjustable_burner"->"burner";case "aeronautics:white_envelope"->"envelope";case "aeronautics:wooden_propeller"->"propeller";case "create:creative_motor"->"motor";case "create:clutch"->"clutch";case "minecraft:spruce_planks"->"hull";default->"workstation";};
    }
    private PortableEngineBlockEntity engineAt(BlockPos origin,int side){
        var m=level.getBlockEntity(origin.offset(engine(side)));must(m instanceof PortableEngineBlockEntity);return (PortableEngineBlockEntity)m;
    }
    private void fuelGeometry(BlockPos origin,String label)throws Exception{
        for(int side:new int[]{-1,1}){
            BlockPos ep=origin.offset(engine(side)),foot=origin.offset(2*side,1,4),eyeCell=foot.above(),clear=origin.offset(3*side,2,4);
            var e=engineAt(origin,side);
            must(level.getBlockState(foot).isAir()&&level.getBlockState(eyeCell).isAir()&&level.getBlockState(clear).isAir()
                &&level.getBlockState(foot.below()).is(Blocks.SPRUCE_PLANKS)&&level.getBlockState(ep.below()).is(Blocks.SPRUCE_PLANKS));
            Direction access=side>0?Direction.WEST:Direction.EAST;
            Vec3 eye=new Vec3(eyeCell.getX()+.5,eyeCell.getY()+.62,eyeCell.getZ()+.5),target=Vec3.atCenterOf(ep);
            var hit=level.getBlockState(ep).getShape(level,ep).clip(eye,target,ep);
            must(hit!=null&&hit.getDirection()==access&&eye.distanceTo(hit.getLocation())<=4.5);
            var inv=level.getCapability(Capabilities.ItemHandler.BLOCK,ep,access);
            must(inv!=null&&inv.getSlots()==1&&inv.getStackInSlot(0).isEmpty()&&e.getCurrentBurnTime()==0&&!e.isCurrentFuelInfinite()&&!e.isSuperHeated());
            for(BlockPos gp:gears(side))must(level.getBlockEntity(origin.offset(gp)) instanceof KineticBlockEntity);
            must(BlockStressValues.getCapacity(level.getBlockState(ep).getBlock())==64d
                &&BlockStressValues.getImpact(level.getBlockState(origin.offset(7*side,5,-1)).getBlock())==4d);
        }
        System.out.printf("TLC_AIRFUEL_GEOMETRY phase=%s hull=710 connected=1 cabin_ports=2 native_shape=1 actors=0 player=0%n",label);
    }
    private void insertFuel()throws Exception{
        must(!fuelInserted);fuelGeometry(plot,"mapped");capacityField=KineticBlockEntity.class.getDeclaredField("capacity");stressField=KineticBlockEntity.class.getDeclaredField("stress");
        must(capacityField.getType()==float.class&&stressField.getType()==float.class&&capacityField.trySetAccessible()&&stressField.trySetAccessible());
        for(int s:new int[]{-1,1}){
            var inv=level.getCapability(Capabilities.ItemHandler.BLOCK,plot.offset(engine(s)),s>0?Direction.WEST:Direction.EAST);ItemStack coal=new ItemStack(Items.COAL,1);
            must(inv.getStackInSlot(0).isEmpty()&&inv.insertItem(0,coal,true).isEmpty()&&inv.getStackInSlot(0).isEmpty());
            must(inv.insertItem(0,coal,false).isEmpty());
            ItemStack stored=inv.getStackInSlot(0);must(stored.is(Items.COAL)&&stored.getCount()==1);
        }
        fuelInserted=true;System.out.println("TLC_AIRFUEL_INSERT coal=2 mapped=1 native_handler=1 actors=0");
    }
    private int[] verifyFuel(boolean left,boolean right)throws Exception{
        must(fuelInserted);int[] remaining=new int[2];int index=0;Long first=null;
        for(int s:new int[]{-1,1}){
            var e=engineAt(plot,s);boolean open=s<0?left:right;
            var inv=level.getCapability(Capabilities.ItemHandler.BLOCK,plot.offset(engine(s)),s>0?Direction.WEST:Direction.EAST);
            int burn=e.getCurrentBurnTime();must(inv!=null&&inv.getSlots()==1&&inv.getStackInSlot(0).isEmpty()&&burn>0&&burn<=1600&&burn<=lastBurn[index]
                &&!e.isCurrentFuelInfinite()&&!e.isSuperHeated()&&e.getGeneratedSpeed()==-32f&&e.getSpeed()==-32f&&e.hasNetwork()&&!e.isOverStressed()
                &&level.getBlockState(plot.offset(engine(s))).getValue(BlockStateProperties.LIT));
            if(index==0)first=e.network;else must(!Objects.equals(first,e.network));
            float[] want={-32,64,64,-128,-128,256};int i=0;
            for(BlockPos gp:gears(s)){
                var g=level.getBlockEntity(plot.offset(gp));must(g instanceof KineticBlockEntity);var k=(KineticBlockEntity)g;
                must(k.getSpeed()==want[i++]&&!k.isOverStressed()&&Objects.equals(k.network,e.network)&&BlockStressValues.getImpact(k.getBlockState().getBlock())==0d);
            }
            must(capacityField.getFloat(e)==2048f&&stressField.getFloat(e)==(open?1024f:0f));
            var prop=level.getBlockEntity(plot.offset(7*s,5,-1));must(prop instanceof KineticBlockEntity);var k=(KineticBlockEntity)prop;
            must(k.getSpeed()==(open?256f:0f)&&!k.isOverStressed());
            if(open)must(Objects.equals(k.network,e.network)&&capacityField.getFloat(k)==2048f&&stressField.getFloat(k)==1024f);
            remaining[index]=burn;lastBurn[index++]=burn;
        }
        return remaining;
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
    private static ItemStack frequencySecond(int side){return new ItemStack(side<0?Items.BLUE_DYE:Items.RED_DYE);}
    private void initializeFreshLinks()throws Exception{
        for(int side:new int[]{-1,1})for(boolean receive:new boolean[]{false,true}){
            var be=level.getBlockEntity(ANCHOR.offset(receive?receiver(side):sender(side)));
            Object link=liveLink(be);
            // Same fresh stock lifecycle as the passed ground steering witness.
            if(link==null){
                System.out.printf("TLC_AIRPILOT_LINK_INIT side=%d receiver=%d deferred=1%n",side,receive?1:0);
                var tag=be.saveWithoutMetadata(level.registryAccess());
                tag.putBoolean("Transmitter",!receive);
                be.loadWithComponents(tag,level.registryAccess());
                link=liveLink(be);
            }
            must(link!=null&&Boolean.valueOf(receive).equals(call(link,"isListening")));
            be.setChanged();
        }
    }
    private void tuneLinks()throws Exception{
        for(int side:new int[]{-1,1})for(boolean receive:new boolean[]{false,true}){
            var be=level.getBlockEntity(ANCHOR.offset(receive?receiver(side):sender(side)));
            Object link=liveLink(be);
            stage="source_link_mode";must(link!=null&&Boolean.valueOf(receive).equals(call(link,"isListening")));
            stage="source_link_frequency_first";
            var set=link.getClass().getMethod("setFrequency",boolean.class,ItemStack.class);
            try{
                set.invoke(link,true,new ItemStack(Items.COPPER_INGOT));
                stage="source_link_frequency_second";set.invoke(link,false,frequencySecond(side));
            }catch(java.lang.reflect.InvocationTargetException failure){
                var cause=failure.getCause();
                System.out.printf("TLC_AIRPILOT_LINK_TUNE_DIAG side=%d receiver=%d kind=%s cause=%s%n",side,receive?1:0,category(failure),cause==null?"none":cause.getClass().getSimpleName());
                throw failure;
            }
            be.setChanged();
        }
    }
    private void verifyPilotAt(BlockPos center,boolean left,boolean right)throws Exception{
        for(int side:new int[]{-1,1}){
            boolean enabled=side<0?left:right;
            boolean lever=level.getBlockState(center.offset(pilot(side))).getValue(BlockStateProperties.POWERED);
            int received=-1,transmitted=-1;boolean linkPower=true;
            for(boolean receive:new boolean[]{false,true}){
                BlockPos linkPos=center.offset(receive?receiver(side):sender(side));
                var be=level.getBlockEntity(linkPos);
                linkPower&=level.getBlockState(linkPos).getValue(BlockStateProperties.POWERED)==enabled;
                Object link=liveLink(be);must(link!=null&&Boolean.valueOf(receive).equals(call(link,"isListening")));
                Object key=call(link,"getNetworkKey");
                ItemStack first=(ItemStack)call(call(key,"getFirst"),"getStack");
                ItemStack second=(ItemStack)call(call(key,"getSecond"),"getStack");
                must(ItemStack.isSameItemSameComponents(first,new ItemStack(Items.COPPER_INGOT))
                    &&ItemStack.isSameItemSameComponents(second,frequencySecond(side)));
                if(receive)received=((Number)call(be,"getReceivedSignal")).intValue();
                else transmitted=((Number)call(be,"getSignal")).intValue();
            }
            boolean lit=level.getBlockState(center.offset(inverter(side))).getValue(BlockStateProperties.LIT),
                    stopped=level.getBlockState(center.offset(clutch(side))).getValue(BlockStateProperties.POWERED);
            if(!(lever==enabled&&linkPower&&transmitted==(enabled?15:0)&&received==(enabled?15:0)&&lit==!enabled&&stopped==!enabled)){
                System.out.printf(Locale.ROOT,"TLC_AIRPILOT_LINK_DIAG side=%d expected=%d lever=%d tx=%d rx=%d link_power_match=%d torch=%d clutch=%d%n",
                    side,enabled?1:0,lever?1:0,transmitted,received,linkPower?1:0,lit?1:0,stopped?1:0);
                must(false);
            }
        }
    }
    private void seedAssemble()throws Exception{
        stage="source_controls";verifyPilotAt(ANCHOR,false,false);
        for(Cell c:cells.values()){stage="setup_state_"+kind(c);must(matches(c,level.getBlockState(ANCHOR.offset(c.pos))));}
        if(boarding||ready){stage="board_source_geometry";verifyBoarding(ANCHOR,"source");}
        stage="source_fuel_geometry";fuelGeometry(ANCHOR,"source");stage="setup_area";Class<?> bci=Class.forName(S+"companion.math.BoundingBox3ic");Object area=Class.forName(S+"companion.math.BoundingBox3i").getConstructor(int.class,int.class,int.class,int.class,int.class,int.class).newInstance(-7,80,33,7,93,47);
        List<BlockPos> source=cells.keySet().stream().map(ANCHOR::offset).toList();stage="setup_assemble";body=Class.forName(S+"api.SubLevelAssemblyHelper").getMethod("assembleBlocks",ServerLevel.class,BlockPos.class,Iterable.class,bci).invoke(null,level,ANCHOR,source,area);
        stage="setup_identity";must(body!=null&&body.getClass().getName().equals(S+"sublevel.ServerSubLevel"));id=(UUID)call(body,"getUniqueId");plot=(BlockPos)call(call(body,"getPlot"),"getCenterBlock");must(id!=null&&!plot.equals(ANCHOR));slot=slots().nextSetBit(0);verifyBody();
        stage="setup_source_clear";for(BlockPos b:source)must(level.getBlockState(b).isAir());
        stage="setup_convention";for(Cell c:cells.values()){Vec3 l=Vec3.atCenterOf(plot.offset(c.pos)),w=transform(l);must(w.distanceTo(Vec3.atCenterOf(ANCHOR.offset(c.pos)))<=.005);}
        System.out.println("TLC_AIRPILOT_ASSEMBLED cells=710 parent=1 roof=5 pilot_delta=6 clear_center_aisle=1 actors=0");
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
    private void drive(boolean left,boolean right){toggle(pilot(-1),left);toggle(pilot(1),right);}
    private void thrust(boolean on){drive(on,on);}
    private Frame sample(boolean heat,boolean leftDrive,boolean rightDrive)throws Exception{
        String phaseStage=stage;stage=phaseStage+"_body";verifyBody();stage=phaseStage+"_cells";for(Cell c:cells.values())must(matches(c,level.getBlockState(plot.offset(c.pos))));
        stage=phaseStage+"_pilot";verifyPilotAt(plot,leftDrive,rightDrive);
        stage=phaseStage+"_pose";
        Object pose=call(body,"logicalPose");Vec3 scale=vector(call(pose,"scale"));must(scale.distanceTo(new Vec3(1,1,1))<.001);
        Vec3 center=transform(Vec3.atCenterOf(plot)),up=transform(Vec3.atCenterOf(plot.above())).subtract(center).normalize(),forward=transform(Vec3.atCenterOf(plot.north())).subtract(center).normalize();must(Double.isFinite(center.x)&&Double.isFinite(center.y)&&Double.isFinite(center.z)&&up.y>.65);
        // Full convex bounding box corners keep all fixture cells inside owned clear volume.
        stage=phaseStage+"_hull";for(int x:new int[]{-7,8})for(int y:new int[]{0,15})for(int z:new int[]{-7,8}){Vec3 w=transform(new Vec3(plot.getX()+x,plot.getY()+y,plot.getZ()+z));must(w.x>=XMIN+1&&w.x<=XMAX&&w.z>=ZMIN+1&&w.z<=ZMAX&&w.y>=YMIN+.94&&w.y<=YMAX-1);}
        stage=phaseStage+"_actors";must(level.getEntitiesOfClass(Entity.class,new AABB(XMIN,YMIN,ZMIN,XMAX+1,YMAX+1,ZMAX+1)).isEmpty());
        stage=phaseStage+"_handle";var handleClass=Class.forName(S+"api.physics.handle.RigidBodyHandle");var vec=Class.forName("org.joml.Vector3d");Object handle=handleClass.getMethod("of",Class.forName(S+"sublevel.ServerSubLevel")).invoke(null,body);must(handle!=null&&Boolean.TRUE.equals(call(handle,"isValid")));double angular=vector(call(handle,"getAngularVelocity",vec,vec.getConstructor().newInstance())).length();Vec3 velocity=vector(call(handle,"getLinearVelocity",vec,vec.getConstructor().newInstance()));double vy=velocity.y;
        stage=phaseStage+"_burner";double gas=0;Object balloon=null;int associations=0;for(int z:new int[]{-3,3}){var b=level.getBlockEntity(plot.offset(0,5,z));must(b!=null&&b.getClass().getName().equals(BURNER));double signal=num(b,"getSignalStrength"),out=num(b,"getGasOutput");must(heat?signal==15&&out>0:signal==0&&out==0);gas+=out;Object q=call(b,"getBalloon");if(q!=null){associations++;must(q.getClass().getName().equals(BALLOON)&&Boolean.TRUE.equals(call(q,"isValid")));if(balloon==null)balloon=q;else must(q==balloon);}}
        stage=phaseStage+"_balloon";int cap=balloon==null?0:(int)num(balloon,"getCapacity");double lift=balloon==null?0:num(balloon,"getTotalLift"),filled=balloon==null?0:num(balloon,"getTotalFilledVolume");if(balloon!=null){must(cap>0&&filled>=0&&filled<=cap+.01&&lift>=0&&((Collection<?>)call(balloon,"getHeaters")).size()<=2);if(associations!=2)cap=0;else must(((Collection<?>)call(balloon,"getHeaters")).size()==2);}
        double[] rpm=new double[2],raw=new double[2],force=new double[2],airflow=new double[2],scaleFlow=new double[2],motor=new double[2];int i=0;
        for(int x:new int[]{-7,7}){
            stage=phaseStage+"_clutch";boolean moving=x<0?leftDrive:rightDrive;
            must(level.getBlockState(plot.offset(x,5,0)).getValue(BlockStateProperties.POWERED)==!moving);
            stage=phaseStage+"_motor";var m=engineAt(plot,x<0?-1:1);motor[i]=m.getGeneratedSpeed();must(motor[i]==-32);
            stage=phaseStage+"_prop";var b=level.getBlockEntity(plot.offset(x,5,-1));must(b!=null&&b.getClass().getName().equals("dev.eriksonn.aeronautics.content.blocks.propeller.small.wooden.WoodenPropellerBlockEntity")&&call(b,"getBlockDirection")==net.minecraft.core.Direction.NORTH);
            stage=phaseStage+"_prop_read";rpm[i]=num(b,"getSpeed");raw[i]=num(b,"getThrust");force[i]=num(b,"getScaledThrust");airflow[i]=num(b,"getAirflow");scaleFlow[i]=num(b,"getAirflowScaling");double p=num(b,"getCurrentAirPressure");must(p>=0&&scaleFlow[i]>=0&&scaleFlow[i]<=1);i++;
        }
        stage=phaseStage+"_fuel";verifyFuel(leftDrive,rightDrive);stage=phaseStage+"_pressure";double air=pressureAt(transform(Vec3.atCenterOf(plot.offset(0,8,0))));stage=phaseStage;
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
    private void next(int n){phase=n;phaseAt=level.getGameTime();stable=0;}
    private static double yaw(Frame f,Frame target){
        var a=target.forward;var b=f.forward;
        double angle=Math.toDegrees(Math.atan2(a.z*b.x-a.x*b.z,a.x*b.x+a.z*b.z));
        must(Double.isFinite(angle));return angle;
    }
    private void transitionSafety()throws Exception{
        verifyBody();Vec3 center=transform(Vec3.atCenterOf(plot)),up=transform(Vec3.atCenterOf(plot.above())).subtract(center).normalize();
        must(Double.isFinite(center.x)&&Double.isFinite(center.y)&&Double.isFinite(center.z)&&up.y>=.94);
        Frame target=phase==6?cruiseStart:(phase==8||phase==10?turnStart:stopStart);
        must(target!=null&&Math.abs(center.y-target.center.y)<=3);
        var handleClass=Class.forName(S+"api.physics.handle.RigidBodyHandle");var vec=Class.forName("org.joml.Vector3d");
        Object h=handleClass.getMethod("of",Class.forName(S+"sublevel.ServerSubLevel")).invoke(null,body);
        must(h!=null&&Boolean.TRUE.equals(call(h,"isValid"))&&vector(call(h,"getAngularVelocity",vec,vec.getConstructor().newInstance())).length()<=.3);
        must(level.getEntitiesOfClass(Entity.class,new AABB(XMIN,YMIN,ZMIN,XMAX+1,YMAX+1,ZMAX+1)).isEmpty());
        for(int x:new int[]{-7,8})for(int y:new int[]{0,15})for(int z:new int[]{-7,8}){
            Vec3 w=transform(new Vec3(plot.getX()+x,plot.getY()+y,plot.getZ()+z));
            must(w.x>=XMIN+1&&w.x<=XMAX&&w.z>=ZMIN+1&&w.z<=ZMAX&&w.y>=YMIN+.94&&w.y<=YMAX-1);
        }
    }
    private void nativeProps(Frame f,boolean left,boolean right){
        double[] rpm={f.left,f.right},raw={f.rawLeft,f.rawRight},force={f.thrustLeft,f.thrustRight};
        boolean[] active={left,right};
        for(int i=0;i<2;i++)if(active[i])must(Math.abs(rpm[i])>.1&&raw[i]<-.01&&force[i]>.01);
        else must(Math.abs(rpm[i])<.01&&Math.abs(raw[i])<.05&&Math.abs(force[i])<.05);
    }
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
                stage="idle";if(dt<40)return;if(!fuelInserted){insertFuel();return;}if(dt<80)return;baseline=sample(false,false,false);nativeProps(baseline,false,false);
                massBalance();mark("IDLE",baseline);System.out.printf("TLC_AIRFUEL_WARM engines=2 rpm=-32 gear=256 capacity=2048 load=0 burn_left=%d burn_right=%d%n",lastBurn[0],lastBurn[1]);
                if(boarding||ready){stage="board_mapped_geometry";verifyBoarding(plot,"mapped");boardDepartureClear();}
                System.out.println("TLC_AIRPILOT_LINKS_IDLE_PASS cabin_levers=2 receiver_zero=2 torch_lit=2 clutch_stop=2");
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
            stage="transition";transitionSafety();if(dt<(precision&&(phase==8||phase==10)?6:20))return;
            if(phase==6){
                stage="straight";Frame f=sample(true,true,true);nativeProps(f,true,true);safeMotion(f,cruiseStart);forceBalance(f,dt%20==0);
                if(dt%5==0)trim(f,cruiseStart);
                // Same hull, modes, RPM, trim and flight limits: the only
                // experimental factor is observation duration and owned corridor length.
                double forward=aligned(f,cruiseStart),distance=horizontal(cruiseStart,f);
                double speed=f.vx*cruiseStart.forward.x+f.vz*cruiseStart.forward.z;
                must(dt<=CRUISE_TICKS&&Double.isFinite(speed)&&Math.hypot(f.vx,f.vz)<=12&&forward>=0&&forward<=240);
                if(dt%WINDOW_TICKS==0){
                    double advance=forward-lastCruiseForward,mean=advance/(WINDOW_TICKS/20.0);
                    must(advance>0&&mean<=12&&distance>0&&forward/distance>=.90&&speed>=0);
                    previousWindowMean=lastWindowMean;lastWindowMean=mean;lastCruiseForward=forward;
                    cruiseSamples++;
                    System.out.printf(Locale.ROOT,"TLC_AIRFUEL_WINDOW ticks=%d step=%.4f cumulative=%.4f mean=%.4f native_speed=%.4f alignment=%.4f up=%.4f angular=%.4f altitude=%.4f airflow_left=%.4f airflow_right=%.4f scale_left=%.4f scale_right=%.4f thrust_left=%.4f thrust_right=%.4f rpm_left=%.4f rpm_right=%.4f%n",dt,advance,forward,mean,speed,forward/distance,f.up,f.angular,f.center.y-cruiseStart.center.y,f.airLeft,f.airRight,f.flowLeft,f.flowRight,f.thrustLeft,f.thrustRight,f.left,f.right);
                }
                if(dt==CRUISE_TICKS){
                    must(cruiseSamples==CRUISE_TICKS/WINDOW_TICKS);
                    // This is a finite-window observation, never an assertion of
                    // exact terminal speed or gameplay. Keep low speed a valid
                    // diagnostic outcome rather than weakening a product target.
                    System.out.printf(Locale.ROOT,"TLC_AIRFUEL_MEASURED ticks=160 windows=2 forward=%.4f mean=%.4f late_a=%.4f late_b=%.4f native_speed=%.4f target=6.0 actors=0 player=0%n",forward,forward/(dt/20.0),previousWindowMean,lastWindowMean,speed);
                    beforeCut=lastBurn.clone();System.out.printf("TLC_AIRFUEL_DRIVE engines=2 prop_rpm=256 capacity=2048 load=1024 burn_left=%d burn_right=%d%n",beforeCut[0],beforeCut[1]);stopStart=f;thrust(false);lastStable=null;next(7);
                }return;
            }
            if(phase==7||phase==9||phase==11){
                stage="stop_"+phase;Frame f=sample(true,false,false);
                if(dt%20==0)System.out.printf(Locale.ROOT,"TLC_AIRPILOT_STOP_OBS phase=%d ticks=%d horizontal_speed=%.4f vertical_speed=%.4f altitude=%.4f up=%.4f angular=%.4f rpm_left=%.4f rpm_right=%.4f raw_left=%.4f raw_right=%.4f force_left=%.4f force_right=%.4f stable=%d%n",phase,dt,Math.hypot(f.vx,f.vz),f.vy,f.center.y-stopStart.center.y,f.up,f.angular,f.left,f.right,f.rawLeft,f.rawRight,f.thrustLeft,f.thrustRight,stable);
                stage="stop_"+phase+"_props";
                // Stock getThrust uses rotationSpeed, independently lerped by 0.15 each tick.
                // Kinetic RPM and scaled force must already be stopped at the first sample;
                // raw rotor rundown must finish before the original 80-tick stable gate.
                must(Math.abs(f.left)<.01&&Math.abs(f.right)<.01);
                if(!precision)must(Math.abs(f.thrustLeft)<.05&&Math.abs(f.thrustRight)<.05);
                // Up to two native ticks for redstone propagation: the active rotor may
                // still accelerate toward its stock steady 256 before the cut takes effect.
                // Bound each side independently; a previously inactive rotor stays silent.
                double decay=Math.pow(.85,dt-2),startL=Math.abs(stopStart.rawLeft),startR=Math.abs(stopStart.rawRight);
                must(startL<=LAB_RPM+.001&&startR<=LAB_RPM+.001);
                double envL=phase==11?.05:Math.max(.05,(LAB_RPM-(LAB_RPM-startL)*.85*.85)*decay+.001);
                double envR=phase==9?.05:Math.max(.05,(LAB_RPM-(LAB_RPM-startR)*.85*.85)*decay+.001);
                if(Math.abs(f.rawLeft)>envL||Math.abs(f.rawRight)>envR)System.out.printf(Locale.ROOT,"TLC_AIRPILOT_DECAY_DIAG phase=%d ticks=%d start_left=%.4f start_right=%.4f bound_left=%.4f bound_right=%.4f%n",phase,dt,startL,startR,envL,envR);
                must(Math.abs(f.rawLeft)<=envL&&Math.abs(f.rawRight)<=envR);
                // Short pulses start from lower airspeed: the stock rotor really
                // produces residual thrust while it winds down (observed at dt20).
                // Explicit precision-only contract: residual force is bounded by the
                // native raw envelope and must be zero at the same final stop gate.
                // Full cruise proof retains its stricter dt20 zero-force gate.
                if(precision)must(Math.abs(f.thrustLeft)<=Math.abs(f.rawLeft)+.001&&Math.abs(f.thrustRight)<=Math.abs(f.rawRight)+.001
                    &&Math.abs(f.thrustLeft)<=envL+.001&&Math.abs(f.thrustRight)<=envR+.001);
                if(dt>=80){nativeProps(f,false,false);for(int x:new int[]{-7,7})must(Boolean.FALSE.equals(call(level.getBlockEntity(plot.offset(x,5,-1)),"isActive")));}
                stage="stop_"+phase+"_safety";safeMotion(f,stopStart);
                if(dt%5==0)trim(f,stopStart);stage="stop_"+phase+"_timeout";must(dt<=240);
                if(stopped(f,dt)){
                    if(phase==7){
                        must(beforeCut!=null&&lastBurn[0]<beforeCut[0]&&lastBurn[1]<beforeCut[1]);System.out.printf("TLC_AIRFUEL_STOP engines=2 prop_rpm=0 capacity=2048 load=0 burn_left=%d burn_right=%d coal_inserted=2 coal_remaining=0%n",lastBurn[0],lastBurn[1]);System.out.println("TLC_AIRPILOT_STOP_PASS stage=straight signals_zero=2 clutch_stop=2");
                        System.out.println("TLC_AIRFUEL_STOPPED stable=40 same_body=1 actors=0 player=0");finish(true);
                    }else if(phase==9){
                        leftYaw=yaw(f,turnStart);must(precision?leftYaw<=-3&&leftYaw>=-12:leftYaw<=-8&&leftYaw>=-60);
                        System.out.printf(Locale.ROOT,"TLC_AIRPILOT_STOP_PASS stage=left yaw=%.4f signals_zero=2 clutch_stop=2%n",leftYaw);
                        turnStart=f;drive(false,true);next(10);
                    }else{
                        rightYaw=yaw(f,turnStart);must(precision?rightYaw>=3&&rightYaw<=12:rightYaw>=8&&rightYaw<=60);
                        System.out.printf(Locale.ROOT,"TLC_AIRPILOT_STOP_PASS stage=right yaw=%.4f signals_zero=2 clutch_stop=2%n",rightYaw);
                        if(precision)System.out.printf(Locale.ROOT,"TLC_AIRPILOT_PRECISION_RESULT pulse_ticks=%d left_yaw=%.4f right_yaw=%.4f stop_between=1 actors=0 pilot=0%n",PRECISION_PULSE,leftYaw,rightYaw);
                        else System.out.printf(Locale.ROOT,"TLC_AIRPILOT_RESULT native_panel=1 left_yaw=%.4f right_yaw=%.4f stop_between=1 actors=0 pilot=0 speed_requirement_open=6.0%n",leftYaw,rightYaw);
                        finish(true);
                    }
                }return;
            }
            if(phase==8||phase==10){
                boolean left=phase==8;stage=left?"turn_left_drive":"turn_right_drive";
                Frame f=sample(true,left,!left);nativeProps(f,left,!left);safeMotion(f,turnStart);
                must(horizontal(f,turnStart)<=16&&Math.abs(f.up)>=.94);
                double angle=yaw(f,turnStart);must(Math.abs(angle)<=45);
                if(dt%5==0)trim(f,turnStart);
                if(dt%20==0)System.out.printf(Locale.ROOT,"TLC_AIRPILOT_TURN_OBS phase=%d ticks=%d yaw=%.4f up=%.4f angular=%.4f%n",phase,dt,angle,f.up,f.angular);
                if(precision){
                    must(dt<=PRECISION_PULSE&&Math.abs(angle)<=3&&horizontal(f,turnStart)<=1);
                    if(dt==PRECISION_PULSE){
                        must(left?angle<0:angle>0);
                        System.out.printf(Locale.ROOT,"TLC_AIRPILOT_PULSE_PASS drive=%s ticks=%d yaw=%.4f active=1 inactive=1%n",left?"left":"right",PRECISION_PULSE,angle);
                        thrust(false);stopStart=f;lastStable=null;next(phase+1);
                    }
                }else if((left&&angle<=-10)||(!left&&angle>=10)){
                    System.out.printf(Locale.ROOT,"TLC_AIRPILOT_TURN_PASS drive=%s yaw=%.4f active=1 inactive=1%n",left?"left":"right",angle);
                    thrust(false);stopStart=f;lastStable=null;next(phase+1);
                }else{must(dt<=120);must(left?angle<3:angle>-3);}
            }
        }catch(Exception failure){System.out.println("TLC_AIRPILOT_FAILURE_DIAG stage="+stage+" kind="+category(failure));finish(false);}
    }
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
