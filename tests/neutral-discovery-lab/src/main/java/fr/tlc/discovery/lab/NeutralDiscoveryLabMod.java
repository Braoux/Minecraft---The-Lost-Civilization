package fr.tlc.discovery.lab;

import java.nio.file.*;
import java.nio.file.attribute.BasicFileAttributes;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.GameType;
import net.minecraft.world.Difficulty;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.levelgen.FlatLevelSource;
import net.minecraft.world.level.storage.LevelResource;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.fml.common.Mod;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.RegisterCommandsEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.event.level.LevelEvent;
import net.neoforged.neoforge.event.server.ServerStartedEvent;
import net.neoforged.neoforge.event.server.ServerStoppingEvent;
import net.neoforged.neoforge.event.tick.LevelTickEvent;

/** Separate neutral lab candidate. No default activation, no game/CI run yet. */
@Mod("tlc_neutral_discovery_lab")
@EventBusSubscriber(modid="tlc_neutral_discovery_lab")
public final class NeutralDiscoveryLabMod {
    private static final boolean ACTIVATION=false;
    private static final String MODE=System.getProperty("tlc.neutral.discovery.mode","");
    private static final NeutralDiscoveryLab LAB=new NeutralDiscoveryLab();
    private static ServerLevel active;
    public NeutralDiscoveryLabMod(){}
    private static boolean armed(){return ACTIVATION&&(MODE.equals("smoke")||MODE.equals("player"));}
    private static boolean smoke(){return MODE.equals("smoke");}
    private static void need(boolean v){if(!v)throw new IllegalStateException("neutral lab refused");}
    // Linux dedicated host guard; platforms without native link-count
    // support fail closed until separately qualified host adapter exists.
    private static void nativeFile(Path p,String value)throws java.io.IOException{
        need(p.isAbsolute()&&p.normalize().equals(p)&&p.toRealPath().equals(p));
        BasicFileAttributes before=Files.readAttributes(p,BasicFileAttributes.class,LinkOption.NOFOLLOW_LINKS);
        need(before.isRegularFile()&&before.fileKey()!=null&&before.size()<=128
            &&((Number)Files.getAttribute(p,"unix:nlink",LinkOption.NOFOLLOW_LINKS)).longValue()==1);
        byte[] raw;try(var in=Files.newInputStream(p,LinkOption.NOFOLLOW_LINKS)){raw=in.readNBytes(129);}
        BasicFileAttributes after=Files.readAttributes(p,BasicFileAttributes.class,LinkOption.NOFOLLOW_LINKS);
        need(after.isRegularFile()&&before.fileKey().equals(after.fileKey())&&before.size()==after.size()
            &&before.lastModifiedTime().equals(after.lastModifiedTime())&&p.toRealPath().equals(p)
            &&((Number)Files.getAttribute(p,"unix:nlink",LinkOption.NOFOLLOW_LINKS)).longValue()==1
            &&java.util.Arrays.equals(raw,value.getBytes(StandardCharsets.US_ASCII)));
    }
    private static void exclusiveMarker(Path p,String value)throws java.io.IOException{
        Files.writeString(p,value,StandardCharsets.US_ASCII,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS);
        try(var f=FileChannel.open(p,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS)){f.force(true);}
        try(var parent=FileChannel.open(p.getParent(),StandardOpenOption.READ)){parent.force(true);}
        nativeFile(p,value);
    }
    @SubscribeEvent public static void register(RegisterCommandsEvent e){if(armed()&&!smoke())LAB.registerCommands(e);}
    @SubscribeEvent public static void start(ServerStartedEvent e){
        if(!armed())return;
        MinecraftServer s=e.getServer();
        boolean own=false;String gate="server_auth";
        try{
            need(s instanceof DedicatedServer&&s.isSameThread()&&s.usesAuthentication());
            var d=(DedicatedServer)s;var props=d.getProperties();var ps=s.getPlayerList();
            // Offline smoke deliberately never exposes actors or consent commands.
            // Authlib profile keys may be unavailable in the closed network; the
            // configured policy still must be true. Real player mode requires
            // effective profile-key validation and uses the original lifecycle.
            need(props.enforceSecureProfile&&(smoke()||s.enforceSecureProfile()));
            gate="root";
            String nonce=System.getProperty("tlc.neutral.discovery.nonce","");
            need(nonce.matches("[a-f0-9]{32}"));
            Path root=Path.of(System.getProperty("tlc.neutral.discovery.root",""));
            need(root.isAbsolute()&&root.normalize().equals(root)&&root.toRealPath().equals(root)&&Files.isDirectory(root,LinkOption.NOFOLLOW_LINKS)&&Path.of("").toRealPath().equals(root));
            gate="world_path";String worldName="tlc-neutral-discovery-"+nonce;
            Path world=s.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize();
            need(world.toRealPath().equals(world)&&world.equals(root.resolve(worldName))&&props.levelName.equals(worldName));
            gate="seal";Path seal=root.resolve(".tlc-neutral-discovery-seal");
            nativeFile(seal,"TLC_NEUTRAL_DISCOVERY "+MODE+" "+nonce+"\n");
            // Player path currently limited to loopback ordinary dedicated test;
            // separate future Docker launcher must prove same local-only bindings.
            gate="server_properties";
            need(props.serverIp.equals("127.0.0.1")&&(MODE.equals("smoke")?props.serverPort==0:props.serverPort==25585)
                &&props.enforceWhitelist&&ps.isUsingWhitelist()&&ps.getOps().getUserList().length==0
                &&!props.enableRcon&&!props.enableQuery&&!props.enableStatus&&!props.enableJmxMonitoring
                &&s.getDefaultGameType()==GameType.ADVENTURE&&ps.getPlayers().isEmpty()&&props.maxPlayers<=4&&props.maxPlayers>=1
                &&(MODE.equals("smoke")?ps.getWhiteListNames().length==0:ps.getWhiteListNames().length>=1&&ps.getWhiteListNames().length<=4));
            gate="world_scope";var l=s.overworld();need(l.dimension().equals(Level.OVERWORLD)&&l.getSeed()==5052026L
                &&l.getChunkSource().getGenerator() instanceof FlatLevelSource&&l.getForcedChunks().isEmpty()
                &&l.getDifficulty()==Difficulty.PEACEFUL&&l.players().isEmpty());
            own=true;gate="markers";
            Path ready=root.resolve(".neutral-discovery-installed"),installing=root.resolve(".neutral-discovery-installing");
            String marker="TLC_NEUTRAL_DISCOVERY_READY "+MODE+" "+nonce+"\n",attempt="TLC_NEUTRAL_DISCOVERY_INSTALL "+MODE+" "+nonce+"\n";
            if(Files.exists(ready,LinkOption.NOFOLLOW_LINKS)){
                nativeFile(installing,attempt);nativeFile(ready,marker);
                need(!l.getGameRules().getBoolean(GameRules.RULE_DOMOBSPAWNING)&&l.getSharedSpawnPos().equals(NeutralDiscoveryFixture.spawn()));
                gate="cold_fixture";NeutralDiscoveryFixture.verify(l);
                gate="cold_recap";NeutralDiscoveryLab.preflightRecap(s,!smoke());
            } else {
                // Refuse existing/partial terrain and inherited recap read-only first.
                // Exclusive fsynced attempt marker prevents blind retry of a partial
                // installation, even before its first terrain write.
                need(!Files.exists(installing,LinkOption.NOFOLLOW_LINKS));
                gate="preflight";NeutralDiscoveryFixture.preflight(l);
                gate="recap";NeutralDiscoveryLab.preflightRecap(s,false);
                gate="attempt_marker";exclusiveMarker(installing,attempt);
                gate="install";NeutralDiscoveryFixture.install(l);
                l.getGameRules().getRule(GameRules.RULE_DOMOBSPAWNING).set(false,s);
                gate="ready_marker";exclusiveMarker(ready,marker);
            }
            gate="enable";
            if(smoke()){
                need(s.getPlayerList().getPlayers().isEmpty());
                // No actual players, no signed-message or private/public
                // observation lifecycle. This is native fixture proof only.
                System.out.println("TLC_NEUTRAL_DISCOVERY_SMOKE_SECURITY configured=1 effective_tested=0 players=0");
            }else LAB.enable(l,NeutralDiscoveryFixture.cells());
            active=l;
            System.out.println("TLC_NEUTRAL_DISCOVERY_LAB_READY fixture=8 actors=0 role_proof=0");
        }catch(Exception failure){
            // Do not halt or mutate a wrong/unrecognized server.
            System.out.println("TLC_NEUTRAL_DISCOVERY_LAB_REFUSED gate="+gate);
            if(own)s.halt(false);
        }
    }
    @SubscribeEvent public static void tick(LevelTickEvent.Post e){
        if(active==null)return;
        if(e.getLevel()==active){
            MinecraftServer s=active.getServer();var ps=s.getPlayerList();
            boolean safe=s.usesAuthentication()&&ps.isUsingWhitelist()&&ps.getOps().getUserList().length==0
                &&s.getDefaultGameType()==GameType.ADVENTURE&&active.getDifficulty()==Difficulty.PEACEFUL
                &&(smoke()?ps.getPlayers().isEmpty()&&ps.getWhiteListNames().length==0:s.enforceSecureProfile());
            if(!safe){
                System.out.println("TLC_NEUTRAL_DISCOVERY_LAB_REFUSED gate=runtime_auth");
                s.halt(false);return;
            }
        }
        if(!smoke())LAB.afterLevelTick(e);
    }
    @SubscribeEvent public static void login(PlayerEvent.PlayerLoggedInEvent e){
        if(active!=null&&smoke()&&e.getEntity() instanceof net.minecraft.server.level.ServerPlayer p){
            if(p.connection!=null)p.connection.disconnect(net.minecraft.network.chat.Component.literal("Laboratoire fermé."));
            System.out.println("TLC_NEUTRAL_DISCOVERY_LAB_REFUSED gate=runtime_auth");
            active.getServer().halt(false);
        }
    }
    @SubscribeEvent(priority=EventPriority.LOWEST) public static void click(PlayerInteractEvent.RightClickBlock e){if(active!=null&&!smoke())LAB.rightClick(e);}
    @SubscribeEvent public static void logout(PlayerEvent.PlayerLoggedOutEvent e){if(active!=null&&!smoke())LAB.logout(e);}
    @SubscribeEvent public static void dimension(PlayerEvent.PlayerChangedDimensionEvent e){if(active!=null&&!smoke())LAB.dimensionChanged(e);}
    @SubscribeEvent public static void clone(PlayerEvent.Clone e){if(active!=null&&!smoke())LAB.cloned(e);}
    @SubscribeEvent public static void unload(LevelEvent.Unload e){if(active!=null){if(!smoke())LAB.unloaded(e);if(e.getLevel()==active)active=null;}}
    @SubscribeEvent public static void stop(ServerStoppingEvent e){if(active!=null){if(!smoke())LAB.stopping(e);active=null;}}
}
