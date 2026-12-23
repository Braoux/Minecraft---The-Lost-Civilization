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
    @SubscribeEvent public static void register(RegisterCommandsEvent e){if(armed())LAB.registerCommands(e);}
    @SubscribeEvent public static void start(ServerStartedEvent e){
        if(!armed())return;
        MinecraftServer s=e.getServer();
        boolean own=false;
        try{
            need(s instanceof DedicatedServer&&s.isSameThread()&&s.usesAuthentication()&&s.enforceSecureProfile());
            var d=(DedicatedServer)s;var props=d.getProperties();var ps=s.getPlayerList();
            String nonce=System.getProperty("tlc.neutral.discovery.nonce","");
            need(nonce.matches("[a-f0-9]{32}"));
            Path root=Path.of(System.getProperty("tlc.neutral.discovery.root",""));
            need(root.isAbsolute()&&root.normalize().equals(root)&&root.toRealPath().equals(root)&&Files.isDirectory(root,LinkOption.NOFOLLOW_LINKS)&&Path.of("").toRealPath().equals(root));
            String worldName="tlc-neutral-discovery-"+nonce;
            Path world=s.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize();
            need(world.toRealPath().equals(world)&&world.equals(root.resolve(worldName))&&props.levelName.equals(worldName));
            Path seal=root.resolve(".tlc-neutral-discovery-seal");
            nativeFile(seal,"TLC_NEUTRAL_DISCOVERY "+MODE+" "+nonce+"\n");
            // Player path currently limited to loopback ordinary dedicated test;
            // separate future Docker launcher must prove same local-only bindings.
            need(props.serverIp.equals("127.0.0.1")&&(MODE.equals("smoke")?props.serverPort==0:props.serverPort==25585)
                &&props.enforceWhitelist&&ps.isUsingWhitelist()&&ps.getOps().getUserList().length==0
                &&!props.enableRcon&&!props.enableQuery&&!props.enableStatus&&!props.enableJmxMonitoring
                &&s.getDefaultGameType()==GameType.ADVENTURE&&ps.getPlayers().isEmpty()&&props.maxPlayers<=4&&props.maxPlayers>=1
                &&(MODE.equals("smoke")?ps.getWhiteListNames().length==0:ps.getWhiteListNames().length>=1&&ps.getWhiteListNames().length<=4));
            var l=s.overworld();need(l.dimension().equals(Level.OVERWORLD)&&l.getSeed()==5052026L
                &&l.getChunkSource().getGenerator() instanceof FlatLevelSource&&l.getForcedChunks().isEmpty()
                &&l.getDifficulty()==Difficulty.PEACEFUL&&l.players().isEmpty());
            own=true;
            Path ready=root.resolve(".neutral-discovery-installed"),installing=root.resolve(".neutral-discovery-installing");
            String marker="TLC_NEUTRAL_DISCOVERY_READY "+MODE+" "+nonce+"\n",attempt="TLC_NEUTRAL_DISCOVERY_INSTALL "+MODE+" "+nonce+"\n";
            if(Files.exists(ready,LinkOption.NOFOLLOW_LINKS)){
                nativeFile(installing,attempt);nativeFile(ready,marker);
                need(!l.getGameRules().getBoolean(GameRules.RULE_DOMOBSPAWNING)&&l.getSharedSpawnPos().equals(NeutralDiscoveryFixture.spawn()));
                NeutralDiscoveryFixture.verify(l);
                NeutralDiscoveryLab.preflightRecap(s,true);
            } else {
                // Refuse existing/partial terrain and inherited recap read-only first.
                // Exclusive fsynced attempt marker prevents blind retry of a partial
                // installation, even before its first terrain write.
                need(!Files.exists(installing,LinkOption.NOFOLLOW_LINKS));
                NeutralDiscoveryFixture.preflight(l);
                NeutralDiscoveryLab.preflightRecap(s,false);
                exclusiveMarker(installing,attempt);
                NeutralDiscoveryFixture.install(l);
                l.getGameRules().getRule(GameRules.RULE_DOMOBSPAWNING).set(false,s);
                exclusiveMarker(ready,marker);
            }
            LAB.enable(l,NeutralDiscoveryFixture.cells());active=l;
            System.out.println("TLC_NEUTRAL_DISCOVERY_LAB_READY fixture=8 actors=0 role_proof=0");
        }catch(Exception failure){
            // Do not halt or mutate a wrong/unrecognized server.
            System.out.println("TLC_NEUTRAL_DISCOVERY_LAB_REFUSED");
            if(own)s.halt(false);
        }
    }
    @SubscribeEvent public static void tick(LevelTickEvent.Post e){if(active!=null)LAB.afterLevelTick(e);}
    @SubscribeEvent(priority=EventPriority.LOWEST) public static void click(PlayerInteractEvent.RightClickBlock e){if(active!=null)LAB.rightClick(e);}
    @SubscribeEvent public static void logout(PlayerEvent.PlayerLoggedOutEvent e){if(active!=null)LAB.logout(e);}
    @SubscribeEvent public static void dimension(PlayerEvent.PlayerChangedDimensionEvent e){if(active!=null)LAB.dimensionChanged(e);}
    @SubscribeEvent public static void clone(PlayerEvent.Clone e){if(active!=null)LAB.cloned(e);}
    @SubscribeEvent public static void unload(LevelEvent.Unload e){if(active!=null){LAB.unloaded(e);if(e.getLevel()==active)active=null;}}
    @SubscribeEvent public static void stop(ServerStoppingEvent e){if(active!=null){LAB.stopping(e);active=null;}}
}
