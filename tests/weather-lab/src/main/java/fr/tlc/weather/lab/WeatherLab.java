package fr.tlc.weather.lab;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.Difficulty;
import net.minecraft.world.level.Level;
import net.minecraft.server.dedicated.DedicatedServer;
import net.neoforged.neoforge.common.util.FakePlayer;
import net.minecraft.world.level.LightLayer;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;

/** Real vanilla weather controls for one synthetic isolated Overworld only. */
final class WeatherLab {
    static final int Y=-60;
    enum Action { CLEAR, RAIN, STORM, DAY, NIGHT, RESET, SAMPLE }
    private static BlockPos pos(int x,int y,int z){return new BlockPos(x,Y+y,z);}
    private static final Map<BlockPos,Action> PANEL=Map.of(
        pos(-4,0,-3),Action.CLEAR,pos(-2,0,-3),Action.RAIN,pos(0,0,-3),Action.STORM,
        pos(2,0,-3),Action.DAY,pos(4,0,-3),Action.NIGHT,pos(6,0,-3),Action.RESET,
        pos(8,0,-3),Action.SAMPLE);
    static BlockPos spawn(){return pos(2,0,0);}
    // All players within a strictly roofed interior before an artificial storm.
    private static final AABB SHELTER=new AABB(-5,Y,-4,10,Y+2,3);
    static boolean sheltered(AABB box){return box.minX>=SHELTER.minX&&box.maxX<=SHELTER.maxX
        &&box.minY>=SHELTER.minY&&box.maxY<=SHELTER.maxY&&box.minZ>=SHELTER.minZ&&box.maxZ<=SHELTER.maxZ;}
    private static final BlockPos INSIDE=pos(2,0,0), OUTSIDE=pos(2,0,7);
    private static final Map<BlockPos,BlockState> EXPECTED=geometry();
    private ServerLevel level;
    private long nextAction=0, due=-1;
    private boolean expectedRain=false,expectedThunder=false;
    private long expectedTime=6000L;
    private boolean smoke;
    private int smokeStep;
    private static final Action[] SMOKE={Action.RESET,Action.RAIN,Action.STORM,Action.NIGHT,Action.CLEAR,Action.RESET};
    private static void need(boolean b){if(!b)throw new IllegalStateException("weather fixture refused");}
    private static void diagnosticNeed(boolean b,String code){if(!b)throw new IllegalStateException("WEATHER_DIAG:"+code);}
    private static Map<BlockPos,BlockState> geometry(){
        Map<BlockPos,BlockState> result=new LinkedHashMap<>();
        Map<Action,Block> colors=Map.of(Action.CLEAR,Blocks.WHITE_WOOL,Action.RAIN,Blocks.BLUE_WOOL,
            Action.STORM,Blocks.PURPLE_WOOL,Action.DAY,Blocks.YELLOW_WOOL,Action.NIGHT,Blocks.BLACK_WOOL,
            Action.RESET,Blocks.RED_WOOL,Action.SAMPLE,Blocks.GREEN_WOOL);
        PANEL.forEach((p,a)->result.put(p,colors.get(a).defaultBlockState()));
        for(int x=-5;x<=9;x++)for(int z=-4;z<=2;z++)result.put(pos(x,2,z),Blocks.STONE_BRICKS.defaultBlockState());
        // Solid rear and sides; unobstructed south exit. Roof support is symbolic (Minecraft).
        for(int y=0;y<2;y++){
            for(int x=-5;x<=9;x++)result.put(pos(x,y,-4),Blocks.STONE_BRICKS.defaultBlockState());
            for(int z=-3;z<=2;z++){result.put(pos(-5,y,z),Blocks.STONE_BRICKS.defaultBlockState());result.put(pos(9,y,z),Blocks.STONE_BRICKS.defaultBlockState());}
        }
        // Three equally spaced bright targets, visible in the open and from the roof.
        for(int x=-4;x<=8;x+=4)for(int y=0;y<=1;y++)result.put(pos(x,y,10),(y==0?Blocks.SMOOTH_STONE:Blocks.WHITE_CONCRETE).defaultBlockState());
        result.put(pos(8,1,1),Blocks.SEA_LANTERN.defaultBlockState());
        return Map.copyOf(result);
    }
    static void preflight(ServerLevel l,boolean installed){
        diagnosticNeed(l.getServer().isSameThread(),"THREAD");
        for(int x=-6;x<=10;x++)for(int z=-5;z<=11;z++){
            BlockPos foot=pos(x,0,z);var chunk=l.getChunkSource().getChunkNow(x>>4,z>>4);
            diagnosticNeed(chunk!=null,"CHUNK_ABSENT");
            diagnosticNeed(chunk.getBlockState(foot.below()).is(Blocks.GRASS_BLOCK),"GROUND");
            for(int y=0;y<=3;y++){
                BlockPos p=foot.above(y);BlockState state=chunk.getBlockState(p);
                diagnosticNeed(chunk.getBlockEntity(p)==null,"BLOCK_ENTITY");
                if(installed)diagnosticNeed(state.equals(EXPECTED.getOrDefault(p,Blocks.AIR.defaultBlockState())),"BLOCK_STATE");
                else diagnosticNeed(state.isAir(),"BLOCK_STATE");
            }
        }
        diagnosticNeed(l.getEntitiesOfClass(net.minecraft.world.entity.Entity.class,new AABB(-6,Y,-5,11,Y+4,12)).isEmpty(),"ENTITY_PRESENT");
    }
    static void install(ServerLevel l){
        preflight(l,false);
        for(var e:EXPECTED.entrySet())diagnosticNeed(l.setBlock(e.getKey(),e.getValue(),Block.UPDATE_ALL),"SET_BLOCK");
        preflight(l,true);
        l.setDefaultSpawnPos(spawn(),0);
        diagnosticNeed(l.getSharedSpawnPos().equals(spawn()),"SPAWN");
    }
    private static void report(ServerPlayer p,String s){p.sendSystemMessage(Component.literal(s));}
    void enable(ServerLevel l,boolean smoke){
        diagnosticNeed(level==null&&l.players().isEmpty()&&l.getServer().getPlayerList().getPlayers().isEmpty(),"ENABLE_ACTORS");level=l;this.smoke=smoke;smokeStep=0;
        diagnosticNeed(scoped(),"ENABLE_SCOPE");diagnosticNeed(fixtureIntact(),"ENABLE_FIXTURE");
        // A restart is a deliberately clear midday baseline, not a save of weather.
        apply(Action.RESET);
    }
    void disable(){level=null;due=-1;}
    private void apply(Action a){
        // Vanilla is the source of truth. No visual-only substitute or custom packet.
        if(a==Action.CLEAR||a==Action.RESET){level.setWeatherParameters(12000,0,false,false);expectedRain=false;expectedThunder=false;}
        if(a==Action.RAIN){level.setWeatherParameters(0,12000,true,false);expectedRain=true;expectedThunder=false;}
        if(a==Action.STORM){level.setWeatherParameters(0,12000,true,true);expectedRain=true;expectedThunder=true;}
        if(a==Action.DAY||a==Action.RESET){level.setDayTime(6000L);expectedTime=6000L;}
        if(a==Action.NIGHT){level.setDayTime(18000L);expectedTime=18000L;}
        due=level.getGameTime()+120;
    }
    private boolean scoped(){
        if(level==null||!(level.getServer() instanceof DedicatedServer s)||!s.isSameThread()||s.overworld()!=level||
            !level.dimension().equals(Level.OVERWORLD)||!s.usesAuthentication())return false;
        var p=s.getProperties();var ps=s.getPlayerList();
        // Closed isolated smoke has no profile-key service, zero actors; actual player path
        // must continue to require effective validation on every scope check.
        if(!p.onlineMode||!p.enforceSecureProfile||(!smoke&&!s.enforceSecureProfile()))return false;
        if(smoke&&(!ps.getPlayers().isEmpty()||!level.players().isEmpty()))return false;
        return p.serverIp.equals("127.0.0.1")&&(smoke?p.serverPort==0:p.serverPort==25586)
            &&s.getDefaultGameType()==GameType.ADVENTURE&&p.forceGameMode&&level.getDifficulty()==Difficulty.PEACEFUL
            &&p.enforceWhitelist&&ps.isUsingWhitelist()&&ps.getOps().getUserList().length==0
            &&!p.enableRcon&&!p.enableQuery&&!p.enableStatus&&!p.enableJmxMonitoring
            &&!level.getGameRules().getBoolean(GameRules.RULE_DOMOBSPAWNING)&&!level.getGameRules().getBoolean(GameRules.RULE_WEATHER_CYCLE)
            &&!level.getGameRules().getBoolean(GameRules.RULE_DAYLIGHT)&&!level.getGameRules().getBoolean(GameRules.RULE_DOFIRETICK)
            &&level.getForcedChunks().isEmpty()&&p.maxPlayers>=1&&p.maxPlayers<=4
            &&(smoke?ps.getWhiteListNames().length==0:ps.getWhiteListNames().length>=1&&ps.getWhiteListNames().length<=4);
    }
    private boolean activeActor(ServerPlayer p){
        return scoped()&&p!=null&&!(p instanceof FakePlayer)&&!p.isRemoved()&&p.serverLevel()==level
            &&level.getServer().getPlayerList().getPlayer(p.getUUID())==p&&p.connection!=null&&p.connection.isAcceptingMessages()
            &&level.getServer().getPlayerList().isWhiteListed(p.getGameProfile())
            &&p.gameMode.getGameModeForPlayer()==GameType.ADVENTURE&&p.isAlive()&&!p.isSpectator()
            &&Double.isFinite(p.getX())&&Double.isFinite(p.getY())&&Double.isFinite(p.getZ());
    }
    private BlockState read(BlockPos p){
        var c=level.getChunkSource().getChunkNow(p.getX()>>4,p.getZ()>>4);
        return c==null?null:c.getBlockState(p);
    }
    private boolean fixtureIntact(){
        if(level==null)return false;
        // Exact roof, walls, stock control panels, lamp and exterior targets;
        // never force-load an absent chunk. An altered roof cannot count as shelter.
        for(var e:EXPECTED.entrySet())if(!e.getValue().equals(read(e.getKey())))return false;
        return read(INSIDE)!=null&&read(OUTSIDE)!=null;
    }
    private boolean allSheltered(){
        var global=level.getServer().getPlayerList().getPlayers();
        return fixtureIntact()&&!global.isEmpty()&&global.stream().allMatch(p->activeActor(p)&&sheltered(p.getBoundingBox()));
    }
    private void refuseOwned(ServerLevel l){
        // This is the exact previously accepted synthetic level, never another
        // server. Clear storm demand and stop the process on invalidated scope.
        try{l.setWeatherParameters(12000,0,false,false);}
        finally{System.out.println(smoke?"TLC_WEATHER_SMOKE_REFUSED":"TLC_WEATHER_STATE_REFUSED");disable();l.getServer().halt(false);}
    }
    private boolean ready(){
        return scoped()&&fixtureIntact()&&level.isRaining()==expectedRain&&level.isThundering()==expectedThunder
            &&Math.floorMod(level.getDayTime(),24000L)==expectedTime
            &&(expectedRain?level.getRainLevel(1.0F)>=0.95F:level.getRainLevel(1.0F)<=0.05F)
            &&(expectedThunder?level.getThunderLevel(1.0F)>=0.95F:level.getThunderLevel(1.0F)<=0.05F)
            &&!level.canSeeSky(INSIDE)&&level.canSeeSky(OUTSIDE)
            &&!level.isRainingAt(INSIDE)&&level.isRainingAt(OUTSIDE)==expectedRain;
    }
    private void sample(ServerPlayer p){
        if(!ready()){report(p,"Transition en cours ou état non conforme : attendre au maximum six secondes puis réessayer.");return;}
        report(p,"Mesure serveur : "+(expectedThunder?"orage":expectedRain?"pluie":"clair")
            +" ; "+(expectedTime==18000L?"nuit":"jour")
            +" ; pluie sous abri=non, en plein air="+(expectedRain?"oui":"non")
            +" ; lumière bloc sous abri="+level.getBrightness(LightLayer.BLOCK,INSIDE)
            +", extérieur="+level.getBrightness(LightLayer.BLOCK,OUTSIDE)+". Comparez aussi votre rendu client.");
    }
    void click(PlayerInteractEvent.RightClickBlock e){
        if(smoke)return;
        if(e.getLevel()!=level||!(e.getEntity() instanceof ServerPlayer p)||!activeActor(p)||e.getHand()!=InteractionHand.MAIN_HAND||e.isCanceled()||!fixtureIntact())return;
        Action a=PANEL.get(e.getPos());if(a==null||e.getHitVec()==null||!e.getHitVec().getBlockPos().equals(e.getPos()))return;
        if(!EXPECTED.get(e.getPos()).equals(read(e.getPos())))return;
        // Strictly nearby and inside the booth. No admin commands or synthetic players.
        if(!sheltered(p.getBoundingBox())||p.distanceToSqr(e.getPos().getX()+0.5,e.getPos().getY()+0.5,e.getPos().getZ()+0.5)>16.0)return;
        e.setCanceled(true);e.setCancellationResult(InteractionResult.SUCCESS);
        if(a==Action.SAMPLE){sample(p);return;}
        if(level.getGameTime()<nextAction){report(p,"Transition ou commande récente : réessayez.");return;}
        if(a==Action.STORM&&!allSheltered()){report(p,"Tous les joueurs doivent être sous l'abri pour demander un orage.");return;}
        nextAction=level.getGameTime()+20;
        apply(a);report(p,"État demandé. Attendez six secondes, puis cliquez sur le bloc vert pour la mesure.");
    }
    void tick(ServerLevel l){
        if(level!=l)return;
        if(!scoped()||!fixtureIntact()){refuseOwned(l);return;}
        if(smoke){
            if(!l.getServer().getPlayerList().getPlayers().isEmpty()||!l.players().isEmpty()){refuseOwned(l);return;}
            if(due>=0&&l.getGameTime()>=due){
                if(!ready()){refuseOwned(l);return;}
                System.out.println("TLC_WEATHER_SMOKE_STATE step="+smokeStep+" native=1 actors=0 client=0");
                if(++smokeStep==SMOKE.length){due=-1;System.out.println("TLC_WEATHER_SMOKE_PASS states=6 actors=0 client=0");disable();l.getServer().halt(false);}
                else apply(SMOKE[smokeStep]);
            }
            return;
        }
        // A storm is a comparison from shelter, not a gameplay hazard trial.
        // Safety is best-effort per tick, never a proof of invulnerability/lightning exclusion.
        if(expectedThunder&&!allSheltered()){apply(Action.CLEAR);nextAction=level.getGameTime()+20;}
        if(due>=0&&level.getGameTime()>=due){
            due=-1;
            if(ready())System.out.println("TLC_WEATHER_STATE_READBACK native=1 client=0");
            else System.out.println("TLC_WEATHER_STATE_REFUSED");
        }
    }
}
