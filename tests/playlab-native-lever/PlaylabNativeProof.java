package fr.tlc.proof;

import java.nio.file.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LeverBlock;
import net.minecraft.core.Direction;
import net.minecraft.world.level.block.entity.SignBlockEntity;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.levelgen.FlatLevelSource;
import net.minecraft.world.level.storage.LevelResource;
import net.minecraft.world.scores.ScoreHolder;
import net.neoforged.fml.ModList;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.common.IOUtilities;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.server.ServerStartedEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/** Public synthetic station only; never part of player pack. No RCON or player simulation. */
@Mod("tlc_playlab_native_proof")
public final class PlaylabNativeProof {
    private static final String P="tlc.qa.playlab284.", WORLD="tlc-playlab-native-284";
    private static final long SEED=2842026L;
    private static final int IMPOSSIBLE=Integer.MIN_VALUE;
    private static final List<String> LAYOUT_SCORES=List.of("hub_layout","station_layout");
    private static final List<String> RPM_SCORES=List.of("wheel","flow","upstream","downstream","clutchoff","clutchon");
    private static final Set<String> CORE=Set.of("create","sable","aeronautics_bundled","flywheel","ponder","sablecompanion","veil","aeronautics","offroad","simulated");
    private static final BlockPos HUB=new BlockPos(-4,70,0), STATION=new BlockPos(98,70,7);
    private static final BlockPos WHEEL=new BlockPos(100,72,0), UP=new BlockPos(101,72,0), CLUTCH=new BlockPos(102,72,0),
        COG=new BlockPos(103,72,0), SHAFT=new BlockPos(104,72,0), END=new BlockPos(105,72,0), LEVER=new BlockPos(102,73,1);
    private final Map<BlockPos,List<String>> signs=Map.of(
        new BlockPos(5,71,-1),List.of("ATELIER CREATE","Transmission","Marche sur or","pour entrer"),
        new BlockPos(0,71,-3),List.of("TLC LAB v1","Sans campagne","Stations prêtes","selon catalogue"),
        new BlockPos(96,71,5),List.of("TRANSMISSION","Observe la roue","Actionne le","levier deux fois"),
        new BlockPos(104,71,4),List.of("Roue en amont","Toujours active","Sortie stop puis","redémarre"),
        new BlockPos(94,71,7),List.of("HUB","Marche sur or","pour revenir",""),
        new BlockPos(110,71,7),List.of("RESET ATELIER","Marche sur rouge","Remet en état","cette station"));
    private DedicatedServer server;
    private ServerLevel level;
    private String mode;
    private boolean scoped,done;
    private long started,deadline;
    private int phase,stable;
    private String lastObservation;
    private boolean firstObservation;
    private Class<?> kinetic;

    public PlaylabNativeProof(){
        if(System.getProperty(P+"mode")!=null){
            NeoForge.EVENT_BUS.addListener(this::started);NeoForge.EVENT_BUS.addListener(this::tick);
        }
    }
    private static void must(boolean condition){if(!condition)throw new IllegalStateException("284 guard refused");}
    private static boolean mod(String id,String expected){
        return ModList.get().getModContainerById(id).map(m->expected.equals(m.getModInfo().getVersion().toString())).orElse(false);
    }
    private void guard(){
        must(server.isSameThread()&&server.usesAuthentication()&&server.getPlayerList().getPlayerCount()==0&&level.players().isEmpty());
        var props=server.getProperties();var players=server.getPlayerList();
        must(WORLD.equals(props.levelName)&&"127.0.0.1".equals(props.serverIp)&&"127.0.0.1".equals(server.getLocalIp())
            &&props.serverPort==0&&!props.enableRcon&&!props.enableQuery&&props.enforceWhitelist
            &&players.isUsingWhitelist()&&players.getWhiteListNames().length==0&&players.getOps().getUserList().length==0
            &&level.getSeed()==SEED&&"minecraft:overworld".equals(level.dimension().location().toString())
            &&level.getChunkSource().getGenerator() instanceof FlatLevelSource);
        must(mod("minecraft","1.21.1")&&mod("neoforge","21.1.268")&&mod("create","6.0.10")
            &&mod("sable","2.0.6")&&mod("aeronautics_bundled","1.3.3")&&CORE.stream().allMatch(ModList.get()::isLoaded));
        must(server.getPackRepository().getSelectedIds().contains("file/tlc_playlab"));
    }
    private void started(ServerStartedEvent e){
        if(!(e.getServer() instanceof DedicatedServer s)){System.out.println("TLC_284_NATIVE_REFUSED");return;}
        server=s;level=s.overworld();
        try{
            guard();mode=System.getProperty(P+"mode","");
            must(Set.of("stage","clone").contains(mode));
            String nonce=System.getProperty(P+"nonce","");
            Path root=Path.of(System.getProperty(P+"root",""));
            must(nonce.matches("[0-9a-f]{32}")&&root.isAbsolute()&&root.normalize().equals(root)&&root.toRealPath().equals(root)
                &&root.getFileName().toString().equals(WORLD+"-"+nonce));
            Path world=root.resolve(WORLD), marker=root.resolve(".tlc-284-native-proof");
            must(world.toRealPath().equals(world)&&server.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize().equals(world));
            byte[] expected=("TLC_PLAYLAB_NATIVE_284_V1\n"+nonce+"\n"+mode+"\n").getBytes(StandardCharsets.US_ASCII);
            must(Files.isRegularFile(marker,LinkOption.NOFOLLOW_LINKS)&&Files.size(marker)==expected.length);
            try(var in=Files.newInputStream(marker,LinkOption.NOFOLLOW_LINKS)){must(Arrays.equals(in.readNBytes(expected.length+1),expected));}
            scoped=true;
            kinetic=Class.forName("com.simibubi.create.content.kinetics.base.KineticBlockEntity");
            started=System.nanoTime();deadline=level.getGameTime()+500;
            if(mode.equals("stage")){
                must(level.getForcedChunks().isEmpty()&&server.getScoreboard().getObjective("tlc_lab")==null);
                command("function tlc_playlab:install");
                System.out.println("TLC_284_NATIVE_INSTALL_REQUESTED");
            }else{
                must(forcedSet()&&server.getScoreboard().getObjective("tlc_lab")!=null);
            }
        }catch(Exception failure){finish(false);}
    }
    private void command(String cmd){
        guard();
        server.getCommands().performPrefixedCommand(server.createCommandSourceStack().withLevel(level).withSuppressedOutput(),cmd);
    }
    private boolean forcedSet(){
        var held=level.getForcedChunks();if(held.size()!=10)return false;
        for(int x:new int[]{-1,0,5,6,7})for(int z:new int[]{-1,0})
            if(!held.contains(ChunkPos.asLong(x,z)))return false;
        return true;
    }
    private boolean forced(){
        if(!forcedSet())return false;
        for(int x:new int[]{-1,0,5,6,7})for(int z:new int[]{-1,0})
            if(level.getChunkSource().getChunkNow(x,z)==null)return false;
        return true;
    }
    private int score(String key){
        var board=server.getScoreboard();var objective=board.getObjective("tlc_lab");must(objective!=null);
        var value=board.getPlayerScoreInfo(ScoreHolder.forNameOnly("#"+key),objective);must(value!=null);return value.value();
    }
    /** Poison every score before invoking the exact synchronous witness function.
     * A command no-op or partial execution cannot reuse prior-stage or cloned scoreboard values. */
    private Map<String,Integer> freshScores(boolean layout){
        guard();
        var board=server.getScoreboard();var objective=board.getObjective("tlc_lab");must(objective!=null);
        var keys=layout?LAYOUT_SCORES:RPM_SCORES;
        for(String key:keys){
            board.getOrCreatePlayerScore(ScoreHolder.forNameOnly("#"+key),objective).set(IMPOSSIBLE);
            must(score(key)==IMPOSSIBLE);
        }
        command(layout?"function tlc_playlab:smoke_layout":"function tlc_playlab:smoke");
        var fresh=new HashMap<String,Integer>();
        for(String key:keys){
            int value=score(key);must(value!=IMPOSSIBLE);fresh.put(key,value);
        }
        return Map.copyOf(fresh);
    }
    private boolean block(BlockPos p,String id){return BuiltInRegistries.BLOCK.getKey(level.getBlockState(p).getBlock()).equals(ResourceLocation.parse(id));}
    private void layout(){
        var fresh=freshScores(true);
        must(fresh.get("hub_layout")==9&&fresh.get("station_layout")==27&&level.getSharedSpawnPos().equals(new BlockPos(0,71,0)));
        for(var e:signs.entrySet()){
            must(level.getBlockEntity(e.getKey()) instanceof SignBlockEntity);
            var sign=(SignBlockEntity)level.getBlockEntity(e.getKey());
            for(int i=0;i<4;i++)must(sign.getFrontText().getMessage(i,false).getString().equals(e.getValue().get(i)));
        }
        must(block(WHEEL,"create:water_wheel")&&level.getBlockState(WHEEL).getValue(BlockStateProperties.FACING)==net.minecraft.core.Direction.EAST);
        for(var p:List.of(UP,SHAFT))must(block(p,"create:shaft")&&level.getBlockState(p).getValue(BlockStateProperties.AXIS)==net.minecraft.core.Direction.Axis.X);
        for(var p:List.of(COG,END))must(block(p,"create:cogwheel")&&level.getBlockState(p).getValue(BlockStateProperties.AXIS)==net.minecraft.core.Direction.Axis.X);
        must(block(CLUTCH,"create:clutch")&&level.getBlockState(CLUTCH).getValue(BlockStateProperties.AXIS)==net.minecraft.core.Direction.Axis.X
            &&level.getBlockState(LEVER).is(Blocks.LEVER)
            &&level.getBlockState(LEVER).getValue(BlockStateProperties.ATTACH_FACE)==net.minecraft.world.level.block.state.properties.AttachFace.FLOOR
            &&level.getBlockState(LEVER).getValue(BlockStateProperties.HORIZONTAL_FACING)==net.minecraft.core.Direction.NORTH
            &&level.getBlockState(new BlockPos(100,71,-4)).is(Blocks.WATER)
            &&level.getFluidState(new BlockPos(100,71,-4)).isSource());
    }
    private double read(BlockPos p,String method)throws Exception{
        var be=level.getBlockEntity(p);must(be!=null&&kinetic.isInstance(be));
        double value=((Number)be.getClass().getMethod(method).invoke(be)).doubleValue();
        must(Double.isFinite(value));return value;
    }
    private static boolean close(double a,double b){return Math.abs(a-b)<0.001;}
    private boolean witness(boolean on)throws Exception{
        var fresh=freshScores(false);
        double generated=read(WHEEL,"getGeneratedSpeed"),wheel=read(WHEEL,"getSpeed"),up=read(UP,"getSpeed"),
            clutchRpm=read(CLUTCH,"getSpeed"),cog=read(COG,"getSpeed"),shaft=read(SHAFT,"getSpeed"),end=read(END,"getSpeed");
        boolean powered=level.getBlockState(CLUTCH).getValue(BlockStateProperties.POWERED);
        boolean lever=level.getBlockState(LEVER).getValue(BlockStateProperties.POWERED);
        boolean signal=level.hasNeighborSignal(CLUTCH);
        int supportSignal=level.getSignal(LEVER.below(),Direction.SOUTH);
        // Keep exact datapack witnesses and independently corroborate actual public kinetic state.
        var wheelEntity=level.getBlockEntity(WHEEL);
        must(wheelEntity!=null);
        int actualFlow=wheelEntity.getClass().getField("flowScore").getInt(wheelEntity);
        if(phase==3||phase==4){
            lastObservation=String.format(Locale.ROOT,"phase=%d expected_active=%d lever=%d clutch_powered=%d neighbor_signal=%d support_signal=%d score_wheel=%d score_flow=%d actual_flow=%d score_upstream=%d score_downstream=%d score_clutchoff=%d score_clutchon=%d generated=%.3f wheel=%.3f upstream=%.3f clutch=%.3f cog=%.3f shaft=%.3f end=%.3f",
                phase,on?1:0,lever?1:0,powered?1:0,signal?1:0,supportSignal,
                fresh.get("wheel"),fresh.get("flow"),actualFlow,fresh.get("upstream"),fresh.get("downstream"),
                fresh.get("clutchoff"),fresh.get("clutchon"),generated,wheel,up,clutchRpm,cog,shaft,end);
            if(!firstObservation){
                firstObservation=true;System.out.println("TLC_284_NATIVE_OBSERVATION when=first "+lastObservation);
            }
        }
        boolean ok=fresh.get("wheel")==1&&Math.abs((long)fresh.get("flow"))>=1
            &&fresh.get("flow")==actualFlow&&fresh.get("upstream")!=0
            &&close(generated,wheel)&&close(wheel,up)&&Math.abs(up)>0.001
            &&close(fresh.get("upstream"),up)&&close(fresh.get("downstream"),cog)
            &&powered==!on&&lever==!on&&signal==!on&&fresh.get("clutchoff")== (on?1:0)&&fresh.get("clutchon")== (on?0:1)
            &&(on?(close(up,clutchRpm)&&close(up,cog)&&close(cog,shaft)&&close(shaft,end)):
                (close(cog,0)&&close(shaft,0)&&close(end,0)));
        if(ok&&++stable>=3){
            System.out.printf(Locale.ROOT,"TLC_284_NATIVE_RPM phase=%d active=%d flow=%d wheel=%.3f upstream=%.3f clutch=%.3f downstream=%.3f end=%.3f fresh_scores=6%n",phase,on?1:0,fresh.get("flow"),wheel,up,clutchRpm,cog,end);
            return true;
        }
        if(!ok)stable=0;
        return false;
    }
    private void next(){phase++;stable=0;lastObservation=null;firstObservation=false;deadline=level.getGameTime()+500;}
    /**
     * Native no-actor stimulus, NOT a player interaction proof.
     * Mojang 1.21.1 public LeverBlock.pull accepts nullable Player and runs normal neighbor notification.
     * No direct clutch write, artificial signal, fallback repair or second toggle on failure.
     */
    private void toggle(boolean target)throws Exception{
        guard();
        var before=level.getBlockState(LEVER);
        must(before.is(Blocks.LEVER));
        boolean priorLever=before.getValue(BlockStateProperties.POWERED), priorSignal=level.hasNeighborSignal(CLUTCH);
        System.out.printf("TLC_284_NATIVE_STIMULUS_BEGIN phase=%d target=%d lever=%d neighbor_signal=%d%n",
                phase,target?1:0,priorLever?1:0,priorSignal?1:0);
        if(priorLever==target||priorSignal==target){witness(!target);must(false);}
        ((LeverBlock)before.getBlock()).pull(before,level,LEVER,null);
        var after=level.getBlockState(LEVER);
        must(after.is(Blocks.LEVER));
        boolean lever=after.getValue(BlockStateProperties.POWERED), signal=level.hasNeighborSignal(CLUTCH);
        boolean clutch=level.getBlockState(CLUTCH).getValue(BlockStateProperties.POWERED);
        System.out.printf("TLC_284_NATIVE_STIMULUS_END phase=%d target=%d lever=%d neighbor_signal=%d clutch_powered=%d support_signal=%d%n",
                phase,target?1:0,lever?1:0,signal?1:0,clutch?1:0,level.getSignal(LEVER.below(),Direction.SOUTH));
        if(lever!=target||signal!=target){witness(!target);must(false);}
    }
    private void sentinelReset(){
        must(level.getBlockState(HUB).is(Blocks.SMOOTH_STONE)&&level.getBlockState(STATION).is(Blocks.SMOOTH_STONE));
        command("setblock -4 70 0 minecraft:lapis_block");
        command("setblock 98 70 7 minecraft:obsidian");
        must(level.getBlockState(HUB).is(Blocks.LAPIS_BLOCK)&&level.getBlockState(STATION).is(Blocks.OBSIDIAN));
        command("function tlc_playlab:reset_station");
        must(level.getBlockState(HUB).is(Blocks.LAPIS_BLOCK)&&level.getBlockState(STATION).is(Blocks.SMOOTH_STONE));
        command("setblock -4 70 0 minecraft:smooth_stone");
        command("function tlc_playlab:reset_station");
        must(level.getBlockState(HUB).is(Blocks.SMOOTH_STONE)&&level.getBlockState(STATION).is(Blocks.SMOOTH_STONE));
        layout();
        System.out.println("TLC_284_NATIVE_RESET_WITNESS hub_preserved=1 station_restored=1 pad_travel=0");
    }
    private void tick(ServerTickEvent.Post e){
        if(done||!scoped||e.getServer()!=server)return;
        try{
            guard();must(System.nanoTime()-started<120_000_000_000L&&level.getGameTime()<=deadline);
            if(!forced()||server.getScoreboard().getObjective("tlc_lab")==null)return;
            if(mode.equals("clone")){
                if(phase==0){layout();next();return;}
                if(!witness(true))return;
                layout();System.out.println("TLC_284_NATIVE_PASS_CLONE layout=36 signs=6 fresh_scores=1 active=1 pad_travel=0");finish(true);return;
            }
            switch(phase){
                case 0 -> {layout();System.out.println("TLC_284_NATIVE_LAYOUT layout=36 signs=6 fresh_scores=2");next();}
                case 1 -> {if(witness(true)){sentinelReset();next();}}
                case 2 -> {if(witness(true)){next();toggle(true);}}
                case 3 -> {if(witness(false)){next();toggle(false);}}
                case 4 -> {if(witness(true)){command("function tlc_playlab:reset_station");layout();next();}}
                case 5 -> {if(witness(true)){
                    layout();must(server.saveEverything(true,true,true));IOUtilities.waitUntilIOWorkerComplete();
                    System.out.println("TLC_284_NATIVE_PASS_STAGE layout=36 signs=6 fresh_scores=1 active_stop_resume_reset=1 pad_travel=0");
                    finish(true);
                }}
                default -> throw new IllegalStateException("invalid proof phase");
            }
        }catch(Exception failure){finish(false);}
    }
    private void finish(boolean success){
        if(done)return;done=true;
        if(!success){
            if(lastObservation!=null)System.out.println("TLC_284_NATIVE_OBSERVATION when=last "+lastObservation);
            System.out.println("TLC_284_NATIVE_INCONCLUSIVE phase="+phase);
        }
        if(scoped&&server!=null)server.halt(false);
    }
}
