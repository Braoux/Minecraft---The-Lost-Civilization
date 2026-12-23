package fr.tlc.playlab;

import java.lang.invoke.MethodHandle;
import java.lang.invoke.MethodHandles;
import java.lang.invoke.MethodType;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.level.TicketType;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LeverBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.SignBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.Property;
import net.minecraft.world.level.levelgen.FlatLevelSource;
import net.minecraft.world.level.storage.LevelResource;
import net.minecraft.world.phys.Vec3;
import net.neoforged.fml.ModList;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.common.IOUtilities;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.event.server.ServerStartedEvent;
import net.neoforged.neoforge.event.server.ServerStoppingEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/** Standalone host candidate, no GameTest, campaign or fake player. Flight controls are stock blocks. */
@Mod("tlc_air407_player_host")
public final class Air407PlayerHost {
    // Change only after actually verified dedicated source pose + persistent closed archive and review.
    private static final boolean SOURCE_PREQUALIFIED=false;
    private static final String P="tlc.playerlab.air407.",WORLD="tlc-air407-player-station",SABLE="dev.ryanhcode.sable.";
    private static final long SEED=4072026L;
    private static final int FLOOR=-60;
    private static final BlockPos HUB=new BlockPos(0,-59,-23),RESET=new BlockPos(3,-59,-23);
    private static final BlockPos START=new BlockPos(0,-59,0);
    private static final Map<BlockPos,List<String>> SIGNS=Map.of(
      new BlockPos(-3,-59,-23),List.of("TLC AIR","Rotorcraft LAB","Vers aire ->","Moteurs créatifs"),
      new BlockPos(-3,-59,-17),List.of("Monter à sec","Levier central","Deux latéraux","Tout couper"),
      new BlockPos(3,-59,-17),List.of("Retour à pied","Rester dans l'aire","Ne pas sauter","Attendre arrêt"),
      new BlockPos(3,-59,-25),List.of("Reset au hub","Hors véhicule","Attendre arrêt","Nouvelle instance"));
    private record Cell(int x,int y,int z,String state) {}
    private static final Cell[] CELLS={
        new Cell(-3, 0, 0, "minecraft:spruce_planks"),
        new Cell(-3, 0, 1, "minecraft:spruce_planks"),
        new Cell(-3, 0, 2, "minecraft:spruce_planks"),
        new Cell(-2, 0, 0, "minecraft:spruce_planks"),
        new Cell(-2, 0, 1, "minecraft:spruce_planks"),
        new Cell(-2, 0, 2, "minecraft:spruce_planks"),
        new Cell(-1, 0, -2, "minecraft:spruce_planks"),
        new Cell(-1, 0, -1, "aeronautics:levitite"),
        new Cell(-1, 0, 0, "minecraft:spruce_planks"),
        new Cell(-1, 0, 1, "aeronautics:levitite"),
        new Cell(-1, 0, 2, "minecraft:spruce_planks"),
        new Cell(0, 0, -2, "minecraft:spruce_planks"),
        new Cell(0, 0, -1, "minecraft:spruce_planks"),
        new Cell(0, 0, 0, "minecraft:spruce_planks"),
        new Cell(0, 0, 1, "minecraft:spruce_planks"),
        new Cell(0, 0, 2, "minecraft:spruce_planks"),
        new Cell(1, 0, -2, "minecraft:spruce_planks"),
        new Cell(1, 0, -1, "aeronautics:levitite"),
        new Cell(1, 0, 0, "minecraft:spruce_planks"),
        new Cell(1, 0, 1, "aeronautics:levitite"),
        new Cell(1, 0, 2, "minecraft:spruce_planks"),
        new Cell(2, 0, 0, "minecraft:spruce_planks"),
        new Cell(2, 0, 1, "minecraft:spruce_planks"),
        new Cell(2, 0, 2, "minecraft:spruce_planks"),
        new Cell(3, 0, 0, "minecraft:spruce_planks"),
        new Cell(3, 0, 1, "minecraft:spruce_planks"),
        new Cell(3, 0, 2, "minecraft:spruce_planks"),
        new Cell(-3, 1, 0, "aeronautics:wooden_propeller[facing=north,reversed=false]"),
        new Cell(-3, 1, 1, "create:clutch[axis=z,powered=true]"),
        new Cell(-3, 1, 2, "create:creative_motor[facing=north]"),
        new Cell(-2, 1, 1, "minecraft:lever[face=floor,facing=north,powered=true]"),
        new Cell(-1, 1, 0, "create:creative_motor[facing=up]"),
        new Cell(0, 1, 0, "minecraft:spruce_planks"),
        new Cell(0, 1, 1, "create:white_seat"),
        new Cell(1, 1, 0, "create:creative_motor[facing=up]"),
        new Cell(2, 1, 1, "minecraft:lever[face=floor,facing=north,powered=true]"),
        new Cell(3, 1, 0, "aeronautics:wooden_propeller[facing=north,reversed=false]"),
        new Cell(3, 1, 1, "create:clutch[axis=z,powered=true]"),
        new Cell(3, 1, 2, "create:creative_motor[facing=north]"),
        new Cell(-1, 2, 0, "create:clutch[axis=y,powered=true]"),
        new Cell(0, 2, 0, "minecraft:lever[face=floor,facing=north,powered=true]"),
        new Cell(1, 2, 0, "create:clutch[axis=y,powered=true]"),
        new Cell(-1, 3, 0, "aeronautics:smart_propeller[axis=x,ceiling=false,reversed=false]"),
        new Cell(1, 3, 0, "aeronautics:smart_propeller[axis=x,ceiling=false,reversed=false]")
    };

    private static final BlockPos LIFT=new BlockPos(0,2,0),LEFT=new BlockPos(-2,1,1),RIGHT=new BlockPos(2,1,1);
    private static final BlockPos[] LEVERS={LIFT,LEFT,RIGHT};
    private static final BlockPos[] CLUTCHES={new BlockPos(-1,2,0),new BlockPos(1,2,0),new BlockPos(-3,1,1),new BlockPos(3,1,1)};
    private static final BlockPos[] PROPS={new BlockPos(-1,3,0),new BlockPos(1,3,0),new BlockPos(-3,1,0),new BlockPos(3,1,0)};
    private static final TicketType<ChunkPos> T=TicketType.create("tlc_air407_host",Comparator.comparingLong(ChunkPos::toLong));
    private final Set<ChunkPos> held=new HashSet<>();
    private DedicatedServer server; private ServerLevel level; private Path root;private UUID bodyId;
    private String nonce,release;private Object body,container;private BlockPos center;
    private MethodHandle loads,occupied,transform;
    private boolean scoped,ready,failed,resetting;private int startupTicks,stable;
    private record Observed(Vec3 pos,Vec3 nose){}
    private Observed previous;
    private final boolean smoke=Boolean.getBoolean(P+"smoke");
    private static void must(boolean c){if(!c)throw new IllegalStateException("guard refused");}
    public Air407PlayerHost(){
        if(Boolean.getBoolean(P+"armed")){
            if(!SOURCE_PREQUALIFIED)throw new IllegalStateException("Air407 source unqualified");
            NeoForge.EVENT_BUS.addListener(this::started);NeoForge.EVENT_BUS.addListener(this::stopping);
            NeoForge.EVENT_BUS.addListener(this::tick);NeoForge.EVENT_BUS.addListener(this::login);
            NeoForge.EVENT_BUS.addListener(this::click);
        }
    }
    private static <T extends Comparable<T>> BlockState property(BlockState s,Property<T> p,String v){
        return s.setValue(p,p.getValue(v).orElseThrow());
    }
    private static BlockState expected(String name){
        int i=name.indexOf('[');String id=i<0?name:name.substring(0,i);
        ResourceLocation key=ResourceLocation.parse(id);Block b=BuiltInRegistries.BLOCK.get(key);
        if(!BuiltInRegistries.BLOCK.getKey(b).equals(key))throw new IllegalStateException("missing exact registry ID");
        BlockState s=b.defaultBlockState();
        if(i>=0){
            String[] args=name.substring(i+1,name.length()-1).split(",");
            for(String a:args){String[] p=a.split("=");Property<?> prop=b.getStateDefinition().getProperty(p[0]);if(prop==null)throw new IllegalStateException("missing property");s=property(s,prop,p[1]);}
        }
        return s;
    }
    private static boolean stateMatches(Cell c,BlockState actual,boolean allowPowerChange){
        BlockState wanted=expected(c.state);
        if(!actual.is(wanted.getBlock()))return false;
        boolean mutable=allowPowerChange&&(wanted.getBlock() instanceof LeverBlock||c.state.startsWith("create:clutch["));
        for(Property<?> p:wanted.getProperties()){
            if(mutable&&p==BlockStateProperties.POWERED)continue;
            if(!actual.hasProperty(p)||!actual.getValue(p).equals(wanted.getValue(p)))return false;
        }
        return true;
    }

    private static Object invoke(MethodHandle h,Object receiver){
        try{return h.invoke(receiver);}catch(Throwable x){
            if(x instanceof VirtualMachineError v)throw v;if(x instanceof ThreadDeath d)throw d;
            throw new IllegalStateException("pinned ABI refused",x);}
    }
    private static Object call(Object o,String name){
        try{return o.getClass().getMethod(name).invoke(o);}
        catch(ReflectiveOperationException e){throw new IllegalStateException("pinned ABI refused",e);}
    }
    private static double abiNumber(Object b,String method,Class<?> result){
        try{return ((Number)MethodHandles.publicLookup().findVirtual(b.getClass(),method,MethodType.methodType(result)).invoke(b)).doubleValue();}
        catch(Throwable x){if(x instanceof VirtualMachineError v)throw v;if(x instanceof ThreadDeath d)throw d;throw new IllegalStateException("pinned ABI refused",x);}
    }
    private static boolean mod(String id,String expected){
        return ModList.get().getModContainerById(id).map(m->expected.equals(m.getModInfo().getVersion().toString())).orElse(false);
    }
    private void guard(){
        must(server.isSameThread()&&server.usesAuthentication());
        var props=server.getProperties();var list=server.getPlayerList();
        String ip=smoke?"127.0.0.1":"0.0.0.0";
        must(WORLD.equals(props.levelName)&&props.serverPort==(smoke?0:25565)&&ip.equals(props.serverIp)&&ip.equals(server.getLocalIp())
            &&!props.enableRcon&&!props.enableQuery&&props.enforceWhitelist&&list.isUsingWhitelist()&&list.getOps().getUserList().length==0
            &&props.maxPlayers==(smoke?1:4)&&level.getSeed()==SEED&&level.getChunkSource().getGenerator() instanceof FlatLevelSource
            &&level.getForcedChunks().isEmpty()&&"minecraft:overworld".equals(level.dimension().location().toString())
            &&mod("minecraft","1.21.1")&&mod("neoforge","21.1.268")&&mod("create","6.0.10")&&mod("sable","2.0.6")&&mod("aeronautics_bundled","1.3.3")
            &&!ModList.get().isLoaded("tlc_gametest")&&!ModList.get().isLoaded("tlc_atlas")&&!ModList.get().isLoaded("tlc_expedition")
            &&(smoke?!props.enableStatus&&!props.enableJmxMonitoring&&list.getWhiteListNames().length==0&&list.getPlayerCount()==0
                  :list.getWhiteListNames().length>=1&&list.getWhiteListNames().length<=4));
    }
    private static String exactText(Path p,int limit)throws Exception{
        must(p.toRealPath().equals(p)&&Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS)&&Files.size(p)<=limit);
        try(var in=Files.newInputStream(p,LinkOption.NOFOLLOW_LINKS)){byte[] b=in.readNBytes(limit+1);must(b.length<=limit);return new String(b,StandardCharsets.US_ASCII);}
    }
    private boolean exists(String file){return Files.exists(root.resolve(file),LinkOption.NOFOLLOW_LINKS);}
    private void journal(String file,String value)throws Exception{
        Path p=root.resolve(file);Files.writeString(p,value,StandardCharsets.US_ASCII,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS);
        try(var c=FileChannel.open(p,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS)){c.force(true);}
        try(var c=FileChannel.open(root,StandardOpenOption.READ,LinkOption.NOFOLLOW_LINKS)){c.force(true);}
    }
    private void started(ServerStartedEvent e){
        if(!(e.getServer() instanceof DedicatedServer s))return;
        server=s;level=s.overworld();
        try{
            guard();must(server.getPlayerList().getPlayerCount()==0);
            nonce=System.getProperty(P+"nonce","");release=System.getProperty(P+"archiveSha256","");
            root=Path.of(System.getProperty(P+"root",""));
            must(nonce.matches("[0-9a-f]{32}")&&release.matches("[0-9a-f]{64}")&&root.isAbsolute()&&root.normalize().equals(root)
                &&root.toRealPath().equals(root)&&root.getFileName().toString().equals(WORLD+"-"+nonce));
            Path world=root.resolve(WORLD);must(world.toRealPath().equals(world)&&server.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize().equals(world));
            Path dp=world.resolve("datapacks");if(Files.exists(dp,LinkOption.NOFOLLOW_LINKS)){must(dp.toRealPath().equals(dp)&&Files.isDirectory(dp,LinkOption.NOFOLLOW_LINKS));try(var listing=Files.list(dp)){must(listing.findAny().isEmpty());}}
            String seal=smoke?".air407-smoke-seal":".air407-player-seal",kind=smoke?"TLC_AIR407_SMOKE_V1":"TLC_AIR407_PLAYER_V1";
            must(!exists(smoke?".air407-player-seal":".air407-smoke-seal")&&!exists(".reset-pending")&&!exists(".host-disabled"));
            String[] proof=exactText(root.resolve(seal),256).split("\\n",-1);
            must(proof.length==5&&proof[0].equals(kind)&&proof[1].equals(nonce)&&proof[2].equals(release)&&proof[4].isEmpty());
            bodyId=UUID.fromString(proof[3]);must(bodyId.toString().equals(proof[3])&&!bodyId.equals(new UUID(0,0)));
            for(int x=-2;x<=1;x++)for(int z=-2;z<=1;z++)held.add(new ChunkPos(x,z));
            scoped=true;
            for(var c:held)level.getChunkSource().addRegionTicket(T,c,2,c,false);
        }catch(Exception f){disable();}
    }
    private void stopping(ServerStoppingEvent e){if(e.getServer()==server&&scoped){for(var c:held)level.getChunkSource().removeRegionTicket(T,c,2,c,false);held.clear();}}
    private void disable(){
        failed=true;ready=false;
        if(scoped&&sameBody())for(BlockPos p:LEVERS){
            try{BlockPos wp=center.offset(p);BlockState b=level.getBlockState(wp);
                if(b.getBlock() instanceof LeverBlock&&!b.getValue(BlockStateProperties.POWERED))
                    ((LeverBlock)b.getBlock()).pull(b,level,wp,null);
            }catch(RuntimeException ignored){}
        }
        if(scoped&&root!=null)try{if(!exists(".host-disabled"))journal(".host-disabled","RESTORE REQUIRED\n");}catch(Exception ignored){}
        System.out.println("TLC_AIR407_HOST_UNAVAILABLE");
        if(server!=null)server.halt(false);
    }
    private boolean sameBody(){
        if(body==null||center==null||container==null||loads==null)return false;
        try{return ((List<?>)invoke(loads,container)).equals(List.of(body))&&bodyId.equals(call(body,"getUniqueId"))&&((BitSet)invoke(occupied,container)).cardinality()==1
            &&!(boolean)call(body,"isRemoved")&&center.equals(call(call(body,"getPlot"),"getCenterBlock"));}
        catch(RuntimeException refused){return false;}
    }
    private boolean liveChunks(){for(var c:held)if(level.getChunkSource().getChunkNow(c.x,c.z)==null||!level.getChunkSource().isPositionTicking(c.toLong()))return false;return true;}
    private void lookup()throws Throwable{
        Class<?> base=Class.forName(SABLE+"api.sublevel.SubLevelContainer"),ss=Class.forName(SABLE+"api.sublevel.ServerSubLevelContainer");
        MethodHandles.Lookup l=MethodHandles.publicLookup();
        container=l.findStatic(base,"getContainer",MethodType.methodType(ss,ServerLevel.class)).invoke(level);
        must(container!=null&&l.findVirtual(ss,"getLevel",MethodType.methodType(ServerLevel.class)).invoke(container)==level);
        loads=l.findVirtual(base,"getAllSubLevels",MethodType.methodType(List.class));occupied=l.findVirtual(base,"getOccupancy",MethodType.methodType(BitSet.class));
        List<?> all=(List<?>)invoke(loads,container);must(all.size()==1&&((BitSet)invoke(occupied,container)).cardinality()==1);
        body=all.get(0);must(body!=null&&body.getClass().getName().equals(SABLE+"sublevel.ServerSubLevel")&&bodyId.equals(call(body,"getUniqueId"))&&call(body,"getLevel")==level);
        center=(BlockPos)call(call(body,"getPlot"),"getCenterBlock");
        transform=l.findVirtual(Class.forName(SABLE+"companion.math.Pose3dc"),"transformPosition",MethodType.methodType(Vec3.class,Vec3.class));
    }
    private static Vec3 vec(Object o){return new Vec3(((Number)call(o,"x")).doubleValue(),((Number)call(o,"y")).doubleValue(),((Number)call(o,"z")).doubleValue());}
    private Observed sample()throws Throwable{
        must(((List<?>)invoke(loads,container)).equals(List.of(body))&&((BitSet)invoke(occupied,container)).cardinality()==1
            &&bodyId.equals(call(body,"getUniqueId"))&&!(boolean)call(body,"isRemoved")&&center.equals(call(call(body,"getPlot"),"getCenterBlock")));
        Object pose=call(body,"logicalPose");Vec3 pos=vec(call(pose,"position")),scale=vec(call(pose,"scale"));
        must(Double.isFinite(pos.x)&&Double.isFinite(pos.y)&&Double.isFinite(pos.z)&&Math.abs(scale.x-1)<.001&&Math.abs(scale.y-1)<.001&&Math.abs(scale.z-1)<.001);
        Vec3 zero=(Vec3)transform.invoke(pose,Vec3.ZERO),up=((Vec3)transform.invoke(pose,new Vec3(0,1,0))).subtract(zero).normalize();
        Vec3 nose=((Vec3)transform.invoke(pose,new Vec3(0,0,-1))).subtract(zero).normalize();
        must(Double.isFinite(up.y)&&up.y>.6&&Double.isFinite(nose.x)&&Double.isFinite(nose.y)&&Double.isFinite(nose.z)&&Math.abs(nose.y)<.6);
        int n=0;
        for(Cell c:CELLS){
            BlockPos p=center.offset(c.x,c.y,c.z);must(stateMatches(c,level.getBlockState(p),true));
            for(int x=0;x<=1;x++)for(int y=0;y<=1;y++)for(int z=0;z<=1;z++){
                Vec3 w=(Vec3)transform.invoke(pose,new Vec3(p.getX()+x,p.getY()+y,p.getZ()+z));
                must(Double.isFinite(w.x)&&Double.isFinite(w.y)&&Double.isFinite(w.z)&&w.x>=-14&&w.x<=15&&w.z>=-14&&w.z<=15&&w.y>=FLOOR+1-.05&&w.y<=FLOOR+16);
                int bx=(int)Math.floor(w.x),bz=(int)Math.floor(w.z),by=Math.max(FLOOR+1,(int)Math.floor(w.y));
                must(level.getBlockState(new BlockPos(bx,FLOOR,bz)).is(Blocks.STONE)&&level.getBlockState(new BlockPos(bx,by,bz)).isAir());n++;
            }
        }
        must(n==352);return new Observed(pos,nose);
    }
    private boolean berth()throws Throwable{
        Object pose=call(body,"logicalPose");int n=0;
        for(Cell c:CELLS){
            BlockPos p=center.offset(c.x,c.y,c.z),w=START.offset(c.x,c.y,c.z);
            for(int x=0;x<=1;x++)for(int y=0;y<=1;y++)for(int z=0;z<=1;z++){
                Vec3 actual=(Vec3)transform.invoke(pose,new Vec3(p.getX()+x,p.getY()+y,p.getZ()+z));
                Vec3 wanted=new Vec3(w.getX()+x,w.getY()+y,w.getZ()+z);
                if(actual.distanceTo(wanted)>.20)return false;n++;
            }
        }
        return n==352;
    }
    private boolean low()throws Throwable{
        Object pose=call(body,"logicalPose");Vec3 w=(Vec3)transform.invoke(pose,new Vec3(center.getX(),center.getY(),center.getZ()));
        return Double.isFinite(w.y)&&Math.abs(w.y-START.getY())<.20;
    }
    private boolean idle(){
        for(BlockPos p:LEVERS){BlockState b=level.getBlockState(center.offset(p));if(!(b.getBlock() instanceof LeverBlock)||!b.getValue(BlockStateProperties.POWERED))return false;}
        for(BlockPos p:CLUTCHES){BlockState b=level.getBlockState(center.offset(p));if(!b.getValue(BlockStateProperties.POWERED))return false;}
        for(int i=0;i<4;i++){BlockEntity p=level.getBlockEntity(center.offset(PROPS[i]));
            String exact="dev.eriksonn.aeronautics.content.blocks.propeller.small."+(i<2?"smart_propeller.SmartPropellerBlockEntity":"wooden.WoodenPropellerBlockEntity");
            must(p!=null&&p.getClass().getName().equals(exact));
            double rpm=abiNumber(p,"getSpeed",float.class),thrust=abiNumber(p,"getThrust",double.class);
            if(!Double.isFinite(rpm)||!Double.isFinite(thrust)||Math.abs(rpm)>=.1||Math.abs(thrust)>=.05)return false;
        }
        return true;
    }
    private boolean atHub(ServerPlayer p){Vec3 v=p.position();return v.x>=-4&&v.x<=5&&v.z>=-27&&v.z<=-20&&Math.abs(v.y-(FLOOR+1))<2&&!p.isPassenger();}
    private boolean auth(ServerPlayer p){var list=server.getPlayerList();return p.level()==level&&list.getPlayer(p.getUUID())==p&&list.getWhiteList().isWhiteListed(p.getGameProfile())&&p.gameMode.getGameModeForPlayer()==GameType.ADVENTURE&&p.isAlive()&&!p.isSpectator();}
    private void station(){
        for(int x=-15;x<=15;x++)for(int z=-15;z<=15;z++)must(level.getBlockState(new BlockPos(x,FLOOR,z)).is(Blocks.STONE));
        for(int x=-4;x<=4;x++)for(int z=-27;z<=-16;z++)must(level.getBlockState(new BlockPos(x,FLOOR,z)).is(Blocks.STONE_BRICKS));
        for(int z=-15;z<=15;z++)for(int x:new int[]{-16,16})
            must(level.getBlockState(new BlockPos(x,FLOOR,z)).is(Blocks.STONE_BRICKS)&&level.getBlockState(new BlockPos(x,FLOOR+1,z)).is(Blocks.STONE_BRICK_WALL));
        for(int x=-16;x<=16;x++){
            must(level.getBlockState(new BlockPos(x,FLOOR,16)).is(Blocks.STONE_BRICKS)&&level.getBlockState(new BlockPos(x,FLOOR+1,16)).is(Blocks.STONE_BRICK_WALL));
            if(x<-4||x>4)must(level.getBlockState(new BlockPos(x,FLOOR,-16)).is(Blocks.STONE_BRICKS)&&level.getBlockState(new BlockPos(x,FLOOR+1,-16)).is(Blocks.STONE_BRICK_WALL));
        }
        for(int z=-23;z<=-16;z++)must(level.getBlockState(new BlockPos(0,FLOOR+1,z)).isAir()&&level.getBlockState(new BlockPos(0,FLOOR+2,z)).isAir());
        must(level.getBlockState(RESET).is(Blocks.STONE_BUTTON));
        for(var e:SIGNS.entrySet()){
            var be=level.getBlockEntity(e.getKey());must(be instanceof SignBlockEntity);
            SignBlockEntity sign=(SignBlockEntity)be;
            for(int i=0;i<4;i++)must(sign.getFrontText().getMessage(i,false).getString().equals(e.getValue().get(i)));
        }
        must(level.getGameRules().getInt(GameRules.RULE_SPAWN_RADIUS)==0&&level.getSharedSpawnPos().equals(HUB)&&level.getBlockState(HUB).isAir()&&level.getBlockState(HUB.above()).isAir());
    }
    private void login(PlayerEvent.PlayerLoggedInEvent e){
        if(!(e.getEntity() instanceof ServerPlayer p))return;
        if(scoped)try{guard();}catch(RuntimeException refused){disable();p.connection.disconnect(Component.literal("Laboratoire non prêt."));return;}
        if(!scoped||failed||!ready||smoke||resetting||!auth(p)){p.connection.disconnect(Component.literal("Laboratoire non prêt."));return;}
        p.sendSystemMessage(Component.literal("Aire aérienne TLC : trois leviers réels, moteurs de laboratoire, restez dans l'aire. Retour à pied seulement après arrêt."));
    }
    private void click(PlayerInteractEvent.RightClickBlock e){
        if(!ready||failed||resetting||smoke||!(e.getEntity() instanceof ServerPlayer p)||e.getHand()!=InteractionHand.MAIN_HAND||!RESET.equals(e.getPos())||!auth(p))return;
        e.setCanceled(true);e.setCancellationResult(InteractionResult.SUCCESS);
        try{
            guard();
            must(atHub(p)&&p.position().distanceToSqr(new Vec3(RESET.getX()+.5,RESET.getY()+.5,RESET.getZ()+.5))<=16
                &&server.getPlayerList().getPlayerCount()==1&&stable>=20&&idle()&&previous!=null&&low());
            // No direct reset of a Sable body. A versioned launcher must consume this
            // receipt only after an owned clean stop; old isolated volume is preserved.
            resetting=true;ready=false;
            journal(".reset-pending","TLC_AIR407_RESET_V1\n"+nonce+"\n"+release+"\n"+bodyId+"\n");
            p.sendSystemMessage(Component.literal("Réinitialisation demandée. Nouvelle instance après arrêt propre."));
            must(server.saveEverything(true,true,true));IOUtilities.waitUntilIOWorkerComplete();server.halt(false);
        }catch(Throwable f){if(f instanceof VirtualMachineError v)throw v;if(f instanceof ThreadDeath d)throw d;p.sendSystemMessage(Component.literal("Reset refusé : retour au hub, arrêt complet et joueur seul requis."));if(resetting)disable();}
    }
    private void tick(ServerTickEvent.Post e){
        if(e.getServer()!=server||!scoped||failed||resetting)return;
        try{
            if(!liveChunks()){must(!ready&&++startupTicks<200);return;}
            if(body==null){lookup();station();}
            guard();
            if(smoke)must(server.getPlayerList().getPlayerCount()==0&&level.players().isEmpty());
            else for(ServerPlayer p:server.getPlayerList().getPlayers())must(auth(p));
            Observed q=sample();boolean still=previous!=null&&q.pos.distanceTo(previous.pos)<.02&&q.nose.distanceTo(previous.nose)<.005;previous=q;
            stable=idle()&&still?Math.min(stable+1,60):0;
            if(!ready){
                must(++startupTicks<240&&server.getPlayerList().getPlayerCount()==0);
                if(stable>=20){
                    must(berth());
                    ready=true;System.out.println("TLC_AIR407_HOST_READY same_uuid=1 idle=1 zero_players=1");
                }
            }
            if(smoke&&ready&&stable>=40){
                must(server.saveEverything(true,true,true));IOUtilities.waitUntilIOWorkerComplete();
                System.out.println("TLC_AIR407_HOST_CLOSED_READY_SAVE same_uuid=1 zero_players=1");
                resetting=true;server.halt(false);
            }
        }catch(Throwable f){if(f instanceof VirtualMachineError v)throw v;if(f instanceof ThreadDeath d)throw d;disable();}
    }
}
