package fr.tlc.playlab;

import com.google.gson.JsonParser;
import com.google.gson.JsonObject;
import java.io.*;
import java.lang.invoke.*;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.TicketType;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.SignBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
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
import net.neoforged.neoforge.event.entity.player.PlayerEvent;

/** Separate opt-in lab only: no GameTest, commands, campaign or fake rider. */
@Mod("tlc_naval294_seed_host")
public final class Naval294SeedHost {
    private static final String P="tlc.playerlab.naval294.", WORLD="tlc-naval294-station";
    private static final String S="dev.ryanhcode.sable.", ENGINE="create_high_seas:boat_engine",SEAT="create:white_seat";
    private static final String RLE="fd59077972baf33f92255672dd3344219712a158f7d8afe26d3a7842ee92433f";
    private static final long SEED=2942026L;
    private static final BlockPos O=new BlockPos(0,-53,0),ANCHOR=O.offset(-9,3,-3),SPAWN=O.offset(-14,2,0);
    private static final TicketType<ChunkPos> T=TicketType.create("tlc_naval294_seed_host",Comparator.comparingLong(ChunkPos::toLong));
    private static final String ATTEMPT=".naval-seed-attempt",PROOF=".naval-seed-proof",COLD_DONE=".naval-cold-complete",DISABLED=".naval-host-disabled",RESET=".naval-reset-request";
    private static final Map<BlockPos,List<String>> SIGNS=Map.of(
        O.offset(-15,2,-2),List.of("BATEAU D'ESSAI","Quai : retour","Main vide","Clic droit"),
        O.offset(-15,2,0),List.of("Accroupi + clic","Moteur : ON","Attends fuel","Clic : barre"),
        O.offset(-15,2,2),List.of("RETOUR / RESET","Tous au quai","Moteur arrete","Clic : reset"));
    private enum Mode {SEED,COLD,PLAYER}
    private enum Phase {WAIT,INSTALLED,ASSEMBLED,STOCKED,VERIFY,READY,FAILED}
    private DedicatedServer server; private ServerLevel level; private Mode mode; private Phase phase=Phase.WAIT;
    private Path root;private String nonce;private boolean scoped,heldReleased,ready;
    private final Set<ChunkPos> held=new LinkedHashSet<>();
    private Map<BlockPos,BlockState> guard,solid,water,hull,expected,after;
    private Object rig,container; private MethodHandle loads,occupancy;
    private UUID id; private BlockPos center,engine;private BlockEntity be;
    private Pose initial,steady,stocked,saved;private Vec3 berth;
    private long waitStart,start,lastTime;private int samples,verifySamples;
    private record Pose(double x,double y,double z){
        double horiz(Pose p){return Math.hypot(x-p.x,z-p.z);}
        boolean near(Pose p,double horizontal,double vertical){return horiz(p)<=horizontal&&Math.abs(y-p.y)<=vertical;}
    }
    public Naval294SeedHost(){
        NeoForge.EVENT_BUS.addListener(this::started);
        NeoForge.EVENT_BUS.addListener(this::tick);
        NeoForge.EVENT_BUS.addListener(this::stopping);
        NeoForge.EVENT_BUS.addListener(this::login);
        NeoForge.EVENT_BUS.addListener(this::resetClick);
    }
    private static void must(boolean v){if(!v)throw new IllegalStateException("NAVAL294_HOST_REFUSED");}
    private static boolean mod(String id,String version){return ModList.get().getModContainerById(id).map(m->m.getModInfo().getVersion().toString().equals(version)).orElse(false);}
    private static String exact(Path p,int limit)throws IOException{
        must(p.toRealPath().equals(p)&&Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS)&&Files.size(p)<=limit);
        try(var in=Files.newInputStream(p,LinkOption.NOFOLLOW_LINKS)){byte[] b=in.readNBytes(limit+1);must(b.length<=limit);return new String(b,StandardCharsets.US_ASCII);}
    }
    private boolean exists(String n){return Files.exists(root.resolve(n),LinkOption.NOFOLLOW_LINKS);}
    private void journal(String n,String value)throws IOException{
        Path p=root.resolve(n);Files.writeString(p,value,StandardCharsets.US_ASCII,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS);
        try(var f=FileChannel.open(p,StandardOpenOption.WRITE)){f.force(true);}
        try(var f=FileChannel.open(root,StandardOpenOption.READ)){f.force(true);}
    }
    private void guardServer(){
        must(server.isSameThread()&&server.usesAuthentication()&&level.dimension().location().toString().equals("minecraft:overworld"));
        var p=server.getProperties();var players=server.getPlayerList();
        boolean player=mode==Mode.PLAYER;String ip=player?"0.0.0.0":"127.0.0.1";
        must(WORLD.equals(p.levelName)&&p.serverPort==(player?25565:0)&&ip.equals(p.serverIp)&&ip.equals(server.getLocalIp())
            &&!p.enableRcon&&!p.enableQuery&&!p.enableJmxMonitoring&&p.enforceWhitelist&&players.isUsingWhitelist()
            &&players.getOps().getUserList().length==0&&p.maxPlayers==(player?4:1)
            &&(player?players.getWhiteListNames().length>=1&&players.getWhiteListNames().length<=4:!p.enableStatus&&players.getWhiteListNames().length==0)
            &&level.getSeed()==SEED&&level.getChunkSource().getGenerator() instanceof FlatLevelSource&&level.getForcedChunks().isEmpty()
            &&!Boolean.getBoolean("neoforge.gameTestServer")&&!Boolean.getBoolean("neoforge.enableGameTest")
            &&mod("minecraft","1.21.1")&&mod("neoforge","21.1.268")&&mod("create","6.0.10")&&mod("sable","2.0.6")
            &&mod("aeronautics_bundled","1.3.3")&&mod("create_submarine","3.4.8")&&mod("create_high_seas","0.1.2")
            &&!ModList.get().isLoaded("tlc_gametest")&&!ModList.get().isLoaded("tlc_atlas")&&!ModList.get().isLoaded("tlc_expedition")
            &&!ModList.get().isLoaded("sodium"));
        must(server.getDefaultGameType()==GameType.CREATIVE);
    }
    private void noActors(){
        must(server.getPlayerList().getPlayerCount()==0&&level.players().isEmpty()&&level.getEntities((Entity)null,
            new AABB(O.getX()-18,O.getY()-6,O.getZ()-22,O.getX()+19,O.getY()+8,O.getZ()+23)).isEmpty());
    }
    private void started(ServerStartedEvent e){
        if(!Boolean.getBoolean(P+"armed"))return;
        if(!(e.getServer() instanceof DedicatedServer s))throw new IllegalStateException("NAVAL294_DEDICATED_ONLY");
        server=s;level=s.overworld();
        try{
            mode=Mode.valueOf(System.getProperty(P+"mode",""));
            nonce=System.getProperty(P+"nonce","");root=Path.of(System.getProperty(P+"root",""));
            must(nonce.matches("[0-9a-f]{32}")&&root.isAbsolute()&&root.normalize().equals(root)&&root.toRealPath().equals(root)
                &&root.getFileName().toString().equals(WORLD+"-"+nonce)&&Path.of(".").toRealPath().equals(root));
            Path w=root.resolve(WORLD);must(w.toRealPath().equals(w)&&server.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize().equals(w));
            guardServer();noActors();must(!exists(DISABLED)&&!exists(RESET));
            if(mode==Mode.SEED){
                must(exact(root.resolve(".naval-seed-arm"),96).equals("TLC_NAVAL294_SEED_V1\n"+nonce+"\n")
                    &&!exists(ATTEMPT)&&!exists(PROOF)&&!exists(".naval-cold-seal")&&!exists(".naval-player-seal")&&!exists(COLD_DONE));
                scoped=true;
                journal(ATTEMPT,"ONE EXACT NAVAL294 INSTALL ATTEMPT\n");
            }else{
                must(!exists(".naval-seed-arm")&&!exists(COLD_DONE)&&exact(root.resolve(ATTEMPT),80).equals("ONE EXACT NAVAL294 INSTALL ATTEMPT\n"));
                String[] proof=exact(root.resolve(PROOF),256).split("\n",-1);
                must(proof.length==5&&proof[0].equals("TLC_NAVAL294_SEED_PROOF_V1")&&proof[1].equals(nonce)&&proof[4].isEmpty());
                id=UUID.fromString(proof[2]);must(id.toString().equals(proof[2])&&!id.equals(new UUID(0,0)));
                String[] coords=proof[3].split(",",-1);must(coords.length==3);
                for(String v:coords)must(v.matches("-?[0-9]{1,3}\\.[0-9]{5}"));
                saved=new Pose(Double.parseDouble(coords[0]),Double.parseDouble(coords[1]),Double.parseDouble(coords[2]));
                must(Math.abs(saved.x)<=128&&Math.abs(saved.z)<=128&&saved.y>=O.getY()-1&&saved.y<=O.getY()+1.5);
                String seal=mode==Mode.COLD?".naval-cold-seal":".naval-player-seal";
                must(!exists(mode==Mode.COLD?".naval-player-seal":".naval-cold-seal"));
                must(exact(root.resolve(seal),160).equals("TLC_NAVAL294_"+mode.name()+"_V1\n"+nonce+"\n"+id+"\n"));
                scoped=true;
            }
            readPlan();lookupContainer();
            for(int x=(O.getX()-17)>>4;x<=(O.getX()+17)>>4;x++)
                for(int z=(O.getZ()-21)>>4;z<=(O.getZ()+21)>>4;z++)held.add(new ChunkPos(x,z));
            must(held.size()==16);
            for(var c:held)level.getChunkSource().addRegionTicket(T,c,2,c,false);
            waitStart=level.getGameTime();lastTime=Long.MIN_VALUE;
            System.out.println("TLC_NAVAL294_HOST_ARMED mode="+mode.name()+" tickets=16");
        }catch(Exception|LinkageError f){disable();}
    }
    private void stopping(ServerStoppingEvent e){if(e.getServer()==server&&scoped)release();}
    private void release(){if(heldReleased)return;heldReleased=true;for(var c:held)level.getChunkSource().removeRegionTicket(T,c,2,c,false);held.clear();}
    private void login(PlayerEvent.PlayerLoggedInEvent e){
        if(scoped&&mode==Mode.PLAYER&&!ready&&e.getEntity() instanceof net.minecraft.server.level.ServerPlayer p)
            p.connection.disconnect(Component.literal("Laboratoire en preparation. Reessayez dans quelques secondes."));
    }
    // In-game reset request only. Never remove/teleport a live rig or player.
    // The local launcher must validate this one-use journal and clean process
    // exit, preserve the old volume, and create a fresh sealed-source clone.
    private void resetClick(PlayerInteractEvent.RightClickBlock e){
        if(!scoped||mode!=Mode.PLAYER||!ready||e.getHand()!=InteractionHand.MAIN_HAND
                ||e.getLevel()!=level||!e.getPos().equals(O.offset(-15,2,2))
                ||!(e.getEntity() instanceof ServerPlayer p))return;
        e.setCanceled(true);e.setCancellationResult(InteractionResult.SUCCESS);
        try{
            must(server.isSameThread()&&server.usesAuthentication()&&!exists(RESET));
            must(level.getBlockState(e.getPos()).equals(signState())&&level.getBlockEntity(e.getPos()) instanceof SignBlockEntity);
            var resetSign=(SignBlockEntity)level.getBlockEntity(e.getPos());must(resetSign.isWaxed());
            for(int i=0;i<4;i++)must(resetSign.getFrontText().getMessage(i,false).getString().equals(SIGNS.get(e.getPos()).get(i))
                    &&resetSign.getBackText().getMessage(i,false).getString().equals(SIGNS.get(e.getPos()).get(i)));
            var players=server.getPlayerList().getPlayers();must(!players.isEmpty()&&players.size()<=4&&players.contains(p));
            boolean quay=true;
            for(var q:players){
                var pos=q.position();
                BlockPos floor=BlockPos.containing(pos.x,pos.y-.10,pos.z);
                quay&=floor.getY()==O.getY()+1&&solid.get(floor)!=null&&solid.get(floor).is(Blocks.SPRUCE_PLANKS)
                    &&level.getBlockState(floor).is(Blocks.SPRUCE_PLANKS)&&q.level()==level&&q.isAlive()&&q.getVehicle()==null&&q.gameMode.getGameModeForPlayer()==GameType.CREATIVE
                    &&pos.x>=O.getX()-15&&pos.x<=O.getX()-9&&pos.z>=O.getZ()-4&&pos.z<=O.getZ()+4
                    &&pos.y>=O.getY()+1.95&&pos.y<=O.getY()+3.10&&q.onGround();
            }
            // No reset while engine or driver is active. No requirement to
            // restore a damaged experimental lab manually: leave and use
            // the launcher's explicit cold reset if this exact guard refuses.
            if(!quay||loaded().size()!=1||loaded().get(0)!=rig||!id.equals(call(rig,"getUniqueId"))||level.getBlockEntity(engine)!=be
                ||(boolean)call(be,"hasDriver")||(boolean)call(be,"isEnabled")
                ||Math.abs(number(be,"getThrottle"))>.001||Math.abs(number(be,"getSteer"))>.001){
                p.displayClientMessage(Component.literal("Reset refuse : tous a pied au quai, moteur eteint."),false);return;
            }
            checkSpawn();
            journal(RESET,"TLC_NAVAL294_PLAYER_RESET_V1\n"+nonce+"\n"+id+"\n");
            ready=false;
            for(var q:players)q.displayClientMessage(Component.literal("Reset du labo : reconnexion apres redemarrage."),false);
            System.out.println("TLC_NAVAL294_RESET_REQUESTED uuid="+id+" players_at_quay="+players.size());
            server.halt(false);
        }catch(Exception|LinkageError failure){
            p.displayClientMessage(Component.literal("Reset non confirme. Quittez le labo et utilisez le lanceur."),false);
        }
    }
    private void disable(){
        Phase previous=phase;phase=Phase.FAILED;ready=false;
        if(scoped&&root!=null)try{if(!exists(DISABLED))journal(DISABLED,"RESTORE REQUIRED\n");}catch(Exception ignored){}
        System.out.println("TLC_NAVAL294_HOST_REFUSED phase="+previous.name());
        if(server!=null)server.halt(false);
    }
    private boolean liveChunks(){for(var c:held)if(level.getChunkSource().getChunkNow(c.x,c.z)==null||!level.getChunkSource().isPositionTicking(c.toLong()))return false;return true;}
    private void readPlan()throws Exception{
        JsonObject plan;
        try(var in=getClass().getResourceAsStream("/tlc294/naval-basin-v0.1-fixture-rle.json")){
            must(in!=null);byte[] data=in.readNBytes(65536);
            must(in.read()==-1&&HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(data)).equals(RLE));
            plan=JsonParser.parseString(new String(data,StandardCharsets.UTF_8)).getAsJsonObject();
        }
        guard=expand(plan,"guard",18060);solid=expand(plan,"solid_stage",2319);water=expand(plan,"water_stage",6003);hull=expand(plan,"boat_stage",58);
        expected=new LinkedHashMap<>(guard);
        for(var part:List.of(solid,water,hull))for(var e:part.entrySet()){
            must(expected.get(e.getKey())!=null&&expected.get(e.getKey()).isAir());expected.put(e.getKey(),e.getValue());
        }
        after=new LinkedHashMap<>(expected);for(var p:hull.keySet())after.put(p,Blocks.AIR.defaultBlockState());
    }
    private Map<BlockPos,BlockState> expand(JsonObject plan,String key,int count){
        var out=new LinkedHashMap<BlockPos,BlockState>();
        for(var item:plan.getAsJsonArray(key)){
            var r=item.getAsJsonArray();int y=r.get(0).getAsInt(),z=r.get(1).getAsInt(),a=r.get(2).getAsInt(),b=r.get(3).getAsInt();
            must(r.size()==5&&y>=-5&&y<=6&&z>=-21&&z<=21&&a>=-17&&b<=17&&a<=b);
            BlockState state=state(r.get(4).getAsString());for(int x=a;x<=b;x++)must(out.put(O.offset(x,y,z),state)==null);
        }
        must(out.size()==count);return out;
    }
    private BlockState state(String expr){
        int i=expr.indexOf('[');ResourceLocation loc=ResourceLocation.parse(i<0?expr:expr.substring(0,i));
        var b=BuiltInRegistries.BLOCK.get(loc);must(loc.equals(BuiltInRegistries.BLOCK.getKey(b)));
        if(i<0)return b.defaultBlockState();
        return switch(expr){
            case "minecraft:water[level=0]"->Blocks.WATER.defaultBlockState();
            case "create:white_seat[waterlogged=false]"->b.defaultBlockState().setValue(BlockStateProperties.WATERLOGGED,false);
            case "create_high_seas:boat_engine[facing=north,powered=false]"->b.defaultBlockState().setValue(BlockStateProperties.HORIZONTAL_FACING,Direction.NORTH).setValue(BlockStateProperties.POWERED,false);
            default->throw new IllegalStateException("NAVAL294_STATE_REFUSED");
        };
    }
    private void place(Map<BlockPos,BlockState> m){
        for(var e:m.entrySet()){
            must(level.hasChunkAt(e.getKey())&&level.getBlockState(e.getKey()).isAir()&&level.getBlockEntity(e.getKey())==null);
            must(level.setBlock(e.getKey(),e.getValue(),3));
        }
    }
    private void check(Map<BlockPos,BlockState> m,boolean signs){
        for(var e:m.entrySet()){
            BlockPos p=e.getKey();BlockState want=e.getValue();
            if(signs&&SIGNS.containsKey(p))want=signState();
            must(level.hasChunkAt(p)&&level.getBlockState(p).equals(want));
            if(signs&&SIGNS.containsKey(p)){
                must(level.getBlockEntity(p) instanceof SignBlockEntity);
                var sign=(SignBlockEntity)level.getBlockEntity(p);
                for(int i=0;i<4;i++)must(sign.getFrontText().getMessage(i,false).getString().equals(SIGNS.get(p).get(i))
                    &&sign.getBackText().getMessage(i,false).getString().equals(SIGNS.get(p).get(i)));
                must(sign.isWaxed());
            }else if(BuiltInRegistries.BLOCK.getKey(want.getBlock()).toString().equals(ENGINE)){
                var b=level.getBlockEntity(p);must(b!=null&&b.getClass().getName().equals("com.maxenonyme.highseas.block.entity.BoatEngineBlockEntity"));
            }else must(level.getBlockEntity(p)==null);
        }
    }
    private BlockState signState(){return Blocks.OAK_SIGN.defaultBlockState().setValue(BlockStateProperties.ROTATION_16,12).setValue(BlockStateProperties.WATERLOGGED,false);}
    private void addSigns(){
        for(var e:SIGNS.entrySet()){
            BlockPos p=e.getKey();must(after.get(p)!=null&&after.get(p).isAir()&&level.getBlockState(p).isAir()
                &&level.getBlockEntity(p)==null&&level.getBlockState(p.below()).is(Blocks.SPRUCE_PLANKS));
            must(level.setBlock(p,signState(),3)&&level.getBlockEntity(p) instanceof SignBlockEntity);
            var b=(SignBlockEntity)level.getBlockEntity(p);var f=b.getFrontText();var back=b.getBackText();
            for(int i=0;i<4;i++){var line=Component.literal(e.getValue().get(i));f=f.setMessage(i,line);back=back.setMessage(i,line);}
            b.setText(f,true);b.setText(back,false);b.setWaxed(true);b.setChanged();
        }
    }
    private void lookupContainer()throws Exception{
        Class<?> base=Class.forName(S+"api.sublevel.SubLevelContainer"),sub=Class.forName(S+"api.sublevel.ServerSubLevelContainer");
        var l=MethodHandles.publicLookup();var get=l.findStatic(base,"getContainer",MethodType.methodType(sub,ServerLevel.class));
        loads=l.findVirtual(base,"getAllSubLevels",MethodType.methodType(List.class));occupancy=l.findVirtual(base,"getOccupancy",MethodType.methodType(BitSet.class));
        var getLevel=l.findVirtual(sub,"getLevel",MethodType.methodType(ServerLevel.class));
        container=invoke(get,level);must(container!=null&&sub.isInstance(container)&&invoke(getLevel,container)==level);
    }
    private static Object invoke(MethodHandle h,Object value){
        try{return h.invoke(value);}
        catch(Throwable e){if(e instanceof VirtualMachineError v)throw v;if(e instanceof ThreadDeath t)throw t;throw new IllegalStateException("NAVAL294_ABI_REFUSED");}
    }
    private List<?> loaded(){return (List<?>)invoke(loads,container);}
    private int occupied(){return ((BitSet)invoke(occupancy,container)).cardinality();}
    private static Object call(Object o,String m){
        try{return o.getClass().getMethod(m).invoke(o);}
        catch(ReflectiveOperationException e){throw new IllegalStateException("NAVAL294_ABI_REFUSED");}
    }
    private static double number(Object o,String m){double n=((Number)call(o,m)).doubleValue();must(Double.isFinite(n));return n;}
    private Pose pose(){Object p=call(call(rig,"logicalPose"),"position");return new Pose(number(p,"x"),number(p,"y"),number(p,"z"));}
    private void assemble()throws Exception{
        must(loaded().isEmpty()&&occupied()==0);check(expected,false);
        for(int x=-9;x<=-5;x++)for(int y=3;y<=4;y++)for(int z=-3;z<=4;z++){
            var p=O.offset(x,y,z);must(level.getFluidState(p).isEmpty()&&(hull.containsKey(p)?level.getBlockState(p).equals(hull.get(p)):level.getBlockState(p).isAir()));
        }
        Class<?> intf=Class.forName(S+"companion.math.BoundingBox3ic");
        Object box=Class.forName(S+"companion.math.BoundingBox3i").getConstructor(int.class,int.class,int.class,int.class,int.class,int.class)
            .newInstance(ANCHOR.getX(),ANCHOR.getY(),ANCHOR.getZ(),ANCHOR.getX()+4,ANCHOR.getY()+1,ANCHOR.getZ()+7);
        rig=Class.forName(S+"api.SubLevelAssemblyHelper").getMethod("assembleBlocks",ServerLevel.class,BlockPos.class,Iterable.class,intf)
            .invoke(null,level,ANCHOR,new ArrayList<>(hull.keySet()),box);
        must(rig!=null&&rig.getClass().getName().equals(S+"sublevel.ServerSubLevel"));
        id=(UUID)call(rig,"getUniqueId");must(id!=null&&!id.equals(new UUID(0,0)));bindRig();check(after,false);checkRig(0,false);
        initial=pose();System.out.println("TLC_NAVAL294_HOST_ASSEMBLY hull=58 seats=3 engine=1 source_empty=58");
    }
    private void bindRig(){
        must(loaded().size()==1&&loaded().get(0)==rig&&occupied()==1&&id.equals(call(rig,"getUniqueId"))&&call(rig,"getLevel")==level&&!(boolean)call(rig,"isRemoved"));
        center=(BlockPos)call(call(rig,"getPlot"),"getCenterBlock");must(!center.equals(ANCHOR));
        engine=center.offset(O.offset(-7,4,4).subtract(ANCHOR));be=level.getBlockEntity(engine);
        must(be!=null&&be.getClass().getName().equals("com.maxenonyme.highseas.block.entity.BoatEngineBlockEntity"));
    }
    private void checkRig(int coal,boolean parked){
        must(loaded().size()==1&&loaded().get(0)==rig&&occupied()==1&&id.equals(call(rig,"getUniqueId"))&&call(rig,"getLevel")==level
            &&!(boolean)call(rig,"isRemoved")&&center.equals(call(call(rig,"getPlot"),"getCenterBlock"))&&level.getBlockEntity(engine)==be);
        int seats=0,engines=0;
        for(var e:hull.entrySet()){
            var p=center.offset(e.getKey().subtract(ANCHOR));var observed=level.getBlockState(p);must(observed.equals(e.getValue()));
            String key=BuiltInRegistries.BLOCK.getKey(observed.getBlock()).toString();
            if(key.equals(SEAT))seats++;
            if(!key.equals(ENGINE))must(level.getBlockEntity(p)==null);
            if(key.equals(ENGINE)){
                engines++;var f=(SimpleContainer)call(be,"getFuelSlot");
                must(f.getContainerSize()==1&&(coal==0?f.isEmpty():f.getItem(0).is(Items.COAL)&&f.getItem(0).getCount()==coal)
                    &&!(boolean)call(be,"hasDriver")&&!(boolean)call(be,"hasFuel")&&Math.abs(number(be,"getThrottle"))<=0.001&&Math.abs(number(be,"getSteer"))<=0.001);
                if(parked)must(!(boolean)call(be,"isEnabled")&&number(be,"getThrottleCap")==2);
            }
        }
        must(seats==3&&engines==1);
    }
    private Vec3 checkBerth()throws Exception{
        Vec3 a=(Vec3)be.getClass().getMethod("helmAnchor",BlockPos.class,Direction.class).invoke(null,engine,Direction.NORTH);
        must(Math.abs(a.x-(engine.getX()+0.1875))<=1e-6&&Math.abs(a.y-engine.getY())<=1e-6&&Math.abs(a.z-(engine.getZ()-1.25))<=1e-6);
        AABB seat=new AABB(a.x-.25,a.y+.3,a.z-.25,a.x+.25,a.y+1.5,a.z+.25);
        must(level.noBlockCollision(null,seat)&&!level.noBlockCollision(null,seat.move(0,-1,0)));
        BlockPos foot=center.offset(O.offset(-9,3,0).subtract(ANCHOR));Vec3 local=new Vec3(foot.getX()+.5,foot.getY()+1.01,foot.getZ()+.5);
        must(level.getBlockState(foot).is(Blocks.SPRUCE_PLANKS)&&level.noBlockCollision(null,body(local)));
        Object p=call(rig,"logicalPose");
        Vec3 world=(Vec3)p.getClass().getMethod("transformPosition",Vec3.class).invoke(p,local);
        BlockPos dock=O.offset(-10,1,0);Vec3 standing=new Vec3(dock.getX()+.5,dock.getY()+1.01,dock.getZ()+.5);
        must(level.getBlockState(dock).is(Blocks.SPRUCE_PLANKS)&&level.noBlockCollision(null,body(standing))
            &&Double.isFinite(world.x)&&Double.isFinite(world.y)&&Double.isFinite(world.z)
            &&Math.hypot(world.x-standing.x,world.z-standing.z)<=1.75&&Math.abs(world.y-standing.y)<=1);
        for(int x=-14;x<=-10;x++){
            BlockPos q=O.offset(x,1,0);Vec3 walk=new Vec3(q.getX()+.5,q.getY()+1.01,q.getZ()+.5);
            must(level.getBlockState(q).is(Blocks.SPRUCE_PLANKS)&&level.noBlockCollision(null,body(walk))&&level.getFluidState(q.above()).isEmpty());
        }
        return world;
    }
    private static AABB body(Vec3 p){return new AABB(p.x-.25,p.y,p.z-.25,p.x+.25,p.y+1.8,p.z+.25);}
    private void stock()throws Exception{
        berth=checkBerth();
        if((boolean)call(be,"isEnabled"))call(be,"toggleEnabled");
        be.getClass().getMethod("setThrottleCap",int.class).invoke(be,2);
        var f=(SimpleContainer)call(be,"getFuelSlot");must(f.getContainerSize()==1&&f.isEmpty());
        f.setItem(0,new ItemStack(Items.COAL,8));be.setChanged();checkRig(8,true);
        addSigns();check(after,true);level.getGameRules().getRule(GameRules.RULE_SPAWN_RADIUS).set(0,server);
        level.getGameRules().getRule(GameRules.RULE_DOMOBSPAWNING).set(false,server);
        level.setDefaultSpawnPos(SPAWN,0);stocked=pose();System.out.println("TLC_NAVAL294_HOST_STOCK coal=8 cap=2 disabled=1");
    }
    private void checkSpawn(){
        must(level.getSharedSpawnPos().equals(SPAWN)&&level.getGameRules().getInt(GameRules.RULE_SPAWN_RADIUS)==0&&!level.getGameRules().getBoolean(GameRules.RULE_DOMOBSPAWNING));
    }
    private void save()throws Exception{must(server.saveEverything(true,true,true));IOUtilities.waitUntilIOWorkerComplete();}
    private void tick(ServerTickEvent.Post e){
        if(!scoped||server!=e.getServer()||phase==Phase.FAILED||phase==Phase.READY)return;
        try{
            long now=level.getGameTime();must(lastTime==Long.MIN_VALUE?(now>=waitStart&&now<=waitStart+1):now==lastTime+1);lastTime=now;noActors();
            if(phase==Phase.WAIT){
                if(!liveChunks()||(mode!=Mode.SEED&&loaded().isEmpty())){must(now-waitStart<=200);return;}
                if(mode==Mode.SEED){
                    must(loaded().isEmpty()&&occupied()==0);
                    check(guard,false);for(var p:guard.keySet())must(level.getBlockEntity(p)==null);
                    place(solid);check(solid,false);place(water);check(water,false);place(hull);check(expected,false);
                    start=now;phase=Phase.INSTALLED;
                    System.out.println("TLC_NAVAL294_HOST_INSTALL guard=18060 solids=2319 waters=6003 hull=58");
                }else{
                    must(loaded().size()==1);rig=loaded().get(0);bindRig();check(after,true);checkRig(8,true);
                    checkSpawn();berth=checkBerth();stocked=pose();must(stocked.near(saved,.5,.25));
                    start=now;phase=Phase.VERIFY;
                }
                return;
            }
            must(liveChunks());long t=now-start;
            if(phase==Phase.INSTALLED){if(t<20)return;must(t==20);assemble();phase=Phase.ASSEMBLED;return;}
            if(phase==Phase.ASSEMBLED){
                checkRig(0,false);Pose p=pose();must(Math.abs(p.x-initial.x)<=2&&Math.abs(p.z-initial.z)<=2&&p.y>O.getY()-4&&p.y<O.getY()+6);
                if(t==120)steady=p;
                if(t>=120){samples++;must(steady!=null&&p.near(steady,.5,.25));}
                if(t==200){
                    check(after,false);must(samples==81&&initial.y-p.y>=1.5&&p.y>=O.getY()-1&&p.y<=O.getY()+1.5);
                    stock();phase=Phase.STOCKED;
                }
                return;
            }
            if(phase==Phase.STOCKED||phase==Phase.VERIFY){
                checkRig(8,true);Pose p=pose();must(p.near(stocked,.5,.25));verifySamples++;
                if(verifySamples==20){
                    check(after,true);checkSpawn();must(checkBerth().distanceTo(berth)<=.5);
                    if(mode==Mode.SEED){
                        save();journal(PROOF,"TLC_NAVAL294_SEED_PROOF_V1\n"+nonce+"\n"+id+"\n"+String.format(Locale.ROOT,"%.5f,%.5f,%.5f%n",p.x,p.y,p.z));
                        System.out.println("TLC_NAVAL294_SEED_PASS uuid="+id+" hull=58 seats=3 signs=3 coal=8 cap=2 disabled=1 idle=20 players=0");
                        phase=Phase.READY;release();server.halt(false);
                    }else if(mode==Mode.COLD){
                        must(p.near(saved,.5,.25));save();journal(COLD_DONE,"TLC_NAVAL294_COLD_PASS\n"+nonce+"\n"+id+"\n");
                        System.out.println("TLC_NAVAL294_COLD_PASS uuid="+id+" idle=20 players=0");
                        phase=Phase.READY;release();server.halt(false);
                    }else{
                        must(p.near(saved,.5,.25));ready=true;phase=Phase.READY;release();
                        System.out.println("TLC_NAVAL294_PLAYER_READY uuid="+id+" players=0");
                    }
                }
            }
        }catch(Exception|LinkageError f){disable();}
    }
}
