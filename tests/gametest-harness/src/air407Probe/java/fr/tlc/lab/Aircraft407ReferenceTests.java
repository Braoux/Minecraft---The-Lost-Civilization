package fr.tlc.lab;

import java.lang.invoke.MethodHandle;
import java.lang.invoke.MethodHandles;
import java.lang.invoke.MethodType;
import java.util.ArrayList;
import java.util.BitSet;
import java.util.List;
import java.util.Locale;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LeverBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.Property;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;

/** Candidate, no player: actual stock game block controls and pose, never an operational flight qualification. */
@GameTestHolder("tlc_gametest")
@PrefixGameTestTemplate(false)
public final class Aircraft407ReferenceTests {
    private static final String SABLE="dev.ryanhcode.sable.";
    private record Cell(int x,int y,int z,String state) {}
    private static final Cell[] CELLS={
        new Cell(-3, 0, -1, "minecraft:spruce_planks"),
        new Cell(-3, 0, 0, "minecraft:spruce_planks"),
        new Cell(-3, 0, 1, "minecraft:spruce_planks"),
        new Cell(-3, 1, -1, "aeronautics:wooden_propeller[facing=north,reversed=true]"),
        new Cell(-3, 1, 0, "create:clutch[axis=z,powered=true]"),
        new Cell(-3, 1, 1, "create:creative_motor[facing=north]"),
        new Cell(-2, 0, -1, "minecraft:spruce_planks"),
        new Cell(-2, 0, 0, "minecraft:spruce_planks"),
        new Cell(-2, 0, 1, "minecraft:spruce_planks"),
        new Cell(-2, 1, 0, "minecraft:lever[face=floor,facing=north,powered=true]"),
        new Cell(-1, 0, -1, "minecraft:spruce_planks"),
        new Cell(-1, 0, 0, "minecraft:spruce_planks"),
        new Cell(-1, 0, 1, "minecraft:spruce_planks"),
        new Cell(-1, 1, 0, "create:creative_motor[facing=up]"),
        new Cell(-1, 2, -1, "aeronautics:levitite"),
        new Cell(-1, 2, 0, "create:clutch[axis=y,powered=true]"),
        new Cell(-1, 2, 1, "aeronautics:levitite"),
        new Cell(-1, 3, 0, "aeronautics:smart_propeller[axis=z,ceiling=false,reversed=true]"),
        new Cell(0, 0, -2, "minecraft:spruce_planks"),
        new Cell(0, 0, -1, "minecraft:spruce_planks"),
        new Cell(0, 0, 0, "minecraft:spruce_planks"),
        new Cell(0, 0, 1, "minecraft:spruce_planks"),
        new Cell(0, 0, 2, "minecraft:spruce_planks"),
        new Cell(0, 1, 0, "minecraft:spruce_planks"),
        new Cell(0, 1, 1, "create:white_seat"),
        new Cell(0, 2, 0, "minecraft:lever[face=floor,facing=north,powered=true]"),
        new Cell(1, 0, -1, "minecraft:spruce_planks"),
        new Cell(1, 0, 0, "minecraft:spruce_planks"),
        new Cell(1, 0, 1, "minecraft:spruce_planks"),
        new Cell(1, 1, 0, "create:creative_motor[facing=up]"),
        new Cell(1, 2, -1, "aeronautics:levitite"),
        new Cell(1, 2, 0, "create:clutch[axis=y,powered=true]"),
        new Cell(1, 2, 1, "aeronautics:levitite"),
        new Cell(1, 3, 0, "aeronautics:smart_propeller[axis=z,ceiling=false,reversed=true]"),
        new Cell(2, 0, -1, "minecraft:spruce_planks"),
        new Cell(2, 0, 0, "minecraft:spruce_planks"),
        new Cell(2, 0, 1, "minecraft:spruce_planks"),
        new Cell(2, 1, 0, "minecraft:lever[face=floor,facing=north,powered=true]"),
        new Cell(3, 0, -1, "minecraft:spruce_planks"),
        new Cell(3, 0, 0, "minecraft:spruce_planks"),
        new Cell(3, 0, 1, "minecraft:spruce_planks"),
        new Cell(3, 1, -1, "aeronautics:wooden_propeller[facing=north,reversed=true]"),
        new Cell(3, 1, 0, "create:clutch[axis=z,powered=true]"),
        new Cell(3, 1, 1, "create:creative_motor[facing=north]")
    };
    private static final BlockPos LIFT=new BlockPos(0,2,0), LEFT=new BlockPos(-2,1,0), RIGHT=new BlockPos(2,1,0);
    private static final BlockPos[] LIFT_PROPS={new BlockPos(-1,3,0),new BlockPos(1,3,0)};
    private static final BlockPos[] HORIZ_PROPS={new BlockPos(-3,1,-1),new BlockPos(3,1,-1)};
    private static final int LAB_LIFT_RPM=32, LAB_HORIZONTAL_RPM=16;
    private static final BlockPos[] MOTORS={new BlockPos(-1,1,0),new BlockPos(1,1,0),new BlockPos(-3,1,1),new BlockPos(3,1,1)};
    private record Rig(Object body, UUID id, BlockPos anchor, BlockPos center, Object container, MethodHandle loaded, MethodHandle occupied) {}
    private record Sample(Vec3 pos, Vec3 forward, double yaw) {}
    private static Object call(Object o,String name) {
        try { return o.getClass().getMethod(name).invoke(o); }
        catch (ReflectiveOperationException e) { throw new IllegalStateException("Pinned method refused: "+name,e); }
    }
    private static double number(Object o,String name) {return ((Number)call(o,name)).doubleValue();}
    private static Object invoke(MethodHandle h,Object receiver) {
        try{return h.invoke(receiver);}catch(Throwable x){
            if(x instanceof VirtualMachineError v)throw v;if(x instanceof ThreadDeath d)throw d;
            throw new IllegalStateException("Pinned handle refused",x);
        }
    }
    private static final class FlightGate extends RuntimeException {
        final String gate;
        FlightGate(String gate,RuntimeException cause){super(cause);this.gate=gate;}
    }
    private static void must(GameTestHelper h,boolean b,String message){
        try{h.assertTrue(b,message);}catch(RuntimeException f){
            String gate=switch(message){
            case "no real or fake players", "no players permitted" -> "PLAYERS";
            case "fresh exact server container required", "original body must remain alone" -> "CONTAINER";
            case "near-origin dedicated fixture required" -> "ORIGIN";
            case "entire air lane must be near origin" -> "ORIGIN_LANE";
            case "rotation NONE only" -> "ROTATION";
            case "lane floor differs" -> "SETUP_FLOOR";
            case "lane not clear" -> "SETUP_CLEAR";
            case "source fixture exact state changed" -> "SOURCE_STATE";
            case "exact assembly required" -> "ASSEMBLY";
            case "identity/plot failure", "body identity changed" -> "IDENTITY";
            case "source remained after assembly" -> "SOURCE_AIR";
            case "exact mapped block entity required" -> "MAPPED_BE";
            case "mapped lever lost" -> "MAPPED_LEVER";
            case "real lever required" -> "LEVER";
            case "real lever change not observed" -> "LEVER_CHANGE";
            case "plot/world convention refused" -> "CONVENTION";
            case "corner count differs" -> "CONVENTION_COUNT";
            case "mapped exact static block state changed" -> "MAPPED_STATE";
            case "scale differs" -> "SCALE";
            case "fixture roll exceeded diagnostic bound" -> "ROLL";
            case "full transformed hull crossed guarded lane" -> "HULL_LANE";
            case "guarded floor witness changed" -> "FLOOR";
            case "external hull-corner clearance lost" -> "HULL_CLEAR";
            case "full hull corner sample incomplete" -> "HULL_COUNT";
            case "nonfinite pose" -> "POSE_VALUE";
            case "finite lab lane exceeded" -> "CENTER_LANE";
            case "fixture tipped beyond diagnostic bound" -> "PITCH";
            case "lift-only stable dwell refused" -> "PRE_FORWARD_PITCH";
            case "native COM or force-line balance refused" -> "MASS_BALANCE";
            case "native mass values refused" -> "BALANCE_MASS";
            case "native local thrust unit refused" -> "BALANCE_LOCAL_UNIT";
            case "native world thrust direction refused" -> "BALANCE_WORLD_DIRECTION";
            case "native force-weighted world line refused" -> "BALANCE_WORLD_OFFSET";
            case "native elevated levitite readback refused" -> "LEVITITE_BALANCE";
            case "unexpected external entity" -> "ENTITY";
            case "native control state differs from requested channel" -> "CONTROL";
            case "actual clutch state differs from control" -> "CLUTCH";
            case "nonfinite horizontal witness" -> "HORIZONTAL_VALUE";
            case "requested horizontal channel not driven" -> "HORIZONTAL_DRIVE";
            case "stopped horizontal channel not isolated" -> "HORIZONTAL_STOP";
            case "stock creative motor speed differs", "configured lab motor speed differs" -> "MOTOR";
            case "fresh motor knob differs", "native motor setting refused", "native motor field differs" -> "MOTOR_SETTING";
            case "lift before setting not mechanically isolated" -> "MOTOR_ISOLATION";
            case "native propeller direction differs" -> "PROP_DIRECTION";
            case "native scaled thrust or airflow witness refused" -> "SCALED_THRUST";
            case "early lift overshoot", "lift pulse ceiling exceeded" -> "LIFT_OVERSHOOT";
            case "nonfinite actual prop" -> "PROP_VALUE";
            case "driven prop negative raw thrust not observed" -> "PROP_DRIVE";
            case "stopped channel not isolated" -> "PROP_STOP";
            case "native kinetic clutch isolation refused" -> "COAST_RPM";
            case "idle body or yaw drift" -> "IDLE_DRIFT";
            case "actual takeoff not observed" -> "TAKEOFF";
            case "airborne movement not maintained" -> "HEIGHT";
            case "forward motion not observed" -> "FORWARD";
            case "positive forward phase not observed" -> "FORWARD_DIRECTION";
            case "differential heading change not observed" -> "FIRST_TURN";
            case "opposite heading change not observed" -> "REVERSE_TURN";
            case "stopped body did not settle" -> "STOP_SETTLE";
            case "low stationary center not observed" -> "LOW_CENTER";
                default -> "OTHER_GUARD";
            };
            throw new FlightGate(gate,f);
        }
    }
    private static <T extends Comparable<T>> BlockState property(BlockState s,Property<T> p,String v){
        return s.setValue(p,p.getValue(v).orElseThrow());
    }
    private static BlockState expected(String name){
        int i=name.indexOf('[');String id=i<0?name:name.substring(0,i);
        ResourceLocation key=ResourceLocation.parse(id);Block b=BuiltInRegistries.BLOCK.get(key);
        if(!BuiltInRegistries.BLOCK.getKey(b).equals(key))throw new IllegalStateException("missing exact registry ID");
        BlockState s=b.defaultBlockState();
        if(i>=0){
            String[] args=name.substring(i+1,name.length()-1).split(",");
            for(String a:args){String[] p=a.split("=");Property<?> prop=b.getStateDefinition().getProperty(p[0]);if(prop==null)throw new IllegalStateException("missing property");s=property(s,prop,p[1]);}
        }
        return s;
    }
    private static boolean stateMatches(Cell c,BlockState actual,boolean allowPowerChange){
        BlockState wanted=expected(c.state);
        if(!actual.is(wanted.getBlock()))return false;
        boolean mutable=allowPowerChange&&(wanted.getBlock() instanceof LeverBlock||c.state.startsWith("create:clutch["));
        for(Property<?> p:wanted.getProperties()){
            if(mutable&&p==BlockStateProperties.POWERED)continue;
            if(!actual.hasProperty(p)||!actual.getValue(p).equals(wanted.getValue(p)))return false;
        }
        return true;
    }
    // One planned native block setting, before assembly; same 44 blocks and
    // stock horizontal motors. No direct field writes, NBT, force or player input.
    private static Object motorKnob(GameTestHelper h,BlockEntity motor)throws Throwable{
        Class<?> type=Class.forName("com.simibubi.create.content.kinetics.motor.CreativeMotorBlockEntity"),
                 scroll=Class.forName("com.simibubi.create.foundation.blockEntity.behaviour.scrollValue.ScrollValueBehaviour");
        must(h,motor!=null&&motor.getClass()==type,"native motor field differs");
        var field=type.getField("generatedSpeed");must(h,field.getType()==scroll,"native motor field differs");
        Object knob=field.get(motor);must(h,scroll.isInstance(knob),"native motor field differs");
        return knob;
    }
    private static int knobValue(Object knob)throws Throwable{
        Class<?> scroll=Class.forName("com.simibubi.create.foundation.blockEntity.behaviour.scrollValue.ScrollValueBehaviour");
        return (int)MethodHandles.publicLookup().findVirtual(scroll,"getValue",MethodType.methodType(int.class)).invoke(knob);
    }
    private static void configureLift(GameTestHelper h,ServerLevel level,BlockPos origin)throws Throwable{
        BlockPos[] controls={LIFT,LEFT,RIGHT,new BlockPos(-1,2,0),new BlockPos(1,2,0),new BlockPos(-3,1,0),new BlockPos(3,1,0)};
        for(BlockPos cp:controls){
            BlockState b=level.getBlockState(origin.offset(cp));
            must(h,b.hasProperty(BlockStateProperties.POWERED)&&b.getValue(BlockStateProperties.POWERED),"lift before setting not mechanically isolated");
        }
        for(int i=0;i<4;i++){
            BlockEntity p=level.getBlockEntity(origin.offset(i<2?LIFT_PROPS[i]:HORIZ_PROPS[i-2]));
            String exact="dev.eriksonn.aeronautics.content.blocks.propeller.small."+(i<2?"smart_propeller.SmartPropellerBlockEntity":"wooden.WoodenPropellerBlockEntity");
            must(h,p!=null&&p.getClass().getName().equals(exact)&&Math.abs(abiNumber(p,"getSpeed",float.class))<.1&&Math.abs(abiNumber(p,"getThrust",double.class))<.05,"lift before setting not mechanically isolated");
        }
        BlockEntity[] motors=new BlockEntity[4];Object[] knobs=new Object[4];
        for(int i=0;i<4;i++){
            motors[i]=level.getBlockEntity(origin.offset(MOTORS[i]));knobs[i]=motorKnob(h,motors[i]);
            must(h,knobValue(knobs[i])==16&&Math.abs(Math.abs(abiNumber(motors[i],"getGeneratedSpeed",float.class))-16)<.1,
                 "fresh motor knob differs");
        }
        Class<?> scroll=Class.forName("com.simibubi.create.foundation.blockEntity.behaviour.scrollValue.ScrollValueBehaviour");
        MethodHandle set=MethodHandles.publicLookup().findVirtual(scroll,"setValue",MethodType.methodType(void.class,int.class));
        // Real Create value-setting calls the mod's callback and synchronizes its state.
        for(int i=0;i<2;i++)set.invoke(knobs[i],LAB_LIFT_RPM);
        for(int i=0;i<4;i++){
            int rpm=i<2?LAB_LIFT_RPM:LAB_HORIZONTAL_RPM;
            must(h,knobValue(knobs[i])==rpm&&Math.abs(Math.abs(abiNumber(motors[i],"getGeneratedSpeed",float.class))-rpm)<.1,
                 "native motor setting refused");
        }
        for(BlockPos cp:controls)must(h,level.getBlockState(origin.offset(cp)).getValue(BlockStateProperties.POWERED),"lift before setting not mechanically isolated");
        for(int i=0;i<4;i++){
            BlockEntity p=level.getBlockEntity(origin.offset(i<2?LIFT_PROPS[i]:HORIZ_PROPS[i-2]));
            must(h,p!=null&&Math.abs(abiNumber(p,"getSpeed",float.class))<.1&&Math.abs(abiNumber(p,"getThrust",double.class))<.05,"lift before setting not mechanically isolated");
        }
        System.out.println("TLC_AIR407_LIFT_SETTING_32");
    }
    private static Rig assemble(GameTestHelper h) throws Throwable {
        ServerLevel level=h.getLevel();must(h,level.players().isEmpty(),"no real or fake players");
        Class<?> base=Class.forName(SABLE+"api.sublevel.SubLevelContainer");
        Class<?> server=Class.forName(SABLE+"api.sublevel.ServerSubLevelContainer");
        MethodHandles.Lookup lookup=MethodHandles.publicLookup();
        MethodHandle get=lookup.findStatic(base,"getContainer",MethodType.methodType(server,ServerLevel.class));
        MethodHandle loads=lookup.findVirtual(base,"getAllSubLevels",MethodType.methodType(List.class));
        MethodHandle occ=lookup.findVirtual(base,"getOccupancy",MethodType.methodType(BitSet.class));
        MethodHandle lev=lookup.findVirtual(server,"getLevel",MethodType.methodType(ServerLevel.class));
        Object container=get.invoke(level);
        must(h,container!=null&&lev.invoke(container)==level&&((List<?>)invoke(loads,container)).isEmpty()
            &&((BitSet)invoke(occ,container)).cardinality()==0,"fresh exact server container required");
        // Physics uses float coordinates: never run the far-origin GameTestServer path.
        BlockPos pad=PadTests.templateOrigin(h);
        must(h,Boolean.getBoolean("tlc.qa.air407.nearOrigin")
           &&!Boolean.getBoolean("neoforge.gameTestServer")
           &&Boolean.getBoolean("neoforge.enableGameTest")
           &&level.getServer() instanceof net.minecraft.server.dedicated.DedicatedServer
           &&level.dimension().equals(net.minecraft.world.level.Level.OVERWORLD)
           &&Math.abs((long)pad.getX())<=80&&Math.abs((long)pad.getZ())<=80,
           "near-origin dedicated fixture required");
        BlockPos first=pad.offset(17,1,17), anchor=h.absolutePos(first);
        must(h,Math.abs((long)anchor.getX())+16<=128&&Math.abs((long)anchor.getZ())+16<=128,
           "entire air lane must be near origin");
        System.out.println("TLC_AIR407_NEAR_ORIGIN");
        must(h,h.absolutePos(first.east()).equals(anchor.east())&&h.absolutePos(first.south()).equals(anchor.south()),"rotation NONE only");
        // Entire finite lane must be dry clear air over the known stone pad before building.
        for(int x=-15;x<=15;x++)for(int z=-15;z<=15;z++){
            must(h,level.getBlockState(anchor.offset(x,-1,z)).is(Blocks.STONE),"lane floor differs");
            for(int y=0;y<16;y++)must(h,level.getBlockState(anchor.offset(x,y,z)).isAir(),"lane not clear");
        }
        List<BlockPos> blocks=new ArrayList<>();
        for(Cell cell:CELLS){
            BlockPos rel=first.offset(cell.x,cell.y,cell.z);h.assertBlockPresent(Blocks.AIR,rel);
            if(cell.y==0)h.assertBlockPresent(Blocks.STONE,rel.below());
            h.setBlock(rel,expected(cell.state));blocks.add(h.absolutePos(rel));
        }
        for(Cell cell:CELLS)must(h,stateMatches(cell,level.getBlockState(anchor.offset(cell.x,cell.y,cell.z)),false),"source fixture exact state changed");
        configureLift(h,level,anchor);
        Class<?> bci=Class.forName(SABLE+"companion.math.BoundingBox3ic");
        Object area=Class.forName(SABLE+"companion.math.BoundingBox3i")
            .getConstructor(int.class,int.class,int.class,int.class,int.class,int.class)
            .newInstance(anchor.getX()-3,anchor.getY(),anchor.getZ()-2,anchor.getX()+3,anchor.getY()+3,anchor.getZ()+2);
        Object body=Class.forName(SABLE+"api.SubLevelAssemblyHelper").getMethod("assembleBlocks",ServerLevel.class,BlockPos.class,Iterable.class,bci)
            .invoke(null,level,anchor,blocks,area);
        must(h,body!=null&&body.getClass().getName().equals(SABLE+"sublevel.ServerSubLevel"),"exact assembly required");
        UUID id=(UUID)call(body,"getUniqueId");BlockPos center=(BlockPos)call(call(body,"getPlot"),"getCenterBlock");
        must(h,id!=null&&!center.equals(anchor)&&call(body,"getLevel")==level,"identity/plot failure");
        for(BlockPos b:blocks)must(h,level.getBlockState(b).isAir(),"source remained after assembly");
        Rig rig=new Rig(body,id,anchor,center,container,loads,occ);
        verifyConvention(h,rig);
        return rig;
    }
    private static Object blockEntity(GameTestHelper h,Rig r,BlockPos p,String exact){
        BlockEntity b=h.getLevel().getBlockEntity(r.center.offset(p));
        must(h,b!=null&&b.getClass().getName().equals(exact),"exact mapped block entity required");
        return b;
    }
    private static boolean lever(GameTestHelper h,Rig r,BlockPos p){
        BlockState s=h.getLevel().getBlockState(r.center.offset(p));
        must(h,s.getBlock() instanceof LeverBlock,"mapped lever lost");
        return s.getValue(BlockStateProperties.POWERED);
    }
    private static void setStopped(GameTestHelper h,Rig r,BlockPos p,boolean stopped){
        ServerLevel level=h.getLevel();BlockPos world=r.center.offset(p);BlockState s=level.getBlockState(world);
        must(h,s.getBlock() instanceof LeverBlock,"real lever required");
        if(s.getValue(BlockStateProperties.POWERED)!=stopped)
            ((LeverBlock)s.getBlock()).pull(s,level,world,null); // Public native game interaction, no synthetic player.
        must(h,lever(h,r,p)==stopped,"real lever change not observed");
    }
    private static Vec3 vector(Object o){return new Vec3(number(o,"x"),number(o,"y"),number(o,"z"));}
    private static void verifyConvention(GameTestHelper h,Rig r)throws Throwable{
        Object pose=call(r.body,"logicalPose");Class<?> iface=Class.forName(SABLE+"companion.math.Pose3dc");MethodHandles.Lookup lookup=MethodHandles.publicLookup();
        MethodHandle f=lookup.findVirtual(iface,"transformPosition",MethodType.methodType(Vec3.class,Vec3.class));
        MethodHandle inv=lookup.findVirtual(iface,"transformPositionInverse",MethodType.methodType(Vec3.class,Vec3.class));
        int checked=0;for(Cell c:CELLS){
            BlockPos local=r.center.offset(c.x,c.y,c.z), source=r.anchor.offset(c.x,c.y,c.z);
            for(int x=0;x<=1;x++)for(int y=0;y<=1;y++)for(int z=0;z<=1;z++){
                Vec3 l=new Vec3(local.getX()+x,local.getY()+y,local.getZ()+z), w=(Vec3)f.invoke(pose,l);
                Vec3 expected=new Vec3(source.getX()+x,source.getY()+y,source.getZ()+z);
                must(h,w.distanceTo(expected)<=0.005&&((Vec3)inv.invoke(pose,w)).distanceTo(l)<=0.005,"plot/world convention refused");checked++;
            }
        }
        must(h,checked==352,"corner count differs");System.out.println("TLC_AIR407_CONVENTION_352");
    }
    private static Sample sample(GameTestHelper h,Rig r){
        ServerLevel l=h.getLevel();
        must(h,l.players().isEmpty()&&l.getServer().getPlayerList().getPlayers().isEmpty(),"no players permitted");
        must(h,((List<?>)invoke(r.loaded,r.container)).size()==1&&((List<?>)invoke(r.loaded,r.container)).get(0)==r.body&&((BitSet)invoke(r.occupied,r.container)).cardinality()==1,
            "original body must remain alone");
        must(h,r.id.equals(call(r.body,"getUniqueId"))&&!(boolean)call(r.body,"isRemoved")&&r.center.equals(call(call(r.body,"getPlot"),"getCenterBlock")),"body identity changed");
        for(Cell c:CELLS)must(h,stateMatches(c,l.getBlockState(r.center.offset(c.x,c.y,c.z)),true),"mapped exact static block state changed");
        Object pose=call(r.body,"logicalPose");Vec3 pos=vector(call(pose,"position"));
        Vec3 scale=vector(call(pose,"scale"));must(h,Math.abs(scale.x-1)<0.001&&Math.abs(scale.y-1)<0.001&&Math.abs(scale.z-1)<0.001,"scale differs");
        Vec3 forward;
        try{
            Class<?> iface=Class.forName(SABLE+"companion.math.Pose3dc");
            MethodHandle t=MethodHandles.publicLookup().findVirtual(iface,"transformPosition",MethodType.methodType(Vec3.class,Vec3.class));
            Vec3 zero=(Vec3)t.invoke(pose,Vec3.ZERO);
            forward=((Vec3)t.invoke(pose,new Vec3(0,0,-1))).subtract(zero).normalize();
            Vec3 up=((Vec3)t.invoke(pose,new Vec3(0,1,0))).subtract(zero).normalize();
            must(h,Double.isFinite(up.y)&&up.y>0.6,"fixture roll exceeded diagnostic bound");
            // Actual full unit-block hull, not just its center. One-block horizontal/top
            // margin inside the prechecked stone/air lane. Floor is not a contact claim.
            int corners=0;
            for(Cell c:CELLS){
                BlockPos b=r.center.offset(c.x,c.y,c.z);
                for(int x=0;x<=1;x++)for(int y=0;y<=1;y++)for(int z=0;z<=1;z++){
                    Vec3 w=(Vec3)t.invoke(pose,new Vec3(b.getX()+x,b.getY()+y,b.getZ()+z));
                    double wx=w.x-r.anchor.getX(),wy=w.y-r.anchor.getY(),wz=w.z-r.anchor.getZ();
                    must(h,Double.isFinite(wx)&&Double.isFinite(wy)&&Double.isFinite(wz)
                      &&wx>=-14&&wx<=15&&wz>=-14&&wz<=15&&wy>=-0.05&&wy<=15,
                      "full transformed hull crossed guarded lane");
                    int bx=(int)Math.floor(w.x),bz=(int)Math.floor(w.z);
                    must(h,l.getBlockState(new BlockPos(bx,r.anchor.getY()-1,bz)).is(Blocks.STONE),
                      "guarded floor witness changed");
                    // At the permitted 0.05 penetration tolerance, check the clear
                    // voxel immediately above the floor, not the solid floor itself.
                    int by=Math.max(r.anchor.getY(),(int)Math.floor(w.y));
                    must(h,l.getBlockState(new BlockPos(bx,by,bz)).isAir(),"external hull-corner clearance lost");
                    corners++;
                }
            }
            must(h,corners==352,"full hull corner sample incomplete");
        }catch(Throwable failure){
            if(failure instanceof VirtualMachineError v)throw v;if(failure instanceof ThreadDeath d)throw d;
            if(failure instanceof RuntimeException rtf)throw rtf;
            throw new IllegalStateException("exact native pose transform refused",failure);
        }
        must(h,Double.isFinite(pos.x)&&Double.isFinite(pos.y)&&Double.isFinite(pos.z)&&Double.isFinite(forward.x)&&Double.isFinite(forward.y)&&Double.isFinite(forward.z),"nonfinite pose");
        must(h,Math.abs(pos.x-r.anchor.getX())<12&&Math.abs(pos.z-r.anchor.getZ())<12&&pos.y-r.anchor.getY()<12&&pos.y-r.anchor.getY()>-2,"finite lab lane exceeded");
        must(h,Math.abs(forward.y)<0.6,"fixture tipped beyond diagnostic bound");
        var lane=new AABB(r.anchor.getX()-15,r.anchor.getY()-2,r.anchor.getZ()-15,r.anchor.getX()+16,r.anchor.getY()+16,r.anchor.getZ()+16);
        must(h,l.getEntitiesOfClass(Entity.class,lane).isEmpty(),"unexpected external entity");
        return new Sample(pos,forward,Math.atan2(forward.x,forward.z));
    }
    private static Object prop(GameTestHelper h,Rig r,BlockPos p,boolean lift){
        String name=lift?"smart_propeller.SmartPropellerBlockEntity":"wooden.WoodenPropellerBlockEntity";
        return blockEntity(h,r,p,"dev.eriksonn.aeronautics.content.blocks.propeller.small."+name);
    }
    private static double abiNumber(Object b,String method,Class<?> result){
        try{return ((Number)MethodHandles.publicLookup().findVirtual(b.getClass(),method,MethodType.methodType(result)).invoke(b)).doubleValue();}
        catch(Throwable x){if(x instanceof VirtualMachineError v)throw v;if(x instanceof ThreadDeath d)throw d;throw new IllegalStateException("pinned kinetic ABI refused",x);}
    }
    private static void channelControl(GameTestHelper h,Rig r,BlockPos leverPos,boolean driven,BlockPos... clutches){
        must(h,lever(h,r,leverPos)==!driven,"native control state differs from requested channel");
        for(BlockPos cp:clutches){
            BlockState b=h.getLevel().getBlockState(r.center.offset(cp));
            must(h,b.is(expected("create:clutch[axis=y,powered=true]").getBlock())
                &&b.getValue(BlockStateProperties.POWERED)==!driven,"actual clutch state differs from control");
        }
    }
    private record NativeForce(double rpm,double raw,double scaled,double airflow,double pressure) {}
    private static double propScalar(Object b,String method){
        try{
            Class<?> iface=Class.forName(SABLE+"api.block.propeller.BlockEntityPropeller");
            if(!iface.isInstance(b))throw new IllegalStateException("prop interface refused");
            return (double)MethodHandles.publicLookup().findVirtual(iface,method,MethodType.methodType(double.class)).invoke(b);
        }catch(Throwable x){if(x instanceof VirtualMachineError v)throw v;if(x instanceof ThreadDeath d)throw d;throw new IllegalStateException("native scaled prop ABI refused",x);}
    }
    private static NativeForce force(GameTestHelper h,Rig r,int i,boolean requested){
        Object b=prop(h,r,i<2?LIFT_PROPS[i]:HORIZ_PROPS[i-2],i<2);
        // Sable 2.0.6 getScaledThrust = -getThrust * airflow scaling * air pressure.
        // Confirm module direction and signed native scalar; raw positive is NOT upward.
        must(h,call(b,"getBlockDirection")== (i<2?Direction.UP:Direction.NORTH),"native propeller direction differs");
        double rpm=abiNumber(b,"getSpeed",float.class),raw=abiNumber(b,"getThrust",double.class);
        double scaled=propScalar(b,"getScaledThrust"),flow=propScalar(b,"getAirflowScaling"),pressure=propScalar(b,"getCurrentAirPressure");
        must(h,Double.isFinite(rpm)&&Double.isFinite(raw)&&Double.isFinite(scaled)&&Double.isFinite(flow)&&Double.isFinite(pressure)&&flow>=0&&flow<=1&&pressure>=0,
             "native scaled thrust or airflow witness refused");
        if(requested){
            must(h,Math.abs(rpm)>.1&&raw<-.01,"driven prop negative raw thrust not observed");
            must(h,scaled>.01&&flow>0&&pressure>0,"native scaled thrust or airflow witness refused");
        }else must(h,Math.abs(rpm)<.1&&Math.abs(raw)<.05&&Math.abs(scaled)<.05,"stopped channel not isolated");
        return new NativeForce(rpm,raw,scaled,flow,pressure);
    }
    // Exact pinned Sable point-force origin = atCenterOf(prop.getBlockPos()).
    // MassTracker.build uses native plot voxel positions + custom block COM; no pose mutation.
    private record Balance(double mass,double dx,double dz,double offset,double minUp,double cy,double worldOffset,double maxSide){}
    private static double axis(Object v,String n)throws Throwable{
        Class<?> c=Class.forName("org.joml.Vector3dc");
        return (double)MethodHandles.publicLookup().findVirtual(c,n,MethodType.methodType(double.class)).invoke(v);
    }
    private static Balance nativeBalance(GameTestHelper h,Rig r,boolean active){
        try{
            Class<?> body=Class.forName(SABLE+"sublevel.ServerSubLevel");
            Class<?> massType=Class.forName(SABLE+"api.physics.mass.MassData");
            Class<?> vectorType=Class.forName("org.joml.Vector3dc");
            MethodHandles.Lookup lookup=MethodHandles.publicLookup();
            Object tracker=lookup.findVirtual(body,"getMassTracker",MethodType.methodType(massType)).invoke(r.body);
            double mass=(double)lookup.findVirtual(massType,"getMass",MethodType.methodType(double.class)).invoke(tracker);
            Object c=lookup.findVirtual(massType,"getCenterOfMass",MethodType.methodType(vectorType)).invoke(tracker);
            double cx=axis(c,"x")-r.center.getX(),cy=axis(c,"y")-r.center.getY(),cz=axis(c,"z")-r.center.getZ();
            must(h,Double.isFinite(mass)&&mass>0&&mass<=100000&&Double.isFinite(cx)&&Double.isFinite(cy)&&Double.isFinite(cz)
                &&Math.abs(cx)<=4&&cy>=0&&cy<=4&&Math.abs(cz)<=3,"native mass values refused");
            double x=0,y=0,z=0,total=0,minUp=1,maxSide=0;
            for(int i=0;i<2;i++){
                double w=1;
                if(active){
                    NativeForce f=force(h,r,i,true);w=f.scaled;
                    Vec3 world=worldLiftDirection(h,r,i);
                    double ux=world.x,uy=world.y,uz=world.z;
                    must(h,Math.abs(ux)<=.02&&Math.abs(uz)<=.02&&uy>=.99&&uy<=1.01,"native world thrust direction refused");
                    maxSide=Math.max(maxSide,Math.max(Math.abs(ux),Math.abs(uz)));
                    minUp=Math.min(minUp,uy);
                }
                x+=(LIFT_PROPS[i].getX()+.5)*w;y+=(LIFT_PROPS[i].getY()+.5)*w;z+=(LIFT_PROPS[i].getZ()+.5)*w;total+=w;
            }
            double dx=x/total-cx,dz=z/total-cz,offset=Math.hypot(dx,dz);
            must(h,Double.isFinite(offset),"native COM or force-line balance refused");
            double worldOffset=offset;
            if(active){
                // Force-weighted block-center lever arm, transformed as a
                // displacement into world axes. Vertical projection is the
                // line offset for nearly world-vertical forces, not solver torque.
                Vec3 arm=worldDisplacement(r,new Vec3(dx,y/total-cy,dz));
                worldOffset=Math.hypot(arm.x,arm.z);
                must(h,Double.isFinite(worldOffset),"native force-weighted world line refused");
            }
            return new Balance(mass,dx,dz,offset,minUp,cy,worldOffset,maxSide);
        }catch(Throwable failure){
            if(failure instanceof VirtualMachineError v)throw v;if(failure instanceof ThreadDeath d)throw d;
            if(failure instanceof RuntimeException x)throw x;
            throw new IllegalStateException("Pinned COM ABI refused",failure);
        }
    }
    private static Vec3 angularVelocity(Rig r)throws Throwable{
        Class<?> type=Class.forName(SABLE+"api.physics.handle.RigidBodyHandle"),v=Class.forName("org.joml.Vector3d");
        Object handle=type.getMethod("of",Class.forName(SABLE+"sublevel.ServerSubLevel")).invoke(null,r.body);
        if(handle==null||!Boolean.TRUE.equals(type.getMethod("isValid").invoke(handle)))throw new IllegalStateException("native angular handle refused");
        return vector(type.getMethod("getAngularVelocity",v).invoke(handle,v.getConstructor().newInstance()));
    }
    private static Vec3 worldDisplacement(Rig r,Vec3 local)throws Throwable{
        Class<?> poseType=Class.forName(SABLE+"companion.math.Pose3dc");
        MethodHandle transform=MethodHandles.publicLookup().findVirtual(poseType,"transformPosition",MethodType.methodType(Vec3.class,Vec3.class));
        Object pose=call(r.body,"logicalPose");Vec3 zero=(Vec3)transform.invoke(pose,Vec3.ZERO);
        return ((Vec3)transform.invoke(pose,local)).subtract(zero);
    }
    private static Vec3 worldLiftDirection(GameTestHelper h,Rig r,int i)throws Throwable{
        // Actual native stock hinge unit vector; never command hinge or body.
        Class<?> type=Class.forName("dev.eriksonn.aeronautics.content.blocks.propeller.small.smart_propeller.SmartPropellerBlockEntity");
        var getter=MethodHandles.publicLookup().findGetter(type,"thrustDir",Class.forName("org.joml.Vector3d"));
        Vec3 local=vector(getter.invoke(prop(h,r,LIFT_PROPS[i],true)));
        must(h,Double.isFinite(local.length())&&Math.abs(local.length()-1)<.01,"native local thrust unit refused");
        Vec3 world=worldDisplacement(r,local);
        must(h,Double.isFinite(world.length())&&Math.abs(world.length()-1)<.01,"native world thrust direction refused");
        return world;
    }
    private static double worldLiftUp(GameTestHelper h,Rig r)throws Throwable{
        return Math.min(worldLiftDirection(h,r,0).y,worldLiftDirection(h,r,1).y);
    }
    private static boolean preForwardStable(GameTestHelper h,Rig r,Sample q){
        try{
            horizontalState(h,r,false,false);
            if(lever(h,r,LIFT))return false;
            force(h,r,0,true);force(h,r,1,true);
            Vec3 w=angularVelocity(r);
            double liftUp=worldLiftUp(h,r);
            return Double.isFinite(w.length())&&Math.abs(q.forward.y)<=.10&&w.length()<=.20&&liftUp>=.99;
        }catch(Throwable failure){
            if(failure instanceof VirtualMachineError v)throw v;if(failure instanceof ThreadDeath d)throw d;
            if(failure instanceof RuntimeException x)throw x;
            throw new IllegalStateException("native dwell witness refused",failure);
        }
    }
    private static void verifyElevatedLevitite(GameTestHelper h,Rig r){
        try{
            // Exact Sable FloatingClusterContainer uses native state material and
            // floating scale; center of each registered block is (x+.5,y+.5,z+.5).
            // Recompute the expected cluster centroid from native mapped states;
            // this is not a private controller field/solver force measurement.
            Class<?> helper=Class.forName(SABLE+"physics.config.block_properties.PhysicsBlockPropertyHelper");
            Class<?> material=Class.forName(SABLE+"physics.floating_block.FloatingBlockMaterial");
            var getMaterial=helper.getMethod("getFloatingMaterial",BlockState.class);
            var getScale=helper.getMethod("getFloatingScale",BlockState.class);
            double sum=0,x=0,y=0,z=0;int count=0;Object first=null;
            for(Cell cell:CELLS){
                BlockPos bp=r.center.offset(cell.x,cell.y,cell.z);
                BlockState actual=h.getLevel().getBlockState(bp);Object m=getMaterial.invoke(null,actual);
                if(!cell.state.equals("aeronautics:levitite")){
                    must(h,m==null,"native elevated levitite readback refused");continue;
                }
                must(h,cell.y==2&&Math.abs(cell.x)==1&&Math.abs(cell.z)==1&&m!=null
                    &&h.getLevel().getBlockState(bp.above()).isAir()
                    &&h.getLevel().getBlockState(bp.relative(cell.z>0?Direction.NORTH:Direction.SOUTH)).is(expected("create:clutch[axis=y,powered=true]").getBlock()),
                    "native elevated levitite readback refused");
                if(first==null)first=m;
                must(h,m.equals(first)&&Boolean.TRUE.equals(material.getMethod("preventSelfLift").invoke(m))
                    &&((Number)material.getMethod("liftStrength").invoke(m)).doubleValue()==10.0,
                    "native elevated levitite readback refused");
                double w=((Number)getScale.invoke(null,actual)).doubleValue();
                must(h,Double.isFinite(w)&&w>0,"native elevated levitite readback refused");
                x+=(cell.x+.5)*w;y+=(cell.y+.5)*w;z+=(cell.z+.5)*w;sum+=w;count++;
            }
            Balance b=nativeBalance(h,r,false);
            double cx=(LIFT_PROPS[0].getX()+LIFT_PROPS[1].getX()+1)/2.0-b.dx;
            double cz=(LIFT_PROPS[0].getZ()+LIFT_PROPS[1].getZ()+1)/2.0-b.dz;
            must(h,count==4&&Double.isFinite(sum)&&sum>0&&Double.isFinite(x/sum)&&Double.isFinite(y/sum)&&Double.isFinite(z/sum),
                "native elevated levitite readback refused");
            double gap=y/sum-b.cy,offset=Math.hypot(x/sum-cx,z/sum-cz);
            must(h,gap>=.25&&offset<=.20,"native elevated levitite readback refused");
            System.out.println("TLC_AIR407_LEVITITE_BALANCE cells=4 com_y="+bounded(b.cy)+" centroid_y="+bounded(y/sum)
              +" above_com="+bounded(gap)+" offset="+bounded(offset));
        }catch(Throwable failure){
            if(failure instanceof VirtualMachineError v)throw v;if(failure instanceof ThreadDeath d)throw d;
            if(failure instanceof RuntimeException x)throw x;
            throw new IllegalStateException("Pinned levitite readback ABI refused",failure);
        }
    }
    private static void verifyBalance(GameTestHelper h,Rig r,boolean active){
        Balance b=nativeBalance(h,r,active);
        must(h,b.offset<=(active?.25:.20),"native COM or force-line balance refused");
        must(h,b.worldOffset<=(active?.25:.20),"native force-weighted world line refused");
        System.out.println("TLC_AIR407_BALANCE_"+(active?"ACTIVE":"IDLE")+" mass="+bounded(b.mass)+" dx="+bounded(b.dx)
            +" dz="+bounded(b.dz)+" offset="+bounded(b.offset)+" direction_up="+bounded(b.minUp)+" world_offset="+bounded(b.worldOffset)+" world_side="+bounded(b.maxSide));
    }
    private static void printForce(GameTestHelper h,Rig r,boolean lift){
        int i=lift?0:2;NativeForce a=force(h,r,i,true),b=force(h,r,i+1,true);
        System.out.println("TLC_AIR407_FORCE_"+(lift?"UP":"NORTH")+" rpm="+bounded(a.rpm)+","+bounded(b.rpm)
           +" raw="+bounded(a.raw)+","+bounded(b.raw)+" scaled="+bounded(a.scaled)+","+bounded(b.scaled)
           +" airflow="+bounded(a.airflow)+","+bounded(b.airflow)+" pressure="+bounded(a.pressure)+","+bounded(b.pressure));
    }
    private static void horizontalState(GameTestHelper h,Rig r,boolean left,boolean right){
        channelControl(h,r,LEFT,left,new BlockPos(-3,1,0));
        channelControl(h,r,RIGHT,right,new BlockPos(3,1,0));
        force(h,r,2,left);force(h,r,3,right);
    }
    private static double kineticRpm(GameTestHelper h,Rig r,int i,boolean driven){
        Object b=prop(h,r,i<2?LIFT_PROPS[i]:HORIZ_PROPS[i-2],i<2);
        double rpm=abiNumber(b,"getSpeed",float.class);
        must(h,Double.isFinite(rpm)&&(driven?Math.abs(rpm)>.1:rpm==0.0),"native kinetic clutch isolation refused");
        return rpm;
    }
    private static void horizontalCoastRpm(GameTestHelper h,Rig r,boolean left,boolean right,int tick){
        channelControl(h,r,LEFT,left,new BlockPos(-3,1,0));
        channelControl(h,r,RIGHT,right,new BlockPos(3,1,0));
        double l=kineticRpm(h,r,2,left),rr=kineticRpm(h,r,3,right);
        System.out.println("TLC_AIR407_COAST_RPM tick="+tick+" left="+bounded(l)+" right="+bounded(rr));
    }
    private static void horizontalCoastSettled(GameTestHelper h,Rig r,boolean left,boolean right,int tick){
        horizontalState(h,r,left,right);
        NativeForce f=force(h,r,left?3:2,false);
        System.out.println("TLC_AIR407_COAST_SETTLED tick="+tick+" rpm="+bounded(f.rpm)+" raw="+bounded(f.raw)+" scaled="+bounded(f.scaled));
    }
    private static void allCoastRpm(GameTestHelper h,Rig r,int tick){
        channelControl(h,r,LIFT,false,new BlockPos(-1,2,0),new BlockPos(1,2,0));
        channelControl(h,r,LEFT,false,new BlockPos(-3,1,0));
        channelControl(h,r,RIGHT,false,new BlockPos(3,1,0));
        String[] rpm=new String[4];
        for(int i=0;i<4;i++)rpm[i]=bounded(kineticRpm(h,r,i,false));
        System.out.println("TLC_AIR407_COAST_ALL_RPM tick="+tick+" rpm="+String.join(",",rpm));
    }
    private static void assertDrive(GameTestHelper h,Rig r,boolean lift,boolean left,boolean right){
        channelControl(h,r,LIFT,lift,new BlockPos(-1,2,0),new BlockPos(1,2,0));
        channelControl(h,r,LEFT,left,new BlockPos(-3,1,0));
        channelControl(h,r,RIGHT,right,new BlockPos(3,1,0));
        for(int i=0;i<4;i++){
            BlockEntity b=(BlockEntity)blockEntity(h,r,MOTORS[i],"com.simibubi.create.content.kinetics.motor.CreativeMotorBlockEntity");
            int rpm=i<2?LAB_LIFT_RPM:LAB_HORIZONTAL_RPM;
            must(h,Math.abs(Math.abs(abiNumber(b,"getGeneratedSpeed",float.class))-rpm)<0.1,"configured lab motor speed differs");
            try{must(h,knobValue(motorKnob(h,b))==rpm,"configured lab motor speed differs");}
            catch(Throwable x){if(x instanceof VirtualMachineError v)throw v;if(x instanceof ThreadDeath d)throw d;if(x instanceof RuntimeException rx)throw rx;throw new IllegalStateException("motor value ABI refused",x);}
        }

        for(int i=0;i<4;i++)force(h,r,i,i<2?lift:i==2?left:right);
    }
    private static double dist(Vec3 a,Vec3 b){return Math.hypot(a.x-b.x,a.z-b.z);}
    private static double angle(double a,double b){return Math.atan2(Math.sin(a-b),Math.cos(a-b));}
    // One bounded, read-only failure witness; no raw exception, world coordinate, UUID or user data.
    private static boolean sameDiagnosticBody(Rig r){
        try{return ((List<?>)invoke(r.loaded,r.container)).equals(List.of(r.body))
             &&((BitSet)invoke(r.occupied,r.container)).cardinality()==1
             &&r.id.equals(call(r.body,"getUniqueId"))&&!(boolean)call(r.body,"isRemoved")
             &&r.center.equals(call(call(r.body,"getPlot"),"getCenterBlock"));}
        catch(RuntimeException refused){return false;}
    }
    private static String bounded(double n){
        if(!Double.isFinite(n)||Math.abs(n)>100000)return "NA";
        return String.format(Locale.ROOT,"%.4f",n);
    }
    private static String witness(GameTestHelper h,Rig r,Sample baseline,Sample forwardStart,int tick,RuntimeException f){
        String gate=f instanceof FlightGate g?g.gate:"ABI_OR_OTHER";
        String[] mr={"NA","NA","NA","NA"},pr=mr.clone(),th=mr.clone(),scaled=mr.clone(),airflow=mr.clone(),pressure=mr.clone();
        String lm="NA",cm="NA",dy="NA",dxz="NA",up="NA",minY="NA",maxY="NA",mass="NA",comDx="NA",comDz="NA",comOffset="NA",comY="NA",pitchY="NA",angularX="NA",angularY="NA",angularZ="NA",horizontalMoment="NA",worldLiftUp="NA",worldLiftSide="NA",worldLineOffset="NA",phaseForward="NA";
        if(sameDiagnosticBody(r)){
            try{Balance b=nativeBalance(h,r,false);mass=bounded(b.mass);comDx=bounded(b.dx);comDz=bounded(b.dz);comOffset=bounded(b.offset);comY=bounded(b.cy);}catch(RuntimeException refused){}
            try{
                int leverMask=0,clutchMask=0;
                BlockPos[] levers={LIFT,LEFT,RIGHT},clutches={new BlockPos(-1,2,0),new BlockPos(1,2,0),new BlockPos(-3,1,0),new BlockPos(3,1,0)};
                for(int i=0;i<3;i++)if(lever(h,r,levers[i]))leverMask|=1<<i;
                for(int i=0;i<4;i++){BlockState b=h.getLevel().getBlockState(r.center.offset(clutches[i]));
                    if(b.getValue(BlockStateProperties.POWERED))clutchMask|=1<<i;}
                lm=Integer.toString(leverMask);cm=Integer.toString(clutchMask);
            }catch(RuntimeException ignored){}
            for(int i=0;i<4;i++){
                try{Object b=blockEntity(h,r,MOTORS[i],"com.simibubi.create.content.kinetics.motor.CreativeMotorBlockEntity");
                    mr[i]=bounded(abiNumber(b,"getGeneratedSpeed",float.class));}catch(RuntimeException ignored){}
                try{Object p=prop(h,r,i<2?LIFT_PROPS[i]:HORIZ_PROPS[i-2],i<2);
                    pr[i]=bounded(abiNumber(p,"getSpeed",float.class));th[i]=bounded(abiNumber(p,"getThrust",double.class));scaled[i]=bounded(propScalar(p,"getScaledThrust"));airflow[i]=bounded(propScalar(p,"getAirflowScaling"));pressure[i]=bounded(propScalar(p,"getCurrentAirPressure"));}catch(RuntimeException ignored){}
            }
            try{
                Vec3 a=worldLiftDirection(h,r,0),b=worldLiftDirection(h,r,1);
                worldLiftUp=bounded(Math.min(a.y,b.y));
                worldLiftSide=bounded(Math.max(Math.max(Math.abs(a.x),Math.abs(a.z)),Math.max(Math.abs(b.x),Math.abs(b.z))));
                Balance idle=nativeBalance(h,r,false);
                double wa=propScalar(prop(h,r,LIFT_PROPS[0],true),"getScaledThrust"),wb=propScalar(prop(h,r,LIFT_PROPS[1],true),"getScaledThrust");
                if(Double.isFinite(wa)&&Double.isFinite(wb)&&wa>0&&wb>0){
                    double x=(wa*(LIFT_PROPS[0].getX()+.5)+wb*(LIFT_PROPS[1].getX()+.5))/(wa+wb);
                    double nominal=(LIFT_PROPS[0].getX()+LIFT_PROPS[1].getX()+1)/2.0;
                    Vec3 arm=worldDisplacement(r,new Vec3(x-nominal+idle.dx,3.5-idle.cy,idle.dz));
                    worldLineOffset=bounded(Math.hypot(arm.x,arm.z));
                }
            }catch(Throwable x){if(x instanceof VirtualMachineError v)throw v;if(x instanceof ThreadDeath d)throw d;}
            try{Vec3 w=angularVelocity(r);angularX=bounded(w.x);angularY=bounded(w.y);angularZ=bounded(w.z);}catch(Throwable x){
                if(x instanceof VirtualMachineError v)throw v;if(x instanceof ThreadDeath d)throw d;
            }
            try{
                Object pose=call(r.body,"logicalPose");Vec3 pos=vector(call(pose,"position"));
                if(baseline!=null){dy=bounded(pos.y-baseline.pos.y);dxz=bounded(dist(pos,baseline.pos));}
                if(forwardStart!=null){Vec3 d=pos.subtract(forwardStart.pos);Vec3 nose=forwardStart.forward;
                    phaseForward=bounded(d.x*nose.x+d.z*nose.z);
                }
                Class<?> iface=Class.forName(SABLE+"companion.math.Pose3dc");
                MethodHandle t=MethodHandles.publicLookup().findVirtual(iface,"transformPosition",MethodType.methodType(Vec3.class,Vec3.class));
                Vec3 zero=(Vec3)t.invoke(pose,Vec3.ZERO);
                up=bounded(((Vec3)t.invoke(pose,new Vec3(0,1,0))).subtract(zero).normalize().y);
                pitchY=bounded(((Vec3)t.invoke(pose,new Vec3(0,0,-1))).subtract(zero).normalize().y);
                if(!comY.equals("NA")&&!scaled[2].equals("NA")&&!scaled[3].equals("NA")){
                    Balance b=nativeBalance(h,r,false);
                    // North force Fz=-scaled, signed local X moment = (y-cy)*Fz.
                    horizontalMoment=bounded(-(1.5-b.cy)*(Double.parseDouble(scaled[2])+Double.parseDouble(scaled[3])));
                }
                double lo=Double.POSITIVE_INFINITY,hi=Double.NEGATIVE_INFINITY;
                for(Cell c:CELLS){
                    BlockPos p=r.center.offset(c.x,c.y,c.z);
                    for(int x=0;x<=1;x++)for(int y=0;y<=1;y++)for(int z=0;z<=1;z++){
                        Vec3 w=(Vec3)t.invoke(pose,new Vec3(p.getX()+x,p.getY()+y,p.getZ()+z));
                        double wy=w.y-r.anchor.getY();lo=Math.min(lo,wy);hi=Math.max(hi,wy);
                    }
                }
                minY=bounded(lo);maxY=bounded(hi);
            }catch(Throwable f2){if(f2 instanceof VirtualMachineError v)throw v;if(f2 instanceof ThreadDeath d)throw d;}
        }
        return "TLC_AIR407_FAILURE tick="+tick+" gate="+gate+" lever="+lm+" clutch="+cm+" motor="+String.join(",",mr)
            +" prop="+String.join(",",pr)+" thrust="+String.join(",",th)+" scaled="+String.join(",",scaled)+" airflow="+String.join(",",airflow)+" pressure="+String.join(",",pressure)+" dy="+dy+" dxz="+dxz+" up="+up+" min_y="+minY+" max_y="+maxY+" mass="+mass+" com_dx="+comDx+" com_dz="+comDz+" com_offset="+comOffset+" com_y="+comY+" pitch_y="+pitchY+" angular_x="+angularX+" angular_y="+angularY+" angular_z="+angularZ+" horizontal_moment_x="+horizontalMoment+" world_lift_up="+worldLiftUp+" world_lift_side="+worldLiftSide+" world_line_offset="+worldLineOffset+" phase_forward="+phaseForward;
    }
    @GameTest(template="air407_reference_pad",timeoutTicks=316)
    public static void air407NativeControls(GameTestHelper h){
        final Rig r;
        try{r=assemble(h);}catch(Throwable x){
            if(x instanceof VirtualMachineError v)throw v;if(x instanceof ThreadDeath d)throw d;
            System.out.println("TLC_AIR407_SETUP_REFUSED gate="+(x instanceof FlightGate g?g.gate:"ABI_OR_OTHER"));
            throw new IllegalStateException("candidate assembly refused",x);
        }
        final Sample[] baseline={null}, forwardStart={null}, turnStart={null}, reverseStart={null}, stopStart={null};
        final double[] turn={0};
        final int[] liftPulses={0}, stableDwell={0};
        for(int t=20;t<=296;t+=2){
            final int tick=t;
            h.runAtTickTime(tick,()->{
             try{
                Sample q=sample(h,r);
                if(tick==20){baseline[0]=q;assertDrive(h,r,false,false,false);}
                if(tick<=40){
                    must(h,dist(q.pos,baseline[0].pos)<0.25&&Math.abs(q.pos.y-baseline[0].pos.y)<0.25&&Math.abs(angle(q.yaw,baseline[0].yaw))<0.05,"idle body or yaw drift");
                    if(tick==40){verifyBalance(h,r,false);verifyElevatedLevitite(h,r);setStopped(h,r,LIFT,false);System.out.println("TLC_AIR407_LIFT_REQUESTED");}
                }
                // Before the positive t60 drive witness, overshoot refuses the run
                // and all controls are stopped by the failure cleanup.
                if(tick>40&&tick<=60)must(h,q.pos.y-baseline[0].pos.y<=3,"early lift overshoot");
                if(tick==60){assertDrive(h,r,true,false,false);verifyBalance(h,r,true);printForce(h,r,true);}
                // Six lift-only observations t70..80. Horizontal controls stay
                // stopped; require the LAST three consecutive two-tick samples
                // genuinely stable before engaging either stock horizontal clutch.
                if(tick>=70&&tick<=80){
                    boolean stable=preForwardStable(h,r,q)&&q.pos.y-baseline[0].pos.y>=.5;
                    stableDwell[0]=stable?stableDwell[0]+1:0;
                }
                if(tick==80){
                    must(h,q.pos.y-baseline[0].pos.y>=0.5,"actual takeoff not observed");
                    must(h,stableDwell[0]>=3,"lift-only stable dwell refused");
                    Balance b=nativeBalance(h,r,false);
                    System.out.println("TLC_AIR407_PREFORWARD_DWELL samples="+stableDwell[0]+" com_y="+bounded(b.cy)+" horizontal_arm_y="+bounded(1.5-b.cy));
                    forwardStart[0]=q;setStopped(h,r,LEFT,false);setStopped(h,r,RIGHT,false);
                    System.out.println("TLC_AIR407_TAKEOFF");
                }
                // Bounded lab driver uses only the same actual lift switch; not an autopilot feature.
                // Fixed predeclared 62..216 two-tick native lift switch window.
                // Any excessive rise is a failed guard, not a compensating success.
                if(tick>60&&tick<218){
                    double height=q.pos.y-baseline[0].pos.y;
                    must(h,height<=4,"lift pulse ceiling exceeded");
                    if(height>3&&!lever(h,r,LIFT)){setStopped(h,r,LIFT,true);liftPulses[0]++;}
                    if(height<1&&lever(h,r,LIFT)){setStopped(h,r,LIFT,false);liftPulses[0]++;}
                    if(tick>80)must(h,height>0.25,"airborne movement not maintained");
                }
                if(tick==100){horizontalState(h,r,true,true);printForce(h,r,false);}
                if(tick==110){
                    // Fixed intermediate sign guard. Do not extend an
                    // opposite/no-progress run. No change to physical controls.
                    horizontalState(h,r,true,true);
                    Vec3 d=q.pos.subtract(forwardStart[0].pos);Vec3 nose=forwardStart[0].forward;
                    double progress=d.x*nose.x+d.z*nose.z;
                    must(h,Double.isFinite(progress)&&progress>=.02,"positive forward phase not observed");
                    System.out.println("TLC_AIR407_FORWARD_PROGRESS tick=110 along="+bounded(progress));
                }
                if(tick==130){
                    horizontalState(h,r,true,true);
                    Vec3 d=q.pos.subtract(forwardStart[0].pos);Vec3 nose=forwardStart[0].forward;
                    double progress=d.x*nose.x+d.z*nose.z;
                    must(h,Double.isFinite(progress)&&progress>=0.5,"forward motion not observed");
                    turnStart[0]=q;setStopped(h,r,RIGHT,true);
                    System.out.println("TLC_AIR407_FORWARD tick=130 along="+bounded(progress));
                }
                if(tick==134)horizontalCoastRpm(h,r,true,false,134);
                // Exact native .15 interpolation leaves .85^n residual.
                // Kinetic isolation is proven early; maintain full geometry,
                // pose and height checks throughout the bounded decay window.
                if(tick==172)horizontalCoastSettled(h,r,true,false,172);
                if(tick==174){
                    horizontalState(h,r,true,false);
                    turn[0]=angle(q.yaw,turnStart[0].yaw);
                    must(h,Math.abs(turn[0])>=0.15,"differential heading change not observed");
                    reverseStart[0]=q;setStopped(h,r,LEFT,true);setStopped(h,r,RIGHT,false);
                    System.out.println("TLC_AIR407_FIRST_TURN");
                }
                if(tick==178)horizontalCoastRpm(h,r,false,true,178);
                if(tick==216)horizontalCoastSettled(h,r,false,true,216);
                if(tick==218){
                    horizontalState(h,r,false,true);
                    double yaw=angle(q.yaw,reverseStart[0].yaw);
                    must(h,Math.abs(yaw)>=0.15&&Math.signum(yaw)!=Math.signum(turn[0]),"opposite heading change not observed");
                    setStopped(h,r,LIFT,true);setStopped(h,r,LEFT,true);setStopped(h,r,RIGHT,true);stopStart[0]=q;
                    System.out.println("TLC_AIR407_REVERSE_TURN");
                    System.out.println("TLC_AIR407_LIFT_PULSES count="+liftPulses[0]);
                }
                if(tick==222)allCoastRpm(h,r,222);
                if(tick>=266){
                    assertDrive(h,r,false,false,false);
                    if(tick==266)stopStart[0]=q;
                    else must(h,dist(q.pos,stopStart[0].pos)<0.5&&Math.abs(q.pos.y-stopStart[0].pos.y)<0.25&&Math.abs(angle(q.yaw,stopStart[0].yaw))<0.05,"stopped body did not settle");
                    if(tick==296){
                        must(h,Math.abs(q.pos.y-baseline[0].pos.y)<0.5,"low stationary center not observed");
                        System.out.println("TLC_AIR407_STOP_AND_SETTLE");h.succeed();
                    }
                }
             }catch(RuntimeException failure){
                // Stop exact controls on the disposable body; failure remains failure, never teleport or propel.
                System.out.println(witness(h,r,baseline[0],forwardStart[0],tick,failure));
                if(sameDiagnosticBody(r))for(BlockPos p:new BlockPos[]{LIFT,LEFT,RIGHT}){
                    try{setStopped(h,r,p,true);}catch(RuntimeException cleanup){failure.addSuppressed(cleanup);}
                }
                throw failure;
             }
            });
        }
    }
}
