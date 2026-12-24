package fr.tlc.unified;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.nio.file.attribute.*;
import java.security.*;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.network.chat.Component;
import net.minecraft.world.damagesource.DamageTypes;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.level.TicketType;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.SignBlockEntity;
import net.minecraft.world.level.levelgen.FlatLevelSource;
import net.minecraft.world.level.storage.LevelResource;
import net.minecraft.world.phys.AABB;
import net.neoforged.fml.ModList;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.common.util.FakePlayer;
import net.neoforged.neoforge.event.entity.player.*;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.level.BlockEvent;
import net.neoforged.neoforge.event.server.*;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/** Source-only common player owner, no launch path while either source lock is false.
 * Dedicated Linux/Docker, private fresh synthetic world only. Two admitted stations;
 * no reuse of the archived proof mod or #589 trigger/creative routes.
 */
@Mod("tlc_unified_player_host")
public final class UnifiedPlayerHost implements UnifiedPlayerStations.Owner, StockPlayerAccess.Owner {
    private static final boolean ACTIVATION=false;
    private static final String P="tlc.unified.player.", WORLD="tlc-unified-core";
    private static final Path ROOT=Path.of("/data/play"), WORLD_PATH=ROOT.resolve(WORLD), REPORT=ROOT.resolve("native-reports");
    private static final String HOST_JAR="tlc-unified-player-host.jar";
    private static final Set<PosixFilePermission> PRIVATE=PosixFilePermissions.fromString("rwx------");
    private static final TicketType<ChunkPos> T=TicketType.create("tlc_unified_player",Comparator.comparingLong(ChunkPos::toLong));
    private static final List<String> LABELS=List.of("Atelier Create","Wagon Vanilla","Sol individuel","Sol collectif","Train Create","Train équipage","Bateau","Sous-marin","Vol civil","Espace","Ingénierie","Découvertes","Foyer et animaux","Météo","Rôles","Director","Sauvegardes","Audio et radio","Environnement");
    private static final AABB HUB=new AABB(-30,69,-30,31,80,31), CREATE=new AABB(90,69,-12,115,80,13), RAIL=new AABB(198,69,-5,227,80,6);
    private static final BlockPos CREATE_LEVER=new BlockPos(102,73,1), RAIL_LEVER=new BlockPos(200,72,0);
    private final Set<ChunkPos> held=new HashSet<>();
    private final Map<Path,BasicFileAttributes> pinned=new HashMap<>();
    private DedicatedServer server;
    private ServerLevel level;
    private UnifiedPlayerStations stations;
    private StockPlayerAccess stockAccess;
    private StockReadback stockReadback;
    private GroundControlAdapter groundControl;
    private boolean stockRouteProof,trialHooks,trialFixtureObserved;
    private SessionJournal journal;
    private UUID worldId,sessionId,railId;
    private Set<String> expectedWhitelist=Set.of();
    private int port;
    private boolean bound,ready,closed;
    private long started;
    private int stable;
    public UnifiedPlayerHost(){
        if(ACTIVATION&&Boolean.getBoolean(P+"armed")){
            var bus=NeoForge.EVENT_BUS;
            bus.addListener(this::started);bus.addListener(this::tick);bus.addListener(this::stopping);
            bus.addListener(this::login);bus.addListener(this::click);
            bus.addListener(this::entity);bus.addListener(this::entitySpecific);bus.addListener(this::useItem);
            bus.addListener(this::attack);bus.addListener(this::breakBlock);bus.addListener(this::place);bus.addListener(this::emergencyFall);
        }
    }
    private static void must(boolean c){if(!c)throw new IllegalStateException("guard");}
    private static boolean mod(String id,String version){return ModList.get().getModContainerById(id).map(m->version.equals(m.getModInfo().getVersion().toString())).orElse(false);}
    private static BasicFileAttributes attrs(Path p)throws IOException{return Files.readAttributes(p,BasicFileAttributes.class,LinkOption.NOFOLLOW_LINKS);}
    private static void directory(Path p)throws IOException{
        var a=attrs(p);must(a.isDirectory()&&!a.isSymbolicLink()&&p.equals(p.toRealPath()));
    }
    private static void privateDirectory(Path p)throws IOException{
        directory(p);must(Files.getPosixFilePermissions(p,LinkOption.NOFOLLOW_LINKS).equals(PRIVATE)
            &&Files.getOwner(p,LinkOption.NOFOLLOW_LINKS).equals(Files.getOwner(ROOT,LinkOption.NOFOLLOW_LINKS)));
    }
    private static byte[] readBounded(Path p,int size)throws IOException{
        var a=attrs(p);must(a.isRegularFile()&&!a.isSymbolicLink()&&p.toRealPath().equals(p)&&a.size()<=size&&a.size()>0
            &&((Number)Files.getAttribute(p,"unix:nlink",LinkOption.NOFOLLOW_LINKS)).longValue()==1);
        try(var in=Files.newInputStream(p,LinkOption.NOFOLLOW_LINKS)){
            byte[] raw=in.readNBytes(size+1);must(raw.length==a.size());return raw;
        }
    }
    private static UUID v4(String text){var id=UUID.fromString(text);must(id.toString().equals(text)&&id.version()==4&&id.variant()==2);return id;}
    private String value(String key){return System.getProperty(P+key,"");}
    private void filePin(Path path,String expected,String algorithm)throws Exception {
        var before=attrs(path);must(before.isRegularFile()&&!before.isSymbolicLink()&&path.toRealPath().equals(path)&&before.size()>0&&before.size()<=64L<<20
            &&((Number)Files.getAttribute(path,"unix:nlink",LinkOption.NOFOLLOW_LINKS)).longValue()==1&&before.fileKey()!=null);
        MessageDigest dig=MessageDigest.getInstance(algorithm);
        try(var in=Files.newInputStream(path,LinkOption.NOFOLLOW_LINKS)){
            byte[] bytes=new byte[65536];int n;long read=0;while((n=in.read(bytes))!=-1){read+=n;must(read<=before.size());dig.update(bytes,0,n);}must(read==before.size());
        }
        must(HexFormat.of().formatHex(dig.digest()).equals(expected));
        var after=attrs(path);must(same(before,after));pinned.put(path,after);
    }
    private static boolean same(BasicFileAttributes a,BasicFileAttributes b){
        return b.isRegularFile()&&!b.isSymbolicLink()&&Objects.equals(a.fileKey(),b.fileKey())&&a.size()==b.size()&&a.lastModifiedTime().equals(b.lastModifiedTime());
    }
    private void exactFiles(Path dir,Set<String> names)throws IOException{
        directory(dir);var got=new HashSet<String>();
        try(var paths=Files.walk(dir)){
            for(var p:paths.toList()){
                var a=attrs(p);must(p.toRealPath().equals(p)&&!a.isSymbolicLink());
                if(a.isRegularFile())got.add(dir.relativize(p).toString());else must(a.isDirectory());
            }
        }must(got.equals(names));
    }
    private boolean pinnedUnchanged()throws IOException {
        for(var e:pinned.entrySet())if(!same(e.getValue(),attrs(e.getKey()))||!e.getKey().toRealPath().equals(e.getKey()))return false;
        return true;
    }
    private void bind()throws Exception{
        privateDirectory(ROOT);privateDirectory(REPORT);directory(WORLD_PATH);
        must(Path.of("").toRealPath().equals(ROOT)&&server.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize().equals(WORLD_PATH));
        // Marker produced only by reviewed closed-seed copy. UUID of rail captured from .cart, never recaptured by player server.
        var marker=ROOT.resolve(".tlc-native-player-seal");
        worldId=v4(value("world"));sessionId=v4(value("session"));must(!worldId.equals(sessionId));
        // The separately reviewed launcher pins the actual export proof and
        // source/run. Historical seed proof is not substituted for provenance.
        String schema=value("exportSchema"),source=value("exportSource"),run=value("exportRun"),proof=value("exportProof");
        must("5".equals(schema)&&source.matches("[a-f0-9]{40}")&&run.matches("[1-9][0-9]{0,13}")&&proof.matches("[a-f0-9]{64}"));
        if("5".equals(schema))must(source.equals(StockPlayerAccess.ROUTE_PROOF_SOURCE)
            &&run.equals(StockPlayerAccess.ROUTE_PROOF_RUN)&&proof.equals(StockPlayerAccess.ROUTE_PROOF_SHA));
        String text=new String(readBounded(marker,320),StandardCharsets.US_ASCII);String[] line=text.split(" ",-1);
        must(line.length==8&&line[0].equals("TLC_NATIVE_PLAYER_2")&&line[1].equals(worldId.toString())&&line[2].equals(PlayerPins.PROFILE)
            &&line[3].equals(schema)&&line[4].equals(source)&&line[5].equals(run)&&line[6].equals(proof)&&line[7].endsWith("\n"));
        railId=v4(line[7].strip());must(text.equals("TLC_NATIVE_PLAYER_2 "+worldId+" "+PlayerPins.PROFILE+" "+schema+" "+source+" "+run+" "+proof+" "+railId+"\n"));
        port=Integer.parseInt(value("port"));must(port>=1024&&port<=65535);
        var names=new HashSet<String>();for(String n:value("whitelist").split(",",-1))must(n.matches("[A-Za-z0-9_]{3,16}")&&names.add(n.toLowerCase(Locale.ROOT)));
        must(names.size()>=1&&names.size()<=4);expectedWhitelist=Set.copyOf(names);
        var mods=ROOT.resolve("mods");var namesOnDisk=new HashSet<>(PlayerPins.MODS.keySet());namesOnDisk.add(HOST_JAR);
        exactFiles(mods,namesOnDisk);
        for(var e:PlayerPins.MODS.entrySet())filePin(mods.resolve(e.getKey()),e.getValue(),"SHA-512");
        must(value("hostSha256").matches("[a-f0-9]{64}"));filePin(mods.resolve(HOST_JAR),value("hostSha256"),"SHA-256");
        var pack=WORLD_PATH.resolve("datapacks");directory(pack);
        try(var paths=Files.list(pack)){must(paths.map(p->p.getFileName().toString()).toList().equals(List.of("tlc_unified_closed")));}
        var closed=pack.resolve("tlc_unified_closed");exactFiles(closed,PlayerPins.PACK.keySet());
        for(var e:PlayerPins.PACK.entrySet())filePin(closed.resolve(e.getKey()),e.getValue(),"SHA-256");
        filePin(marker,HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(text.getBytes(StandardCharsets.US_ASCII))),"SHA-256");
        must(baseScope()&&server.getPlayerList().getPlayerCount()==0&&level.players().isEmpty());
        // Independent source lock and exact new archive-bound roster only.
        // Old local owner, schemas 1/2/4 and the 32-RPM archive never activate this 64-RPM route.
        if(StockPlayerAccess.sourceLock()&&"yes".equals(value("stockRoutes"))&&"5".equals(schema)){
            try{
                Path roster=ROOT.resolve(".tlc-stock-access-roster");String expectedRoster=value("stockRosterSha256");
                must(expectedRoster.matches("[a-f0-9]{64}")
                    &&StockPlayerAccess.ROUTE_PROOF_SOURCE.equals(value("stockRouteProofSource"))
                    &&StockPlayerAccess.ROUTE_PROOF_RUN.equals(value("stockRouteProofRun")));
                byte[] raw=readBounded(roster,2048);must(HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(raw)).equals(expectedRoster));
                stockReadback=new StockReadback(level,raw,worldId,railId,proof);
                filePin(roster,expectedRoster,"SHA-256");stockRouteProof=true;
            }catch(Exception invalid){stockRouteProof=false;stockReadback=null;System.out.println("TLC_STOCK_ACCESS_ROSTER_DEGRADED");}
        }
        if(StockPlayerAccess.targetTrial()){
            must(stockRouteProof&&GroundControlAdapter.trialMode());
            trialHooks=trialHandler("com.simibubi.create.content.contraptions.sync.ContraptionInteractionPacket","tlc$guard",ServerPlayer.class)
                &&trialHandler("com.simibubi.create.content.contraptions.sync.ContraptionInteractionPacket","tlc$after",ServerPlayer.class)
                &&trialHandler("com.simibubi.create.content.contraptions.actors.trainControls.ControlsInputPacket","tlc$guard",ServerPlayer.class)
                &&trialHandler("dev.simulated_team.simulated.network.packets.SteeringWheelPacket","tlc$guard",Class.forName("foundry.veil.api.network.handler.ServerPacketContext",false,getClass().getClassLoader()));
            must(trialHooks);
        }
        bound=true;
    }
    private boolean trialHandler(String target,String suffix,Class<?> context)throws Exception{
        Class<?> c=Class.forName(target,false,getClass().getClassLoader());
        Class<?> cb=Class.forName("org.spongepowered.asm.mixin.injection.callback.CallbackInfo",false,getClass().getClassLoader());
        return Arrays.stream(c.getDeclaredMethods()).filter(m->(m.getName().startsWith("handler$")||m.getName().equals(suffix))
            &&m.getName().endsWith(suffix)&&m.getReturnType()==Void.TYPE
            &&Arrays.equals(m.getParameterTypes(),new Class<?>[]{context,cb})).count()==1;
    }
    private boolean baseScope(){
        if(server==null||level==null||!server.isSameThread())return false;
        var p=server.getProperties();var ps=server.getPlayerList();
        return p.serverPort==port&&"127.0.0.1".equals(p.serverIp)&&"127.0.0.1".equals(server.getLocalIp())
            &&server.usesAuthentication()&&server.enforceSecureProfile()&&p.onlineMode&&p.enforceSecureProfile&&p.enforceWhitelist
            &&ps.isUsingWhitelist()&&server.getMaxPlayers()==4&&ps.getOps().getUserList().length==0&&ps.getPlayerCount()<=4
            &&!p.enableRcon&&!p.enableQuery&&!p.enableStatus&&!p.enableJmxMonitoring
            &&server.getDefaultGameType()==GameType.ADVENTURE&&p.forceGameMode
            &&WORLD.equals(p.levelName)&&level.getSeed()==5462026L&&level.getChunkSource().getGenerator() instanceof FlatLevelSource
            &&level.getForcedChunks().isEmpty()&&!level.getGameRules().getBoolean(GameRules.RULE_DOMOBSPAWNING)
            &&!level.getGameRules().getBoolean(GameRules.RULE_DOFIRETICK)
            &&mod("minecraft","1.21.1")&&mod("neoforge","21.1.268")&&mod("create","6.0.10")&&mod("sable","2.0.6")
            &&mod("aeronautics_bundled","1.3.3")&&mod("create_submarine","3.4.8")&&mod("create_high_seas","0.1.2")
            &&mod("immersive_aircraft","1.7.0+1.21.1")&&mod("ad_astra","1.16.26")&&mod("resourcefullib","3.0.12")
            &&mod("resourcefulconfig","3.0.11")&&mod("common_storage_lib","0.0.10")
            &&!ModList.get().isLoaded("tlc_unified_core_proof")&&!ModList.get().isLoaded("tlc_atlas")&&!ModList.get().isLoaded("tlc_expedition")&&!ModList.get().isLoaded("sodium")
            &&server.getPackRepository().getSelectedIds().stream().filter(n->n.startsWith("file/")).toList().equals(List.of("file/tlc_unified_closed"));
    }
    private Set<String> actualWhitelist(){
        var out=new HashSet<String>();for(String n:server.getPlayerList().getWhiteListNames())out.add(n.toLowerCase(Locale.ROOT));return out;
    }
    private boolean identityAllowed(ServerPlayer player){
        var ps=server.getPlayerList();
        return !(player instanceof FakePlayer)&&player.connection!=null&&player.level()==level
            &&ps.getPlayer(player.getUUID())==player&&ps.isWhiteListed(player.getGameProfile())
            &&expectedWhitelist.contains(player.getGameProfile().getName().toLowerCase(Locale.ROOT))&&player.gameMode.getGameModeForPlayer()==GameType.ADVENTURE;
    }
    private boolean allowed(ServerPlayer player){return identityAllowed(player)&&player.connection.isAcceptingMessages();}
    private boolean inStation(ServerPlayer player){
        return TransitSafety.inside(HUB,player.getBoundingBox())||TransitSafety.inside(CREATE,player.getBoundingBox())||TransitSafety.inside(RAIL,player.getBoundingBox())
            ||(stockAccess!=null&&stockAccess.insideRoom(player))||(groundControl!=null&&groundControl.withinAuthorizedGround(player));
    }
    private boolean playersAllowed(){return server.getPlayerList().getPlayers().stream().allMatch(this::identityAllowed);}
    private void add(AABB b){
        for(int x=((int)Math.floor(b.minX)-1)>>4;x<=((int)Math.floor(b.maxX)+1)>>4;x++)
            for(int z=((int)Math.floor(b.minZ)-1)>>4;z<=((int)Math.floor(b.maxZ)+1)>>4;z++)held.add(new ChunkPos(x,z));
    }
    private boolean loaded(AABB box){
        for(int x=((int)Math.floor(box.minX)-1)>>4;x<=((int)Math.floor(box.maxX)+1)>>4;x++)
            for(int z=((int)Math.floor(box.minZ)-1)>>4;z<=((int)Math.floor(box.maxZ)+1)>>4;z++)
                if(level.getChunkSource().getChunkNow(x,z)==null||!level.getChunkSource().isPositionTicking(ChunkPos.asLong(x,z)))return false;
        return true;
    }
    private boolean hub(){
        var h=server.getCommandStorage().get(ResourceLocation.parse("tlc_unified:state"));
        if(!h.getAllKeys().equals(Set.of("revision","hub_attempted","hub_built"))||h.getInt("revision")!=1||!h.getBoolean("hub_attempted")||!h.getBoolean("hub_built"))return false;
        var labels=new HashMap<BlockPos,Integer>();for(int n=0;n<LABELS.size();n++)labels.put(new BlockPos(-20+10*(n%5),70,-20+10*(n/5)),n);
        for(int x=-30;x<=30;x++)for(int z=-30;z<=30;z++){
            var p=new BlockPos(x,70,z);if(!level.getBlockState(p).is(labels.containsKey(p)?Blocks.GRAY_CONCRETE:Blocks.SMOOTH_STONE))return false;
            var head=p.above();var index=labels.get(p.south());
            if(index!=null){
                if(!(level.getBlockEntity(head) instanceof SignBlockEntity sign))return false;
                var lines=List.of(LABELS.get(index),"Banc en attente","Preuve requise","");
                for(int i=0;i<4;i++)if(!lines.get(i).equals(sign.getFrontText().getMessage(i,false).getString()))return false;
            }else if(Math.abs(x)==30||Math.abs(z)==30){if(!level.getBlockState(head).is(Blocks.OAK_FENCE))return false;}
            else if(!level.getBlockState(head).isAir())return false;
            if(!level.getBlockState(head.above()).isAir())return false;
        }
        return true;
    }
    private void started(ServerStartedEvent e){
        if(!(e.getServer() instanceof DedicatedServer s))return;
        server=s;level=s.overworld();
        try{
            bind();TrainInteractionGate.bind(this);started=level.getGameTime();
            add(HUB);add(CREATE);add(RAIL);
            stockAccess=new StockPlayerAccess(level,this);
            groundControl=new GroundControlAdapter(level,new GroundControlAdapter.Scope(){
                public boolean live(){return UnifiedPlayerHost.this.admitted(level)&&stockAccessApproved();}
                public boolean admitted(ServerPlayer p){return allowed(p);}
                public boolean initialStockReady(){return stockFixtureReady(StockTransitWitness.Station.GROUND);}
                public UUID groundId(){return stockReadback==null?null:stockReadback.groundId();}
                public void trialFault(){UnifiedPlayerHost.this.refuse();}
                public boolean transformedHooks(){return trialHooks;}
                public boolean exclusivelyInGround(ServerPlayer p){
                    AABB body=GroundControlAdapter.projectedBody(p);
                    if(body==null||!StockPlayerAccess.contains(StockTransitWitness.Station.GROUND,body))return false;
                    for(var q:server.getPlayerList().getPlayers())if(q!=p){
                        AABB foreign=GroundControlAdapter.projectedBody(q);
                        if(foreign==null||StockPlayerAccess.overlaps(StockTransitWitness.Station.GROUND,foreign))return false;
                    }
                    return true;
                }
            });
            groundControl.bind();
            if(stockAccess.enabled())for(var box:StockPlayerAccess.fixedTicketRects()){
                for(int x=box.get(0)>>4;x<=box.get(1)>>4;x++)for(int z=box.get(2)>>4;z<=box.get(3)>>4;z++)held.add(new ChunkPos(x,z));
            }
            for(var c:held)level.getChunkSource().addRegionTicket(T,c,2,c,false);
            stations=new UnifiedPlayerStations(level,this);
            System.out.println("TLC_NATIVE_PLAYER_WAITING");
        }catch(Exception invalid){refuse();}
    }
    private void tick(ServerTickEvent.Post e){
        if(!bound||closed||e.getServer()!=server)return;
        try{
            must(baseScope()&&pinnedUnchanged()&&playersAllowed());
            TrainInteractionGate.sweep(this);
            if(!ready){
                must(level.getGameTime()-started<=1200&&server.getPlayerList().getPlayerCount()==0);
                if(StockPlayerAccess.targetTrial()&&!trialFixtureObserved&&loaded(HUB)&&trialCandidatesReady()){
                    trialFixtureObserved=true;
                    System.out.println("TLC_GROUND_TRAIN_TRIAL_FIXTURES_WAITING stations=2 landings=6 mixins=3 players=0 ready=0");
                }
                if(!actualWhitelist().equals(expectedWhitelist)||!loaded(HUB)||!loaded(CREATE)){stable=0;return;}
                boolean fixtures=hub()&&stations.fixture(UnifiedPlayerStations.Station.CREATE,true);
                for(var point:List.of(TransitSafety.Point.HUB,TransitSafety.Point.CREATE_PAD,TransitSafety.Point.CREATE_ENTRY,TransitSafety.Point.CREATE_RETURN))
                    fixtures&=TransitSafety.safe(level,point,null,TransitSafety.standingWitness(point));
                if(StockPlayerAccess.targetTrial())fixtures&=trialFixtureObserved&&trialCandidatesReady();
                stable=fixtures?stable+1:0;if(stable<3)return;
                // Fresh or persisted owner world only. Native spawn configured after checking exact hub; never force-teleport returning players.
                level.setDefaultSpawnPos(TransitSafety.Point.HUB.block,0f);
                level.getGameRules().getRule(GameRules.RULE_SPAWN_RADIUS).set(0,server);
                journal=SessionJournal.open(REPORT,sessionId,worldId,PlayerPins.PROFILE);ready=true;
                boolean railReady=stations.fixture(UnifiedPlayerStations.Station.RAIL,true)
                    &&TransitSafety.safe(level,TransitSafety.Point.RAIL_PAD,null,TransitSafety.standingWitness(TransitSafety.Point.RAIL_PAD))
                    &&TransitSafety.safe(level,TransitSafety.Point.RAIL_ENTRY,null,TransitSafety.standingWitness(TransitSafety.Point.RAIL_ENTRY))
                    &&TransitSafety.safe(level,TransitSafety.Point.RAIL_RETURN,null,TransitSafety.standingWitness(TransitSafety.Point.RAIL_RETURN));
                System.out.println(railReady?"TLC_NATIVE_PLAYER_READY stations=2":"TLC_NATIVE_PLAYER_READY stations=1 rail_degraded=1");
            }else{
                must(actualWhitelist().equals(expectedWhitelist));
                stations.afterTick();
                if(groundControl!=null)groundControl.tick();
                for(var p:List.copyOf(server.getPlayerList().getPlayers()))recover(p);
            }
        }catch(Exception invalid){refuse();}
    }
    private boolean trialCandidatesReady(){
        if(!stockRouteProof||!trialHooks||stockReadback==null||!stockReadback.ready(StockTransitWitness.Station.GROUND)
            ||!stockReadback.ready(StockTransitWitness.Station.TRAIN))return false;
        for(var station:List.of(StockTransitWitness.Station.GROUND,StockTransitWitness.Station.TRAIN))
            for(var point:List.of(station.pad,station.entry,station.exit))
                if(StockTransitWitness.check(level,point,null,StockTransitWitness.standing(point))!=StockTransitWitness.Check.OK)return false;
        return true;
    }
    private void login(PlayerEvent.PlayerLoggedInEvent e){
        if(!bound||closed||!(e.getEntity() instanceof ServerPlayer p))return;
        if(!ready||!allowed(p)||!(EmergencyEscape.insideEnvelope(p)||(stockAccess!=null&&stockAccess.acceptsLoginPosition(p)))){if(p.connection!=null)p.connection.disconnect(Component.literal("Laboratoire non disponible."));return;}
        p.sendSystemMessage(Component.literal("Deux bancs de test : Create et wagon. Mains vides, centre de la dalle grise : clic droit vers le banc. Au banc, clic droit sur sa dalle de retour. Accroupi + clic droit au hub : réinitialisation. Le wagon peut être indisponible si son contrôle échoue. Hors plateforme, mains vides et accroupissez-vous pour le retour de secours (hors rapport). Les autres bancs sont annoncés séparément selon leurs preuves."));
        if(stockAccess!=null)stockAccess.showStatus(p);
    }
    private void recover(ServerPlayer p){
        // Position is independent of authentication: an ordinary fall cannot halt the host.
        if(!allowed(p)||inStation(p))return;
        if(stockAccess!=null&&stockAccess.insideWalkRecovery(p)){
            try{if(stockAccess.emergencyReturn(p))return;}catch(RuntimeException invalid){p.connection.disconnect(Component.literal("Retour de secours interrompu."));return;}
            if(level.getGameTime()%40==0)p.displayClientMessage(Component.literal("Hors banc : retour volontaire accroupi, mains vides, sur sol solide libre."),true);
            return;
        }
        if(!EmergencyEscape.insideEnvelope(p)){
            p.connection.disconnect(Component.literal("Hors zone de secours ; le laboratoire reste ouvert."));
            return;
        }
        if(!p.isShiftKeyDown()){
            if(level.getGameTime()%40==0)p.displayClientMessage(Component.literal("Hors plateforme : mains vides, accroupissez-vous pour revenir."),true);
            return;
        }
        try{
            var result=EmergencyEscape.request(level,p,hubReady());
            if(result==EmergencyEscape.Result.TRANSFERRED){
                boolean unavailable=journal==null||journal.isClosed()||stations.faulted();
                // Fixed non-sensitive status, not a journal station PASS. No UUID or coordinates.
                System.out.println(unavailable?"TLC_NATIVE_PLAYER_ESCAPE_UNRECORDED reason=journal_unavailable":"TLC_NATIVE_PLAYER_ESCAPE_UNRECORDED reason=outside_schema");
                p.displayClientMessage(Component.literal(unavailable?"Retour de secours non journalisé : rapport indisponible.":"Retour de secours non journalisé : hors protocole de test."),true);
            }else if(result==EmergencyEscape.Result.BLOCKED&&level.getGameTime()%40==0)p.displayClientMessage(Component.literal("Retour de secours indisponible, réessayez."),true);
        }catch(RuntimeException invalid){
            // A recovery-specific exception may not stop unrelated stations or players.
            if(p.connection!=null)p.connection.disconnect(Component.literal("Retour de secours interrompu."));
        }
    }
    private void emergencyFall(LivingDamageEvent.Pre event){
        // Safety net exclusively in the off-platform recovery envelope; not physical fall-test evidence.
        if(event.getEntity() instanceof ServerPlayer p&&admitted(level)&&allowed(p)&&!inStation(p)
            &&(EmergencyEscape.insideEnvelope(p)||(stockAccess!=null&&stockAccess.insideWalkRecovery(p)))
            &&event.getSource().is(DamageTypes.FALL))event.setNewDamage(0);
    }
    private boolean actor(Entity entity){return admitted(level)&&entity instanceof ServerPlayer p&&allowed(p)&&inStation(p);}
    private void click(PlayerInteractEvent.RightClickBlock event){
        if(!bound||closed||event.getLevel()!=level)return;
        if(!actor(event.getEntity())){event.setCanceled(true);return;}
        stations.onRightClick(event);
        if(!event.isCanceled()&&stockAccess!=null&&stockAccess.click(event))return;
        if(groundControl!=null&&groundControl.click(event))return;
        if(!event.isCanceled()){
            var pos=event.getPos();var p=event.getEntity();
            boolean lever=pos.equals(CREATE_LEVER)&&TransitSafety.inside(CREATE,p.getBoundingBox())&&stationReady(UnifiedPlayerStations.Station.CREATE)
                ||pos.equals(RAIL_LEVER)&&TransitSafety.inside(RAIL,p.getBoundingBox())&&stationReady(UnifiedPlayerStations.Station.RAIL);
            if(!lever||!p.getMainHandItem().isEmpty()||!p.getOffhandItem().isEmpty())event.setCanceled(true);
        }
    }
    private boolean cartInteraction(Entity player,Entity target){return actor(player)&&stationReady(UnifiedPlayerStations.Station.RAIL)&&target.level()==level&&target.getUUID().equals(railId)&&TransitSafety.inside(RAIL,player.getBoundingBox());}
    private void entity(PlayerInteractEvent.EntityInteract event){if(bound&&!closed&&!cartInteraction(event.getEntity(),event.getTarget()))event.setCanceled(true);}
    private void entitySpecific(PlayerInteractEvent.EntityInteractSpecific event){if(bound&&!closed&&!cartInteraction(event.getEntity(),event.getTarget()))event.setCanceled(true);}
    private void useItem(PlayerInteractEvent.RightClickItem event){if(bound&&!closed)event.setCanceled(true);}
    private void attack(AttackEntityEvent event){if(bound&&!closed)event.setCanceled(true);}
    private void breakBlock(BlockEvent.BreakEvent event){if(bound&&!closed)event.setCanceled(true);}
    private void place(BlockEvent.EntityPlaceEvent event){if(bound&&!closed&&event.getEntity() instanceof ServerPlayer)event.setCanceled(true);}
    private void refuse(){
        if(closed)return;closed=true;ready=false;
        // Keep packet scope bound (closed/admitted=false) until actual stopping.
        // Clear only tracked native inputs; refusal still halts the owned server.
        try{TrainInteractionGate.sweep(this);}catch(RuntimeException ignored){}
        if(groundControl!=null)groundControl.invalidate();
        if(journal!=null)journal.finish(SessionJournal.EndReason.ERROR);
        // Never stop unrelated world when binding failed before explicit scope was established.
        if(bound){
            for(var p:List.copyOf(server.getPlayerList().getPlayers()))if(p.connection!=null)p.connection.disconnect(Component.literal("Laboratoire fermé : contrôle non vérifié."));
            server.halt(false);
        }
        System.out.println("TLC_NATIVE_PLAYER_REFUSED");
    }
    private void stopping(ServerStoppingEvent e){
        if(!bound||e.getServer()!=server)return;
        TrainInteractionGate.unbind(this);
        if(groundControl!=null)groundControl.close();
        if(journal!=null&&!journal.isClosed())journal.finish(closed||stations.pendingReset()||stations.faulted()?SessionJournal.EndReason.ERROR:SessionJournal.EndReason.SERVER_STOP);
        closed=true;ready=false;
        for(var c:held)level.getChunkSource().removeRegionTicket(T,c,2,c);
        held.clear();
    }
    @Override public boolean admitted(ServerLevel target){
        try{return bound&&ready&&!closed&&target==level&&baseScope()&&actualWhitelist().equals(expectedWhitelist)&&playersAllowed()&&pinnedUnchanged();}
        catch(Exception invalid){return false;}
    }
    @Override public boolean hubReady(){return admitted(level)&&hub();}
    @Override public boolean stationReady(UnifiedPlayerStations.Station station){
        return admitted(level)&&journal!=null&&!journal.isClosed()&&!stations.faulted()&&stations.fixture(station,false);
    }
    /** Exact native actor + journal + archive-bound live train, not a generic
     * Adventure permission or a parked-only witness. */
    com.simibubi.create.content.trains.entity.CarriageContraptionEntity trainPacketTarget(ServerPlayer p,int id){
        if(p==null||!admitted(level)||!allowed(p)||journal==null||journal.isClosed()||stockAccess==null||!stockAccess.enabled()
            ||stockReadback==null||!StockPlayerAccess.contains(StockTransitWitness.Station.TRAIN,p.getBoundingBox()))return null;
        return stockReadback.habitableEntity(id);
    }
    void trainPacketFault(){refuse();}
    @Override public boolean stockAccessApproved(){return stockRouteProof&&stockReadback!=null;}
    @Override public boolean stockFixtureReady(StockTransitWitness.Station station){
        return admitted(level)&&stockAccessApproved()&&journal!=null&&!journal.isClosed()&&stockReadback.ready(station);
    }
    @Override public boolean groundTrialCanEnter(ServerPlayer p){
        if(!StockPlayerAccess.targetTrial())return true;
        if(groundControl==null||!groundControl.canEnter(p))return false;
        for(var q:server.getPlayerList().getPlayers())if(q!=p){
            AABB foreign=GroundControlAdapter.projectedBody(q);
            if(foreign==null||StockPlayerAccess.overlaps(StockTransitWitness.Station.GROUND,foreign))return false;
        }
        return true;
    }
    @Override public void groundTransit(ServerPlayer p,boolean entering){
        if(groundControl==null)return;
        if(entering)groundControl.arrival(p);else groundControl.departure(p);
    }
    @Override public boolean recordStock(SessionJournal.Event event,SessionJournal.Outcome outcome){
        return journal!=null&&journal.record(event,outcome);
    }
    @Override public UUID railId(){return railId;}
    @Override public int localPort(){return port;}
    @Override public boolean record(UnifiedPlayerStations.Event event,UnifiedPlayerStations.Outcome outcome){
        return journal!=null&&journal.record(SessionJournal.Event.valueOf(event.name()),SessionJournal.Outcome.valueOf(outcome.name()));
    }
}
