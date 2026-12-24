package fr.tlc.habitat;

import earth.terrarium.adastra.api.systems.OxygenApi;
import earth.terrarium.adastra.common.blockentities.base.RedstoneControl;
import earth.terrarium.adastra.common.blockentities.machines.CoalGeneratorBlockEntity;
import earth.terrarium.adastra.common.blockentities.machines.OxygenDistributorBlockEntity;
import earth.terrarium.common_storage_lib.resources.fluid.FluidResource;
import earth.terrarium.common_storage_lib.resources.fluid.util.FluidAmounts;
import earth.terrarium.common_storage_lib.storage.base.UpdateManager;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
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
import net.minecraft.world.level.block.DoorBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.AttachFace;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.DoubleBlockHalf;
import net.minecraft.world.level.material.Fluids;
import net.minecraft.world.level.storage.LevelResource;
import net.minecraft.world.phys.AABB;
import net.neoforged.fml.ModList;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.server.ServerStartedEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/** Fixed native lunar habitat only. No fake player, no direct ambient O2 write, no simulated CO2/pressure. */
@Mod("tlc_adastra_habitat_proof")
public final class AdAstraHabitatProof {
    private static final boolean ACTIVATION=false;
    private static final String P="tlc.adastra.habitat.", WORLD="tlc-adastra-habitat";
    private static final long SEED=5582642026L;
    private static final int Y=280;
    private static final BlockPos A=new BlockPos(4,Y,4),B=new BlockPos(10,Y,4);
    private static final BlockPos INNER=new BlockPos(10,Y+1,7),OUTER=new BlockPos(16,Y+1,7);
    private static final BlockPos EXTERIOR=new BlockPos(18,Y+2,7);
    private static final AABB ZONE=new AABB(3,Y-1,3,20,Y+7,11);
    private static final TicketType<ChunkPos> T=TicketType.create("tlc_adastra_habitat",Comparator.comparingLong(ChunkPos::toLong));
    private static final long STOCK=3000;
    private final Set<ChunkPos> held=new LinkedHashSet<>();
    private DedicatedServer server;private ServerLevel level;private Path root;private String mode,nonce,stage="scope";
    private long started,phaseAt;private int phase,stable;private boolean finished,scoped;
    private record Supply(long water,long oxygen,long energy,int coal){long potential(){return Math.addExact(water,Math.multiplyExact(25,oxygen));}}
    public AdAstraHabitatProof(){if(ACTIVATION&&Boolean.getBoolean(P+"armed")){NeoForge.EVENT_BUS.addListener(this::started);NeoForge.EVENT_BUS.addListener(this::tick);}}
    private static void must(boolean c){if(!c)throw new IllegalStateException("guard");}
    private static boolean mod(String id,String expected){return ModList.get().getModContainerById(id).map(m->expected.equals(m.getModInfo().getVersion().toString())).orElse(false);}
    private void scope(){var p=server.getProperties();var ps=server.getPlayerList();
        must(server.isSameThread()&&server.usesAuthentication()&&p.onlineMode&&p.enforceSecureProfile&&ps.getPlayerCount()==0&&level.players().isEmpty()
            &&WORLD.equals(p.levelName)&&"127.0.0.1".equals(p.serverIp)&&"127.0.0.1".equals(server.getLocalIp())&&p.serverPort==0
            &&!p.enableRcon&&!p.enableQuery&&!p.enableStatus&&!p.enableJmxMonitoring&&p.enforceWhitelist&&ps.isUsingWhitelist()&&ps.getWhiteListNames().length==0&&ps.getOps().getUserList().length==0
            &&p.maxPlayers==1&&level.getSeed()==SEED&&level.dimension().location().toString().equals("ad_astra:moon")&&level.getForcedChunks().isEmpty());
        must(mod("minecraft","1.21.1")&&mod("neoforge","21.1.268")&&mod("ad_astra","1.16.26")&&mod("resourcefullib","3.0.12")&&mod("resourcefulconfig","3.0.11")&&mod("common_storage_lib","0.0.10")
            &&!ModList.get().isLoaded("create")&&!ModList.get().isLoaded("sable")&&!ModList.get().isLoaded("astronautics")&&!ModList.get().isLoaded("tlc_atlas")&&!ModList.get().isLoaded("tlc_expedition"));
    }
    private String exact(Path p,int limit)throws Exception{must(p.toRealPath().equals(p)&&Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS)&&Files.size(p)>0&&Files.size(p)<=limit);try(var in=Files.newInputStream(p,LinkOption.NOFOLLOW_LINKS)){byte[] b=in.readNBytes(limit+1);must(b.length<=limit);return new String(b,StandardCharsets.US_ASCII);}}
    private void started(ServerStartedEvent e){if(!(e.getServer() instanceof DedicatedServer d))return;server=d;try{
        for(var key:d.levelKeys())if(key.location().toString().equals("ad_astra:moon"))level=d.getLevel(key);must(level!=null);scope();
        mode=System.getProperty(P+"mode","");nonce=System.getProperty(P+"nonce","");root=Path.of(System.getProperty(P+"root",""));must(Set.of("seed","cold").contains(mode)&&nonce.matches("[a-f0-9]{32}")&&root.isAbsolute()&&root.normalize().equals(root)&&root.toRealPath().equals(root)&&root.getFileName().toString().equals(WORLD+"-"+nonce)&&Path.of(".").toRealPath().equals(root));
        must(root.resolve(WORLD).toRealPath().equals(root.resolve(WORLD))&&server.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize().equals(root.resolve(WORLD)));
        must(exact(root.resolve(".tlc-seal"),128).equals("TLC_ADASTRA_HABITAT "+mode+" "+nonce+"\n"));
        scoped=true;stage="world";if(mode.equals("seed")){must(!Files.exists(root.resolve(".habitat"),LinkOption.NOFOLLOW_LINKS));level.getGameRules().getRule(GameRules.RULE_DOMOBSPAWNING).set(false,server);level.getGameRules().getRule(GameRules.RULE_DOFIRETICK).set(false,server);}else exact(root.resolve(".habitat"),256);
        for(int x=0;x<=1;x++)for(int z=0;z<=1;z++){var c=new ChunkPos(x,z);held.add(c);level.getChunkSource().addRegionTicket(T,c,2,c,false);}
        started=System.nanoTime();phaseAt=level.getGameTime();System.out.println("TLC_ADASTRA_HABITAT_SCOPE mode="+mode+" players=0");
    }catch(Exception ex){finish(false);}}
    private static BlockState block(String id){var key=ResourceLocation.parse(id);var b=BuiltInRegistries.BLOCK.get(key);must(BuiltInRegistries.BLOCK.getKey(b).equals(key));return b.defaultBlockState();}
    private void place(BlockPos p,BlockState b){must(level.getBlockState(p).isAir()&&level.getBlockEntity(p)==null&&level.setBlockAndUpdate(p,b));}
    private BlockPos distributor(BlockPos room){return room.offset(1,1,1);}
    private BlockPos generator(BlockPos room){return room.offset(2,1,1);}
    private BlockPos point(BlockPos room){return room.offset(3,2,3);}
    private OxygenDistributorBlockEntity distro(BlockPos room){var b=level.getBlockEntity(distributor(room));must(b instanceof OxygenDistributorBlockEntity);return (OxygenDistributorBlockEntity)b;}
    private CoalGeneratorBlockEntity gen(BlockPos room){var b=level.getBlockEntity(generator(room));must(b instanceof CoalGeneratorBlockEntity);return (CoalGeneratorBlockEntity)b;}
    private static FluidResource water(){return FluidResource.of(Fluids.WATER);}
    private static FluidResource oxygen(){var key=ResourceLocation.parse("ad_astra:oxygen");var f=BuiltInRegistries.FLUID.get(key);must(BuiltInRegistries.FLUID.getKey(f).equals(key));return FluidResource.of(f);}
    private static long stock(){return FluidAmounts.toPlatformAmount(STOCK);}
    private static boolean shell(int x,int y,int z){return x==4||x==10||x==16||y==Y||y==Y+5||z==4||z==10;}
    private boolean doorCell(BlockPos p){return p.equals(INNER)||p.equals(INNER.above())||p.equals(OUTER)||p.equals(OUTER.above());}
    private void geometry(boolean build){for(int x=4;x<=16;x++)for(int y=Y;y<=Y+5;y++)for(int z=4;z<=10;z++){var p=new BlockPos(x,y,z);if(shell(x,y,z)&&!doorCell(p)){if(build)place(p,Blocks.STONE.defaultBlockState());else must(level.getBlockState(p).is(Blocks.STONE));}}}
    private void doorSeed(BlockPos p){var s=block("ad_astra:steel_door");must(s.getBlock() instanceof DoorBlock);s=s.setValue(DoorBlock.FACING,Direction.EAST).setValue(DoorBlock.OPEN,false).setValue(DoorBlock.POWERED,false);place(p,s.setValue(DoorBlock.HALF,DoubleBlockHalf.LOWER));place(p.above(),s.setValue(DoorBlock.HALF,DoubleBlockHalf.UPPER));}
    private boolean doorOpen(BlockPos p){var a=level.getBlockState(p);var b=level.getBlockState(p.above());must(a.is(block("ad_astra:steel_door").getBlock())&&b.is(a.getBlock())&&a.getValue(DoorBlock.HALF)==DoubleBlockHalf.LOWER&&b.getValue(DoorBlock.HALF)==DoubleBlockHalf.UPPER&&a.getValue(DoorBlock.OPEN).equals(b.getValue(DoorBlock.OPEN)));return a.getValue(DoorBlock.OPEN);}
    private void door(BlockPos p,boolean open){must(p.equals(OUTER)||p.equals(INNER));if(open)must(!doorOpen(p.equals(OUTER)?INNER:OUTER));var old=level.getBlockState(p);must(old.getBlock() instanceof DoorBlock);((DoorBlock)old.getBlock()).setOpen(null,level,old,p,open);must(doorOpen(p)==open);}
    private void fill(BlockPos r){var d=distro(r);var s=d.getFluidContainer();must(s.size()==2&&d.getEnergyStorage().getStoredAmount()==0&&stock()>0);var resources=List.of(water(),oxygen());for(int i=0;i<2;i++){var f=resources.get(i);long n=stock();must(s.getAmount(i)==0&&s.isResourceValid(i,f)&&s.getLimit(i,f)==n&&s.insert(i,f,n,true)==n&&s.getAmount(i)==0&&s.insert(i,f,n,false)==n&&s.getAmount(i)==n&&f.equals(s.getResource(i)));}UpdateManager.batch(s);d.setChanged();
        var g=gen(r);must(g.getEnergyStorage().getStoredAmount()==0&&g.getItem(1).isEmpty());g.setItem(1,new ItemStack(Items.COAL,32));g.setChanged();must(g.getItem(1).is(Items.COAL)&&g.getItem(1).getCount()==32);
        must(d.getRedstoneControl()==RedstoneControl.ALWAYS_ON&&g.getRedstoneControl()==RedstoneControl.ALWAYS_ON);
    }
    private void setup(){must(level.getEntitiesOfClass(Entity.class,ZONE).isEmpty()&&!OxygenApi.API.hasOxygen(level));for(int x=3;x<=19;x++)for(int y=Y-1;y<=Y+6;y++)for(int z=3;z<=10;z++)must(level.getBlockState(new BlockPos(x,y,z)).isAir());geometry(true);doorSeed(INNER);doorSeed(OUTER);must(!doorOpen(INNER)&&!doorOpen(OUTER));
        for(var r:List.of(A,B)){place(distributor(r),block("ad_astra:oxygen_distributor").setValue(BlockStateProperties.ATTACH_FACE,AttachFace.FLOOR).setValue(BlockStateProperties.HORIZONTAL_FACING,Direction.NORTH));place(generator(r),block("ad_astra:coal_generator").setValue(BlockStateProperties.HORIZONTAL_FACING,Direction.NORTH));fill(r);}
    }
    private Supply supply(BlockPos r){var d=distro(r);var s=d.getFluidContainer();var g=gen(r);long w=s.getAmount(0),o=s.getAmount(1),en=d.getEnergyStorage().getStoredAmount();int coal=g.getItem(1).getCount();must(s.size()==2&&w>=0&&w<=stock()&&o>=0&&o<=stock()&&en>=0&&en<=d.getEnergyStorage().getCapacity()&&coal>0&&coal<=32&&g.getItem(1).is(Items.COAL)&&(w==0||water().equals(s.getResource(0)))&&(o==0||oxygen().equals(s.getResource(1))));return new Supply(w,o,en,coal);}
    private boolean o2(BlockPos p){return OxygenApi.API.hasOxygen(level,p);}
    private boolean both(){return o2(point(A))&&o2(point(B))&&!o2(EXTERIOR)&&distro(A).distributedBlocksCount()>0&&distro(B).distributedBlocksCount()>0&&distro(A).isLit()&&distro(B).isLit();}
    private void advance(int next){phase=next;phaseAt=level.getGameTime();stable=0;}
    private void mark(Supply a,Supply b)throws Exception{must(a.oxygen>0&&b.oxygen>0&&a.energy>0&&b.energy>0&&a.coal<32&&b.coal<32&&a.water<stock()&&b.water<stock()&&a.potential()<26*stock()&&b.potential()<26*stock());String v=String.format(Locale.ROOT,"%d %d %d %d %d %d %d %d%n",a.water,a.oxygen,a.energy,a.coal,b.water,b.oxygen,b.energy,b.coal);Files.writeString(root.resolve(".habitat"),v,StandardCharsets.US_ASCII,StandardOpenOption.CREATE_NEW,LinkOption.NOFOLLOW_LINKS);}
    private Supply[] previous()throws Exception{String raw=exact(root.resolve(".habitat"),256);must(raw.matches("(?:0|[1-9][0-9]{0,12})(?: (?:0|[1-9][0-9]{0,12})){7}\\n"));String[] n=raw.trim().split(" ");Supply[] s=new Supply[2];for(int i=0;i<2;i++){int j=i*4;s[i]=new Supply(Long.parseLong(n[j]),Long.parseLong(n[j+1]),Long.parseLong(n[j+2]),Integer.parseInt(n[j+3]));must(s[i].oxygen>0&&s[i].energy>0&&s[i].coal>0&&s[i].coal<32&&s[i].water<stock()&&s[i].potential()<26*stock());}return s;}
    private void tick(ServerTickEvent.Post e){if(!scoped||finished||e.getServer()!=server)return;try{scope();must(System.nanoTime()-started<120_000_000_000L&&!level.getGameRules().getBoolean(GameRules.RULE_DOMOBSPAWNING)&&!level.getGameRules().getBoolean(GameRules.RULE_DOFIRETICK)&&level.getEntitiesOfClass(Entity.class,ZONE).isEmpty());long elapsed=level.getGameTime()-phaseAt;must(elapsed>=0&&elapsed<600);
        if(phase==0){if(!held.stream().allMatch(c->level.getChunkSource().getChunkNow(c.x,c.z)!=null&&level.getChunkSource().isPositionTicking(c.toLong())))return;stage="fixture";if(mode.equals("seed"))setup();else{geometry(false);must(!doorOpen(INNER)&&!doorOpen(OUTER));previous();}advance(1);return;}
        Supply a=supply(A),b=supply(B);must(!doorOpen(INNER));
        if(mode.equals("cold")){stage="cold_supply";var old=previous();must(!doorOpen(OUTER)&&a.oxygen>0&&b.oxygen>0&&a.potential()<=old[0].potential()&&b.potential()<=old[1].potential()&&a.coal<=old[0].coal&&b.coal<=old[1].coal);if(!both()){stable=0;return;}if(++stable>=20){must(a.potential()<old[0].potential()&&b.potential()<old[1].potential()&&a.energy>0&&b.energy>0);System.out.println("TLC_ADASTRA_HABITAT_COLD_PASS rooms=2 supply_retained=1 native_o2=1 native_consumption=1 players=0");finish(true);}return;}
        if(phase==1){stage="oxygen";must(!doorOpen(OUTER));if(!both()||a.water>=stock()||b.water>=stock()||a.coal>=32||b.coal>=32){stable=0;return;}if(++stable<10)return;
            // Deliberate native machine cutoff, no fake actor. Outer door opens only after inner seal is checked.
            distro(B).setRedstoneControl(RedstoneControl.NEVER_ON);distro(B).setChanged();door(OUTER,true);advance(2);return;}
        if(phase==2){stage="sas_isolation";must(doorOpen(OUTER)&&o2(point(A))&&distro(B).getRedstoneControl()==RedstoneControl.NEVER_ON);if(o2(point(B))||o2(EXTERIOR)){stable=0;return;}if(++stable<10)return;door(OUTER,false);distro(B).setRedstoneControl(RedstoneControl.ALWAYS_ON);distro(B).setChanged();advance(3);return;}
        if(phase==3){stage="reoxygenation";must(!doorOpen(OUTER));if(!both()){stable=0;return;}if(++stable<20)return;mark(a,b);System.out.println("TLC_ADASTRA_HABITAT_SEED_PASS rooms=2 native_o2=1 water_used=1 coal_used=1 native_energy=1 sas_isolated=1 reoxygenated=1 players=0");finish(true);}
    }catch(Exception ex){finish(false);}}
    private void finish(boolean ok){if(finished)return;finished=true;if(!ok)System.out.println("TLC_ADASTRA_HABITAT_REFUSED stage="+stage);if(server!=null&&scoped){for(var c:held)level.getChunkSource().removeRegionTicket(T,c,2,c,false);held.clear();server.halt(false);}}
}
