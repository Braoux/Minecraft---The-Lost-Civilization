package fr.tlc.unified;

import java.util.UUID;
import java.util.Optional;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.minecraft.core.BlockPos;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LeverBlock;
import net.minecraft.world.level.block.entity.ChestBlockEntity;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.BlockState;
import dev.ryanhcode.sable.sublevel.ServerSubLevel;
import java.util.Objects;
import dev.ryanhcode.sable.Sable;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import dev.simulated_team.simulated.network.packets.SteeringWheelPacket;

/** Alternate #624 owner only. A route receipt owns one operator, never the clicked target.
 * Source locks deliberately false; no property-only activation. Proof flags must be
 * reviewed separately after real menu, vanilla exit, native handler and motion tests.
 * No synthetic clicks, packet sending, world edits, item transfer or forced reset.
 */
public final class GroundControlAdapter implements Ground64InteractionPolicy.Owner {
    private static final boolean TARGET_TRIAL_ACTIVE=false;
    private static final boolean GROUND_CONTROLS_ACTIVE=false;
    private static final boolean NATIVE_HOOK_PROVEN=false;
    private static final boolean MENU_PROVEN=false;
    private static final boolean MOTION_AND_EXIT_PROVEN=false;
    interface Scope {
        boolean live();
        boolean admitted(ServerPlayer p);
        boolean initialStockReady();
        boolean exclusivelyInGround(ServerPlayer p);
        UUID groundId();
        void trialFault();
        boolean transformedHooks();
    }
    private static volatile GroundControlAdapter current;
    private final ServerLevel level;
    private final Scope scope;
    private final Ground64InteractionPolicy policy;
    private UUID operator;
    private boolean stale;
    private boolean issued;
    private long releaseTick=-1, brakeTick=-1;
    private static final BlockPos FUEL_CHEST=new BlockPos(788,-58,34),BRAKE=new BlockPos(1,3,3);
    private static final AABB TRIAL_MOTION=new AABB(749,-59,-49,788,-48,50);
    private static boolean enabled(){return GROUND_CONTROLS_ACTIVE||TARGET_TRIAL_ACTIVE;}
    static boolean trialMode(){return TARGET_TRIAL_ACTIVE;}
    GroundControlAdapter(ServerLevel l,Scope s){level=l;scope=s;policy=new Ground64InteractionPolicy(l,this);}
    void bind(){
        if(!level.getServer().isSameThread()||current!=null)throw new IllegalStateException("ground scope");
        current=this;
    }
    void invalidate(){
        if(TARGET_TRIAL_ACTIVE&&issued)try{stopTrialBrake();}catch(RuntimeException ignored){}
        stale=true;operator=null;issued=false;releaseTick=-1;brakeTick=-1;
    }
    void close(){
        invalidate();
        if(current==this)current=null;
    }
    void arrival(ServerPlayer p){
        if(!enabled()||stale||operator!=null||!scope.live()||!scope.admitted(p)
            ||!scope.initialStockReady()||!scope.exclusivelyInGround(p)||scope.groundId()==null)return;
        // Exact successful stock transit callback, not arbitrary event position.
        operator=p.getUUID();
        if(TARGET_TRIAL_ACTIVE){
            ServerSubLevel rig=trialRig();BlockState lever=exactLever(rig);
            if(lever==null||!lever.getValue(BlockStateProperties.POWERED)||!policy.brakes(rig)){operator=null;stale=true;return;}
            try{if(!provisionFuel(p)){operator=null;stale=true;return;}}catch(RuntimeException fault){operator=null;stale=true;scope.trialFault();return;}
            issued=true;
            p.sendSystemMessage(net.minecraft.network.chat.Component.literal("Essai limité : un charbon fourni. Freins automatiques après vingt secondes continues, perte du siège/opérateur ou limite de zone."));
        }
    }
    boolean canEnter(ServerPlayer p){
        return !TARGET_TRIAL_ACTIVE||(operator==null&&!stale&&!issued&&emptyInventory(p));
    }
    void departure(ServerPlayer p){
        if(operator!=null&&operator.equals(p.getUUID())){
            if(TARGET_TRIAL_ACTIVE&&issued){
                ServerSubLevel rig=trialRig();
                if(!stopTrialBrake()||rig==null||!policy.brakes(rig)){scope.trialFault();return;}
            }
            operator=null;issued=false;releaseTick=-1;brakeTick=-1;
        }
    }
    void tick(){
        if(operator==null)return;
        ServerPlayer p=level.getServer().getPlayerList().getPlayer(operator);
        if(TARGET_TRIAL_ACTIVE&&issued){
            try{
                if(!trialTick(p)){scope.trialFault();return;}
                if(p!=null&&!boundedInventory(p)){if(p.containerMenu!=p.inventoryMenu)p.closeContainer();scope.trialFault();return;}
                // On invalid/disconnected lease, retain only the internal
                // safety watcher until all four native brake signals apply.
                if(p==null||!scope.admitted(p)||!scope.exclusivelyInGround(p)||!scope.live()){
                    ServerSubLevel rig=trialRig();
                    if(rig!=null&&policy.brakes(rig)){stale=true;operator=null;issued=false;releaseTick=-1;brakeTick=-1;}
                }
                return;
            }catch(RuntimeException unsafe){scope.trialFault();return;}
        }
        // Lease cannot silently change players or survive a stale/disconnected actor.
        // Leave the native world untouched; do not eject/teleport/reset.
        if(p==null||!scope.admitted(p)||!scope.exclusivelyInGround(p)||!scope.live()){
            stale=true;operator=null;issued=false;releaseTick=-1;brakeTick=-1;
        }
    }
    Optional<GroundSteeringWitness.Sample> diagnostic(ServerPlayer p){
        if(!enabled()||!live(level)||!admitted(p))return Optional.empty();
        return GroundSteeringWitness.read(level,scope.groundId());
    }
    boolean click(PlayerInteractEvent.RightClickBlock event){
        if(!enabled()||event.isCanceled()||!(event.getEntity() instanceof ServerPlayer p))return false;
        Ground64InteractionPolicy.BlockAction action=policy.groundClick(p,event.getHand(),event.getHitVec());
        return (!TARGET_TRIAL_ACTIVE&&action==Ground64InteractionPolicy.BlockAction.GROUND_CHEST)
            ||action==Ground64InteractionPolicy.BlockAction.GROUND_SEAT
            ||action==Ground64InteractionPolicy.BlockAction.GROUND_FUEL
            ||action==Ground64InteractionPolicy.BlockAction.GROUND_BRAKE
            ||action==Ground64InteractionPolicy.BlockAction.GROUND_STEERING;
    }
    /** Called at exact native HEAD before the first state write, on pinned
     * Simulated 1.3.3. True cancels. An unrelated server is not governed.
     * Within attached scope, all nonadmitted/locked/stale requests cancel. */
    public static boolean cancelSteering(ServerPlayer p,SteeringWheelPacket msg){
        GroundControlAdapter g=current;
        if(g==null)return false;
        if(p==null)return true;
        if(p.getServer()!=g.level.getServer())return false;
        try{
            return !enabled()||!g.nativePacketHooksReady(Ground64InteractionPolicy.Vehicle.GROUND)||!g.level.getServer().isSameThread()
                ||msg==null||!g.policy.groundSteeringInput(p,msg.pos(),msg.targetAngle(),msg.shouldStop());
        }catch(RuntimeException refused){return true;}
    }
    boolean withinAuthorizedGround(ServerPlayer p){
        if(!enabled()||!live(level)||!admitted(p))return false;
        try{
            var rig=Sable.HELPER.getContaining(p);
            if(rig!=null&&!scope.groundId().equals(rig.getUniqueId()))return false;
            if(p.isPassenger()){
                var vehicle=Sable.HELPER.getVehicleSubLevel(p);
                if(vehicle==null||!scope.groundId().equals(vehicle.getUniqueId()))return false;
            }
            return scope.exclusivelyInGround(p);
        }catch(RuntimeException refused){return false;}
    }
    static AABB projectedBody(ServerPlayer p){
        try{
            AABB b=p.getBoundingBox();
            if(!finite(b))return null;
            var rig=Sable.HELPER.getContaining(p);
            if(rig==null)return b;
            double x0=Double.POSITIVE_INFINITY,y0=x0,z0=x0,x1=Double.NEGATIVE_INFINITY,y1=x1,z1=x1;
            for(double x:new double[]{b.minX,b.maxX})for(double y:new double[]{b.minY,b.maxY})for(double z:new double[]{b.minZ,b.maxZ}){
                Vec3 w=rig.logicalPose().transformPosition(new Vec3(x,y,z));
                if(!Double.isFinite(w.x)||!Double.isFinite(w.y)||!Double.isFinite(w.z))return null;
                x0=Math.min(x0,w.x);y0=Math.min(y0,w.y);z0=Math.min(z0,w.z);
                x1=Math.max(x1,w.x);y1=Math.max(y1,w.y);z1=Math.max(z1,w.z);
            }
            AABB projected=new AABB(x0,y0,z0,x1,y1,z1);return finite(projected)?projected:null;
        }catch(RuntimeException refused){return null;}
    }
    private static boolean finite(AABB a){
        return a!=null&&Double.isFinite(a.minX)&&Double.isFinite(a.minY)&&Double.isFinite(a.minZ)
            &&Double.isFinite(a.maxX)&&Double.isFinite(a.maxY)&&Double.isFinite(a.maxZ)
            &&a.minX<a.maxX&&a.minY<a.maxY&&a.minZ<a.maxZ;
    }
    @Override public boolean live(ServerLevel l){
        return enabled()&&!stale&&l==level&&scope.live();
    }
    @Override public boolean admitted(ServerPlayer p){
        return operator!=null&&operator.equals(p.getUUID())&&scope.admitted(p)&&scope.exclusivelyInGround(p);
    }
    @Override public UUID stockId(Ground64InteractionPolicy.Vehicle k){return k==Ground64InteractionPolicy.Vehicle.GROUND?scope.groundId():null;}
    @Override public UUID operator(Ground64InteractionPolicy.Vehicle k){return k==Ground64InteractionPolicy.Vehicle.GROUND?operator:null;}
    @Override public boolean landingQualified(Ground64InteractionPolicy.Vehicle k){return k==Ground64InteractionPolicy.Vehicle.GROUND&&operator!=null;}
    @Override public boolean nativePacketHooksReady(Ground64InteractionPolicy.Vehicle k){return k==Ground64InteractionPolicy.Vehicle.GROUND&&(NATIVE_HOOK_PROVEN||(TARGET_TRIAL_ACTIVE&&scope.transformedHooks()));}
    @Override public boolean menuGuardReady(Ground64InteractionPolicy.Vehicle k){return k==Ground64InteractionPolicy.Vehicle.GROUND&&MENU_PROVEN&&!TARGET_TRIAL_ACTIVE;}
    @Override public boolean motionEnvelopeReady(Ground64InteractionPolicy.Vehicle k){return k==Ground64InteractionPolicy.Vehicle.GROUND&&MOTION_AND_EXIT_PROVEN;}
    @Override public boolean motionTrialAllowed(Ground64InteractionPolicy.Vehicle k){
        return TARGET_TRIAL_ACTIVE&&k==Ground64InteractionPolicy.Vehicle.GROUND&&issued&&scope.transformedHooks();
    }
    // Trial only: no chest/menu access. Move exactly one existing stock coal
    // into the empty inventory after the native guarded arrival, never mint.
    private static boolean emptyInventory(ServerPlayer p){
        if(p==null||p.containerMenu!=p.inventoryMenu)return false;
        for(int i=0;i<p.getInventory().getContainerSize();i++)if(!p.getInventory().getItem(i).isEmpty())return false;
        return true;
    }
    private static boolean coal(ItemStack item){return ItemStack.isSameItemSameComponents(item,new ItemStack(Items.COAL));}
    private static boolean boundedInventory(ServerPlayer p){
        if(p==null||p.containerMenu!=p.inventoryMenu)return false;
        int n=0;for(int i=0;i<p.getInventory().getContainerSize();i++){
            ItemStack item=p.getInventory().getItem(i);
            if(!item.isEmpty()){if(!coal(item))return false;n+=item.getCount();}
        }
        return n<=1;
    }
    private boolean provisionFuel(ServerPlayer p){
        if(!TARGET_TRIAL_ACTIVE||!scope.admitted(p)||!scope.exclusivelyInGround(p)||!emptyInventory(p)
            ||!level.getBlockState(FUEL_CHEST).is(Blocks.CHEST)
            ||!(level.getBlockEntity(FUEL_CHEST) instanceof ChestBlockEntity chest)||chest.getContainerSize()!=27)return false;
        int total=0,source=-1;for(int i=0;i<27;i++){
            ItemStack item=chest.getItem(i);if(item.isEmpty())continue;
            if(!coal(item)||item.getCount()<1||item.getCount()>8)return false;
            total+=item.getCount();if(source<0)source=i;
        }
        if(total<1||total>8||source<0||p.getInventory().selected<0||p.getInventory().selected>8)return false;
        ItemStack existing=chest.removeItem(source,1);
        if(!coal(existing)||existing.getCount()!=1)throw new IllegalStateException("trial fuel");
        p.getInventory().setItem(p.getInventory().selected,existing);
        chest.setChanged();p.getInventory().setChanged();
        int remaining=0;for(int i=0;i<27;i++)remaining+=chest.getItem(i).getCount();
        if(remaining!=total-1||!coal(p.getMainHandItem())||p.getMainHandItem().getCount()!=1||!boundedInventory(p))
            throw new IllegalStateException("trial fuel postcondition");
        return true;
    }
    private ServerSubLevel trialRig(){
        UUID id=scope.groundId();if(id==null)return null;
        var container=GroundWitness.container(level);
        if(container.bodies().size()!=container.occupied().cardinality())return null;
        ServerSubLevel result=null;for(Object body:container.bodies()){
            if(!(body instanceof ServerSubLevel rig)||rig.isRemoved()||rig.getLevel()!=level)return null;
            if(id.equals(rig.getUniqueId())){if(result!=null)return null;result=rig;}
        }
        return result;
    }
    private BlockPos brakePos(ServerSubLevel rig){return rig.getPlot().getCenterBlock().offset(BRAKE);}
    private BlockState exactLever(ServerSubLevel rig){
        if(rig==null)return null;BlockPos pos=brakePos(rig);
        if(level.getChunkSource().getChunkNow(pos.getX()>>4,pos.getZ()>>4)==null)return null;
        BlockState state=level.getBlockState(pos);
        if(!state.is(Blocks.LEVER)||state.getValue(LeverBlock.FACE)!=net.minecraft.world.level.block.state.properties.AttachFace.FLOOR
            ||state.getValue(LeverBlock.FACING)!=net.minecraft.core.Direction.NORTH)return null;
        return state;
    }
    private boolean stopTrialBrake(){
        if(!TARGET_TRIAL_ACTIVE||!issued)return true;
        ServerSubLevel rig=trialRig();BlockState state=exactLever(rig);if(state==null)return false;
        BlockPos pos=brakePos(rig);
        // Native server-side safety stop, no fabricated player/packet. Only
        // ever toggle the exact known unpowered brake to powered.
        if(!state.getValue(BlockStateProperties.POWERED)){
            ((LeverBlock)state.getBlock()).pull(state,level,pos,null);
            brakeTick=level.getGameTime();
            System.out.println("TLC_GROUND_TRIAL_BRAKE_APPLIED");
        }
        BlockState observed=exactLever(rig);
        return observed!=null&&observed.getValue(BlockStateProperties.POWERED);
    }
    private boolean trialTick(ServerPlayer p){
        ServerSubLevel rig=trialRig();BlockState lever=exactLever(rig);if(lever==null)return false;
        var box=rig.boundingBox();AABB actual=new AABB(box.minX(),box.minY(),box.minZ(),box.maxX(),box.maxY(),box.maxZ());
        if(!finite(actual))return false;
        boolean actor=p!=null&&scope.admitted(p)&&scope.exclusivelyInGround(p)&&scope.live()&&boundedInventory(p);
        if(lever.getValue(BlockStateProperties.POWERED)){
            if(releaseTick>=0&&brakeTick<0)brakeTick=level.getGameTime();
            releaseTick=-1;
            if(policy.brakes(rig)){brakeTick=-1;return true;}
            // Do not infer native wheel brake state from the lever alone.
            if(brakeTick<0)brakeTick=level.getGameTime();
            return level.getGameTime()-brakeTick<8;
        }
        if(brakeTick>=0)return stopTrialBrake(); // no second release while brakes not observed
        if(releaseTick<0)releaseTick=level.getGameTime();
        boolean within=TransitSafety.inside(TRIAL_MOTION,actual);
        if(!actor||!within||!policy.seatedDriver(p,rig)||level.getGameTime()-releaseTick>=400)
            return stopTrialBrake();
        return true;
    }
    @Override public boolean safeDismount(Ground64InteractionPolicy.Vehicle k,ServerPlayer p){return false;} // no forced/alternate dismount
}
