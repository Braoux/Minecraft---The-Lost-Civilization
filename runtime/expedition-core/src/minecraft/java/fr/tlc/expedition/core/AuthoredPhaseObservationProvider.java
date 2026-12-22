package fr.tlc.expedition.core;
import java.util.Objects;
import java.util.Optional;
import java.util.function.BiPredicate;
import java.util.function.Predicate;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.material.FluidState;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.neoforged.neoforge.common.util.FakePlayer;
import static fr.tlc.expedition.core.TrialClock.*;

/** Host constructs explicitly. No events, effects, chunk loads, coordinates or client API. */
public final class AuthoredPhaseObservationProvider implements PhaseObservationNativeAdapter.Provider {
 public record Spec(BlockPos pos,Direction face,BlockState a,BlockState b,BlockState unknown,double reach){
  public Spec {
   pos=Objects.requireNonNull(pos).immutable(); Objects.requireNonNull(face);
   Objects.requireNonNull(a); Objects.requireNonNull(b); Objects.requireNonNull(unknown);
   if(a==b||a==unknown||b==unknown||a.isAir()||b.isAir()||unknown.isAir()||
      !Double.isFinite(reach)||reach<1||reach>6||Math.abs((long)pos.getX())>=29_999_980||Math.abs((long)pos.getZ())>=29_999_980)
    throw new IllegalArgumentException("post specification");
  }
  Optional<Value> value(BlockState s){return s==a?Optional.of(Value.A):s==b?Optional.of(Value.B):s==unknown?Optional.of(Value.UNKNOWN):Optional.empty();}
 }
 private final ServerLevel level;
 private final Spec first,second;
 private final Predicate<ServerPlayer> member;
 private final BiPredicate<ServerPlayer,Post> access;
 public AuthoredPhaseObservationProvider(ServerLevel level,Spec first,Spec second,Predicate<ServerPlayer> member,BiPredicate<ServerPlayer,Post> access){
  this.level=Objects.requireNonNull(level);this.first=Objects.requireNonNull(first);this.second=Objects.requireNonNull(second);
  this.member=Objects.requireNonNull(member);this.access=Objects.requireNonNull(access);
  if(!scoped(level)||first.pos().equals(second.pos())||!insideY(first.pos())||!insideY(second.pos()))throw new IllegalArgumentException("level or posts");
 }
 private boolean insideY(BlockPos p){return p.getY()>=level.getMinBuildHeight()&&p.getY()<level.getMaxBuildHeight();}
 private boolean scoped(ServerLevel scope){return scope==level&&level.getServer().isSameThread()&&level.getServer().getLevel(level.dimension())==level;}
 private boolean tick(ServerLevel scope,long t){return scoped(scope)&&t>=0&&level.getGameTime()==t;}
 private boolean current(ServerPlayer p){return p!=null&&!(p instanceof FakePlayer)&&p.serverLevel()==level&&!p.isRemoved()
   &&p.connection!=null&&p.connection.isAcceptingMessages()&&level.getServer().getPlayerList().getPlayer(p.getUUID())==p;}
 @Override public boolean mayParticipate(ServerLevel scope,ServerPlayer p){
  if(!scoped(scope)||!current(p))return false;
  try { if(!member.test(p))return false; } catch(RuntimeException denied){return false;}
  return scoped(scope)&&current(p);
 }
 private boolean allowed(ServerPlayer p,Post post){
  try { return access.test(p,post); } catch(RuntimeException denied){return false;}
 }
 private BlockState read(BlockPos p){
  if(!insideY(p))return null;
  var c=level.getChunkSource().getChunkNow(p.getX()>>4,p.getZ()>>4);
  return c==null?null:c.getBlockState(p);
 }
 @Override public Optional<Frame> frame(ServerLevel scope,long t){
  if(!tick(scope,t))return Optional.empty();
  var a=first.value(read(first.pos())); var b=second.value(read(second.pos()));
  return tick(scope,t)&&a.isPresent()&&b.isPresent()?Optional.of(new Frame(t,a.get(),b.get())):Optional.empty();
 }
 private static boolean finite(Vec3 p){return Double.isFinite(p.x)&&Double.isFinite(p.y)&&Double.isFinite(p.z);}
 private boolean visible(ServerPlayer p,Spec spec){
  return visibleFrom(p.getEyePosition(),p.getViewVector(1f),spec,CollisionContext.of(p));
 }
 /** Package-local geometry seam only, not a local measurement or actor authority. */
 boolean visibleFrom(Vec3 eye,Vec3 aim,Spec spec,CollisionContext collision){
  if(!scoped(level)||eye==null||aim==null||spec==null||collision==null)return false;
  if(!finite(eye)||!finite(aim)||eye.distanceToSqr(Vec3.atCenterOf(spec.pos()))>Math.pow(spec.reach()+1,2)
     ||Math.abs(aim.lengthSqr()-1)>1e-4)return false;
  Vec3 end=eye.add(aim.scale(spec.reach()));
  final int x0=(int)Math.floor(Math.min(eye.x,end.x))-2,x1=(int)Math.floor(Math.max(eye.x,end.x))+2;
  final int z0=(int)Math.floor(Math.min(eye.z,end.z))-2,z1=(int)Math.floor(Math.max(eye.z,end.z))+2;
  final int y0=(int)Math.floor(Math.min(eye.y,end.y))-2,y1=(int)Math.floor(Math.max(eye.y,end.y))+2;
  // Refuse the whole ray if any corridor+neighbor chunk is absent; the view cannot load on demand.
  for(int x=x0>>4;x<=x1>>4;x++)for(int z=z0>>4;z<=z1>>4;z++)if(level.getChunkSource().getChunkNow(x,z)==null)return false;
  BlockGetter view=new BlockGetter(){
   public int getHeight(){return level.getHeight();}
   public int getMinBuildHeight(){return level.getMinBuildHeight();}
   public BlockEntity getBlockEntity(BlockPos pos){throw new IllegalStateException("block-entity dependent geometry unsupported");}
   public BlockState getBlockState(BlockPos pos){
    if(pos.getX()<x0||pos.getX()>x1||pos.getY()<y0||pos.getY()>y1||pos.getZ()<z0||pos.getZ()>z1)throw new IllegalStateException("ray outside read envelope");
    var s=read(pos);if(s==null)throw new IllegalStateException("unavailable ray cell");return s;
   }
   public FluidState getFluidState(BlockPos pos){return getBlockState(pos).getFluidState();}
  };
  try {
   var hit=view.clip(new ClipContext(eye,end,ClipContext.Block.OUTLINE,ClipContext.Fluid.NONE,collision));
   return hit.getType()==HitResult.Type.BLOCK&&!hit.isInside()&&hit.getBlockPos().equals(spec.pos())&&hit.getDirection()==spec.face();
  }catch(RuntimeException unavailable){return false;}
 }
 @Override public Optional<Value> localMeasurement(ServerLevel scope,ServerPlayer p,Post post,long t){
  if(post==null||!tick(scope,t)||!mayParticipate(scope,p)||!allowed(p,post)||!tick(scope,t)||!current(p))return Optional.empty();
  var spec=post==Post.FIRST?first:second;
  if(!visible(p,spec)||!tick(scope,t)||!current(p))return Optional.empty();
  var state=read(spec.pos());
  // Authenticated and locally visible mismatch is an observed UNKNOWN, not a phase-qualified value.
  // An inaccessible/unloaded cell still returns empty, so an invalid attempt cannot erase an offer.
  return state==null?Optional.empty():Optional.of(spec.value(state).orElse(Value.UNKNOWN));
 }
}
