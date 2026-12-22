package fr.tlc.expedition.core;

import java.nio.file.Path;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.storage.LevelResource;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.server.ServerStartedEvent;
import static fr.tlc.expedition.core.TrialClock.*;

/** QA-only activation, for a freshly generated local server with no users. */
@Mod("tlc_authored_provider_probe")
public final class AuthoredProviderProbe {
 private static final String WORLD="TLCAuthoredProviderProbe";
 private static void must(boolean yes,String label){if(!yes)throw new IllegalStateException(label);}
 public AuthoredProviderProbe(){if(Boolean.getBoolean("tlc.qa.authoredProvider"))NeoForge.EVENT_BUS.addListener(this::start);}
 private boolean guard(DedicatedServer s,ServerLevel l){
  var p=s.getProperties();var pl=s.getPlayerList();
  Path root=Path.of(System.getProperty("tlc.qa.authoredRoot","")).toAbsolutePath().normalize();
  return root.equals(Path.of("").toAbsolutePath().normalize())&&s.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize().equals(root.resolve(WORLD))
      &&WORLD.equals(p.levelName)&&s.isSameThread()&&s.usesAuthentication()&&p.onlineMode&&p.serverIp.equals("127.0.0.1")&&p.serverPort==0
      &&p.whiteList.get()&&p.enforceWhitelist&&!p.enableRcon&&!p.enableQuery&&pl.getPlayerCount()==0&&pl.getWhiteListNames().length==0&&pl.getOps().getUserList().length==0
      &&l.players().isEmpty()&&l.getForcedChunks().isEmpty();
 }
 private static boolean loaded(ServerLevel l,BlockPos p){return l.getChunkSource().getChunkNow(p.getX()>>4,p.getZ()>>4)!=null;}
 private static void put(ServerLevel l,BlockPos p,Block block){
  must(loaded(l,p),"fixture cell not loaded");must(l.setBlock(p,block.defaultBlockState(),Block.UPDATE_CLIENTS|Block.UPDATE_KNOWN_SHAPE),"fixture mutation failed");
  must(l.getBlockState(p)==block.defaultBlockState(),"fixture state not exact");
 }
 private static AuthoredPhaseObservationProvider.Spec spec(BlockPos p,Direction d,double reach){
  return new AuthoredPhaseObservationProvider.Spec(p,d,Blocks.STONE.defaultBlockState(),Blocks.DIRT.defaultBlockState(),Blocks.GOLD_BLOCK.defaultBlockState(),reach);
 }
 private static AuthoredPhaseObservationProvider provider(ServerLevel l,AuthoredPhaseObservationProvider.Spec a,AuthoredPhaseObservationProvider.Spec b){
  return new AuthoredPhaseObservationProvider(l,a,b,p->false,(p,k)->false);
 }
 private void start(ServerStartedEvent event){
  if(!(event.getServer() instanceof DedicatedServer s))return;
  var l=s.overworld();boolean authorized=false;
  try{
   must(guard(s,l),"guard refused");authorized=true;
   // Select a small fixture within the already loaded spawn chunk, above flat terrain.
   var spawn=l.getSharedSpawnPos();int x=(spawn.getX()&~15)+6,z=(spawn.getZ()&~15)+6;
   var top=new BlockPos(x,l.getMinBuildHeight(),z);must(loaded(l,top),"spawn chunk absent");
   int y=l.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,x,z)+3;
   var a=new BlockPos(x,y,z);var b=a.south(2);var obstacle=a.west();
   for(var q:BlockPos.betweenClosed(a.offset(-4,-2,-2),b.offset(4,2,2))){
    must(loaded(l,q),"preflight chunk absent");must(l.getBlockState(q).isAir(),"fixture not empty");
   }
   var target=spec(a,Direction.WEST,4);var p=provider(l,target,spec(b,Direction.WEST,4));
   put(l,a,Blocks.STONE);put(l,b,Blocks.DIRT);long t=l.getGameTime();
   must(p.frame(l,t).orElseThrow().equals(new Frame(t,Value.A,Value.B)),"first state pair");
   put(l,b,Blocks.GOLD_BLOCK);
   must(p.frame(l,t).orElseThrow().equals(new Frame(t,Value.A,Value.UNKNOWN)),"fresh explicit unknown");
   put(l,a,Blocks.COBBLESTONE);must(p.frame(l,t).isEmpty(),"unmapped state refused");
   put(l,a,Blocks.STONE);must(p.frame(l,t+1).isEmpty()&&p.frame(null,t).isEmpty(),"wrong tick/scope");
   var other=s.getLevel(Level.NETHER);must(other!=null&&other!=l&&p.frame(other,t).isEmpty(),"wrong level");
   must(!p.mayParticipate(l,null)&&p.localMeasurement(l,null,Post.FIRST,t).isEmpty(),"no actor");
   var ctx=CollisionContext.empty();var eye=Vec3.atCenterOf(a).add(-3,0,0);var east=new Vec3(1,0,0);
   must(p.visibleFrom(eye,east,target,ctx),"loaded visible outline");
   must(!p.visibleFrom(eye,east,spec(a,Direction.EAST,4),ctx),"wrong face");
   must(!p.visibleFrom(eye,east,spec(a,Direction.WEST,2),ctx),"reach");
   must(!p.visibleFrom(eye,new Vec3(0,0,1),target,ctx),"wrong gaze");
   must(!p.visibleFrom(Vec3.atCenterOf(a),east,target,ctx),"starting inside");
   put(l,obstacle,Blocks.DIRT);must(!p.visibleFrom(eye,east,target,ctx),"nearer obstruction");
   put(l,obstacle,Blocks.AIR);must(p.visibleFrom(eye,east,target,ctx),"reversible obstruction");
   var remote=a.offset(4096,0,0);must(!loaded(l,remote),"unloaded control already loaded");
   var remoteProvider=provider(l,target,spec(remote,Direction.WEST,4));
   must(remoteProvider.frame(l,t).isEmpty()&&!loaded(l,remote),"unloaded remote read remains absent");
   boolean refused=false;try{spec(a,Direction.WEST,Double.NaN);}catch(IllegalArgumentException e){refused=true;}must(refused,"bad reach config");
   refused=false;try{provider(l,target,target);}catch(IllegalArgumentException e){refused=true;}must(refused,"duplicate post config");
   must(guard(s,l),"guard changed");
   System.out.println("TLC_AUTHORED_PROVIDER_PROBE_OK STATES_RAYS_REMOTE_CONFIG");
  }catch(RuntimeException e){System.out.println("TLC_AUTHORED_PROVIDER_PROBE_FAILED "+(e instanceof IllegalStateException ? e.getMessage() : "runtime"));}
  finally{if(authorized)s.halt(false);}
 }
}
