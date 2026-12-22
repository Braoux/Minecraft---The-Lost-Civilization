package fr.tlc.expedition.core;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import static fr.tlc.expedition.core.TrialClock.Post.*;
public final class FramingTest{
 private static int n;
 private static void must(boolean yes){if(!yes)throw new AssertionError("synthetic host mapping");n++;}
 public static void main(String[] args){
  var mutable=new BlockPos.MutableBlockPos(1,2,3);
  var first=new AuthoredPhaseTrialHost.Site(mutable,Direction.EAST);
  mutable.set(9,8,7);
  var second=new AuthoredPhaseTrialHost.Site(new BlockPos(4,5,6),Direction.WEST);
  must(first.position().equals(new BlockPos(1,2,3)));
  must(AuthoredPhaseTrialHost.mapped(first,second,new BlockPos(1,2,3),Direction.EAST).orElseThrow()==FIRST);
  must(AuthoredPhaseTrialHost.mapped(first,second,new BlockPos(4,5,6),Direction.WEST).orElseThrow()==SECOND);
  must(AuthoredPhaseTrialHost.mapped(first,second,new BlockPos(1,2,3),Direction.WEST).isEmpty());
  must(AuthoredPhaseTrialHost.mapped(first,second,new BlockPos(7,8,9),Direction.EAST).isEmpty());
  must(AuthoredPhaseTrialHost.mapped(first,second,new BlockPos(1,2,3),null).isEmpty());
  must(AuthoredPhaseTrialHost.acceptsAttempt(-1,0));
  must(!AuthoredPhaseTrialHost.acceptsAttempt(4,4));
  must(!AuthoredPhaseTrialHost.acceptsAttempt(4,3));
  must(!AuthoredPhaseTrialHost.acceptsAttempt(-1,-1));
  must(AuthoredPhaseTrialHost.acceptsAttempt(4,5));
  must(!AuthoredPhaseTrialHost.acceptsAttempt(Long.MAX_VALUE,Long.MAX_VALUE));
  must(AuthoredPhaseTrialHost.MAX_ACTORS==256);
  System.out.println("TLC_HOST_FRAMING synthetic assertions="+n);
 }
}
