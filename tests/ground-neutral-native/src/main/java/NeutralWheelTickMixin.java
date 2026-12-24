package fr.tlc.playlab.mixin;

import dev.simulated_team.simulated.content.blocks.steering_wheel.SteeringWheelBlockEntity;
import fr.tlc.playlab.NeutralTrace;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(value=SteeringWheelBlockEntity.class,remap=false)
abstract class NeutralWheelTickMixin {
    @Inject(method="tick()V",at=@At("HEAD"),require=1,expect=1,allow=1,remap=false)
    private void tlc$start(CallbackInfo ci){NeutralTrace.wheelHead(this);}
    @Inject(method="tick()V",at=@At("RETURN"),require=1,expect=1,allow=1,remap=false)
    private void tlc$end(CallbackInfo ci){NeutralTrace.wheelReturn(this);}
    @Inject(method="updateTargetAngle(F)V",at=@At("HEAD"),require=1,expect=1,allow=1,remap=false)
    private void tlc$updateStart(float angle,CallbackInfo ci){NeutralTrace.updateHead(this,angle);}
    // The pinned method has five RETURN instructions; observe all, never cancel.
    @Inject(method="updateTargetAngle(F)V",at=@At("RETURN"),require=5,expect=5,allow=5,remap=false)
    private void tlc$updateEnd(float angle,CallbackInfo ci){NeutralTrace.updateReturn(this,angle);}
}
