package fr.tlc.playlab;

import java.nio.file.*;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.TicketType;
import net.minecraft.world.Container;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.entity.SignBlockEntity;
import net.minecraft.world.level.levelgen.FlatLevelSource;
import net.minecraft.world.level.storage.LevelResource;
import net.minecraft.world.phys.AABB;
import net.neoforged.fml.ModList;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.common.IOUtilities;
import net.neoforged.neoforge.event.server.ServerStartedEvent;
import net.neoforged.neoforge.event.server.ServerStoppingEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.entity.EntityJoinLevelEvent;
import net.minecraft.server.level.ServerPlayer;

/** Separate civilian stock-aircraft fallback lab: fresh authenticated player clone or closed smoke only. */
@Mod("tlc_air_fallback_host")
public final class CivilAirFallbackHost {
    private static final String P="tlc.playerlab.civilair.",WORLD="tlc-civilair-fallback";
    private static final long SEED=407170L;
    private static final int FLOOR=-55;
    private static final int FUEL=32;
    private static final String SEED_SHA="f6a94221ddef187fef80dd7f7a99838bd173d2a2edcad9ac2a602f599ba7da17";
    private static final String BIPLANE="immersive_aircraft:biplane",AIRSHIP="immersive_aircraft:airship";
    private static final String PROOF="control/sealed-seed.txt",INIT="control/player-init.started",READY="control/player-init.ready";
    private static final TicketType<ChunkPos> T=TicketType.create("tlc_civilair_fallback",Comparator.comparingLong(ChunkPos::toLong));
    private static final BlockPos HUB=new BlockPos(0,FLOOR+1,-16);
    private static final Map<BlockPos,List<String>> SIGNS=Map.of(
        new BlockPos(-7,FLOOR+1,-17),List.of("LAB VOL CIVIL","Biplan : piste","Dirigeable : quai","Pas de quete"),
        new BlockPos(-3,FLOOR+1,-17),List.of("MONTER : clic","Accroupi + clic","Combustible","Dans le foyer"),
        new BlockPos(3,FLOOR+1,-17),List.of("Touches du jeu","Biplan : gaz","Espace / Maj","Cap : gauche/droite"),
        new BlockPos(7,FLOOR+1,-17),List.of("DIRIGEABLE","Espace / Maj","Avancer / reculer","R : quitter au sol"));
    private enum Mode{PLAYER,SMOKE}
    private enum Phase{WAIT,SETTLE,OBSERVE,DONE,FAIL}
    private record Spec(String registry,String className,double x,double z,float yaw,int seats){}
    private static final Spec A=new Spec(BIPLANE,"immersive_aircraft.entity.BiplaneEntity",-32.5,0.5,-90,1);
    private static final Spec B=new Spec(AIRSHIP,"immersive_aircraft.entity.AirshipEntity",0.5,24.5,0,2);
    private static final AABB ZONE=new AABB(-49,FLOOR-1,-21,49,FLOOR+20,33);
    private DedicatedServer server;private ServerLevel level;private Path root;private String nonce;private Mode mode;
    private Phase phase=Phase.WAIT;private boolean scoped,released;private long start,last=Long.MIN_VALUE,waitStart;
    private final Set<ChunkPos> held=new LinkedHashSet<>();
    private final Map<BlockPos,BlockState> floor=new LinkedHashMap<>();
    private Entity plane,airship;private UUID planeId,airshipId;
    public CivilAirFallbackHost(){
        NeoForge.EVENT_BUS.addListener(this::started);NeoForge.EVENT_BUS.addListener(this::tick);NeoForge.EVENT_BUS.addListener(this::stopping);NeoForge.EVENT_BUS.addListener(this::login);NeoForge.EVENT_BUS.addListener(this::joining);
    }
    private static void must(boolean v){if(!v)throw new IllegalStateException("CIVILAIR_REFUSED");}
    private static boolean mod(String id,String version){return ModList.get().getModContainerById(id).map(m->m.getModInfo().getVersion().toString().equals(version)).orElse(false);}
    private static String exact(Path p,int limit)throws java.io.IOException{
        must(p.toRealPath().equals(p)&&Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS)&&Files.size(p)<=limit);
        try(var in=Files.newInputStream(p,LinkOption.NOFOLLOW_LINKS)){byte[] b=in.readNBytes(limit+1);must(b.length<=limit);return new String(b,StandardCharsets.US_ASCII);}
    }
    private static String digest(byte[] raw)throws Exception{return java.util.HexFormat.of().formatHex(java.security.MessageDigest.getInstance("SHA-256").digest(raw));}
    private static String fileDigest(Path path,int cap)throws Exception{
        must(path.toRealPath().equals(path)&&Files.isRegularFile(path,LinkOption.NOFOLLOW_LINKS)&&Files.size(path)<=cap);
        try(var in=Files.newInputStream(path,LinkOption.NOFOLLOW_LINKS)){byte[] b=in.readNBytes(cap+1);must(b.length<=cap);return digest(b);}
    }
    private boolean exists(String n){return Files.exists(root.resolve(n),LinkOption.NOFOLLOW_LINKS);}
    private void journal(String n,String value)throws java.io.IOException{
        Path p=root.resolve(n);Files.writeString(p,value,StandardCharsets.US_ASCII,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS);
        try(var f=FileChannel.open(p,StandardOpenOption.WRITE)){f.force(true);}
        try(var f=FileChannel.open(p.getParent(),StandardOpenOption.READ)){f.force(true);}
        try(var f=FileChannel.open(root,StandardOpenOption.READ)){f.force(true);}
    }
    private void guard(){
        must(server.isSameThread()&&server.usesAuthentication()&&level.dimension().equals(Level.OVERWORLD));
        var p=server.getProperties();var ps=server.getPlayerList();boolean player=mode==Mode.PLAYER;
        must(WORLD.equals(p.levelName)&&p.serverPort==(player?25565:0)&&(player?"0.0.0.0":"127.0.0.1").equals(p.serverIp)
            &&!p.enableRcon&&!p.enableQuery&&!p.enableStatus&&!p.enableJmxMonitoring&&p.enforceWhitelist&&ps.isUsingWhitelist()
            &&ps.getOps().getUserList().length==0&&(player?ps.getWhiteListNames().length>=1&&ps.getWhiteListNames().length<=4:ps.getWhiteListNames().length==0)
            &&p.maxPlayers==(player?4:1)&&level.getSeed()==SEED&&level.getChunkSource().getGenerator() instanceof FlatLevelSource&&level.getForcedChunks().isEmpty()
            &&p.forceGameMode&&server.getDefaultGameType()==GameType.ADVENTURE&&!Boolean.getBoolean("neoforge.gameTestServer")&&!Boolean.getBoolean("neoforge.enableGameTest")
            &&mod("minecraft","1.21.1")&&mod("neoforge","21.1.268")&&mod("immersive_aircraft","1.7.0+1.21.1")
            &&mod("tlc_air_fallback_host","0.1.0")&&!ModList.get().isLoaded("create")&&!ModList.get().isLoaded("sable")
            &&!ModList.get().isLoaded("tlc_gametest")&&!ModList.get().isLoaded("tlc_atlas")&&!ModList.get().isLoaded("tlc_expedition"));
        if(!player||phase!=Phase.DONE)must(ps.getPlayerCount()==0&&level.players().isEmpty());
    }
    private void started(ServerStartedEvent e){
        must(Boolean.getBoolean(P+"armed"));
        if(!(e.getServer() instanceof DedicatedServer ds))throw new IllegalStateException("CIVILAIR_DEDICATED_ONLY");
        server=ds;level=ds.overworld();
        try{
            mode=Mode.valueOf(System.getProperty(P+"mode",""));
            nonce=System.getProperty(P+"nonce","");root=Path.of(System.getProperty(P+"root",""));
            must(nonce.matches("[0-9a-f]{32}")&&root.isAbsolute()&&root.normalize().equals(root)&&root.toRealPath().equals(root)
                 &&root.getFileName().toString().equals(WORLD+"-"+nonce)&&Path.of(".").toRealPath().equals(root));
            Path w=root.resolve(WORLD);must(w.toRealPath().equals(w)&&server.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize().equals(w));
            guard();must(!exists(INIT)&&!exists(READY));
            String hostSha=System.getProperty(P+"hostJarSha256",""),qualificationSha=System.getProperty(P+"qualificationSha256","");
            must(SEED_SHA.equals(System.getProperty(P+"archiveSha256",""))&&hostSha.matches("[0-9a-f]{64}")
                &&hostSha.equals(fileDigest(root.resolve("mods/tlc-civilair-player-host.jar"),8<<20)));
            Path qualification=root.resolve("control/player-qualification.txt");
            if(mode==Mode.PLAYER){
                String expected="schema=1\narchive_sha256="+SEED_SHA+"\nhost_jar_sha256="+hostSha+"\nsmoke=1\nsame_path_docker=1\n";
                must(qualificationSha.matches("[0-9a-f]{64}")&&qualificationSha.equals(digest(expected.getBytes(StandardCharsets.US_ASCII)))
                    &&expected.equals(exact(qualification,512))&&qualificationSha.equals(fileDigest(qualification,512)));
            }else must(qualificationSha.equals("0".repeat(64))&&!Files.exists(qualification,LinkOption.NOFOLLOW_LINKS));
            Path control=root.resolve("control");must(control.toRealPath().equals(control)&&Files.isDirectory(control,LinkOption.NOFOLLOW_LINKS));
            String receipt=exact(root.resolve(PROOF),256);
            must(java.util.HexFormat.of().formatHex(java.security.MessageDigest.getInstance("SHA-256").digest(receipt.getBytes(StandardCharsets.US_ASCII))).equals("cf834d1d91dcf9098d8bf919989d08d8944821e37c3ff4712c857f8901f4bf15"));
            String[] p=receipt.split("\n",-1);
            // Exact native receipt, pinned separately by launcher; source nonce differs from this fresh generation.
            must(p.length==5&&p[0].equals("TLC_CIVILAIR_SEED_V1")&&p[1].matches("[0-9a-f]{32}")&&p[4].isEmpty());
            planeId=uuid(p[2]);airshipId=uuid(p[3]);must(!planeId.equals(airshipId));
            scoped=true;journal(INIT,"TLC_CIVILAIR_PLAYER_INIT_V1\n"+nonce+"\n");
            buildFloor();
            for(int x=-4;x<=3;x++)for(int z=-2;z<=2;z++)held.add(new ChunkPos(x,z));
            must(held.size()==40);for(var pos:held)level.getChunkSource().addRegionTicket(T,pos,2,pos,false);
            waitStart=level.getGameTime();System.out.println("TLC_CIVILAIR_PLAYER_ARMED mode="+mode.name()+" tickets=40 players=0");
        }catch(Exception|LinkageError failure){fail();}
    }
    private boolean admitted(ServerPlayer p){
        var ps=server.getPlayerList();
        return server.usesAuthentication()&&ps.isUsingWhitelist()&&ps.isWhiteListed(p.getGameProfile())
            &&ps.getPlayer(p.getUUID())==p&&p.getUUID().equals(p.getGameProfile().getId())&&p.level()==level
            &&p.gameMode.getGameModeForPlayer()==GameType.ADVENTURE&&!p.isCreative()&&!p.isSpectator();
    }
    private void login(PlayerEvent.PlayerLoggedInEvent e){
        if(!(e.getEntity() instanceof ServerPlayer p))return;
        if(!scoped||mode!=Mode.PLAYER||phase!=Phase.DONE||!admitted(p)){
            p.connection.disconnect(Component.literal("Laboratoire non disponible."));return;
        }
    }
    private void joining(EntityJoinLevelEvent e){
        if(!scoped||mode!=Mode.PLAYER||phase!=Phase.DONE||e.getLevel().isClientSide())return;
        Entity v=e.getEntity();ResourceLocation id=BuiltInRegistries.ENTITY_TYPE.getKey(v.getType());
        if(id!=null&&"immersive_aircraft".equals(id.getNamespace())&&!(planeId.equals(v.getUUID())&&BIPLANE.equals(id.toString())||airshipId.equals(v.getUUID())&&AIRSHIP.equals(id.toString())))e.setCanceled(true);
    }
    private static UUID uuid(String text){UUID u=UUID.fromString(text);must(u.toString().equals(text)&&!u.equals(new UUID(0,0)));return u;}
    private void release(){if(released)return;released=true;for(var p:held)level.getChunkSource().removeRegionTicket(T,p,2,p,false);held.clear();}
    private void stopping(ServerStoppingEvent e){if(e.getServer()==server&&scoped)release();}
    private void fail(){
        System.out.println("TLC_CIVILAIR_REFUSED phase="+phase.name());phase=Phase.FAIL;
        if(scoped)release();if(server!=null)server.halt(false);
    }
    private boolean liveChunks(){if(held.size()!=40)return false;for(var p:held)if(level.getChunkSource().getChunkNow(p.x,p.z)==null||!level.getChunkSource().isPositionTicking(p.toLong()))return false;return true;}
    private void rectangle(int x0,int x1,int z0,int z1,BlockState s){for(int x=x0;x<=x1;x++)for(int z=z0;z<=z1;z++)floor.put(new BlockPos(x,FLOOR,z),s);}
    private void buildFloor(){
        rectangle(-48,47,-5,5,Blocks.STONE.defaultBlockState());
        rectangle(-8,8,17,31,Blocks.STONE_BRICKS.defaultBlockState());
        rectangle(-10,10,-20,-10,Blocks.STONE_BRICKS.defaultBlockState());
        rectangle(-2,2,-9,-6,Blocks.STONE_BRICKS.defaultBlockState());
        rectangle(-2,2,6,16,Blocks.STONE_BRICKS.defaultBlockState());
        // Civilian runway center markers, no obstructing structures in runway or airship pad.
        for(int x=-44;x<=43;x+=8)floor.put(new BlockPos(x,FLOOR,0),Blocks.WHITE_CONCRETE.defaultBlockState());
        must(floor.size()==1617);
        for(BlockPos b:SIGNS.keySet())must(floor.get(b.below()).is(Blocks.STONE_BRICKS));
    }
    private void air(BlockPos p){must(level.getBlockState(p).isAir()&&level.getBlockEntity(p)==null);}
    private void clearLanes(){
        for(int x=-48;x<=47;x++)for(int z=-8;z<=8;z++)for(int y=FLOOR+1;y<=FLOOR+12;y++)air(new BlockPos(x,y,z));
        for(int x=-10;x<=10;x++)for(int z=15;z<=32;z++)for(int y=FLOOR+1;y<=FLOOR+12;y++)air(new BlockPos(x,y,z));
    }
    private static BlockState signState(){return Blocks.OAK_SIGN.defaultBlockState().setValue(BlockStateProperties.ROTATION_16,0).setValue(BlockStateProperties.WATERLOGGED,false);}
    private void checkStatic(){
        for(var e:floor.entrySet())must(level.getBlockState(e.getKey()).equals(e.getValue()));
        for(var e:SIGNS.entrySet()){
            must(level.getBlockState(e.getKey()).equals(signState())&&level.getBlockEntity(e.getKey()) instanceof SignBlockEntity);
            var b=(SignBlockEntity)level.getBlockEntity(e.getKey());must(b.isWaxed());
            for(int i=0;i<4;i++)must(b.getFrontText().getMessage(i,false).getString().equals(e.getValue().get(i))
                &&b.getBackText().getMessage(i,false).getString().equals(e.getValue().get(i)));
        }
        air(HUB);air(HUB.above());must(level.getSharedSpawnPos().equals(HUB)
             &&level.getGameRules().getInt(GameRules.RULE_SPAWN_RADIUS)==0&&!level.getGameRules().getBoolean(GameRules.RULE_DOMOBSPAWNING));
        // No reset button, elevated bridge, or fake gameplay path.
    }
    private static Object invoke(Object o,String n,Class<?>[] p,Object...args)throws ReflectiveOperationException{return o.getClass().getMethod(n,p).invoke(o,args);}
    private static Object call(Object o,String n)throws ReflectiveOperationException{return invoke(o,n,new Class<?>[0]);}
    private void exactEntity(Entity e,Spec spec)throws ReflectiveOperationException{
        must(e!=null&&e.getClass().getName().equals(spec.className)&&BuiltInRegistries.ENTITY_TYPE.getKey(e.getType()).toString().equals(spec.registry)
             &&e.level()==level&&!e.isRemoved()&&e.getPassengers().isEmpty()&&e.getVehicle()==null&&e instanceof Container
             &&((Number)call(e,"getPassengerSpace")).intValue()==spec.seats);
    }
    private int boiler(Entity e)throws ReflectiveOperationException{
        call(e,"getInventory");Object desc=call(e,"getInventoryDescription");
        must(desc.getClass().getName().equals("immersive_aircraft.entity.inventory.VehicleInventoryDescription"));
        Object ls=invoke(desc,"getSlots",new Class<?>[]{String.class},"boiler");must(ls instanceof List<?> list&&list.size()==1);
        Object slot=((List<?>)ls).get(0);must(slot.getClass().getName().equals("immersive_aircraft.entity.inventory.slots.FuelSlotDescription")
            &&"boiler".equals(call(slot,"type")));
        int index=((Number)call(slot,"index")).intValue();must(index>=0&&index<((Container)e).getContainerSize());return index;
    }
    private void checkFuel(Entity e)throws ReflectiveOperationException{
        Container inv=(Container)e;int i=boiler(e);
        for(int k=0;k<inv.getContainerSize();k++){
            ItemStack item=inv.getItem(k);
            if(k==i)must(item.is(Items.COAL)&&item.getCount()==FUEL);else must(item.isEmpty());
        }
    }
    private void checkActors(boolean stable)throws ReflectiveOperationException{
        exactEntity(plane,A);exactEntity(airship,B);
        must(planeId.equals(plane.getUUID())&&airshipId.equals(airship.getUUID())&&!planeId.equals(airshipId));
        List<Entity> es=level.getEntities((Entity)null,ZONE);must(es.size()==2&&es.contains(plane)&&es.contains(airship));
        checkFuel(plane);checkFuel(airship);
        checkPose(plane,A,stable);checkPose(airship,B,stable);
    }
    private void checkPose(Entity e,Spec s,boolean stable){
        must(Double.isFinite(e.getX())&&Double.isFinite(e.getY())&&Double.isFinite(e.getZ())
             &&Math.abs(e.getX()-s.x)<=1&&Math.abs(e.getZ()-s.z)<=1&&e.getY()>=FLOOR+0.9&&e.getY()<=FLOOR+2.5
             &&e.getBoundingBox().minY>=FLOOR+0.9&&e.getBoundingBox().maxY<=FLOOR+8);
        if(stable)must(e.onGround()&&e.getDeltaMovement().length()<=0.03);
    }
    private void save()throws Exception{
        must(server.saveEverything(true,true,true));IOUtilities.waitUntilIOWorkerComplete();
    }
    private void tick(ServerTickEvent.Post e){
        if(!scoped||server!=e.getServer()||phase==Phase.FAIL)return;
        try{
            if(phase==Phase.DONE){
                guard();must(level.getWorldBorder().getSize()==384&&level.getWorldBorder().getCenterX()==0&&level.getWorldBorder().getCenterZ()==0);
                // No creative/OP or non-civilian inventory access. Only the previously stocked coal is allowed.
                for(ServerPlayer p:server.getPlayerList().getPlayers()){
                    if(!admitted(p)
                        ||Math.abs(p.getX())>192||Math.abs(p.getZ())>192){
                        p.connection.disconnect(Component.literal("Limite du laboratoire civil."));continue;
                    }
                    var inv=p.getInventory();
                    for(int n=0;n<inv.getContainerSize();n++){
                        ItemStack item=inv.getItem(n);
                        if(!item.isEmpty()&&!item.is(Items.COAL)){
                            p.connection.disconnect(Component.literal("Inventaire non autorise dans ce laboratoire."));break;
                        }
                    }
                }
                return;
            }
            guard();long now=level.getGameTime();must(last==Long.MIN_VALUE?(now>=waitStart&&now<=waitStart+1):now==last+1);last=now;
            if(phase==Phase.WAIT){
                if(!liveChunks()){must(now-waitStart<=200);return;}
                plane=level.getEntity(planeId);airship=level.getEntity(airshipId);
                if(plane==null||airship==null){must(now-waitStart<=200);return;}
                checkStatic();clearLanes();checkActors(false);
                level.getWorldBorder().setCenter(0,0);level.getWorldBorder().setSize(384);
                start=now;phase=Phase.SETTLE;return;
            }
            must(liveChunks());checkActors(false);
            if(phase==Phase.SETTLE&&now-start==40){checkActors(true);phase=Phase.OBSERVE;start=now;return;}
            if(phase==Phase.OBSERVE){
                checkActors(true);checkStatic();
                if(now-start==20){
                    clearLanes();save();
                    journal(READY,"TLC_CIVILAIR_PLAYER_READY_V1\n"+nonce+"\n");
                    if(mode==Mode.SMOKE)journal("control/closed-smoke.ready","TLC_CIVILAIR_CLOSED_SMOKE_V1\n"+nonce+"\n");
                    System.out.println("TLC_CIVILAIR_PLAYER_READY mode="+mode.name()+" same_uuid=2 idle_samples=21 actors=0 fuel=64 gameplay=0");
                    phase=Phase.DONE;release();if(mode==Mode.SMOKE)server.halt(false);
                }
            }
        }catch(Exception|LinkageError failure){fail();}
    }
}
