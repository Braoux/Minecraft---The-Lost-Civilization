package fr.tlc.space;

import dev.egg.dimensionalsable.SubLevelWarper;
import dev.ryanhcode.sable.api.SubLevelAssemblyHelper;
import dev.ryanhcode.sable.api.sublevel.SubLevelContainer;
import dev.ryanhcode.sable.companion.math.BoundingBox3i;
import dev.ryanhcode.sable.sublevel.ServerSubLevel;
import de.redstonewolf.aeronauten.inhalt.NavigationscomputerBlockEntity;
import de.redstonewolf.aeronauten.inhalt.FlugsteuerungBlockEntity;
import de.redstonewolf.aeronauten.welt.Himmelskoerper;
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

/** CLOSED native sublevel transfer only. No flight physics, players, commands, life support or campaign. */
@Mod("tlc_ship_transfer_proof")
public final class ShipTransferProof {
    private static final boolean ACTIVATION=false;
    private static final String P="tlc.ship.transfer.", WORLD="tlc-ship-transfer";
    private static final long SEED=3395582026L;
    private static final BlockPos SURFACE=new BlockPos(0,100,40), ORBIT=new BlockPos(0,150,40);
    private static final BlockPos CHEST=new BlockPos(0,1,2), NAV=new BlockPos(-2,1,-2), PILOT=new BlockPos(2,1,-2);
    private static final TicketType<ChunkPos> T=TicketType.create("tlc_ship_transfer",Comparator.comparingLong(ChunkPos::toLong));
    private static final AABB SURFACE_BOX=new AABB(-5,88,34,6,111,47), ORBIT_BOX=new AABB(-5,140,34,6,160,47);
    private record Held(ServerLevel level,ChunkPos pos){}
    private final Map<BlockPos,BlockState> cells=new LinkedHashMap<>();private final Set<Held> held=new LinkedHashSet<>();
    private DedicatedServer server;private ServerLevel surface,orbit;private Path root;private String mode,nonce,stage="scope";private UUID identity;
    private long started,phaseAt;private int phase,stable;private boolean finished,scoped;
    public ShipTransferProof(){if(ACTIVATION&&Boolean.getBoolean(P+"armed")){NeoForge.EVENT_BUS.addListener(this::started);NeoForge.EVENT_BUS.addListener(this::tick);}}
    private static void must(boolean c){if(!c)throw new IllegalStateException("guard");}
    private static boolean mod(String id,String expected){return ModList.get().getModContainerById(id).map(m->expected.equals(m.getModInfo().getVersion().toString())).orElse(false);}
    private void scope(){var p=server.getProperties();var ps=server.getPlayerList();must(server.isSameThread()&&server.usesAuthentication()&&p.onlineMode&&p.enforceSecureProfile&&ps.getPlayerCount()==0&&p.maxPlayers==1&&WORLD.equals(p.levelName)&&"127.0.0.1".equals(p.serverIp)&&"127.0.0.1".equals(server.getLocalIp())&&p.serverPort==0&&!p.enableRcon&&!p.enableQuery&&!p.enableStatus&&!p.enableJmxMonitoring&&p.enforceWhitelist&&ps.isUsingWhitelist()&&ps.getWhiteListNames().length==0&&ps.getOps().getUserList().length==0);
        must(surface.getSeed()==SEED&&orbit.getSeed()==SEED&&surface.getForcedChunks().isEmpty()&&orbit.getForcedChunks().isEmpty()&&surface.players().isEmpty()&&orbit.players().isEmpty());
        must(mod("minecraft","1.21.1")&&mod("neoforge","21.1.268")&&mod("create","6.0.10")&&mod("sable","2.0.6")&&mod("aeronautics_bundled","1.3.3")&&mod("create_aeronauten","0.2.0-alpha6c")&&mod("dimensional_sable","1.1.0")&&!ModList.get().isLoaded("ad_astra")&&!ModList.get().isLoaded("astronautics")&&!ModList.get().isLoaded("tlc_atlas")&&!ModList.get().isLoaded("tlc_expedition"));}
    private static String exact(Path p,int limit)throws Exception{must(p.toRealPath().equals(p)&&Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS)&&Files.size(p)>0&&Files.size(p)<=limit);try(var in=Files.newInputStream(p,LinkOption.NOFOLLOW_LINKS)){byte[] b=in.readNBytes(limit+1);must(b.length<=limit);return new String(b,StandardCharsets.US_ASCII);}}
    private void started(ServerStartedEvent e){if(!(e.getServer() instanceof DedicatedServer d))return;server=d;try{surface=d.overworld();for(var key:d.levelKeys())if(key.location().toString().equals("create_aeronauten:erdorbit"))orbit=d.getLevel(key);must(orbit!=null);scope();mode=System.getProperty(P+"mode","");nonce=System.getProperty(P+"nonce","");root=Path.of(System.getProperty(P+"root",""));must(Set.of("seed","cold").contains(mode)&&nonce.matches("[0-9a-f]{32}")&&root.isAbsolute()&&root.normalize().equals(root)&&root.toRealPath().equals(root)&&root.getFileName().toString().equals(WORLD+"-"+nonce)&&Path.of(".").toRealPath().equals(root));must(root.resolve(WORLD).toRealPath().equals(root.resolve(WORLD))&&server.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize().equals(root.resolve(WORLD)));must(exact(root.resolve(".tlc-seal"),128).equals("TLC_SHIP_TRANSFER "+mode+" "+nonce+"\n"));
        scoped=true;stage="world";if(mode.equals("seed")){must(!Files.exists(root.resolve(".ship-id"),LinkOption.NOFOLLOW_LINKS));surface.getGameRules().getRule(GameRules.RULE_DOMOBSPAWNING).set(false,server);surface.getGameRules().getRule(GameRules.RULE_DOFIRETICK).set(false,server);}else{var v=exact(root.resolve(".ship-id"),64);must(v.matches("[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}\\n"));identity=UUID.fromString(v.trim());}
        fixture();for(var level:List.of(surface,orbit))for(int x=-1;x<=0;x++)for(int z=2;z<=3;z++){var c=new ChunkPos(x,z);held.add(new Held(level,c));level.getChunkSource().addRegionTicket(T,c,2,c,false);}started=System.nanoTime();phaseAt=surface.getGameTime();System.out.println("TLC_SHIP_TRANSFER_SCOPE mode="+mode+" players=0");}catch(Exception ex){finish(false);}}
    private static BlockState block(String id){var key=ResourceLocation.parse(id);var b=BuiltInRegistries.BLOCK.get(key);must(BuiltInRegistries.BLOCK.getKey(b).equals(key));return b.defaultBlockState();}
    private void add(BlockPos p,BlockState s){must(cells.put(p,s)==null);}
    private void fixture(){for(int x=-2;x<=2;x++)for(int z=-3;z<=3;z++)add(new BlockPos(x,0,z),Blocks.IRON_BLOCK.defaultBlockState());for(int x:new int[]{-2,2})for(int z:new int[]{-3,3})add(new BlockPos(x,1,z),Blocks.IRON_BLOCK.defaultBlockState());
        add(NAV,block("create_aeronauten:navigationscomputer"));add(PILOT,block("create_aeronauten:flugsteuerung"));add(CHEST,Blocks.CHEST.defaultBlockState());add(new BlockPos(-2,1,2),block("create_aeronauten:akku"));add(new BlockPos(2,1,2),block("create_aeronauten:sauerstoffkompressor"));
        add(new BlockPos(-1,1,-1),block("create:blue_seat"));add(new BlockPos(1,1,-1),block("create:red_seat"));add(new BlockPos(-1,1,1),block("create:yellow_seat"));add(new BlockPos(1,1,1),block("create:green_seat"));must(cells.size()==48);}
    private void air(ServerLevel l,BlockPos a){for(int x=-4;x<=4;x++)for(int y=-3;y<=6;y++)for(int z=-4;z<=4;z++){var p=a.offset(x,y,z);must(l.getBlockState(p).isAir()&&l.getBlockEntity(p)==null);}}
    private List<ServerSubLevel> bodies(){var all=new ArrayList<ServerSubLevel>();for(var key:server.levelKeys()){var l=server.getLevel(key);must(l!=null);var c=SubLevelContainer.getContainer(l);must(c!=null);for(var b:c.getAllSubLevels())if(!b.isRemoved())all.add(b);}return all;}
    private ServerSubLevel body(ServerLevel wanted){var all=bodies();must(all.size()==1&&identity.equals(all.getFirst().getUniqueId())&&all.getFirst().getLevel()==wanted);var b=all.getFirst();must(SubLevelWarper.getSubLevelGroup(b).equals(List.of(b)));return b;}
    private ChestBlockEntity chest(ServerLevel l,BlockPos p){var b=l.getBlockEntity(p);must(b instanceof ChestBlockEntity);return (ChestBlockEntity)b;}
    private NavigationscomputerBlockEntity nav(ServerLevel l,BlockPos p){var b=l.getBlockEntity(p);must(b instanceof NavigationscomputerBlockEntity);return (NavigationscomputerBlockEntity)b;}
    private Vec3 anchor(ServerSubLevel b){return b.logicalPose().transformPosition(Vec3.atCenterOf(b.getPlot().getCenterBlock()));}
    private void verify(ServerSubLevel b,BlockPos expect,double tolerance){var l=b.getLevel();var plot=b.getPlot().getCenterBlock();must(anchor(b).distanceTo(Vec3.atCenterOf(expect))<=tolerance&&b.logicalPose().orientation().isFinite()&&b.logicalPose().position().isFinite());for(var c:cells.entrySet())must(l.getBlockState(plot.offset(c.getKey())).is(c.getValue().getBlock()));
        var c=chest(l,plot.offset(CHEST));must(c.getItem(0).is(Items.IRON_INGOT)&&c.getItem(0).getCount()==7&&c.getItem(8).is(Items.PAPER)&&c.getItem(8).getCount()==3);for(int i=0;i<c.getContainerSize();i++)if(i!=0&&i!=8)must(c.getItem(i).isEmpty());must(nav(l,plot.offset(NAV)).ziel()==Himmelskoerper.ERDE&&l.getBlockEntity(plot.offset(PILOT)) instanceof FlugsteuerungBlockEntity);}
    private void stand(boolean build){for(int x=-4;x<=4;x++)for(int z=-4;z<=4;z++){var p=SURFACE.offset(x,-4,z);if(build)must(surface.getBlockState(p).isAir()&&surface.getBlockEntity(p)==null&&surface.setBlockAndUpdate(p,Blocks.STONE.defaultBlockState()));else must(surface.getBlockState(p).is(Blocks.STONE));}}
    private ServerSubLevel seed(){must(bodies().isEmpty());air(surface,SURFACE);air(orbit,ORBIT);stand(true);for(var c:cells.entrySet()){var p=SURFACE.offset(c.getKey());must(surface.setBlockAndUpdate(p,c.getValue()));}var storage=chest(surface,SURFACE.offset(CHEST));storage.setItem(0,new ItemStack(Items.IRON_INGOT,7));storage.setItem(8,new ItemStack(Items.PAPER,3));storage.setChanged();nav(surface,SURFACE.offset(NAV)).setzeZiel(Himmelskoerper.ERDE);
        var source=cells.keySet().stream().map(SURFACE::offset).toList();var box=new BoundingBox3i(-2,SURFACE.getY(),37,2,SURFACE.getY()+1,43);var b=SubLevelAssemblyHelper.assembleBlocks(surface,SURFACE,source,box);must(b!=null);identity=b.getUniqueId();must(identity!=null&&body(surface)==b);verify(b,SURFACE,0.05);air(surface,SURFACE);return b;}
    private void transfer(ServerSubLevel b,ServerLevel to,BlockPos dest){must(body(b.getLevel())==b&&to!=b.getLevel());air(to,dest);var a=anchor(b);var nativePosition=b.logicalPose().position();var target=new Vector3d(dest.getX()+.5+nativePosition.x()-a.x,dest.getY()+.5+nativePosition.y()-a.y,dest.getZ()+.5+nativePosition.z()-a.z);must(target.isFinite()&&target.distance(dest.getX()+.5,dest.getY()+.5,dest.getZ()+.5)<8);must(SubLevelWarper.warpConnectedSubLevels(b,to,target)==1);}
    private void advance(int p){phase=p;phaseAt=surface.getGameTime();stable=0;}
    private void tick(ServerTickEvent.Post e){if(!scoped||finished||e.getServer()!=server)return;try{scope();must(System.nanoTime()-started<120_000_000_000L&&!surface.getGameRules().getBoolean(GameRules.RULE_DOMOBSPAWNING)&&!surface.getGameRules().getBoolean(GameRules.RULE_DOFIRETICK));long elapsed=surface.getGameTime()-phaseAt;must(elapsed>=0&&elapsed<600);if(!held.stream().allMatch(h->h.level.getChunkSource().getChunkNow(h.pos.x,h.pos.z)!=null&&h.level.getChunkSource().isPositionTicking(h.pos.toLong())))return;
        must(surface.getEntitiesOfClass(Entity.class,SURFACE_BOX).isEmpty()&&orbit.getEntitiesOfClass(Entity.class,ORBIT_BOX).isEmpty());
        if(phase==0){if(mode.equals("seed")){stage="assemble";var b=seed();stage="outbound";transfer(b,orbit,ORBIT);advance(1);}else{stage="cold_wait";if(bodies().isEmpty())return;stage="cold_identity";var b=body(orbit);verify(b,ORBIT,3.0);air(surface,SURFACE);stand(false);stage="return";transfer(b,surface,SURFACE);advance(1);}return;}
        if(mode.equals("seed")){stage="orbit_identity";var b=body(orbit);verify(b,ORBIT,3.0);air(surface,SURFACE);if(++stable<20)return;Files.writeString(root.resolve(".ship-id"),identity+"\n",StandardCharsets.US_ASCII,StandardOpenOption.CREATE_NEW,LinkOption.NOFOLLOW_LINKS);System.out.println("TLC_SHIP_TRANSFER_SEED_PASS same_uuid=1 blocks=48 cargo=1 orbit=1 players=0 flight=0");finish(true);}
        else{stage="return_identity";var b=body(surface);verify(b,SURFACE,4.0);air(orbit,ORBIT);stand(false);if(++stable<20)return;must(exact(root.resolve(".ship-id"),64).equals(identity+"\n"));System.out.println("TLC_SHIP_TRANSFER_COLD_PASS same_uuid=1 blocks=48 cargo=1 returned=1 players=0 flight=0");finish(true);}
    }catch(Exception ex){finish(false);}}
    private void finish(boolean ok){if(finished)return;finished=true;if(!ok)System.out.println("TLC_SHIP_TRANSFER_REFUSED stage="+stage);if(server!=null&&scoped){for(var h:held)h.level.getChunkSource().removeRegionTicket(T,h.pos,2,h.pos,false);held.clear();server.halt(false);}}
}
