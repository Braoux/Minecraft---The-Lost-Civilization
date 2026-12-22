package fr.tlc.proof;
import java.nio.file.*;import java.util.*;
import net.minecraft.core.BlockPos;import net.minecraft.server.level.TicketType;import net.minecraft.world.level.ChunkPos;import net.minecraft.core.registries.BuiltInRegistries;import net.minecraft.server.MinecraftServer;import net.minecraft.server.level.ServerLevel;import net.minecraft.world.level.levelgen.Heightmap;import net.minecraft.world.level.levelgen.NoiseBasedChunkGenerator;import net.minecraft.world.level.storage.LevelResource;
import net.neoforged.fml.ModList;import net.neoforged.fml.common.Mod;import net.neoforged.neoforge.common.NeoForge;import net.neoforged.neoforge.event.server.ServerStartedEvent;import net.neoforged.neoforge.event.tick.ServerTickEvent;
/** A/B disposable, no edits, sampling in 3D after chunks tick-ready. */
@Mod("tlc_atlas_proof")
public final class RuntimeProof {
 private MinecraftServer server;private ServerLevel level;private String mode;private boolean done;
 private static final TicketType<ChunkPos> T=TicketType.create("tlc_corridor_pair",Comparator.comparingLong(ChunkPos::toLong));
 private final Set<ChunkPos> held=new HashSet<>();private final ArrayDeque<ChunkPos> pending=new ArrayDeque<>();private int wait,settle;private long began;
 public RuntimeProof(){String requested=System.getProperty("tlc.runtimeProofMode","");if(Boolean.getBoolean("tlc.syntheticProofEnabled")&&Set.of("control","candidate").contains(requested)){NeoForge.EVENT_BUS.addListener(this::started);NeoForge.EVENT_BUS.addListener(this::tick);}}
 private static void need(boolean b,String m){if(!b)throw new IllegalStateException(m);}
 private void thread(){need(server.isDedicatedServer()&&server.isSameThread()&&server.usesAuthentication()&&server.getPlayerList().getPlayerCount()==0&&level.players().isEmpty(),"empty auth fixture");var p=((net.minecraft.server.dedicated.DedicatedServer)server).getProperties();need(p.onlineMode&&p.serverIp.equals("127.0.0.1")&&p.serverPort==0&&p.whiteList.get()&&p.enforceWhitelist&&!p.enableRcon&&!p.enableQuery&&level.getForcedChunks().isEmpty(),"isolation");}
 private void started(ServerStartedEvent e){server=e.getServer();level=server.overworld();mode=System.getProperty("tlc.runtimeProofMode","");
  var root=server.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize();
  if(!Set.of("control","candidate").contains(mode)||!Boolean.getBoolean("tlc.syntheticProofEnabled")||!root.getFileName().toString().equals("TLCSyntheticCorridorSandbox")||Files.isSymbolicLink(root)){done=true;System.err.println("TLC_CORRIDOR_PAIR_REFUSED scope; no action");return;}
  try{thread();
   need(ModList.get().isLoaded("tlc_atlas")&&!ModList.get().isLoaded("tlc_expedition")&&!ModList.get().isLoaded("tlc_gametest"),"runtime");
   need(level.getSeed()==424242L&&level.getChunkSource().getGenerator()instanceof NoiseBasedChunkGenerator,"seed/type");
   var gen=(NoiseBasedChunkGenerator)level.getChunkSource().getGenerator();need(gen.generatorSettings().unwrapKey().orElseThrow().location().toString().equals(mode.equals("control")?"tlc_atlas:public_corridor_control":"tlc_atlas:public_corridor_candidate"),"exact density");
   String source=gen.getBiomeSource().getClass().getName();
   need(source.equals("net.minecraft.world.level.biome.MultiNoiseBiomeSource"),"exact source: "+source);
   need(Files.getFileStore(root).getUsableSpace()>1_350_000_000L,"disk quota");
   // Fixed 11 x 5 chunks containing pilot and outer support witnesses, same in both runs.
   Set<ChunkPos> set=new TreeSet<>(Comparator.comparingLong(ChunkPos::toLong));
   for(int x=3;x<=13;x++)for(int z=2;z<=6;z++)set.add(new ChunkPos(x,z));
   pending.addAll(set);began=System.nanoTime();System.out.println("TLC_CORRIDOR_PAIR_REQUEST "+mode+" source="+source+" chunks="+set.size());
  }catch(Throwable f){done=true;System.err.println("TLC_CORRIDOR_PAIR_REFUSED preflight "+f.getClass().getSimpleName());}}
 private String biome(BlockPos p){return level.getBiome(p).unwrapKey().orElseThrow().location().toString();}
 private String block(BlockPos p){return BuiltInRegistries.BLOCK.getKey(level.getBlockState(p).getBlock()).toString();}
 private void tick(ServerTickEvent.Post e){if(done||server==null||e.getServer()!=server)return;try{thread();need(System.nanoTime()-began<120_000_000_000L,"time budget");need(Runtime.getRuntime().totalMemory()-Runtime.getRuntime().freeMemory()<2_700_000_000L,"heap");
  for(int n=0;n<6&&!pending.isEmpty();n++){var c=pending.removeFirst();held.add(c);level.getChunkSource().addRegionTicket(T,c,1,c,false);}
  if(!pending.isEmpty())return;
  for(var c:held)if(level.getChunkSource().getChunkNow(c.x,c.z)==null||!level.getChunkSource().isPositionTicking(c.toLong())){settle=0;need(++wait<1600,"ready timeout");return;}
  if(++settle<10)return;
  server.getCommands().performPrefixedCommand(server.createCommandSourceStack(),"tick freeze");
  var root=server.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize();
  int rows=0;try(var w=Files.newBufferedWriter(root.getParent().resolve("sample-"+mode+".csv"),StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE)){
   w.write("x,z,floor,surface,surfaceBiome,surfaceBlock,floorBlock,biomeY0,biomeY40,biomeY80,biomeY120,blockY0,blockY40,blockY80,blockY120,waterSurface\n");
   for(var c:held.stream().sorted(Comparator.comparingLong(ChunkPos::toLong)).toList())for(int x=c.x*16;x<(c.x+1)*16;x++)for(int z=c.z*16;z<(c.z+1)*16;z++){
    int f=level.getHeight(Heightmap.Types.OCEAN_FLOOR,x,z)-1,s=level.getHeight(Heightmap.Types.WORLD_SURFACE,x,z)-1;var p=new BlockPos(x,s,z);
    w.write(x+","+z+","+f+","+s+","+biome(new BlockPos(x,f+1,z))+","+block(p)+","+block(new BlockPos(x,f,z))+","+biome(new BlockPos(x,0,z))+","+biome(new BlockPos(x,40,z))+","+biome(new BlockPos(x,80,z))+","+biome(new BlockPos(x,120,z))+","+block(new BlockPos(x,0,z))+","+block(new BlockPos(x,40,z))+","+block(new BlockPos(x,80,z))+","+block(new BlockPos(x,120,z))+","+level.getFluidState(p).is(net.minecraft.tags.FluidTags.WATER)+"\n");rows++;
   }}
  need(held.size()==55&&rows==14080,"coverage "+held.size());for(var c:held)level.getChunkSource().removeRegionTicket(T,c,1,c,false);held.clear();need(server.saveEverything(false,true,true),"flush");
  System.out.println("TLC_CORRIDOR_PAIR_PASS "+mode+" columns="+rows+" no player, seconds="+(System.nanoTime()-began)/1e9);finish(null);
 }catch(Throwable f){finish(f);}}
 private void finish(Throwable failure){if(done)return;done=true;if(failure!=null){System.err.println("TLC_CORRIDOR_PAIR_INCONCLUSIVE "+failure);failure.printStackTrace();}try{if(level!=null)for(var c:held)level.getChunkSource().removeRegionTicket(T,c,1,c,false);}catch(Throwable f){System.err.println("TLC_CORRIDOR_PAIR_CLEANUP "+f);}if(server!=null)server.halt(false);}
}
