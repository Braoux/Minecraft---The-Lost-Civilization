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
import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;

@GameTestHolder("tlc_gametest")
@PrefixGameTestTemplate(false)
public final class Ground289BalancedTests {
    private static final ResourceLocation MOUNT = ResourceLocation.parse("offroad:wheel_mount");
    private static final ResourceLocation TIRE = ResourceLocation.parse("offroad:tire");
    private static final ResourceLocation ENGINE = ResourceLocation.parse("simulated:white_portable_engine");
    private static final ResourceLocation COG = ResourceLocation.parse("create:cogwheel");
    private static final String KINETIC = "com.simibubi.create.content.kinetics.base.KineticBlockEntity";
    private static final String SABLE = "dev.ryanhcode.sable.";
    private static final String OFFROAD = "dev.ryanhcode.offroad.";
    private static final String WHEEL_CLASS = OFFROAD + "content.blocks.wheel_mount.WheelMountBlockEntity";
    private static final String ENGINE_CLASS =
            "dev.simulated_team.simulated.content.blocks.portable_engine.PortableEngineBlockEntity";
    private static final int[][] WHEELS = {{0, 0}, {2, 0}, {0, 2}, {2, 2}};
    private static final int STABLE_BEGIN = 20, FUEL = 40, POWER = 60, END = 140;
    private static final double MAX_CONTROL_DRIFT = 0.20, MIN_POWERED_TRAVEL = 1.00;
    private static final double MAX_SETTLING_Y = 0.20, MAX_POWER_WINDOW_Y = 0.50;
    private static final int MAX_WORLD_COORD = 128;
    private static final double RPM_EPS = 0.10, LANE_RADIUS = 6.0;

    private record Rig(Object body, UUID id, BlockPos anchor, BlockPos center,
                       List<ItemStack> tires, DataComponentType<?> component) {}
    private record ContainerAccess(Object receiver, MethodHandle loaded, MethodHandle occupancy) {}
    private record Drive(double burn, double generated, double engine, double inputCog, double axleCog,
                         double frontLeft, double frontRight, double rearLeft, double rearRight,
                         int brakeMask, int signalMask) {}
    private record Pose(double x, double y, double z) {
        double horizontalFrom(Pose start) { return Math.hypot(x - start.x, z - start.z); }
    }

    @GameTest(template = "ground289_balanced_pad", timeoutTicks = 170)
    public static void ground289BalancedCompare(GameTestHelper helper)
            throws ReflectiveOperationException {
        helper.assertTrue(helper.getLevel().players().isEmpty(), "no player permitted before fixture placement");
        System.out.println("TLC_GROUND289_BALANCED_STAGE PRECONTAINER");
        ContainerAccess container;
        BlockPos pad;
        String setup = "CONTAINER_CLASS_LOAD";
        try {
            Class<?> base = Class.forName(SABLE + "api.sublevel.SubLevelContainer");
            Class<?> server = Class.forName(SABLE + "api.sublevel.ServerSubLevelContainer");
            System.out.println("TLC_GROUND289_BALANCED_STAGE CONTAINER_CLASS_LOAD_OK");
            setup = "CONTAINER_HANDLE_RESOLVE";
            MethodHandles.Lookup lookup = MethodHandles.publicLookup();
            MethodHandle get = lookup.findStatic(base, "getContainer", MethodType.methodType(server, ServerLevel.class));
            MethodHandle loads = lookup.findVirtual(base, "getAllSubLevels", MethodType.methodType(List.class));
            MethodHandle occupancy = lookup.findVirtual(base, "getOccupancy", MethodType.methodType(BitSet.class));
            MethodHandle level = lookup.findVirtual(server, "getLevel", MethodType.methodType(ServerLevel.class));
            System.out.println("TLC_GROUND289_BALANCED_STAGE CONTAINER_HANDLE_RESOLVE_OK");
            setup = "CONTAINER_INVOKE";
            Object receiver = get.invoke(helper.getLevel());
            System.out.println("TLC_GROUND289_BALANCED_STAGE CONTAINER_INVOKE_OK");
            if (receiver == null) {
                setup = "NULL_CONTAINER";
                helper.assertTrue(false, "traction inconclusive: dimension must be fresh with no occupied Sable plots");
            }
            setup = "CONTAINER_IDENTITY";
            helper.assertTrue(server.isInstance(receiver) && level.invoke(receiver) == helper.getLevel(),
                    "traction inconclusive: container is not the exact server dimension");
            container = new ContainerAccess(receiver, loads, occupancy);
            System.out.println("TLC_GROUND289_BALANCED_STAGE CONTAINER_LOOKUP_OK");
            setup = "CONTAINER_LOADS";
            int live = loaded(container).size();
            setup = "CONTAINER_OCCUPANCY";
            int occupied = occupied(container);
            System.out.printf(Locale.ROOT,"TLC_GROUND289_BALANCED_STAGE CONTAINER_COUNTS loaded=%d occupied=%d%n",
                    Math.min(live,999),Math.min(occupied,999));
            setup = "FRESHNESS";
            helper.assertTrue(container != null && live == 0 && occupied == 0,
                    "traction inconclusive: dimension must be fresh with no occupied Sable plots");
            setup = "ORIGIN_CONTROLLER";
            pad = PadTests.templateOrigin(helper);
            helper.assertTrue(helper.getLevel().dimension().equals(net.minecraft.world.level.Level.OVERWORLD)
                            && Math.abs((long)pad.getX()) <= MAX_WORLD_COORD - 48
                            && Math.abs((long)pad.getZ()) <= MAX_WORLD_COORD - 48,
                    "near-origin dedicated fixture required");
            System.out.println("TLC_GROUND289_BALANCED_STAGE ORIGIN_CONTROLLER_OK");
            System.out.printf(Locale.ROOT,
                    "TLC_GROUND289_BALANCED_STAGE NEAR_ORIGIN x=%d z=%d%n", pad.getX(), pad.getZ());
        } catch (Throwable failure) {
            if (failure instanceof VirtualMachineError fatal) throw fatal;
            if (failure instanceof ThreadDeath fatal) throw fatal;
            String category = setupCause(failure);
            System.out.printf(Locale.ROOT,"TLC_GROUND289_BALANCED_SETUP_REFUSED step=%s cause=%s%n",setup,category);
            throw new IllegalStateException("Pinned container setup refused: " + setup + "/" + category);
        }
        System.out.println("TLC_GROUND289_BALANCED_STAGE BUILD_PAIR");
        Rig powered = assemble(helper, pad.offset(10, 1, 10));
        Rig control = assemble(helper, pad.offset(36, 1, 10));
        helper.assertTrue(!powered.id.equals(control.id) && !powered.center.equals(control.center),
                "candidate and control must occupy distinct Sable identities and plots");
        assertPair(helper, container, powered, control);
        System.out.println("TLC_GROUND289_BALANCED_STAGE PAIR_IDENTIFIED");
        for (int i = 0; i < WHEELS.length; i++) {
            helper.assertTrue(ItemStack.matches(powered.tires.get(i), control.tires.get(i)),
                    "candidate/control original tires differ");
        }

        Pose[] settle = new Pose[2];
        Pose[] start = new Pose[2];
        Pose[] powerStart = new Pose[2];
        Pose[] footprintStart = new Pose[2];
        int[] poweredSamples = {0};
        double[] powerSign={0};
        for (int scheduled = STABLE_BEGIN; scheduled <= END; scheduled++) {
            final int tick = scheduled;
            helper.runAtTickTime(tick, () -> {
                if (tick == STABLE_BEGIN || tick == FUEL || tick == POWER || tick == END) System.out.printf("TLC_GROUND289_BALANCED_STAGE SAMPLE tick=%d%n", tick);
                helper.assertTrue(helper.getLevel().players().isEmpty(), "player interference is not allowed");
                assertPair(helper, container, powered, control);
                Pose a = sample(helper, powered);
                Pose b = sample(helper, control);
                helper.assertTrue(a.horizontalFrom(b) > 16.0, "test lanes are no longer disjoint");
                if (tick == STABLE_BEGIN || tick == FUEL || tick == FUEL + 1 || tick == 45
                        || tick == 50 || tick == POWER || tick == 100 || tick == END) {
                    helper.assertTrue(observePhysics(helper, tick, powered, "candidate", a)
                            && observePhysics(helper, tick, control, "control", b),
                            "ground physics telemetry refused");
                }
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
                        if (tick == POWER) {
                            powerStart[0] = a; powerStart[1] = b; powerSign[0]=Math.signum(poweredDrive.generated);
                            footprintStart[0] = worldFootprintCenter(helper, powered, a);
                            footprintStart[1] = worldFootprintCenter(helper, control, b);
                        }
                        helper.assertTrue(Math.signum(poweredDrive.generated)==powerSign[0],"balanced engine direction changed during claimed window");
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
                        System.out.printf(Locale.ROOT, "TLC_GROUND289_BALANCED_DIAGNOSTIC from=60 to=140 horizontal=%.5f%n",
                                a.horizontalFrom(powerStart[0]));
                        helper.assertTrue(poweredSamples[0] == END - POWER + 1,
                                "inconclusive: not every powered-window tick was sampled");
                        helper.assertTrue(a.horizontalFrom(powerStart[0]) >= MIN_POWERED_TRAVEL,
                                "insufficient X/Z endpoint displacement within continuously sampled positive RPM window");
                        Pose poweredFootprint = worldFootprintCenter(helper, powered, a);
                        Pose controlFootprint = worldFootprintCenter(helper, control, b);
                        double dx=a.x-powerStart[0].x, dz=a.z-powerStart[0].z;
                        double projection=((poweredFootprint.x-footprintStart[0].x)*dx
                                +(poweredFootprint.z-footprintStart[0].z)*dz)/Math.hypot(dx,dz);
                        double controlFootprintTravel=controlFootprint.horizontalFrom(footprintStart[1]);
                        helper.assertTrue(projection >= MIN_POWERED_TRAVEL
                                        && controlFootprintTravel <= MAX_CONTROL_DRIFT,
                                "inconclusive: global footprint did not corroborate world displacement");
                        System.out.printf(Locale.ROOT,
                                "TLC_GROUND289_BALANCED_STAGE WORLD_FOOTPRINT powered_projection=%.5f control=%.5f%n",
                                projection, controlFootprintTravel);
                        System.out.println("TLC_GROUND289_BALANCED_PASS pair=2 powered_window=60-140 rpm_samples=81 rear_pair_signed=1 neutral_signals=1 endpoint_positive=1 control_bounded=1");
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
        var cog = BuiltInRegistries.BLOCK.get(COG);
        helper.assertTrue(TIRE.equals(BuiltInRegistries.ITEM.getKey(tire))
                && MOUNT.equals(BuiltInRegistries.BLOCK.getKey(mount))
                && ENGINE.equals(BuiltInRegistries.BLOCK.getKey(engine))&&COG.equals(BuiltInRegistries.BLOCK.getKey(cog)), "expected Core registries not loaded");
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
        // One stock engine, one equal-cog mesh, one axle with two mutual shaft faces.
        // No gearbox (opposite east/west shaft modifier), second engine or gear ratio amplification.
        // Layout remains a 3x3 footprint; filler is not a calibrated mass counterweight.
        for (int z = 0; z < 3; z++) {
            BlockPos rel = first.offset(1, 0, z);
            helper.assertBlockPresent(Blocks.STONE, rel.below());
            helper.assertBlockPresent(Blocks.AIR, rel);
            helper.setBlock(rel, z == 0 ? Blocks.OAK_PLANKS.defaultBlockState() : cog.defaultBlockState()
                    .setValue(BlockStateProperties.AXIS, Direction.Axis.X));
            blocks.add(helper.absolutePos(rel));
        }
        BlockPos motorRel=first.offset(0,0,1), fillerRel=first.offset(2,0,1);
        helper.assertBlockPresent(Blocks.STONE,motorRel.below());helper.assertBlockPresent(Blocks.AIR,motorRel);
        helper.assertBlockPresent(Blocks.STONE,fillerRel.below());helper.assertBlockPresent(Blocks.AIR,fillerRel);
        helper.setBlock(motorRel,engine.defaultBlockState().setValue(BlockStateProperties.HORIZONTAL_FACING,Direction.EAST)
            .setValue(BlockStateProperties.LIT,false));
        helper.setBlock(fillerRel,Blocks.OAK_PLANKS.defaultBlockState());
        blocks.add(helper.absolutePos(motorRel));blocks.add(helper.absolutePos(fillerRel));
        helper.assertTrue(blocks.size()==9&&blocks.stream().distinct().count()==9,"balanced fixture must contain exactly nine distinct blocks");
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
        helper.assertTrue(level.getBlockState(rig.center.offset(1,0,0)).is(Blocks.OAK_PLANKS)
                &&level.getBlockState(rig.center.offset(2,0,1)).is(Blocks.OAK_PLANKS),"mapped hull filler changed");
        // Verify both actual cog block states on relocated plot every sample, not just before assembly.
        for(int z=1;z<=2;z++){
            var state=level.getBlockState(rig.center.offset(1,0,z));
            helper.assertTrue(COG.equals(BuiltInRegistries.BLOCK.getKey(state.getBlock()))
                    &&state.getValue(BlockStateProperties.AXIS)==Direction.Axis.X,"mapped cog/axis changed");
        }
        Object vector = call(call(rig.body, "logicalPose"), "position");
        Pose p = new Pose(number(vector, "x"), number(vector, "y"), number(vector, "z"));
        if (!(Math.abs(p.x - rig.anchor.getX()) <= LANE_RADIUS
                && Math.abs(p.z - rig.anchor.getZ()) <= LANE_RADIUS
                && Math.abs(p.y - rig.anchor.getY()) <= 3.0))
            System.out.printf(Locale.ROOT,"TLC_GROUND289_BALANCED_INCONCLUSIVE lane uuid=%s x=%.5f y=%.5f z=%.5f%n",rig.id,p.x,p.y,p.z);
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
                    System.out.printf("TLC_GROUND289_BALANCED_INCONCLUSIVE floor uuid=%s pos=%s%n",rig.id,floor);
                helper.assertTrue(level.getBlockState(floor).is(Blocks.STONE)
                        && level.getBlockState(floor.above()).isAir()
                        && level.getBlockState(floor.above(2)).isAir(), "traction inconclusive: sampled floor or clearance changed");
            }
        }
        return p;
    }

    // Read the cached transformed world bounds, not plot coordinates. This is
    // corroborating geometry downstream of logical pose, not a second solver.
    private static Pose worldFootprintCenter(GameTestHelper helper, Rig rig, Pose pose) {
        Object box=call(rig.body,"boundingBox");
        double minX=number(box,"minX"), maxX=number(box,"maxX");
        double minY=number(box,"minY"), maxY=number(box,"maxY");
        double minZ=number(box,"minZ"), maxZ=number(box,"maxZ");
        Pose center=new Pose((minX+maxX)/2, (minY+maxY)/2, (minZ+maxZ)/2);
        helper.assertTrue(minX<maxX && minY<maxY && minZ<maxZ
                        && maxX-minX<=8 && maxY-minY<=8 && maxZ-minZ<=8
                        && center.horizontalFrom(pose)<=4 && Math.abs(center.y-pose.y)<=4
                        && Math.abs(minX)<=MAX_WORLD_COORD && Math.abs(maxX)<=MAX_WORLD_COORD
                        && Math.abs(minZ)<=MAX_WORLD_COORD && Math.abs(maxZ)<=MAX_WORLD_COORD,
                "inconclusive: invalid transformed world footprint");
        return center;
    }

    // Read-only telemetry on the exact pinned fixture. No force, velocity or
    // activation writes. Use the same candidate/control topology and engine.
    private static boolean observePhysics(GameTestHelper helper, int tick, Rig rig, String role, Pose pose) {
        try {
            Class<?> handleType = Class.forName(SABLE + "api.physics.handle.RigidBodyHandle");
            Object handle = handleType.getMethod("of", Class.forName(SABLE + "sublevel.ServerSubLevel"))
                    .invoke(null, rig.body);
            if (handle == null || !Boolean.TRUE.equals(handleType.getMethod("isValid").invoke(handle))) {
                System.out.printf(Locale.ROOT,
                        "TLC_GROUND289_BALANCED_STAGE PHYSICS_REFUSED tick=%d role=%s cause=%s%n",
                        tick, role, handle == null ? "missing_handle" : "removed_body");
                return false;
            }
            Object backend = call(field(handle, "physicsSystem"), "getPipeline");
            String backendName = switch (backend.getClass().getName()) {
                case SABLE + "physics.impl.rapier.RapierPhysicsPipeline" -> "rapier";
                case SABLE + "physics.impl.none.StaticPhysicsPipeline" -> "static";
                default -> "other";
            };
            Class<?> vectorType = Class.forName("org.joml.Vector3d");
            Object velocity = handleType.getMethod("getLinearVelocity", vectorType)
                    .invoke(handle, vectorType.getConstructor().newInstance());
            double[] v = vector(velocity);
            for (int i = 0; i < WHEELS.length; i++) {
                int[] w = WHEELS[i];
                BlockEntity wheel = exact(helper, helper.getLevel().getBlockEntity(rig.center.offset(w[0], 0, w[1])), WHEEL_CLASS);
                double extension = scalar(wheel, "extension");
                double friction = scalar(wheel, "touchingFriction");
                double yaw = scalar(wheel, "chasingYaw");
                Object batched = field(wheel, "forceTotal");
                double[] queued = vector(field(wheel, "queuedForce"));
                double[] applied = vector(field(batched, "lastLocalForce"));
                System.out.printf(Locale.ROOT,
                        "TLC_GROUND289_BALANCED_STAGE PHYSICS_WHEEL tick=%d role=%s wheel=%d extension=%.5f last_friction=%.5f yaw=%.5f last_queued_local=%.7f,%.7f,%.7f last_submitted_local_batch=%.7f,%.7f,%.7f%n",
                        tick, role, i, extension, friction, yaw, queued[0], queued[1], queued[2],
                        applied[0], applied[1], applied[2]);
            }
            System.out.printf(Locale.ROOT,
                    "TLC_GROUND289_BALANCED_STAGE PHYSICS_BODY tick=%d role=%s handle=valid backend=%s pose=%.6f,%.6f,%.6f linear=%.7f,%.7f,%.7f%n",
                    tick, role, backendName, pose.x, pose.y, pose.z, v[0], v[1], v[2]);
            return true;
        } catch (ReflectiveOperationException | RuntimeException failure) {
            System.out.printf(Locale.ROOT,
                    "TLC_GROUND289_BALANCED_STAGE PHYSICS_REFUSED tick=%d role=%s cause=abi_or_value%n",
                    tick, role);
            return false;
        }
    }

    private static Object field(Object owner, String name) throws ReflectiveOperationException {
        var field = owner.getClass().getDeclaredField(name);
        if (!field.trySetAccessible()) throw new IllegalStateException("Pinned field not readable");
        return field.get(owner);
    }

    private static double scalar(Object owner, String name) throws ReflectiveOperationException {
        double value = ((Number) field(owner, name)).doubleValue();
        if (!Double.isFinite(value)) throw new IllegalStateException("Nonfinite telemetry");
        return value;
    }

    private static double[] vector(Object owner) {
        double[] value = {number(owner, "x"), number(owner, "y"), number(owner, "z")};
        for (double coordinate : value) {
            if (!Double.isFinite(coordinate)) throw new IllegalStateException("Nonfinite telemetry");
        }
        return value;
    }

    private static double cogSpeed(GameTestHelper helper, BlockPos pos){
        var entity=helper.getLevel().getBlockEntity(pos);
        try{
            helper.assertTrue(entity!=null&&Class.forName(KINETIC).isInstance(entity),"expected native Create kinetic cog block entity");
            return number(entity,"getSpeed");
        }catch(ClassNotFoundException failure){throw new IllegalStateException("Pinned cog ABI unavailable",failure);}
    }
    private static boolean near(double a,double b){return Math.abs(a-b)<=RPM_EPS;}
    private static Drive engineState(GameTestHelper helper, Rig rig, boolean powered, int tick) {
        ServerLevel level = helper.getLevel();
        BlockPos engineAt = rig.center.offset(0, 0, 1);
        var state = level.getBlockState(engineAt);
        helper.assertTrue(ENGINE.equals(BuiltInRegistries.BLOCK.getKey(state.getBlock()))
                && state.getValue(BlockStateProperties.HORIZONTAL_FACING) == Direction.EAST
                && state.getValue(BlockStateProperties.LIT) == powered, "mapped engine or fuel state changed");
        var engine = exact(helper, level.getBlockEntity(engineAt), ENGINE_CLASS);
        double burn=number(engine,"getCurrentBurnTime"), generated=number(engine,"getGeneratedSpeed"), motor=number(engine,"getSpeed");
        double input=cogSpeed(helper,rig.center.offset(1,0,1)), axle=cogSpeed(helper,rig.center.offset(1,0,2));
        double[] rpm=new double[4];
        int brakeMask=0, signalMask=0;
        for(int i=0;i<WHEELS.length;i++){
            int[] w=WHEELS[i];BlockPos pos=rig.center.offset(w[0],0,w[1]);
            rpm[i]=number(exact(helper,level.getBlockEntity(pos),WHEEL_CLASS),"getSpeed");
            if(level.getSignal(pos.above(),Direction.UP)!=0)brakeMask|=1<<i;
            // Stricter than steering's two lateral inputs: all four horizontal signals must be zero.
            for(Direction side:Direction.Plane.HORIZONTAL)
                if(level.getSignal(pos.relative(side),side)!=0)signalMask|=1<<i;
        }
        if(tick>=POWER){
            System.out.printf(Locale.ROOT,"TLC_GROUND289_BALANCED_DRIVE tick=%d role=%s uuid=%s burn=%.0f gen=%.3f motor=%.3f input=%.3f axle=%.3f front_left=%.3f front_right=%.3f rear_left=%.3f rear_right=%.3f brake_mask=%d signal_mask=%d%n",
                tick,powered?"candidate":"control",rig.id,burn,generated,motor,input,axle,rpm[0],rpm[1],rpm[2],rpm[3],brakeMask,signalMask);
        }
        helper.assertTrue(brakeMask==0&&signalMask==0,"braking or steering signal invalidates neutral balanced diagnostic");
        if(powered){
            // Exact source predicts 1:1 opposite sign at cog mesh and equal signed rear mount RPM.
            helper.assertTrue(burn>0&&near(Math.abs(generated),32.0)&&near(motor,generated)
                    &&near(input,motor)&&near(axle,-input)&&near(rpm[2],axle)&&near(rpm[3],axle)
                    &&near(rpm[2],rpm[3])&&near(rpm[0],0)&&near(rpm[1],0),
                    "balanced signed drivetrain RPM path failed");
        }else{
            var fuel=level.getCapability(Capabilities.ItemHandler.BLOCK,engineAt,null);
            helper.assertTrue(fuel!=null&&fuel.getSlots()>0&&fuel.getStackInSlot(0).isEmpty()
                    &&burn==0&&near(generated,0)&&near(motor,0)&&near(input,0)&&near(axle,0)
                    &&near(rpm[0],0)&&near(rpm[1],0)&&near(rpm[2],0)&&near(rpm[3],0),
                    "unfueled balanced control is not zero fuel/RPM");
        }
        return new Drive(burn,generated,motor,input,axle,rpm[0],rpm[1],rpm[2],rpm[3],brakeMask,signalMask);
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
                System.out.printf(Locale.ROOT, "TLC_GROUND289_BALANCED_EXTENSION tick=%d uuid=%s wheel=%d value=%.5f%n",
                        tick, rig.id, i, extension);
            }
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException("Pinned extension telemetry ABI failed", e);
        }
    }

    private static void fuelCandidate(GameTestHelper helper, Rig rig) {
        var fuel = helper.getLevel().getCapability(Capabilities.ItemHandler.BLOCK, rig.center.offset(0, 0, 1), null);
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

    private static double number(Object target, String method) {
        double n = ((Number) call(target, method)).doubleValue();
        if (!Double.isFinite(n)) throw new IllegalStateException("Non-finite Core measurement: " + method);
        return n;
    }

    private static void log(int tick, Rig rig, Pose p, double distance, Drive drive, boolean candidate) {
        System.out.printf(Locale.ROOT,
                "TLC_GROUND289 tick=%d role=%s uuid=%s x=%.5f y=%.5f z=%.5f horizontal=%.5f "
                        + "burn=%.0f engine_rpm=%.3f rear_left=%.3f rear_right=%.3f original_tires=4%n",
                tick, candidate ? "candidate" : "control", rig.id, p.x, p.y, p.z, distance,
                drive.burn, drive.generated, drive.rearLeft, drive.rearRight);
    }
}
