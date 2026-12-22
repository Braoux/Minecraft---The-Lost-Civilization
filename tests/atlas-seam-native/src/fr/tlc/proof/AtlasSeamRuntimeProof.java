package fr.tlc.proof;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.Arrays;
import java.util.Comparator;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.TicketType;
import net.minecraft.tags.FluidTags;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.NoiseBasedChunkGenerator;
import net.minecraft.world.level.storage.LevelResource;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.common.IOUtilities;
import net.neoforged.neoforge.event.server.ServerStartedEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/** Synthetic native one-chunk request per process; no placement, players, or terrain adapter. */
@Mod("tlc_atlas_seam_proof")
public final class AtlasSeamRuntimeProof {
    private static final String P="tlc.qa.seam.", WORLD="tlc-seam-fixture";
    private static final long SEED=424245L;
    private static final ChunkPos BASE=new ChunkPos(40,40), ADD=new ChunkPos(41,40);
    private static final int RADIUS=0;
    private static final TicketType<ChunkPos> T=TicketType.create("tlc_seam_fixture",Comparator.comparingLong(ChunkPos::toLong));
    private static DedicatedServer server;
    private static ServerLevel level;
    private static Path root;
    private static ChunkPos target;
    private static String mode;
    private static boolean entered,done,ticket;
    private static long began;
    private static int ticks;

    private static void must(boolean yes){if(!yes)throw new IllegalStateException("seam fixture guard");}
    public AtlasSeamRuntimeProof(){
        if(System.getProperty(P+"mode")!=null){ NeoForge.EVENT_BUS.addListener(AtlasSeamRuntimeProof::started); NeoForge.EVENT_BUS.addListener(AtlasSeamRuntimeProof::tick); }
    }
    public static void started(ServerStartedEvent event){
        String requested=System.getProperty(P+"mode");
        if(requested==null||entered)return;
        entered=true;
        if(!(event.getServer() instanceof DedicatedServer s)){refused();return;}
        try{
            root=guard(s,requested);
        }catch(IOException|RuntimeException e){refused();return;}
        // Only a positively identified disposable server can reach ticketing or shutdown.
        server=s;level=s.overworld();mode=requested;target=mode.equals("stage")?BASE:ADD;
        try{
            must(level.getChunkSource().getChunkNow(BASE.x,BASE.z)==null
              &&level.getChunkSource().getChunkNow(ADD.x,ADD.z)==null);
            // Loaded-state check above is NOT disk non-FULL proof. Runner must check closed source independently.
            began=System.nanoTime();
            level.getChunkSource().addRegionTicket(T,target,RADIUS,target,false);
            ticket=true;
            System.out.println("TLC_ATLAS_SEAM REQUEST_"+mode.toUpperCase(java.util.Locale.ROOT));
        }catch(RuntimeException e){finish(false);}
    }

    private static Path guard(DedicatedServer s,String mode)throws IOException{
        must(Set.of("stage","extend").contains(mode)&&s.isSameThread());
        var props=s.getProperties();var players=s.getPlayerList();var world=s.overworld();
        must(WORLD.equals(props.levelName)&&"127.0.0.1".equals(props.serverIp)&&"127.0.0.1".equals(s.getLocalIp())
            &&props.serverPort==0&&!props.enableRcon&&!props.enableQuery&&props.enforceWhitelist
            &&s.usesAuthentication()&&players.isUsingWhitelist()&&players.getPlayerCount()==0
            &&players.getWhiteListNames().length==0&&players.getOps().getUserList().length==0
            &&world.getSeed()==SEED&&world.getForcedChunks().isEmpty()
            &&"minecraft:overworld".equals(world.dimension().location().toString()));
        must(world.getChunkSource().getGenerator() instanceof NoiseBasedChunkGenerator);
        var gen=(NoiseBasedChunkGenerator)world.getChunkSource().getGenerator();
        must(gen.generatorSettings().unwrapKey().orElseThrow().location().toString().equals("minecraft:overworld"));
        var spawn=new ChunkPos(world.getSharedSpawnPos());
        for(var c:new ChunkPos[]{BASE,ADD})must(Math.max(Math.abs(c.x-spawn.x),Math.abs(c.z-spawn.z))>=24);
        String nonce=System.getProperty(P+"nonce",""),value=System.getProperty(P+"root","");
        must(nonce.matches("[0-9a-f]{32}")&&!value.isEmpty()&&value.length()<=1024);
        Path dir=Path.of(value);
        must(dir.isAbsolute()&&dir.normalize().equals(dir)&&dir.toRealPath().equals(dir)
            &&dir.getFileName()!=null&&dir.getFileName().toString().equals("tlc-seam-fixture-"+nonce));
        Path mark=dir.resolve(".tlc-seam-proof"), selected=dir.resolve(WORLD);
        byte[] expected=("TLC_ATLAS_SEAM_V1\n"+nonce+"\n"+mode+"\n").getBytes(StandardCharsets.US_ASCII);
        must(Files.isRegularFile(mark,LinkOption.NOFOLLOW_LINKS));
        try(var in=Files.newInputStream(mark,LinkOption.NOFOLLOW_LINKS)){
            must(Arrays.equals(expected,in.readNBytes(expected.length+1)));
        }
        must(s.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize().equals(selected)
            &&selected.toRealPath().equals(selected));
        must(Files.notExists(dir.resolve("frontier-"+mode+".csv"),LinkOption.NOFOLLOW_LINKS));
        return dir;
    }

    public static void tick(ServerTickEvent.Post e){
        if(done||server==null||e.getServer()!=server)return;
        try{
            must(server.isSameThread()&&server.getPlayerList().getPlayerCount()==0&&level.players().isEmpty());
            must(++ticks<=1600&&System.nanoTime()-began<=90_000_000_000L);
            must(Runtime.getRuntime().totalMemory()-Runtime.getRuntime().freeMemory()<2_700_000_000L);
            // Radius 0 asks for target FULL; never require tick-ready, which needs broader tickets.
            if(level.getChunkSource().getChunkNow(target.x,target.z)==null)return;
            long fullReadyNs=System.nanoTime()-began;
            sample();
            must(server.saveEverything(true,true,true));IOUtilities.waitUntilIOWorkerComplete();
            level.getChunkSource().removeRegionTicket(T,target,RADIUS,target,false);ticket=false;
            long flushedNs=System.nanoTime()-began;
            System.out.println("TLC_ATLAS_SEAM PASS_"+mode.toUpperCase(java.util.Locale.ROOT)
                +" columns=16 requested=1 full_ms="+fullReadyNs/1_000_000+" flushed_ms="+flushedNs/1_000_000);
            finish(true);
        }catch(IOException|RuntimeException failure){finish(false);}
    }

    private static void sample()throws IOException{
        // Only the facing border of the known FULL target is accessed, never its other neighbor.
        int x=target.getMinBlockX()+(mode.equals("stage")?15:0),z0=target.getMinBlockZ();
        try(var w=Files.newBufferedWriter(root.resolve("frontier-"+mode+".csv"),StandardCharsets.US_ASCII,
                                        StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE)){
            w.write("column,floor,surface,surface_water,biome\n");
            for(int i=0;i<16;i++){
                int z=z0+i;
                int floor=level.getHeight(Heightmap.Types.OCEAN_FLOOR,x,z)-1;
                int surface=level.getHeight(Heightmap.Types.WORLD_SURFACE,x,z)-1;
                var p=new BlockPos(x,surface,z);
                boolean water=level.getFluidState(p).is(FluidTags.WATER);
                var biome=level.getBiome(new BlockPos(x,floor+1,z)).unwrapKey().orElseThrow().location();
                w.write(i+","+floor+","+surface+","+water+","+biome+"\n");
            }
        }
    }

    private static void refused(){done=true;System.out.println("TLC_ATLAS_SEAM REFUSED");}
    private static void finish(boolean ok){
        done=true;
        if(ticket){try{level.getChunkSource().removeRegionTicket(T,target,RADIUS,target,false);}
            catch(RuntimeException cleanup){ok=false;}ticket=false;}
        if(!ok)System.out.println("TLC_ATLAS_SEAM FAILED");
        server.halt(false);
    }
}
