package fr.tlc.unified;

import java.lang.reflect.Field;
import net.minecraft.server.level.ServerPlayer;
import immersive_aircraft.cobalt.network.Message;
import immersive_aircraft.network.c2s.PilotInputMessage;
import immersive_aircraft.network.c2s.EnginePowerMessage;
import immersive_aircraft.network.c2s.SeatChangeMessage;
import immersive_aircraft.network.c2s.InventoryRequest;
import immersive_aircraft.network.c2s.CommandMessage;
import dev.simulated_team.simulated.network.packets.SteeringWheelPacket;
import com.maxenonyme.highseas.gui.EngineTogglePayload;
import com.maxenonyme.highseas.helm.HelmInputPayload;
import com.maxenonyme.highseas.helm.ThrottleCapPayload;
import com.maxenonyme.highseas.helm.HelmReleasePayload;

/**
 * Read-only exact pinned native packet predicates; caller is the reviewed
 * owner-owned main-thread interception, BEFORE any native handler executes.
 * This class does not register, invoke, synthesize, modify, or emit a packet.
 * No general "allow mod namespace" fallback. Unknown exact types deny.
 */
final class NativeVehiclePayloadGate {
    private NativeVehiclePayloadGate(){}
    private static Field field(Class<?> cls,String name,Class<?> type)throws ReflectiveOperationException{
        Field f=cls.getDeclaredField(name);
        if(f.getType()!=type||!java.lang.reflect.Modifier.isFinal(f.getModifiers())||!f.trySetAccessible())
            throw new IllegalStateException("pinned field refused");
        return f;
    }
    // IA 1.7.0 registers these through NetworkHandler.handleDefault(Message,ServerPlayer).
    // Only read immutable exact named fields. No interpolation or value rewriting.
    static boolean aircraft(VehicleInteractionPolicy policy,ServerPlayer p,Message msg){
        if(policy==null||p==null||msg==null)return false;
        try{
            Class<?> type=msg.getClass();
            if(type==PilotInputMessage.class)
                return policy.aircraftPilotInput(p,field(type,"vehicleId",int.class).getInt(msg),field(type,"x",float.class).getFloat(msg),
                    field(type,"y",float.class).getFloat(msg),field(type,"z",float.class).getFloat(msg));
            if(type==EnginePowerMessage.class)return policy.aircraftEnginePower(p,field(type,"engineTarget",float.class).getFloat(msg));
            if(type==SeatChangeMessage.class)return policy.aircraftSeatChange(p,field(type,"vehicleId",int.class).getInt(msg),field(type,"seat",int.class).getInt(msg));
            if(type==InventoryRequest.class)return policy.aircraftInventoryRead(p,field(type,"vehicleId",int.class).getInt(msg));
            if(type==CommandMessage.class){
                if(field(type,"key",CommandMessage.Key.class).get(msg)!=CommandMessage.Key.DISMOUNT)return false;
                return policy.aircraftDismount(p,field(type,"fx",double.class).getDouble(msg),field(type,"fy",double.class).getDouble(msg),field(type,"fz",double.class).getDouble(msg));
            }
            // Collision/damage, boost, fire, unexpected/s2c-in-wrong-direction all deny.
            return false;
        }catch(ReflectiveOperationException|RuntimeException failure){return false;}
    }
    static boolean steering(VehicleInteractionPolicy policy,ServerPlayer p,SteeringWheelPacket msg){
        return policy!=null&&p!=null&&msg!=null&&policy.groundSteeringInput(p,msg.pos(),msg.targetAngle(),msg.shouldStop());
    }
    static boolean boatToggle(VehicleInteractionPolicy policy,ServerPlayer p,EngineTogglePayload msg){
        return policy!=null&&p!=null&&msg!=null&&policy.navalEngineToggle(p,msg.pos());
    }
    static boolean boatInput(VehicleInteractionPolicy policy,ServerPlayer p,HelmInputPayload msg){
        return policy!=null&&p!=null&&msg!=null&&policy.navalHelmInput(p,msg.engine(),msg.keys());
    }
    static boolean boatThrottle(VehicleInteractionPolicy policy,ServerPlayer p,ThrottleCapPayload msg){
        return policy!=null&&p!=null&&msg!=null&&policy.navalThrottleCap(p,msg.engine(),msg.cap());
    }
    static boolean boatRelease(VehicleInteractionPolicy policy,ServerPlayer p,HelmReleasePayload msg){
        return policy!=null&&p!=null&&msg!=null&&policy.navalRelease(p);
    }
}
