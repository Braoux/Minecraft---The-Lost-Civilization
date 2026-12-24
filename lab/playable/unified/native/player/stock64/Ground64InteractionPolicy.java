package fr.tlc.unified;

import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Vec3i;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.commands.arguments.blocks.BlockStateParser;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.ChestBlockEntity;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.common.util.FakePlayer;
import com.simibubi.create.content.contraptions.actors.seat.SeatBlock;
import com.simibubi.create.content.kinetics.base.KineticBlockEntity;
import com.simibubi.create.content.kinetics.base.IRotate;
import com.simibubi.create.content.contraptions.actors.seat.SeatEntity;
import dev.ryanhcode.sable.Sable;
import dev.ryanhcode.sable.sublevel.SubLevel;
import dev.ryanhcode.sable.sublevel.ServerSubLevel;
import dev.simulated_team.simulated.content.blocks.portable_engine.PortableEngineBlockEntity;
import dev.simulated_team.simulated.content.blocks.steering_wheel.SteeringWheelBlockEntity;

/**
 * Read-only candidate for the one common authenticated owner to consult.
 * No event, packet registration, packet emission, native action invocation,
 * owner allocation, teleport, seat spawning, item transfer or reset.
 * Admission is false until the owner has independently qualified the landing,
 * exact stock receipt, same-path player host, relevant incoming native packet
 * hooks, menus and bounded motion/exit supervision. A true result only permits
 * the ordinary native interaction to continue, never proves its outcome.
 */
final class Ground64InteractionPolicy {
    enum Vehicle { GROUND }
    enum BlockAction { DENY, GROUND_CHEST, GROUND_SEAT, GROUND_FUEL, GROUND_BRAKE, GROUND_STEERING }
    interface Owner {
        boolean live(ServerLevel level);
        boolean admitted(ServerPlayer player);
        UUID stockId(Vehicle kind); // verified immutable archive identity, never from a clicked target
        UUID operator(Vehicle kind); // explicitly assigned by the common owner, never self-claimed input
        boolean landingQualified(Vehicle kind);
        boolean nativePacketHooksReady(Vehicle kind);
        boolean menuGuardReady(Vehicle kind);
        boolean motionEnvelopeReady(Vehicle kind);
        boolean safeDismount(Vehicle kind,ServerPlayer player);
        boolean motionTrialAllowed(Vehicle kind);
    }
    private final ServerLevel level;
    private final Owner owner;
    private static final UUID ZERO=new UUID(0,0);
    private static final AABB GROUND=new AABB(746,-60,-52,791,-40,53);
    private static final BlockPos GROUND_CHEST=new BlockPos(788,-58,34);
    private static final BlockPos DRIVER=new BlockPos(1,3,1),ENGINE=new BlockPos(0,1,1),BRAKE=new BlockPos(1,3,3),WHEEL=new BlockPos(1,3,0);
    Ground64InteractionPolicy(ServerLevel level,Owner owner){this.level=level;this.owner=owner;}
    private static boolean finite(Vec3 v){return v!=null&&Double.isFinite(v.x)&&Double.isFinite(v.y)&&Double.isFinite(v.z);}
    private static boolean finite(AABB a){return a!=null&&Double.isFinite(a.minX)&&Double.isFinite(a.minY)&&Double.isFinite(a.minZ)&&Double.isFinite(a.maxX)&&Double.isFinite(a.maxY)&&Double.isFinite(a.maxZ)&&a.minX<a.maxX&&a.minY<a.maxY&&a.minZ<a.maxZ;}
    private static boolean contains(AABB outer,AABB a){return finite(a)&&a.minX>=outer.minX&&a.minY>=outer.minY&&a.minZ>=outer.minZ&&a.maxX<=outer.maxX&&a.maxY<=outer.maxY&&a.maxZ<=outer.maxZ;}
    private static AABB bounds(Vehicle k){return GROUND;}
    private static boolean emptyHands(ServerPlayer p){return p.getMainHandItem().isEmpty()&&p.getOffhandItem().isEmpty();}
    private static boolean stockCoal(ItemStack s,int max){return ItemStack.isSameItemSameComponents(s,new ItemStack(Items.COAL))&&s.getCount()>0&&s.getCount()<=max;}
    private boolean actor(ServerPlayer p,Vehicle kind){
        if(level==null||owner==null||p==null||p instanceof FakePlayer||p.level()!=level||!level.dimension().equals(Level.OVERWORLD)
            ||!level.getServer().isSameThread()||!owner.live(level)||!owner.admitted(p)||p.connection==null||!p.connection.isAcceptingMessages()
            ||!p.isAlive()||p.isRemoved()||p.isSpectator()||p.gameMode.getGameModeForPlayer()!=GameType.ADVENTURE)return false;
        var s=level.getServer();var list=s.getPlayerList();var id=owner.stockId(kind);
        if(id==null||ZERO.equals(id)||!p.getUUID().equals(owner.operator(kind))||!p.getUUID().equals(p.getGameProfile().getId())
            ||!s.usesAuthentication()||!s.enforceSecureProfile()||!list.isUsingWhitelist()||!list.isWhiteListed(p.getGameProfile())
            ||list.getPlayer(p.getUUID())!=p||list.getOps().getUserList().length!=0
            ||!owner.landingQualified(kind)||!owner.nativePacketHooksReady(kind)||(!owner.motionEnvelopeReady(kind)&&!owner.motionTrialAllowed(kind)))return false;
        // The owner cannot accidentally map the same stock body to two actions.
        for(Vehicle other:Vehicle.values())if(other!=kind&&id.equals(owner.stockId(other)))return false;
        return contains(bounds(kind),worldBounds(p));
    }
    private AABB worldBounds(Entity e){
        AABB raw=e.getBoundingBox();if(!finite(raw))return null;
        SubLevel containing=Sable.HELPER.getContaining(e);
        if(containing==null)return raw;
        double minX=Double.POSITIVE_INFINITY,minY=minX,minZ=minX,maxX=Double.NEGATIVE_INFINITY,maxY=maxX,maxZ=maxX;
        for(double x:new double[]{raw.minX,raw.maxX})for(double y:new double[]{raw.minY,raw.maxY})for(double z:new double[]{raw.minZ,raw.maxZ}){
            Vec3 v=containing.logicalPose().transformPosition(new Vec3(x,y,z));if(!finite(v))return null;
            minX=Math.min(minX,v.x);minY=Math.min(minY,v.y);minZ=Math.min(minZ,v.z);maxX=Math.max(maxX,v.x);maxY=Math.max(maxY,v.y);maxZ=Math.max(maxZ,v.z);
        }
        return new AABB(minX,minY,minZ,maxX,maxY,maxZ);
    }
    private Vec3 worldEye(ServerPlayer p){
        Vec3 eye=p.getEyePosition();if(!finite(eye))return null;
        SubLevel c=Sable.HELPER.getContaining(p);
        return c==null?eye:c.logicalPose().transformPosition(eye);
    }
    private ServerSubLevel body(Vehicle kind,BlockPos target){
        if(target==null||level.getChunkSource().getChunkNow(target.getX()>>4,target.getZ()>>4)==null)return null;
        SubLevel s=Sable.HELPER.getContaining(level,(Vec3i)target);
        if(!(s instanceof ServerSubLevel rig)||rig.isRemoved()||rig.getLevel()!=level||!owner.stockId(kind).equals(rig.getUniqueId()))return null;
        var b=rig.boundingBox();double x=b.minX(),y=b.minY(),z=b.minZ(),xx=b.maxX(),yy=b.maxY(),zz=b.maxZ();
        if(!(Double.isFinite(x)&&Double.isFinite(y)&&Double.isFinite(z)&&Double.isFinite(xx)&&Double.isFinite(yy)&&Double.isFinite(zz)&&x<xx&&y<yy&&z<zz))return null;
        if(!contains(bounds(kind),new AABB(x,y,z,xx,yy,zz)))return null;
        return rig;
    }
    private BlockPos mapped(ServerSubLevel rig,BlockPos offset){return rig.getPlot().getCenterBlock().offset(offset);}
    private boolean near(ServerPlayer p,BlockPos pos,ServerSubLevel rig,BlockHitResult hit){
        Vec3 local=hit==null?Vec3.atCenterOf(pos):hit.getLocation();
        if(!finite(local)||(hit!=null&&(!hit.getBlockPos().equals(pos)||!new AABB(pos).inflate(.001).contains(local))))return false;
        Vec3 world=rig==null?local:rig.logicalPose().transformPosition(local);Vec3 eye=worldEye(p);
        return finite(world)&&finite(eye)&&world.distanceToSqr(eye)<=16&&p.canInteractWithBlock(pos,0);
    }
    private boolean state(BlockPos pos,String literal){
        try{return level.getBlockState(pos).equals(BlockStateParser.parseForBlock(level.holderLookup(Registries.BLOCK),literal,false).blockState());}
        catch(Exception failure){return false;}
    }
    boolean brakes(ServerSubLevel rig){
        for(int x:new int[]{0,2})for(int z:new int[]{-2,2})
            if(level.getSignal(mapped(rig,new BlockPos(x,1,z)),net.minecraft.core.Direction.UP)!=15)return false;
        return true;
    }
    boolean seatedDriver(ServerPlayer p,ServerSubLevel rig){
        if(!(p.getVehicle() instanceof SeatEntity seat)||seat.isRemoved()||seat.level()!=level||!seat.getPassengers().contains(p))return false;
        return Sable.HELPER.getContaining(seat)==rig&&Sable.HELPER.getVehicleSubLevel(p)==rig&&seat.blockPosition().equals(mapped(rig,DRIVER));
    }
    private PortableEngineBlockEntity engine(ServerSubLevel rig){
        BlockPos at=mapped(rig,ENGINE);
        var actual=level.getBlockState(at);
        if(!actual.hasProperty(BlockStateProperties.LIT))return null;
        boolean lit=actual.getValue(BlockStateProperties.LIT);
        if(!state(at,"simulated:white_portable_engine[facing=east,lit="+lit+"]")||!(level.getBlockEntity(at) instanceof PortableEngineBlockEntity e)
            ||e.isCurrentFuelInfinite()||e.isSuperHeated()||lit!=(e.getCurrentBurnTime()>0))return null;
        return e;
    }
    private boolean emptyEngine(ServerSubLevel rig){
        var e=engine(rig);if(e==null||e.getCurrentBurnTime()!=0)return false;
        var inv=level.getCapability(Capabilities.ItemHandler.BLOCK,mapped(rig,ENGINE),null);
        if(inv==null||inv.getSlots()!=1)return false;
        return inv.getStackInSlot(0).isEmpty();
    }
    private boolean native64StressReady(PortableEngineBlockEntity e){
        // Exact pinned Create 6.0.10 native fields also read by the F proof.
        // No network creation, recalculation, mutation or stress bypass.
        try{
            if(!e.hasNetwork())return false;
            var capacity=KineticBlockEntity.class.getDeclaredField("capacity");
            var stress=KineticBlockEntity.class.getDeclaredField("stress");
            if(capacity.getType()!=float.class||stress.getType()!=float.class
                ||!capacity.trySetAccessible()||!stress.trySetAccessible())return false;
            float cap=capacity.getFloat(e),load=stress.getFloat(e);
            return Float.isFinite(cap)&&Float.isFinite(load)&&cap==2048f&&load==2048f;
        }catch(ReflectiveOperationException|RuntimeException refused){return false;}
    }
    private boolean native64Ready(ServerSubLevel rig,PortableEngineBlockEntity e){
        BlockPos input=mapped(rig,new BlockPos(1,1,1)),axle=mapped(rig,new BlockPos(1,0,2));
        if(!state(input,"create:large_cogwheel[axis=x]")||!state(axle,"create:cogwheel[axis=x]")
            ||!(level.getBlockEntity(input) instanceof KineticBlockEntity i)
            ||!(level.getBlockEntity(axle) instanceof KineticBlockEntity a))return false;
        float speed=e.getGeneratedSpeed();
        if(!IRotate.StressImpact.isEnabled()||!native64StressReady(e)||Math.abs(speed)!=32f||e.getSpeed()!=speed||i.getSpeed()!=speed||a.getSpeed()!=-2f*speed
            ||e.isOverStressed()||i.isOverStressed()||a.isOverStressed())return false;
        for(int x:new int[]{0,2})for(int z:new int[]{-2,2}){
            BlockPos pos=mapped(rig,new BlockPos(x,0,z));
            if(!state(pos,"offroad:wheel_mount[facing="+(x==0?"west":"east")+"]")
                ||!(level.getBlockEntity(pos) instanceof KineticBlockEntity k)||k.isOverStressed()
                ||k.getSpeed()!=(z==2?a.getSpeed():0f))return false;
        }
        return true;
    }
    private boolean oneCoalEngine(ServerSubLevel rig){
        var e=engine(rig);if(e==null)return false;
        var inv=level.getCapability(Capabilities.ItemHandler.BLOCK,mapped(rig,ENGINE),null);
        if(inv==null||inv.getSlots()!=1)return false;
        ItemStack fuel=inv.getStackInSlot(0);
        return (fuel.isEmpty()||stockCoal(fuel,1))&&e.getCurrentBurnTime()>0&&native64Ready(rig,e);
    }
    BlockAction groundClick(ServerPlayer p,InteractionHand hand,BlockHitResult hit){
        try{
            if(hand!=InteractionHand.MAIN_HAND||hit==null||!actor(p,Vehicle.GROUND)||p.isShiftKeyDown()||!p.getOffhandItem().isEmpty())return BlockAction.DENY;
            BlockPos pos=hit.getBlockPos();
            if(pos.equals(GROUND_CHEST)){
                if(!emptyHands(p)||p.isPassenger()||!owner.menuGuardReady(Vehicle.GROUND)||!near(p,pos,null,hit)||!state(pos,"minecraft:chest")
                    ||!(level.getBlockEntity(pos) instanceof ChestBlockEntity chest)||chest.getContainerSize()!=27)return BlockAction.DENY;
                int total=0;for(int n=0;n<27;n++){var i=chest.getItem(n);if(i.isEmpty())continue;if(!stockCoal(i,8))return BlockAction.DENY;total+=i.getCount();}
                return total<=8?BlockAction.GROUND_CHEST:BlockAction.DENY;
            }
            ServerSubLevel rig=body(Vehicle.GROUND,pos);if(rig==null||!near(p,pos,rig,hit))return BlockAction.DENY;
            if(pos.equals(mapped(rig,DRIVER))&&emptyHands(p)&&!p.isPassenger()&&brakes(rig)&&state(pos,"create:white_seat[waterlogged=false]")
                &&!SeatBlock.isSeatOccupied(level,pos)&&!SeatBlock.getLeashed(level,p).isPresent())return BlockAction.GROUND_SEAT;
            if(pos.equals(mapped(rig,ENGINE))&&stockCoal(p.getMainHandItem(),1)&&brakes(rig)&&emptyEngine(rig))return BlockAction.GROUND_FUEL;
            if(pos.equals(mapped(rig,BRAKE))&&emptyHands(p)){
                var actual=level.getBlockState(pos);if(!actual.hasProperty(BlockStateProperties.POWERED))return BlockAction.DENY;
                boolean powered=actual.getValue(BlockStateProperties.POWERED);
                if(state(pos,"minecraft:lever[face=floor,facing=north,powered="+powered+"]")&&(!powered||brakes(rig)&&seatedDriver(p,rig)&&oneCoalEngine(rig)))return BlockAction.GROUND_BRAKE;
            }
            if(pos.equals(mapped(rig,WHEEL))&&emptyHands(p)&&seatedDriver(p,rig)&&state(pos,"simulated:steering_wheel[facing=north,on_floor=true,waterlogged=false]")
                &&level.getBlockEntity(pos) instanceof SteeringWheelBlockEntity)return BlockAction.GROUND_STEERING;
        }catch(RuntimeException refused){}
        return BlockAction.DENY;
    }
    boolean groundSteeringInput(ServerPlayer p,BlockPos pos,float angle,boolean stop){
        try{
            if(!actor(p,Vehicle.GROUND)||!emptyHands(p)||!Float.isFinite(angle))return false;
            ServerSubLevel rig=body(Vehicle.GROUND,pos);
            if(rig==null||!pos.equals(mapped(rig,WHEEL))||!near(p,pos,rig,null)
                ||!state(pos,"simulated:steering_wheel[facing=north,on_floor=true,waterlogged=false]")
                ||!(level.getBlockEntity(pos) instanceof SteeringWheelBlockEntity wheel))return false;
            int limit=wheel.angleInput.getValue();
            return VehicleInputBounds.steering(angle,limit)&&(stop||seatedDriver(p,rig));
        }catch(RuntimeException refused){return false;}
    }
}
