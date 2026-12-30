package fr.tlc.expedition.core;
import java.util.Objects;
import java.util.Optional;
import java.util.function.BiPredicate;
import java.util.function.Predicate;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ChunkHolder;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.chunk.LevelChunk;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.material.FluidState;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.neoforged.neoforge.common.util.FakePlayer;
import static fr.tlc.expedition.core.TrialClock.*;

/** Host constructs explicitly. No events, effects, chunk loads, coordinates or client API. */
public final class AuthoredPhaseObservationProvider implements PhaseObservationNativeAdapter.Provider {
 private static final boolean REFERENCE_ACTIVATION=false;
 static boolean referenceEnabled(){return REFERENCE_ACTIVATION;}
 /** Separate author-owned control position, exact ordinary bricks stock only.
  * Not an additional player observation, disclosed location or calibration. */
 public record Reference(BlockPos pos){
  public Reference{
   pos=Objects.requireNonNull(pos).immutable();
   if(Math.abs((long)pos.getX())>=29_999_980||Math.abs((long)pos.getZ())>=29_999_980)
    throw new IllegalArgumentException("reference specification");
  }
  @Override public String toString(){return "ObservationReference[redacted]";}
 }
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
 private final Reference reference;
 private final ReferenceContinuity referenceContinuity;
 private final Thread referenceLane;
 private final MinecraftServer referenceServer;
 private final Predicate<ServerPlayer> member;
 private final BiPredicate<ServerPlayer,Post> access;
 public AuthoredPhaseObservationProvider(ServerLevel level,Spec first,Spec second,Predicate<ServerPlayer> member,BiPredicate<ServerPlayer,Post> access){
  this(level,first,second,null,member,access,false);
 }
 /** Explicit reference-bearing mode, disabled until native owner qualification.
  * A null or lost reference never downgrades this mode to the historical pair. */
 public AuthoredPhaseObservationProvider(ServerLevel level,Spec first,Spec second,Reference reference,Predicate<ServerPlayer> member,BiPredicate<ServerPlayer,Post> access){
  this(level,first,second,Objects.requireNonNull(reference),member,access,true);
 }
 private AuthoredPhaseObservationProvider(ServerLevel level,Spec first,Spec second,Reference reference,Predicate<ServerPlayer> member,BiPredicate<ServerPlayer,Post> access,boolean required){
  if(required&&!REFERENCE_ACTIVATION)throw new IllegalStateException("observation reference disabled");
  this.level=Objects.requireNonNull(level);this.first=Objects.requireNonNull(first);this.second=Objects.requireNonNull(second);
  this.member=Objects.requireNonNull(member);this.access=Objects.requireNonNull(access);
  this.reference=reference;referenceContinuity=required?new ReferenceContinuity():null;
  referenceLane=required?Thread.currentThread():null;referenceServer=required?level.getServer():null;
  if(!scoped(level)||first.pos().equals(second.pos())||!insideY(first.pos())||!insideY(second.pos())
     ||(required&&(reference==null||!insideY(reference.pos())||reference.pos().equals(first.pos())||reference.pos().equals(second.pos()))))
   throw new IllegalArgumentException("level or posts/reference");
 }
 private boolean insideY(BlockPos p){return p.getY()>=level.getMinBuildHeight()&&p.getY()<level.getMaxBuildHeight();}
 private boolean scoped(ServerLevel scope){return scope==level&&level.getServer().isSameThread()&&level.getServer().getLevel(level.dimension())==level;}
 private boolean tick(ServerLevel scope,long t){return scoped(scope)&&t>=0&&level.getGameTime()==t;}
 /** On the captured native lane, observed scope loss retires this reference
  * permanently. Off-lane callers do not inspect or mutate its state. */
 private boolean referenceScopeLive(){
  if(reference==null)return true;
  if(Thread.currentThread()!=referenceLane)return false;
  try{
   if(level.getServer()!=referenceServer||!referenceServer.isSameThread()
      ||referenceServer.getLevel(level.dimension())!=level||level.getGameTime()<0){
    referenceContinuity.retire();return false;
   }
   return true;
  }catch(RuntimeException|LinkageError unavailable){referenceContinuity.retire();return false;}
 }

 private boolean current(ServerPlayer p){return p!=null&&!(p instanceof FakePlayer)&&p.serverLevel()==level&&!p.isRemoved()
   &&p.connection!=null&&p.connection.isAcceptingMessages()&&level.getServer().getPlayerList().getPlayer(p.getUUID())==p;}
 @Override public boolean mayParticipate(ServerLevel scope,ServerPlayer p){
  if(!referenceScopeLive()||!scoped(scope)||!current(p))return false;
  try { if(!member.test(p))return false; } catch(RuntimeException denied){return false;}
  return referenceScopeLive()&&scoped(scope)&&current(p);
 }
 /** Existing host teardown only; release held identities without a native read. */
 void retireReference(){
  if(reference!=null&&Thread.currentThread()==referenceLane)referenceContinuity.retire();
 }
 private boolean allowed(ServerPlayer p,Post post){
  try { return access.test(p,post); } catch(RuntimeException denied){return false;}
 }
 private record Loaded(ChunkHolder holder,LevelChunk chunk){
  @Override public String toString(){return "ObservationLoaded[redacted]";}
 }
 /** Exact visible holder, already ticking chunk. Never getChunk/getChunkNow
  * on new reference-bearing state reads; no wait, loading future or ticket. */
 private Loaded loaded(BlockPos pos,long t){
  if(!referenceScopeLive()||!tick(level,t)||!insideY(pos)||level.isDebug())return null;
  var coordinate=new ChunkPos(pos);
  var holder=level.getChunkSource().chunkMap.getVisibleChunkIfPresent(coordinate.toLong());
  if(holder==null||!tick(level,t))return null;
  LevelChunk chunk=holder.getTickingChunk();
  if(chunk==null||!tick(level,t)||chunk.getLevel()!=level||!chunk.getPos().equals(coordinate)
     ||level.getChunkSource().chunkMap.getVisibleChunkIfPresent(coordinate.toLong())!=holder||!tick(level,t))return null;
  return new Loaded(holder,chunk);
 }
 private static boolean sameLoaded(Loaded a,Loaded b){return a!=null&&b!=null&&a.holder()==b.holder()&&a.chunk()==b.chunk();}
 private BlockState read(BlockPos p){
  if(!insideY(p))return null;
  if(reference==null){
   var c=level.getChunkSource().getChunkNow(p.getX()>>4,p.getZ()>>4);
   return c==null?null:c.getBlockState(p);
  }
  long t=level.getGameTime();
  try{
   var anchor=loaded(p,t);
   if(!sameLoaded(anchor,loaded(p,t)))return null;
   var state=anchor.chunk().getBlockState(p);
   return sameLoaded(anchor,loaded(p,t))?state:null;
  }catch(RuntimeException|LinkageError unavailable){return null;}
 }
 /** Already ticking reference state only. Any observed loss/replacement
  * latches unknown this and next observed tick; no matching-state retry.
  * Never read a block entity, collision, light or actor position. */
 private boolean referenceValid(long t){
  if(reference==null)return true;
  if(!referenceScopeLive()||!tick(level,t)||!referenceContinuity.maySample(t))return false;
  var pos=reference.pos();
  try{
   var anchor=loaded(pos,t);
   if(!sameLoaded(anchor,loaded(pos,t)))return referenceContinuity.observe(t,null,null,false);
   var state=anchor.chunk().getBlockState(pos);
   if(!sameLoaded(anchor,loaded(pos,t)))return referenceContinuity.observe(t,null,null,false);
   var key=ResourceLocation.withDefaultNamespace("bricks");
   boolean exact=state==Blocks.BRICKS.defaultBlockState()&&key.equals(BuiltInRegistries.BLOCK.getKey(Blocks.BRICKS))
       &&BuiltInRegistries.BLOCK.getOptional(key).orElse(null)==Blocks.BRICKS;
   if(!sameLoaded(anchor,loaded(pos,t)))return referenceContinuity.observe(t,null,null,false);
   return referenceContinuity.observe(t,anchor.holder(),anchor.chunk(),exact);
  }catch(RuntimeException|LinkageError unavailable){return referenceContinuity.observe(t,null,null,false);}
 }
 @Override public Optional<Frame> frame(ServerLevel scope,long t){
  if(!referenceScopeLive()||!tick(scope,t)||!referenceValid(t))return Optional.empty();
  var a=first.value(read(first.pos())); var b=second.value(read(second.pos()));
  return tick(scope,t)&&referenceValid(t)&&a.isPresent()&&b.isPresent()?Optional.of(new Frame(t,a.get(),b.get())):Optional.empty();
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
  for(int x=x0>>4;x<=x1>>4;x++)for(int z=z0>>4;z<=z1>>4;z++){
   if(reference==null){if(level.getChunkSource().getChunkNow(x,z)==null)return false;}
   else if(loaded(new BlockPos(x<<4,level.getMinBuildHeight(),z<<4),level.getGameTime())==null)return false;
  }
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
  if(post==null||!referenceScopeLive()||!tick(scope,t)||!mayParticipate(scope,p)||!allowed(p,post)||!tick(scope,t)||!current(p))return Optional.empty();
  var spec=post==Post.FIRST?first:second;
  if(!visible(p,spec)||!tick(scope,t)||!current(p))return Optional.empty();
  boolean referenceBefore=referenceValid(t);
  var state=read(spec.pos());
  // Authenticated and locally visible mismatch is an observed UNKNOWN, not a phase-qualified value.
  // An inaccessible/unloaded cell still returns empty, so an invalid attempt cannot erase an offer.
  if(reference==null)return state==null?Optional.empty():Optional.of(spec.value(state).orElse(Value.UNKNOWN));
  boolean referenceAfter=referenceValid(t);
  if(state==null||!tick(scope,t)||!current(p))return Optional.empty();
  return Optional.of(referenceBefore&&referenceAfter?spec.value(state).orElse(Value.UNKNOWN):Value.UNKNOWN);
 }
}
