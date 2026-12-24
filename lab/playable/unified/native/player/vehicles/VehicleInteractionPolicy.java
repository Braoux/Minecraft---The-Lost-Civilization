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
import com.simibubi.create.content.contraptions.actors.seat.SeatEntity;
import dev.ryanhcode.sable.Sable;
import dev.ryanhcode.sable.sublevel.SubLevel;
import dev.ryanhcode.sable.sublevel.ServerSubLevel;
import dev.simulated_team.simulated.content.blocks.portable_engine.PortableEngineBlockEntity;
import dev.simulated_team.simulated.content.blocks.steering_wheel.SteeringWheelBlockEntity;
import immersive_aircraft.entity.VehicleEntity;
import immersive_aircraft.entity.EngineVehicle;
import com.maxenonyme.highseas.block.entity.BoatEngineBlockEntity;
import com.maxenonyme.highseas.gui.BoatEngineMenu;
import com.maxenonyme.highseas.helm.HelmSeatEntity;

/**
 * Read-only candidate for the one common authenticated owner to consult.
 * No event, packet registration, packet emission, native action invocation,
 * owner allocation, teleport, seat spawning, item transfer or reset.
 * Admission is false until the owner has independently qualified the landing,
 * exact stock receipt, same-path player host, relevant incoming native packet
 * hooks, menus and bounded motion/exit supervision. A true result only permits
 * the ordinary native interaction to continue, never proves its outcome.
 */
final class VehicleInteractionPolicy {
    enum Vehicle { GROUND, CIVIL_BIPLANE, CIVIL_AIRSHIP, NAVAL }
    enum BlockAction { DENY, GROUND_CHEST, GROUND_SEAT, GROUND_FUEL, GROUND_BRAKE, GROUND_STEERING, NAVAL_MENU, NAVAL_HELM }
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
    }
    private final ServerLevel level;
    private final Owner owner;
    private static final UUID ZERO=new UUID(0,0);
    private static final AABB GROUND=new AABB(746,-60,-52,791,-40,53);
    private static final AABB CIVIL=new AABB(3968,64,-128,4225,180,129);
    private static final AABB NAVAL=new AABB(751,-59,-1045,785,-40,-1002);
    private static final BlockPos GROUND_CHEST=new BlockPos(788,-58,34);
    private static final BlockPos DRIVER=new BlockPos(1,3,1),ENGINE=new BlockPos(0,0,1),BRAKE=new BlockPos(1,3,3),WHEEL=new BlockPos(1,3,0);
    // Naval source O+(-7,4,4) relative to anchor O+(-9,3,-3).
    private static final BlockPos BOAT_ENGINE=new BlockPos(2,1,7);
    VehicleInteractionPolicy(ServerLevel level,Owner owner){this.level=level;this.owner=owner;}
    private static boolean finite(Vec3 v){return v!=null&&Double.isFinite(v.x)&&Double.isFinite(v.y)&&Double.isFinite(v.z);}
    private static boolean finite(AABB a){return a!=null&&Double.isFinite(a.minX)&&Double.isFinite(a.minY)&&Double.isFinite(a.minZ)&&Double.isFinite(a.maxX)&&Double.isFinite(a.maxY)&&Double.isFinite(a.maxZ)&&a.minX<a.maxX&&a.minY<a.maxY&&a.minZ<a.maxZ;}
    private static boolean contains(AABB outer,AABB a){return finite(a)&&a.minX>=outer.minX&&a.minY>=outer.minY&&a.minZ>=outer.minZ&&a.maxX<=outer.maxX&&a.maxY<=outer.maxY&&a.maxZ<=outer.maxZ;}
    private static AABB bounds(Vehicle k){return k==Vehicle.GROUND?GROUND:k==Vehicle.NAVAL?NAVAL:CIVIL;}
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
            ||!owner.landingQualified(kind)||!owner.nativePacketHooksReady(kind)||!owner.motionEnvelopeReady(kind))return false;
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
    private boolean brakes(ServerSubLevel rig){
        for(int x:new int[]{0,2})for(int z:new int[]{-2,2})
            if(level.getSignal(mapped(rig,new BlockPos(x,1,z)),net.minecraft.core.Direction.UP)!=15)return false;
        return true;
    }
    private boolean seatedDriver(ServerPlayer p,ServerSubLevel rig){
        if(!(p.getVehicle() instanceof SeatEntity seat)||seat.isRemoved()||seat.level()!=level||!seat.getPassengers().contains(p))return false;
        return Sable.HELPER.getContaining(seat)==rig&&Sable.HELPER.getVehicleSubLevel(p)==rig&&seat.blockPosition().equals(mapped(rig,DRIVER));
    }
    private PortableEngineBlockEntity engine(ServerSubLevel rig){
        BlockPos at=mapped(rig,ENGINE);
        if(!state(at,"simulated:white_portable_engine[facing=east]")||!(level.getBlockEntity(at) instanceof PortableEngineBlockEntity e)
            ||e.isCurrentFuelInfinite()||e.isSuperHeated())return null;
        return e;
    }
    private boolean emptyEngine(ServerSubLevel rig){
        var e=engine(rig);if(e==null||e.getCurrentBurnTime()!=0)return false;
        var inv=level.getCapability(Capabilities.ItemHandler.BLOCK,mapped(rig,ENGINE),null);
        if(inv==null||inv.getSlots()!=1)return false;
        return inv.getStackInSlot(0).isEmpty();
    }
    private boolean oneCoalEngine(ServerSubLevel rig){
        var e=engine(rig);if(e==null)return false;
        var inv=level.getCapability(Capabilities.ItemHandler.BLOCK,mapped(rig,ENGINE),null);
        if(inv==null||inv.getSlots()!=1)return false;
        ItemStack fuel=inv.getStackInSlot(0);
        return (fuel.isEmpty()||stockCoal(fuel,1))&&(e.getCurrentBurnTime()>0||stockCoal(fuel,1));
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
    private Vehicle aircraftKind(Entity e){
        if(e==null)return null;
        String id=BuiltInRegistries.ENTITY_TYPE.getKey(e.getType()).toString();
        String cls=e.getClass().getName();
        if(id.equals("immersive_aircraft:biplane")&&cls.equals("immersive_aircraft.entity.BiplaneEntity"))return Vehicle.CIVIL_BIPLANE;
        if(id.equals("immersive_aircraft:airship")&&cls.equals("immersive_aircraft.entity.AirshipEntity"))return Vehicle.CIVIL_AIRSHIP;
        return null;
    }
    private Vehicle aircraft(ServerPlayer p,Entity e){
        Vehicle k=aircraftKind(e);
        if(k==null||!actor(p,k)||e.level()!=level||!e.isAlive()||e.isRemoved()||!e.getUUID().equals(owner.stockId(k))
            ||level.getEntity(e.getUUID())!=e||!contains(CIVIL,e.getBoundingBox()))return null;
        return k;
    }
    boolean aircraftMount(ServerPlayer p,Entity e,InteractionHand hand){
        try{
            var k=aircraft(p,e);if(k==null||hand!=InteractionHand.MAIN_HAND||!emptyHands(p)||p.isSecondaryUseActive()||p.isPassenger()||!p.onGround()
                ||!e.getPassengers().isEmpty()||e.isPassenger()||!e.onGround()||!finite(e.getDeltaMovement())||e.getDeltaMovement().length()>.03)return false;
            return e instanceof VehicleEntity vehicle&&Float.isFinite(vehicle.getHealth())&&vehicle.getHealth()==1f
                &&vehicle.getPassengerSpace()==(k==Vehicle.CIVIL_BIPLANE?1:2)
                &&e.getBoundingBox().distanceToSqr(p.getEyePosition())<=16;
        }catch(RuntimeException refused){return false;}
    }
    private boolean aircraftPilot(ServerPlayer p,VehicleEntity e){
        return aircraft(p,e)!=null&&p.getVehicle()==e&&e.getControllingPassenger()==p&&emptyHands(p);
    }
    boolean aircraftPilotInput(ServerPlayer p,int entityId,float x,float y,float z){
        try{return p!=null&&p.getVehicle() instanceof VehicleEntity e&&e.getId()==entityId&&aircraftPilot(p,e)&&VehicleInputBounds.unit(x)&&VehicleInputBounds.unit(y)&&VehicleInputBounds.unit(z);}
        catch(RuntimeException refused){return false;}
    }
    boolean aircraftEnginePower(ServerPlayer p,float power){
        try{return p!=null&&p.getVehicle() instanceof EngineVehicle e&&aircraftPilot(p,e)&&VehicleInputBounds.throttle(power);}
        catch(RuntimeException refused){return false;}
    }
    boolean aircraftSeatChange(ServerPlayer p,int entityId,int seat){
        try{return p!=null&&p.getVehicle() instanceof VehicleEntity e&&aircraft(p,e)==Vehicle.CIVIL_AIRSHIP&&e.getId()==entityId
            &&seat>=0&&seat<2&&e.getPassengerInSeat(seat)==null;}
        catch(RuntimeException refused){return false;}
    }
    boolean aircraftInventoryRead(ServerPlayer p,int entityId){
        try{
            if(level==null||p==null||!level.getServer().isSameThread()||!owner.live(level))return false;
            Entity e=level.getEntity(entityId);
            return aircraft(p,e)!=null&&(p.getVehicle()==e||e.getBoundingBox().distanceToSqr(p.getEyePosition())<=16);
        }catch(RuntimeException refused){return false;}
    }
    // Native DISMOUNT message includes a client velocity; only a genuinely
    // stopped grounded pilot and small agreement with server motion may pass.
    // The owner must independently check the dry dismount envelope.
    boolean aircraftDismount(ServerPlayer p,double x,double y,double z){
        try{
            if(p==null||!(p.getVehicle() instanceof EngineVehicle e))return false;
            Vehicle kind=aircraft(p,e);if(kind==null||!owner.safeDismount(kind,p)||!e.onGround()||!finite(e.getDeltaMovement())
                ||!VehicleInputBounds.throttle(e.getEngineTarget())||(kind==Vehicle.CIVIL_BIPLANE&&e.getEngineTarget()>.01))return false;
            Vec3 motion=e.getDeltaMovement();
            return VehicleInputBounds.stoppedDismount(x,y,z,motion.x,motion.y,motion.z);
        }catch(RuntimeException refused){return false;}
    }
    private BoatEngineBlockEntity boatEngine(ServerPlayer p,BlockPos pos){
        if(!actor(p,Vehicle.NAVAL))return null;
        var rig=body(Vehicle.NAVAL,pos);
        if(rig==null||!pos.equals(mapped(rig,BOAT_ENGINE))||!state(pos,"create_high_seas:boat_engine[facing=north,powered=false]")
            ||!(level.getBlockEntity(pos) instanceof BoatEngineBlockEntity engine)||!near(p,pos,rig,null))return null;
        return engine;
    }
    BlockAction navalClick(ServerPlayer p,InteractionHand hand,BlockHitResult hit){
        try{
            if(hand!=InteractionHand.MAIN_HAND||hit==null||!emptyHands(p)||p.isPassenger())return BlockAction.DENY;
            BlockPos pos=hit.getBlockPos();var e=boatEngine(p,pos);if(e==null||e.hasDriver()||!e.hasFuel()||!stockCoal(e.fuel(),8)
                ||!near(p,pos,body(Vehicle.NAVAL,pos),hit))return BlockAction.DENY;
            if(p.isSecondaryUseActive())return owner.menuGuardReady(Vehicle.NAVAL)?BlockAction.NAVAL_MENU:BlockAction.DENY;
            return e.isEnabled()?BlockAction.NAVAL_HELM:BlockAction.DENY;
        }catch(RuntimeException refused){return BlockAction.DENY;}
    }
    boolean navalEngineToggle(ServerPlayer p,BlockPos pos){
        try{
            var e=boatEngine(p,pos);
            return e!=null&&owner.menuGuardReady(Vehicle.NAVAL)&&p.containerMenu instanceof BoatEngineMenu menu&&menu.pos.equals(pos)
                &&!p.isPassenger()&&!e.hasDriver()&&e.hasFuel()&&stockCoal(e.fuel(),8);
        }catch(RuntimeException refused){return false;}
    }
    private boolean nativeBoatDriver(BoatEngineBlockEntity engine,ServerPlayer p,HelmSeatEntity seat){
        // The pinned HighSeas driverId is private and not exposed via a getter.
        // Read exact field only, requiring both native identities to agree.
        try{
            var f=BoatEngineBlockEntity.class.getDeclaredField("driverId");
            if(f.getType()!=UUID.class||java.lang.reflect.Modifier.isStatic(f.getModifiers())||!f.trySetAccessible())return false;
            return p.getUUID().equals(f.get(engine))&&seat.getControllingPassenger()==p&&seat.getPassengers().size()==1;
        }catch(ReflectiveOperationException|RuntimeException refused){return false;}
    }
    boolean navalHelmInput(ServerPlayer p,BlockPos pos,byte keys){
        try{
            var e=boatEngine(p,pos);var rig=e==null?null:body(Vehicle.NAVAL,pos);
            return e!=null&&e.isEnabled()&&e.hasDriver()&&rig!=null&&VehicleInputBounds.helmMask(keys)&&p.getVehicle() instanceof HelmSeatEntity seat
                &&nativeBoatDriver(e,p,seat)&&seat.getEnginePos().equals(pos)&&Sable.HELPER.getContaining(seat)==rig&&Sable.HELPER.getVehicleSubLevel(p)==rig;
        }catch(RuntimeException refused){return false;}
    }
    boolean navalThrottleCap(ServerPlayer p,BlockPos pos,int cap){
        return VehicleInputBounds.throttleCap(cap)&&navalHelmInput(p,pos,(byte)0);
    }
    boolean navalRelease(ServerPlayer p){
        try{
            if(p==null||!(p.getVehicle() instanceof HelmSeatEntity seat)||!owner.safeDismount(Vehicle.NAVAL,p))return false;
            BlockPos pos=seat.getEnginePos();var e=boatEngine(p,pos);var rig=e==null?null:body(Vehicle.NAVAL,pos);
            return rig!=null&&e.hasDriver()&&nativeBoatDriver(e,p,seat)&&Sable.HELPER.getContaining(seat)==rig&&Sable.HELPER.getVehicleSubLevel(p)==rig;
        }catch(RuntimeException refused){return false;}
    }
}
