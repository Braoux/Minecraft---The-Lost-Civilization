package fr.tlc.lab;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.lang.invoke.MethodHandle;
import java.lang.invoke.MethodHandles;
import java.lang.invoke.MethodType;
import java.util.ArrayList;
import java.util.BitSet;
import java.util.HexFormat;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.entity.Entity;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;

@GameTestHolder("tlc_gametest")
@PrefixGameTestTemplate(false)
public final class Naval294ReferenceTests {
    private static final String S = "dev.ryanhcode.sable.";
    private static final String ENGINE_ID = "create_high_seas:boat_engine";
    private static final String SEAT_ID = "create:white_seat";
    private static final int BUILD = 20, START = 120, END = 200;
    private static final String RLE_SHA = "fd59077972baf33f92255672dd3344219712a158f7d8afe26d3a7842ee92433f";
    private record Pose(double x, double y, double z) {
        double horizontal(Pose other) { return Math.hypot(x-other.x,z-other.z); }
    }

    @GameTest(template = "naval294_empty_pad", timeoutTicks = 230)
    public static void exactNavalAssemblyAndSettlingDiagnostic(GameTestHelper h) throws Exception {
        ServerLevel level = h.getLevel();
        BlockPos origin = h.absolutePos(PadTests.templateOrigin(h).offset(18,6,22));
        h.assertTrue(h.absolutePos(PadTests.templateOrigin(h).offset(19,6,22)).equals(origin.east())
                && h.absolutePos(PadTests.templateOrigin(h).offset(18,6,23)).equals(origin.south()),
                "Rotation.NONE only");
        System.out.println("TLC_NAVAL294_STAGE ORIGIN_OK");
        ContainerAccess container = exactFreshContainer(h,level);
        noActors(h,origin);
        JsonObject plan;
        try (var resource = Naval294ReferenceTests.class.getResourceAsStream("/tlc294/naval-basin-v0.1-fixture-rle.json")) {
            h.assertTrue(resource != null,"exact RLE resource missing");
            byte[] data = resource.readNBytes(65536);
            h.assertTrue(resource.read()==-1 && HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256")
                    .digest(data)).equals(RLE_SHA),"RLE bytes differ from reviewed fixture");
            plan = JsonParser.parseString(new String(data,StandardCharsets.UTF_8)).getAsJsonObject();
        }
        var guard = expand(h,plan,"guard",origin,18060);
        var solid = expand(h,plan,"solid_stage",origin,2319);
        var water = expand(h,plan,"water_stage",origin,6003);
        var hull = expand(h,plan,"boat_stage",origin,58);
        var expected = new LinkedHashMap<>(guard);
        for (var phase : List.of(solid,water,hull))
            for (var p : phase.keySet()) {
                h.assertTrue(expected.get(p)!=null && expected.get(p).isAir(), "phase outside empty disjoint guard");
                expected.put(p,phase.get(p));
            }
        check(h,guard);
        place(h,solid); check(h,solid);
        place(h,water); check(h,water);
        place(h,hull); check(h,expected);
        System.out.println("TLC_NAVAL294_INSTALL_PASS guard=18060 solids=2319 waters=6003 hull=58");
        // GameTestInfo iterates its Object2LongOpenHashMap while running a
        // callback. Register every tick now, not recursively inside BUILD.
        AssemblyFrame[] ready={null};
        boolean[] buildEntered={false};
        int[] lastTick={BUILD};
        Pose[] steady={null};
        int[] samples={0};
        h.runAtTickTime(BUILD, () -> {
            String[] buildStage={"BUILD_LIFECYCLE"};
            try {
                if(buildEntered[0] || h.getTick()!=BUILD) {
                    System.out.println("TLC_NAVAL294_BUILD_LIFECYCLE_REFUSED");
                    h.assertTrue(false,"duplicate or mistimed BUILD callback");
                }
                buildEntered[0]=true;
                buildStage[0]="NO_ACTORS"; noActors(h,origin); buildStage[0]="SOURCE_GUARD"; check(h,expected);
                buildStage[0]="CAPTURE";
                BlockPos anchor=origin.offset(-9,3,-3);
                for (int x=-9;x<=-5;x++) for (int y=3;y<=4;y++) for (int z=-3;z<=4;z++) {
                    var p=origin.offset(x,y,z);
                    h.assertTrue(level.getFluidState(p).isEmpty()
                        && (hull.containsKey(p) ? level.getBlockState(p).equals(hull.get(p)) : level.getBlockState(p).isAir()),
                        "dry capture volume changed");
                }
                buildStage[0]="ASSEMBLE";
                Class<?> b3ic=Class.forName(S+"companion.math.BoundingBox3ic");
                Object box=Class.forName(S+"companion.math.BoundingBox3i")
                        .getConstructor(int.class,int.class,int.class,int.class,int.class,int.class)
                        .newInstance(anchor.getX(),anchor.getY(),anchor.getZ(),
                                anchor.getX()+4,anchor.getY()+1,anchor.getZ()+7);
                Object rig=Class.forName(S+"api.SubLevelAssemblyHelper")
                        .getMethod("assembleBlocks",ServerLevel.class,BlockPos.class,Iterable.class,b3ic)
                        .invoke(null,level,anchor,new ArrayList<>(hull.keySet()),box);
                h.assertTrue(rig!=null && rig.getClass().getName().equals(S+"sublevel.ServerSubLevel"),
                        "unexpected assembly type");
                buildStage[0]="IDENTITY";
                UUID id=(UUID)call(rig,"getUniqueId");
                BlockPos center=(BlockPos)call(call(rig,"getPlot"),"getCenterBlock");
                h.assertTrue(id!=null && !center.equals(anchor) && call(rig,"getLevel")==level,"bad native identity");
                var after=new LinkedHashMap<>(expected);
                for (var p:hull.keySet()) after.put(p,Blocks.AIR.defaultBlockState());
                buildStage[0]="SOURCE_AFTER"; check(h,after);
                checkRig(h,container,rig,id,anchor,center,hull,buildStage);
                System.out.println("TLC_NAVAL294_ASSEMBLY_PASS hull=58 seats=3 engine=1 source_empty=58");
                buildStage[0]="POSE_READ"; Pose initial=pose(rig);
                ready[0]=new AssemblyFrame(rig,id,anchor,center,java.util.Collections.unmodifiableMap(new LinkedHashMap<>(after)),initial);
                System.out.printf(java.util.Locale.ROOT,"TLC_NAVAL294_INITIAL relative_y=%.4f%n",initial.y-origin.getY());
            } catch (ReflectiveOperationException e) {
                System.out.println("TLC_NAVAL294_BUILD_FAILURE stage="+buildStage[0]);
                throw new IllegalStateException("Pinned Sable public API failed",e);
            } catch (RuntimeException | LinkageError failure) {
                System.out.println("TLC_NAVAL294_BUILD_FAILURE stage="+buildStage[0]);
                throw failure;
            }
        });
        for(int at=BUILD+1;at<=END;at++){
            final int tick=at;
            h.runAtTickTime(tick,()->{
                String[] stage={"SCHEDULE"};
                try {
                    h.assertTrue(h.getTick()==tick && buildEntered[0] && ready[0]!=null && lastTick[0]==tick-1,
                            "mistimed, duplicated or missing scheduled tick");
                    lastTick[0]=tick;
                    AssemblyFrame frame=ready[0];
                    Object rig=frame.rig(); UUID id=frame.id();
                    BlockPos anchor=frame.anchor(),center=frame.center();
                    Map<BlockPos,BlockState> after=frame.after(); Pose initial=frame.initial();
                    if(tick==BUILD+1)System.out.println("TLC_NAVAL294_FIRST_TICK tick=21");
                    stage[0]="NO_ACTORS";
                    noActors(h,origin);checkRig(h,container,rig,id,anchor,center,hull,stage);
                    stage[0]="POSE_READ"; Pose p=pose(rig);
                    stage[0]="BOUNDS";
                    h.assertTrue(Math.abs(p.x-initial.x)<=2 && Math.abs(p.z-initial.z)<=2
                            && p.y>origin.getY()-4 && p.y<origin.getY()+6,
                            "body escaped conservative diagnostic bounds");
                    if(tick==START)steady[0]=p;
                    if(tick>=START){
                        samples[0]++; stage[0]="SETTLE";
                        h.assertTrue(p.horizontal(steady[0])<=0.5 && Math.abs(p.y-steady[0].y)<=0.25,
                                "no-input pose did not settle");
                    }
                    if(tick==END){
                        stage[0]="FINAL_GUARD"; checkEnd(h,after,hull,water,solid,p,initial,steady[0],origin,samples[0]);
                        stage[0]="FINAL_BAND"; h.assertTrue(samples[0]==END-START+1 && initial.y-p.y>=1.5
                                        && p.y>=origin.getY()-1 && p.y<=origin.getY()+1.5,
                                "inconclusive: no settled surface-band descent observed");
                        System.out.printf(java.util.Locale.ROOT,"TLC_NAVAL294_SETTLED_POSE_DIAGNOSTIC_PASS samples=%d relative_y=%.4f drop=%.4f%n",
                                samples[0],p.y-origin.getY(),initial.y-p.y);
                        h.succeed();
                    }
                } catch (RuntimeException | LinkageError failure) {
                    System.out.printf(java.util.Locale.ROOT,"TLC_NAVAL294_TICK_FAILURE tick=%d samples=%d stage=%s%n",tick,samples[0],stage[0]);
                    throw failure;
                }
            });
        }
        System.out.println("TLC_NAVAL294_SCHEDULE_ARMED callbacks=181");
    }
    private record AssemblyFrame(Object rig,UUID id,BlockPos anchor,BlockPos center,
                                 Map<BlockPos,BlockState> after,Pose initial) {}
    private static Map<BlockPos,BlockState> expand(GameTestHelper h,JsonObject root,String key,BlockPos origin,int count) {
        var out=new LinkedHashMap<BlockPos,BlockState>();
        JsonArray rows=root.getAsJsonArray(key);
        for(var item:rows) {
            var r=item.getAsJsonArray();
            int y=r.get(0).getAsInt(),z=r.get(1).getAsInt(),a=r.get(2).getAsInt(),b=r.get(3).getAsInt();
            h.assertTrue(r.size()==5 && y>=-5 && y<=6 && z>=-21 && z<=21 && a>=-17&&b<=17&&a<=b,
                    "RLE row outside fixed synthetic guard");
            BlockState state=state(h,r.get(4).getAsString());
            for(int x=a;x<=b;x++) h.assertTrue(out.put(origin.offset(x,y,z),state)==null,"duplicate RLE position");
        }
        h.assertTrue(out.size()==count,"RLE expansion count differs");
        return out;
    }
    private static BlockState state(GameTestHelper h,String expr) {
        // Only the exact fixture can introduce states; reject unknown property expressions rather than guessing.
        int i=expr.indexOf('[');
        ResourceLocation id=ResourceLocation.parse(i<0?expr:expr.substring(0,i));
        var b=BuiltInRegistries.BLOCK.get(id);
        h.assertTrue(id.equals(BuiltInRegistries.BLOCK.getKey(b)),"registry block absent");
        if(i<0)return b.defaultBlockState();
        return switch(expr) {
            case "minecraft:water[level=0]" -> Blocks.WATER.defaultBlockState();
            case "create:white_seat[waterlogged=false]" -> b.defaultBlockState().setValue(BlockStateProperties.WATERLOGGED,false);
            case "create_high_seas:boat_engine[facing=north,powered=false]" -> b.defaultBlockState()
                    .setValue(BlockStateProperties.HORIZONTAL_FACING,Direction.NORTH).setValue(BlockStateProperties.POWERED,false);
            default -> throw new IllegalStateException("Unhandled reviewed fixture property expression");
        };
    }
    private static void place(GameTestHelper h,Map<BlockPos,BlockState> phase) {
        for(var e:phase.entrySet()){
            h.assertTrue(h.getLevel().getBlockState(e.getKey()).isAir(),"placement compare-and-set refused");
            h.assertTrue(h.getLevel().setBlock(e.getKey(),e.getValue(),3),"placement refused");
        }
    }
    private static void check(GameTestHelper h,Map<BlockPos,BlockState> states) {
        for(var e:states.entrySet())h.assertTrue(h.getLevel().getBlockState(e.getKey()).equals(e.getValue()),"exact fixture state differs");
    }
    // Diagnostic-only replacement for the exact final guard read. Identical ordered
    // state equality and assertion; emit one bounded first-failure category, no coordinates.
    private static void checkEnd(GameTestHelper h,Map<BlockPos,BlockState> states,
                                 Map<BlockPos,BlockState> hull,Map<BlockPos,BlockState> water,
                                 Map<BlockPos,BlockState> solid,Pose p,Pose initial,Pose steady,
                                 BlockPos origin,int samples) {
        for(var e:states.entrySet()) {
            var observed=h.getLevel().getBlockState(e.getKey());
            boolean equal=observed.equals(e.getValue());
            if(!equal) {
                String role=hull.containsKey(e.getKey()) ? "HULL_SOURCE_AIR"
                        : water.containsKey(e.getKey()) ? "WATER"
                        : solid.containsKey(e.getKey()) ? "SOLID" : "GUARD_AIR";
                String actual=observed.isAir() ? "AIR" : observed.is(Blocks.WATER)
                        ? (observed.getFluidState().isSource() ? "WATER_SOURCE" : "WATER_FLOW") : "OTHER";
                System.out.printf(java.util.Locale.ROOT,
                        "TLC_NAVAL294_FINAL_GUARD_REFUSED tick=200 samples=%d role=%s observed=%s relative_y=%.4f drop=%.4f horizontal_drift=%.4f vertical_drift=%.4f%n",
                        samples,role,actual,p.y-origin.getY(),initial.y-p.y,
                        p.horizontal(steady),Math.abs(p.y-steady.y));
            }
            h.assertTrue(equal,"exact fixture state differs");
        }
    }
    private static void checkRig(GameTestHelper h,ContainerAccess container,Object rig,UUID id,BlockPos anchor,BlockPos center,Map<BlockPos,BlockState> hull,String[] stage){
        stage[0]="RIG_IDENTITY"; h.assertTrue(loaded(container).size()==1 && loaded(container).get(0)==rig && occupied(container)==1
                && id.equals(call(rig,"getUniqueId")) && !(boolean)call(rig,"isRemoved") && call(rig,"getLevel")==h.getLevel()
                && center.equals(call(call(rig,"getPlot"),"getCenterBlock")),"assembly identity changed");
        int seats=0, engines=0;
        for(var e:hull.entrySet()){
            stage[0]="RIG_HULL"; BlockPos p=center.offset(e.getKey().subtract(anchor));
            var observed=h.getLevel().getBlockState(p);
            h.assertTrue(observed.equals(e.getValue()),"mapped hull state changed");
            String idText=BuiltInRegistries.BLOCK.getKey(observed.getBlock()).toString();
            if(SEAT_ID.equals(idText))seats++;
            if(ENGINE_ID.equals(idText)){
                engines++; stage[0]="ENGINE_BE";
                var be=h.getLevel().getBlockEntity(p);
                h.assertTrue(be!=null && be.getClass().getName().equals("com.maxenonyme.highseas.block.entity.BoatEngineBlockEntity"),"unexpected exact engine BE");
                stage[0]="ENGINE_INPUT"; var fuel=(SimpleContainer)call(be,"getFuelSlot");
                h.assertTrue(fuel.isEmpty() && !(boolean)call(be,"hasDriver") && !(boolean)call(be,"hasFuel")
                        && Math.abs(number(be,"getThrottle"))<=0.001 && Math.abs(number(be,"getSteer"))<=0.001,
                        "unexpected fuel/driver/input state");
            }
        }
        stage[0]="RIG_COUNTS"; h.assertTrue(seats==3&&engines==1,"seat or engine count differs");
    }
    private static void noActors(GameTestHelper h,BlockPos o) {
        h.assertTrue(h.getLevel().getServer().getPlayerList().getPlayers().isEmpty() && h.getLevel().getEntitiesOfClass(Entity.class,
            new AABB(o.getX()-18,o.getY()-6,o.getZ()-22,o.getX()+19,o.getY()+8,o.getZ()+23)).isEmpty(),
            "no players or external entities permitted");
    }
    // Exact server overload and erased descriptors; avoid reflection enumeration of client-only overloads.
    private record ContainerAccess(Object receiver,MethodHandle loaded,MethodHandle occupancy) {}
    private static ContainerAccess exactFreshContainer(GameTestHelper h,ServerLevel level) {
        String step="CONTAINER_CLASS_LOAD";
        try {
            Class<?> base=Class.forName(S+"api.sublevel.SubLevelContainer");
            Class<?> server=Class.forName(S+"api.sublevel.ServerSubLevelContainer");
            System.out.println("TLC_NAVAL294_STAGE CONTAINER_CLASS_LOAD_OK");
            step="CONTAINER_HANDLE_RESOLVE";
            MethodHandles.Lookup lookup=MethodHandles.publicLookup();
            MethodHandle get=lookup.findStatic(base,"getContainer",MethodType.methodType(server,ServerLevel.class));
            MethodHandle loads=lookup.findVirtual(base,"getAllSubLevels",MethodType.methodType(List.class));
            MethodHandle occupancy=lookup.findVirtual(base,"getOccupancy",MethodType.methodType(BitSet.class));
            MethodHandle getLevel=lookup.findVirtual(server,"getLevel",MethodType.methodType(ServerLevel.class));
            System.out.println("TLC_NAVAL294_STAGE CONTAINER_HANDLE_RESOLVE_OK");
            step="CONTAINER_INVOKE";
            Object receiver=get.invoke(level);
            System.out.println("TLC_NAVAL294_STAGE CONTAINER_INVOKE_OK");
            step="NULL_CONTAINER";
            h.assertTrue(receiver!=null,"no Sable container");
            step="CONTAINER_IDENTITY";
            h.assertTrue(server.isInstance(receiver)&&getLevel.invoke(receiver)==level,
                    "container must belong to this server dimension");
            ContainerAccess result=new ContainerAccess(receiver,loads,occupancy);
            System.out.println("TLC_NAVAL294_STAGE CONTAINER_LOOKUP_OK");
            step="CONTAINER_LOADS";
            int live=loaded(result).size();
            step="CONTAINER_OCCUPANCY";
            int used=occupied(result);
            System.out.printf(java.util.Locale.ROOT,"TLC_NAVAL294_STAGE CONTAINER_COUNTS loaded=%d occupied=%d%n",
                    Math.min(live,999),Math.min(used,999));
            step="FRESHNESS";
            h.assertTrue(live==0&&used==0,"fresh dedicated empty Sable dimension required");
            return result;
        }catch(Throwable failure){
            if(failure instanceof VirtualMachineError fatal)throw fatal;
            if(failure instanceof ThreadDeath fatal)throw fatal;
            String category=containerCause(failure);
            System.out.printf(java.util.Locale.ROOT,"TLC_NAVAL294_SETUP_REFUSED step=%s cause=%s%n",step,category);
            throw new IllegalStateException("Pinned container setup refused: "+step+"/"+category);
        }
    }
    private static final class ContainerAccessFailure extends IllegalStateException {
        private final String category;
        ContainerAccessFailure(String category){super("Pinned container accessor refused: "+category);this.category=category;}
    }
    private static Object invokeContainer(MethodHandle handle,Object receiver){
        try{return handle.invoke(receiver);}
        catch(Throwable failure){
            if(failure instanceof VirtualMachineError fatal)throw fatal;
            if(failure instanceof ThreadDeath fatal)throw fatal;
            throw new ContainerAccessFailure(containerCause(failure));
        }
    }
    private static String containerCause(Throwable failure){
        Throwable c=failure;
        for(int i=0;i<5&&c!=null;i++,c=c.getCause()){
            if(c instanceof ContainerAccessFailure wrapped)return wrapped.category;
            if(c instanceof java.lang.invoke.WrongMethodTypeException)return "WRONG_METHOD_TYPE";
            if(c instanceof java.lang.reflect.InaccessibleObjectException)return "INACCESSIBLE_OBJECT";
            if(c instanceof IllegalArgumentException)return "ILLEGAL_ARGUMENT";
            if(c instanceof NoClassDefFoundError)return "NO_CLASS_DEF";
            if(c instanceof NoSuchMethodException)return "NO_METHOD";
            if(c instanceof IllegalAccessException||c instanceof SecurityException)return "ACCESS";
            if(c instanceof java.lang.reflect.InvocationTargetException)return "INVOCATION";
            if(c instanceof ClassNotFoundException)return "CLASS_MISSING";
            if(c instanceof LinkageError)return "LINKAGE";
            if(c instanceof ClassCastException)return "TYPE";
            if(c instanceof NullPointerException)return "NULL_VALUE";
        }
        return "GUARD_OR_OTHER";
    }
    private static List<?> loaded(ContainerAccess c){return (List<?>)invokeContainer(c.loaded,c.receiver);}
    private static int occupied(ContainerAccess c){return ((BitSet)invokeContainer(c.occupancy,c.receiver)).cardinality();}
    private static Pose pose(Object rig){Object p=call(call(rig,"logicalPose"),"position");return new Pose(number(p,"x"),number(p,"y"),number(p,"z"));}
    private static Object call(Object o,String m){
        try{return o.getClass().getMethod(m).invoke(o);}
        catch(ReflectiveOperationException e){throw new IllegalStateException("Pinned API missing: "+m,e);}
    }
    private static double number(Object o,String m){
        double v=((Number)call(o,m)).doubleValue();
        if(!Double.isFinite(v))throw new IllegalStateException("non-finite pinned API measurement");
        return v;
    }
}
