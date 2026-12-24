package fr.tlc.playlab.mixin;

import dev.ryanhcode.offroad.content.blocks.wheel_mount.WheelMountBlockEntity;
import fr.tlc.playlab.NeutralTrace;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(value=WheelMountBlockEntity.class,remap=false)
abstract class NeutralFrontSignalMixin {
    // Exact pinned method has client and server return paths; both observed.
    @Inject(method="getSteeringSignal()I",at=@At("RETURN"),require=2,expect=2,allow=2,remap=false)
    private void tlc$naturalSignal(CallbackInfoReturnable<Integer> cir){NeutralTrace.frontReturn(this,cir.getReturnValue());}
}
