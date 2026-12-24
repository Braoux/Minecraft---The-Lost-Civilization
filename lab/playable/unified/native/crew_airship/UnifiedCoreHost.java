package fr.tlc.unified;

import java.nio.file.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.TicketType;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.vehicle.Minecart;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.entity.SignBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.*;
import net.minecraft.world.level.levelgen.FlatLevelSource;
import net.minecraft.world.level.storage.LevelResource;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.scores.ScoreHolder;
import net.neoforged.fml.ModList;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.common.IOUtilities;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.server.ServerStartedEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;
import net.neoforged.neoforge.event.tick.EntityTickEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.network.chat.Component;

/** Closed, disposable common-world witness. No routes, players, old world import or production host. */
@Mod("tlc_unified_core_proof")
public final class UnifiedCoreHost {
    private static final boolean ACTIVATION=false;
    private static final String P="tlc.unified.qa.", WORLD="tlc-unified-core", TAG="tlc_rail_lab_cart";
    private static final long SEED=5462026L;
    private static final int TICKET_RADIUS=2;
    private static final TicketType<ChunkPos> T=TicketType.create("tlc_unified_core",Comparator.comparingLong(ChunkPos::toLong));
    private static final ResourceLocation HUB_STATE=ResourceLocation.parse("tlc_unified:state"), CREATE_STATE=ResourceLocation.parse("tlc_playlab:state"), RAIL_STATE=ResourceLocation.parse("tlc_rail_lab:state");
    private static final BlockPos HUB_SENTINEL=new BlockPos(-4,70,0), CREATE_SENTINEL=new BlockPos(98,70,7);
    private static final BlockPos WHEEL=new BlockPos(100,72,0), UP=new BlockPos(101,72,0), CLUTCH=new BlockPos(102,72,0),
        COG=new BlockPos(103,72,0), SHAFT=new BlockPos(104,72,0), END=new BlockPos(105,72,0), CREATE_LEVER=new BlockPos(102,73,1);
    private static final BlockPos LEVER=new BlockPos(200,72,0), START=new BlockPos(201,71,0), OUTSIDE=new BlockPos(198,70,-5);
    private static final Vec3 BERTH=new Vec3(201.5,71.0625,0.5);
    private static final AABB HALO=new AABB(198,69,-5,227,75,6), LANE=new AABB(200,70.8,-0.1,225,73,1.1);
    private static final double MAX_IDLE_SPEED_SQUARED=0.0001;
    private static final List<String> RPM_SCORES=List.of("wheel","flow","upstream","downstream","clutchoff","clutchon");
    private static final List<String> HUB_LABELS=List.of("Atelier Create","Wagon Vanilla","Sol individuel","Sol collectif","Train Create","Train équipage","Bateau","Sous-marin","Vol civil","Espace","Ingénierie","Découvertes","Foyer et animaux","Météo","Rôles","Director","Sauvegardes","Audio et radio","Environnement");
    private static final Map<BlockPos,List<String>> SIGNS=Map.of(
        new BlockPos(201,71,-2),List.of("Rail Vanilla","Cart au quai","Levier: départ","Pas de train Create"),
        new BlockPos(219,71,-2),List.of("Arrêt automatique","Descendre du cart","Retour à pied","Allée latérale"),
        new BlockPos(203,71,2),List.of("Reset ici","Descendre d'abord","Retour au hub","Suivre le panneau"));
    private static final Map<BlockPos,List<String>> CREATE_SIGNS=Map.of(
        new BlockPos(96,71,5),List.of("TRANSMISSION","Observe la roue","Actionne le","levier deux fois"),
        new BlockPos(104,71,4),List.of("Roue en amont","Toujours active","Sortie stop puis","redémarre"),
        new BlockPos(94,71,7),List.of("HUB","Marche sur or","pour revenir",""),
        new BlockPos(110,71,7),List.of("RESET ATELIER","Marche sur rouge","Remet en état","cette station"));
    private final Set<ChunkPos> held=new HashSet<>();
    private DedicatedServer server;
    private ServerLevel level;
    private Path root;
    private String mode,nonce,profile;
    private UUID cartId;
    private StockStations stocks;
    private AncillaryStations ancillary;
    private TrainStockStation trainStock,crewStock;
    private GroundStockStation ground;
    private NavalStockStation naval;
    private SubmarineStockStation submarine;
    private CrewAirshipStockStation crewAirship;
    private Vec3 parkedPosition;
    private boolean scoped,done,midpoint;
    private long started,phaseStart,lastActiveGameTime,crewSeedStart=-1,crewSeedReadyAt=-1;
    private int phase,settle,stable,travel,park,cartPosts,lastCartPosts,lastCartTick=-1;
    private long lastCartPostGameTime=-1;
    private Class<?> kinetic;
    private String stage="scope";

    public UnifiedCoreHost(){
        if(ACTIVATION&&Boolean.getBoolean(P+"armed")){
            NeoForge.EVENT_BUS.addListener(this::started);NeoForge.EVENT_BUS.addListener(this::tick);
            NeoForge.EVENT_BUS.addListener(this::cartTicked);NeoForge.EVENT_BUS.addListener(this::login);
        }
    }
    private static void must(boolean c){if(!c)throw new IllegalStateException("guard");}
    private static boolean mod(String id,String expected){
        return ModList.get().getModContainerById(id).map(m->expected.equals(m.getModInfo().getVersion().toString())).orElse(false);
    }
    private void scope(){
        var p=server.getProperties();var ps=server.getPlayerList();
        must(server.isSameThread()&&server.usesAuthentication()&&p.onlineMode&&p.enforceSecureProfile&&ps.getPlayerCount()==0&&level.players().isEmpty()
            &&WORLD.equals(p.levelName)&&"127.0.0.1".equals(p.serverIp)&&"127.0.0.1".equals(server.getLocalIp())
            &&p.serverPort==0&&!p.enableRcon&&!p.enableQuery&&!p.enableStatus&&!p.enableJmxMonitoring&&p.enforceWhitelist
            &&ps.isUsingWhitelist()&&ps.getWhiteListNames().length==0&&ps.getOps().getUserList().length==0
            &&level.getSeed()==SEED&&"minecraft:overworld".equals(level.dimension().location().toString())
            &&level.getChunkSource().getGenerator() instanceof FlatLevelSource&&level.getForcedChunks().isEmpty());
        must(mod("minecraft","1.21.1")&&mod("neoforge","21.1.268")&&mod("create","6.0.10")&&mod("sable","2.0.6")&&mod("aeronautics_bundled","1.3.3")
            &&!ModList.get().isLoaded("tlc_atlas")&&!ModList.get().isLoaded("tlc_expedition")
            &&server.getPackRepository().getSelectedIds().contains("file/tlc_unified_closed"));
        must(!ModList.get().isLoaded("sodium"));
        if("union".equals(profile)){
            must(mod("create_submarine","3.4.8")&&mod("create_high_seas","0.1.2")&&mod("immersive_aircraft","1.7.0+1.21.1")
                &&mod("ad_astra","1.16.26")&&mod("resourcefullib","3.0.12")&&mod("resourcefulconfig","3.0.11")&&mod("common_storage_lib","0.0.10"));
            var loaded=new HashSet<String>();for(var world:server.getAllLevels())loaded.add(world.dimension().location().toString());
            must(loaded.containsAll(Set.of("ad_astra:earth_orbit","ad_astra:glacio","ad_astra:glacio_orbit","ad_astra:mars","ad_astra:mars_orbit","ad_astra:mercury","ad_astra:mercury_orbit","ad_astra:moon","ad_astra:moon_orbit","ad_astra:venus","ad_astra:venus_orbit")));
        }else must("core".equals(profile)&&!ModList.get().isLoaded("create_submarine")&&!ModList.get().isLoaded("immersive_aircraft")&&!ModList.get().isLoaded("ad_astra"));
    }
    private void guard(){
        scope();must(!level.getGameRules().getBoolean(GameRules.RULE_DOMOBSPAWNING)&&!level.getGameRules().getBoolean(GameRules.RULE_DOFIRETICK));
    }
    private void login(PlayerEvent.PlayerLoggedInEvent e){
        if(!scoped||done)return;
        if(e.getEntity() instanceof ServerPlayer p&&p.connection!=null)p.connection.disconnect(Component.literal("Laboratoire fermé."));
        stage="actor";finish(false);
    }
    private void addChunks(int minX,int maxX,int minZ,int maxZ){
        for(int x=minX>>4;x<=maxX>>4;x++)for(int z=minZ>>4;z<=maxZ>>4;z++)held.add(new ChunkPos(x,z));
    }
    private void started(ServerStartedEvent e){
        if(!(e.getServer() instanceof DedicatedServer s)){System.out.println("TLC_UNIFIED_CORE_REFUSED stage=scope phase=0");return;}
        server=s;level=s.overworld();
        try{
            profile=System.getProperty(P+"profile","core");scope();mode=System.getProperty(P+"mode","");nonce=System.getProperty(P+"nonce","");
            root=Path.of(System.getProperty(P+"root",""));
            must(Set.of("seed","cold").contains(mode)&&nonce.matches("[0-9a-f]{32}")&&root.isAbsolute()&&root.normalize().equals(root)&&root.toRealPath().equals(root)
                &&root.getFileName().toString().equals(WORLD+"-"+nonce)&&Path.of("").toRealPath().equals(root));
            Path world=root.resolve(WORLD),marker=root.resolve(".tlc-unified-seal");
            must(world.toRealPath().equals(world)&&server.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize().equals(world));
            byte[] expected=("TLC_UNIFIED_CORE "+mode+" "+nonce+" "+profile+"\n").getBytes(StandardCharsets.US_ASCII);
            must(Files.isRegularFile(marker,LinkOption.NOFOLLOW_LINKS)&&Files.size(marker)==expected.length);
            try(var in=Files.newInputStream(marker,LinkOption.NOFOLLOW_LINKS)){must(Arrays.equals(in.readNBytes(expected.length+1),expected));}
            scoped=true;stage="rules";
            if(mode.equals("seed")){
                must(!Files.exists(root.resolve(".attempt"),LinkOption.NOFOLLOW_LINKS)&&!Files.exists(root.resolve(".cart"),LinkOption.NOFOLLOW_LINKS));
                for(var id:List.of(HUB_STATE,CREATE_STATE,RAIL_STATE))must(state(id).isEmpty());
                level.getGameRules().getRule(GameRules.RULE_DOMOBSPAWNING).set(false,s);
                level.getGameRules().getRule(GameRules.RULE_DOFIRETICK).set(false,s);
            }else{
                Path id=root.resolve(".cart");must(Files.isRegularFile(id,LinkOption.NOFOLLOW_LINKS)&&Files.size(id)==37);
                String raw=Files.readString(id,StandardCharsets.US_ASCII);cartId=UUID.fromString(raw.trim());must(raw.equals(cartId+"\n"));
                must(Files.isRegularFile(root.resolve(".attempt"),LinkOption.NOFOLLOW_LINKS));
            }
            guard();kinetic=Class.forName("com.simibubi.create.content.kinetics.base.KineticBlockEntity");
            addChunks(-31,31,-31,31);addChunks(89,115,-13,13);addChunks(197,227,-6,6);
            addChunks(4046,4145,-22,33);addChunks(-776,-760,-8,8);
            addChunks(-770,-742,-1026,-1010);addChunks(-1803,-1781,1016,1035);
            addChunks(608,991,1016,1031);addChunks(1760,1887,1016,1031);
            addChunks(746,790,-52,52);addChunks(751,785,-1045,-1003);addChunks(1760,1823,-1056,-993);
            addChunks(4598,4618,30,55);must("union".equals(profile)&&held.size()==216);
            stocks=new StockStations(level,root);ancillary=new AncillaryStations(level,root);trainStock=new TrainStockStation(level,root,false);crewStock=new TrainStockStation(level,root,true);trainStock.pairWith(crewStock);var ledger=new SableLedger(level);ground=new GroundStockStation(level,root,ledger);naval=new NavalStockStation(level,root,ledger,ground);submarine=new SubmarineStockStation(level,root,ledger,naval);crewAirship=new CrewAirshipStockStation(level,root,ledger);
            if(mode.equals("cold")){stocks.cold();ancillary.cold();trainStock.cold();crewStock.cold();ground.cold();naval.cold();submarine.cold();crewAirship.cold();}
            started=System.nanoTime();phaseStart=level.getGameTime();
            for(var c:held)level.getChunkSource().addRegionTicket(T,c,TICKET_RADIUS,c,false);
            if("union".equals(profile))System.out.println("TLC_UNIFIED_CORE_UNION_MODS loaded=10 space_dimensions=11 sodium=0");
            System.out.printf("TLC_UNIFIED_CORE_SCOPE mode=%s chunks=216 players=0%n",mode);
        }catch(Exception failure){finish(false);}
    }
    private CompoundTag state(ResourceLocation id){return server.getCommandStorage().get(id);}
    private void put(ResourceLocation id,CompoundTag tag){server.getCommandStorage().set(id,tag);}
    private void command(String cmd){guard();server.getCommands().performPrefixedCommand(server.createCommandSourceStack().withLevel(level).withSuppressedOutput(),cmd);}
    private void clear(int x0,int y0,int z0,int x1,int y1,int z1){
        must(level.getEntities((Entity)null,new AABB(x0,y0,z0,x1+1,y1+1,z1+1)).isEmpty());
        for(int x=x0;x<=x1;x++)for(int y=y0;y<=y1;y++)for(int z=z0;z<=z1;z++){
            var p=new BlockPos(x,y,z);must(level.hasChunkAt(p)&&level.getBlockState(p).isAir()&&level.getBlockEntity(p)==null);
        }
    }
    private void sign(BlockPos p,List<String> lines){
        must(level.getBlockEntity(p) instanceof SignBlockEntity);
        var sign=(SignBlockEntity)level.getBlockEntity(p);
        for(int i=0;i<4;i++)must(sign.getFrontText().getMessage(i,false).getString().equals(lines.get(i)));
    }
    private void hub(boolean sentinel){
        var h=state(HUB_STATE);must(h.getAllKeys().equals(Set.of("revision","hub_attempted","hub_built"))&&h.getInt("revision")==1&&h.getBoolean("hub_attempted")&&h.getBoolean("hub_built"));
        var labels=new HashMap<BlockPos,Integer>();for(int n=0;n<HUB_LABELS.size();n++)labels.put(new BlockPos(-20+10*(n%5),70,-20+10*(n/5)),n);
        for(int x=-30;x<=30;x++)for(int z=-30;z<=30;z++){
            var p=new BlockPos(x,70,z);var expected=labels.containsKey(p)?Blocks.GRAY_CONCRETE:sentinel&&p.equals(HUB_SENTINEL)?Blocks.LAPIS_BLOCK:Blocks.SMOOTH_STONE;
            must(level.getBlockState(p).is(expected));
            var head=p.above();var at=labels.get(p.south());
            if(at!=null)sign(head,List.of(HUB_LABELS.get(at),"Banc en attente","Preuve requise",""));
            else if(Math.abs(x)==30||Math.abs(z)==30)must(level.getBlockState(head).is(Blocks.OAK_FENCE));
            else must(level.getBlockState(head).isAir());
            must(level.getBlockState(head.above()).isAir());
        }
    }
    private void install()throws Exception{
        stage="preflight";clear(-30,70,-30,30,76,30);clear(90,70,-12,114,78,12);clear(198,69,-5,226,74,5);
        must(tagged().isEmpty());
        Files.writeString(root.resolve(".attempt"),"ONE CLOSED INSTALL\n",StandardCharsets.US_ASCII,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS);
        stage="hub";var h=new CompoundTag();h.putBoolean("authorized",true);h.putInt("revision",1);put(HUB_STATE,h);
        command("function tlc_unified:install_hub");
        h=state(HUB_STATE).copy();must(h.getAllKeys().equals(Set.of("authorized","revision","hub_attempted","hub_built"))&&h.getBoolean("hub_built"));h.remove("authorized");put(HUB_STATE,h);hub(false);
        stage="create_install";var cr=new CompoundTag();cr.putBoolean("installing",true);put(CREATE_STATE,cr);
        command("function tlc_playlab:build_station");
        cr=new CompoundTag();cr.putBoolean("installed",true);cr.putInt("version",1);put(CREATE_STATE,cr);
        command("scoreboard objectives add tlc_lab dummy");must(server.getScoreboard().getObjective("tlc_lab")!=null);createLayout();
        stage="rail_install";must(level.setBlockAndUpdate(OUTSIDE,Blocks.GOLD_BLOCK.defaultBlockState()));
        var cap=new CompoundTag();cap.putBoolean("disposable_rail_v1",true);put(RAIL_STATE,cap);
        command("function tlc_rail_lab:install");
        var st=state(RAIL_STATE).copy();must(st.getAllKeys().equals(Set.of("disposable_rail_v1","attempted","attempt_complete"))&&st.getBoolean("attempted")&&st.getBoolean("attempt_complete"));st.remove("disposable_rail_v1");put(RAIL_STATE,st);
        railLayout(false);System.out.println("TLC_UNIFIED_CORE_INSTALLED hub_pads=19 rail_blocks=204 stations=2 routes=0");
        stage="stocks_install";stocks.seed();
        System.out.println("TLC_UNIFIED_CORE_STOCK_INSTALLED air=2 rocket=1 fuel_coal=64 fuel_rocket_mb=3000");
        stage="ancillary_install";ancillary.seed();
        System.out.println("TLC_UNIFIED_CORE_ANCILLARY_INSTALLED camp_blocks=307 containers=4 animals=2 discovery_blocks=8 spawn_preserved=1");
        stage="ground_install";ground.begin();
        stage="train_install";trainStock.begin();System.out.println("TLC_UNIFIED_CORE_TRAIN_TRACK track=384 stations_expected=2");
        next();
    }
    private boolean block(BlockPos p,String id){return BuiltInRegistries.BLOCK.getKey(level.getBlockState(p).getBlock()).equals(ResourceLocation.parse(id));}
    private void createLayout(){
        var c=state(CREATE_STATE);must(c.getAllKeys().equals(Set.of("installed","version"))&&c.getBoolean("installed")&&c.getInt("version")==1);
        for(var e:CREATE_SIGNS.entrySet())sign(e.getKey(),e.getValue());
        must(block(WHEEL,"create:water_wheel")&&level.getBlockState(WHEEL).getValue(BlockStateProperties.FACING)==Direction.EAST);
        for(var p:List.of(UP,SHAFT))must(block(p,"create:shaft")&&level.getBlockState(p).getValue(BlockStateProperties.AXIS)==Direction.Axis.X);
        for(var p:List.of(COG,END))must(block(p,"create:cogwheel")&&level.getBlockState(p).getValue(BlockStateProperties.AXIS)==Direction.Axis.X);
        must(block(CLUTCH,"create:clutch")&&level.getBlockState(CLUTCH).getValue(BlockStateProperties.AXIS)==Direction.Axis.X
            &&level.getBlockState(CREATE_LEVER).is(Blocks.LEVER)
            &&level.getBlockState(CREATE_LEVER).getValue(BlockStateProperties.ATTACH_FACE)==AttachFace.FLOOR
            &&level.getBlockState(CREATE_LEVER).getValue(BlockStateProperties.HORIZONTAL_FACING)==Direction.NORTH
            &&level.getBlockState(new BlockPos(100,71,-4)).is(Blocks.WATER)&&level.getFluidState(new BlockPos(100,71,-4)).isSource());
        for(int x=94;x<=110;x++){
            var p=new BlockPos(x,70,8);must(level.getBlockState(p).is(x==94?Blocks.GOLD_BLOCK:x==110?Blocks.REDSTONE_BLOCK:Blocks.SMOOTH_STONE));
            must(level.getBlockState(p.above()).isAir()&&level.getBlockState(p.above(2)).isAir());
        }
    }
    private double read(BlockPos p,String method)throws Exception{
        var be=level.getBlockEntity(p);must(be!=null&&kinetic.isInstance(be));
        double value=((Number)be.getClass().getMethod(method).invoke(be)).doubleValue();must(Double.isFinite(value));return value;
    }
    private static boolean close(double a,double b){return Math.abs(a-b)<0.001;}
    private boolean createActive(boolean on)throws Exception{
        var board=server.getScoreboard();var obj=board.getObjective("tlc_lab");must(obj!=null);
        for(String key:RPM_SCORES)board.getOrCreatePlayerScore(ScoreHolder.forNameOnly("#"+key),obj).set(Integer.MIN_VALUE);
        command("function tlc_playlab:smoke");var fresh=new HashMap<String,Integer>();
        for(String key:RPM_SCORES){var val=board.getPlayerScoreInfo(ScoreHolder.forNameOnly("#"+key),obj);must(val!=null&&val.value()!=Integer.MIN_VALUE);fresh.put(key,val.value());}
        double generated=read(WHEEL,"getGeneratedSpeed"),wheel=read(WHEEL,"getSpeed"),up=read(UP,"getSpeed"),clutch=read(CLUTCH,"getSpeed"),cog=read(COG,"getSpeed"),shaft=read(SHAFT,"getSpeed"),end=read(END,"getSpeed");
        var wheelEntity=level.getBlockEntity(WHEEL);must(wheelEntity!=null);int flow=wheelEntity.getClass().getField("flowScore").getInt(wheelEntity);
        boolean powered=level.getBlockState(CLUTCH).getValue(BlockStateProperties.POWERED),lever=level.getBlockState(CREATE_LEVER).getValue(BlockStateProperties.POWERED),signal=level.hasNeighborSignal(CLUTCH);
        return fresh.get("wheel")==1&&Math.abs((long)fresh.get("flow"))>=1&&fresh.get("flow")==flow&&fresh.get("upstream")!=0
            &&close(generated,wheel)&&close(wheel,up)&&Math.abs(up)>0.001&&close(fresh.get("upstream"),up)&&close(fresh.get("downstream"),cog)
            &&powered==!on&&lever==!on&&signal==!on&&fresh.get("clutchoff")== (on?1:0)&&fresh.get("clutchon")== (on?0:1)
            &&(on?(close(up,clutch)&&close(up,cog)&&close(cog,shaft)&&close(shaft,end)):(close(cog,0)&&close(shaft,0)&&close(end,0)));
    }
    private void toggleCreate(boolean target){
        var before=level.getBlockState(CREATE_LEVER);must(before.is(Blocks.LEVER)&&before.getValue(BlockStateProperties.POWERED)!=target&&level.hasNeighborSignal(CLUTCH)!=target);
        ((LeverBlock)before.getBlock()).pull(before,level,CREATE_LEVER,null);
        must(level.getBlockState(CREATE_LEVER).getValue(BlockStateProperties.POWERED)==target&&level.hasNeighborSignal(CLUTCH)==target);
    }
    private List<Entity> intersecting(){return level.getEntities((Entity)null,HALO);}
    private List<Entity> tagged(){
        var out=new ArrayList<Entity>();
        for(var world:server.getAllLevels())for(var e:world.getAllEntities())if(e.getTags().contains(TAG))out.add(e);
        return out;
    }
    private static boolean inside(AABB zone,AABB body){
        return body.minX>=zone.minX&&body.minY>=zone.minY&&body.minZ>=zone.minZ
            &&body.maxX<=zone.maxX&&body.maxY<=zone.maxY&&body.maxZ<=zone.maxZ;
    }
    private static BlockState rail(boolean special,boolean powered){
        return special?Blocks.POWERED_RAIL.defaultBlockState().setValue(PoweredRailBlock.SHAPE,RailShape.EAST_WEST)
            .setValue(PoweredRailBlock.POWERED,powered).setValue(BlockStateProperties.WATERLOGGED,false):
            Blocks.RAIL.defaultBlockState().setValue(RailBlock.SHAPE,RailShape.EAST_WEST).setValue(BlockStateProperties.WATERLOGGED,false);
    }
    private static BlockState expected(BlockPos p,boolean on){
        if(p.equals(OUTSIDE))return Blocks.GOLD_BLOCK.defaultBlockState();
        int x=p.getX(),y=p.getY(),z=p.getZ();
        if(x<200||x>224||y<70||y>72||z< -3||z>3)return Blocks.AIR.defaultBlockState();
        if(y==70)return z==0&&x>=205&&x<=216?Blocks.REDSTONE_BLOCK.defaultBlockState():Blocks.SMOOTH_STONE.defaultBlockState();
        if(SIGNS.containsKey(p))return Blocks.OAK_SIGN.defaultBlockState().setValue(BlockStateProperties.ROTATION_16,0).setValue(BlockStateProperties.WATERLOGGED,false);
        if(p.equals(LEVER))return Blocks.LEVER.defaultBlockState().setValue(BlockStateProperties.ATTACH_FACE,AttachFace.FLOOR)
            .setValue(BlockStateProperties.HORIZONTAL_FACING,Direction.NORTH).setValue(BlockStateProperties.POWERED,on);
        if(y==71&&z==0){
            if(x==200)return Blocks.STONE.defaultBlockState();
            if(x==224)return Blocks.SMOOTH_STONE.defaultBlockState();
            if(x==201)return rail(true,on);
            if(x>=205&&x<=216)return rail(true,true);
            if(x>=219)return rail(true,false);
            return rail(false,false);
        }
        return Blocks.AIR.defaultBlockState();
    }
    private void railLayout(boolean on){
        must(state(RAIL_STATE).getAllKeys().equals(Set.of("attempted","attempt_complete"))&&state(RAIL_STATE).getBoolean("attempted")&&state(RAIL_STATE).getBoolean("attempt_complete"));
        int stationBlocks=0;
        for(int x=198;x<=226;x++)for(int y=69;y<=74;y++)for(int z=-5;z<=5;z++){
            var p=new BlockPos(x,y,z);var wanted=expected(p,on);
            if(!wanted.isAir()&&!p.equals(OUTSIDE))stationBlocks++;
            must(level.hasChunkAt(p)&&level.getBlockState(p).equals(wanted));
            var be=level.getBlockEntity(p);
            if(SIGNS.containsKey(p)){
                must(be instanceof SignBlockEntity);
                var sign=(SignBlockEntity)be;
                for(int i=0;i<4;i++)must(sign.getFrontText().getMessage(i,false).getString().equals(SIGNS.get(p).get(i)));
            }else must(be==null);
        }
        must(stationBlocks==204);
    }
    private Minecart cart(){
        must(cartId!=null);var e=level.getEntity(cartId);
        must(e instanceof Minecart&&e.getType()==EntityType.MINECART&&e.isAlive()&&e.getPassengers().isEmpty()
            &&e.getTags().equals(Set.of(TAG))&&e.getCustomName()!=null&&"Cart du laboratoire".equals(e.getCustomName().getString()));
        List<Entity> tagged=tagged();must(tagged.size()==1&&tagged.get(0)==e);
        must(inside(LANE,e.getBoundingBox())&&Math.abs(e.getZ()-BERTH.z)<0.20&&Math.abs(e.getY()-BERTH.y)<0.45);
        return (Minecart)e;
    }
    private void cartTicked(EntityTickEvent.Post e){
        if(done||!scoped||cartId==null)return;
        var entity=e.getEntity();
        if(entity.level()!=level||!cartId.equals(entity.getUUID()))return;
        // Observe actual completed entity work, never invoke Entity.tick() ourselves.
        cartPosts++;lastCartPostGameTime=level.getGameTime();
    }
    private void observeCartTick(Minecart c){
        int observed=c.tickCount;
        if(lastCartTick>=0&&(observed!=lastCartTick+1||cartPosts!=lastCartPosts+1||lastCartPostGameTime!=level.getGameTime())){
            System.out.printf("TLC_UNIFIED_CORE_CART_TICK_GAP phase=%d prior=%d actual=%d post_prior=%d post_actual=%d same_game_tick=%d%n",phase,lastCartTick,observed,lastCartPosts,cartPosts,lastCartPostGameTime==level.getGameTime()?1:0);
            must(false);
        }
        must(observed>=0&&cartPosts>=0&&cartPosts<1200);lastCartTick=observed;lastCartPosts=cartPosts;
    }
    private static boolean parked(Minecart c){
        return c.position().distanceToSqr(BERTH)<=0.0225&&c.getDeltaMovement().lengthSqr()<=MAX_IDLE_SPEED_SQUARED;
    }
    private boolean startPowered(){
        var s=level.getBlockState(START);must(s.is(Blocks.POWERED_RAIL));return s.getValue(PoweredRailBlock.POWERED);
    }
    private boolean leverPowered(){return level.getBlockState(LEVER).getValue(BlockStateProperties.POWERED);}
    private void toggleRail(boolean target){
        guard();var before=level.getBlockState(LEVER);
        must(before.is(Blocks.LEVER)&&before.getValue(BlockStateProperties.POWERED)!=target);
        ((LeverBlock)before.getBlock()).pull(before,level,LEVER,null);
        // Native no-actor stimulus (official explosion path also supplies null), not a player click.
        must(leverPowered()==target);
    }
    private static boolean terminal(Minecart c){
        return c.getX()>=219.0&&c.getX()<=224.0&&c.getDeltaMovement().lengthSqr()<=MAX_IDLE_SPEED_SQUARED;
    }
    private void onlyCart(Minecart c){var observed=intersecting();must(observed.size()==1&&observed.get(0)==c);}
    private boolean resetLane(Minecart c){
        guard();
        // Full external AABB, exact native UUID and terminal state. Refuse before any mutation.
        if(!terminal(c)||!inside(LANE,c.getBoundingBox())||!c.getPassengers().isEmpty()
            ||intersecting().size()!=1||intersecting().get(0)!=c)return false;
        railLayout(true);must(startPowered()&&leverPowered()&&level.hasNeighborSignal(START));
        toggleRail(false);
        // Native power transition must actually settle synchronously; otherwise discard, not force rail state.
        must(!leverPowered()&&!level.hasNeighborSignal(START)&&!startPowered());
        railLayout(false);onlyCart(c);
        c.setPos(BERTH.x,BERTH.y,BERTH.z);c.setDeltaMovement(Vec3.ZERO);
        must(cart()==c&&parked(c));return true;
    }
    private void capture()throws Exception{
        var entities=intersecting();must(entities.size()==1&&entities.get(0) instanceof Minecart);cartId=entities.get(0).getUUID();
        var c=cart();must(parked(c));parkedPosition=c.position();
        Files.writeString(root.resolve(".cart"),cartId+"\n",StandardCharsets.US_ASCII,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS);
    }
    private void checkParked(){
        var c=cart();onlyCart(c);must(parked(c)&&c.position().distanceToSqr(parkedPosition)<=0.0225&&!leverPowered()&&!startPowered()&&!level.hasNeighborSignal(START));
        railLayout(false);
    }
    private void resetCreate(){
        stage="reset_create";checkParked();hub(false);
        must(level.getEntities((Entity)null,new AABB(90,70,-12,115,79,13)).isEmpty());
        command("setblock -4 70 0 minecraft:lapis_block");command("setblock 98 70 7 minecraft:obsidian");
        must(level.getBlockState(HUB_SENTINEL).is(Blocks.LAPIS_BLOCK)&&level.getBlockState(CREATE_SENTINEL).is(Blocks.OBSIDIAN));
        command("function tlc_playlab:build_station");
        must(level.getBlockState(CREATE_SENTINEL).is(Blocks.SMOOTH_STONE));hub(true);checkParked();createLayout();
        command("setblock -4 70 0 minecraft:smooth_stone");hub(false);
    }
    private void resetRail(Minecart c){
        stage="foreign_reset";onlyCart(c);railLayout(true);
        var foreign=EntityType.ARMOR_STAND.create(level);must(foreign!=null);foreign.setPos(BERTH.x,BERTH.y,BERTH.z);must(level.addFreshEntity(foreign));
        var bodies=intersecting();must(bodies.size()==2&&bodies.contains(c)&&bodies.contains(foreign)&&foreign.getBoundingBox().intersects(LANE));
        Vec3 before=c.position(),foreignBefore=foreign.position(),velocity=c.getDeltaMovement(),foreignVelocity=foreign.getDeltaMovement();
        must(!resetLane(c)&&cart()==c&&c.position().equals(before)&&foreign.position().equals(foreignBefore)&&c.getDeltaMovement().equals(velocity)&&foreign.getDeltaMovement().equals(foreignVelocity)&&foreign.isAlive()&&leverPowered()&&startPowered());
        railLayout(true);foreign.discard();onlyCart(c);must(resetLane(c));hub(false);createLayout();parkedPosition=c.position();
        System.out.println("TLC_UNIFIED_CORE_RAIL_RESET same_uuid=1 foreign_refusal=1 create_preserved=1 hub_preserved=1");
        next();
    }
    private void next(){phase++;phaseStart=level.getGameTime();stable=0;}
    private void tick(ServerTickEvent.Post e){
        if(done||!scoped||e.getServer()!=server)return;
        try{
            stage="tick_guard";guard();
            // The closed host has no players or persistent forced chunks.
            // Keep the native world idle timer from suspending entity work
            // during this bounded synthetic proof; never call entity.tick().
            level.resetEmptyTime();
            stage="wall_budget";must(System.nanoTime()-started<120_000_000_000L);
            long now=level.getGameTime();
            if(phase>0){stage="tick_budget";must(now==lastActiveGameTime+1);
                // Preserve the original 500-tick limit until all historic stocks
                // are ready. The additional exact 199-tick author/rest window +
                // 45 park ticks is a separately bounded increment, not a global relaxation.
                if(mode.equals("seed")&&phase==6&&crewSeedStart>=0){must(crewSeedStart-phaseStart<=500&&now-crewSeedStart<=250&&now-phaseStart<=750);}
                else must(now-phaseStart<=500);
                lastActiveGameTime=now;}
            stage="chunks";
            for(var c:held)if(level.getChunkSource().getChunkNow(c.x,c.z)==null||!level.getChunkSource().isPositionTicking(c.toLong())
                ||!level.areEntitiesLoaded(c.toLong())||!level.isPositionEntityTicking(new BlockPos((c.x<<4)+8,70,(c.z<<4)+8))){
                must(phase==0);settle=0;return;
            }
            if(phase==0&&++settle<3)return;
            if(phase==0){
                System.out.println("TLC_UNIFIED_CORE_ENTITY_CHUNKS_READY chunks=216 samples=3");
                lastActiveGameTime=now;
                if(mode.equals("seed")){install();return;}
                next();return;
            }
            if(mode.equals("seed")){
                if(!ground.ready()){stage="ground_seed";ground.tickSeed();}
                else if(!naval.ready()){stage="naval_seed";if(!naval.begun())naval.begin();else naval.tickSeed();}
                else if(!submarine.ready()){stage="submarine_seed";if(!submarine.begun())submarine.begin();else submarine.tickSeed();}
                else if(phase==6&&!crewAirship.ready()&&trainStock.ready()&&crewStock.ready()){
                    stage="crew_airship_seed";
                    if(!crewAirship.begun()){
                        must(crewSeedStart<0&&now-phaseStart<=500);
                        stocks.verify(true);ancillary.verify();ground.verify();naval.verify();submarine.verify();trainStock.verify();crewStock.verify();
                        crewSeedStart=now;crewAirship.begin();
                    }else{crewAirship.tickSeed();if(crewAirship.ready()){crewSeedReadyAt=now;must(crewSeedReadyAt-crewSeedStart==199);}}
                }
                if(!trainStock.ready()){stage="train_seed";trainStock.tickSeed();}
                else if(!crewStock.ready()){
                    stage="crew_seed";if(!crewStock.begun())crewStock.begin();else crewStock.tickSeed();
                }
            }
            if(mode.equals("cold")){
                stage="cold";must(phase==1);
                long elapsed=now-phaseStart;
                if(elapsed>=40&&!submarine.ready()){stage="submarine_cold";submarine.tickCold();}
                if(elapsed>=40&&!crewAirship.ready()){stage="crew_airship_cold";crewAirship.tickCold();}
                if(elapsed!=40&&elapsed!=80&&!(elapsed>80&&submarine.ready()&&crewAirship.ready()))return;
                hub(false);createLayout();railLayout(false);var c=cart();onlyCart(c);must(parked(c)&&createActive(true));
                stage="stocks_cold";stocks.verify(true);stage="ancillary_cold";ancillary.verify();stage="train_cold";trainStock.verify();stage="crew_cold";crewStock.verify();stage="ground_cold";ground.verify();stage="naval_cold";naval.verify();
                if(elapsed==40){System.out.println("TLC_UNIFIED_CORE_STOCK_COLD_FIRST same_uuids=3 fuel_preserved=1");System.out.println("TLC_UNIFIED_CORE_ANCILLARY_COLD_FIRST same_animals=2 stock_preserved=1 discovery_preserved=1");System.out.println("TLC_UNIFIED_CORE_TRAIN_COLD_FIRST same_train=1 parked=1");System.out.println("TLC_UNIFIED_CORE_CREW_COLD_FIRST distinct_trains=2 same_train=1 stock_preserved=1");System.out.println("TLC_UNIFIED_CORE_GROUND_COLD_FIRST same_body=1 slots=4 blocks=53 coal=8 brakes=4");System.out.println("TLC_UNIFIED_CORE_NAVAL_COLD_FIRST distinct_bodies=4 hull=58 seats=3 coal=8 disabled=1");System.out.println("TLC_UNIFIED_CORE_COLD_FIRST same_uuid=1 create_active=1");return;}
                if(elapsed==80){
                System.out.println("TLC_UNIFIED_CORE_STOCK_COLD_SECOND same_uuids=3 fuel_preserved=1 stock_tick_progress=3");
                System.out.println("TLC_UNIFIED_CORE_ANCILLARY_COLD_SECOND same_animals=2 stock_preserved=1 discovery_preserved=1 animal_tick_progress=2");
                System.out.println("TLC_UNIFIED_CORE_TRAIN_COLD_SECOND same_train=1 parked=1 track=384 carriage_blocks=204 seats=4 controls=2 conductors=2 schedule_item=1");
                System.out.println("TLC_UNIFIED_CORE_CREW_COLD_SECOND distinct_graphs=2 same_train=1 parked=1 track=128 carriage_blocks=25 seats=4 controls=2 stations=3 mounted_barrels=2");
                System.out.println("TLC_UNIFIED_CORE_GROUND_COLD_SECOND same_body=1 slots=4 blocks=53 coal=8 brakes=4");
                System.out.println("TLC_UNIFIED_CORE_NAVAL_COLD_SECOND distinct_bodies=4 hull=58 seats=3 coal=8 disabled=1");
                }
                if(!submarine.ready()||!crewAirship.ready())return;
                stage="submarine_cold";submarine.verify();stage="crew_airship_cold";crewAirship.verify();System.out.println("TLC_UNIFIED_CORE_CREW_AIRSHIP_COLD same_body=1 bodies=4 hull=698 quay=11 settings=1 players=0");
                System.out.println("TLC_UNIFIED_CORE_SUB415_COLD_VALIDATED distinct_bodies=4 same_uuid=1 cells=203 corners=1624 water=17383 samples=21 motors=4 downstream_zero=1 players=0 dive=0");
                for(var point:TransitSafety.Point.values())expectTransit(point,TransitSafety.standingWitness(point),TransitSafety.Check.OK,"point");
                System.out.println("TLC_UNIFIED_CORE_TRANSIT_COLD safe_points=7 players=0");habitableTransit("cold");
                save();System.out.println("TLC_UNIFIED_CORE_COLD_PASS same_uuid=1 create_active=1 hub_pads=19 stock_fixtures=12 players=0 routes=0");finish(true);return;
            }
            if(phase==1){
                stage="initial";if(now-phaseStart<3)return;
                if(cartId==null)capture();var c=cart();observeCartTick(c);checkParked();createLayout();
                stable=createActive(true)?stable+1:0;
                if(stable>=21){System.out.println("TLC_UNIFIED_CORE_CREATE_ACTIVE rail_parked=1 samples=21");next();toggleCreate(true);}
                return;
            }
            stage="cart_identity";var c=cart();stage="cart_tick";observeCartTick(c);
            if(phase==2||phase==3||phase==4){
                stage=phase==2?"create_stop":phase==3?"create_resume":"create_reset_settle";checkParked();createLayout();
                stable=createActive(phase!=2)?stable+1:0;
                if(stable>=3){
                    if(phase==2){System.out.println("TLC_UNIFIED_CORE_CREATE_STOP rail_preserved=1");next();toggleCreate(false);}
                    else if(phase==3){System.out.println("TLC_UNIFIED_CORE_CREATE_RESUME rail_preserved=1");resetCreate();next();}
                    else {System.out.println("TLC_UNIFIED_CORE_CREATE_RESET rail_preserved=1 hub_preserved=1");next();toggleRail(true);}
                }
                return;
            }
            if(phase==5){
                stage="rail_travel";onlyCart(c);railLayout(true);must(leverPowered()&&startPowered()&&level.hasNeighborSignal(START)&&createActive(true));
                double d=c.getX()-BERTH.x;if(d>=6&&d<=14)midpoint=true;
                stable=terminal(c)&&d>=15?stable+1:0;
                if(midpoint&&stable>=21){
                    System.out.printf(Locale.ROOT,"TLC_UNIFIED_CORE_RAIL_TRAVEL signed=%.5f stable=21 create_active=1%n",d);
                    resetRail(c);return;
                }
                must(++travel<180);return;
            }
            stage="park";must(phase==6);checkParked();must(createActive(true));
            if(!trainStock.ready()||!crewStock.ready()||!ground.ready()||!naval.ready()||!submarine.ready()||!crewAirship.ready())return;
            ++park;
            if(park==24||park==45){stage="stocks_seed";stocks.verify(true);stage="ancillary_seed";ancillary.verify();stage="train_seed";trainStock.verify();stage="crew_seed";crewStock.verify();stage="ground_seed";ground.verify();stage="naval_seed";naval.verify();stage="submarine_seed";submarine.verify();stage="crew_airship_seed";crewAirship.verify();}
            if(park>=45){must(crewSeedStart>=0&&crewSeedReadyAt-crewSeedStart==199);System.out.printf(Locale.ROOT,"TLC_UNIFIED_CORE_CREW_AIRSHIP_PHASE prior_ticks=%d build_ticks=199 park_ticks=45%n",crewSeedStart-phaseStart);System.out.println("TLC_UNIFIED_CORE_CREW_AIRSHIP_SEED same_body=1 bodies=4 hull=698 quay=11 settings=1 players=0");System.out.println("TLC_UNIFIED_CORE_RAIL_PARK_WITNESS samples=45 gaps=0");System.out.println("TLC_UNIFIED_CORE_STOCK_SEED_VALIDATED same_uuids=3 fuel_preserved=1 stock_tick_progress=3");System.out.println("TLC_UNIFIED_CORE_ANCILLARY_SEED_VALIDATED same_animals=2 stock_preserved=1 discovery_preserved=1 animal_tick_progress=2");System.out.println("TLC_UNIFIED_CORE_TRAIN_SEED_VALIDATED same_train=1 parked=1 track=384 carriage_blocks=204 seats=4 controls=2 conductors=2 schedule_item=1 idle_samples=21");System.out.println("TLC_UNIFIED_CORE_CREW_SEED_VALIDATED distinct_graphs=2 parked=1 track=128 carriage_blocks=25 seats=4 controls=2 stations=3 mounted_barrels=2 idle_samples=21 stock_preserved=1");System.out.println("TLC_UNIFIED_CORE_GROUND_SEED_VALIDATED same_body=1 slots=4 blocks=53 coal=8 brakes=4");System.out.println("TLC_UNIFIED_CORE_NAVAL_SEED_VALIDATED distinct_bodies=4 hull=58 seats=3 coal=8 disabled=1 idle_samples=20");System.out.println("TLC_UNIFIED_CORE_SUB415_SEED_VALIDATED distinct_bodies=4 cells=203 dry_hull=199 static=4117 signs=4 corners=1624 water=17383 wet_ladders=32 samples=21 motors=4 downstream_zero=1 players=0 dive=0");hub(false);createLayout();transitWitness();habitableTransit("seed");save();System.out.println("TLC_UNIFIED_CORE_SEED_PASS same_uuid=1 create_active=1 hub_pads=19 stock_fixtures=12 players=0 routes=0");finish(true);}
        }catch(Exception failure){
            if(stage.startsWith("stocks_")&&stocks!=null)stocks.diagnostic(failure);
            if(stage.startsWith("ancillary_")&&ancillary!=null)ancillary.diagnostic();
            if(stage.startsWith("train_")&&trainStock!=null)System.out.println("TLC_UNIFIED_CORE_TRAIN_REFUSAL phase_gate="+trainStock.witness());
            if(stage.startsWith("crew_airship_")&&crewAirship!=null)System.out.println("TLC_UNIFIED_CORE_CREW_AIRSHIP_REFUSAL gate="+crewAirship.gate());
            if(stage.startsWith("submarine_")&&submarine!=null)System.out.println("TLC_UNIFIED_CORE_SUB415_REFUSAL gate="+submarine.gate());
            if(stage.startsWith("naval_")&&naval!=null){System.out.println("TLC_UNIFIED_CORE_NAVAL_REFUSAL gate="+naval.gate());System.out.println(naval.refusalMetrics());System.out.println(naval.actorMetrics());}
            if(stage.startsWith("ground_")&&ground!=null)System.out.println("TLC_UNIFIED_CORE_GROUND_REFUSAL gate="+ground.gate());
            if(stage.startsWith("crew_")&&crewStock!=null)System.out.println("TLC_UNIFIED_CORE_CREW_REFUSAL phase_gate="+crewStock.witness());
            finish(false);
        }
    }
    private void habitableTransit(String mode){
        stage="habitable_transit";must(mode.equals("seed")||mode.equals("cold"));int points=0;
        for(var station:StockTransitWitness.Station.values()){
            var route=List.of(station.pad,station.entry,station.exit);
            for(int i=0;i<route.size();i++){
                var check=StockTransitWitness.closedPoint(level,route.get(i));
                if(check!=StockTransitWitness.Check.OK)System.out.println("TLC_UNIFIED_CORE_HABITABLE_TRANSIT_REFUSAL station="+station.name()+" kind="+i+" check="+check.name());
                must(check==StockTransitWitness.Check.OK);points++;
            }
        }
        must(points==27);
        for(var point:List.of(StockTransitWitness.CREW_AIRSHIP_ENTRY,StockTransitWitness.CREW_AIRSHIP_EXIT)){
            var check=StockTransitWitness.closedPoint(level,point);if(check!=StockTransitWitness.Check.OK)System.out.println("TLC_UNIFIED_CORE_HABITABLE_TRANSIT_REFUSAL station=CREW_AIRSHIP kind="+(point==StockTransitWitness.CREW_AIRSHIP_ENTRY?1:2)+" check="+check.name());must(check==StockTransitWitness.Check.OK);points++;}
        must(points==29);
        boolean sable=StockTransitWitness.closedSableNegative(level);
        if(!sable)System.out.println("TLC_UNIFIED_CORE_HABITABLE_TRANSIT_REFUSAL station=NEGATIVE kind=0 check=SABLE");
        must(sable);
        boolean foreign=StockTransitWitness.closedForeignNegative(level);
        if(!foreign)System.out.println("TLC_UNIFIED_CORE_HABITABLE_TRANSIT_REFUSAL station=NEGATIVE kind=1 check=FOREIGN");
        must(foreign);
        System.out.println("TLC_UNIFIED_CORE_HABITABLE_TRANSIT mode="+mode+" safe_points=29 sable_overlap=4 foreign_overlap=3 players=0 routes=0");
    }
    private void expectTransit(TransitSafety.Point point,AABB body,TransitSafety.Check expected,String step){
        var actual=TransitSafety.check(level,point,null,body);
        if(actual!=expected)System.out.printf("TLC_UNIFIED_CORE_TRANSIT_REFUSAL step=%s point=%s expected=%s actual=%s%n",step,point,expected,actual);
        must(actual==expected);
    }
    private void transitWitness(){
        stage="transit";
        // Full body checks on authored locations, not entity-origin selectors.
        for(var point:TransitSafety.Point.values())expectTransit(point,TransitSafety.standingWitness(point),TransitSafety.Check.OK,"point");
        var p=TransitSafety.Point.RAIL_ENTRY;var body=TransitSafety.standingWitness(p);
        var base=p.block.below();var head=p.block.above();
        must(level.setBlockAndUpdate(base,Blocks.AIR.defaultBlockState()));expectTransit(p,body,TransitSafety.Check.FLOOR,"floor");
        must(level.setBlockAndUpdate(base,p.floor));expectTransit(p,body,TransitSafety.Check.OK,"floor_restore");
        must(level.setBlockAndUpdate(head,Blocks.STONE.defaultBlockState()));expectTransit(p,body,TransitSafety.Check.OBSTRUCTION,"head");
        must(level.setBlockAndUpdate(head,Blocks.AIR.defaultBlockState()));expectTransit(p,body,TransitSafety.Check.OK,"head_restore");
        var foreign=EntityType.ARMOR_STAND.create(level);must(foreign!=null);
        foreign.setPos(p.block.getX()+1.01,p.block.getY(),p.block.getZ()+0.5);
        must(level.addFreshEntity(foreign));
        boolean outside=foreign.getX()>p.block.getX()+1,overlap=foreign.getBoundingBox().intersects(body);
        if(!outside||!overlap)System.out.printf("TLC_UNIFIED_CORE_TRANSIT_FOREIGN_SETUP outside=%d overlap=%d%n",outside?1:0,overlap?1:0);
        must(outside&&overlap);expectTransit(p,body,TransitSafety.Check.FOREIGN,"foreign");
        foreign.discard();expectTransit(p,body,TransitSafety.Check.OK,"foreign_restore");
        expectTransit(p,body.move(0.35,0,0),TransitSafety.Check.BODY,"oversize");
        must(!TransitSafety.validPair(TransitSafety.Point.RAIL_PAD,TransitSafety.Point.RAIL_ENTRY,false)
            &&TransitSafety.validPair(TransitSafety.Point.RAIL_RETURN,TransitSafety.Point.HUB,false)
            &&TransitSafety.validPair(TransitSafety.Point.CREATE_PAD,TransitSafety.Point.CREATE_ENTRY,true));
        hub(false);railLayout(false);createLayout();
        System.out.println("TLC_UNIFIED_CORE_TRANSIT_GEOMETRY safe_points=7 floor_refusal=1 obstruction_refusal=1 foreign_aabb_refusal=1 oversize_refusal=1 return_when_disabled=1 players=0");
    }
    private void save(){stage="save";must(server.saveEverything(true,true,true));IOUtilities.waitUntilIOWorkerComplete();}
    private void finish(boolean success){
        if(done)return;done=true;
        if(!success)System.out.println("TLC_UNIFIED_CORE_REFUSED stage="+stage+" phase="+phase);
        if(scoped&&server!=null){
            try{for(var c:held)level.getChunkSource().removeRegionTicket(T,c,TICKET_RADIUS,c,false);held.clear();}
            catch(Exception f){System.out.println("TLC_UNIFIED_CORE_REFUSED stage=cleanup phase="+phase);}
            server.halt(false);
        }
    }
}
