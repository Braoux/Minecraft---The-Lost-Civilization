package fr.tlc.unified;

import com.simibubi.create.content.contraptions.sync.ContraptionInteractionPacket;
import net.minecraft.server.level.ServerPlayer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Exact Create packet head; no replacement packet or synthetic interaction. */
@Mixin(value=ContraptionInteractionPacket.class,remap=false)
abstract class TrainContraptionPacketMixin {
    @Inject(method="handle(Lnet/minecraft/server/level/ServerPlayer;)V",at=@At("HEAD"),cancellable=true,require=1,remap=false)
    private void tlc$guard(ServerPlayer sender,CallbackInfo ci){
        var packet=(ContraptionInteractionPacket)(Object)this;
        if(!TrainInteractionGate.interaction(packet,sender,packet.target(),packet.localPos(),packet.face(),packet.hand()))ci.cancel();
    }
    @Inject(method="handle(Lnet/minecraft/server/level/ServerPlayer;)V",at=@At("RETURN"),require=1,remap=false)
    private void tlc$after(ServerPlayer sender,CallbackInfo ci){
        var packet=(ContraptionInteractionPacket)(Object)this;
        TrainInteractionGate.afterInteraction(packet,sender,packet.target(),packet.localPos());
    }
}
