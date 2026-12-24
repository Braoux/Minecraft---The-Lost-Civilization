package fr.tlc.unified;

import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/** Explicitly requested safety recovery, not a station result. No independently
 * registered handler or source lock change. Only bound owner invokes this.
 * Envelope excludes all eight other stocked stations and every other world. */
final class EmergencyEscape {
    private static final AABB ENVELOPE=new AABB(-512,-64,-512,512,320,512);
    enum Result { NOT_REQUESTED, BLOCKED, TRANSFERRED, FAILED }
    private EmergencyEscape(){}
    static boolean insideEnvelope(ServerPlayer p){return TransitSafety.inside(ENVELOPE,p.getBoundingBox());}
    static Result request(ServerLevel level,ServerPlayer p,boolean ownerHubReady){
        if(!p.isShiftKeyDown())return Result.NOT_REQUESTED;
        if(!ownerHubReady||!insideEnvelope(p)||!TransitSafety.auth(level,p)||!p.connection.isAcceptingMessages()
            ||!p.getOffhandItem().isEmpty())return Result.BLOCKED;
        var target=TransitSafety.Point.HUB;
        Vec3 at=target.center(),delta=at.subtract(p.position());
        if(!TransitSafety.safe(level,target,p,p.getBoundingBox().move(delta.x,delta.y,delta.z)))return Result.BLOCKED;
        p.teleportTo(level,at.x,at.y,at.z,180f,0f);
        if(p.position().distanceToSqr(at)>1e-12||!TransitSafety.safe(level,target,p,p.getBoundingBox())){
            // Isolate only this real actor, never halt unrelated players or alter fixtures.
            p.connection.disconnect(Component.literal("Retour de secours non vérifié."));
            return Result.FAILED;
        }
        p.setDeltaMovement(Vec3.ZERO);
        p.resetFallDistance();
        return Result.TRANSFERRED;
    }
}
