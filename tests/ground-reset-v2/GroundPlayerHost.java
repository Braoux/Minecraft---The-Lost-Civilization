package fr.tlc.playlab;

import java.nio.file.*;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.network.chat.Component;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.ChestBlockEntity;
import net.minecraft.world.level.block.entity.SignBlockEntity;
import net.minecraft.world.level.block.entity.SignText;
import net.minecraft.world.level.levelgen.FlatLevelSource;
import net.minecraft.world.level.storage.LevelResource;
import net.neoforged.fml.ModList;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.server.ServerStartedEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;

/** Separate local player host. No author or cold QA mod in the release. */
@Mod("tlc_ground_player_host")
public final class GroundPlayerHost {
    // Requires explicit later independent review/release, not a property alone.
    private static final boolean ACTIVATION_REVIEWED=false;
    private static final String P="tlc.playerlab.ground289.";
    private static final String SEED_SHA256="7ea7ef01c202cd5e6d89723a2768d10698e4e81a62ed57b6f5f695dddf2923d0";
    private static final BlockPos CHEST=new BlockPos(20,-58,34), GUIDE=new BlockPos(20,-58,36),
            RESET=new BlockPos(20,-58,49);
    private DedicatedServer server;
    private ServerLevel level;
    private Path control;
    private UUID expected,pending;
    private String archivePin,generationNonce;
    private long confirmUntil,pendingTick;
    private int idleTicks,startupTicks,smokeTicks;
    private String idleStep="scope",idleReason="unknown";
    private int idleAttempts,maxIdleStreak,horizontalSpeedMm=-1,verticalSpeedMm=-1,angularMilli=-1,horizontalMm=-1,verticalMm=-1,angleMilli=-1,windowHorizontalMm=-1,windowVerticalMm=-1,windowAngleMilli=-1;
    private static int metric(double value){
        return Double.isFinite(value)&&value>=0?(int)Math.min(999999,Math.round(value*1000)):-1;
    }
    private void idleDiagnostic(){
        System.out.println("TLC_GROUND_PLAYER_IDLE_DIAG step="+idleStep+" reason="+idleReason
            +" attempts="+Math.min(idleAttempts,241)+" streak="+Math.min(idleTicks,20)+" max_streak="+Math.min(maxIdleStreak,20)
            +" horizontal_speed_mm_s="+horizontalSpeedMm+" vertical_speed_mm_s="+verticalSpeedMm+" angular_millirad_s="+angularMilli
            +" horizontal_mm="+horizontalMm+" vertical_mm="+verticalMm+" angle_millirad="+angleMilli
            +" window_horizontal_mm="+windowHorizontalMm+" window_vertical_mm="+windowVerticalMm+" window_angle_millirad="+windowAngleMilli);
    }
    private final boolean smoke="smoke".equals(System.getProperty(P+"mode"));
    private boolean scoped,initialized;
    private final java.util.ArrayList<double[]> positions=new java.util.ArrayList<>(),orientations=new java.util.ArrayList<>();
    private void clearIdle(){idleTicks=0;pending=null;positions.clear();orientations.clear();}
    private void remember(double[] pos,double[] quat){
        if(positions.size()==20){positions.removeFirst();orientations.removeFirst();}
        positions.add(pos);orientations.add(quat);
    }
    private boolean ready, stopping;
    private static void need(boolean yes){if(!yes)throw new IllegalStateException("guard refused");}
    public GroundPlayerHost(){
        if(!ACTIVATION_REVIEWED||!Boolean.getBoolean(P+"armed")||
           !(smoke||"player".equals(System.getProperty(P+"mode"))))throw new IllegalStateException("ground player host is not released");
        {
            NeoForge.EVENT_BUS.addListener(this::start);
            NeoForge.EVENT_BUS.addListener(this::tick);
            NeoForge.EVENT_BUS.addListener(this::login);
            NeoForge.EVENT_BUS.addListener(this::click);
        }
    }
    private static Object call(Object o,String m)throws ReflectiveOperationException{return o.getClass().getMethod(m).invoke(o);}
    private static double number(Object o,String m)throws ReflectiveOperationException{return ((Number)call(o,m)).doubleValue();}
    private static String hex(byte[] b)throws Exception{return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));}
    private static boolean mod(String id,String version){return ModList.get().getModContainerById(id).map(v->v.getModInfo().getVersion().toString().equals(version)).orElse(false);}
    private void scope(){
        var props=server.getProperties();var list=server.getPlayerList();
        need(server.isSameThread()&&server.usesAuthentication()&&props.levelName.equals("tlc-ground-station-289")
            &&props.serverIp.equals(smoke?"127.0.0.1":"0.0.0.0")&&server.getLocalIp().equals(smoke?"127.0.0.1":"0.0.0.0")&&props.serverPort==(smoke?0:25565)
            &&(smoke||server.getPort()==25565)&&!props.enableQuery&&!props.enableRcon
            &&(!smoke||!props.enableStatus&&!props.enableJmxMonitoring)
            &&props.enforceWhitelist&&list.isUsingWhitelist()&&list.getOps().getUserList().length==0
            &&(smoke?list.getWhiteListNames().length==0&&list.getPlayerCount()==0&&level.players().isEmpty():
                list.getWhiteListNames().length>=1&&list.getWhiteListNames().length<=4&&list.getPlayerCount()<=4)
            &&props.maxPlayers==(smoke?1:4)&&props.forceGameMode&&props.gamemode==net.minecraft.world.level.GameType.ADVENTURE&&level.getSeed()==2892026L&&level.getChunkSource().getGenerator() instanceof FlatLevelSource
            &&level.dimension().location().toString().equals("minecraft:overworld")
            &&mod("minecraft","1.21.1")&&mod("neoforge","21.1.268")&&mod("create","6.0.10")
            &&mod("sable","2.0.6")&&mod("aeronautics_bundled","1.3.3")
            &&!ModList.get().isLoaded("tlc_ground_station_prepare")&&!ModList.get().isLoaded("tlc_ground_station_cold")
            &&!ModList.get().isLoaded("tlc_gametest"));
    }
    private boolean auth(ServerPlayer p){
        var list=server.getPlayerList();
        return p.level()==level&&list.getPlayer(p.getUUID())==p&&list.getWhiteList().isWhiteListed(p.getGameProfile())
            &&p.isAlive()&&!p.isSpectator()&&p.gameMode.getGameModeForPlayer()==net.minecraft.world.level.GameType.ADVENTURE;
    }
    private static Path canonicalProperty(String key)throws Exception{
        Path p=Path.of(System.getProperty(P+key,""));
        need(p.isAbsolute()&&p.equals(p.normalize())&&p.equals(p.toRealPath()));
        return p;
    }
    private Object body()throws ReflectiveOperationException{
        var c=GroundWitness.container(level);
        var bodies=c.bodies();need(bodies.size()==1&&c.occupied().cardinality()==1);
        Object b=bodies.get(0);need(expected.equals(call(b,"getUniqueId"))&&call(b,"getLevel")==level);
        return b;
    }
    private static BlockPos center(Object b)throws ReflectiveOperationException{return (BlockPos)call(call(b,"getPlot"),"getCenterBlock");}
    private void exactSign(BlockPos p,String... expected){
        var be=level.getBlockEntity(p);need(be instanceof SignBlockEntity);
        var s=(SignBlockEntity)be;
        for(int i=0;i<4;i++)need(s.getFrontText().getMessage(i,false).getString().equals(expected[i]));
    }
    private void updateSign(BlockPos p,String... rows){
        var s=(SignBlockEntity)level.getBlockEntity(p);var text=new SignText();
        for(int i=0;i<4;i++)text=text.setMessage(i,Component.literal(rows[i]));
        s.setText(text,true);s.setChanged();
    }
    private void start(ServerStartedEvent e){
        if(!(e.getServer() instanceof DedicatedServer ds))throw new IllegalStateException("dedicated required");
        server=ds;level=ds.overworld();
        try{
            scope();need(server.getPlayerList().getPlayerCount()==0);
            Path world=canonicalProperty("root");control=canonicalProperty("control");
            need(world.equals(server.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize())
                 &&world.getFileName().toString().equals("tlc-ground-station-289")&&!control.startsWith(world)&&!world.startsWith(control)
                 &&control.getParent().equals(world.getParent())&&control.getFileName().toString().equals("control"));
            String generation=world.getParent().getFileName().toString();
            need(generation.matches("tlc-ground-station-289-[a-f0-9]{32}"));generationNonce=generation.substring(generation.length()-32);
            Path receipt=control.resolve("sealed-seed.txt");
            need(receipt.equals(receipt.toRealPath())&&Files.isRegularFile(receipt)&&Files.size(receipt)<=512);
            byte[] raw=Files.readAllBytes(receipt);
            String pin=System.getProperty(P+"receiptSha256","");need(pin.matches("[0-9a-f]{64}")&&hex(raw).equals(pin));
            archivePin=System.getProperty(P+"archiveSha256","");need(archivePin.equals(SEED_SHA256));
            expected=UUID.fromString(System.getProperty(P+"uuid",""));
            need(new String(raw,StandardCharsets.US_ASCII).equals("schema=1\narchive_sha256="+archivePin+"\nuuid="+expected+"\n"));
            // Same host bytes for closed smoke and actual player mode.
            // Player mode requires separate externally pinned same-path Docker evidence.
            if(!smoke){
                Path proof=control.resolve("player-qualification.txt");
                need(proof.equals(proof.toRealPath())&&Files.isRegularFile(proof)&&Files.size(proof)<=512);
                byte[] evidence=Files.readAllBytes(proof);
                String evidencePin=System.getProperty(P+"qualificationSha256",""), hostPin=System.getProperty(P+"hostJarSha256","");
                need(evidencePin.matches("[0-9a-f]{64}")&&hostPin.matches("[0-9a-f]{64}")&&hex(evidence).equals(evidencePin));
                need(new String(evidence,StandardCharsets.US_ASCII).equals("schema=1\narchive_sha256="+archivePin+"\nhost_jar_sha256="+hostPin+"\nsmoke=1\nsame_path_docker=1\n"));
            }
            scoped=true;
        }catch(Exception ex){stopping=true;System.out.println("TLC_GROUND_PLAYER_HOST refused stage=scope_or_seed_receipt");server.halt(false);}
    }
    private void initialize()throws Exception{
        scope();need(server.getPlayerList().getPlayerCount()==0);
        // Trusted launcher provided fresh verified closed clone; never bless its provenance ourselves.
        GroundWitness.verify(level,center(body()));
        exactSign(GUIDE,"VEHICULE","Monte au poste","Frein avant depart","Relache puis dirige");
        exactSign(RESET,"RETOUR A PIED","Freine puis sors","Retour a pied","Reset hors ligne");
        need(level.getBlockState(CHEST).isAir()&&level.getBlockState(CHEST.below()).is(Blocks.STONE));
        Files.createFile(control.resolve("player-init.started"));
        need(level.setBlock(CHEST,Blocks.CHEST.defaultBlockState(),3));
        var be=level.getBlockEntity(CHEST);need(be instanceof ChestBlockEntity);
        var chest=(ChestBlockEntity)be;need(chest.isEmpty());
        chest.setItem(0,new ItemStack(Items.COAL,8));chest.setChanged();
        need(ItemStack.matches(chest.getItem(0),new ItemStack(Items.COAL,8)));
        updateSign(GUIDE,"CHARBON AU COFFRE","Frein serre","Monte au siege","Charge 1 charbon");
        updateSign(RESET,"RESET VEHICULE","Freine puis sors","Accroupi + clic","Confirme 2e clic");
        level.setDefaultSpawnPos(new BlockPos(20,-58,32),0.0f);
        initialized=true;
    }
    private static void say(ServerPlayer p,String text){p.sendSystemMessage(Component.literal(text));}
    private void login(PlayerEvent.PlayerLoggedInEvent e){
        if(!(e.getEntity() instanceof ServerPlayer p))return;
        pending=null;
        if(smoke||!ready||stopping){p.connection.disconnect(Component.literal("Laboratoire non pret."));return;}
        try{
            scope();
            if(!auth(p)){p.connection.disconnect(Component.literal("Acces laboratoire refuse."));return;}
            say(p,"Charbon au coffre. Freine, monte, charge un charbon; relache puis dirige.");
        }catch(Exception ex){p.connection.disconnect(Component.literal("Acces laboratoire refuse."));}
    }
    private boolean safePeople(){
        for(ServerPlayer p:server.getPlayerList().getPlayers()){
            if(!auth(p)||!Double.isFinite(p.getX())||!Double.isFinite(p.getY())||!Double.isFinite(p.getZ())||p.getVehicle()!=null||p.isPassenger()||p.getX()<18||p.getX()>21.9
                 ||p.getZ()<32||p.getZ()>51.9||p.getY()<-58||p.getY()>-55)return false;
        }
        return true;
    }
    private boolean idle(boolean tickSample)throws ReflectiveOperationException{
        idleAttempts=Math.min(241,idleAttempts+1);
        horizontalSpeedMm=verticalSpeedMm=angularMilli=horizontalMm=verticalMm=angleMilli=windowHorizontalMm=windowVerticalMm=windowAngleMilli=-1;
        idleReason="abi";idleStep="body";Object b=body();BlockPos o=center(b);
        idleStep="brake";
        for(int x:new int[]{0,2})for(int z:new int[]{-2,2})
            if(level.getSignal(o.offset(x,1,z),Direction.UP)!=15){idleReason="brake";return false;}
        idleStep="bounds";Object box=call(b,"boundingBox");
        double minX=number(box,"minX"),maxX=number(box,"maxX"),minY=number(box,"minY"),maxY=number(box,"maxY"),
            minZ=number(box,"minZ"),maxZ=number(box,"maxZ");
        for(double n:new double[]{minX,maxX,minY,maxY,minZ,maxZ})if(!Double.isFinite(n)){idleReason="nonfinite";return false;}
        if(minX< -16||maxX>16||minZ< -46||maxZ>46||minY< -60||maxY> -49
           ||minX>=maxX||minY>=maxY||minZ>=maxZ||maxX-minX>12||maxY-minY>12||maxZ-minZ>12){idleReason="bounds";return false;}
        idleStep="handle";Class<?> handleType=Class.forName("dev.ryanhcode.sable.api.physics.handle.RigidBodyHandle");
        Object h=handleType.getMethod("of",Class.forName("dev.ryanhcode.sable.sublevel.ServerSubLevel")).invoke(null,b);
        need(h!=null&&Boolean.TRUE.equals(handleType.getMethod("isValid").invoke(h)));
        idleStep="linear";Class<?> vect=Class.forName("org.joml.Vector3d");
        Object v=handleType.getMethod("getLinearVelocity",vect).invoke(h,vect.getConstructor().newInstance());
        double[] velocity={number(v,"x"),number(v,"y"),number(v,"z")};
        if(!GroundIdle.finite(velocity,3)){idleReason="nonfinite";return false;}
        horizontalSpeedMm=metric(Math.hypot(velocity[0],velocity[2]));
        verticalSpeedMm=metric(Math.abs(velocity[1]));
        idleStep="angular";Object w=handleType.getMethod("getAngularVelocity",vect).invoke(h,vect.getConstructor().newInstance());
        double omega2=0;for(String axis:List.of("x","y","z")){double n=number(w,axis);if(!Double.isFinite(n)){idleReason="nonfinite";return false;}omega2+=n*n;}
        angularMilli=metric(Math.sqrt(omega2));
        idleStep="pose";Object pose=call(b,"logicalPose"), p=call(pose,"position"), q=call(pose,"orientation");
        double[] pos={number(p,"x"),number(p,"y"),number(p,"z")};
        double[] quat={number(q,"x"),number(q,"y"),number(q,"z"),number(q,"w")};
        if(!positions.isEmpty()&&GroundIdle.finite(pos,3)){
            double[] priorPosition=positions.getLast();
            horizontalMm=metric(Math.hypot(pos[0]-priorPosition[0],pos[2]-priorPosition[2]));
            verticalMm=metric(Math.abs(pos[1]-priorPosition[1]));
            angleMilli=metric(GroundIdle.angle(orientations.getLast(),quat));
        }
        double[] window=GroundIdle.excursion(positions,orientations,pos,quat);
        windowHorizontalMm=metric(window[0]);windowVerticalMm=metric(window[1]);windowAngleMilli=metric(window[2]);
        idleStep="sample";idleReason=GroundIdle.reason(velocity,omega2,positions,orientations,pos,quat);
        if(!idleReason.equals("stable")&&!idleReason.equals("first_sample"))return false;
        idleStep="people";if(!safePeople()){idleReason="people";return false;}
        if(tickSample)remember(pos,GroundIdle.normalize(quat));
        return idleReason.equals("stable");
    }
    private void tick(ServerTickEvent.Post e){
        if(stopping||!scoped)return;
        if(!initialized){
            if(++startupTicks==100)try{initialize();}catch(Exception ex){
                stopping=true;System.out.println("TLC_GROUND_PLAYER_HOST refused stage=initialize");server.halt(false);
            }
            return;
        }
        try{
            idleStep="scope";idleReason="abi";scope();
            if(idle(true))idleTicks=Math.min(20,idleTicks+1);else if(idleReason.equals("first_sample")){idleTicks=0;pending=null;}else clearIdle();
            maxIdleStreak=Math.max(maxIdleStreak,idleTicks);
            if(pending!=null&&(server.getPlayerList().getPlayer(pending)==null||System.nanoTime()>confirmUntil))pending=null;
            if(!ready){
                if(idleTicks>=20){
                    idleStep="ready_body";idleReason="abi";GroundWitness.verify(level,center(body()));
                    idleStep="ready_signs";exactSign(GUIDE,"CHARBON AU COFFRE","Frein serre","Monte au siege","Charge 1 charbon");
                    exactSign(RESET,"RESET VEHICULE","Freine puis sors","Accroupi + clic","Confirme 2e clic");
                    idleStep="ready_chest";var be=level.getBlockEntity(CHEST);need(be instanceof ChestBlockEntity);
                    var chest=(ChestBlockEntity)be;
                    need(ItemStack.matches(chest.getItem(0),new ItemStack(Items.COAL,8)));
                    for(int i=1;i<chest.getContainerSize();i++)need(chest.getItem(i).isEmpty());
                    idleStep="ready_spawn";need(level.getSharedSpawnPos().equals(new BlockPos(20,-58,32)));
                    idleStep="ready_marker";Files.createFile(control.resolve("player-init.ready"));
                    if(smoke){
                        Files.createFile(control.resolve("closed-smoke.ready"));
                        stopping=true;
                        System.out.println("TLC_GROUND_PLAYER_HOST_READY mode=smoke coal=8 stable_ticks=20 player=0 author=0");
                        server.halt(false);
                    }else{
                        ready=true;
                        System.out.println("TLC_GROUND_PLAYER_HOST_READY mode=player coal=8 stable_ticks=20 player=0 author=0");
                    }
                }else if(++smokeTicks>=240){
                    throw new IllegalStateException("idle startup refused");
                }
            }
        }catch(Exception ex){
            if(!ready){idleDiagnostic();stopping=true;System.out.println("TLC_GROUND_PLAYER_HOST refused stage=idle");server.halt(false);}
            clearIdle();
        }
    }
    private void click(PlayerInteractEvent.RightClickBlock e){
        if(!(e.getEntity() instanceof ServerPlayer p)||p.level()!=level||!e.getPos().equals(RESET))return;
        e.setCanceled(true);e.setCancellationResult(InteractionResult.SUCCESS);
        if(smoke||!ready||stopping||e.getHand()!=InteractionHand.MAIN_HAND||!p.isShiftKeyDown()||!p.getMainHandItem().isEmpty())return;
        try{
            scope();need(auth(p)&&p.distanceToSqr(20.5,-57.5,49.5)<=16);
            if(server.getPlayerList().getPlayerCount()!=1){pending=null;say(p,"Reset automatique reserve a un seul joueur connecte.");return;}
            exactSign(RESET,"RESET VEHICULE","Freine puis sors","Accroupi + clic","Confirme 2e clic");
            if(idleTicks<20||!idle(false)){clearIdle();say(p,"Reset refuse : freine et faites tous retour au panneau.");return;}
            if(!p.getUUID().equals(pending)||System.nanoTime()>confirmUntil){
                pending=p.getUUID();pendingTick=level.getGameTime();confirmUntil=System.nanoTime()+10_000_000_000L;say(p,"Reset : confirme par un 2e clic accroupi sous 10 secondes.");return;
            }
            if(level.getGameTime()<=pendingTick)return; // same-tick duplicate cannot commit
            // Launcher handles only a clean-stop request. No world deletion,
            // teleport, commands, or direct modification of the old save.
            String request="schema=2\narchive_sha256="+archivePin+"\nuuid="+expected+"\nnonce="+generationNonce+"\n";
            Path requestPath=control.resolve("reset.request");
            Files.writeString(requestPath,request,StandardCharsets.US_ASCII,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS);
            try(var f=FileChannel.open(requestPath,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS)){f.force(true);}
            try(var f=FileChannel.open(control,StandardOpenOption.READ)){f.force(true);}
            // Emitted only after the durable exact request, before clean stop.
            System.out.println("TLC_GROUND_RESET_V2_COMMITTED");
            stopping=true;ready=false;pending=null;
            say(p,"Reset demande. Le serveur va s'arreter proprement.");
            server.halt(false);
        }catch(Exception ex){pending=null;say(p,"Reset refuse. Aucun monde n'a ete remplace.");}
    }
}
