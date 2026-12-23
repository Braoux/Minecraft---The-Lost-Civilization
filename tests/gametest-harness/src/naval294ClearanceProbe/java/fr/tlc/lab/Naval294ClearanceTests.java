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
import net.minecraft.world.phys.Vec3;
import java.lang.reflect.Method;
import net.minecraft.world.entity.Entity;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;

@GameTestHolder("tlc_gametest")
@PrefixGameTestTemplate(false)
public final class Naval294ClearanceTests {
    private static final String S = "dev.ryanhcode.sable.";
    private static final String ENGINE_ID = "create_high_seas:boat_engine";
    private static final String SEAT_ID = "create:white_seat";
    private static final int BUILD = 20, START = 120, END = 200;
    private static final String RLE_SHA = "fd59077972baf33f92255672dd3344219712a158f7d8afe26d3a7842ee92433f";
    private record Pose(double x, double y, double z) {
        double horizontal(Pose other) { return Math.hypot(x-other.x,z-other.z); }
    }

    @GameTest(template = "naval294_clearance_pad", timeoutTicks = 230)
    public static void wetOrDryClearanceIndependent(GameTestHelper h) throws Exception {
        ServerLevel level = h.getLevel();
        String mode=System.getProperty("tlc.naval294.mode");
        h.assertTrue("wet".equals(mode)||"dry".equals(mode),"explicit independent wet/dry run mode required");
        boolean wet="wet".equals(mode);
        System.out.println("TLC_NAVAL294_CLEARANCE_MODE "+mode);
        BlockPos origin = h.absolutePos(PadTests.templateOrigin(h).offset(18,6,22));
        h.assertTrue(h.absolutePos(PadTests.templateOrigin(h).offset(19,6,22)).equals(origin.east())
                && h.absolutePos(PadTests.templateOrigin(h).offset(18,6,23)).equals(origin.south()),
                "Rotation.NONE only");
        System.out.println("TLC_NAVAL294_CLEARANCE_STAGE ORIGIN_OK");
        ContainerAccess container = exactFreshContainer(h,level);
        noActors(h,origin);
        JsonObject plan;
        try (var resource = Naval294ClearanceTests.class.getResourceAsStream("/tlc294/naval-basin-v0.1-fixture-rle.json")) {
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
        if(!wet) for(var p:water.keySet())expected.put(p,guard.get(p));
        check(h,guard);
        place(h,solid); check(h,solid);
        if(wet){place(h,water);check(h,water);}
        else for(var p:water.keySet())h.assertTrue(level.getBlockState(p).isAir(),"dry comparator contains water");

        place(h,hull); check(h,expected);
        System.out.printf("TLC_NAVAL294_CLEARANCE_INSTALL_PASS guard=18060 solids=2319 waters=%d hull=58%n",wet?6003:0);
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
                System.out.println("TLC_NAVAL294_CLEARANCE_ASSEMBLY_PASS hull=58 seats=3 engine=1 source_empty=58");
                verifyInitialConvention(h,rig,anchor,center,hull);
                Pose initial=pose(rig);
                Geometry initialGeometry=geometry(h,rig,origin,anchor,center,hull,after,false,false);
                final double initialMin=initialGeometry.minY;
                System.out.printf(java.util.Locale.ROOT,"TLC_NAVAL294_CLEARANCE_INITIAL min_y=%.5f%n",initialMin);
                Geometry[] steady={null};
                double[] minWet={Double.POSITIVE_INFINITY}, maxDry={Double.NEGATIVE_INFINITY};
                int[] samples={0};
                for(int at=BUILD+1;at<=END;at++){
                    final int tick=at;
                    h.runAtTickTime(tick,()->{
                        noActors(h,origin);checkRig(h,container,rig,id,anchor,center,hull);
                        Pose p=pose(rig);
                        h.assertTrue(Math.abs(p.x-initial.x)<=2 && Math.abs(p.z-initial.z)<=2
                                && p.y>origin.getY()-5 && p.y<origin.getY()+6,
                                "body escaped conservative diagnostic bounds");
                        if(tick>=START){
                            Geometry g=geometry(h,rig,origin,anchor,center,hull,after,true,wet);
                            if(tick==START)steady[0]=g;
                            samples[0]++;
                            h.assertTrue(g.corners.size()==steady[0].corners.size(),"corner count changed");
                            for(int i=0;i<g.corners.size();i++){
                                Vec3 v=g.corners.get(i), base=steady[0].corners.get(i);
                                h.assertTrue(Math.hypot(v.x-base.x,v.z-base.z)<=0.5
                                        && Math.abs(v.y-base.y)<=0.25,"full transformed hull failed stable window");
                            }
                            if(wet)minWet[0]=Math.min(minWet[0],g.minY);
                            else maxDry[0]=Math.max(maxDry[0],g.minY);
                            if(tick==END){
                                check(h,after);
                                h.assertTrue(samples[0]==END-START+1&&initialMin-g.minY>=1.5,
                                        "inconclusive: no full continuous surface/floor descent");
                                System.out.printf(java.util.Locale.ROOT,
                                    "TLC_NAVAL294_CLEARANCE_%s_WITNESS_PASS samples=%d initial_min_y=%.5f final_min_y=%.5f window_bound=%.5f wet_floor_quadrants=%d freeboard=%d prop_wet=%d%n",
                                    wet?"WET":"DRY",samples[0],initialMin-origin.getY(),g.minY-origin.getY(),
                                    (wet?minWet[0]:maxDry[0])-origin.getY(),g.quadrants,g.freeboard,g.prop);
                                h.succeed();
                            }
                        }
                    });
                }
            } catch (ReflectiveOperationException e) {
                throw new IllegalStateException("Pinned Sable public API failed",e);
            }
        });
    }
    // Exact Sable Pose3dc public Vec3 overload was verified in pinned companion 1.6.0 bytecode.
    private static final double CLEARANCE=0.05;
    private record Geometry(List<Vec3> corners,double minY,int quadrants,int freeboard,int prop) {}
    private record Transform(Object pose, Method method, Method inverse) {
        Vec3 world(Vec3 local){return invoke(method,local);}
        Vec3 local(Vec3 world){return invoke(inverse,world);}
        private Vec3 invoke(Method m,Vec3 arg){
            try{
                Vec3 p=(Vec3)m.invoke(pose,arg);
                if(!Double.isFinite(p.x)||!Double.isFinite(p.y)||!Double.isFinite(p.z))
                    throw new IllegalStateException("non-finite transformed point");
                return p;
            }catch(ReflectiveOperationException e){throw new IllegalStateException("pinned pose transform failed",e);}
        }
    }
    private static Transform transform(GameTestHelper h,Object rig){
        try{
            Object pose=call(rig,"logicalPose");
            Class<?> iface=Class.forName(S+"companion.math.Pose3dc");
            h.assertTrue(iface.isInstance(pose),"unexpected exact Pose3dc ABI");
            Object scale=call(pose,"scale"),q=call(pose,"orientation");
            h.assertTrue(Math.abs(number(scale,"x")-1)<=0.0001 && Math.abs(number(scale,"y")-1)<=0.0001
                    && Math.abs(number(scale,"z")-1)<=0.0001,"non-unit pose scale");
            double x=number(q,"x"),y=number(q,"y"),z=number(q,"z"),w=number(q,"w");
            h.assertTrue(Math.abs(x*x+y*y+z*z+w*w-1)<=0.0001,"non-normalized pose orientation");
            return new Transform(pose,iface.getMethod("transformPosition",Vec3.class),
                    iface.getMethod("transformPositionInverse",Vec3.class));
        }catch(ReflectiveOperationException e){throw new IllegalStateException("pinned Pose3dc public API failed",e);}
    }
    private static Vec3 point(BlockPos p,double x,double y,double z){
        return new Vec3(p.getX()+x,p.getY()+y,p.getZ()+z);
    }
    private static void verifyInitialConvention(GameTestHelper h,Object rig,BlockPos a,BlockPos c,Map<BlockPos,BlockState> hull){
        Transform t=transform(h,rig);
        int n=0;
        for(var p:hull.keySet()) {
            var mapped=c.offset(p.subtract(a));
            for(int x=0;x<=1;x++)for(int y=0;y<=1;y++)for(int z=0;z<=1;z++){
                Vec3 local=point(mapped,x,y,z),world=t.world(local),original=point(p,x,y,z);
                h.assertTrue(world.distanceTo(original)<=0.005 && t.local(world).distanceTo(local)<=0.005,
                        "initial plot-to-world convention or round trip differs");
                n++;
            }
        }
        h.assertTrue(n==464,"initial convention incomplete");
        System.out.println("TLC_NAVAL294_CLEARANCE_CONVENTION_PASS corners=464");
    }
    private static Geometry geometry(GameTestHelper h,Object rig,BlockPos origin,BlockPos anchor,BlockPos center,
            Map<BlockPos,BlockState> hull,Map<BlockPos,BlockState> after,boolean enforce,boolean wet){
        Transform t=transform(h,rig);
        var corners=new ArrayList<Vec3>();
        double lowest=Double.POSITIVE_INFINITY;
        Vec3 bottom=null;
        int quadrants=0,freeboard=0,prop=0;
        for(var entry:hull.entrySet()){
            BlockPos source=entry.getKey(),mapped=center.offset(source.subtract(anchor));
            double lx=Double.POSITIVE_INFINITY,ly=lx,lz=lx,hx=Double.NEGATIVE_INFINITY,hy=hx,hz=hx;
            for(int x=0;x<=1;x++)for(int y=0;y<=1;y++)for(int z=0;z<=1;z++){
                Vec3 v=t.world(point(mapped,x,y,z));corners.add(v);
                lx=Math.min(lx,v.x);ly=Math.min(ly,v.y);lz=Math.min(lz,v.z);
                hx=Math.max(hx,v.x);hy=Math.max(hy,v.y);hz=Math.max(hz,v.z);
                if(v.y<lowest){lowest=v.y;bottom=v;}
            }
            if(enforce) {
                // Expand even non-full seat/engine blocks to full cubes, so any pass is conservative.
                int x0=floor(lx-CLEARANCE),x1=floor(hx+CLEARANCE);
                int y0=floor(ly-CLEARANCE),y1=floor(hy+CLEARANCE);
                int z0=floor(lz-CLEARANCE),z1=floor(hz+CLEARANCE);
                long nx=(long)x1-x0+1,ny=(long)y1-y0+1,nz=(long)z1-z0+1;
                h.assertTrue(nx>=1&&nx<=4&&ny>=1&&ny<=4&&nz>=1&&nz<=4&&nx*ny*nz<=64,
                        "out-of-bounds hull-cell scan");
                for(int x=x0;x<=x1;x++)for(int y=y0;y<=y1;y++)for(int z=z0;z<=z1;z++){
                    BlockPos cell=new BlockPos(x,y,z);
                    BlockState expected=checked(h,after,cell);
                    boolean solid=!expected.isAir()&&!expected.is(Blocks.WATER);
                    // Dry run permits floor contact only, not wall/support/other solid contact.
                    h.assertTrue(!solid || (!wet && y==origin.getY()-5 && expected.is(Blocks.STONE_BRICKS)),
                            "transformed full-cube clearance refused");
                }
            }
            if(enforce&&wet){
                int dx=source.getX()-origin.getX(), dy=source.getY()-origin.getY(), dz=source.getZ()-origin.getZ();
                if(dy==3&&entry.getValue().is(Blocks.SPRUCE_PLANKS)&&dx!=-7&&dz!=0
                    && submerged(h,after,t.world(point(mapped,0.5,0.02,0.5)))){
                    int bit=(dx>-7?1:0)+(dz>0?2:0);quadrants|=(1<<bit);
                }
                String id=BuiltInRegistries.BLOCK.getKey(entry.getValue().getBlock()).toString();
                if(SEAT_ID.equals(id)){
                    Vec3 air=t.world(point(mapped,0.5,1.10,0.5));
                    h.assertTrue(freeboard(h,origin,after,air),"seat above-water freeboard missing");
                    freeboard++;
                }
                if(ENGINE_ID.equals(id)){
                    for(double xx:new double[]{0.2,0.8})for(double yy:new double[]{-0.7,-0.2})
                        for(double zz:new double[]{0.2,0.8}){
                            h.assertTrue(submerged(h,after,t.world(point(mapped,xx,yy,zz))),
                                    "under-engine source-water clearance refused");
                            prop++;
                        }
                    h.assertTrue(submerged(h,after,t.world(point(mapped,0.5,-0.45,0.5))),
                            "under-engine center source water absent");prop++;
                }
            }
        }
        h.assertTrue(corners.size()==464&&bottom!=null&&Double.isFinite(lowest),"geometry point count differs");
        if(enforce&&wet){
            h.assertTrue(quadrants==15&&freeboard==3&&prop==9,"submerged quadrants/freeboard/prop witness incomplete");
            h.assertTrue(lowest>origin.getY()-4+CLEARANCE,"conservative wet floor clearance refused");
        }else if(enforce){
            h.assertTrue(lowest>=origin.getY()-4-0.10 && lowest<=origin.getY()-4+0.05,
                    "dry hull did not reach floor contact band");
            BlockPos floorCell=new BlockPos(floor(bottom.x),origin.getY()-5,floor(bottom.z));
            h.assertTrue(checked(h,after,floorCell).is(Blocks.STONE_BRICKS),"dry lowest point is not over basin floor");
        }
        return new Geometry(List.copyOf(corners),lowest,Integer.bitCount(quadrants),freeboard,prop);
    }
    private static int floor(double x){
        if(!Double.isFinite(x)||x<Integer.MIN_VALUE+4.0||x>Integer.MAX_VALUE-4.0)
            throw new IllegalStateException("coordinate outside integer scan limit");
        return (int)Math.floor(x);
    }
    private static BlockState checked(GameTestHelper h,Map<BlockPos,BlockState> after,BlockPos p){
        BlockState expected=after.get(p);
        h.assertTrue(expected!=null&&h.getLevel().getBlockState(p).equals(expected),"transformed point outside exact static guard");
        return expected;
    }
    private static boolean submerged(GameTestHelper h,Map<BlockPos,BlockState> after,Vec3 p){
        BlockPos cell=BlockPos.containing(p.x,p.y,p.z);
        BlockState expected=checked(h,after,cell);
        if(!expected.is(Blocks.WATER))return false;
        var fluid=h.getLevel().getFluidState(cell);
        double height=fluid.getHeight(h.getLevel(),cell);
        return fluid.isSource()&&Double.isFinite(height)&&height>0&&height<=1
                &&p.y<=cell.getY()+height-0.02;
    }
    private static boolean freeboard(GameTestHelper h,BlockPos origin,Map<BlockPos,BlockState> after,Vec3 p){
        BlockPos air=BlockPos.containing(p.x,p.y,p.z);
        if(!checked(h,after,air).isAir()||!h.getLevel().getFluidState(air).isEmpty())return false;
        BlockPos surface=new BlockPos(air.getX(),origin.getY(),air.getZ());
        if(!checked(h,after,surface).is(Blocks.WATER))return false;
        var fluid=h.getLevel().getFluidState(surface);
        double height=fluid.getHeight(h.getLevel(),surface);
        return fluid.isSource()&&Double.isFinite(height)&&height>0&&height<=1
                &&p.y>=surface.getY()+height+0.05;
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
    private static void checkRig(GameTestHelper h,ContainerAccess container,Object rig,UUID id,BlockPos anchor,BlockPos center,Map<BlockPos,BlockState> hull){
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
    // Exact server overload and erased descriptors; avoid reflection enumeration of client-only overloads.
    private record ContainerAccess(Object receiver,MethodHandle loaded,MethodHandle occupancy) {}
    private static ContainerAccess exactFreshContainer(GameTestHelper h,ServerLevel level) {
        String step="CONTAINER_CLASS_LOAD";
        try {
            Class<?> base=Class.forName(S+"api.sublevel.SubLevelContainer");
            Class<?> server=Class.forName(S+"api.sublevel.ServerSubLevelContainer");
            System.out.println("TLC_NAVAL294_CLEARANCE_STAGE CONTAINER_CLASS_LOAD_OK");
            step="CONTAINER_HANDLE_RESOLVE";
            MethodHandles.Lookup lookup=MethodHandles.publicLookup();
            MethodHandle get=lookup.findStatic(base,"getContainer",MethodType.methodType(server,ServerLevel.class));
            MethodHandle loads=lookup.findVirtual(base,"getAllSubLevels",MethodType.methodType(List.class));
            MethodHandle occupancy=lookup.findVirtual(base,"getOccupancy",MethodType.methodType(BitSet.class));
            MethodHandle getLevel=lookup.findVirtual(server,"getLevel",MethodType.methodType(ServerLevel.class));
            System.out.println("TLC_NAVAL294_CLEARANCE_STAGE CONTAINER_HANDLE_RESOLVE_OK");
            step="CONTAINER_INVOKE";
            Object receiver=get.invoke(level);
            System.out.println("TLC_NAVAL294_CLEARANCE_STAGE CONTAINER_INVOKE_OK");
            step="NULL_CONTAINER";
            h.assertTrue(receiver!=null,"no Sable container");
            step="CONTAINER_IDENTITY";
            h.assertTrue(server.isInstance(receiver)&&getLevel.invoke(receiver)==level,
                    "container must belong to this server dimension");
            ContainerAccess result=new ContainerAccess(receiver,loads,occupancy);
            System.out.println("TLC_NAVAL294_CLEARANCE_STAGE CONTAINER_LOOKUP_OK");
            step="CONTAINER_LOADS";
            int live=loaded(result).size();
            step="CONTAINER_OCCUPANCY";
            int used=occupied(result);
            System.out.printf(java.util.Locale.ROOT,"TLC_NAVAL294_CLEARANCE_STAGE CONTAINER_COUNTS loaded=%d occupied=%d%n",
                    Math.min(live,999),Math.min(used,999));
            step="FRESHNESS";
            h.assertTrue(live==0&&used==0,"fresh dedicated empty Sable dimension required");
            return result;
        }catch(Throwable failure){
            if(failure instanceof VirtualMachineError fatal)throw fatal;
            if(failure instanceof ThreadDeath fatal)throw fatal;
            String category=containerCause(failure);
            System.out.printf(java.util.Locale.ROOT,"TLC_NAVAL294_CLEARANCE_SETUP_REFUSED step=%s cause=%s%n",step,category);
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
