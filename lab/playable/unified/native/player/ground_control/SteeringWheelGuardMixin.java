package fr.tlc.unified.mixin;

import dev.simulated_team.simulated.network.packets.SteeringWheelPacket;
import foundry.veil.api.network.handler.ServerPacketContext;
import fr.tlc.unified.GroundControlAdapter;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Strict exact third-party method; no registry override or packet rewriting. */
@Mixin(value=SteeringWheelPacket.class,remap=false)
abstract class SteeringWheelGuardMixin {
    @Inject(method="handle(Lfoundry/veil/api/network/handler/ServerPacketContext;)V",
        at=@At("HEAD"),cancellable=true,require=1,expect=1,allow=1,remap=false)
    private void tlc$guard(ServerPacketContext context,CallbackInfo ci){
        if(GroundControlAdapter.cancelSteering(context==null?null:context.player(),(SteeringWheelPacket)(Object)this))ci.cancel();
    }
}
