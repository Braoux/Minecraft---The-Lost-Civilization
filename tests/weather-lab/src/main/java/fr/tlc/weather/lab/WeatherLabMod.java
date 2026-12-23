package fr.tlc.weather.lab;

import java.nio.file.*;
import java.nio.file.attribute.BasicFileAttributes;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.Difficulty;
import net.minecraft.world.level.levelgen.FlatLevelSource;
import net.minecraft.world.level.storage.LevelResource;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.fml.common.Mod;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.event.level.LevelEvent;
import net.neoforged.neoforge.event.server.ServerStartedEvent;
import net.neoforged.neoforge.event.server.ServerStoppingEvent;
import net.neoforged.neoforge.event.tick.LevelTickEvent;

/** Separate weather lab candidate. No default activation, no game/CI run yet. */
@Mod("tlc_weather_lab")
@EventBusSubscriber(modid="tlc_weather_lab")
public final class WeatherLabMod {
    private static final boolean ACTIVATION=false;
    private static final String MODE=System.getProperty("tlc.weather.mode","");
    private static final WeatherLab LAB=new WeatherLab();
    private static ServerLevel active;
    public WeatherLabMod(){}
    private static boolean armed(){return ACTIVATION&&(MODE.equals("smoke")||MODE.equals("player"));}
    private static void need(boolean v){if(!v)throw new IllegalStateException("weather lab refused");}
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
    @SubscribeEvent public static void start(ServerStartedEvent e){
        if(!armed())return;
        MinecraftServer s=e.getServer();
        boolean own=false;String phase="AUTH";
        try{
            need(s instanceof DedicatedServer&&s.isSameThread()&&s.usesAuthentication());
            var d=(DedicatedServer)s;var props=d.getProperties();var ps=s.getPlayerList();
            phase="PROFILE_CONFIG";need(props.onlineMode&&props.enforceSecureProfile);
            // No actors in network-isolated smoke: service keys cannot be fetched.
            // Player mode still requires actual effective profile-key validation.
            phase="PROFILE_EFFECTIVE";if(MODE.equals("player"))need(s.enforceSecureProfile());
            phase="NONCE";
            String nonce=System.getProperty("tlc.weather.nonce","");
            need(nonce.matches("[a-f0-9]{32}"));
            phase="ROOT";Path root=Path.of(System.getProperty("tlc.weather.root",""));
            need(root.isAbsolute()&&root.normalize().equals(root)&&root.toRealPath().equals(root)&&Files.isDirectory(root,LinkOption.NOFOLLOW_LINKS)&&Path.of("").toRealPath().equals(root));
            phase="WORLD_PATH";String worldName="tlc-weather-lab-"+nonce;
            Path world=s.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize();
            need(world.toRealPath().equals(world)&&world.equals(root.resolve(worldName))&&props.levelName.equals(worldName));
            phase="SEAL";Path seal=root.resolve(".tlc-weather-lab-seal");
            nativeFile(seal,"TLC_WEATHER "+MODE+" "+nonce+"\n");
            // Player path currently limited to loopback ordinary dedicated test;
            // separate future Docker launcher must prove same local-only bindings.
            phase="BIND";need(props.serverIp.equals("127.0.0.1")&&(MODE.equals("smoke")?props.serverPort==0:props.serverPort==25586));
            phase="GAME_MODE";need(props.gamemode==GameType.ADVENTURE&&props.forceGameMode&&props.difficulty==Difficulty.PEACEFUL);
            phase="WHITELIST";need(props.enforceWhitelist&&ps.isUsingWhitelist()&&ps.getOps().getUserList().length==0);
            phase="SERVICES";need(!props.enableRcon&&!props.enableQuery&&!props.enableStatus&&!props.enableJmxMonitoring);
            phase="ROSTER";need(ps.getPlayers().isEmpty()&&props.maxPlayers<=4&&props.maxPlayers>=1
                &&(MODE.equals("smoke")?ps.getWhiteListNames().length==0:ps.getWhiteListNames().length>=1&&ps.getWhiteListNames().length<=4));
            phase="WORLD_ID";var l=s.overworld();need(l.dimension().equals(Level.OVERWORLD)&&l.getSeed()==5162026L
                &&l.getChunkSource().getGenerator() instanceof FlatLevelSource&&l.getForcedChunks().isEmpty()
                &&l.getDifficulty()==Difficulty.PEACEFUL&&s.getDefaultGameType()==GameType.ADVENTURE&&l.players().isEmpty());
            own=true;
            Path ready=root.resolve(".weather-installed"),installing=root.resolve(".weather-installing");
            String attempt="TLC_WEATHER_INSTALL "+MODE+" "+nonce+"\n",marker="TLC_WEATHER_READY "+MODE+" "+nonce+"\n";
            phase="EXISTING_MARKERS";if(Files.exists(ready,LinkOption.NOFOLLOW_LINKS)){
                nativeFile(installing,attempt);nativeFile(ready,marker);
                phase="EXISTING_RULES";need(!l.getGameRules().getBoolean(GameRules.RULE_DOMOBSPAWNING)&&!l.getGameRules().getBoolean(GameRules.RULE_WEATHER_CYCLE)
                    &&!l.getGameRules().getBoolean(GameRules.RULE_DAYLIGHT)&&!l.getGameRules().getBoolean(GameRules.RULE_DOFIRETICK)
                    &&l.getSharedSpawnPos().equals(WeatherLab.spawn()));
                phase="PREFLIGHT_EXISTING";WeatherLab.preflight(l,true);
            } else {
                phase="INSTALL_GUARD";need(!Files.exists(installing,LinkOption.NOFOLLOW_LINKS));
                phase="PREFLIGHT_NEW";WeatherLab.preflight(l,false);
                phase="INSTALLING_MARKER";exclusiveMarker(installing,attempt);
                phase="INSTALL";WeatherLab.install(l);
                phase="RULES";l.getGameRules().getRule(GameRules.RULE_DOMOBSPAWNING).set(false,s);
                l.getGameRules().getRule(GameRules.RULE_WEATHER_CYCLE).set(false,s);
                l.getGameRules().getRule(GameRules.RULE_DAYLIGHT).set(false,s);
                l.getGameRules().getRule(GameRules.RULE_DOFIRETICK).set(false,s);
                phase="READY_MARKER";exclusiveMarker(ready,marker);
            }
            phase="ENABLE";LAB.enable(l,MODE.equals("smoke"));active=l;
            System.out.println("TLC_WEATHER_LAB_READY fixture=1 actors=0 client=0");
        }catch(Exception failure){
            // Do not halt or mutate a wrong/unrecognized server.
            String detail="GUARD_OR_OTHER";
            if(failure.getClass()==IllegalStateException.class){
                String msg=failure.getMessage();
                for(String code:java.util.List.of("THREAD","CHUNK_ABSENT","GROUND","BLOCK_ENTITY","BLOCK_STATE","ENTITY_PRESENT","SET_BLOCK","SPAWN","ENABLE_ACTORS","ENABLE_SCOPE","ENABLE_FIXTURE"))
                    if(("WEATHER_DIAG:"+code).equals(msg))detail=code;
            }
            System.out.println("TLC_WEATHER_LAB_DIAG stage="+phase+" detail="+detail);
            System.out.println("TLC_WEATHER_LAB_REFUSED");
            if(own)s.halt(false);
        }
    }
    @SubscribeEvent public static void tick(LevelTickEvent.Post e){if(active!=null&&e.getLevel()==active)LAB.tick(active);}
    @SubscribeEvent(priority=EventPriority.LOWEST) public static void click(PlayerInteractEvent.RightClickBlock e){if(active!=null)LAB.click(e);}



    @SubscribeEvent public static void unload(LevelEvent.Unload e){if(active!=null){if(e.getLevel()==active){LAB.disable();active=null;}}}
    @SubscribeEvent public static void stop(ServerStoppingEvent e){if(active!=null&&e.getServer()==active.getServer()){LAB.disable();active=null;}}
}
