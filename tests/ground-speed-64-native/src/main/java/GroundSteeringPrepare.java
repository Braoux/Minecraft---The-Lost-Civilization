package fr.tlc.playlab;

import java.nio.file.*;
import java.util.*;
import net.minecraft.commands.arguments.blocks.BlockStateParser;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.Registries;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.levelgen.FlatLevelSource;
import net.minecraft.world.level.storage.LevelResource;
import net.minecraft.world.phys.AABB;
import net.neoforged.fml.ModList;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.server.ServerStartedEvent;
import net.neoforged.neoforge.event.server.ServerStoppingEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/** Optional authoring-only native host. Never install in a player pack. */
@Mod("tlc_ground_speed_f")
public final class GroundSteeringPrepare {
    private static final String WORLD="tlc-ground-speed-f-289", P="tlc.qa.ground289.speedf.";
    private static final boolean ACTIVATION=false;
    private static final long SEED=2892026L;
    private static final int FLOOR=-59;
    private static final BlockPos ANCHOR=new BlockPos(-1,FLOOR+1,34);
    private static final String SABLE="dev.ryanhcode.sable.";
    private static final String OFFROAD="dev.ryanhcode.offroad.";
    private static final String LINK="com.simibubi.create.content.redstone.link.";
    private DedicatedServer server;
    private ServerLevel level;
    private Object body;
    private BlockPos mapped;
    private int phase,ticks;
    private String step="scope";
    private boolean terminal;
    private Path root;
    private GroundMotionProbe probe;
    private final Set<Long> ownedTrack=new LinkedHashSet<>();
    private boolean ticketAttempt,initialScope;
    static void need(boolean yes){if(!yes)throw new IllegalStateException("guard refused");}
    public GroundSteeringPrepare(){
        if(ACTIVATION&&Boolean.getBoolean(P+"armed")){
            NeoForge.EVENT_BUS.addListener(this::start);
            NeoForge.EVENT_BUS.addListener(this::tick);
            NeoForge.EVENT_BUS.addListener(this::stopping);
        }
    }
    private static boolean mod(String id,String version){
        return ModList.get().getModContainerById(id).map(v->v.getModInfo().getVersion().toString().equals(version)).orElse(false);
    }
    private void scope(){
        var props=server.getProperties(); var players=server.getPlayerList();
        need(server.isSameThread()&&server.usesAuthentication()&&WORLD.equals(props.levelName)
                &&props.onlineMode&&props.enforceSecureProfile&&"127.0.0.1".equals(props.serverIp)
                &&"127.0.0.1".equals(server.getLocalIp())&&props.serverPort==0
                &&!props.enableRcon&&!props.enableQuery&&!props.enableStatus&&!props.enableJmxMonitoring
                &&props.enforceWhitelist&&players.isUsingWhitelist()&&players.getOps().getUserList().length==0
                &&players.getWhiteListNames().length==0&&players.getPlayerCount()==0&&level.players().isEmpty()
                &&exactTrack()&&props.maxPlayers==1&&level.getSeed()==SEED&&level.dimension().location().toString().equals("minecraft:overworld")
                &&level.getChunkSource().getGenerator() instanceof FlatLevelSource
                &&mod("minecraft","1.21.1")&&mod("neoforge","21.1.268")&&mod("create","6.0.10")
                &&mod("sable","2.0.6")&&mod("aeronautics_bundled","1.3.3")
                &&!ModList.get().isLoaded("tlc_gametest")&&!ModList.get().isLoaded("tlc_unified_player_host")
                &&!ModList.get().isLoaded("tlc_unified_core_proof")&&!ModList.get().isLoaded("tlc_atlas")
                &&!ModList.get().isLoaded("tlc_expedition"));
    }
    private static Object call(Object o,String m)throws ReflectiveOperationException{return o.getClass().getMethod(m).invoke(o);}
    private GroundWitness.Container container(){return GroundWitness.container(level);}
    private int bodies(){return container().bodies().size();}
    private void start(ServerStartedEvent e){
        if(!(e.getServer() instanceof DedicatedServer ds))throw new IllegalStateException("dedicated required");
        server=ds;level=ds.overworld();
        try{
            scope();
            root=server.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize();
            Path expected=Path.of(System.getProperty(P+"root",""));
            need(expected.isAbsolute()&&expected.equals(expected.normalize())&&root.equals(expected)
                 &&root.getFileName().toString().equals(WORLD)&&root.equals(root.toRealPath()));
            need(level.getForcedChunks().isEmpty()&&ownedTrack.isEmpty()&&bodies()==0&&container().occupied().isEmpty());
            initialScope=true;
            step="fresh_marker";Files.createFile(root.resolve(".tlc-ground-speed-f-started"));
            step="track_tickets";forceTrack();
            step="pristine_volume";
            // Fixed disposable geometry. Refuse all existing non-air cells and any entity.
            need(level.getEntitiesOfClass(net.minecraft.world.entity.Entity.class,new AABB(-22,FLOOR,-52,23,FLOOR+10,53)).isEmpty());
            for(int x=-22;x<=22;x++)for(int z=-52;z<=52;z++)for(int y=FLOOR;y<=FLOOR+9;y++)
                need(level.getBlockState(new BlockPos(x,y,z)).isAir());
            step="registry_states";Map<GroundPlan.Cell,BlockState> decoded=new LinkedHashMap<>();
            for(var c:GroundPlan.CELLS){
                BlockState state=BlockStateParser.parseForBlock(level.holderLookup(Registries.BLOCK),c.state(),false).blockState();
                need(!state.isAir());decoded.put(c,state);
            }
            need(decoded.size()==53);
            step="floor";for(int x=-22;x<=22;x++)for(int z=-52;z<=52;z++)need(level.setBlock(new BlockPos(x,FLOOR,z),Blocks.STONE.defaultBlockState(),3));
            for(int x=-22;x<=22;x++)for(int z=-52;z<=52;z++)
                if(Math.abs(x)==22||Math.abs(z)==52)
                    need(level.setBlock(new BlockPos(x,FLOOR+1,z),Blocks.OAK_FENCE.defaultBlockState(),3));
            step="fixed_cells";
            // Supports before attached links; comparator and screw-on receivers last.
            for(var c:GroundPlan.CELLS)if(c.role().equals("frame")||c.role().equals("mount")||c.role().equals("engine")||c.role().equals("engine_input")||c.role().equals("rear_axle"))
                need(level.setBlock(at(ANCHOR,c),decoded.get(c),3));
            for(var c:GroundPlan.CELLS)if(!(c.role().equals("frame")||c.role().equals("mount")||c.role().equals("engine")||c.role().equals("engine_input")||c.role().equals("rear_axle")))
                need(level.setBlock(at(ANCHOR,c),decoded.get(c),3));
            // Fresh direct-set Create receiver may never create deferred link
            // behaviour by ticking: its transmitter flag already equals false.
            // Use the native BlockEntity save/load lifecycle before first tick,
            // changing only the exact persisted mode to match the actual block.
            step="fresh_link_lifecycle";
            for(var c:GroundPlan.CELLS)if(!c.channel().isEmpty())initializeFreshLink(at(ANCHOR,c),c);
            step="signs";sign(new BlockPos(20,FLOOR+1,36),"VEHICULE","Monte au poste","Frein avant depart","Relache puis dirige");
            sign(new BlockPos(20,FLOOR+1,49),"RETOUR A PIED","Freine puis sors","Retour a pied","Reset hors ligne");
            phase=1;ticks=0;
        }catch(Exception ex){fail();}
    }
    private void sign(BlockPos p,String... rows){
        need(level.setBlock(p,Blocks.OAK_SIGN.defaultBlockState(),3));
        var b=level.getBlockEntity(p);
        need(b instanceof net.minecraft.world.level.block.entity.SignBlockEntity);
        var sign=(net.minecraft.world.level.block.entity.SignBlockEntity)b;
        var text=new net.minecraft.world.level.block.entity.SignText();
        for(int i=0;i<rows.length;i++)text=text.setMessage(i,net.minecraft.network.chat.Component.literal(rows[i]));
        sign.setText(text,true);sign.setChanged();
    }
    private static BlockPos at(BlockPos o,GroundPlan.Cell c){return o.offset(c.x(),c.y(),c.z());}
    private void checkComponents(BlockPos o)throws ReflectiveOperationException{GroundWitness.verify(level,o);}
    private Object liveLink(BlockEntity be)throws ReflectiveOperationException{
        need(be!=null&&be.getClass().getName().equals(LINK+"RedstoneLinkBlockEntity"));
        var field=be.getClass().getDeclaredField("link");need(field.trySetAccessible());
        return field.get(be);
    }
    private void initializeFreshLink(BlockPos p,GroundPlan.Cell c)throws ReflectiveOperationException{
        BlockEntity be=level.getBlockEntity(p);
        boolean transmitter=c.role().equals("transmitter");
        Object link=liveLink(be);
        if(link==null){
            var tag=be.saveWithoutMetadata(level.registryAccess());
            // Exact Create 6.0.10 RedstoneLinkBlockEntity.read consumes
            // Transmitter before SmartBlockEntity.read creates deferred link.
            // No signal, receive, strength, frequency or position injection.
            tag.putBoolean("Transmitter",transmitter);
            be.loadWithComponents(tag,level.registryAccess());
            link=liveLink(be);
        }
        need(link!=null&&link.getClass().getName().equals(LINK+"LinkBehaviour")
             &&Boolean.valueOf(!transmitter).equals(call(link,"isListening")));
        be.setChanged();
    }
    private void tune(BlockPos o)throws ReflectiveOperationException{
        var item=BuiltInRegistries.ITEM.get(ResourceLocation.parse("offroad:tire"));
        need(BuiltInRegistries.ITEM.getKey(item).toString().equals("offroad:tire"));
        for(var c:GroundPlan.CELLS){
            BlockEntity be=level.getBlockEntity(at(o,c));
            if(c.role().equals("mount")){
                step="stock_tire_insert";
                need(be!=null&&be.getClass().getName().equals(OFFROAD+"content.blocks.wheel_mount.WheelMountBlockEntity"));
                var inv=call(be,"getInventory");var slot=inv.getClass().getField("slot").get(inv);
                var tire=new ItemStack(item);
                slot.getClass().getMethod("setStack",ItemStack.class).invoke(slot,tire.copy());
                call(be,"onStackChanged");be.setChanged();need(ItemStack.matches(tire,(ItemStack)call(be,"getHeldItem")));
            }else if(!c.channel().isEmpty()){
                step="link_lookup";Object link=liveLink(be);
                need(link!=null&&link.getClass().getName().equals(LINK+"LinkBehaviour")
                    &&Boolean.valueOf(c.role().equals("receiver")).equals(call(link,"isListening")));
                step="link_frequency_first";var set=link.getClass().getMethod("setFrequency",boolean.class,ItemStack.class);
                set.invoke(link,true,new ItemStack(Items.STICK));
                step="link_frequency_second";set.invoke(link,false,new ItemStack(switch(c.channel()){case "brake"->Items.RED_DYE;case "yaw-positive"->Items.LIME_DYE;case "yaw-negative"->Items.ORANGE_DYE;default->throw new IllegalStateException();}));
                be.setChanged();
            }
        }
    }
    private void brakes(BlockPos o){
        for(var c:GroundPlan.CELLS)if(c.role().equals("mount")){
            BlockPos p=at(o,c);need(level.getSignal(p.above(),Direction.UP)==15);
            need(level.getSignal(p.north(),Direction.NORTH)==0&&level.getSignal(p.south(),Direction.SOUTH)==0);
        }
    }
    private void assemble()throws ReflectiveOperationException{
        List<BlockPos> blocks=new ArrayList<>();
        for(var c:GroundPlan.CELLS){BlockPos p=at(ANCHOR,c);need(!level.getBlockState(p).isAir());blocks.add(p);}
        var bounds=Class.forName(SABLE+"companion.math.BoundingBox3ic");
        var area=Class.forName(SABLE+"companion.math.BoundingBox3i").getConstructor(int.class,int.class,int.class,int.class,int.class,int.class)
            .newInstance(ANCHOR.getX()-1,ANCHOR.getY(),ANCHOR.getZ()-3,ANCHOR.getX()+3,ANCHOR.getY()+3,ANCHOR.getZ()+3);
        body=Class.forName(SABLE+"api.SubLevelAssemblyHelper").getMethod("assembleBlocks",ServerLevel.class,BlockPos.class,Iterable.class,bounds).invoke(null,level,ANCHOR,blocks,area);
        need(body!=null&&bodies()==1&&call(body,"getLevel")==level);
        mapped=(BlockPos)call(call(body,"getPlot"),"getCenterBlock");need(!mapped.equals(ANCHOR));
        for(BlockPos b:blocks)need(level.getBlockState(b).isAir());
    }
    private void tick(ServerTickEvent.Post e){
        if(terminal||server==null||phase==0)return;
        try{
            step="scope";scope();ticks++;
            if(phase==1&&ticks==40){step="stock_tires_and_frequencies";tune(ANCHOR);phase=2;ticks=0;}
            else if(phase==2&&ticks==40){step="source_components";checkComponents(ANCHOR);step="source_ratio_survival";
                BlockPos large=ANCHOR.offset(1,1,1),small=ANCHOR.offset(1,0,2);
                need(level.getBlockState(large).canSurvive(level,large)&&level.getBlockState(small).canSurvive(level,small));
                step="source_brake_neutral";brakes(ANCHOR);step="native_assembly";assemble();phase=3;ticks=0;}
            else if(phase==3&&ticks==40){
                step="mapped_identity";need(bodies()==1);step="mapped_components";checkComponents(mapped);step="mapped_brake_neutral";brakes(mapped);step="mapped_layout";
                for(var c:GroundPlan.CELLS)need(!level.getBlockState(at(mapped,c)).isAir());
                // Fresh ratio variant stock. Engine raised, diagonal 2:1 gear
                // pair over unchanged rear axle; no in-body modification.
                step="motion_probe";probe=new GroundMotionProbe(level,body,mapped);phase=4;ticks=0;
            }else if(phase==4){
                step=probe.gate();
                if(probe.tick()){
                    terminal=true;
                    boolean clean=cleanupTrack();
                    if(clean)System.out.println("TLC_GROUND_SPEED_F_DONE body=1 blocks=53 actor=0 fuel_inserted=1 result="+probe.result());
                    else System.out.println("TLC_GROUND_SPEED_F_REFUSED stage=4 step=ticket_cleanup");
                    server.halt(false);
                }
            }
        }catch(Exception ex){if(probe!=null)step=probe.gate();fail();}
    }
    private boolean exactTrack(){
        if(level.getForcedChunks().size()!=ownedTrack.size())return false;
        for(long c:ownedTrack)if(!level.getForcedChunks().contains(c))return false;
        return true;
    }
    private void forceTrack(){
        need(initialScope&&level.getForcedChunks().isEmpty()&&ownedTrack.isEmpty());
        ticketAttempt=true;
        // Exact 45 x 105 original floor: x=-22..22,z=-52..52 -> 32 terrain chunks.
        // Standard Vanilla force-load eligibility only; never Sable body/plot wake.
        for(int x=-2;x<=1;x++)for(int z=-4;z<=3;z++){
            long key=ChunkPos.asLong(x,z);need(!level.getForcedChunks().contains(key));
            // Record planned ownership before the native call so failures
            // during synchronous terrain loading are still cleaned safely.
            need(ownedTrack.add(key));need(level.setChunkForced(x,z,true));
        }
        need(ownedTrack.size()==32&&exactTrack());
        System.out.println("TLC_GROUND_SPEED_F_TICKETS before=0 added=32 actors=0");
    }
    private boolean cleanupTrack(){
        if(!initialScope||!ticketAttempt)return !initialScope||level.getForcedChunks().isEmpty();
        boolean clean=true;int removed=0;
        for(long key:List.copyOf(ownedTrack)){
            try{
                if(level.getForcedChunks().contains(key)){
                    if(level.setChunkForced(ChunkPos.getX(key),ChunkPos.getZ(key),false))removed++;
                    else clean=false;
                }
                if(!level.getForcedChunks().contains(key))ownedTrack.remove(key);
            }catch(RuntimeException refused){clean=false;}
        }
        clean&=ownedTrack.isEmpty()&&level.getForcedChunks().isEmpty();
        System.out.println("TLC_GROUND_SPEED_F_TICKETS_REMOVED count="+removed+" residual="+level.getForcedChunks().size());
        if(clean)ticketAttempt=false;
        return clean;
    }
    private void stopping(ServerStoppingEvent e){
        if(e.getServer()==server&&ticketAttempt)cleanupTrack();
    }
    private void fail(){
        terminal=true;
        if(probe!=null)probe.emergencyBrake();
        cleanupTrack();
        System.out.println("TLC_GROUND_SPEED_F_REFUSED stage="+phase+" step="+step+"");server.halt(false);
    }
}
