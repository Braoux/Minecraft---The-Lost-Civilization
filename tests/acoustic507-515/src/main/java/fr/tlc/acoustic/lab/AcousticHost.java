package fr.tlc.acoustic.lab;

import java.nio.file.*;
import java.nio.file.attribute.BasicFileAttributes;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.util.*;
import net.minecraft.network.chat.Component;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Difficulty;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.levelgen.FlatLevelSource;
import net.minecraft.world.level.storage.LevelResource;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.common.util.FakePlayer;
import net.neoforged.fml.common.Mod;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.server.ServerStartedEvent;
import net.neoforged.neoforge.event.server.ServerStoppingEvent;
import net.neoforged.neoforge.event.tick.LevelTickEvent;

/** Separate synthetic stock acoustic laboratory. No default activation, no audio integration. */
@Mod("tlc_acoustic_lab")
@EventBusSubscriber(modid="tlc_acoustic_lab")
public final class AcousticHost {
    private static final boolean ACTIVATION=false;
    private static final String MODE=System.getProperty("tlc.acoustic.mode","");
    private static final long SEED=5075152026L;
    private static ServerLevel active;
    private static AcousticFixture fixture;
    private static Path root;
    private static String nonce;
    private static long settle=-1;
    private enum Stage { AUTH_CONFIG, ROOT, SEAL, SERVER_SCOPE, LEVEL_SCOPE, RECIPE, SEED_PREFLIGHT, JOURNAL, RULES, INSTALL, COLD_VERIFY, PLAYER_OPEN, TICK_SCOPE, ACTOR_INTERFERENCE, SETTLE_VERIFY, READY_MARKER, SHUTDOWN }
    private static Stage stage=Stage.AUTH_CONFIG;
    private static void refusal(){
        System.out.println("TLC_ACOUSTIC_HOST_REFUSED stage="+stage+" fixture="+(fixture==null?"NONE":fixture.phase()));
    }
    public AcousticHost(){}
    private static boolean armed(){return ACTIVATION&&Set.of("seed","cold","player").contains(MODE);}
    private static void need(boolean b){AcousticFixture.need(b);}
    // Linux dedicated host; unsupported native link metadata is a HOLD.
    private static String read(Path p,int limit) throws Exception{
        need(p.isAbsolute()&&p.normalize().equals(p)&&p.toRealPath().equals(p));
        BasicFileAttributes before=Files.readAttributes(p,BasicFileAttributes.class,LinkOption.NOFOLLOW_LINKS);
        need(before.isRegularFile()&&before.fileKey()!=null&&before.size()<=limit
            &&((Number)Files.getAttribute(p,"unix:nlink",LinkOption.NOFOLLOW_LINKS)).longValue()==1);
        byte[] raw;try(var in=Files.newInputStream(p,LinkOption.NOFOLLOW_LINKS)){raw=in.readNBytes(limit+1);}
        BasicFileAttributes after=Files.readAttributes(p,BasicFileAttributes.class,LinkOption.NOFOLLOW_LINKS);
        need(after.isRegularFile()&&before.fileKey().equals(after.fileKey())&&before.size()==after.size()&&raw.length==before.size()
            &&before.lastModifiedTime().equals(after.lastModifiedTime())&&p.toRealPath().equals(p)
            &&((Number)Files.getAttribute(p,"unix:nlink",LinkOption.NOFOLLOW_LINKS)).longValue()==1);
        return new String(raw,StandardCharsets.US_ASCII);
    }
    private static void newFile(Path p,String data) throws Exception{
        Files.writeString(p,data,StandardCharsets.US_ASCII,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS);
        try(var f=FileChannel.open(p,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS)){f.force(true);}
        try(var parent=FileChannel.open(p.getParent(),StandardOpenOption.READ)){parent.force(true);}
        need(read(p,256).equals(data));
    }
    private static boolean absent(Path p){return Files.notExists(p,LinkOption.NOFOLLOW_LINKS);}
    private static String header(){return "TLC_ACOUSTIC_READY "+nonce+" "+AcousticFixture.RECIPE+"\n";}
    private static void ready()throws Exception{
        need(read(root.resolve(".acoustic-ready"),160).equals(header()));
    }
    @SubscribeEvent public static void start(ServerStartedEvent event){
        if(!armed())return;
        MinecraftServer s=event.getServer();boolean own=false;
        try{
            stage=Stage.AUTH_CONFIG;
            need(s instanceof DedicatedServer&&s.isSameThread()&&s.usesAuthentication());
            var d=(DedicatedServer)s;var p=d.getProperties();var ps=s.getPlayerList();
            // Exact dedicated effective profile validation needs externally
            // fetched Authlib PROFILE_KEY. Closed actor-free seed/cold
            // assert configuration, not that any player can authenticate.
            need(p.onlineMode&&p.enforceSecureProfile&&(!MODE.equals("player")||s.enforceSecureProfile()));
            stage=Stage.ROOT;
            nonce=System.getProperty("tlc.acoustic.nonce","");need(nonce.matches("[a-f0-9]{32}"));
            root=Path.of(System.getProperty("tlc.acoustic.root",""));
            need(root.isAbsolute()&&root.normalize().equals(root)&&root.toRealPath().equals(root)&&Files.isDirectory(root,LinkOption.NOFOLLOW_LINKS)&&Path.of("").toRealPath().equals(root));
            String name="tlc-acoustic-"+nonce;Path world=s.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize();
            need(world.toRealPath().equals(world)&&world.equals(root.resolve(name))&&p.levelName.equals(name));
            stage=Stage.SEAL;need(read(root.resolve(".tlc-acoustic-seal"),128).equals("TLC_ACOUSTIC "+MODE+" "+nonce+"\n"));
            stage=Stage.SERVER_SCOPE;need("127.0.0.1".equals(s.getLocalIp())&&p.serverIp.equals("127.0.0.1")&&(MODE.equals("player")?p.serverPort==25588:p.serverPort==0)
                &&p.gamemode==GameType.SURVIVAL&&p.forceGameMode&&p.difficulty==Difficulty.PEACEFUL&&!s.isPvpAllowed()
                &&p.enforceWhitelist&&ps.isUsingWhitelist()&&ps.getOps().getUserList().length==0&&!p.enableRcon&&!p.enableQuery&&!p.enableStatus&&!p.enableJmxMonitoring
                &&ps.getPlayers().isEmpty()&&p.maxPlayers>=1&&p.maxPlayers<=4
                &&(MODE.equals("player")?ps.getWhiteListNames().length>=1&&ps.getWhiteListNames().length<=4:ps.getWhiteListNames().length==0));
            stage=Stage.LEVEL_SCOPE;ServerLevel l=s.overworld();need(l.dimension().equals(Level.OVERWORLD)&&l.getSeed()==SEED&&l.getChunkSource().getGenerator() instanceof FlatLevelSource&&l.getForcedChunks().isEmpty()&&l.getDifficulty()==Difficulty.PEACEFUL&&s.getDefaultGameType()==GameType.SURVIVAL&&l.players().isEmpty());
            own=true;
            if(!MODE.equals("player"))System.out.println("TLC_ACOUSTIC_CLOSED_PROFILE mode="+MODE+" configured=1 effective=not_tested actors=0");
            stage=Stage.RECIPE;fixture=AcousticFixture.load();
            if(MODE.equals("seed")){
                need(absent(root.resolve(".acoustic-pending"))&&absent(root.resolve(".acoustic-ready"))&&absent(root.resolve(".acoustic-player-entered")));
                stage=Stage.SEED_PREFLIGHT;fixture.preflight(l);stage=Stage.JOURNAL;newFile(root.resolve(".acoustic-pending"),"TLC_ACOUSTIC_PENDING "+nonce+" "+AcousticFixture.RECIPE+"\n");
                stage=Stage.RULES;l.getGameRules().getRule(GameRules.RULE_DOMOBSPAWNING).set(false,s);
                l.getGameRules().getRule(GameRules.RULE_DOFIRETICK).set(false,s);
                stage=Stage.INSTALL;fixture.install(l);settle=l.getGameTime()+40;
            }else{
                stage=Stage.RULES;need(!l.getGameRules().getBoolean(GameRules.RULE_DOMOBSPAWNING)&&!l.getGameRules().getBoolean(GameRules.RULE_DOFIRETICK));
                stage=Stage.JOURNAL;need(read(root.resolve(".acoustic-pending"),160).equals("TLC_ACOUSTIC_PENDING "+nonce+" "+AcousticFixture.RECIPE+"\n"));
                ready();
                if(MODE.equals("cold")){
                    stage=Stage.COLD_VERIFY;need(absent(root.resolve(".acoustic-player-entered")));fixture.verify(l);settle=l.getGameTime()+40;
                }else{
                    // First opening is a copy backed by independently sealed seed/cold proof.
                    // Later player saves are NEVER refilled, restored or rewritten by this mod.
                    stage=Stage.PLAYER_OPEN;String playerSeal="TLC_ACOUSTIC_PLAYER "+nonce+" "+AcousticFixture.RECIPE+"\n";
                    Path opened=root.resolve(".acoustic-player-entered");
                    if(absent(opened)){fixture.verify(l);newFile(opened,playerSeal);}
                    else need(read(opened,160).equals(playerSeal));
                    System.out.println("TLC_ACOUSTIC_PLAYER_HOST_READY gameplay_proof=0 listening=0");
                }
            }
            active=l;
        }catch(Exception failure){
            refusal();
            if(own)s.halt(false);
        }
    }
    private static boolean scoped(ServerLevel l){
        if(l==null||!(l.getServer() instanceof DedicatedServer s)||!s.isSameThread()||s.overworld()!=l||
            !l.dimension().equals(Level.OVERWORLD)||!s.usesAuthentication())return false;
        var p=s.getProperties();var ps=s.getPlayerList();
        return p.onlineMode&&p.enforceSecureProfile&&(!MODE.equals("player")||s.enforceSecureProfile())&&"127.0.0.1".equals(s.getLocalIp())&&p.serverIp.equals("127.0.0.1")&&(MODE.equals("player")?p.serverPort==25588:p.serverPort==0)
            &&p.forceGameMode&&s.getDefaultGameType()==GameType.SURVIVAL&&l.getDifficulty()==Difficulty.PEACEFUL&&!s.isPvpAllowed()
            &&p.enforceWhitelist&&ps.isUsingWhitelist()&&ps.getOps().getUserList().length==0&&!p.enableRcon&&!p.enableQuery&&!p.enableStatus&&!p.enableJmxMonitoring
            &&p.maxPlayers>=1&&p.maxPlayers<=4&&l.getForcedChunks().isEmpty()
            &&!l.getGameRules().getBoolean(GameRules.RULE_DOMOBSPAWNING)&&!l.getGameRules().getBoolean(GameRules.RULE_DOFIRETICK)
            &&(MODE.equals("player")?ps.getWhiteListNames().length>=1&&ps.getWhiteListNames().length<=4:ps.getWhiteListNames().length==0);
    }
    private static boolean allowed(ServerPlayer p){
        if(active==null||!MODE.equals("player")||!scoped(active))return false;
        var s=active.getServer();var ps=s.getPlayerList();
        // Survival death/respawn is a legitimate player action; do not
        // disconnect solely because the live authenticated player has died.
        return p!=null&&!(p instanceof FakePlayer)&&p.serverLevel()==active&&p.connection!=null&&p.connection.isAcceptingMessages()
            &&ps.getPlayer(p.getUUID())==p&&ps.isWhiteListed(p.getGameProfile())
            &&p.gameMode.getGameModeForPlayer()==GameType.SURVIVAL&&!p.isSpectator();
    }
    @SubscribeEvent public static void login(PlayerEvent.PlayerLoggedInEvent e){
        if(active!=null&&e.getEntity() instanceof ServerPlayer p&&!allowed(p)){
            if(p.connection!=null)p.connection.disconnect(Component.literal("Laboratoire : accès refusé."));
            if(!MODE.equals("player")){
                ServerLevel l=active;stage=Stage.ACTOR_INTERFERENCE;refusal();active=null;l.getServer().halt(false);
            }
        }
    }
    @SubscribeEvent public static void tick(LevelTickEvent.Post e){
        if(active==null||e.getLevel()!=active)return;
        ServerLevel l=active;MinecraftServer s=l.getServer();
        try{
            stage=Stage.TICK_SCOPE;need(scoped(l));
            if(MODE.equals("player")){
                for(ServerPlayer p:List.copyOf(s.getPlayerList().getPlayers()))if(!allowed(p)&&p.connection!=null)p.connection.disconnect(Component.literal("Laboratoire : accès refusé."));
                return;
            }
            stage=Stage.ACTOR_INTERFERENCE;need(s.getPlayerList().getPlayers().isEmpty()&&l.players().isEmpty()&&l.getForcedChunks().isEmpty());
            if(settle<0||l.getGameTime()<settle)return;
            settle=-1;stage=Stage.SETTLE_VERIFY;fixture.verify(l);
            if(MODE.equals("seed")){
                stage=Stage.READY_MARKER;
                // Never delete the attempt marker. A seed retry refuses
                // pending or ready; external clean-save + stopped-tree proof
                // is required to copy both markers into a fresh cold root.
                need(read(root.resolve(".acoustic-pending"),160).equals("TLC_ACOUSTIC_PENDING "+nonce+" "+AcousticFixture.RECIPE+"\n"));
                newFile(root.resolve(".acoustic-ready"),header());
                System.out.println("TLC_ACOUSTIC_SEED_CHECKED blocks=129 guards=1518 discs=1 door=closed note=unpowered jukebox=empty players=0 listening=0");
            }else System.out.println("TLC_ACOUSTIC_COLD_CHECKED blocks=129 guards=1518 discs=1 door=closed note=unpowered jukebox=empty players=0 listening=0");
            stage=Stage.SHUTDOWN;active=null;s.halt(false);
        }catch(Exception failure){
            refusal();active=null;s.halt(false);
        }
    }
    @SubscribeEvent public static void stop(ServerStoppingEvent e){if(active!=null&&e.getServer()==active.getServer())active=null;}
}
