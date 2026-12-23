package fr.tlc.lab;

import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.TicketType;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.SignBlockEntity;
import net.minecraft.world.level.levelgen.FlatLevelSource;
import net.minecraft.world.level.storage.LevelResource;
import net.neoforged.fml.ModList;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.server.ServerStartedEvent;
import net.neoforged.neoforge.event.server.ServerStoppingEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

// Inert unless exact hosted wrapper supplies a fresh closed scope seal.
// No player mode or gameplay action. Never activates the stock flight.
@Mod("tlc_adastra_stock_seed")
public final class AdAstraStockEntry {
    private static final String P="tlc.playerlab.adastra.", WORLD="tlc-adastra-stock-station";
    private static final long SEED=2642026L;
    private static final TicketType<ChunkPos> T=TicketType.create("tlc_adastra_stock_seed",Comparator.comparingLong(ChunkPos::toLong));
    private static final BlockPos HUB=new BlockPos(0,65,12);
    private record Board(BlockPos at,String[] lines){}
    private static final Board[] BOARDS={
        new Board(new BlockPos(-2,65,10),new String[]{"TLC | Banc espace","Fusee de serie","Depart individuel","Retour : reset local"}),
        new Board(new BlockPos(2,65,10),new String[]{"Clic droit : bord","Espace : depart","Aucun redstone","Essai joueur requis"})};
    private static final Set<ChunkPos> held=new LinkedHashSet<>();
    private static DedicatedServer server;
    private static ServerLevel level;
    private static Path root;
    private static String nonce,stage="guard";
    private static boolean cold,active,owns,completed;
    private static long start,last;
    private static int firstTick,priorTick,samples;
    private static UUID identity;
    public AdAstraStockEntry(){
        NeoForge.EVENT_BUS.addListener(AdAstraStockEntry::start);
        NeoForge.EVENT_BUS.addListener(AdAstraStockEntry::tick);
        NeoForge.EVENT_BUS.addListener(AdAstraStockEntry::stopping);
    }
    private static void need(boolean yes){if(!yes)throw new IllegalStateException("guard refused");}
    private static boolean mod(String id,String version){
        return ModList.get().getModContainerById(id).map(v->v.getModInfo().getVersion().toString().equals(version)).orElse(false);
    }
    private static void guard(){
        need(server!=null&&level!=null&&server.isSameThread()&&server.usesAuthentication()&&level.dimension().equals(Level.OVERWORLD));
        var p=server.getProperties();var players=server.getPlayerList();
        need(WORLD.equals(p.levelName)&&p.serverPort==0&&"127.0.0.1".equals(p.serverIp)&&"127.0.0.1".equals(server.getLocalIp())
            &&!p.enableRcon&&!p.enableQuery&&!p.enableStatus&&!p.enableJmxMonitoring&&p.enforceWhitelist&&players.isUsingWhitelist()
            &&players.getOps().getUserList().length==0&&players.getWhiteListNames().length==0&&p.maxPlayers==1
            &&level.getSeed()==SEED&&level.getChunkSource().getGenerator() instanceof FlatLevelSource&&level.getForcedChunks().isEmpty()
            &&server.getDefaultGameType()==GameType.CREATIVE&&players.getPlayerCount()==0&&level.players().isEmpty()
            &&!Boolean.getBoolean("neoforge.gameTestServer")&&!Boolean.getBoolean("neoforge.enableGameTest")
            &&mod("minecraft","1.21.1")&&mod("neoforge","21.1.268")&&mod("ad_astra","1.16.26")
            &&mod("resourcefullib","3.0.12")&&mod("resourcefulconfig","3.0.11")&&mod("common_storage_lib","0.0.10")
            &&mod("tlc_adastra_stock_seed","0.1.0")&&!ModList.get().isLoaded("create")&&!ModList.get().isLoaded("sable")
            &&!ModList.get().isLoaded("tlc_atlas")&&!ModList.get().isLoaded("tlc_expedition")&&!ModList.get().isLoaded("tlc_gametest"));
    }
    private static String exact(Path p,int limit)throws java.io.IOException{
        need(p.toRealPath().equals(p)&&Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS)&&Files.size(p)<=limit);
        try(var in=Files.newInputStream(p,LinkOption.NOFOLLOW_LINKS)){byte[] b=in.readNBytes(limit+1);need(b.length<=limit);return new String(b,StandardCharsets.US_ASCII);}
    }
    private static void journal(Path p,String value)throws java.io.IOException{
        Files.writeString(p,value,StandardCharsets.US_ASCII,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS);
        try(var f=FileChannel.open(p,StandardOpenOption.WRITE)){f.force(true);}
        try(var f=FileChannel.open(root,StandardOpenOption.READ)){f.force(true);}
    }
    private static void release(){
        for(var c:held)level.getChunkSource().removeRegionTicket(T,c,2,c,false);
        held.clear();
    }
    private static void refuse(Throwable error){
        if(error instanceof VirtualMachineError v)throw v;if(error instanceof ThreadDeath d)throw d;
        String gate="host_guard";
        String message=error.getMessage();
        if(message!=null&&message.startsWith("TLC_ADASTRA_STATION_REFUSED stage=")){
            String x=message.substring("TLC_ADASTRA_STATION_REFUSED stage=".length());
            if(Set.of("scope","existing_rocket","registry_pad","floor_chunk","clearance","signal","pad_layout","pad_pose","registry_rocket","rocket_type","entity_add","park_initial","registry_fuel","tank_initial","tank_simulation","tank_fill","pad_readback","rocket_count","park_other_entity","rocket_identity","rocket_launch_or_passenger","rocket_position","rocket_motion","tank_shape","tank_amount","tank_resource","tank_snapshot").contains(x))gate=x;
        }
        System.out.println("TLC_ADASTRA_STOCK_REFUSED stage="+stage+" gate="+gate);active=false;
        if(owns){release();server.halt(false);}
    }
    private static void start(ServerStartedEvent e){
        if(!Boolean.getBoolean(P+"armed"))return;
        try{
            stage="host_guard";need(server==null&&e.getServer() instanceof DedicatedServer);
            server=(DedicatedServer)e.getServer();level=server.overworld();guard();
            nonce=System.getProperty(P+"nonce","");root=Path.of(System.getProperty(P+"root",""));
            need(nonce.matches("[0-9a-f]{32}")&&root.isAbsolute()&&root.normalize().equals(root)&&root.toRealPath().equals(root)
                &&root.getFileName().toString().equals(WORLD+"-"+nonce)&&Path.of(".").toRealPath().equals(root));
            Path w=root.resolve(WORLD);need(w.toRealPath().equals(w)&&server.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize().equals(w));
            String mode=System.getProperty(P+"mode","");need(mode.equals("SEED")||mode.equals("COLD"));cold=mode.equals("COLD");
            need(exact(root.resolve(".tlc-adastra-seal"),128).equals("TLC_ADASTRA_STOCK_V1\n"+mode+"\n"+nonce+"\n")
                &&!Files.exists(root.resolve(".tlc-adastra-attempt"),LinkOption.NOFOLLOW_LINKS)
                &&!Files.exists(root.resolve(".tlc-adastra-identity"),LinkOption.NOFOLLOW_LINKS));
            Path expected=root.resolve(".tlc-adastra-expected");
            if(cold){
                String v=exact(expected,80);need(v.matches("TLC_ADASTRA_IDENTITY_V1\\n[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\\n"));
                identity=UUID.fromString(v.split("\n")[1]);need(!identity.equals(new UUID(0,0)));
            }else need(!Files.exists(expected,LinkOption.NOFOLLOW_LINKS));
            journal(root.resolve(".tlc-adastra-attempt"),"TLC_ADASTRA_ATTEMPT_V1\n"+nonce+"\n");
            owns=true;
            for(int x=-1;x<=0;x++)for(int z=-1;z<=0;z++)held.add(new ChunkPos(x,z));
            need(held.size()==4);
            for(var c:held)level.getChunkSource().addRegionTicket(T,c,2,c,false);
            active=true;start=level.getGameTime();last=Long.MIN_VALUE;
            System.out.println(cold?"TLC_ADASTRA_COLD_ARMED tickets=4 players=0":"TLC_ADASTRA_SEED_ARMED tickets=4 players=0");
        }catch(Throwable failure){refuse(failure);}
    }
    private static boolean ready(){
        return held.size()==4&&held.stream().allMatch(c->level.getChunkSource().getChunkNow(c.x,c.z)!=null&&level.getChunkSource().isPositionTicking(c.toLong()));
    }
    private static void boards(boolean pose){
        stage=pose?"seed_walk":"walk_readback";
        // Verify a clear, stable walkway and spawn point separately from pad.
        for(int x=-4;x<=4;x++)for(int z=8;z<=13;z++){
            BlockPos p=new BlockPos(x,65,z);
            need(level.getBlockState(p.below()).is(Blocks.STONE)&&level.getBlockState(p.above()).isAir());
            boolean sign=Arrays.stream(BOARDS).anyMatch(b->b.at.equals(p));
            if(!sign||pose)need(level.getBlockState(p).isAir()&&level.getBlockEntity(p)==null);
        }
        stage=pose?"seed_signs":"sign_readback";
        for(Board b:BOARDS){
            if(pose){
                need(level.setBlock(b.at,Blocks.OAK_SIGN.defaultBlockState(),Block.UPDATE_CLIENTS));
                need(level.getBlockEntity(b.at) instanceof SignBlockEntity);
                SignBlockEntity sign=(SignBlockEntity)level.getBlockEntity(b.at);
                var txt=sign.getFrontText();for(int i=0;i<4;i++)txt=txt.setMessage(i,Component.literal(b.lines[i]));
                sign.setText(txt,true);sign.setChanged();
            }
            need(level.getBlockState(b.at).is(Blocks.OAK_SIGN)&&level.getBlockEntity(b.at) instanceof SignBlockEntity);
            SignBlockEntity sign=(SignBlockEntity)level.getBlockEntity(b.at);
            for(int i=0;i<4;i++)need(sign.getFrontText().getMessage(i,false).getString().equals(b.lines[i]));
        }
        stage=pose?"seed_spawn":"spawn_readback";
        if(pose)level.setDefaultSpawnPos(HUB,180f);
        need(level.getSharedSpawnPos().equals(HUB));
    }
    private static void tick(ServerTickEvent.Post e){
        if(!active)return;
        try{
            stage="tick_guard";need(e.getServer()==server);guard();
            long now=level.getGameTime();need(last==Long.MIN_VALUE?(now>=start&&now<=start+1):now==last+1);last=now;
            need(now-start<=240);
            if(samples==0){
                stage="chunk_wait";need(now-start<=180);if(!ready()){return;}
                stage=cold?"cold_read":"seed_park";
                if(!cold){boards(true);stage="seed_park";identity=AdAstraStockStation.seed(level);}
                else {
                    stage="cold_boards";boards(false);
                    stage="cold_entity_wait";need(now-start<=180);
                    if(!AdAstraStockStation.coldEntityReady(level,identity)){return;}
                    stage="cold_park";
                }
                firstTick=AdAstraStockStation.verify(level,identity);priorTick=firstTick;samples=1;
                System.out.println(cold?"TLC_ADASTRA_COLD_BODY_PASS pad=9 tank=1 signs=2 same_uuid=1":"TLC_ADASTRA_SEED_BODY_PASS pad=9 tank=1 signs=2");
                return;
            }
            stage="idle";need(ready());boards(false);stage="idle_park";
            int t=AdAstraStockStation.verify(level,identity);need(t==priorTick+1);priorTick=t;samples++;
            if(samples==21){
                need(t-firstTick==20);
                if(!cold)journal(root.resolve(".tlc-adastra-identity"),"TLC_ADASTRA_IDENTITY_V1\n"+identity+"\n");
                release();need(held.isEmpty()&&level.getForcedChunks().isEmpty());
                System.out.println(cold?"TLC_ADASTRA_COLD_PASS samples=21 same_uuid=1 players=0 launch=0":"TLC_ADASTRA_SEED_PASS samples=21 players=0 launch=0");
                active=false;completed=true;server.halt(false);
            }
        }catch(Throwable failure){refuse(failure);}
    }
    private static void stopping(ServerStoppingEvent e){
        if(e.getServer()==server&&owns){
            release();if(!completed)System.out.println("TLC_ADASTRA_STOCK_REFUSED stage=early_stop gate=host_guard");
        }
    }
}
