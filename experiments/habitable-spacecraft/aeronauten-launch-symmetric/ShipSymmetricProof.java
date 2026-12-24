package fr.tlc.space;

import com.simibubi.create.content.kinetics.motor.CreativeMotorBlockEntity;
import de.redstonewolf.aeronauten.inhalt.BrennkammerBlockEntity;
import de.redstonewolf.aeronauten.inhalt.BrennkammerBlock;
import de.redstonewolf.aeronauten.inhalt.DuesenBlock;
import de.redstonewolf.aeronauten.Konfiguration;
import de.redstonewolf.aeronauten.ModRegistrierung;
import net.minecraft.core.Direction;
import net.minecraft.world.level.block.LeverBlock;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.AttachFace;
import net.neoforged.neoforge.fluids.FluidStack;
import net.neoforged.neoforge.fluids.capability.IFluidHandler;
import dev.ryanhcode.sable.api.SubLevelAssemblyHelper;
import dev.ryanhcode.sable.api.sublevel.SubLevelContainer;
import dev.ryanhcode.sable.companion.math.BoundingBox3i;
import dev.ryanhcode.sable.sublevel.ServerSubLevel;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.TicketType;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.ChestBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.LevelResource;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.fml.ModList;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.server.ServerStartedEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;
import org.joml.Vector3d;

/** CLOSED Minecraft stock block launch experiment. No player, pilot input, life support or campaign. */
@Mod("tlc_ship_symmetric_proof")
public final class ShipSymmetricProof {
    private static final boolean ACTIVATION=false;
    private static final String P="tlc.ship.symmetric.", WORLD="tlc-ship-symmetric";
    private static final long SEED=3395582026L;
    private static final BlockPos SURFACE=new BlockPos(0,100,40), ORBIT=new BlockPos(0,150,40);
    private static final BlockPos MOTOR=new BlockPos(0,0,0), ENGINE=new BlockPos(0,-1,0), NOZZLE=new BlockPos(0,-2,0), THROTTLE=new BlockPos(1,-1,0), THROTTLE_MIRROR=new BlockPos(-1,-1,0);
    private static final BlockPos CHEST=new BlockPos(0,1,0);
    private static final TicketType<ChunkPos> T=TicketType.create("tlc_ship_symmetric",Comparator.comparingLong(ChunkPos::toLong));
    private static final AABB SURFACE_BOX=new AABB(-5,88,34,6,111,47), ORBIT_BOX=new AABB(-5,140,34,6,160,47);
    private record Held(ServerLevel level,ChunkPos pos){}
    private final Map<BlockPos,BlockState> cells=new LinkedHashMap<>();private final Set<Held> held=new LinkedHashSet<>();
    private DedicatedServer server;private ServerLevel surface,orbit;private Path root;private String mode,nonce,stage="scope";private UUID identity;
    private long started,phaseAt;private double initialX, initialY, initialZ, maxY;private ServerSubLevel observedBody;private BrennkammerBlockEntity observedEngine;private int burnSamples;private String failure="guard", engineState="unknown",fuelState="unknown",signalState="unknown",leverState="unknown",motionState="unknown",burnState="none", massState="unknown", orientationState="unknown";private int phase,stable;private boolean finished,scoped;
    public ShipSymmetricProof(){if(ACTIVATION&&Boolean.getBoolean(P+"armed")){NeoForge.EVENT_BUS.addListener(this::started);NeoForge.EVENT_BUS.addListener(this::tick);}}
    private static void must(boolean c){if(!c)throw new IllegalStateException("guard");}
    private static boolean mod(String id,String expected){return ModList.get().getModContainerById(id).map(m->expected.equals(m.getModInfo().getVersion().toString())).orElse(false);}
    private void scope(){var p=server.getProperties();var ps=server.getPlayerList();must(server.isSameThread()&&server.usesAuthentication()&&p.onlineMode&&p.enforceSecureProfile&&ps.getPlayerCount()==0&&p.maxPlayers==1&&WORLD.equals(p.levelName)&&"127.0.0.1".equals(p.serverIp)&&"127.0.0.1".equals(server.getLocalIp())&&p.serverPort==0&&!p.enableRcon&&!p.enableQuery&&!p.enableStatus&&!p.enableJmxMonitoring&&p.enforceWhitelist&&ps.isUsingWhitelist()&&ps.getWhiteListNames().length==0&&ps.getOps().getUserList().length==0);
        must(surface.getSeed()==SEED&&orbit.getSeed()==SEED&&surface.getForcedChunks().isEmpty()&&orbit.getForcedChunks().isEmpty()&&surface.players().isEmpty()&&orbit.players().isEmpty());
        must(mod("minecraft","1.21.1")&&mod("neoforge","21.1.268")&&mod("create","6.0.10")&&mod("sable","2.0.6")&&mod("aeronautics_bundled","1.3.3")&&mod("create_aeronauten","0.2.0-alpha6c")&&mod("dimensional_sable","1.1.0")&&!ModList.get().isLoaded("ad_astra")&&!ModList.get().isLoaded("astronautics")&&!ModList.get().isLoaded("tlc_atlas")&&!ModList.get().isLoaded("tlc_expedition"));}
    private static String exact(Path p,int limit)throws Exception{must(p.toRealPath().equals(p)&&Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS)&&Files.size(p)>0&&Files.size(p)<=limit);try(var in=Files.newInputStream(p,LinkOption.NOFOLLOW_LINKS)){byte[] b=in.readNBytes(limit+1);must(b.length<=limit);return new String(b,StandardCharsets.US_ASCII);}}
    private void started(ServerStartedEvent e){if(!(e.getServer() instanceof DedicatedServer d))return;server=d;try{surface=d.overworld();for(var key:d.levelKeys())if(key.location().toString().equals("create_aeronauten:erdorbit"))orbit=d.getLevel(key);must(orbit!=null);scope();mode=System.getProperty(P+"mode","");nonce=System.getProperty(P+"nonce","");root=Path.of(System.getProperty(P+"root",""));must(mode.equals("seed")&&nonce.matches("[0-9a-f]{32}")&&root.isAbsolute()&&root.normalize().equals(root)&&root.toRealPath().equals(root)&&root.getFileName().toString().equals(WORLD+"-"+nonce)&&Path.of(".").toRealPath().equals(root));must(root.resolve(WORLD).toRealPath().equals(root.resolve(WORLD))&&server.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize().equals(root.resolve(WORLD)));must(exact(root.resolve(".tlc-seal"),128).equals("TLC_SHIP_SYMMETRIC "+mode+" "+nonce+"\n"));
        scoped=true;stage="world";must(!Files.exists(root.resolve(".ship-id"),LinkOption.NOFOLLOW_LINKS));surface.getGameRules().getRule(GameRules.RULE_DOMOBSPAWNING).set(false,server);surface.getGameRules().getRule(GameRules.RULE_DOFIRETICK).set(false,server);must(Konfiguration.wert(Konfiguration.ORBIT_HOEHE_ERDE)==600&&Konfiguration.wert(Konfiguration.ORBIT_EINTRITT_Y)==150);
        fixture();for(var level:List.of(surface,orbit))for(int x=-2;x<=1;x++)for(int z=1;z<=4;z++){var c=new ChunkPos(x,z);held.add(new Held(level,c));level.getChunkSource().addRegionTicket(T,c,2,c,false);}started=System.nanoTime();phaseAt=surface.getGameTime();System.out.println("TLC_SHIP_SYMMETRIC_SCOPE mode="+mode+" players=0");}catch(Exception ex){finish(false);}}
    private static BlockState block(String id){var key=ResourceLocation.parse(id);var b=BuiltInRegistries.BLOCK.get(key);must(BuiltInRegistries.BLOCK.getKey(b).equals(key));return b.defaultBlockState();}
    private void add(BlockPos p,BlockState s){must(cells.put(p,s)==null);}
    private void fixture(){for(int x=-2;x<=2;x++)for(int z=-3;z<=3;z++)if(x!=0||z!=0)add(new BlockPos(x,0,z),Blocks.SPRUCE_PLANKS.defaultBlockState());add(MOTOR,block("create:creative_motor").setValue(BlockStateProperties.FACING,Direction.DOWN));add(ENGINE,block("create_aeronauten:brennkammer").setValue(BrennkammerBlock.FACING,Direction.UP));add(NOZZLE,block("create_aeronauten:duese").setValue(DuesenBlock.FACING,Direction.DOWN));add(THROTTLE,Blocks.LEVER.defaultBlockState().setValue(LeverBlock.FACE,AttachFace.CEILING).setValue(LeverBlock.POWERED,false));add(THROTTLE_MIRROR,cells.get(THROTTLE));for(int x:new int[]{-2,2})for(int z:new int[]{-3,3})add(new BlockPos(x,1,z),Blocks.SPRUCE_PLANKS.defaultBlockState());
        add(CHEST,Blocks.CHEST.defaultBlockState());
        for(int x:new int[]{-1,1})for(int z:new int[]{-1,1})add(new BlockPos(x,1,z),block("create:blue_seat"));must(cells.size()==48);}
    private void air(ServerLevel l,BlockPos a){for(int x=-4;x<=4;x++)for(int y=-3;y<=6;y++)for(int z=-4;z<=4;z++){var p=a.offset(x,y,z);must(l.getBlockState(p).isAir()&&l.getBlockEntity(p)==null);}}
    private List<ServerSubLevel> bodies(){var all=new ArrayList<ServerSubLevel>();for(var key:server.levelKeys()){var l=server.getLevel(key);must(l!=null);var c=SubLevelContainer.getContainer(l);must(c!=null);for(var b:c.getAllSubLevels())if(!b.isRemoved())all.add(b);}return all;}
    private ServerSubLevel body(ServerLevel wanted){var all=bodies();must(all.size()==1&&identity.equals(all.getFirst().getUniqueId())&&all.getFirst().getLevel()==wanted);return all.getFirst();}
    private ChestBlockEntity chest(ServerLevel l,BlockPos p){var b=l.getBlockEntity(p);must(b instanceof ChestBlockEntity);return (ChestBlockEntity)b;}
    private Vec3 anchor(ServerSubLevel b){return b.logicalPose().transformPosition(Vec3.atCenterOf(b.getPlot().getCenterBlock()));}
    private void verify(ServerSubLevel b,BlockPos expect,double tolerance){var l=b.getLevel();var plot=b.getPlot().getCenterBlock();must(anchor(b).distanceTo(Vec3.atCenterOf(expect))<=tolerance&&b.logicalPose().orientation().isFinite()&&b.logicalPose().position().isFinite());for(var c:cells.entrySet())must(l.getBlockState(plot.offset(c.getKey())).is(c.getValue().getBlock()));
        var c=chest(l,plot.offset(CHEST));must(c.getItem(0).is(Items.IRON_INGOT)&&c.getItem(0).getCount()==7&&c.getItem(8).is(Items.PAPER)&&c.getItem(8).getCount()==3);for(int i=0;i<c.getContainerSize();i++)if(i!=0&&i!=8)must(c.getItem(i).isEmpty());}
    private void stand(boolean build){for(int x=-4;x<=4;x++)for(int z=-4;z<=4;z++){if(Math.abs(x)<2&&Math.abs(z)<2)continue;var p=SURFACE.offset(x,-1,z);if(build)must(surface.getBlockState(p).isAir()&&surface.getBlockEntity(p)==null&&surface.setBlockAndUpdate(p,Blocks.STONE.defaultBlockState()));else must(surface.getBlockState(p).is(Blocks.STONE));}}
    private void sourceClear(){for(var p:cells.keySet())must(surface.getBlockState(SURFACE.offset(p)).isAir());}
    private BrennkammerBlockEntity engine(ServerSubLevel b){var be=b.getLevel().getBlockEntity(b.getPlot().getCenterBlock().offset(ENGINE));must(be instanceof BrennkammerBlockEntity);return (BrennkammerBlockEntity)be;}
    private void throttle(ServerSubLevel b,boolean on){var l=b.getLevel();var plot=b.getPlot().getCenterBlock();for(var d:List.of(THROTTLE,THROTTLE_MIRROR)){var p=plot.offset(d);var state=l.getBlockState(p);must(state.is(Blocks.LEVER)&&state.getValue(LeverBlock.POWERED)!=on);}for(var d:List.of(THROTTLE,THROTTLE_MIRROR)){var p=plot.offset(d);must(l.setBlockAndUpdate(p,l.getBlockState(p).setValue(LeverBlock.POWERED,on)));}}
    private ServerSubLevel seed(){must(bodies().isEmpty());air(surface,SURFACE);air(orbit,ORBIT);stand(true);for(var c:cells.entrySet()){if(c.getKey().equals(THROTTLE)||c.getKey().equals(THROTTLE_MIRROR))continue;var p=SURFACE.offset(c.getKey());must(surface.setBlockAndUpdate(p,c.getValue()));}for(var d:List.of(THROTTLE,THROTTLE_MIRROR))must(cells.get(d).canSurvive(surface,SURFACE.offset(d))&&surface.setBlockAndUpdate(SURFACE.offset(d),cells.get(d)));var m=surface.getBlockEntity(SURFACE.offset(MOTOR));must(m instanceof CreativeMotorBlockEntity);var motor=(CreativeMotorBlockEntity)m;motor.generatedSpeed.setValue(32);must(motor.getGeneratedSpeed()==-32);var e=surface.getBlockEntity(SURFACE.offset(ENGINE));must(e instanceof BrennkammerBlockEntity);var chamber=(BrennkammerBlockEntity)e;must(chamber.tank.getFluidAmount()==0&&chamber.tank.fill(new FluidStack(ModRegistrierung.TREIBSTOFF.get(),4000),IFluidHandler.FluidAction.EXECUTE)==4000);var storage=chest(surface,SURFACE.offset(CHEST));storage.setItem(0,new ItemStack(Items.IRON_INGOT,7));storage.setItem(8,new ItemStack(Items.PAPER,3));storage.setChanged();
        var source=cells.keySet().stream().map(SURFACE::offset).toList();var box=new BoundingBox3i(-2,SURFACE.getY()-2,37,2,SURFACE.getY()+1,43);var b=SubLevelAssemblyHelper.assembleBlocks(surface,SURFACE,source,box);must(b!=null);identity=b.getUniqueId();must(identity!=null&&body(surface)==b);verify(b,SURFACE,0.05);sourceClear();return b;}
    private void requireCentered(ServerSubLevel b){stage="mass_center";var self=b.getSelfMassTracker();var merged=b.getMassTracker();var enginePos=b.getPlot().getCenterBlock().offset(ENGINE);must(self!=null&&merged!=null);var c=self.getCenterOfMass();var m=merged.getCenterOfMass();must(c!=null&&m!=null&&c.isFinite()&&m.isFinite()&&Double.isFinite(self.getMass())&&self.getMass()>0&&Double.isFinite(merged.getMass())&&merged.getMass()>0);
        var center=Vec3.atCenterOf(enginePos);boolean aligned=Math.abs(c.x()-center.x)<0.05&&Math.abs(c.z()-center.z)<0.05&&Math.abs(m.x()-center.x)<0.05&&Math.abs(m.z()-center.z)<0.05;massState=aligned?"centered":"offset";must(aligned);
        stage="mass_orientation";var q=b.logicalPose().orientation();must(q.isFinite());boolean upright=Math.abs(q.x())<0.01&&Math.abs(q.y())<0.01&&Math.abs(q.z())<0.01;orientationState=upright?"upright":"tilted";must(upright);System.out.println("TLC_SHIP_SYMMETRIC_MASS_PASS native_center=1 native_orientation=1");}
    private void advance(int p){phase=p;phaseAt=surface.getGameTime();stable=0;}
    private void tick(ServerTickEvent.Post e){if(!scoped||finished||e.getServer()!=server)return;try{observedBody=null;observedEngine=null;stage="tick_scope";scope();stage="tick_budget";must(System.nanoTime()-started<180_000_000_000L&&!surface.getGameRules().getBoolean(GameRules.RULE_DOMOBSPAWNING)&&!surface.getGameRules().getBoolean(GameRules.RULE_DOFIRETICK));long elapsed=surface.getGameTime()-phaseAt;must(elapsed>=0&&elapsed<1800);if(!held.stream().allMatch(h->h.level.getChunkSource().getChunkNow(h.pos.x,h.pos.z)!=null&&h.level.getChunkSource().isPositionTicking(h.pos.toLong())))return;
        stage="tick_entities";must(surface.getEntitiesOfClass(Entity.class,SURFACE_BOX).isEmpty()&&orbit.getEntitiesOfClass(Entity.class,ORBIT_BOX).isEmpty());
        if(phase==0){stage="assemble";var b=seed();initialX=b.logicalPose().position().x();initialY=b.logicalPose().position().y();initialZ=b.logicalPose().position().z();maxY=initialY;advance(1);return;}
        if(phase==1){stage="kinetic";var b=body(surface);var eng=engine(b);observedBody=b;observedEngine=eng;must(!eng.brennt()&&eng.tank.getFluidAmount()==4000);if(Math.abs(eng.getSpeed())<16||eng.isOverStressed()||!eng.isSpeedRequirementFulfilled()){must(elapsed<120);return;}requireCentered(b);stage="ignition";throttle(b,true);advance(2);return;}
        if(phase==2){
            observedBody=null;observedEngine=null;
            stage="ascent_identity";var all=bodies();must(all.size()==1&&identity.equals(all.getFirst().getUniqueId()));var b=all.getFirst();
            stage="ascent_engine";var eng=engine(b);
            observedBody=b;observedEngine=eng;
            stage="ascent_finite";must(b.logicalPose().position().isFinite()&&b.logicalPose().orientation().isFinite());
            if(b.getLevel()==surface){
                double y=b.logicalPose().position().y();maxY=Math.max(maxY,y);
                stage="ascent_vertical";must(y>=initialY-3);
                stage="ascent_lateral";must(Math.abs(b.logicalPose().position().x()-initialX)<12&&Math.abs(b.logicalPose().position().z()-initialZ)<12);
                if(eng.brennt()){stage="ascent_fuel";must(eng.tank.getFluidAmount()>0&&eng.tank.getFluidAmount()<4000);burnSamples++;}
                else{stage="ascent_ignition";must(elapsed<20);}
                stage="ascent_gain";if(elapsed==100)must(maxY>initialY+5);return;
            }
            stage="orbit_dimension";must(b.getLevel()==orbit);
            stage="orbit_burn";must(burnSamples>=20);
            stage="orbit_altitude";must(maxY>500);
            stage="orbit_fuel";must(eng.tank.getFluidAmount()>0&&eng.tank.getFluidAmount()<4000);
            stage="orbit_cutoff";must(!eng.brennt());advance(3);return;
        }
        stage="orbital_hold";var b=body(orbit);var eng=engine(b);observedBody=b;observedEngine=eng;must(b.logicalPose().position().isFinite()&&Math.abs(b.logicalPose().position().y()-150)<4&&!eng.brennt()&&eng.tank.getFluidAmount()>0&&eng.tank.getFluidAmount()<4000);for(var c:cells.entrySet())must(orbit.getBlockState(b.getPlot().getCenterBlock().offset(c.getKey())).is(c.getValue().getBlock()));var cargo=chest(orbit,b.getPlot().getCenterBlock().offset(CHEST));must(cargo.getItem(0).is(Items.IRON_INGOT)&&cargo.getItem(0).getCount()==7&&cargo.getItem(8).is(Items.PAPER)&&cargo.getItem(8).getCount()==3);sourceClear();stand(false);if(++stable<20)return;Files.writeString(root.resolve(".ship-id"),identity+"\n",StandardCharsets.US_ASCII,StandardOpenOption.CREATE_NEW,LinkOption.NOFOLLOW_LINKS);System.out.println("TLC_SHIP_SYMMETRIC_SEED_PASS same_uuid=1 blocks=48 native_fuel_spent=1 ascent=1 automatic_orbit=1 cutoff=1 players=0 pilot=0");finish(true);
    }catch(LinkageError ex){failure="linkage";finish(false);}catch(Exception ex){failure=ex.getClass()==IllegalStateException.class&&"guard".equals(ex.getMessage())?"guard":"exception";finish(false);}}
    /** Read-only failure snapshot, finite categorical output only; no extra assertion or mutation. */
    private void observeFailure(){
        burnState=burnSamples==0?"none":burnSamples<20?"some":"sustained";var b=observedBody;var e=observedEngine;if(b==null||e==null)return;
        try{int status=e.statusCode();engineState=switch(status){case 0->"ready";case 1->"burning";case 2->"no_nozzle";case 3->"slow";case 4->"no_fuel";case 5->"no_signal";case 6->"cutoff";case 7->"emergency";default->"unknown";};}catch(Exception|LinkageError ignored){}
        try{int fuel=e.tank.getFluidAmount();fuelState=fuel==0?"empty":fuel==4000?"full":fuel>0&&fuel<4000?"spent":"unknown";}catch(Exception|LinkageError ignored){}
        try{var l=b.getLevel();var p=b.getPlot().getCenterBlock();int sig=l.getBestNeighborSignal(p.offset(ENGINE));signalState=sig==0?"zero":sig==15?"full":sig>0&&sig<15?"partial":"unknown";var st=l.getBlockState(p.offset(THROTTLE));leverState=st.is(Blocks.LEVER)?st.getValue(LeverBlock.POWERED)?"on":"off":"absent";}catch(Exception|LinkageError ignored){}
        try{double y=b.logicalPose().position().y();if(Double.isFinite(y))motionState=b.getLevel()==orbit?"orbit":y<initialY-3?"below":y>initialY+5?"above":"near";}catch(Exception|LinkageError ignored){}
    }
    private void finish(boolean ok){if(finished)return;finished=true;if(!ok){observeFailure();System.out.println("TLC_SHIP_SYMMETRIC_DIAG failure="+failure+" engine="+engineState+" fuel="+fuelState+" signal="+signalState+" lever="+leverState+" motion="+motionState+" burn="+burnState+" mass="+massState+" orientation="+orientationState);System.out.println("TLC_SHIP_SYMMETRIC_REFUSED stage="+stage);}if(server!=null&&scoped){for(var h:held)h.level.getChunkSource().removeRegionTicket(T,h.pos,2,h.pos,false);held.clear();server.halt(false);}}
}
