package fr.tlc.unified;

import com.simibubi.create.content.contraptions.actors.trainControls.ControlsInputPacket;
import net.minecraft.server.level.ServerPlayer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Exact native controls packet owner and bounded real input keys. */
@Mixin(value=ControlsInputPacket.class,remap=false)
abstract class TrainControlsPacketMixin {
    @Inject(method="handle(Lnet/minecraft/server/level/ServerPlayer;)V",at=@At("HEAD"),cancellable=true,require=1,remap=false)
    private void tlc$guard(ServerPlayer sender,CallbackInfo ci){
        var packet=(ControlsInputPacket)(Object)this;
        if(!TrainInteractionGate.input(sender,packet.contraptionEntityId(),packet.controlsPos(),packet.activatedButtons(),packet.press(),packet.stopControlling()))ci.cancel();
    }
}
