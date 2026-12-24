package fr.tlc.habitat;

import com.encdata.astronautics.api.atmosphere.*;
import com.encdata.astronautics.content.blocks.atmospheric_control.AtmosphericControlUnitBlockEntity;
import com.encdata.astronautics.content.blocks.co2_scrubber.CarbonDioxideScrubberBlockEntity;
import com.simibubi.create.content.kinetics.motor.CreativeMotorBlockEntity;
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
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.animal.Cow;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.storage.LevelResource;
import net.minecraft.world.phys.AABB;
import net.neoforged.fml.ModList;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.server.ServerStartedEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/** Disposable native fixed two-room habitat. No movement, players, scripts, artificial room gas or fake ticks. */
@Mod("tlc_habitat_proof")
public final class HabitatProof {
    private static final boolean ACTIVATION=false;
    private static final String P="tlc.habitat.qa.", WORLD="tlc-habitat-proof";
    private static final long SEED=558339120L;
    private static final int Y=280;
    private static final BlockPos A=new BlockPos(4,Y,4), B=new BlockPos(12,Y,4);
    private static final TicketType<ChunkPos> T=TicketType.create("tlc_habitat_proof",Comparator.comparingLong(ChunkPos::toLong));
        private static final AABB ZONE=new AABB(3,Y-1,3,18,Y+7,10);
    private DedicatedServer server; private ServerLevel level; private Path root; private String mode,nonce;
    private Cow cow; private long began,phaseAt;private int phase,stable;private double co2Before,co2Peak;private boolean finished,scoped;
    private String stage="scope";
    public HabitatProof(){if(ACTIVATION&&Boolean.getBoolean(P+"armed")){NeoForge.EVENT_BUS.addListener(this::started);NeoForge.EVENT_BUS.addListener(this::tick);}}
    private static void must(boolean c){if(!c)throw new IllegalStateException("guard");}
    private static boolean mod(String id,String expected){return ModList.get().getModContainerById(id).map(m->expected.equals(m.getModInfo().getVersion().toString())).orElse(false);}
    private void scope(){var p=server.getProperties();var ps=server.getPlayerList();
        must(server.isSameThread()&&server.usesAuthentication()&&p.onlineMode&&p.enforceSecureProfile&&ps.getPlayerCount()==0&&level.players().isEmpty()
             &&WORLD.equals(p.levelName)&&"127.0.0.1".equals(p.serverIp)&&"127.0.0.1".equals(server.getLocalIp())&&p.serverPort==0
             &&!p.enableRcon&&!p.enableQuery&&!p.enableStatus&&!p.enableJmxMonitoring&&p.enforceWhitelist&&ps.isUsingWhitelist()&&ps.getWhiteListNames().length==0&&ps.getOps().getUserList().length==0
             &&level.getSeed()==SEED&&level.dimension().location().toString().equals("astronautics:moon")&&level.getForcedChunks().isEmpty());
        must(mod("minecraft","1.21.1")&&mod("neoforge","21.1.268")&&mod("create","6.0.10")&&mod("sable","2.0.6")&&mod("aeronautics_bundled","1.3.3")&&mod("astronautics","0.6")&&mod("dimensional_sable","1.1.0")&&mod("panelworks","1.2")
             &&!ModList.get().isLoaded("ad_astra")&&!ModList.get().isLoaded("create_aeronauten")&&!ModList.get().isLoaded("tlc_atlas")&&!ModList.get().isLoaded("tlc_expedition"));
    }
    private void started(ServerStartedEvent e){if(!(e.getServer() instanceof DedicatedServer d))return;server=d;try{
        level=null;for(var key:d.levelKeys())if(key.location().toString().equals("astronautics:moon"))level=d.getLevel(key);must(level!=null);scope();
        mode=System.getProperty(P+"mode","");nonce=System.getProperty(P+"nonce","");root=Path.of(System.getProperty(P+"root",""));must(Set.of("seed","cold").contains(mode)&&nonce.matches("[0-9a-f]{32}")&&root.isAbsolute()&&root.normalize().equals(root)&&root.toRealPath().equals(root)&&root.getFileName().toString().equals(WORLD+"-"+nonce)&&Path.of("").toRealPath().equals(root));
        must(root.resolve(WORLD).toRealPath().equals(root.resolve(WORLD))&&server.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize().equals(root.resolve(WORLD)));
        Path seal=root.resolve(".tlc-seal");String expected="TLC_HABITAT "+mode+" "+nonce+"\n";must(Files.isRegularFile(seal,LinkOption.NOFOLLOW_LINKS)&&Files.size(seal)==expected.length()&&Files.readString(seal,StandardCharsets.US_ASCII).equals(expected));
        scoped=true;stage="world";if(mode.equals("seed")){must(!Files.exists(root.resolve(".habitat"),LinkOption.NOFOLLOW_LINKS));level.getGameRules().getRule(GameRules.RULE_DOMOBSPAWNING).set(false,server);level.getGameRules().getRule(GameRules.RULE_DOFIRETICK).set(false,server);}else {Path marker=root.resolve(".habitat");must(Files.isRegularFile(marker,LinkOption.NOFOLLOW_LINKS)&&Files.size(marker)>0&&Files.size(marker)<256);}
        for(int x=0;x<=1;x++)for(int z=0;z<=1;z++){var chunk=new ChunkPos(x,z);level.getChunkSource().addRegionTicket(T,chunk,2,chunk,false);}
        began=System.nanoTime();phaseAt=level.getGameTime();System.out.println("TLC_HABITAT_SCOPE mode="+mode+" players=0");
    }catch(Exception ex){finish(false);}}
    private static BlockState block(String id){var key=ResourceLocation.parse(id);var b=BuiltInRegistries.BLOCK.get(key);must(BuiltInRegistries.BLOCK.getKey(b).equals(key));return b.defaultBlockState();}
    private static ItemStack item(String id){var key=ResourceLocation.parse(id);var i=BuiltInRegistries.ITEM.get(key);must(BuiltInRegistries.ITEM.getKey(i).equals(key));return new ItemStack(i);}
    private void place(BlockPos p,BlockState b){must(level.getBlockState(p).isAir()&&level.setBlockAndUpdate(p,b));}
    private BlockPos distributor(BlockPos room){return room.offset(1,2,1);}
    private BlockPos scrubber(){return A.offset(3,2,1);}
    private BlockPos point(BlockPos room){return room.offset(2,2,3);}
    private AtmosphericControlUnitBlockEntity unit(BlockPos room){must(level.getBlockEntity(distributor(room)) instanceof AtmosphericControlUnitBlockEntity);return (AtmosphericControlUnitBlockEntity)level.getBlockEntity(distributor(room));}
    private CarbonDioxideScrubberBlockEntity scrub(){must(level.getBlockEntity(scrubber()) instanceof CarbonDioxideScrubberBlockEntity);return (CarbonDioxideScrubberBlockEntity)level.getBlockEntity(scrubber());}
    private void motor(BlockPos p){place(p,block("create:creative_motor").setValue(BlockStateProperties.FACING,Direction.UP));must(level.getBlockEntity(p) instanceof CreativeMotorBlockEntity);var m=(CreativeMotorBlockEntity)level.getBlockEntity(p);m.generatedSpeed.setValue(32);must(m.getGeneratedSpeed()==32);}
    private static boolean shell(int x,int y,int z){return x==0||x==6||y==0||y==5||z==0||z==5;}
    private void geometry(BlockPos room,boolean build){for(int x=0;x<=6;x++)for(int y=0;y<=5;y++)for(int z=0;z<=5;z++){var p=room.offset(x,y,z);if(shell(x,y,z)){if(build)place(p,Blocks.STONE.defaultBlockState());else must(level.getBlockState(p).is(Blocks.STONE));}}}
    private void setup(){must(level.getEntitiesOfClass(Entity.class,ZONE).isEmpty());for(int x=3;x<=18;x++)for(int y=Y-1;y<=Y+6;y++)for(int z=3;z<=9;z++)must(level.getBlockState(new BlockPos(x,y,z)).isAir());
        geometry(A,true);geometry(B,true);for(var r:List.of(A,B)){place(distributor(r),block("astronautics:oxygen_distributor"));motor(distributor(r).below());var tank=item("astronautics:oxygen_tank");AstronauticsAtmosphereApi.setStoredOxygen(tank,4000);must(AstronauticsAtmosphereApi.getStoredOxygen(tank)==4000&&unit(r).insertOxygenTank(tank));}
        place(scrubber(),block("astronautics:co2_scrubber"));scrub().setItem(0,item("astronautics:co2_filter"));must(!scrub().filter().isEmpty());
    }
    private record Sample(double oxygen,double co2,double pressure,double volume){}
    private Sample sample(BlockPos r){var opt=AstronauticsAtmosphereApi.atmosphereAt(level,point(r));if(opt.isEmpty())return null;var q=opt.get();must(Double.isFinite(q.freeVolumeM3())&&q.freeVolumeM3()>0);if(!q.sealed()||q.leaking())return null;var o=q.gas(AstronauticsAtmosphereApi.OXYGEN);var c=q.gas(AstronauticsAtmosphereApi.CARBON_DIOXIDE);must(Double.isFinite(o.moles())&&Double.isFinite(c.moles())&&Double.isFinite(o.partialPressurePa())&&o.moles()>=0&&c.moles()>=0);return new Sample(o.moles(),c.moles(),o.partialPressurePa(),q.freeVolumeM3());}
    private void advance(int next){phase=next;phaseAt=level.getGameTime();stable=0;}
    private boolean ready(Sample a,Sample b){return a!=null&&b!=null&&a.pressure>=19000&&b.pressure>=19000&&unit(A).isPowered()&&unit(B).isPowered();}
    private void tick(ServerTickEvent.Post e){if(!scoped||finished||e.getServer()!=server)return;try{scope();must(System.nanoTime()-began<180_000_000_000L&&!level.getGameRules().getBoolean(GameRules.RULE_DOMOBSPAWNING)&&!level.getGameRules().getBoolean(GameRules.RULE_DOFIRETICK));
        long elapsed=level.getGameTime()-phaseAt;must(elapsed>=0&&elapsed<1800);
        if(phase==0){if(elapsed<80)return;stage="fixture";if(mode.equals("seed"))setup();else{geometry(A,false);geometry(B,false);must(unit(A).oxygenTank().isEmpty()&&unit(B).oxygenTank().isEmpty()&&scrub().filter().isEmpty()&&level.getEntitiesOfClass(Entity.class,ZONE).isEmpty());}advance(1);return;}
        Sample a=sample(A),b=sample(B);
        if(mode.equals("cold")){stage="cold_atmosphere";if(a==null||b==null||!unit(A).isPowered()||!unit(B).isPowered()||!scrub().isPowered())return;String[] v=Files.readString(root.resolve(".habitat"),StandardCharsets.US_ASCII).trim().split(" ");must(v.length==4);double ao=Double.parseDouble(v[0]),ac=Double.parseDouble(v[1]),bo=Double.parseDouble(v[2]),bc=Double.parseDouble(v[3]);must(Double.isFinite(ao)&&Double.isFinite(ac)&&Double.isFinite(bo)&&Double.isFinite(bc)&&ao>0&&ac>0&&bo>0&&bc>=0);
            must(a.pressure>=19000&&b.pressure>=19000&&Math.abs(a.oxygen-ao)<=1e-4&&Math.abs(a.co2-ac)<=1e-5&&Math.abs(b.oxygen-bo)<=1e-4&&Math.abs(b.co2-bc)<=1e-5);if(++stable>=20){System.out.println("TLC_HABITAT_COLD_PASS rooms=2 gas_restored=1 machines_powered=3 actors=0");finish(true);}return;}
        if(phase==1){stage="oxygen_fill";if(!ready(a,b))return;if(++stable<20)return;must(!scrub().isPowered());co2Before=a.co2;must(Math.abs(a.co2-b.co2)<1e-6);cow=EntityType.COW.create(level);must(cow!=null);cow.setNoAi(true);cow.setPersistenceRequired();var p=point(A).below();cow.moveTo(p.getX()+.5,p.getY(),p.getZ()+.5,0,0);must(level.addFreshEntity(cow));advance(2);return;}
        if(phase==2){stage="co2_breathing";must(ready(a,b)&&cow!=null&&cow.isAlive()&&cow.getHealth()==cow.getMaxHealth()&&!scrub().isPowered());if(a.co2-co2Before<0.003)return;must(Math.abs(b.co2-co2Before)<1e-5);co2Peak=a.co2;cow.discard();cow=null;motor(scrubber().below());advance(3);return;}
        if(phase==3){stage="scrubber_power";must(ready(a,b));if(!scrub().isPowered())return;if(elapsed<40)return;must(Math.abs(a.co2-co2Peak)<1e-5&&a.co2>1e-5&&Math.abs(b.co2-co2Before)<1e-5&&scrub().filter().getDamageValue()==0);unit(A).removeOxygenTank();unit(B).removeOxygenTank();scrub().removeItem(0,1);advance(4);return;}
        if(phase==4){stage="seed_seal";must(a!=null&&b!=null&&a.pressure>=19000&&b.pressure>=19000&&a.oxygen>0&&b.oxygen>0&&a.co2>0&&unit(A).oxygenTank().isEmpty()&&unit(B).oxygenTank().isEmpty()&&scrub().filter().isEmpty()&&level.getEntitiesOfClass(Entity.class,ZONE).isEmpty());if(elapsed<40)return;
            Files.writeString(root.resolve(".habitat"),String.format(Locale.ROOT,"%.12f %.12f %.12f %.12f%n",a.oxygen,a.co2,b.oxygen,b.co2),StandardCharsets.US_ASCII,StandardOpenOption.CREATE_NEW);System.out.println("TLC_HABITAT_SEED_PASS two_sealed_rooms=1 native_o2=1 native_co2=1 powered_scrubber=1 scrub_removal_unproven=1 actors=0");finish(true);}
    }catch(Exception ex){finish(false);}}
    private void finish(boolean ok){if(finished)return;finished=true;if(cow!=null){cow.discard();cow=null;}if(!ok)System.out.println("TLC_HABITAT_REFUSED stage="+stage);if(server!=null&&scoped){server.halt(false);}}
}
