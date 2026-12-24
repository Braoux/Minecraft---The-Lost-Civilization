package fr.tlc.unified;

import java.util.*;
import net.minecraft.server.level.ServerLevel;

/** Shared owner of Sable allocations in the disposable common world.
 * No global clearing, imported region, slot reuse, or foreign-body adoption. */
final class SableLedger {
    private final ServerLevel level;
    private final Map<UUID,Integer> expected=new LinkedHashMap<>();
    private boolean bound,observed;
    SableLedger(ServerLevel level){this.level=level;}
    private static void must(boolean v){if(!v)throw new IllegalStateException("Sable ledger guard");}
    private record Snapshot(Map<UUID,Object> bodies,BitSet slots){}
    private Snapshot snapshot()throws ReflectiveOperationException{
        must(level.getServer().isSameThread()&&level.players().isEmpty()&&level.getServer().getPlayerList().getPlayers().isEmpty());
        var c=GroundWitness.container(level);
        var bodies=new LinkedHashMap<UUID,Object>();
        for(Object b:c.bodies()){
            must(b!=null&&GroundWitness.call(b,"getLevel")==level);
            Object key=GroundWitness.call(b,"getUniqueId");
            must(key instanceof UUID&&bodies.put((UUID)key,b)==null);
        }
        BitSet slots=(BitSet)c.occupied().clone();
        must(slots.cardinality()==bodies.size());
        return new Snapshot(bodies,slots);
    }
    private BitSet slots(){
        BitSet b=new BitSet();
        for(int slot:expected.values()){must(slot>=0&&slot<1_048_576&&!b.get(slot));b.set(slot);}
        return b;
    }
    void initialize()throws ReflectiveOperationException{
        must(!bound&&expected.isEmpty());
        Snapshot s=snapshot();must(s.bodies.isEmpty()&&s.slots.isEmpty());bound=true;observed=true;
    }
    void bind(UUID id,int slot){
        must(!observed&&id!=null&&slot>=0&&slot<1_048_576&&!expected.containsKey(id)&&!expected.containsValue(slot));
        expected.put(id,slot);bound=true;
        // Cold identities are checked only after native entity/chunk readiness.
    }
    private Snapshot verified()throws ReflectiveOperationException{
        must(bound);Snapshot s=snapshot();observed=true;
        must(s.bodies.keySet().equals(expected.keySet())&&s.slots.equals(slots()));return s;
    }
    void verify()throws ReflectiveOperationException{verified();}
    int register(Object body)throws ReflectiveOperationException{
        must(bound&&body!=null&&GroundWitness.call(body,"getLevel")==level);
        UUID id=(UUID)GroundWitness.call(body,"getUniqueId");must(id!=null&&!expected.containsKey(id));
        Snapshot after=snapshot();
        Set<UUID> ids=new HashSet<>(expected.keySet());ids.add(id);
        BitSet previous=slots(),missing=(BitSet)previous.clone();missing.andNot(after.slots);
        BitSet added=(BitSet)after.slots.clone();added.andNot(previous);
        must(after.bodies.keySet().equals(ids)&&after.bodies.get(id)==body&&missing.isEmpty()&&added.cardinality()==1);
        int slot=added.nextSetBit(0);expected.put(id,slot);verified();return slot;
    }
    Object body(UUID id)throws ReflectiveOperationException{
        Snapshot s=verified();must(expected.containsKey(id)&&s.bodies.containsKey(id));return s.bodies.get(id);
    }
}
