package fr.tlc.expedition.core;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;
import java.util.UUID;
import java.util.function.BiPredicate;
import java.util.function.Predicate;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.ServerGamePacketListenerImpl;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.phys.HitResult;
import net.neoforged.neoforge.common.util.FakePlayer;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import fr.tlc.expedition.core.SharedPhaseNotes.Change;
import fr.tlc.expedition.core.TrialClock.Post;
import fr.tlc.expedition.core.PhaseObservationCoordinator.Status;

public final class AuthoredPhaseTrialHost {
 public record Site(BlockPos position,Direction face) {
  public Site { position=Objects.requireNonNull(position).immutable(); Objects.requireNonNull(face); }
 }
 public static final class Session { private Session(){} }
 public static final class ConsentKey { private ConsentKey(){} }
 public record LocalAttempt(Status status,Optional<ConsentKey> consent){
  public LocalAttempt { Objects.requireNonNull(status); Objects.requireNonNull(consent);
   if((status==Status.QUALIFIED)!=consent.isPresent())throw new IllegalArgumentException("attempt"); }
 }
 private record Pending(ConsentKey key,SharedPhaseNotes.Offer offer,long tick) {}
 private static final class Bound {
  final ServerPlayer player;
  final ServerGamePacketListenerImpl connection;
  final Session session=new Session();
  final PhaseObservationNativeAdapter.AttachmentHandle adapterHandle;
  Pending pending;
  long attemptedTick=-1;
  Bound(ServerPlayer p,ServerGamePacketListenerImpl c,PhaseObservationNativeAdapter.AttachmentHandle h){
   player=p;connection=c;adapterHandle=h;
  }
 }
 public static final int MAX_ACTORS=256;
 private final ServerLevel level;
 private final MinecraftServer server;
 private final PhaseObservationNativeAdapter adapter;
 private final AuthoredPhaseObservationProvider provider;
 private final Site first,second;
 private final Map<UUID,Bound> actors=new HashMap<>();
 private boolean closed;
 /** Same trusted author specs for provider and native event routing. */
 public AuthoredPhaseTrialHost(ServerLevel level,UUID trial,int quietTicks,
     AuthoredPhaseObservationProvider.Spec first,AuthoredPhaseObservationProvider.Spec second,
     Predicate<ServerPlayer> member,BiPredicate<ServerPlayer,Post> access,PhaseObservationNativeAdapter.AudienceAuthority audience){
  this(level,trial,quietTicks,first,second,null,member,access,audience,false);
 }
 /** The reference is selected only by the author, never routed as a third
  * player post. No reference-less fallback if this selection cannot open. */
 public AuthoredPhaseTrialHost(ServerLevel level,UUID trial,int quietTicks,
     AuthoredPhaseObservationProvider.Spec first,AuthoredPhaseObservationProvider.Spec second,
     AuthoredPhaseObservationProvider.Reference reference,Predicate<ServerPlayer> member,BiPredicate<ServerPlayer,Post> access,
     PhaseObservationNativeAdapter.AudienceAuthority audience){
  this(level,trial,quietTicks,first,second,Objects.requireNonNull(reference),member,access,audience,true);
 }
 private AuthoredPhaseTrialHost(ServerLevel level,UUID trial,int quietTicks,
     AuthoredPhaseObservationProvider.Spec first,AuthoredPhaseObservationProvider.Spec second,
     AuthoredPhaseObservationProvider.Reference reference,Predicate<ServerPlayer> member,BiPredicate<ServerPlayer,Post> access,
     PhaseObservationNativeAdapter.AudienceAuthority audience,boolean required){
  if(required&&!AuthoredPhaseObservationProvider.referenceEnabled())throw new IllegalStateException("observation reference disabled");
  this.level=Objects.requireNonNull(level);server=level.getServer();requireThread();
  this.first=new Site(first.pos(),first.face());this.second=new Site(second.pos(),second.face());
  provider=required?new AuthoredPhaseObservationProvider(level,first,second,reference,member,access)
      :new AuthoredPhaseObservationProvider(level,first,second,member,access);
  adapter=new PhaseObservationNativeAdapter(level,trial,quietTicks,provider,Objects.requireNonNull(audience));
 }
 private void requireThread(){if(!server.isSameThread())throw new IllegalStateException("server thread required");}
 private boolean registered(){return !closed&&server.getLevel(level.dimension())==level;}
 private boolean current(ServerPlayer p,ServerGamePacketListenerImpl c){
  return registered()&&p!=null&&c!=null&&!(p instanceof FakePlayer)&&!p.isRemoved()
    &&p.serverLevel()==level&&p.connection==c&&c.isAcceptingMessages()
    &&server.getPlayerList().getPlayer(p.getUUID())==p;
 }
 private Bound active(ServerPlayer p,Session s){
  if(p==null||s==null)return null;
  var b=actors.get(p.getUUID());
  if(b==null||b.player!=p||b.session!=s)return null;
  if(!eligible(b)){retire(p.getUUID(),b);return null;}
  return b;
 }
 private boolean eligible(Bound b){
  return current(b.player,b.connection)&&provider.mayParticipate(level,b.player)&&current(b.player,b.connection);
 }
 private void retire(UUID id,Bound b){
  if(actors.remove(id,b)){
   b.pending=null;
   adapter.detach(b.player,b.connection,b.adapterHandle);
  }
 }
 /** Host calls on real level attach. Reattaching the same live generation is idempotent. */
 public Optional<Session> attach(ServerPlayer p){
  requireThread();
  if(p==null)return Optional.empty();
  UUID id=p.getUUID();var old=actors.get(id);
  if(old!=null&&!eligible(old)){retire(id,old);old=null;}
  var c=p.connection;
  if(!current(p,c)||!provider.mayParticipate(level,p)||!current(p,c))return Optional.empty();
  if(old==null&&actors.size()>=MAX_ACTORS)return Optional.empty();
  var result=adapter.attach(p);
  if(result.handle().isEmpty()){
   if(old!=null&&!eligible(old))retire(id,old);
   return Optional.empty();
  }
  var h=result.handle().orElseThrow();
  if(!current(p,c)||!provider.mayParticipate(level,p)||!current(p,c)){
   adapter.detach(p,c,h);
   if(old!=null&&(old.adapterHandle==h||!eligible(old)))retire(id,old);
   return Optional.empty();
  }
  if(old!=null&&old.player==p&&old.connection==c&&old.adapterHandle==h)return Optional.of(old.session);
  if(old!=null)retire(id,old);
  var b=new Bound(p,c,h);actors.put(id,b);
  return Optional.of(b.session);
 }
 /** Call on logout, scope departure or despawn even after PlayerList removal. */
 public void detach(ServerPlayer actor,ServerGamePacketListenerImpl departing,Session session){
  requireThread();
  if(actor==null||departing==null||session==null)return;
  var b=actors.get(actor.getUUID());
  if(b!=null&&b.player==actor&&b.connection==departing&&b.session==session)retire(actor.getUUID(),b);
 }
 /** Fixed authoritative host tick phase before any observation callback. */
 public boolean advance(){
  requireThread();
  if(!registered())return false;
  for(var b:new ArrayList<>(actors.values()))if(!eligible(b))retire(b.player.getUUID(),b);
  return adapter.advance();
 }
 static Optional<Post> mapped(Site first,Site second,BlockPos pos,Direction face){
  if(first.position().equals(pos)&&first.face()==face)return Optional.of(Post.FIRST);
  if(second.position().equals(pos)&&second.face()==face)return Optional.of(Post.SECOND);
  return Optional.empty();
 }
 static boolean acceptsAttempt(long previous,long tick){return tick>=0&&tick>previous;}
 private static LocalAttempt refused(){return new LocalAttempt(Status.REFUSED,Optional.empty());}
 /** Real event from host callback only. Never cancels; no autoconfirm. */
 public LocalAttempt observe(PlayerInteractEvent.RightClickBlock event,Session session){
  requireThread();
  if(event==null||event.isCanceled()||event.getHand()!=InteractionHand.MAIN_HAND||
     !(event.getEntity() instanceof ServerPlayer p)||event.getLevel()!=level)return refused();
  var b=active(p,session); if(b==null)return refused();
  var hit=event.getHitVec();
  if(hit==null||hit.getType()!=HitResult.Type.BLOCK||!hit.getBlockPos().equals(event.getPos()))return refused();
  var mapped=mapped(first,second,hit.getBlockPos(),hit.getDirection());
  if(mapped.isEmpty())return refused();
  long tick=level.getGameTime();
  if(!acceptsAttempt(b.attemptedTick,tick))return refused();
  // Only a mapped, active, native main-hand attempt consumes this generation's current tick.
  b.attemptedTick=tick;
  var result=adapter.capture(p,mapped.get());
  if(result.isEmpty()||active(p,session)!=b)return refused();
  var capture=result.get();
  if(capture.status()==Status.QUALIFIED){
   var fresh=new Pending(new ConsentKey(),capture.offer().orElseThrow(),tick);
   b.pending=fresh;
   return new LocalAttempt(capture.status(),Optional.of(fresh.key()));
  }
  if(capture.status()==Status.UNQUALIFIED)b.pending=null;
  return new LocalAttempt(capture.status(),Optional.empty());
 }
 /** Call only after a separate affirmative action on a host-owned consent key. */
 public Change confirmExplicit(ServerPlayer actor,Session session,ConsentKey key){
  requireThread();
  var b=active(actor,session);if(b==null||key==null)return Change.REFUSED;
  var p=b.pending;
  if(p==null||p.key()!=key||level.getGameTime()<=p.tick())return Change.REFUSED;
  var result=adapter.confirmScoped(actor,p.offer());
  if(result==Change.CHANGED||result==Change.UNCHANGED||result==Change.EXPIRED)b.pending=null;
  return result;
 }
 /**
  * Trusted host presents precisely one own preview through a server-owned presentation callback.
  * The callback returns true only after accepted presentation to this actor, never a client claim.
  * It must not re-enter this host. No audience-facing read is wired here.
  */
 public boolean presentOwn(ServerPlayer actor,Session session,ConsentKey key,Predicate<SharedPhaseNotes.Preview> presenter){
  requireThread();
  var b=active(actor,session);if(b==null||key==null||presenter==null)return false;
  var pending=b.pending;if(pending==null||pending.key()!=key)return false;
  var preview=adapter.previewScoped(actor,pending.offer());
  if(preview.isEmpty()||active(actor,session)!=b||b.pending!=pending)return false;
  try {if(!presenter.test(preview.get().projection()))return false;}catch(RuntimeException refused){return false;}
  return active(actor,session)==b&&b.pending==pending&&adapter.markPresentedScoped(actor,pending.offer(),preview.get());
 }
 /** Explicit actor-owned withdrawal, including quarantined historical revisions of this reading. */
 public Change withdrawOwn(ServerPlayer actor,Session session,long phase,Post post){
  requireThread();var b=active(actor,session);
  if(b==null||phase<0||post==null)return Change.REFUSED;
  var result=adapter.withdraw(actor,phase,post);
  if(result==Change.CHANGED&&b.pending!=null&&b.pending.offer().phase()==phase&&b.pending.offer().post()==post)b.pending=null;
  return result;
 }
 /** Explicit actor-owned deletion; a new audience cannot inherit old notes automatically. */
 public Change forgetOwn(ServerPlayer actor,Session session){
  requireThread();var b=active(actor,session);
  if(b==null)return Change.REFUSED;
  var result=adapter.forget(actor);
  if(result==Change.CHANGED||result==Change.NOT_OPEN)b.pending=null;
  return result;
 }
 /** Explicit host UX cancellation, no effect on historically shared notes. */
 public void decline(ServerPlayer actor,Session session,ConsentKey key){
  requireThread();
  var b=active(actor,session);
  if(b!=null&&key!=null&&b.pending!=null&&b.pending.key()==key)b.pending=null;
 }
 /** Package-scoped: host-owned current projection only; not a private observation frame. */
 Optional<java.util.List<SharedPhaseNotes.View>> sharedForCurrentAudience(ServerPlayer actor,Session session){
  requireThread();
  return active(actor,session)==null?Optional.empty():adapter.sharedScoped(actor);
 }
 public void close(){
  requireThread();if(closed)return;
  closed=true;actors.clear();provider.retireReference();adapter.close();
 }
}

