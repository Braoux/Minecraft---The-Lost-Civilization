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
import net.minecraft.core.component.DataComponentType;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;

@GameTestHolder("tlc_gametest")
@PrefixGameTestTemplate(false)
public final class Ground289ContactDiagnosticTests {
    private static final ResourceLocation MOUNT = ResourceLocation.parse("offroad:wheel_mount");
    private static final ResourceLocation TIRE = ResourceLocation.parse("offroad:tire");
    private static final ResourceLocation ENGINE = ResourceLocation.parse("simulated:white_portable_engine");
    private static final String SABLE = "dev.ryanhcode.sable.";
    private static final String OFFROAD = "dev.ryanhcode.offroad.";
    private static final String WHEEL_CLASS = OFFROAD + "content.blocks.wheel_mount.WheelMountBlockEntity";
    private static final String ENGINE_CLASS =
            "dev.simulated_team.simulated.content.blocks.portable_engine.PortableEngineBlockEntity";
    private static final int[][] WHEELS = {{0, 0}, {2, 0}, {0, 2}, {2, 2}};
    private static final int STABLE_BEGIN = 20, FUEL = 40, POWER = 60, END = 140;
    private static final double MAX_CONTROL_DRIFT = 0.20, MIN_POWERED_TRAVEL = 1.00;
    private static final double MAX_SETTLING_Y = 0.20, MAX_POWER_WINDOW_Y = 0.50;
    private static final double RPM_EPS = 0.10, LANE_RADIUS = 6.0;

    private record Rig(Object body, UUID id, BlockPos anchor, BlockPos center,
                       List<ItemStack> tires, DataComponentType<?> component) {}
    private record ContainerAccess(Object receiver, MethodHandle loaded, MethodHandle occupancy) {}
    private record Drive(double burn, double generated, double driven) {}
    private record Pose(double x, double y, double z) {
        double horizontalFrom(Pose start) { return Math.hypot(x - start.x, z - start.z); }
    }

    @GameTest(template = "ground289_diagnostic_pad", timeoutTicks = 170)
    public static void ground289ContactDiagnosticCompare(GameTestHelper helper)
            throws ReflectiveOperationException {
        helper.assertTrue(helper.getLevel().players().isEmpty(), "no player permitted before fixture placement");
        System.out.println("TLC_GROUND289_STAGE PRECONTAINER");
        ContainerAccess container;
        BlockPos pad;
        String setup = "CONTAINER_CLASS_LOAD";
        try {
            Class<?> base = Class.forName(SABLE + "api.sublevel.SubLevelContainer");
            Class<?> server = Class.forName(SABLE + "api.sublevel.ServerSubLevelContainer");
            System.out.println("TLC_GROUND289_STAGE CONTAINER_CLASS_LOAD_OK");
            setup = "CONTAINER_HANDLE_RESOLVE";
            MethodHandles.Lookup lookup = MethodHandles.publicLookup();
            MethodHandle get = lookup.findStatic(base, "getContainer", MethodType.methodType(server, ServerLevel.class));
            MethodHandle loads = lookup.findVirtual(base, "getAllSubLevels", MethodType.methodType(List.class));
            MethodHandle occupancy = lookup.findVirtual(base, "getOccupancy", MethodType.methodType(BitSet.class));
            MethodHandle level = lookup.findVirtual(server, "getLevel", MethodType.methodType(ServerLevel.class));
            System.out.println("TLC_GROUND289_STAGE CONTAINER_HANDLE_RESOLVE_OK");
            setup = "CONTAINER_INVOKE";
            Object receiver = get.invoke(helper.getLevel());
            System.out.println("TLC_GROUND289_STAGE CONTAINER_INVOKE_OK");
            if (receiver == null) {
                setup = "NULL_CONTAINER";
                helper.assertTrue(false, "traction inconclusive: dimension must be fresh with no occupied Sable plots");
            }
            setup = "CONTAINER_IDENTITY";
            helper.assertTrue(server.isInstance(receiver) && level.invoke(receiver) == helper.getLevel(),
                    "traction inconclusive: container is not the exact server dimension");
            container = new ContainerAccess(receiver, loads, occupancy);
            System.out.println("TLC_GROUND289_STAGE CONTAINER_LOOKUP_OK");
            setup = "CONTAINER_LOADS";
            int live = loaded(container).size();
            setup = "CONTAINER_OCCUPANCY";
            int occupied = occupied(container);
            System.out.printf(Locale.ROOT,"TLC_GROUND289_STAGE CONTAINER_COUNTS loaded=%d occupied=%d%n",
                    Math.min(live,999),Math.min(occupied,999));
            setup = "FRESHNESS";
            helper.assertTrue(container != null && live == 0 && occupied == 0,
                    "traction inconclusive: dimension must be fresh with no occupied Sable plots");
            setup = "ORIGIN_CONTROLLER";
            pad = PadTests.templateOrigin(helper);
            System.out.println("TLC_GROUND289_STAGE ORIGIN_CONTROLLER_OK");
        } catch (Throwable failure) {
            if (failure instanceof VirtualMachineError fatal) throw fatal;
            if (failure instanceof ThreadDeath fatal) throw fatal;
            String category = setupCause(failure);
            System.out.printf(Locale.ROOT,"TLC_GROUND289_SETUP_REFUSED step=%s cause=%s%n",setup,category);
            throw new IllegalStateException("Pinned container setup refused: " + setup + "/" + category);
        }
        System.out.println("TLC_GROUND289_STAGE BUILD_PAIR");
        Rig powered = assemble(helper, pad.offset(10, 1, 10));
        Rig control = assemble(helper, pad.offset(36, 1, 10));
        helper.assertTrue(!powered.id.equals(control.id) && !powered.center.equals(control.center),
                "candidate and control must occupy distinct Sable identities and plots");
        assertPair(helper, container, powered, control);
        System.out.println("TLC_GROUND289_STAGE PAIR_IDENTIFIED");
        verifyGroundConvention(helper,"candidate",powered);
        verifyGroundConvention(helper,"control",control);
        for (int i = 0; i < WHEELS.length; i++) {
            helper.assertTrue(ItemStack.matches(powered.tires.get(i), control.tires.get(i)),
                    "candidate/control original tires differ");
        }

        Pose[] settle = new Pose[2];
        Pose[] start = new Pose[2];
        Pose[] powerStart = new Pose[2];
        int[] poweredSamples = {0};
        for (int scheduled = STABLE_BEGIN; scheduled <= END; scheduled++) {
            final int tick = scheduled;
            helper.runAtTickTime(tick, () -> {
                if (tick == STABLE_BEGIN || tick == FUEL || tick == POWER || tick == END) System.out.printf("TLC_GROUND289_STAGE SAMPLE tick=%d%n", tick);
                helper.assertTrue(helper.getLevel().players().isEmpty(), "player interference is not allowed");
                assertPair(helper, container, powered, control);
                Pose a = sample(helper, powered);
                Pose b = sample(helper, control);
                if (tick == STABLE_BEGIN || tick == FUEL || tick == POWER || tick == END) {
                    groundContactGeometry(helper, tick, "candidate", powered);
                    groundContactGeometry(helper, tick, "control", control);
                }
                helper.assertTrue(a.horizontalFrom(b) > 16.0, "test lanes are no longer disjoint");
                Drive controlDrive = engineState(helper, control, false, tick);
                if (tick <= FUEL) {
                    Drive idleDrive = engineState(helper, powered, false, tick);
                    if (tick == STABLE_BEGIN) {
                        settle[0] = a;
                        settle[1] = b;
                    }
                    helper.assertTrue(a.horizontalFrom(settle[0]) <= MAX_CONTROL_DRIFT
                                    && b.horizontalFrom(settle[1]) <= MAX_CONTROL_DRIFT
                                    && Math.abs(a.y - settle[0].y) <= MAX_SETTLING_Y
                                    && Math.abs(b.y - settle[1].y) <= MAX_SETTLING_Y,
                            "both rigs must settle before fuel is inserted");
                    if (tick == FUEL) {
                        start[0] = a;
                        start[1] = b;
                        log(tick, powered, a, 0.0, idleDrive, true);
                        log(tick, control, b, 0.0, controlDrive, false);
                        fuelCandidate(helper, powered);
                    }
                } else {
                    helper.assertTrue(b.horizontalFrom(start[1]) <= MAX_CONTROL_DRIFT
                                    && Math.abs(b.y - start[1].y) <= MAX_SETTLING_Y,
                            "unfueled control drifted or settled outside its permitted window");
                    helper.assertTrue(Math.abs(a.y - start[0].y) <= MAX_POWER_WINDOW_Y,
                            "inconclusive: candidate vertical motion exceeded baseline bound");
                    if (tick >= POWER) {
                        // Require sustained positive RPM observations for EVERY tick in the claim window.
                        // The earlier transition 40..59 never contributes to acceptance displacement.
                        Drive poweredDrive = engineState(helper, powered, true, tick);
                        if (tick == POWER) { powerStart[0] = a; powerStart[1] = b; }
                        helper.assertTrue(b.horizontalFrom(powerStart[1]) <= MAX_CONTROL_DRIFT
                                        && Math.abs(b.y - powerStart[1].y) <= MAX_SETTLING_Y
                                        && Math.abs(a.y - powerStart[0].y) <= MAX_POWER_WINDOW_Y
                                        && Math.abs(a.y - start[0].y) <= MAX_POWER_WINDOW_Y,
                                "inconclusive: vertical motion or control drift exceeded powered-window bounds");
                        poweredSamples[0]++;
                        if (tick == POWER || tick == END) {
                            log(tick, powered, a, a.horizontalFrom(powerStart[0]), poweredDrive, true);
                            log(tick, control, b, b.horizontalFrom(powerStart[1]), controlDrive, false);
                            logExtension(helper, tick, powered); logExtension(helper, tick, control);
                        }
                    }
                    if (tick == END) {
                        System.out.printf(Locale.ROOT, "TLC_GROUND289_DIAGNOSTIC from=60 to=140 horizontal=%.5f%n",
                                a.horizontalFrom(powerStart[0]));
                        helper.assertTrue(poweredSamples[0] == END - POWER + 1,
                                "inconclusive: not every powered-window tick was sampled");
                        helper.assertTrue(a.horizontalFrom(powerStart[0]) >= MIN_POWERED_TRAVEL,
                                "insufficient X/Z endpoint displacement within continuously sampled positive RPM window");
                        System.out.println("TLC_GROUND289_PASS pair=2 powered_window=60-140 rpm_samples=81 endpoint_positive=1 control_bounded=1");
                        helper.succeed();
                    }
                }
            });
        }
    }

    private static Rig assemble(GameTestHelper helper, BlockPos first) throws ReflectiveOperationException {
        ServerLevel level = helper.getLevel();
        helper.assertTrue(level.players().isEmpty(), "no player permitted before assembly block placement");
        BlockPos anchor = helper.absolutePos(first);
        helper.assertTrue(helper.absolutePos(first.east()).equals(anchor.east())
                && helper.absolutePos(first.south()).equals(anchor.south()), "fixture must use Rotation.NONE");
        Class<?> wheel = Class.forName(WHEEL_CLASS);
        var data = Class.forName(OFFROAD + "index.OffroadDataComponents").getField("TIRE").get(null);
        helper.assertTrue(data instanceof DataComponentType<?>, "unexpected stock tire component");
        var component = (DataComponentType<?>) data;
        var tire = BuiltInRegistries.ITEM.get(TIRE);
        var mount = BuiltInRegistries.BLOCK.get(MOUNT);
        var engine = BuiltInRegistries.BLOCK.get(ENGINE);
        helper.assertTrue(TIRE.equals(BuiltInRegistries.ITEM.getKey(tire))
                && MOUNT.equals(BuiltInRegistries.BLOCK.getKey(mount))
                && ENGINE.equals(BuiltInRegistries.BLOCK.getKey(engine)), "expected Core registries not loaded");
        List<BlockPos> blocks = new ArrayList<>();
        List<ItemStack> tires = new ArrayList<>();
        for (int[] w : WHEELS) {
            BlockPos rel = first.offset(w[0], 0, w[1]);
            helper.assertBlockPresent(Blocks.STONE, rel.below());
            helper.assertBlockPresent(Blocks.AIR, rel);
            helper.setBlock(rel, mount.defaultBlockState().setValue(BlockStateProperties.HORIZONTAL_FACING, facing(w)));
            BlockEntity entity = exact(helper, helper.getBlockEntity(rel), WHEEL_CLASS);
            Object inventory = wheel.getMethod("getInventory").invoke(entity);
            Object slot = inventory.getClass().getField("slot").get(inventory);
            ItemStack expected = new ItemStack(tire);
            helper.assertTrue(expected.has(component), "stock tire lacks the recognized component");
            slot.getClass().getMethod("setStack", ItemStack.class).invoke(slot, expected.copy());
            wheel.getMethod("onStackChanged").invoke(entity);
            entity.setChanged();
            var installed = (ItemStack) call(entity, "getHeldItem");
            helper.assertTrue(ItemStack.matches(expected, installed), "stock tire was not installed exactly");
            tires.add(installed.copy());
            blocks.add(helper.absolutePos(rel));
        }
        for (int z = 0; z < 3; z++) {
            BlockPos rel = first.offset(1, 0, z);
            helper.assertBlockPresent(Blocks.STONE, rel.below());
            helper.assertBlockPresent(Blocks.AIR, rel);
            helper.setBlock(rel, z == 2 ? engine.defaultBlockState()
                    .setValue(BlockStateProperties.HORIZONTAL_FACING, Direction.EAST)
                    .setValue(BlockStateProperties.LIT, false) : Blocks.OAK_PLANKS.defaultBlockState());
            blocks.add(helper.absolutePos(rel));
        }
        Class<?> bounds = Class.forName(SABLE + "companion.math.BoundingBox3ic");
        Object area = Class.forName(SABLE + "companion.math.BoundingBox3i")
                .getConstructor(int.class, int.class, int.class, int.class, int.class, int.class)
                .newInstance(anchor.getX(), anchor.getY(), anchor.getZ(),
                        anchor.getX() + 2, anchor.getY(), anchor.getZ() + 2);
        Object body = Class.forName(SABLE + "api.SubLevelAssemblyHelper")
                .getMethod("assembleBlocks", ServerLevel.class, BlockPos.class, Iterable.class, bounds)
                .invoke(null, level, anchor, blocks, area);
        helper.assertTrue(body != null && body.getClass().getName().equals(SABLE + "sublevel.ServerSubLevel"),
                "expected an assembled ServerSubLevel");
        UUID id = (UUID) call(body, "getUniqueId");
        BlockPos center = (BlockPos) call(call(body, "getPlot"), "getCenterBlock");
        helper.assertTrue(id != null && !center.equals(anchor) && call(body, "getLevel") == level,
                "Sable must retain an identified non-source plot in this dimension");
        for (BlockPos source : blocks) {
            helper.assertTrue(level.getBlockState(source).isAir(), "source block did not leave the pad");
        }
        return new Rig(body, id, anchor, center, List.copyOf(tires), component);
    }

    private static final class ContainerAccessFailure extends IllegalStateException {
        private final String category;
        ContainerAccessFailure(String category) {
            super("Pinned container accessor refused: " + category);
            this.category = category;
        }
    }

    private static Object invokeContainer(MethodHandle handle, Object receiver) {
        try {
            return handle.invoke(receiver);
        } catch (Throwable failure) {
            if (failure instanceof VirtualMachineError fatal) throw fatal;
            if (failure instanceof ThreadDeath fatal) throw fatal;
            throw new ContainerAccessFailure(setupCause(failure));
        }
    }

    private static List<?> loaded(ContainerAccess container) {
        return (List<?>) invokeContainer(container.loaded, container.receiver);
    }

    private static int occupied(ContainerAccess container) {
        return ((BitSet) invokeContainer(container.occupancy, container.receiver)).cardinality();
    }

    private static void assertPair(GameTestHelper helper, ContainerAccess container, Rig powered, Rig control) {
        List<?> rigs = loaded(container);
        helper.assertTrue(occupied(container) == 2 && rigs.size() == 2
                        && rigs.stream().anyMatch(x -> x == powered.body)
                        && rigs.stream().anyMatch(x -> x == control.body),
                "traction inconclusive: expected exactly the two original loaded/occupied Sable plots");
    }

    private static Pose sample(GameTestHelper helper, Rig rig) {
        ServerLevel level = helper.getLevel();
        helper.assertTrue(rig.id.equals(call(rig.body, "getUniqueId")) && !(boolean) call(rig.body, "isRemoved")
                && call(rig.body, "getLevel") == level
                && rig.center.equals(call(call(rig.body, "getPlot"), "getCenterBlock")), "rig identity or plot changed");
        for (int i = 0; i < WHEELS.length; i++) {
            int[] w = WHEELS[i];
            BlockPos at = rig.center.offset(w[0], 0, w[1]);
            var state = level.getBlockState(at);
            helper.assertTrue(MOUNT.equals(BuiltInRegistries.BLOCK.getKey(state.getBlock()))
                    && state.getValue(BlockStateProperties.HORIZONTAL_FACING) == facing(w), "mapped mount changed");
            var item = (ItemStack) call(exact(helper, level.getBlockEntity(at), WHEEL_CLASS), "getHeldItem");
            helper.assertTrue(item.has(rig.component) && ItemStack.matches(rig.tires.get(i), item),
                    "assembled tire changed at mount " + i);
        }
        Object vector = call(call(rig.body, "logicalPose"), "position");
        Pose p = new Pose(number(vector, "x"), number(vector, "y"), number(vector, "z"));
        if (!(Math.abs(p.x - rig.anchor.getX()) <= LANE_RADIUS
                && Math.abs(p.z - rig.anchor.getZ()) <= LANE_RADIUS
                && Math.abs(p.y - rig.anchor.getY()) <= 3.0))
            System.out.printf(Locale.ROOT,"TLC_GROUND289_INCONCLUSIVE lane uuid=%s x=%.5f y=%.5f z=%.5f%n",rig.id,p.x,p.y,p.z);
        helper.assertTrue(Math.abs(p.x - rig.anchor.getX()) <= LANE_RADIUS
                && Math.abs(p.z - rig.anchor.getZ()) <= LANE_RADIUS
                && Math.abs(p.y - rig.anchor.getY()) <= 3.0, "traction inconclusive: rig exited finite lane; enlarge fixture before estimating motion");
        var lane = new AABB(rig.anchor.getX() - 10, rig.anchor.getY() - 2, rig.anchor.getZ() - 10,
                rig.anchor.getX() + 11, rig.anchor.getY() + 6, rig.anchor.getZ() + 11);
        helper.assertTrue(level.getEntitiesOfClass(Entity.class, lane).isEmpty(),
                "unexpected entity in a test lane; no external push is permitted");
        for (int x = -4; x <= 4; x++) {
            for (int z = -4; z <= 4; z++) {
                BlockPos floor = BlockPos.containing(p.x, rig.anchor.getY() - 1, p.z).offset(x, 0, z);
                if (!(level.getBlockState(floor).is(Blocks.STONE)
                        && level.getBlockState(floor.above()).isAir()
                        && level.getBlockState(floor.above(2)).isAir()))
                    System.out.printf("TLC_GROUND289_INCONCLUSIVE floor uuid=%s pos=%s%n",rig.id,floor);
                helper.assertTrue(level.getBlockState(floor).is(Blocks.STONE)
                        && level.getBlockState(floor.above()).isAir()
                        && level.getBlockState(floor.above(2)).isAir(), "traction inconclusive: sampled floor or clearance changed");
            }
        }
        return p;
    }

    private static Drive engineState(GameTestHelper helper, Rig rig, boolean powered, int tick) {
        ServerLevel level = helper.getLevel();
        BlockPos engineAt = rig.center.offset(1, 0, 2);
        var state = level.getBlockState(engineAt);
        helper.assertTrue(ENGINE.equals(BuiltInRegistries.BLOCK.getKey(state.getBlock()))
                && state.getValue(BlockStateProperties.HORIZONTAL_FACING) == Direction.EAST
                && state.getValue(BlockStateProperties.LIT) == powered, "mapped engine or fuel state changed");
        var engine = exact(helper, level.getBlockEntity(engineAt), ENGINE_CLASS);
        var rear = exact(helper, level.getBlockEntity(rig.center.offset(2, 0, 2)), WHEEL_CLASS);
        double burn = number(engine, "getCurrentBurnTime");
        double generated = Math.abs(number(engine, "getGeneratedSpeed"));
        double driven = Math.abs(number(rear, "getSpeed"));
        if (powered) {
            System.out.printf(Locale.ROOT,"TLC_GROUND289_POWER_ORACLE tick=%d uuid=%s burn=%.0f engine_rpm=%.3f driven_rpm=%.3f%n",tick,rig.id,burn,generated,driven);
            helper.assertTrue(burn > 0 && Math.abs(generated - 32.0) <= RPM_EPS && driven > RPM_EPS,
                    "fuel did not produce both expected engine RPM and driven-mount RPM");
        } else {
            var fuel = level.getCapability(Capabilities.ItemHandler.BLOCK, engineAt, null);
            helper.assertTrue(fuel != null && fuel.getSlots() > 0 && fuel.getStackInSlot(0).isEmpty()
                    && burn == 0 && generated <= RPM_EPS && driven <= RPM_EPS,
                    "unfueled engine was not a zero-fuel / zero-RPM control");
        }
        return new Drive(burn, generated, driven);
    }

    /** Observable suspension extension is diagnostic, NOT proof of tyre/ground contact. */
    private static void logExtension(GameTestHelper helper, int tick, Rig rig) {
        try {
            for (int i = 0; i < WHEELS.length; i++) {
                int[] w = WHEELS[i];
                var mount = exact(helper, helper.getLevel().getBlockEntity(rig.center.offset(w[0], 0, w[1])), WHEEL_CLASS);
                double extension = ((Number) mount.getClass().getMethod("getLerpedExtension", float.class)
                        .invoke(mount, 1.0f)).doubleValue();
                helper.assertTrue(Double.isFinite(extension), "non-finite wheel extension");
                System.out.printf(Locale.ROOT, "TLC_GROUND289_EXTENSION tick=%d uuid=%s wheel=%d value=%.5f%n",
                        tick, rig.id, i, extension);
            }
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException("Pinned extension telemetry ABI failed", e);
        }
    }

    private static void fuelCandidate(GameTestHelper helper, Rig rig) {
        var fuel = helper.getLevel().getCapability(Capabilities.ItemHandler.BLOCK, rig.center.offset(1, 0, 2), null);
        helper.assertTrue(fuel != null && fuel.getSlots() > 0 && fuel.getStackInSlot(0).isEmpty(),
                "expected empty fuel slot 0 on the relocated engine");
        helper.assertTrue(fuel.insertItem(0, new ItemStack(Items.COAL), false).isEmpty(), "candidate rejected one coal item");
    }

    private static Direction facing(int[] w) { return w[0] == 0 ? Direction.WEST : Direction.EAST; }

    private static BlockEntity exact(GameTestHelper helper, BlockEntity entity, String className) {
        helper.assertTrue(entity != null && entity.getClass().getName().equals(className),
                "unexpected Core block entity " + className);
        return entity;
    }

    private static String setupCause(Throwable failure) {
        Throwable cause = failure;
        for (int i=0;i<5 && cause!=null;i++,cause=cause.getCause()) {
            if(cause instanceof ContainerAccessFailure wrapped)return wrapped.category;
            if(cause instanceof java.lang.invoke.WrongMethodTypeException)return "WRONG_METHOD_TYPE";
            if(cause instanceof java.lang.reflect.InaccessibleObjectException)return "INACCESSIBLE_OBJECT";
            if(cause instanceof IllegalArgumentException)return "ILLEGAL_ARGUMENT";
            if(cause instanceof NoClassDefFoundError)return "NO_CLASS_DEF";
            if(cause instanceof NoSuchMethodException)return "NO_METHOD";
            if(cause instanceof IllegalAccessException || cause instanceof SecurityException)return "ACCESS";
            if(cause instanceof java.lang.reflect.InvocationTargetException)return "INVOCATION";
            if(cause instanceof ClassNotFoundException)return "CLASS_MISSING";
            if(cause instanceof LinkageError)return "LINKAGE";
            if(cause instanceof ClassCastException)return "TYPE";
            if(cause instanceof NullPointerException)return "NULL_VALUE";
        }
        return "GUARD_OR_OTHER";
    }

    private static Object call(Object target, String method) {
        try {
            return target.getClass().getMethod(method).invoke(target);
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException("Pinned Core public API failed: " + method, e);
        }
    }

    // Independent nominal geometric probe; NOT the private Offroad terrain cast or contact result.
    private static final double MAX_GEOMETRIC_RAY = 5.0;
    private static Vec3 physical(MethodHandle transform,Object pose,Vec3 point) {
        try {
            Vec3 v=(Vec3)transform.invoke(pose,point);
            if(!Double.isFinite(v.x)||!Double.isFinite(v.y)||!Double.isFinite(v.z))
                throw new IllegalStateException("non-finite wheel geometry");
            return v;
        }catch(Throwable failure){
            if(failure instanceof VirtualMachineError fatal)throw fatal;
            if(failure instanceof ThreadDeath fatal)throw fatal;
            throw new IllegalStateException("Pinned pose diagnostic transform refused: "+setupCause(failure));
        }
    }
    private static Vec3 point(BlockPos p,double x,double y,double z){
        return new Vec3(p.getX()+x,p.getY()+y,p.getZ()+z);
    }
    private record GroundPose(Object pose,MethodHandle forward,MethodHandle inverse) {}
    private static GroundPose exactGroundPose(GameTestHelper h,Rig rig) {
        try {
            Object pose=call(rig.body,"logicalPose");
            Class<?> iface=Class.forName(SABLE+"companion.math.Pose3dc");
            Class<?> vector=Class.forName("org.joml.Vector3dc");
            Class<?> quaternion=Class.forName("org.joml.Quaterniondc");
            h.assertTrue(iface.isInstance(pose),"exact pose interface absent");
            MethodHandles.Lookup lookup=MethodHandles.publicLookup();
            Object scale=lookup.findVirtual(iface,"scale",MethodType.methodType(vector)).invoke(pose);
            Object orientation=lookup.findVirtual(iface,"orientation",MethodType.methodType(quaternion)).invoke(pose);
            h.assertTrue(Math.abs(number(scale,"x")-1)<=0.0001&&Math.abs(number(scale,"y")-1)<=0.0001
                    &&Math.abs(number(scale,"z")-1)<=0.0001,"non-unit pose scale");
            double x=number(orientation,"x"),y=number(orientation,"y"),z=number(orientation,"z"),w=number(orientation,"w");
            h.assertTrue(Math.abs(x*x+y*y+z*z+w*w-1)<=0.0001,"non-normalized pose orientation");
            MethodType transformType=MethodType.methodType(Vec3.class,Vec3.class);
            return new GroundPose(pose,lookup.findVirtual(iface,"transformPosition",transformType),
                    lookup.findVirtual(iface,"transformPositionInverse",transformType));
        }catch(Throwable failure){
            if(failure instanceof VirtualMachineError fatal)throw fatal;
            if(failure instanceof ThreadDeath fatal)throw fatal;
            throw new IllegalStateException("Pinned ground pose diagnostic refused: "+setupCause(failure));
        }
    }
    private static void verifyGroundConvention(GameTestHelper h,String role,Rig rig){
        GroundPose exact=exactGroundPose(h,rig);
        var original=new ArrayList<BlockPos>();
        for(int[] w:WHEELS)original.add(rig.anchor.offset(w[0],0,w[1]));
        for(int z=0;z<3;z++)original.add(rig.anchor.offset(1,0,z));
        int corners=0;
        for(var source:original){
            BlockPos mapped=rig.center.offset(source.subtract(rig.anchor));
            for(int x=0;x<=1;x++)for(int y=0;y<=1;y++)for(int z=0;z<=1;z++){
                Vec3 local=point(mapped,x,y,z),world=physical(exact.forward,exact.pose,local),expected=point(source,x,y,z);
                h.assertTrue(world.distanceTo(expected)<=0.005
                        &&physical(exact.inverse,exact.pose,world).distanceTo(local)<=0.005,
                        "initial plot-world source convention or inverse roundtrip refused");
                corners++;
            }
        }
        h.assertTrue(corners==56,"ground convention point count differs");
        System.out.printf(Locale.ROOT,"TLC_GROUND289_GEOMETRY_CONVENTION role=%s corners=56 roundtrip=56%n",role);
    }
    private static void groundContactGeometry(GameTestHelper h,int tick,String role,Rig rig) {
        try {
            ServerLevel level=h.getLevel();
            GroundPose exact=exactGroundPose(h,rig);
            Object pose=exact.pose;
            MethodHandle transform=exact.forward;
            MethodHandles.Lookup lookup=MethodHandles.publicLookup();
            Class<?> frictionType=Class.forName(SABLE+"physics.config.block_properties.PhysicsBlockPropertyHelper");
            MethodHandle friction=lookup.findStatic(frictionType,"getFriction",MethodType.methodType(double.class,net.minecraft.world.level.block.state.BlockState.class));
            int topY=rig.anchor.getY();
            // The body contains precisely 4 mounts and 3 middle blocks from the accepted fixture.
            var bodyLocal=new ArrayList<BlockPos>();
            for(int[] w:WHEELS)bodyLocal.add(rig.center.offset(w[0],0,w[1]));
            for(int z=0;z<3;z++)bodyLocal.add(rig.center.offset(1,0,z));
            double hullMinimum=Double.POSITIVE_INFINITY;
            for(var p:bodyLocal)for(int x=0;x<=1;x++)for(int y=0;y<=1;y++)for(int z=0;z<=1;z++){
                Vec3 v=physical(transform,pose,point(p,x,y,z));
                hullMinimum=Math.min(hullMinimum,v.y-topY);
            }
            h.assertTrue(Double.isFinite(hullMinimum)&&Math.abs(hullMinimum)<=8,"hull geometry escaped bounds");
            System.out.printf(Locale.ROOT,"TLC_GROUND289_GEOMETRY_HULL tick=%d role=%s cubemin_clearance=%.5f%n",tick,role,hullMinimum);
            for(int i=0;i<WHEELS.length;i++){
                int[] w=WHEELS[i];
                BlockPos at=rig.center.offset(w[0],0,w[1]);
                Direction face=facing(w);
                BlockEntity wheel=exact(h,level.getBlockEntity(at),WHEEL_CLASS);
                ItemStack tire=(ItemStack)call(wheel,"getHeldItem");
                Object component=tire.get(rig.component);
                h.assertTrue(component!=null && component.getClass().getName().equals(OFFROAD+"content.components.TireLike"),
                        "unexpected stock TireLike component");
                double radius=number(component,"radius"),frictionMin=number(component,"minimumFriction");
                double rpm=number(wheel,"getSpeed");
                double extension=((Number)wheel.getClass().getMethod("getLerpedExtension",float.class).invoke(wheel,1.0f)).doubleValue();
                int brake=level.getSignal(at.above(),Direction.UP);
                h.assertTrue(radius>0&&radius<=4&&Math.abs(frictionMin)<=16&&Math.abs(rpm)<=4096
                        &&Double.isFinite(extension)&&Math.abs(extension)<=8&&brake>=0&&brake<=15,"wheel diagnostic escaped reasonable finite bounds");
                Vec3 local=point(at.relative(face),0.5,0.5,0.5);
                Vec3 centre=physical(transform,pose,local);
                h.assertTrue(Math.abs(centre.x-rig.anchor.getX())<=16&&Math.abs(centre.y-topY)<=8
                        &&Math.abs(centre.z-rig.anchor.getZ())<=16,"outward hub centre escaped lane bounds");
                int rays=0,inRange=0;
                double minGap=Double.POSITIVE_INFINITY, minFloorFriction=Double.POSITIVE_INFINITY;
                // Nominal unsteered along forward axis; if steering is not neutral, not Offroad's exact rotated ray.
                for(int offset=-1;offset<=1;offset++){
                    Vec3 rayStart=local.add(face.getAxis()==Direction.Axis.Z?offset:0,0,
                            face.getAxis()==Direction.Axis.X?offset:0);
                    Vec3 from=physical(transform,pose,rayStart);
                    Vec3 to=physical(transform,pose,rayStart.add(0,-MAX_GEOMETRIC_RAY,0));
                    double down=from.y-to.y,len=from.distanceTo(to);
                    if(!(down>0&&len>0&&down/len>=0.5))continue;
                    double fraction=(from.y-topY)/down;
                    double localGap=MAX_GEOMETRIC_RAY*fraction;
                    if(!(fraction>=0&&fraction<=1&&localGap>=0.05))continue;
                    double hitX=from.x+(to.x-from.x)*fraction,hitZ=from.z+(to.z-from.z)*fraction;
                    if(Math.abs(hitX-rig.anchor.getX())>10||Math.abs(hitZ-rig.anchor.getZ())>10)continue;
                    BlockPos floor=BlockPos.containing(hitX,topY-1,hitZ);
                    // Exact static lane floor and clear first two cells above; no plot cast or private method.
                    if(!level.getBlockState(floor).is(Blocks.STONE)||!level.getBlockState(floor.above()).isAir()
                            ||!level.getBlockState(floor.above(2)).isAir())continue;
                    double ff=((Number)friction.invoke(level.getBlockState(floor))).doubleValue();
                    h.assertTrue(Double.isFinite(ff)&&Math.abs(ff)<=16,"unexpected floor friction value");
                    rays++; minGap=Math.min(minGap,localGap);minFloorFriction=Math.min(minFloorFriction,ff);
                    if(localGap<=radius+0.65+0.25)inRange++;
                }
                System.out.printf(Locale.ROOT,"TLC_GROUND289_GEOMETRY_WHEEL tick=%d role=%s wheel=%d rpm=%.5f brake=%d radius=%.5f tire_min_friction=%.5f extension=%.5f centre_x=%.5f centre_y=%.5f centre_z=%.5f nominal_rays=%d in_range=%d min_gap=%.5f floor_friction=%.5f%n",
                        tick,role,i,rpm,brake,radius,frictionMin,extension,
                        centre.x-rig.anchor.getX(),centre.y-topY,centre.z-rig.anchor.getZ(),rays,inRange,
                        rays>0?minGap:-1.0,rays>0?minFloorFriction:-1.0);
            }
        }catch(Throwable failure){
            if(failure instanceof VirtualMachineError fatal)throw fatal;
            if(failure instanceof ThreadDeath fatal)throw fatal;
            System.out.printf(Locale.ROOT,"TLC_GROUND289_GEOMETRY_REFUSED tick=%d role=%s cause=%s%n",tick,role,setupCause(failure));
            throw new IllegalStateException("Independent wheel geometry diagnostic refused");
        }
    }
    private static double number(Object target, String method) {
        double n = ((Number) call(target, method)).doubleValue();
        if (!Double.isFinite(n)) throw new IllegalStateException("Non-finite Core measurement: " + method);
        return n;
    }

    private static void log(int tick, Rig rig, Pose p, double distance, Drive drive, boolean candidate) {
        System.out.printf(Locale.ROOT,
                "TLC_GROUND289 tick=%d role=%s uuid=%s x=%.5f y=%.5f z=%.5f horizontal=%.5f "
                        + "burn=%.0f engine_rpm=%.3f driven_rpm=%.3f original_tires=4%n",
                tick, candidate ? "candidate" : "control", rig.id, p.x, p.y, p.z, distance,
                drive.burn, drive.generated, drive.driven);
    }
}
