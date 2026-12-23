package fr.tlc.lab;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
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
        Object container = Class.forName(S + "api.sublevel.SubLevelContainer")
                .getMethod("getContainer",ServerLevel.class).invoke(null,level);
        h.assertTrue(container != null,"no Sable container");
        System.out.println("TLC_NAVAL294_STAGE CONTAINER_LOOKUP_OK");
        int live=loaded(container).size(), used=occupied(container);
        System.out.printf(java.util.Locale.ROOT,"TLC_NAVAL294_STAGE CONTAINER_COUNTS loaded=%d occupied=%d%n",Math.min(live,999),Math.min(used,999));
        h.assertTrue(live==0 && used==0,"fresh dedicated empty Sable dimension required");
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
        h.runAtTickTime(BUILD, () -> {
            try {
                noActors(h,origin); check(h,expected);
                BlockPos anchor=origin.offset(-9,3,-3);
                for (int x=-9;x<=-5;x++) for (int y=3;y<=4;y++) for (int z=-3;z<=4;z++) {
                    var p=origin.offset(x,y,z);
                    h.assertTrue(level.getFluidState(p).isEmpty()
                        && (hull.containsKey(p) ? level.getBlockState(p).equals(hull.get(p)) : level.getBlockState(p).isAir()),
                        "dry capture volume changed");
                }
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
                UUID id=(UUID)call(rig,"getUniqueId");
                BlockPos center=(BlockPos)call(call(rig,"getPlot"),"getCenterBlock");
                h.assertTrue(id!=null && !center.equals(anchor) && call(rig,"getLevel")==level,"bad native identity");
                var after=new LinkedHashMap<>(expected);
                for (var p:hull.keySet()) after.put(p,Blocks.AIR.defaultBlockState());
                check(h,after);
                checkRig(h,container,rig,id,anchor,center,hull);
                System.out.println("TLC_NAVAL294_ASSEMBLY_PASS hull=58 seats=3 engine=1 source_empty=58");
                Pose initial=pose(rig);
                System.out.printf(java.util.Locale.ROOT,"TLC_NAVAL294_INITIAL relative_y=%.4f%n",initial.y-origin.getY());
                Pose[] steady={null};
                int[] samples={0};
                for(int at=BUILD+1;at<=END;at++){
                    final int tick=at;
                    h.runAtTickTime(tick,()->{
                        noActors(h,origin);checkRig(h,container,rig,id,anchor,center,hull);
                        Pose p=pose(rig);
                        h.assertTrue(Math.abs(p.x-initial.x)<=2 && Math.abs(p.z-initial.z)<=2
                                && p.y>origin.getY()-4 && p.y<origin.getY()+6,
                                "body escaped conservative diagnostic bounds");
                        if(tick==START)steady[0]=p;
                        if(tick>=START){
                            samples[0]++;
                            h.assertTrue(p.horizontal(steady[0])<=0.5 && Math.abs(p.y-steady[0].y)<=0.25,
                                    "no-input pose did not settle");
                        }
                        if(tick==END){
                            check(h,after);
                            h.assertTrue(samples[0]==END-START+1 && initial.y-p.y>=1.5
                                            && p.y>=origin.getY()-1 && p.y<=origin.getY()+1.5,
                                    "inconclusive: no settled surface-band descent observed");
                            System.out.printf(java.util.Locale.ROOT,"TLC_NAVAL294_SETTLED_POSE_DIAGNOSTIC_PASS samples=%d relative_y=%.4f drop=%.4f%n",
                                    samples[0],p.y-origin.getY(),initial.y-p.y);
                            h.succeed();
                        }
                    });
                }
            } catch (ReflectiveOperationException e) {
                throw new IllegalStateException("Pinned Sable public API failed",e);
            }
        });
    }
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
    private static void checkRig(GameTestHelper h,Object container,Object rig,UUID id,BlockPos anchor,BlockPos center,Map<BlockPos,BlockState> hull){
        h.assertTrue(loaded(container).size()==1 && loaded(container).get(0)==rig && occupied(container)==1
                && id.equals(call(rig,"getUniqueId")) && !(boolean)call(rig,"isRemoved") && call(rig,"getLevel")==h.getLevel()
                && center.equals(call(call(rig,"getPlot"),"getCenterBlock")),"assembly identity changed");
        int seats=0, engines=0;
        for(var e:hull.entrySet()){
            BlockPos p=center.offset(e.getKey().subtract(anchor));
            var observed=h.getLevel().getBlockState(p);
            h.assertTrue(observed.equals(e.getValue()),"mapped hull state changed");
            String idText=BuiltInRegistries.BLOCK.getKey(observed.getBlock()).toString();
            if(SEAT_ID.equals(idText))seats++;
            if(ENGINE_ID.equals(idText)){
                engines++;
                var be=h.getLevel().getBlockEntity(p);
                h.assertTrue(be!=null && be.getClass().getName().equals("com.maxenonyme.highseas.block.entity.BoatEngineBlockEntity"),"unexpected exact engine BE");
                var fuel=(SimpleContainer)call(be,"getFuelSlot");
                h.assertTrue(fuel.isEmpty() && !(boolean)call(be,"hasDriver") && !(boolean)call(be,"hasFuel")
                        && Math.abs(interpolated(be,"getThrottle"))<=0.001 && Math.abs(interpolated(be,"getSteer"))<=0.001,
                        "unexpected fuel/driver/input state");
            }
        }
        h.assertTrue(seats==3&&engines==1,"seat or engine count differs");
    }
    private static void noActors(GameTestHelper h,BlockPos o) {
        h.assertTrue(h.getLevel().getServer().getPlayerList().getPlayers().isEmpty() && h.getLevel().getEntitiesOfClass(Entity.class,
            new AABB(o.getX()-18,o.getY()-6,o.getZ()-22,o.getX()+19,o.getY()+8,o.getZ()+23)).isEmpty(),
            "no players or external entities permitted");
    }
    private static List<?> loaded(Object x){return (List<?>)call(x,"getAllSubLevels");}
    private static int occupied(Object x){return ((BitSet)call(x,"getOccupancy")).cardinality();}
    private static Pose pose(Object rig){Object p=call(call(rig,"logicalPose"),"position");return new Pose(number(p,"x"),number(p,"y"),number(p,"z"));}
    private static Object call(Object o,String m){
        try{return o.getClass().getMethod(m).invoke(o);}
        catch(ReflectiveOperationException e){throw new IllegalStateException("Pinned API missing: "+m,e);}
    }
    private static double interpolated(Object o,String m){
        try {
            double v=((Number)o.getClass().getMethod(m,float.class).invoke(o,1.0f)).doubleValue();
            if(!Double.isFinite(v))throw new IllegalStateException("non-finite pinned input measurement");
            return v;
        } catch(ReflectiveOperationException e){throw new IllegalStateException("Pinned input API missing: "+m,e);}
    }
    private static double number(Object o,String m){
        double v=((Number)call(o,m)).doubleValue();
        if(!Double.isFinite(v))throw new IllegalStateException("non-finite pinned API measurement");
        return v;
    }
}
