package fr.tlc.unified;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.LightLayer;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.biome.Biomes;
import net.minecraft.world.level.dimension.BuiltinDimensionTypes;
import net.minecraft.world.level.levelgen.FlatLevelSource;
import net.minecraft.world.level.storage.ServerLevelData;
import net.minecraft.world.level.storage.DerivedLevelData;
import net.minecraft.world.phys.AABB;

/**
 * #516 exact stock geometry in the reserved dimension of the common synthetic save.
 * No event, command, control action, time/weather/rule/spawn mutation, player
 * route, portal or independent host. Native ambient observation only.
 * The reviewed closed common owner must check its own seal, exact pack, disposable
 * root and attempt marker before install; this helper does not acquire tickets.
 */
final class UnifiedWeatherStock {
    static final String DIMENSION="tlc_unified:weather_test";
    static final int Y=-60;
    enum Panel { CLEAR, RAIN, STORM, DAY, NIGHT, RESET, SAMPLE }
    private static BlockPos pos(int x,int y,int z){return new BlockPos(x,Y+y,z);}
    private static final Map<BlockPos,Panel> PANEL=Map.of(
        pos(-4,0,-3),Panel.CLEAR,pos(-2,0,-3),Panel.RAIN,pos(0,0,-3),Panel.STORM,
        pos(2,0,-3),Panel.DAY,pos(4,0,-3),Panel.NIGHT,pos(6,0,-3),Panel.RESET,
        pos(8,0,-3),Panel.SAMPLE);
    static final BlockPos INSIDE=pos(2,0,0), OUTSIDE=pos(2,0,7);
    private static final AABB ZONE=new AABB(-6,Y,-5,11,Y+4,12);
    private static final Map<BlockPos,BlockState> EXPECTED=geometry();
    private final ServerLevel level;
    private int phase=0,samples=0;
    private long priorTick=Long.MIN_VALUE;
    UnifiedWeatherStock(ServerLevel level){this.level=Objects.requireNonNull(level);}
    private static void must(boolean yes){if(!yes)throw new IllegalStateException("unified weather stock refused");}
    private static Map<BlockPos,BlockState> geometry(){
        Map<BlockPos,BlockState> result=new LinkedHashMap<>();
        Map<Panel,Block> colors=Map.of(Panel.CLEAR,Blocks.WHITE_WOOL,Panel.RAIN,Blocks.BLUE_WOOL,
            Panel.STORM,Blocks.PURPLE_WOOL,Panel.DAY,Blocks.YELLOW_WOOL,Panel.NIGHT,Blocks.BLACK_WOOL,
            Panel.RESET,Blocks.RED_WOOL,Panel.SAMPLE,Blocks.GREEN_WOOL);
        PANEL.forEach((p,a)->result.put(p,colors.get(a).defaultBlockState()));
        for(int x=-5;x<=9;x++)for(int z=-4;z<=2;z++)result.put(pos(x,2,z),Blocks.STONE_BRICKS.defaultBlockState());
        // Exact #516 rear and sides, unobstructed south exit.
        for(int y=0;y<2;y++){
            for(int x=-5;x<=9;x++)result.put(pos(x,y,-4),Blocks.STONE_BRICKS.defaultBlockState());
            for(int z=-3;z<=2;z++){result.put(pos(-5,y,z),Blocks.STONE_BRICKS.defaultBlockState());result.put(pos(9,y,z),Blocks.STONE_BRICKS.defaultBlockState());}
        }
        for(int x=-4;x<=8;x+=4)for(int y=0;y<=1;y++)result.put(pos(x,y,10),(y==0?Blocks.SMOOTH_STONE:Blocks.WHITE_CONCRETE).defaultBlockState());
        result.put(pos(8,1,1),Blocks.SEA_LANTERN.defaultBlockState());
        return Map.copyOf(result);
    }
    private void scope(){
        must(level.getServer() instanceof DedicatedServer&&level.getServer().isSameThread()
            &&level!=level.getServer().overworld()&&DIMENSION.equals(level.dimension().location().toString())
            &&level.getSeed()==5462026L&&level.getChunkSource().getGenerator() instanceof FlatLevelSource
            &&level.getLevelData() instanceof DerivedLevelData
            &&level.getServer().usesAuthentication()&&level.getServer().getPlayerList().getPlayers().isEmpty()
            &&level.players().isEmpty()&&level.getForcedChunks().isEmpty());
        generator();
        // Sable opens region headers on an ordinary holding-chunk lookup.
        // Weather is allowed no allocated slots or loaded physical body, even
        // when an empty native storage header is left behind on clean shutdown.
        var sable=GroundWitness.container(level);
        must(sable.bodies().isEmpty()&&sable.occupied().isEmpty());
        var s=(DedicatedServer)level.getServer();var p=s.getProperties();var ps=s.getPlayerList();
        must(p.onlineMode&&p.enforceSecureProfile&&p.serverPort==0&&p.serverIp.equals("127.0.0.1")
            &&p.enforceWhitelist&&ps.isUsingWhitelist()&&ps.getWhiteListNames().length==0&&ps.getOps().getUserList().length==0
            &&!p.enableRcon&&!p.enableQuery&&!p.enableStatus&&!p.enableJmxMonitoring);
    }
    private void generator(){
        must(level.dimensionTypeRegistration().is(BuiltinDimensionTypes.OVERWORLD)
            &&level.dimensionType().hasSkyLight()&&!level.dimensionType().hasCeiling()
            &&level.dimensionType().fixedTime().isEmpty()&&level.dimensionType().minY()==-64&&level.dimensionType().height()==384);
        var settings=((FlatLevelSource)level.getChunkSource().getGenerator()).settings();
        must(settings.getBiome().is(Biomes.PLAINS)&&settings.structureOverrides().isPresent()&&settings.structureOverrides().get().size()==0);
        var authored=settings.getLayersInfo();
        must(authored.size()==3&&authored.get(0).getHeight()==1&&authored.get(0).getBlockState().equals(Blocks.BEDROCK.defaultBlockState())
            &&authored.get(1).getHeight()==2&&authored.get(1).getBlockState().equals(Blocks.DIRT.defaultBlockState())
            &&authored.get(2).getHeight()==1&&authored.get(2).getBlockState().equals(Blocks.GRASS_BLOCK.defaultBlockState()));
        must(settings.getLayers().equals(List.of(Blocks.BEDROCK.defaultBlockState(),Blocks.DIRT.defaultBlockState(),Blocks.DIRT.defaultBlockState(),Blocks.GRASS_BLOCK.defaultBlockState())));
    }
    // A real native closed unit must not silently load missing/non-ticking
    // chunks, including the entity regions needed for the AABB foreign check.
    boolean chunksReady(){
        scope();
        for(int x=-1;x<=0;x++)for(int z=-1;z<=0;z++){
            long key=ChunkPos.asLong(x,z);
            if(level.getChunkSource().getChunkNow(x,z)==null||!level.getChunkSource().isPositionTicking(key)
                ||!level.areEntitiesLoaded(key)||!level.isPositionEntityTicking(new BlockPos((x<<4)+8,Y,(z<<4)+8)))return false;
        }
        return true;
    }
    private BlockState physical(BlockPos p){
        var c=level.getChunkSource().getChunkNow(p.getX()>>4,p.getZ()>>4);
        must(c!=null);int i=c.getSectionIndex(p.getY());var sections=c.getSections();
        must(i>=0&&i<sections.length&&sections[i]!=null);
        return sections[i].getBlockState(p.getX()&15,p.getY()&15,p.getZ()&15);
    }
    private void verifyGeometry(boolean installed){
        scope();must(chunksReady());must(level.getEntities((Entity)null,ZONE).isEmpty());
        must(EXPECTED.size()==175&&PANEL.size()==7);
        int checked=0;
        for(int x=-6;x<=10;x++)for(int z=-5;z<=11;z++){
            BlockPos foot=pos(x,0,z);BlockPos base=foot.below();
            must(physical(base).equals(Blocks.GRASS_BLOCK.defaultBlockState())&&level.getBlockState(base).equals(Blocks.GRASS_BLOCK.defaultBlockState())
                &&level.getBlockEntity(base)==null&&level.getFluidState(base).isEmpty());
            for(int y=0;y<=3;y++){
                BlockPos p=foot.above(y);
                BlockState wanted=installed?EXPECTED.getOrDefault(p,Blocks.AIR.defaultBlockState()):Blocks.AIR.defaultBlockState();
                must(physical(p).equals(wanted)&&level.getBlockState(p).equals(wanted)&&level.getBlockEntity(p)==null&&level.getFluidState(p).isEmpty());
                checked++;
            }
        }
        must(checked==1156);
    }
    // Read the primary world's exact same-tick state before/after any weather
    // geometry operation. Natural advancement across separate ticks is permitted.
    private record Primary(long time,long day,BlockPos spawn,boolean rain,boolean thunder,float rainLevel,float thunderLevel,
        boolean dayCycle,boolean weatherCycle,boolean mobSpawn,boolean fireTick,boolean rainData,boolean thunderData,int clearTicks,int rainTicks,int thunderTicks,float dayFraction,float dayPerTick){}
    private Primary primary(){
        var l=level.getServer().overworld();var r=l.getGameRules();
        must(l.getLevelData() instanceof ServerLevelData);var data=(ServerLevelData)l.getLevelData();
        return new Primary(l.getGameTime(),l.getDayTime(),l.getSharedSpawnPos(),l.isRaining(),l.isThundering(),
            l.getRainLevel(1),l.getThunderLevel(1),r.getBoolean(GameRules.RULE_DAYLIGHT),r.getBoolean(GameRules.RULE_WEATHER_CYCLE),
            r.getBoolean(GameRules.RULE_DOMOBSPAWNING),r.getBoolean(GameRules.RULE_DOFIRETICK),
            data.isRaining(),data.isThundering(),data.getClearWeatherTime(),data.getRainTime(),data.getThunderTime(),data.getDayTimeFraction(),data.getDayTimePerTick());
    }
    void install(){
        scope();must(phase==0);Primary before=primary();
        verifyGeometry(false);
        for(var e:EXPECTED.entrySet())must(level.setBlock(e.getKey(),e.getValue(),Block.UPDATE_ALL));
        verifyGeometry(true);must(before.equals(primary()));phase=1;
    }
    void cold(){
        scope();must(phase==0);Primary before=primary();
        verifyGeometry(true);must(before.equals(primary()));phase=1;
    }
    // Observes the current ambient state only. It never requests a transition;
    // a closed run may see clear weather throughout and must say so.
    record Ambient(boolean rain,boolean thunder,boolean insideRain,boolean outsideRain,
        boolean insideSky,boolean outsideSky,int day,int blockInside,int blockOutside,int skyInside,int skyOutside){}
    private Ambient observe(){
        var insideSky=level.canSeeSky(INSIDE);var outsideSky=level.canSeeSky(OUTSIDE);
        var insideRain=level.isRainingAt(INSIDE);var outsideRain=level.isRainingAt(OUTSIDE);
        float rain=level.getRainLevel(1),thunder=level.getThunderLevel(1);
        must(!insideSky&&outsideSky&&!insideRain&&outsideRain==level.isRaining()
            &&Float.isFinite(rain)&&Float.isFinite(thunder)&&rain>=0&&rain<=1&&thunder>=0&&thunder<=1);
        return new Ambient(level.isRaining(),level.isThundering(),insideRain,outsideRain,insideSky,outsideSky,
            (int)Math.floorMod(level.getDayTime(),24000L),level.getBrightness(LightLayer.BLOCK,INSIDE),level.getBrightness(LightLayer.BLOCK,OUTSIDE),
            level.getBrightness(LightLayer.SKY,INSIDE),level.getBrightness(LightLayer.SKY,OUTSIDE));
    }
    Ambient sample(){
        scope();must(phase==1||phase==2);long now=level.getGameTime();
        must(priorTick==Long.MIN_VALUE||now==priorTick+1);
        Primary before=primary();verifyGeometry(true);Ambient result=observe();must(before.equals(primary()));
        priorTick=now;if(samples<21&&++samples==21)phase=2;
        return result;
    }
    boolean ready(){return phase==2&&samples==21;}
    // Save-time recheck, separate from the exact 21 contiguous sample ticks.
    Ambient verifyReady(){
        scope();must(ready());Primary before=primary();verifyGeometry(true);
        Ambient result=observe();must(before.equals(primary()));return result;
    }
}
