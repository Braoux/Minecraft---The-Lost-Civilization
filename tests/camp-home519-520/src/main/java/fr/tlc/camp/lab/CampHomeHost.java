package fr.tlc.camp.lab;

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

/** Separate synthetic seed/stock Survival laboratory. No default activation. */
@Mod("tlc_camp_home_lab")
@EventBusSubscriber(modid="tlc_camp_home_lab")
public final class CampHomeHost {
    private static final boolean ACTIVATION=false;
    private static final String MODE=System.getProperty("tlc.camp.mode","");
    private static final long SEED=5195202026L;
    private static ServerLevel active;
    private static CampFixture fixture;
    private static List<UUID> identities;
    private static Path root;
    private static String nonce;
    private static long settle=-1;
    private static boolean coldInitialPending=false;
    private enum Stage { AUTH_CONFIG, ROOT, SEAL, SERVER_SCOPE, LEVEL_SCOPE, RECIPE, SEED_PREFLIGHT, JOURNAL, RULES, INSTALL, COLD_VERIFY, COLD_ENTITY_VERIFY, PLAYER_OPEN, TICK_SCOPE, ACTOR_INTERFERENCE, SETTLE_VERIFY, READY_MARKER, SHUTDOWN }
    private static Stage stage=Stage.AUTH_CONFIG;
    private static void refusal(){
        System.out.println("TLC_CAMP_HOST_REFUSED stage="+stage+" fixture="+(fixture==null?"NONE":fixture.phase()));
    }
    public CampHomeHost(){}
    private static boolean armed(){return ACTIVATION&&Set.of("seed","cold","player").contains(MODE);}
    private static void need(boolean b){CampFixture.need(b);}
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
    private static String header(){return "TLC_CAMP_READY "+nonce+" "+CampFixture.RECIPE+"\n";}
    private static List<UUID> ready() throws Exception{
        String raw=read(root.resolve(".camp-ready"),256);
        need(raw.startsWith(header())&&raw.endsWith("\n"));
        String[] parts=raw.substring(header().length()).split("\n",-1);
        need(parts.length==3&&parts[2].isEmpty());
        UUID a=UUID.fromString(parts[0]),b=UUID.fromString(parts[1]);
        need(a.toString().equals(parts[0])&&b.toString().equals(parts[1])&&!a.equals(b));
        return List.of(a,b);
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
            // In 1.21.1 the dedicated animal flag is separate from natural
            // mob spawning. The fixture contains actual persistent animals.
            need(p.spawnAnimals&&s.isSpawningAnimals());
            stage=Stage.ROOT;
            nonce=System.getProperty("tlc.camp.nonce","");need(nonce.matches("[a-f0-9]{32}"));
            root=Path.of(System.getProperty("tlc.camp.root",""));
            need(root.isAbsolute()&&root.normalize().equals(root)&&root.toRealPath().equals(root)&&Files.isDirectory(root,LinkOption.NOFOLLOW_LINKS)&&Path.of("").toRealPath().equals(root));
            String name="tlc-camp-home-"+nonce;Path world=s.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize();
            need(world.toRealPath().equals(world)&&world.equals(root.resolve(name))&&p.levelName.equals(name));
            stage=Stage.SEAL;need(read(root.resolve(".tlc-camp-seal"),128).equals("TLC_CAMP "+MODE+" "+nonce+"\n"));
            stage=Stage.SERVER_SCOPE;need("127.0.0.1".equals(s.getLocalIp())&&p.serverIp.equals("127.0.0.1")&&(MODE.equals("player")?p.serverPort==25587:p.serverPort==0)
                &&p.gamemode==GameType.SURVIVAL&&p.forceGameMode&&p.difficulty==Difficulty.PEACEFUL&&!s.isPvpAllowed()
                &&p.enforceWhitelist&&ps.isUsingWhitelist()&&ps.getOps().getUserList().length==0&&!p.enableRcon&&!p.enableQuery&&!p.enableStatus&&!p.enableJmxMonitoring
                &&ps.getPlayers().isEmpty()&&p.maxPlayers>=1&&p.maxPlayers<=4
                &&(MODE.equals("player")?ps.getWhiteListNames().length>=1&&ps.getWhiteListNames().length<=4:ps.getWhiteListNames().length==0));
            stage=Stage.LEVEL_SCOPE;ServerLevel l=s.overworld();need(l.dimension().equals(Level.OVERWORLD)&&l.getSeed()==SEED&&l.getChunkSource().getGenerator() instanceof FlatLevelSource&&l.getForcedChunks().isEmpty()&&l.getDifficulty()==Difficulty.PEACEFUL&&s.getDefaultGameType()==GameType.SURVIVAL&&l.players().isEmpty());
            own=true;
            if(!MODE.equals("player"))System.out.println("TLC_CAMP_CLOSED_PROFILE mode="+MODE+" configured=1 effective=not_tested actors=0");
            stage=Stage.RECIPE;fixture=CampFixture.load();
            if(MODE.equals("seed")){
                need(absent(root.resolve(".camp-pending"))&&absent(root.resolve(".camp-ready"))&&absent(root.resolve(".camp-player-entered")));
                stage=Stage.SEED_PREFLIGHT;fixture.preflight(l);stage=Stage.JOURNAL;newFile(root.resolve(".camp-pending"),"TLC_CAMP_PENDING "+nonce+" "+CampFixture.RECIPE+"\n");
                stage=Stage.RULES;l.getGameRules().getRule(GameRules.RULE_DOMOBSPAWNING).set(false,s);
                l.getGameRules().getRule(GameRules.RULE_DOFIRETICK).set(false,s);
                need(!l.getGameRules().getBoolean(GameRules.RULE_DOMOBSPAWNING));
                stage=Stage.INSTALL;identities=fixture.install(l);settle=l.getGameTime()+40;
            }else{
                stage=Stage.RULES;need(!l.getGameRules().getBoolean(GameRules.RULE_DOMOBSPAWNING)&&!l.getGameRules().getBoolean(GameRules.RULE_DOFIRETICK));
                stage=Stage.JOURNAL;need(read(root.resolve(".camp-pending"),160).equals("TLC_CAMP_PENDING "+nonce+" "+CampFixture.RECIPE+"\n"));
                identities=ready();
                if(MODE.equals("cold")){
                    stage=Stage.COLD_VERIFY;need(absent(root.resolve(".camp-player-entered")));fixture.verifyStatic(l,identities);
                    // Entity sections can become visible after ServerStartedEvent.
                    // No repair or spawn is allowed: two full exact witnesses
                    // at bounded 40/80 ticks must identify the original animals.
                    coldInitialPending=true;settle=l.getGameTime()+40;
                }else{
                    // First opening is a copy backed by independently sealed seed/cold proof.
                    // Later player saves are NEVER refilled, restored or rewritten by this mod.
                    stage=Stage.PLAYER_OPEN;String playerSeal="TLC_CAMP_PLAYER "+nonce+" "+CampFixture.RECIPE+"\n";
                    Path opened=root.resolve(".camp-player-entered");
                    if(absent(opened)){fixture.verify(l,identities);newFile(opened,playerSeal);}
                    else need(read(opened,160).equals(playerSeal));
                    System.out.println("TLC_CAMP_PLAYER_HOST_READY role_proof=0 gameplay_proof=0");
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
        return p.onlineMode&&p.enforceSecureProfile&&p.spawnAnimals&&s.isSpawningAnimals()&&(!MODE.equals("player")||s.enforceSecureProfile())&&"127.0.0.1".equals(s.getLocalIp())&&p.serverIp.equals("127.0.0.1")&&(MODE.equals("player")?p.serverPort==25587:p.serverPort==0)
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
            if(MODE.equals("cold")&&coldInitialPending){
                stage=Stage.COLD_ENTITY_VERIFY;fixture.verify(l,identities);
                coldInitialPending=false;settle=l.getGameTime()+40;return;
            }
            settle=-1;stage=Stage.SETTLE_VERIFY;fixture.verify(l,identities);
            if(MODE.equals("seed")){
                stage=Stage.READY_MARKER;
                // Never delete the attempt marker. A seed retry refuses
                // pending or ready; external clean-save + stopped-tree proof
                // is required to copy both markers into a fresh cold root.
                need(read(root.resolve(".camp-pending"),160).equals("TLC_CAMP_PENDING "+nonce+" "+CampFixture.RECIPE+"\n"));
                newFile(root.resolve(".camp-ready"),header()+identities.get(0)+"\n"+identities.get(1)+"\n");
                System.out.println("TLC_CAMP_SEED_CHECKED blocks=307 guards=3136 containers=4 untamed_animals=2 players=0");
            }else System.out.println("TLC_CAMP_COLD_CHECKED same_uuids=2 untamed_animals=2 players=0");
            stage=Stage.SHUTDOWN;active=null;s.halt(false);
        }catch(Exception failure){
            refusal();active=null;s.halt(false);
        }
    }
    @SubscribeEvent public static void stop(ServerStoppingEvent e){if(active!=null&&e.getServer()==active.getServer())active=null;}
}
