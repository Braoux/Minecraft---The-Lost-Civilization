package fr.tlc.docking407;

import java.io.IOException;
import java.lang.reflect.Field;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LeverBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.AttachFace;
import net.minecraft.world.level.levelgen.FlatLevelSource;
import net.minecraft.world.level.storage.LevelResource;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.fml.ModList;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.server.ServerStartedEvent;
import net.neoforged.neoforge.event.server.ServerStoppingEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;
import dev.ryanhcode.sable.Sable;
import dev.ryanhcode.sable.api.SubLevelAssemblyHelper;
import dev.ryanhcode.sable.api.sublevel.SubLevelContainer;
import dev.ryanhcode.sable.api.physics.constraint.FixedConstraintHandle;
import dev.ryanhcode.sable.companion.math.BoundingBox3i;
import dev.ryanhcode.sable.sublevel.ServerSubLevel;
import dev.simulated_team.simulated.content.blocks.docking_connector.DockingConnectorBlockEntity;

/** A real stock connector proof, not a flight controller or player harness.
 * No direct pair/constraint mutation, impulse, pose write, tick injection or fake player.
 */
@Mod("tlc_docking407_proof")
public final class DockingProof {
    private static final String WORLD="tlc-docking407-world";
    private static final long SEED=4072026L;
    private static final BlockPos ANCHOR=new BlockPos(0,82,0), STATIC=new BlockPos(3,82,0);
    private static final BlockPos LEVER_REL=new BlockPos(-1,0,1),STATIC_LEVER=new BlockPos(4,82,1);
    private static final ResourceLocation DOCK=ResourceLocation.parse("simulated:docking_connector");
    private static final ResourceLocation PAIRED=ResourceLocation.parse("simulated:paired_docking_connector");
    private final Set<Long> ownedTrack=new HashSet<>();
    private DedicatedServer server;
    private ServerLevel level;
    private ServerSubLevel body;
    private UUID id;
    private BlockPos plot;
    private BlockState mobileState,staticState;
    private Field handle,virtualLock;
    private FixedConstraintHandle coupledHandle;
    private DockingConnectorBlockEntity moving,fixed;
    private int phase,ticks,stable;
    private Vec3 baseline;
    private double maxDrift;
    private boolean started,terminal,scopeAccepted;
    private String stage="scope";

    public DockingProof(){
        if(Boolean.getBoolean("tlc.qa.dock407.armed")){
            NeoForge.EVENT_BUS.addListener(this::start);
            NeoForge.EVENT_BUS.addListener(this::tick);
            NeoForge.EVENT_BUS.addListener(this::stopping);
        }
    }

    private static void must(boolean yes){if(!yes)throw new IllegalStateException("guard");}
    private static boolean mod(String id,String version){
        return ModList.get().getModContainerById(id).map(v->v.getModInfo().getVersion().toString().equals(version)).orElse(false);
    }
    private void scope(){
        var props=server.getProperties();var players=server.getPlayerList();
        must(server.isSameThread()&&WORLD.equals(props.levelName)&&"127.0.0.1".equals(props.serverIp)
            &&"127.0.0.1".equals(server.getLocalIp())&&props.serverPort>0
            &&props.onlineMode&&props.enforceSecureProfile&&server.usesAuthentication()
            &&props.enforceWhitelist&&players.isUsingWhitelist()&&players.getWhiteListNames().length==0
            &&players.getOps().getUserList().length==0&&players.getPlayerCount()==0&&level.players().isEmpty()
            &&!props.enableRcon&&!props.enableQuery&&level.getSeed()==SEED
            &&level.getChunkSource().getGenerator() instanceof FlatLevelSource
            &&level.dimension().location().toString().equals("minecraft:overworld")
            &&mod("minecraft","1.21.1")&&mod("neoforge","21.1.268")&&mod("create","6.0.10")
            &&mod("sable","2.0.6")&&mod("aeronautics_bundled","1.3.3")
            &&!ModList.get().isLoaded("tlc_gametest")&&!ModList.get().isLoaded("tlc_unified_player_host")
            &&!ModList.get().isLoaded("tlc_crew_checkpoint_proof"));
    }
    private void rootGuard()throws IOException{
        String nonce=System.getProperty("tlc.qa.dock407.nonce","");
        must(nonce.matches("[0-9a-f]{32}"));
        Path root=Path.of(System.getProperty("tlc.qa.dock407.root",""));
        must(root.isAbsolute()&&root.normalize().equals(root)&&root.toRealPath().equals(root)
            &&root.getFileName().toString().equals("tlc-dock407-"+nonce));
        var marker=root.resolve(".tlc-dock407-proof");
        byte[] expected=("TLC_DOCK407_PROOF_V1\n"+nonce+"\n").getBytes(StandardCharsets.US_ASCII);
        must(Files.isRegularFile(marker,LinkOption.NOFOLLOW_LINKS));
        try(var in=Files.newInputStream(marker,LinkOption.NOFOLLOW_LINKS)){
            must(Arrays.equals(expected,in.readNBytes(expected.length+1)));
        }
        Path world=root.resolve(WORLD);
        must(server.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize().equals(world)
            &&world.toRealPath().equals(world));
        Files.createFile(world.resolve(".tlc-dock407-started")); // disallow re-seed
    }
    private void start(ServerStartedEvent e){
        if(!(e.getServer() instanceof DedicatedServer ds)||started)return;
        started=true;server=ds;level=ds.overworld();
        try{
            scope();rootGuard();scopeAccepted=true;
            must(level.getForcedChunks().isEmpty()&&SubLevelContainer.getContainer(level).getAllSubLevels().isEmpty());
            stage="track";
            for(int x=-1;x<=0;x++)for(int z=-1;z<=0;z++){
                long k=ChunkPos.asLong(x,z);must(level.setChunkForced(x,z,true));ownedTrack.add(k);
                level.getChunk(x,z);
            }
            stage="setup";setup();next(0);
        }catch(ReflectiveOperationException|IOException|RuntimeException ex){refuse(ex);}
    }
    private void place(BlockPos p,BlockState b){
        must(level.getBlockState(p).isAir()&&b.canSurvive(level,p)&&level.setBlockAndUpdate(p,b));
    }
    private void setup()throws ReflectiveOperationException{
        var area=new AABB(-8,80,-5,11,88,6);
        must(level.getEntitiesOfClass(net.minecraft.world.entity.Entity.class,area).isEmpty());
        for(int x=-8;x<=10;x++)for(int y=80;y<=87;y++)for(int z=-5;z<=5;z++)
            must(level.getBlockState(new BlockPos(x,y,z)).isAir());
        var dock=BuiltInRegistries.BLOCK.get(DOCK);
        must(DOCK.equals(BuiltInRegistries.BLOCK.getKey(dock)));
        mobileState=dock.defaultBlockState().setValue(BlockStateProperties.FACING,Direction.EAST)
            .setValue(BlockStateProperties.POWERED,false);
        staticState=dock.defaultBlockState().setValue(BlockStateProperties.FACING,Direction.WEST)
            .setValue(BlockStateProperties.POWERED,false);
        var planks=Blocks.OAK_PLANKS.defaultBlockState();
        var lever=Blocks.LEVER.defaultBlockState().setValue(LeverBlock.FACE,AttachFace.WALL)
            .setValue(LeverBlock.FACING,Direction.SOUTH).setValue(LeverBlock.POWERED,false);
        for(int x=-8;x<=10;x++)for(int z=-5;z<=5;z++)place(new BlockPos(x,80,z),Blocks.STONE.defaultBlockState());
        List<BlockPos> source=new ArrayList<>();
        for(int x=-2;x<=0;x++)for(int z=-1;z<=1;z++){
            BlockPos p=new BlockPos(x,81,z);place(p,planks);source.add(p);
        }
        for(var p:List.of(ANCHOR.west(),ANCHOR.west(2))){place(p,planks);source.add(p);}
        place(ANCHOR,mobileState);source.add(ANCHOR);place(ANCHOR.offset(LEVER_REL),lever);source.add(ANCHOR.offset(LEVER_REL));
        for(var p:List.of(STATIC.below(),STATIC.east().below(),STATIC.east()))place(p,planks);
        place(STATIC,staticState);place(STATIC_LEVER,lever);
        must(source.size()==13&&level.getBlockState(ANCHOR.east()).isAir()&&level.getBlockState(STATIC.west()).isAir());
        stage="assemble";
        // Only the explicit mobile roster; no static quay or lever outside this body.
        body=SubLevelAssemblyHelper.assembleBlocks(level,ANCHOR,source,new BoundingBox3i(-2,81,-1,0,82,1));
        must(body!=null);id=body.getUniqueId();plot=body.getPlot().getCenterBlock();
        must(id!=null&&!plot.equals(ANCHOR));
        for(var p:source)must(level.getBlockState(p).isAir());
        must(level.getBlockEntity(plot) instanceof DockingConnectorBlockEntity
             &&level.getBlockEntity(STATIC) instanceof DockingConnectorBlockEntity);
        moving=(DockingConnectorBlockEntity)level.getBlockEntity(plot);
        fixed=(DockingConnectorBlockEntity)level.getBlockEntity(STATIC);
        handle=DockingConnectorBlockEntity.class.getDeclaredField("constraintHandle");
        virtualLock=DockingConnectorBlockEntity.class.getDeclaredField("virtualLock");
        must(handle.getType()==FixedConstraintHandle.class&&virtualLock.getType()==boolean.class
            &&handle.trySetAccessible()&&virtualLock.trySetAccessible());
        checkIdentity();
        System.out.println("TLC_DOCK407_ASSEMBLED cells=13 bodies=1 static_quay=1 actors=0");
    }
    private FixedConstraintHandle handle(DockingConnectorBlockEntity be)throws IllegalAccessException{
        return (FixedConstraintHandle)handle.get(be); // read-only native witness
    }
    private static boolean valid(FixedConstraintHandle h){return h!=null&&h.isValid();}
    private Vec3 center(){return body.logicalPose().transformPosition(Vec3.atCenterOf(plot));}
    private double gap(){return body.logicalPose().transformPosition(moving.getTipPosition()).distanceTo(fixed.getTipPosition());}
    private static boolean finite(Vec3 v){return v!=null&&Double.isFinite(v.x)&&Double.isFinite(v.y)&&Double.isFinite(v.z);}
    private void checkIdentity(){
        var c=SubLevelContainer.getContainer(level);
        must(c.getAllSubLevels().size()==1&&c.getAllSubLevels().getFirst()==body&&id.equals(body.getUniqueId())
            &&!body.isRemoved()&&c.getOccupancy().cardinality()==1&&plot.equals(body.getPlot().getCenterBlock())
            &&level.getBlockEntity(plot)==moving&&level.getBlockEntity(STATIC)==fixed
            &&moving.getLatestSubLevel()==body&&fixed.getLatestSubLevel()==null);
        var a=level.getBlockState(plot);var b=level.getBlockState(STATIC);
        must(a.getBlock()==mobileState.getBlock()&&a.getValue(BlockStateProperties.FACING)==Direction.EAST
            &&b.getBlock()==staticState.getBlock()&&b.getValue(BlockStateProperties.FACING)==Direction.WEST);
        for(int x=-2;x<=0;x++)for(int z=-1;z<=1;z++)
            must(level.getBlockState(plot.offset(x,-1,z)).is(Blocks.OAK_PLANKS));
        must(level.getBlockState(plot.west()).is(Blocks.OAK_PLANKS)&&level.getBlockState(plot.west(2)).is(Blocks.OAK_PLANKS)
            &&level.getBlockState(plot.offset(LEVER_REL)).is(Blocks.LEVER)&&level.getBlockState(STATIC_LEVER).is(Blocks.LEVER));
        for(var p:List.of(STATIC.below(),STATIC.east().below(),STATIC.east()))
            must(level.getBlockState(p).is(Blocks.OAK_PLANKS));
        must(ownedTrack.size()==4&&level.getForcedChunks().size()==4&&ownedTrack.stream().allMatch(level.getForcedChunks()::contains));
        Vec3 p=center(),up=body.logicalPose().transformNormal(new Vec3(0,1,0));
        must(finite(p)&&finite(up)&&p.x>=-3&&p.x<=2&&p.y>=80.5&&p.y<=85&&Math.abs(p.z-.5)<=2&&up.y>=.90);
        must(level.getEntitiesOfClass(net.minecraft.world.entity.Entity.class,new AABB(-8,80,-5,11,88,6)).isEmpty());
    }
    private void toggle(BlockPos p,boolean on){
        var s=level.getBlockState(p);must(s.getBlock() instanceof LeverBlock&&server.isSameThread()&&level.players().isEmpty());
        if(s.getValue(LeverBlock.POWERED)!=on)((LeverBlock)s.getBlock()).pull(s,level,p,null);
        must(level.getBlockState(p).getValue(LeverBlock.POWERED)==on);
    }
    private boolean unlocked()throws IllegalAccessException{
        return !moving.isLocked()&&!fixed.isLocked()&&!moving.hasOtherConnector()&&!fixed.hasOtherConnector()
            &&!valid(handle(moving))&&!valid(handle(fixed));
    }
    private boolean coupled()throws IllegalAccessException{
        var mobileExtension=level.getBlockState(plot.east());var staticExtension=level.getBlockState(STATIC.west());
        boolean nativeExtensions=PAIRED.equals(BuiltInRegistries.BLOCK.getKey(mobileExtension.getBlock()))
            &&PAIRED.equals(BuiltInRegistries.BLOCK.getKey(staticExtension.getBlock()));
        return nativeExtensions&&moving.isLocked()&&fixed.isLocked()&&moving.isFeetExtended()&&fixed.isFeetExtended()
            &&moving.getOtherConnector()==fixed&&fixed.getOtherConnector()==moving
            &&moving.otherConnectorSubLevelId==null&&id.equals(fixed.otherConnectorSubLevelId)
            &&valid(handle(moving))&&!virtualLock.getBoolean(moving);
    }
    private void next(int p){phase=p;ticks=0;stable=0;}
    private void tick(ServerTickEvent.Post e){
        if(!started||terminal||!scopeAccepted||body==null||e.getServer()!=server)return;
        try{
            scope();checkIdentity();ticks++;
            stage=switch(phase){case 0->"settle";case 1->"single_power";case 2->"both_power";case 3->"hold";case 4->"release";case 5->"retract";default->"unknown";};
            if(phase==0){
                must(unlocked());
                if(ticks>=40){
                    must(!moving.isExtended()&&!fixed.isExtended());toggle(STATIC_LEVER,true);next(1);
                }
            }else if(phase==1){
                must(unlocked()&&!moving.isExtended());
                if(fixed.isExtended()){
                    if(++stable>=20){
                        System.out.println("TLC_DOCK407_SINGLE_POWER_PASS pair=0 constraint=0");
                        toggle(plot.offset(LEVER_REL),true);next(2);
                    }
                }else stable=0;
                must(ticks<=100);
            }else if(phase==2){
                if(coupled()){
                    coupledHandle=handle(moving);must(gap()<=.5);baseline=center();maxDrift=0;next(3);
                    System.out.println("TLC_DOCK407_NATIVE_LOCK reciprocal=1 handle_valid=1 virtual=0");
                }else must(ticks<=120);
            }else if(phase==3){
                must(coupled()&&handle(moving)==coupledHandle&&gap()<=.5);
                maxDrift=Math.max(maxDrift,center().distanceTo(baseline));must(maxDrift<=.15);
                if(ticks>=40){
                    System.out.printf(Locale.ROOT,"TLC_DOCK407_HOLD_PASS ticks=%d max_drift=%.6f support_fixture=1%n",ticks,maxDrift);
                    toggle(STATIC_LEVER,false);next(4);
                }
            }else if(phase==4){
                if(unlocked()){
                    must(!coupledHandle.isValid());toggle(plot.offset(LEVER_REL),false);next(5);
                    System.out.println("TLC_DOCK407_NATIVE_RELEASE reciprocal=0 handle_invalid=1");
                }else must(ticks<=80);
            }else if(phase==5){
                must(unlocked());
                if(moving.isRetracted()&&fixed.isRetracted()&&level.getBlockState(plot.east()).isAir()
                   &&level.getBlockState(STATIC.west()).isAir()){
                    if(++stable>=20){cleanup();terminal=true;System.out.println("TLC_DOCK407_PASS body_same=1 native_lock=1 hold=1 release=1 actors=0 support_fixture=1 flight=0");}
                }else stable=0;
                must(ticks<=100);
            }
        }catch(ReflectiveOperationException|RuntimeException ex){refuse(ex);}
    }
    private void cleanup(){
        for(long k:new HashSet<>(ownedTrack)){
            var p=new ChunkPos(k);must(level.setChunkForced(p.x,p.z,false));ownedTrack.remove(k);
        }
        must(level.getForcedChunks().isEmpty());
    }
    private void refuse(Exception ex){
        terminal=true;System.out.println("TLC_DOCK407_REFUSED stage="+stage+" cause="+
            (ex instanceof ReflectiveOperationException?"ABI":ex instanceof IOException?"IO":"GUARD"));
        if(body!=null&&moving!=null&&fixed!=null&&handle!=null&&virtualLock!=null)try{
            double g=gap();if(Double.isFinite(g)&&g>=0&&g<=100){
                System.out.printf(Locale.ROOT,"TLC_DOCK407_DIAG m_power=%d q_power=%d m_ext=%d q_ext=%d m_lock=%d q_lock=%d m_pair=%d q_pair=%d handle=%d virtual=%d tip_gap=%.6f%n",
                    moving.powered?1:0,fixed.powered?1:0,moving.isExtended()?1:0,fixed.isExtended()?1:0,
                    moving.isLocked()?1:0,fixed.isLocked()?1:0,moving.hasOtherConnector()?1:0,fixed.hasOtherConnector()?1:0,
                    valid(handle(moving))?1:0,virtualLock.getBoolean(moving)?1:0,g);
            }
        }catch(ReflectiveOperationException|RuntimeException ignored){}
        if(scopeAccepted&&server.isSameThread())try{cleanup();}catch(RuntimeException ignored){
            System.out.println("TLC_DOCK407_CLEANUP_REFUSED");
        }
    }
    private void stopping(ServerStoppingEvent e){
        if(scopeAccepted&&e.getServer()==server&&!ownedTrack.isEmpty())try{cleanup();}
        catch(RuntimeException ignored){System.out.println("TLC_DOCK407_CLEANUP_REFUSED");}
    }
}
