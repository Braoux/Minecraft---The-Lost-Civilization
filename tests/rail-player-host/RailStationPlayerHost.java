package fr.tlc.playlab;

import java.nio.file.*;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.level.TicketType;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.vehicle.Minecart;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LeverBlock;
import net.minecraft.world.level.block.PoweredRailBlock;
import net.minecraft.world.level.block.RailBlock;
import net.minecraft.world.level.block.entity.SignBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.AttachFace;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.RailShape;
import net.minecraft.world.level.levelgen.FlatLevelSource;
import net.minecraft.world.level.storage.LevelResource;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.fml.ModList;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.common.IOUtilities;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.server.ServerStartedEvent;
import net.neoforged.neoforge.event.server.ServerStoppingEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;
import net.neoforged.neoforge.event.tick.EntityTickEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;

/** Optional dedicated player lab; must never be loaded into a campaign/profile by default. */
@Mod("tlc_rail_player_host")
public final class RailStationPlayerHost {
    private static final String P="tlc.playerlab.rail290.",WORLD="tlc-rail-station-290",TAG="tlc_rail_lab_cart";
    private static final long SEED=2902026L;
    private static final ResourceLocation STORAGE=ResourceLocation.parse("tlc_rail_lab:state");
    private static final TicketType<ChunkPos> T=TicketType.create("tlc_rail_player_host",Comparator.comparingLong(ChunkPos::toLong));
    private static final BlockPos LEVER=new BlockPos(200,72,0),START=new BlockPos(201,71,0),OUTSIDE=new BlockPos(198,70,-5);
    private static final BlockPos RECOVERY_BLOCK=new BlockPos(197,70,0),RESET_SIGN=new BlockPos(203,71,2),HUB_SIGN=new BlockPos(0,71,-2),HUB_SPAWN=new BlockPos(0,71,0);
    private static final Vec3 BERTH=new Vec3(201.5,71.0625,0.5),RESET_ARRIVAL=new Vec3(204.5,71,2.5),HUB_ARRIVAL=new Vec3(.5,71,.5);
    private static final AABB HALO=new AABB(198,69,-5,227,75,6),LANE=new AABB(200,70.8,-.1,225,73,1.1),
        HUB_ARRIVAL_ZONE=new AABB(0,71,0,1,73,1),RECOVERY_PAD=new AABB(198,69,0,199,71,1),RESET_PAD=new AABB(204,71,2,205,73,3),HUB_PAD=new AABB(0,71,-1,1,73,0),HUB_BODY=new AABB(-4,69,-4,5,74,5);
    private static final double MAX_IDLE_SPEED_SQUARED=.0001;
    private static final List<String> HUB_TEXT=List.of("LAB RAIL VANILLA","Clic droit ici","Tester le wagon","Retour: accroupi");
    private static final Map<BlockPos,List<String>> SIGNS=Map.of(
        new BlockPos(201,71,-2),List.of("Rail Vanilla","Cart au quai","Levier: départ","Pas de train Create"),
        new BlockPos(219,71,-2),List.of("Arrêt automatique","Descendre du cart","Retour à pied","Allée latérale"),
        new BlockPos(203,71,2),List.of("Reset ici","Descendre d'abord","Retour au hub","Suivre le panneau"));
    private final Set<ChunkPos> held=new HashSet<>();
    private DedicatedServer server; private ServerLevel level; private Path root;
    private UUID cartId,resetter; private String nonce;
    private final boolean smoke=Boolean.getBoolean(P+"smoke");
    private boolean scoped,ready,heldReleased,failed,smokeComplete;
    private int smokeSamples;
    private int startupTicks,stable,lastTick=-1,lastPosts,cartPosts;
    private long lastPostTime=-1,lastSampleTime=-1;
    private ResetWindow resetWindow;
    private static void must(boolean c){if(!c)throw new IllegalStateException("guard refused");}
    public RailStationPlayerHost(){
        if(Boolean.getBoolean(P+"armed")){
            NeoForge.EVENT_BUS.addListener(this::started);NeoForge.EVENT_BUS.addListener(this::stopping);
            NeoForge.EVENT_BUS.addListener(this::tick);NeoForge.EVENT_BUS.addListener(this::cartTicked);
            NeoForge.EVENT_BUS.addListener(this::click);NeoForge.EVENT_BUS.addListener(this::login);
        }
    }
    private static boolean mod(String id,String expected){
        return ModList.get().getModContainerById(id).map(m->expected.equals(m.getModInfo().getVersion().toString())).orElse(false);
    }
    private void guard(){
        must(server.isSameThread()&&server.usesAuthentication());
        var props=server.getProperties(); var players=server.getPlayerList();
        String expectedIp=smoke?"127.0.0.1":"0.0.0.0";
        must(WORLD.equals(props.levelName)&&props.serverPort==(smoke?0:25565)&&expectedIp.equals(props.serverIp)&&expectedIp.equals(server.getLocalIp())&&!props.enableRcon&&!props.enableQuery&&props.enforceWhitelist
            &&players.isUsingWhitelist()&&players.getOps().getUserList().length==0
            &&props.maxPlayers==(smoke?1:4)&&level.getSeed()==SEED
            &&(smoke?!props.enableStatus&&!props.enableJmxMonitoring&&players.getWhiteListNames().length==0&&players.getPlayerCount()==0&&level.players().isEmpty()
                    :players.getWhiteListNames().length>=1&&players.getWhiteListNames().length<=4)
            &&"minecraft:overworld".equals(level.dimension().location().toString())
            &&level.getChunkSource().getGenerator() instanceof FlatLevelSource&&level.getForcedChunks().isEmpty()
            &&mod("minecraft","1.21.1")&&mod("neoforge","21.1.268")&&mod("create","6.0.10")
            &&mod("sable","2.0.6")&&mod("aeronautics_bundled","1.3.3")
            &&!ModList.get().isLoaded("tlc_rail_station_native_proof")&&!ModList.get().isLoaded("tlc_atlas")
            &&!ModList.get().isLoaded("tlc_expedition")
            &&server.getPackRepository().getSelectedIds().contains("file/tlc_rail_lab"));
    }
    private static String exactText(Path p,int limit)throws Exception{
        must(p.toRealPath().equals(p)&&Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS)&&Files.size(p)<=limit);
        try(var in=Files.newInputStream(p,LinkOption.NOFOLLOW_LINKS)){byte[] b=in.readNBytes(limit+1);must(b.length<=limit);return new String(b,StandardCharsets.US_ASCII);}
    }
    private static String sha(Path p)throws Exception{
        must(p.toRealPath().equals(p)&&Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS)&&Files.size(p)<1_000_000);
        try(var in=Files.newInputStream(p,LinkOption.NOFOLLOW_LINKS)){return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(in.readNBytes(1_000_000)));}
    }
    private void pins()throws Exception{
        Path dp=root.resolve(WORLD+"/datapacks/tlc_rail_lab");
        try(var list=Files.list(dp.getParent())){must(list.toList().equals(List.of(dp)));}
        Path install=dp.resolve("data/tlc_rail_lab/function/install.mcfunction"),meta=dp.resolve("pack.mcmeta");
        must(sha(install).equals("2f4b889b9e72c65ba7ed071fcfeea6cfd1655944133c209f7785083823c79a86")
            &&sha(meta).equals("8b11b6b59e1761f962b52f58bb3fb39533f8c5c970279c9592b4488d255d8abf"));
        try(var walk=Files.walk(dp)){must(walk.allMatch(p->!Files.isSymbolicLink(p)&&(Files.isDirectory(p)||p.equals(install)||p.equals(meta))));}
    }
    private void syncDir()throws Exception{try(var channel=FileChannel.open(root,StandardOpenOption.READ,LinkOption.NOFOLLOW_LINKS)){channel.force(true);}}
    private void journal(String file,String text)throws Exception{
        Path p=root.resolve(file);Files.writeString(p,text,StandardCharsets.US_ASCII,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS);
        try(var channel=FileChannel.open(p,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS)){channel.force(true);}syncDir();
    }
    private boolean exists(String file){return Files.exists(root.resolve(file),LinkOption.NOFOLLOW_LINKS);}
    private void clear(String file)throws Exception{Files.delete(root.resolve(file));syncDir();}
    private void save()throws Exception{must(server.saveEverything(true,true,true));IOUtilities.waitUntilIOWorkerComplete();}
    private void started(ServerStartedEvent e){
        if(!(e.getServer() instanceof DedicatedServer s))return;
        server=s;level=s.overworld();
        try{
            guard();must(server.getPlayerList().getPlayerCount()==0);
            nonce=System.getProperty(P+"nonce","");
            root=Path.of(System.getProperty(P+"root",""));
            must(nonce.matches("[0-9a-f]{32}")&&root.isAbsolute()&&root.normalize().equals(root)&&root.toRealPath().equals(root)
                &&root.getFileName().toString().equals(WORLD+"-"+nonce));
            Path world=root.resolve(WORLD);
            must(world.toRealPath().equals(world)&&server.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize().equals(world));
            // Distinct fresh staging authority; a closed CI world can never become a player world.
            String seal=smoke?".rail-player-host-smoke-seal":".rail-player-host-seal";
            String expectedSeal=smoke?"TLC_RAIL_PLAYER_HOST_SMOKE_V1":"TLC_RAIL_PLAYER_HOST_V1";
            must(!exists(smoke?".rail-player-host-seal":".rail-player-host-smoke-seal")&&!exists(".smoke-complete"));
            if(smoke)must(!exists(".hub-ready")&&!exists(".safety-ready"));
            var proof=exactText(root.resolve(seal),160).split("\\n",-1);
            must(proof.length==4&&proof[0].equals(expectedSeal)&&proof[1].equals(nonce)&&proof[3].isEmpty());
            cartId=UUID.fromString(proof[2]);must(cartId.toString().equals(proof[2])&&!cartId.equals(new UUID(0,0)));
            must(exactText(root.resolve(".tlc-rail-station-290-proof"),96).equals("TLC_RAIL_STATION_290_V1\n"+nonce+"\n")
                &&exactText(root.resolve(".attempt-consumed"),64).equals("ONE EXACT RAIL INSTALL ATTEMPT\n")
                &&!exists(".reset-pending")&&!exists(".hub-pending")&&!exists(".safety-pending")&&!exists(".host-disabled"));
            pins();
            // The six exact rail centers plus four hub centers; no persistent force-load.
            for(int x=(197>>4);x<=(227>>4);x++)for(int z=(-6>>4);z<=(6>>4);z++)held.add(new ChunkPos(x,z));
            for(int x=-1;x<=0;x++)for(int z=-1;z<=0;z++)held.add(new ChunkPos(x,z));
            must(held.size()==10);scoped=true;
            for(var c:held)level.getChunkSource().addRegionTicket(T,c,2,c,false);
        }catch(Exception f){disable();}
    }
    private void stopping(ServerStoppingEvent e){if(e.getServer()==server&&scoped)release();}
    private void release(){if(heldReleased)return;heldReleased=true;for(var c:held)level.getChunkSource().removeRegionTicket(T,c,2,c,false);held.clear();}
    private void disable(){
        failed=true;ready=false;
        if(scoped&&root!=null)try{if(!exists(".host-disabled"))journal(".host-disabled","RESTORE REQUIRED\n");}catch(Exception ignored){}
        System.out.println("TLC_RAIL_PLAYER_HOST_UNAVAILABLE");
        if(scoped&&server!=null)server.halt(false);
    }
    private boolean liveChunks(){for(var c:held)if(level.getChunkSource().getChunkNow(c.x,c.z)==null||!level.getChunkSource().isPositionTicking(c.toLong()))return false;return true;}
    private static boolean inside(AABB zone,AABB body){return body.minX>=zone.minX&&body.minY>=zone.minY&&body.minZ>=zone.minZ&&body.maxX<=zone.maxX&&body.maxY<=zone.maxY&&body.maxZ<=zone.maxZ;}
    private List<Entity> intersecting(){return level.getEntities((Entity)null,HALO);}
    private List<Entity> tagged(){var out=new ArrayList<Entity>();for(var world:server.getAllLevels())for(var e:world.getAllEntities())if(e.getTags().contains(TAG))out.add(e);return out;}
    private CompoundTag storage(){return server.getCommandStorage().get(STORAGE);}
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
    private void layout(boolean on){
        must(storage().getAllKeys().equals(Set.of("attempted","attempt_complete"))&&storage().getBoolean("attempted")&&storage().getBoolean("attempt_complete"));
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
        must(e instanceof Minecart&&e.getType()==EntityType.MINECART&&e.isAlive()
            &&e.getTags().equals(Set.of(TAG))&&e.getCustomName()!=null&&"Cart du laboratoire".equals(e.getCustomName().getString()));
        List<Entity> tagged=tagged();must(tagged.size()==1&&tagged.get(0)==e);
        must(inside(LANE,e.getBoundingBox())&&Math.abs(e.getZ()-BERTH.z)<0.20&&Math.abs(e.getY()-BERTH.y)<0.45);
        return (Minecart)e;
    }

    private static boolean parked(Minecart c){
        return c.position().distanceToSqr(BERTH)<=0.0225&&c.getDeltaMovement().lengthSqr()<=MAX_IDLE_SPEED_SQUARED;
    }
    private boolean startPowered(){
        var s=level.getBlockState(START);must(s.is(Blocks.POWERED_RAIL));return s.getValue(PoweredRailBlock.POWERED);
    }
    private boolean leverPowered(){return level.getBlockState(LEVER).getValue(BlockStateProperties.POWERED);}
    private void toggle(boolean target){
        guard();var before=level.getBlockState(LEVER);
        must(before.is(Blocks.LEVER)&&before.getValue(BlockStateProperties.POWERED)!=target);
        ((LeverBlock)before.getBlock()).pull(before,level,LEVER,null);
        // Native no-actor stimulus (official explosion path also supplies null), not a player click.
        must(leverPowered()==target);
    }
    private static boolean terminal(Minecart c){
        return c.getX()>=219.0&&c.getX()<=224.0&&c.getDeltaMovement().lengthSqr()<=MAX_IDLE_SPEED_SQUARED;
    }

    private static BlockState hubExpected(BlockPos p){
        int x=p.getX(),y=p.getY(),z=p.getZ();
        if(x>=-3&&x<=3&&z>=-3&&z<=3){
            if(y==70 || ((Math.abs(x)==3||Math.abs(z)==3)&&y>=71&&y<=72))return Blocks.SMOOTH_STONE.defaultBlockState();
            if(p.equals(HUB_SIGN))return Blocks.OAK_SIGN.defaultBlockState().setValue(BlockStateProperties.ROTATION_16,0).setValue(BlockStateProperties.WATERLOGGED,false);
        }
        return Blocks.AIR.defaultBlockState();
    }
    private void hub(boolean create)throws Exception{
        if(create){
            must(!exists(".hub-ready")&&!exists(".hub-pending")&&server.getPlayerList().getPlayerCount()==0&&level.getEntities((Entity)null,HUB_BODY).isEmpty());
            for(int x=-4;x<=4;x++)for(int y=69;y<=73;y++)for(int z=-4;z<=4;z++){
                var p=new BlockPos(x,y,z);must(level.hasChunkAt(p)&&level.getBlockState(p).isAir()&&level.getBlockEntity(p)==null);
            }
            journal(".hub-pending","ONE HUB ATTEMPT\n");
            for(int x=-3;x<=3;x++)for(int y=70;y<=72;y++)for(int z=-3;z<=3;z++){
                var p=new BlockPos(x,y,z);var wanted=hubExpected(p);
                if(!wanted.isAir()&&!p.equals(HUB_SIGN))must(level.setBlockAndUpdate(p,wanted));
            }
            server.getCommands().performPrefixedCommand(server.createCommandSourceStack().withLevel(level).withSuppressedOutput(),
                "setblock 0 71 -2 minecraft:oak_sign[rotation=0]{front_text:{messages:['{\"text\":\"LAB RAIL VANILLA\"}','{\"text\":\"Clic droit ici\"}','{\"text\":\"Tester le wagon\"}','{\"text\":\"Retour: accroupi\"}']}}");
            level.setDefaultSpawnPos(HUB_SPAWN,0);
        }
        for(int x=-4;x<=4;x++)for(int y=69;y<=73;y++)for(int z=-4;z<=4;z++){
            var p=new BlockPos(x,y,z);must(level.hasChunkAt(p)&&level.getBlockState(p).equals(hubExpected(p)));
            var be=level.getBlockEntity(p);
            if(p.equals(HUB_SIGN)){must(be instanceof SignBlockEntity);var sign=(SignBlockEntity)be;
                for(int i=0;i<4;i++)must(sign.getFrontText().getMessage(i,false).getString().equals(HUB_TEXT.get(i)));}
            else must(be==null);
        }
        if(create){save();journal(".hub-ready","HUB V1\n");clear(".hub-pending");}
        else must(exactText(root.resolve(".hub-ready"),32).equals("HUB V1\n"));
    }
    // Independent safety asset: floor y68 below original halo; walls outside x/z halo.
    // Every exact v0.2 guard, authored block and external gold sentinel stays untouched.
    private static boolean safetyOwned(BlockPos p){
        int x=p.getX(), y=p.getY(), z=p.getZ();
        return x>=197&&x<=227&&z>=-6&&z<=6
            &&(y==68||(y>=69&&y<=72&&(x==197||x==227||z==-6||z==6)));
    }
    private static BlockState safetyExpected(BlockPos p){
        must(safetyOwned(p));
        return p.equals(RECOVERY_BLOCK)?Blocks.GOLD_BLOCK.defaultBlockState():Blocks.SMOOTH_STONE.defaultBlockState();
    }
    private void safety(boolean create)throws Exception{
        var area=new AABB(197,68,-6,228,73,7);
        if(create){
            must(!exists(".safety-ready")&&!exists(".safety-pending")&&server.getPlayerList().getPlayerCount()==0);
            var bodies=level.getEntities((Entity)null,area);
            must(bodies.size()==1&&bodies.get(0)==cart()&&cart().getPassengers().isEmpty());
            for(int x=197;x<=227;x++)for(int y=68;y<=72;y++)for(int z=-6;z<=6;z++){
                var p=new BlockPos(x,y,z);
                if(safetyOwned(p))must(level.hasChunkAt(p)&&level.getBlockState(p).is(Blocks.AIR)&&level.getBlockEntity(p)==null);
            }
            journal(".safety-pending","ONE SAFETY ASSET ATTEMPT\n");
            for(int x=197;x<=227;x++)for(int y=68;y<=72;y++)for(int z=-6;z<=6;z++){
                var p=new BlockPos(x,y,z);
                if(safetyOwned(p))must(level.setBlockAndUpdate(p,safetyExpected(p)));
            }
        }
        int count=0;
        for(int x=197;x<=227;x++)for(int y=68;y<=72;y++)for(int z=-6;z<=6;z++){
            var p=new BlockPos(x,y,z);
            if(safetyOwned(p)){count++;must(level.hasChunkAt(p)&&level.getBlockState(p).equals(safetyExpected(p))&&level.getBlockEntity(p)==null);}
        }
        must(count==739);
        // Original halo and its external witness are independently re-read unchanged;
        // the safety asset does not relax the station's underlying geometric oracle.
        layout(leverPowered());
        if(create){save();journal(".safety-ready","SAFETY V1\n");clear(".safety-pending");}
        else must(exactText(root.resolve(".safety-ready"),32).equals("SAFETY V1\n"));
    }
    private boolean auth(ServerPlayer p){
        var list=server.getPlayerList();
        return p.level()==level&&list.getPlayer(p.getUUID())==p&&list.getWhiteList().isWhiteListed(p.getGameProfile())
            &&p.gameMode.getGameModeForPlayer()==GameType.ADVENTURE&&p.isAlive()&&!p.isSpectator()
            &&!p.isPassenger()&&p.getPassengers().isEmpty();
    }
    private void say(ServerPlayer p,String text){p.sendSystemMessage(Component.literal(text));}
    private boolean laneClear(Minecart c,ServerPlayer p){
        // Entire intersecting bodies, not center selectors. Requester must be completely outside lane.
        if(!inside(RESET_PAD,p.getBoundingBox())||p.getBoundingBox().intersects(LANE)||!c.getPassengers().isEmpty())return false;
        var entities=intersecting();return entities.size()==2&&entities.contains(c)&&entities.contains(p)
            &&level.getEntities((Entity)null,LANE).stream().allMatch(e->e==c);
    }
    private static AABB destinationZone(Vec3 pos){
        if(pos.equals(HUB_ARRIVAL))return HUB_ARRIVAL_ZONE;
        if(pos.equals(RESET_ARRIVAL))return RESET_PAD;
        return null;
    }
    private boolean safeDestination(Vec3 pos,ServerPlayer p,AABB body){
        AABB zone=destinationZone(pos);
        // Exact full native body, not a nominal player width/height.
        if(zone==null||!inside(zone,body)||!Double.isFinite(body.minY)
            ||Math.abs(body.minY-pos.y)>1e-6||body.maxX<=body.minX||body.maxY<=body.minY||body.maxZ<=body.minZ)return false;
        int x0=(int)Math.floor(body.minX),x1=(int)Math.floor(Math.nextDown(body.maxX));
        int z0=(int)Math.floor(body.minZ),z1=(int)Math.floor(Math.nextDown(body.maxZ));
        int floorY=(int)Math.floor(body.minY-0.01);
        // Native collision queries may consider protruding adjacent voxel shapes.
        // Confirm every body/floor chunk plus a one-block horizontal query margin without loading.
        for(int cx=(x0-1)>>4;cx<=(x1+1)>>4;cx++)for(int cz=(z0-1)>>4;cz<=(z1+1)>>4;cz++){
            var chunk=new ChunkPos(cx,cz);
            if(level.getChunkSource().getChunkNow(cx,cz)==null||!level.getChunkSource().isPositionTicking(chunk.toLong()))return false;
        }
        // Every occupied horizontal footprint cell must be supported by the exact authored
        // full smooth-stone floor, sturdy on its upward face. No air, slabs, liquid or substitute.
        for(int x=x0;x<=x1;x++)for(int z=z0;z<=z1;z++){
            var floor=new BlockPos(x,floorY,z);var state=level.getBlockState(floor);
            if(!state.equals(Blocks.SMOOTH_STONE.defaultBlockState())||!state.isFaceSturdy(level,floor,Direction.UP))return false;
        }
        return level.noCollision(p,body)&&level.getEntities((Entity)null,body).stream().allMatch(e->e==p);
    }
    private boolean destinationFree(Vec3 pos,ServerPlayer p){
        Vec3 delta=pos.subtract(p.position());
        return safeDestination(pos,p,p.getBoundingBox().move(delta.x,delta.y,delta.z));
    }
    private void teleport(ServerPlayer p,Vec3 pos){
        must(auth(p)&&destinationFree(pos,p));p.teleportTo(level,pos.x,pos.y,pos.z,180f,0f);
        // Re-read the actual body after vanilla transfer (pose/shape may differ).
        // onGround is recomputed by vanilla motion later; exact full floor support
        // and body bottom are required now, without claiming a player movement tick.
        if(!(p.position().distanceToSqr(pos)<=1e-12)||!safeDestination(pos,p,p.getBoundingBox())){
            p.connection.disconnect(Component.literal("Transfert non vérifié, laboratoire arrêté."));
            must(false);
        }
    }
    private void login(PlayerEvent.PlayerLoggedInEvent e){
        if(!(e.getEntity() instanceof ServerPlayer p))return;
        if(smoke){p.connection.disconnect(Component.literal("Smoke fermé sans joueurs."));if(scoped)disable();return;}
        if(!scoped||failed||!ready||resetter!=null){p.connection.disconnect(Component.literal("Laboratoire non prêt ou occupé."));return;}
        try{guard();must(liveChunks());if(!auth(p)){p.connection.disconnect(Component.literal("Accès laboratoire refusé."));return;}
            if(!destinationFree(HUB_ARRIVAL,p)){p.connection.disconnect(Component.literal("Hub occupé, reconnecte-toi quand il est libre."));return;}
            hub(false);safety(false);teleport(p,HUB_ARRIVAL);
            say(p,"Laboratoire ferroviaire : place-toi devant le panneau du hub et clique droit.");
        }catch(Exception f){p.connection.disconnect(Component.literal("Admission laboratoire refusée."));disable();}
    }
    private void click(PlayerInteractEvent.RightClickBlock e){
        if(!(e.getEntity() instanceof ServerPlayer p))return;
        if(smoke){e.setCanceled(true);e.setCancellationResult(InteractionResult.SUCCESS);
            p.connection.disconnect(Component.literal("Smoke fermé sans interactions."));if(scoped)disable();return;}
        if(!scoped||p.level()!=level)return;
        var pos=e.getPos();if(!pos.equals(HUB_SIGN)&&!pos.equals(RESET_SIGN)&&!pos.equals(RECOVERY_BLOCK))return;
        e.setCanceled(true);e.setCancellationResult(InteractionResult.SUCCESS);
        if(e.getHand()!=InteractionHand.MAIN_HAND||!ready||failed||resetter!=null)return;
        try{
            guard();must(liveChunks());
            if(!auth(p)||!p.getMainHandItem().isEmpty()){say(p,"Main vide et hors véhicule.");return;}
            if(pos.equals(RECOVERY_BLOCK)){
                if(!inside(RECOVERY_PAD,p.getBoundingBox())||!destinationFree(HUB_ARRIVAL,p))return;
                safety(false);hub(false);teleport(p,HUB_ARRIVAL);say(p,"Retour de sécurité au hub.");return;
            }
            if(pos.equals(HUB_SIGN)){
                if(!inside(HUB_PAD,p.getBoundingBox())||!destinationFree(RESET_ARRIVAL,p))return;
                hub(false);safety(false);var c=cart();boolean on=leverPowered();
                must(startPowered()==on&&level.hasNeighborSignal(START)==on);
                boolean parkedReady=parked(c)&&!on&&c.getPassengers().isEmpty();
                teleport(p,RESET_ARRIVAL);
                say(p,parkedReady?"Wagon prêt au départ.":"Station accessible; wagon pas forcément au départ.");
                say(p,"Levier, trajet, descends à l'arrivée, reviens à pied au panneau Reset. À droite du panneau, clic droit pour reset, accroupi + clic droit pour le hub. En cas de chute, suis la paroi ouest, clique sur le bloc d'or depuis la dalle devant.");
                return;
            }
            if(!inside(RESET_PAD,p.getBoundingBox())){say(p,"Place-toi entièrement sur la dalle à droite du panneau Reset.");return;}
            if(p.isShiftKeyDown()){
                if(destinationFree(HUB_ARRIVAL,p)){hub(false);teleport(p,HUB_ARRIVAL);}return;
            }
            var c=cart();boolean on=leverPowered();safety(false);layout(on);
            must(startPowered()==on&&level.hasNeighborSignal(START)==on);
            if(!ResetWindow.canStart(stable,terminal(c),laneClear(c,p))){
                // Safe refusal before any mutation or durable pending intent.
                say(p,"Reset refusé : wagon arrêté au quai, aucun passager ni autre corps dans la zone, reste sur la dalle.");return;
            }
            journal(".reset-pending","RESET "+cartId+"\n");
            resetter=p.getUUID();resetWindow=new ResetWindow(level.getGameTime());
            if(on)toggle(false);
            must(!leverPowered()&&!level.hasNeighborSignal(START)&&!startPowered());layout(false);must(laneClear(c,p));
            c.setPos(BERTH.x,BERTH.y,BERTH.z);c.setDeltaMovement(Vec3.ZERO);
            must(cart()==c&&parked(c));say(p,"Reset en cours, reste sur la dalle.");
        }catch(Exception failure){disable();}
    }
    private void cartTicked(EntityTickEvent.Post e){
        if(!scoped||failed||cartId==null)return;var entity=e.getEntity();
        if(entity.level()==level&&entity.getUUID().equals(cartId)){cartPosts++;lastPostTime=level.getGameTime();}
    }
    private void tick(ServerTickEvent.Post e){
        if(!scoped||failed||smokeComplete||e.getServer()!=server)return;
        try{
            guard();if(!ready){
                must(++startupTicks<=600&&server.getPlayerList().getPlayerCount()==0);
                if(!liveChunks())return;
                layout(false);var c=cart();must(c.getPassengers().isEmpty()&&parked(c)&&intersecting().size()==1&&intersecting().get(0)==c);
                safety(!exists(".safety-ready"));hub(!exists(".hub-ready"));ready=true;
                if(smoke)System.out.printf("TLC_RAIL_PLAYER_HOST_SMOKE_READY uuid=%s safety=739 hub=1 players=0%n",cartId);
                else System.out.println("TLC_RAIL_PLAYER_HOST_READY");return;
            }
            must(liveChunks());var c=cart();long now=level.getGameTime();
            boolean fresh=lastSampleTime>=0&&now==lastSampleTime+1&&c.tickCount==lastTick+1
                &&cartPosts==lastPosts+1&&lastPostTime==now;
            lastSampleTime=now;lastTick=c.tickCount;lastPosts=cartPosts;
            if(smoke){
                // Fresh closed stage only: no dispatch, no reset, actual entity Post+tick continuity.
                must(server.getPlayerList().getPlayerCount()==0&&resetter==null&&c.getPassengers().isEmpty()
                    &&parked(c)&&intersecting().size()==1&&intersecting().get(0)==c
                    &&!leverPowered()&&!startPowered()&&!level.hasNeighborSignal(START));
                must(smokeSamples==0||fresh);safety(false);hub(false);
                if(++smokeSamples==21){
                    save();journal(".smoke-complete","SMOKE "+cartId+"\n");release();
                    smokeComplete=true;ready=false;
                    System.out.printf("TLC_RAIL_PLAYER_HOST_SMOKE_PASS uuid=%s idle_samples=21 game_span=20 entity_tick_span=20 entity_post_span=20 clean_saved=1 players=0 player_dispatch=0%n",cartId);
                    server.halt(false);
                }
                return;
            }
            stable=fresh&&terminal(c)?Math.min(stable+1,21):0;
            if(resetter==null)return;
            var p=server.getPlayerList().getPlayer(resetter);
            boolean valid=p!=null&&auth(p)&&laneClear(c,p)&&parked(c)&&!leverPowered()&&!startPowered()&&!level.hasNeighborSignal(START);
            layout(false);safety(false);
            var outcome=resetWindow.observe(now,fresh,valid);
            must(outcome!=ResetWindow.Result.REFUSED);
            if(outcome==ResetWindow.Result.COMPLETE){save();clear(".reset-pending");resetter=null;resetWindow=null;stable=0;say(p,"Wagon remis au départ.");}
        }catch(Exception f){disable();}
    }
}
