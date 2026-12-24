package fr.tlc.unified;

import earth.terrarium.adastra.common.blocks.LaunchPadBlock;
import earth.terrarium.adastra.common.blocks.properties.LaunchPadPartProperty;
import earth.terrarium.adastra.common.entities.vehicles.Rocket;
import earth.terrarium.adastra.common.registry.ModDataManagers;
import earth.terrarium.common_storage_lib.fluid.util.FluidStorageData;
import earth.terrarium.common_storage_lib.storage.base.UpdateManager;
import earth.terrarium.common_storage_lib.resources.fluid.FluidResource;
import earth.terrarium.common_storage_lib.resources.fluid.util.FluidAmounts;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.material.Fluid;
import net.minecraft.world.phys.Vec3;

// Adapted from tests/adastra-stock/AdAstraStockStation.java: fixed X offset -768 only.
// Stock in-game civilian exploration craft only. This class has no launch,
// motion, fake-player, passenger, teleport, ticking, hook, or permission code.
// Call only from independently reviewed one-shot disposable seed host.
public final class SpaceStockStation {
    private static final ResourceLocation PAD_ID = ResourceLocation.parse("ad_astra:launch_pad");
    private static final ResourceLocation ROCKET_ID = ResourceLocation.parse("ad_astra:tier_1_rocket");
    private static final ResourceLocation FUEL_ID = ResourceLocation.parse("ad_astra:fuel");
    private static final BlockPos PAD = new BlockPos(-768,65,0);
    private static final Vec3 PARK = new Vec3(-767.5,65.125,.5);
    private SpaceStockStation() {}
    private static void need(boolean yes, String gate) {
        if (!yes) throw new IllegalStateException("TLC_ADASTRA_STATION_REFUSED stage="+gate);
    }
    private static void closed(ServerLevel level) {
        need(level.dimension()==net.minecraft.world.level.Level.OVERWORLD
            && level.getServer().getPlayerList().getPlayers().isEmpty()
            &&level.getForcedChunks().isEmpty(),"scope");
    }
    private static List<Rocket> rockets(ServerLevel level) {
        List<Rocket> list=new ArrayList<>();
        for(Entity e:level.getAllEntities())if(e instanceof Rocket r)list.add(r);
        return list;
    }
    private static BlockPos part(LaunchPadPartProperty p) {
        return PAD.north(p.xOffset()).east(p.yOffset());
    }
    private static BlockState exactPart(LaunchPadBlock pad,LaunchPadPartProperty p) {
        return pad.defaultBlockState().setValue(LaunchPadBlock.PART,p)
            .setValue(LaunchPadBlock.POWERED,false).setValue(LaunchPadBlock.WATERLOGGED,false);
    }
    private static LaunchPadBlock padBlock() {
        Block b=BuiltInRegistries.BLOCK.get(PAD_ID);
        need(b instanceof LaunchPadBlock &&PAD_ID.equals(BuiltInRegistries.BLOCK.getKey(b)),"registry_pad");
        return (LaunchPadBlock)b;
    }
    private static FluidResource resource() {
        Fluid f=BuiltInRegistries.FLUID.get(FUEL_ID);
        need(f!=null&& FUEL_ID.equals(BuiltInRegistries.FLUID.getKey(f)),"registry_fuel");
        return FluidResource.of(f);
    }
    // Must run in a new closed synthetic world, with prior independently verified
    // all-air 15×15×10 witness and safe stone floor. No existing save accepted.
    public static UUID seed(ServerLevel level) {
        closed(level);need(rockets(level).isEmpty(),"existing_rocket");
        LaunchPadBlock pad=padBlock();
        for(int x=-7;x<=7;x++)for(int z=-7;z<=7;z++) {
            BlockPos pos=PAD.offset(x,0,z);
            need(level.hasChunkAt(pos)&&level.getBlockState(pos.below()).is(Blocks.STONE),"floor_chunk");
            for(int y=0;y<=9;y++)need(level.getBlockState(pos.above(y)).isAir(),"clearance");
            need(!level.hasNeighborSignal(pos)&&!level.hasNeighborSignal(pos.below()),"signal");
        }
        need(LaunchPadPartProperty.values().length==9,"pad_layout");
        for(LaunchPadPartProperty p:LaunchPadPartProperty.values())
            need(level.setBlock(part(p),exactPart(pad,p),Block.UPDATE_CLIENTS),"pad_pose");
        checkPad(level);
        EntityType<?> type=BuiltInRegistries.ENTITY_TYPE.get(ROCKET_ID);
        need(ROCKET_ID.equals(BuiltInRegistries.ENTITY_TYPE.getKey(type)),"registry_rocket");
        Entity e=type.create(level);
        need(e instanceof Rocket,"rocket_type");
        Rocket r=(Rocket)e;
        // Exact stock item placement height, but intentionally no fake player;
        // spawn actual stock entity once in seed generation, not in player mode.
        r.setPos(PARK.x,PARK.y,PARK.z);r.setYRot(0);
        need(level.addFreshEntity(r),"entity_add");
        need(r.tier()==1&&!r.isLaunching()&&!r.hasLaunched()&&r.getPassengers().isEmpty(),"park_initial");
        FluidResource fuel=resource();
        var storage=r.fluidContainer();
        long amount=FluidAmounts.toPlatformAmount(3000);
        need(amount>0&&storage.size()==1&&storage.getAmount(0)==0&&storage.isResourceValid(0,fuel)
            &&storage.getLimit(0,fuel)==amount,"tank_initial");
        // Common Storage native API: simulate before exact real insertion.
        need(storage.insert(0,fuel,amount,true)==amount&&storage.getAmount(0)==0,"tank_simulation");
        need(storage.insert(0,fuel,amount,false)==amount&&storage.getAmount(0)==amount
            &&fuel.equals(storage.getResource(0)),"tank_fill");
        // Exact stock TransferUtil.move uses UpdateManager.batch after a real
        // transfer; direct indexed insert alone changes the slot but does not
        // commit the entity-backed storage snapshot. Seed only, NEVER cold.
        UpdateManager.batch(storage);
        need(FluidStorageData.from(storage).equals(ModDataManagers.FLUID_CONTENTS.get(r)),"tank_snapshot");
        verify(level,r.getUUID());
        return r.getUUID();
    }
    // An entity-region load can follow block-chunk load. Only zero bodies
    // may wait; duplicates or a different UUID are immediate refusals.
    public static boolean coldEntityReady(ServerLevel level,UUID expected) {
        closed(level);checkPad(level);
        List<Rocket> list=rockets(level);
        need(list.size()<=1,"rocket_count");
        if(list.isEmpty())return false;
        need(list.getFirst().getUUID().equals(expected),"rocket_identity");
        return true;
    }
    private static void checkPad(ServerLevel level) {
        LaunchPadBlock pad=padBlock();
        for(LaunchPadPartProperty p:LaunchPadPartProperty.values()) {
            BlockPos at=part(p);
            need(level.hasChunkAt(at)&&level.getBlockState(at).equals(exactPart(pad,p))
                && !level.hasNeighborSignal(at)&&!level.hasNeighborSignal(at.below()),"pad_readback");
        }
    }
    // Sample only after actual server tick progression and after cold reboot
    // (no seed again). Caller must require exact identity in a sealed private
    // receipt, exact closed markers, no ticket residual, actual save-stop.
    public static int verify(ServerLevel level,UUID expected) {
        closed(level);checkPad(level);
        List<Rocket> list=rockets(level);
        if(list.size()!=1)System.out.printf("TLC_UNIFIED_CORE_ROCKET_VISIBILITY count=%d identity_lookup=%d entities_loaded=%d entity_ticking=%d%n",
             Math.min(list.size(),2),level.getEntity(expected)!=null?1:0,level.areEntitiesLoaded(new net.minecraft.world.level.ChunkPos(PAD).toLong())?1:0,
             level.isPositionEntityTicking(PAD)?1:0);
        need(list.size()==1,"rocket_count");
        need(level.getEntities((Entity)null,new net.minecraft.world.phys.AABB(-775,65,-7,-760,75,8)).equals(List.of(list.getFirst())),"park_other_entity");
        Rocket r=list.getFirst();
        need(r.getUUID().equals(expected)&&r.tier()==1&&ROCKET_ID.equals(BuiltInRegistries.ENTITY_TYPE.getKey(r.getType()))&&!r.isRemoved(),"rocket_identity");
        need(!r.isLaunching()&&!r.hasLaunched()&&r.getPassengers().isEmpty(),"rocket_launch_or_passenger");
        need(r.position().distanceTo(PARK)<=.05,"rocket_position");
        need(r.getDeltaMovement().length()<=.05,"rocket_motion");
        var tank=r.fluidContainer();long amount=FluidAmounts.toPlatformAmount(3000);
        need(tank.size()==1,"tank_shape");
        need(tank.getAmount(0)==amount,"tank_amount");
        need(resource().equals(tank.getResource(0)),"tank_resource");
        need(FluidStorageData.from(tank).equals(ModDataManagers.FLUID_CONTENTS.get(r)),"tank_snapshot");
        return r.tickCount;
        // Do not require raw launchTicks=-1 across reload: upstream source
        // writes LaunchTicks but reads launchTicks, nonactive countdown flag
        // is the meaningful invariant; never invoke initiateLaunchSequence().
    }
}
