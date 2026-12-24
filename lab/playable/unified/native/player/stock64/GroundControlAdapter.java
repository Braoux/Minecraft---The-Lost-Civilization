package fr.tlc.unified;

import java.util.UUID;
import java.util.Optional;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import dev.ryanhcode.sable.Sable;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import dev.simulated_team.simulated.network.packets.SteeringWheelPacket;

/** Alternate #624 owner only. A route receipt owns one operator, never the clicked target.
 * Source locks deliberately false; no property-only activation. Proof flags must be
 * reviewed separately after real menu, vanilla exit, native handler and motion tests.
 * No synthetic clicks, packet sending, world edits, item transfer or forced reset.
 */
public final class GroundControlAdapter implements Ground64InteractionPolicy.Owner {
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
    }
    private static volatile GroundControlAdapter current;
    private final ServerLevel level;
    private final Scope scope;
    private final Ground64InteractionPolicy policy;
    private UUID operator;
    private boolean stale;
    GroundControlAdapter(ServerLevel l,Scope s){level=l;scope=s;policy=new Ground64InteractionPolicy(l,this);}
    void bind(){
        if(!level.getServer().isSameThread()||current!=null)throw new IllegalStateException("ground scope");
        current=this;
    }
    void invalidate(){stale=true;operator=null;}
    void close(){
        invalidate();
        if(current==this)current=null;
    }
    void arrival(ServerPlayer p){
        if(!GROUND_CONTROLS_ACTIVE||stale||operator!=null||!scope.live()||!scope.admitted(p)
            ||!scope.initialStockReady()||!scope.exclusivelyInGround(p)||scope.groundId()==null)return;
        // Exact successful stock transit callback, not arbitrary event position.
        operator=p.getUUID();
    }
    void departure(ServerPlayer p){
        if(operator!=null&&operator.equals(p.getUUID()))operator=null;
    }
    void tick(){
        if(operator==null)return;
        ServerPlayer p=level.getServer().getPlayerList().getPlayer(operator);
        // Lease cannot silently change players or survive a stale/disconnected actor.
        // Leave the native world untouched; do not eject/teleport/reset.
        if(p==null||!scope.admitted(p)||!scope.exclusivelyInGround(p)||!scope.live()){
            stale=true;operator=null;
        }
    }
    Optional<GroundSteeringWitness.Sample> diagnostic(ServerPlayer p){
        if(!GROUND_CONTROLS_ACTIVE||!live(level)||!admitted(p))return Optional.empty();
        return GroundSteeringWitness.read(level,scope.groundId());
    }
    boolean click(PlayerInteractEvent.RightClickBlock event){
        if(!GROUND_CONTROLS_ACTIVE||event.isCanceled()||!(event.getEntity() instanceof ServerPlayer p))return false;
        Ground64InteractionPolicy.BlockAction action=policy.groundClick(p,event.getHand(),event.getHitVec());
        return action==Ground64InteractionPolicy.BlockAction.GROUND_CHEST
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
            return !GROUND_CONTROLS_ACTIVE||!NATIVE_HOOK_PROVEN||!g.level.getServer().isSameThread()
                ||msg==null||!g.policy.groundSteeringInput(p,msg.pos(),msg.targetAngle(),msg.shouldStop());
        }catch(RuntimeException refused){return true;}
    }
    boolean withinAuthorizedGround(ServerPlayer p){
        if(!GROUND_CONTROLS_ACTIVE||!live(level)||!admitted(p))return false;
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
        return GROUND_CONTROLS_ACTIVE&&!stale&&l==level&&scope.live();
    }
    @Override public boolean admitted(ServerPlayer p){
        return operator!=null&&operator.equals(p.getUUID())&&scope.admitted(p)&&scope.exclusivelyInGround(p);
    }
    @Override public UUID stockId(Ground64InteractionPolicy.Vehicle k){return k==Ground64InteractionPolicy.Vehicle.GROUND?scope.groundId():null;}
    @Override public UUID operator(Ground64InteractionPolicy.Vehicle k){return k==Ground64InteractionPolicy.Vehicle.GROUND?operator:null;}
    @Override public boolean landingQualified(Ground64InteractionPolicy.Vehicle k){return k==Ground64InteractionPolicy.Vehicle.GROUND&&operator!=null;}
    @Override public boolean nativePacketHooksReady(Ground64InteractionPolicy.Vehicle k){return k==Ground64InteractionPolicy.Vehicle.GROUND&&NATIVE_HOOK_PROVEN;}
    @Override public boolean menuGuardReady(Ground64InteractionPolicy.Vehicle k){return k==Ground64InteractionPolicy.Vehicle.GROUND&&MENU_PROVEN;}
    @Override public boolean motionEnvelopeReady(Ground64InteractionPolicy.Vehicle k){return k==Ground64InteractionPolicy.Vehicle.GROUND&&MOTION_AND_EXIT_PROVEN;}
    @Override public boolean safeDismount(Ground64InteractionPolicy.Vehicle k,ServerPlayer p){return false;} // no forced/alternate dismount
}
