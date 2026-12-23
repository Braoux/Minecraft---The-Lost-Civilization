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
            need(s instanceof DedicatedServer&&s.isSameThread()&&s.usesAuthentication()&&s.enforceSecureProfile());
            var d=(DedicatedServer)s;var p=d.getProperties();var ps=s.getPlayerList();
            nonce=System.getProperty("tlc.camp.nonce","");need(nonce.matches("[a-f0-9]{32}"));
            root=Path.of(System.getProperty("tlc.camp.root",""));
            need(root.isAbsolute()&&root.normalize().equals(root)&&root.toRealPath().equals(root)&&Files.isDirectory(root,LinkOption.NOFOLLOW_LINKS)&&Path.of("").toRealPath().equals(root));
            String name="tlc-camp-home-"+nonce;Path world=s.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize();
            need(world.toRealPath().equals(world)&&world.equals(root.resolve(name))&&p.levelName.equals(name));
            need(read(root.resolve(".tlc-camp-seal"),128).equals("TLC_CAMP "+MODE+" "+nonce+"\n"));
            need(p.serverIp.equals("127.0.0.1")&&(MODE.equals("player")?p.serverPort==25587:p.serverPort==0)
                &&p.gamemode==GameType.SURVIVAL&&p.forceGameMode&&p.difficulty==Difficulty.PEACEFUL&&!s.isPvpAllowed()
                &&p.enforceWhitelist&&ps.isUsingWhitelist()&&ps.getOps().getUserList().length==0&&!p.enableRcon&&!p.enableQuery&&!p.enableStatus&&!p.enableJmxMonitoring
                &&ps.getPlayers().isEmpty()&&p.maxPlayers>=1&&p.maxPlayers<=4
                &&(MODE.equals("player")?ps.getWhiteListNames().length>=1&&ps.getWhiteListNames().length<=4:ps.getWhiteListNames().length==0));
            ServerLevel l=s.overworld();need(l.dimension().equals(Level.OVERWORLD)&&l.getSeed()==SEED&&l.getChunkSource().getGenerator() instanceof FlatLevelSource&&l.getForcedChunks().isEmpty()&&l.getDifficulty()==Difficulty.PEACEFUL&&s.getDefaultGameType()==GameType.SURVIVAL&&l.players().isEmpty());
            own=true;fixture=CampFixture.load();
            if(MODE.equals("seed")){
                need(absent(root.resolve(".camp-pending"))&&absent(root.resolve(".camp-ready"))&&absent(root.resolve(".camp-player-entered")));
                fixture.preflight(l);newFile(root.resolve(".camp-pending"),"TLC_CAMP_PENDING "+nonce+" "+CampFixture.RECIPE+"\n");
                l.getGameRules().getRule(GameRules.RULE_DOMOBSPAWNING).set(false,s);
                l.getGameRules().getRule(GameRules.RULE_DOFIRETICK).set(false,s);
                identities=fixture.install(l);settle=l.getGameTime()+40;
            }else{
                need(!l.getGameRules().getBoolean(GameRules.RULE_DOMOBSPAWNING)&&!l.getGameRules().getBoolean(GameRules.RULE_DOFIRETICK));
                need(read(root.resolve(".camp-pending"),160).equals("TLC_CAMP_PENDING "+nonce+" "+CampFixture.RECIPE+"\n"));
                identities=ready();
                if(MODE.equals("cold")){
                    need(absent(root.resolve(".camp-player-entered")));fixture.verify(l,identities);settle=l.getGameTime()+40;
                }else{
                    // First opening is a copy backed by independently sealed seed/cold proof.
                    // Later player saves are NEVER refilled, restored or rewritten by this mod.
                    String playerSeal="TLC_CAMP_PLAYER "+nonce+" "+CampFixture.RECIPE+"\n";
                    Path opened=root.resolve(".camp-player-entered");
                    if(absent(opened)){fixture.verify(l,identities);newFile(opened,playerSeal);}
                    else need(read(opened,160).equals(playerSeal));
                    System.out.println("TLC_CAMP_PLAYER_HOST_READY role_proof=0 gameplay_proof=0");
                }
            }
            active=l;
        }catch(Exception failure){
            System.out.println("TLC_CAMP_HOST_REFUSED");
            if(own)s.halt(false);
        }
    }
    private static boolean scoped(ServerLevel l){
        if(l==null||!(l.getServer() instanceof DedicatedServer s)||!s.isSameThread()||s.overworld()!=l||
            !l.dimension().equals(Level.OVERWORLD)||!s.usesAuthentication()||!s.enforceSecureProfile())return false;
        var p=s.getProperties();var ps=s.getPlayerList();
        return p.serverIp.equals("127.0.0.1")&&(MODE.equals("player")?p.serverPort==25587:p.serverPort==0)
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
        if(active!=null&&e.getEntity() instanceof ServerPlayer p&&!allowed(p)&&p.connection!=null)p.connection.disconnect(Component.literal("Laboratoire : accès refusé."));
    }
    @SubscribeEvent public static void tick(LevelTickEvent.Post e){
        if(active==null||e.getLevel()!=active)return;
        ServerLevel l=active;MinecraftServer s=l.getServer();
        try{
            need(scoped(l));
            if(MODE.equals("player")){
                for(ServerPlayer p:List.copyOf(s.getPlayerList().getPlayers()))if(!allowed(p)&&p.connection!=null)p.connection.disconnect(Component.literal("Laboratoire : accès refusé."));
                return;
            }
            need(s.getPlayerList().getPlayers().isEmpty()&&l.players().isEmpty()&&l.getForcedChunks().isEmpty());
            if(settle<0||l.getGameTime()<settle)return;
            settle=-1;fixture.verify(l,identities);
            if(MODE.equals("seed")){
                // Never delete the attempt marker. A seed retry refuses
                // pending or ready; external clean-save + stopped-tree proof
                // is required to copy both markers into a fresh cold root.
                need(read(root.resolve(".camp-pending"),160).equals("TLC_CAMP_PENDING "+nonce+" "+CampFixture.RECIPE+"\n"));
                newFile(root.resolve(".camp-ready"),header()+identities.get(0)+"\n"+identities.get(1)+"\n");
                System.out.println("TLC_CAMP_SEED_CHECKED blocks=307 guards=3136 containers=4 untamed_animals=2 players=0");
            }else System.out.println("TLC_CAMP_COLD_CHECKED same_uuids=2 untamed_animals=2 players=0");
            active=null;s.halt(false);
        }catch(Exception failure){
            System.out.println("TLC_CAMP_HOST_REFUSED");active=null;s.halt(false);
        }
    }
    @SubscribeEvent public static void stop(ServerStoppingEvent e){if(active!=null&&e.getServer()==active.getServer())active=null;}
}
