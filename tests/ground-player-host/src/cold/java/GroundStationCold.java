package fr.tlc.playlab;
import java.nio.file.*;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.levelgen.FlatLevelSource;
import net.minecraft.world.level.storage.LevelResource;
import net.neoforged.fml.ModList;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.server.ServerStartedEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;
/** Cold witness only. Requires separately imported disposable copy; no world authoring. */
@Mod("tlc_ground_station_cold")
public final class GroundStationCold {
    private static final String P="tlc.qa.ground289.cold.";
    private DedicatedServer server;
    private ServerLevel level; private UUID expected; private Path root;
    private int ticks; private boolean terminal;
    private static void need(boolean b){if(!b)throw new IllegalStateException("guard refused");}
    public GroundStationCold(){
        if(Boolean.getBoolean(P+"armed")){NeoForge.EVENT_BUS.addListener(this::start);NeoForge.EVENT_BUS.addListener(this::tick);}
    }
    private static boolean mod(String id,String version){return ModList.get().getModContainerById(id).map(v->v.getModInfo().getVersion().toString().equals(version)).orElse(false);}
    private Object call(Object o,String m)throws ReflectiveOperationException{return o.getClass().getMethod(m).invoke(o);}
    private void scope(){
        var props=server.getProperties(); var players=server.getPlayerList();
        need(server.isSameThread()&&server.usesAuthentication()&&props.levelName.equals("tlc-ground-station-289")&&props.serverPort==0&&props.serverIp.equals("127.0.0.1")
             &&!props.enableQuery&&!props.enableRcon&&!props.enableStatus&&!props.enableJmxMonitoring&&props.enforceWhitelist
             &&players.isUsingWhitelist()&&players.getWhiteListNames().length==0&&players.getOps().getUserList().length==0
             &&players.getPlayerCount()==0&&level.players().isEmpty()&&props.maxPlayers==1&&level.getSeed()==2892026L
             &&level.getChunkSource().getGenerator() instanceof FlatLevelSource&&level.dimension().location().toString().equals("minecraft:overworld")
             &&mod("minecraft","1.21.1")&&mod("neoforge","21.1.268")&&mod("create","6.0.10")&&mod("sable","2.0.6")&&mod("aeronautics_bundled","1.3.3")
             &&!ModList.get().isLoaded("tlc_ground_station_prepare")&&!ModList.get().isLoaded("tlc_gametest"));
    }
    private void start(ServerStartedEvent e){
        if(!(e.getServer() instanceof DedicatedServer ds))throw new IllegalStateException("dedicated required");
        server=ds;level=ds.overworld();
        try{
            scope();
            root=server.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize();
            Path target=Path.of(System.getProperty(P+"root",""));
            need(target.isAbsolute()&&target.equals(root)&&root.toRealPath().equals(root));
            expected=UUID.fromString(System.getProperty(P+"uuid",""));
            need(expected.toString().equals(System.getProperty(P+"uuid")));
            need(!Files.exists(root.resolve(".tlc-ground-prepare-candidate"))&&!Files.exists(root.resolve(".tlc-ground-prepare-started")));
        }catch(Exception e2){fail();}
    }
    private void tick(ServerTickEvent.Post e){
        if(terminal||server==null||expected==null)return;
        try{
            scope();if(++ticks!=100)return;
            var container=GroundWitness.container(level);
            var bodies=container.bodies();need(bodies.size()==1&&container.occupied().cardinality()==1);
            Object body=bodies.get(0);need(expected.equals(call(body,"getUniqueId"))&&call(body,"getLevel")==level);
            BlockPos center=(BlockPos)call(call(body,"getPlot"),"getCenterBlock");
            GroundWitness.verify(level,center);
            terminal=true;System.out.println("TLC_GROUND_COLD candidate=1 uuid_match=1 body=1 layout=53 brake=4 neutral=1 fuel_empty=1 player=0 author=0");
            server.halt(false);
        }catch(Exception e2){fail();}
    }
    private void fail(){terminal=true;System.out.println("TLC_GROUND_COLD refused candidate=0");server.halt(false);}
}
