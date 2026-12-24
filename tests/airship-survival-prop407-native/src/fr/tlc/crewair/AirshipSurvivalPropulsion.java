package fr.tlc.crewair;

import com.simibubi.create.api.stress.BlockStressValues;
import com.simibubi.create.content.kinetics.base.IRotate;
import com.simibubi.create.content.kinetics.base.KineticBlockEntity;
import dev.eriksonn.aeronautics.content.blocks.propeller.small.wooden.WoodenPropellerBlockEntity;
import dev.ryanhcode.sable.api.sublevel.SubLevelContainer;
import dev.simulated_team.simulated.content.blocks.portable_engine.PortableEngineBlockEntity;
import java.lang.reflect.Field;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import net.minecraft.commands.arguments.blocks.BlockStateParser;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.TicketType;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.block.LeverBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.levelgen.FlatLevelSource;
import net.minecraft.world.level.storage.LevelResource;
import net.minecraft.world.phys.AABB;
import net.neoforged.fml.ModList;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.server.ServerStartedEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/** Closed static survival transmission bench; no hull, assembly, actor,
 * synthetic force, creative motor, packet, configured RPM or stress mutation. */
@Mod("tlc_airship_survival_prop")
public final class AirshipSurvivalPropulsion {
    private static final boolean ACTIVATION=false;
    private static final String P="tlc.airship.survival.qa.",WORLD="tlc-airship-survival-prop-407";
    private static final long SEED=4076402026L;
    private static final TicketType<ChunkPos> T=TicketType.create("tlc_air_survival",Comparator.comparingLong(ChunkPos::toLong));
    private static final AABB ARENA=new AABB(-8,70,-8,24,100,36);
    private static final String[] NAMES={"loading","idle","warm","only_a","both","stop_a","resume","stop_both","fuel_run","fuel_out","final_brake"};
    private static final int[] MAX={120,60,100,100,100,100,100,100,100,1750,20};
    // Axial connection at fixed X axis, three native diagonal large->small
    // transfers (hypothesis 2x each). No speed setter or controller.
    private static final int[][] GEARS={{1,0,0},{1,1,1},{2,1,1},{2,2,2},{3,2,2},{3,3,3}};
    private final Set<ChunkPos> held=new LinkedHashSet<>(),forced=new LinkedHashSet<>();
    private DedicatedServer server;private ServerLevel level;private Branch a,b;
    private Field capacity,stress;
    private int phase,ticks,stable,stopA,stopBoth,burnA0,burnB0;
    private boolean scoped,finished;
    private long lastTick=-1;
    public AirshipSurvivalPropulsion(){if(ACTIVATION&&Boolean.getBoolean(P+"armed")){
        NeoForge.EVENT_BUS.addListener(this::started);NeoForge.EVENT_BUS.addListener(this::tick);NeoForge.EVENT_BUS.addListener(this::login);
    }}
    private static void must(boolean v){if(!v)throw new IllegalStateException("survival propulsion guard");}
    private static boolean mod(String id,String version){return ModList.get().getModContainerById(id).map(m->m.getModInfo().getVersion().toString().equals(version)).orElse(false);}
    private void scope(){
        var p=server.getProperties();var ps=server.getPlayerList();
        must(server.isSameThread()&&server.usesAuthentication()&&p.onlineMode&&p.enforceSecureProfile&&ps.getPlayerCount()==0&&level.players().isEmpty()
            &&WORLD.equals(p.levelName)&&"127.0.0.1".equals(p.serverIp)&&"127.0.0.1".equals(server.getLocalIp())&&p.serverPort>0
            &&!p.enableRcon&&!p.enableQuery&&!p.enableStatus&&!p.enableJmxMonitoring&&p.enforceWhitelist&&ps.isUsingWhitelist()
            &&ps.getWhiteListNames().length==0&&ps.getOps().getUserList().length==0
            &&level.getSeed()==SEED&&level.getChunkSource().getGenerator() instanceof FlatLevelSource);
        must(mod("minecraft","1.21.1")&&mod("neoforge","21.1.268")&&mod("create","6.0.10")&&mod("sable","2.0.6")&&mod("aeronautics_bundled","1.3.3")
            &&!ModList.get().isLoaded("tlc_atlas")&&!ModList.get().isLoaded("immersive_aircraft")&&!ModList.get().isLoaded("create_submarine"));
        must(IRotate.StressImpact.isEnabled()&&level.getEntitiesOfClass(Entity.class,ARENA).isEmpty()
            &&SubLevelContainer.getContainer(level).getAllSubLevels().isEmpty());
        var actual=level.getForcedChunks();must(actual.size()==forced.size()&&forced.stream().allMatch(c->actual.contains(c.toLong())));
    }
    private void started(ServerStartedEvent e){
        if(!(e.getServer() instanceof DedicatedServer d))return;server=d;level=d.overworld();
        try{
            scope();
            String nonce=System.getProperty(P+"nonce","");Path root=Path.of(System.getProperty(P+"root",""));
            must(nonce.matches("[0-9a-f]{32}")&&root.isAbsolute()&&root.normalize().equals(root)&&root.toRealPath().equals(root)
                &&root.getFileName().toString().equals(WORLD+"-"+nonce)&&Path.of("").toRealPath().equals(root));
            must(server.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize().equals(root.resolve(WORLD))&&root.resolve(WORLD).toRealPath().equals(root.resolve(WORLD)));
            Path seal=root.resolve(".tlc-seal");String expected="TLC AIR SURVIVAL PROP "+nonce+"\n";
            must(Files.isRegularFile(seal,LinkOption.NOFOLLOW_LINKS)&&seal.toRealPath().equals(seal)&&Files.size(seal)==expected.length()&&Files.readString(seal,StandardCharsets.US_ASCII).equals(expected));
            scoped=true;
            capacity=KineticBlockEntity.class.getDeclaredField("capacity");stress=KineticBlockEntity.class.getDeclaredField("stress");
            must(capacity.getType()==float.class&&stress.getType()==float.class&&capacity.trySetAccessible()&&stress.trySetAccessible());
            for(int z=0;z<=1;z++){
                ChunkPos c=new ChunkPos(0,z);held.add(c);level.getChunkSource().addRegionTicket(T,c,2,c,false);
                must(level.setChunkForced(c.x,c.z,true));forced.add(c);
            }
            scope();
        }catch(Exception invalid){finish(false);}
    }
    private void login(PlayerEvent.PlayerLoggedInEvent e){if(scoped&&!finished){if(e.getEntity() instanceof net.minecraft.server.level.ServerPlayer p&&p.connection!=null)p.connection.disconnect(Component.literal("Banc fermé."));finish(false);}}
    private static boolean finite(float f){return Float.isFinite(f);}
    private float read(Field f,KineticBlockEntity k)throws ReflectiveOperationException{float v=f.getFloat(k);must(finite(v)&&v>=0);return v;}
    private final class Branch {
        final BlockPos origin,enginePos,clutchPos,propPos,leverPos;
        final Map<BlockPos,BlockState> expected=new LinkedHashMap<>();
        PortableEngineBlockEntity engine;WoodenPropellerBlockEntity prop;KineticBlockEntity[] gear=new KineticBlockEntity[6];KineticBlockEntity clutch;
        boolean inserted;int previousBurn=-1;boolean burningSeen;
        Branch(int z){
            origin=new BlockPos(0,80,z);enginePos=at(0,0,0);clutchPos=at(4,3,3);propPos=at(5,3,3);leverPos=at(4,3,4);
        }
        BlockPos at(int x,int y,int z){return origin.offset(x,y,z);}
        void place(BlockPos at,String literal)throws Exception{
            BlockState s=BlockStateParser.parseForBlock(level.holderLookup(Registries.BLOCK),literal,false).blockState();
            must(level.getBlockState(at).isAir()&&level.getBlockEntity(at)==null&&s.canSurvive(level,at)&&expected.put(at,s)==null&&level.setBlockAndUpdate(at,s));
        }
        void build()throws Exception{
            for(int x=0;x<=6;x++)for(int y=-1;y<=4;y++)for(int z=0;z<=5;z++){
                BlockPos p=at(x,y,z);must(level.hasChunkAt(p)&&level.getBlockState(p).isAir()&&level.getBlockEntity(p)==null);
            }
            place(at(4,2,4),"minecraft:stone");
            place(leverPos,"minecraft:lever[face=floor,facing=north,powered=true]");
            place(enginePos,"simulated:white_portable_engine[facing=east,lit=false]");
            for(int i=0;i<GEARS.length;i++){int[] q=GEARS[i];place(at(q[0],q[1],q[2]),i%2==0?"create:large_cogwheel[axis=x]":"create:cogwheel[axis=x]");}
            place(clutchPos,"create:clutch[axis=x,powered=true]");
            place(propPos,"aeronautics:wooden_propeller[facing=east,reversed=true]");
            must(expected.size()==11&&level.getBlockEntity(enginePos) instanceof PortableEngineBlockEntity&&level.getBlockEntity(propPos) instanceof WoodenPropellerBlockEntity
                &&level.getBlockEntity(clutchPos) instanceof KineticBlockEntity);
            engine=(PortableEngineBlockEntity)level.getBlockEntity(enginePos);prop=(WoodenPropellerBlockEntity)level.getBlockEntity(propPos);clutch=(KineticBlockEntity)level.getBlockEntity(clutchPos);
            for(int i=0;i<GEARS.length;i++){int[] q=GEARS[i];must(level.getBlockEntity(at(q[0],q[1],q[2])) instanceof KineticBlockEntity);gear[i]=(KineticBlockEntity)level.getBlockEntity(at(q[0],q[1],q[2]));}
            must(BlockStressValues.getCapacity(level.getBlockState(enginePos).getBlock())==64d&&BlockStressValues.getImpact(level.getBlockState(propPos).getBlock())==4d);
            for(var k:gear)must(BlockStressValues.getImpact(k.getBlockState().getBlock())==0d);
            must(BlockStressValues.getImpact(clutch.getBlockState().getBlock())==0d);
        }
        void guard(){
            for(var e:expected.entrySet()){
                BlockPos p=e.getKey();BlockState want=e.getValue(),got=level.getBlockState(p);must(got.getBlock()==want.getBlock()&&got.canSurvive(level,p));
                for(var key:want.getProperties()){
                    if(key==BlockStateProperties.LIT&&p.equals(enginePos))continue;
                    if(key==BlockStateProperties.POWERED&&(p.equals(clutchPos)||p.equals(leverPos)))continue;
                    must(Objects.equals(want.getValue(key),got.getValue(key)));
                }
            }
            must(level.getBlockEntity(enginePos)==engine&&level.getBlockEntity(propPos)==prop&&level.getBlockEntity(clutchPos)==clutch);
            for(int i=0;i<GEARS.length;i++){int[] q=GEARS[i];must(level.getBlockEntity(at(q[0],q[1],q[2]))==gear[i]);}
            var inv=level.getCapability(Capabilities.ItemHandler.BLOCK,enginePos,null);must(inv!=null&&inv.getSlots()==1);
            ItemStack item=inv.getStackInSlot(0);must(item.isEmpty()||(inserted&&item.is(Items.COAL)&&item.getCount()==1));
            int burn=engine.getCurrentBurnTime();must(burn>=0&&burn<=1600&&!engine.isCurrentFuelInfinite()&&!engine.isSuperHeated());
            if(inserted){
                if(burningSeen)must(burn<=previousBurn);
                if(burn>0)burningSeen=true;
                previousBurn=burn;
            }else must(burn==0&&item.isEmpty());
            must(finite(prop.rotationSpeed)&&finite(prop.getSpeed())&&finite(engine.getSpeed())&&finite(engine.getGeneratedSpeed()));
        }
        boolean fuelEmpty(){return level.getCapability(Capabilities.ItemHandler.BLOCK,enginePos,null).getStackInSlot(0).isEmpty();}
        void fuel(){
            must(!inserted&&powered()&&engine.getCurrentBurnTime()==0&&fuelEmpty());
            var inv=level.getCapability(Capabilities.ItemHandler.BLOCK,enginePos,null);
            ItemStack coal=new ItemStack(Items.COAL,1);must(inv.insertItem(0,coal,true).isEmpty());must(inv.insertItem(0,coal,false).isEmpty());inserted=true;
        }
        boolean powered(){return level.getBlockState(leverPos).getValue(BlockStateProperties.POWERED);}
        boolean clutchPowered(){return level.getBlockState(clutchPos).getValue(BlockStateProperties.POWERED);}
        void brake(boolean on){
            BlockState s=level.getBlockState(leverPos);must(s.getBlock() instanceof LeverBlock&&expected.get(leverPos).getBlock()==s.getBlock());
            if(powered()!=on)((LeverBlock)s.getBlock()).pull(s,level,leverPos,null);
            must(powered()==on);
        }
        boolean gearing(){
            float rpm=engine.getGeneratedSpeed();
            if(Math.abs(rpm)!=32f||engine.getSpeed()!=rpm||engine.isOverStressed()||!engine.hasNetwork()||engine.getCurrentBurnTime()<=0||!fuelEmpty()
                ||!level.getBlockState(enginePos).getValue(BlockStateProperties.LIT))return false;
            float[] want={rpm,-2*rpm,-2*rpm,4*rpm,4*rpm,-8*rpm};
            for(int i=0;i<gear.length;i++)if(gear[i].getSpeed()!=want[i]||gear[i].isOverStressed()||!Objects.equals(gear[i].network,engine.network))return false;
            return true;
        }
        boolean propStopped(){return prop.getSpeed()==0f&&!prop.isActive()&&Math.abs(prop.rotationSpeed)<=.01f;}
        boolean operating(boolean open)throws Exception{
            if(!gearing()||powered()==open||clutchPowered()==open)return false;
            if(read(capacity,engine)!=2048f||read(stress,engine)!=(open?1024f:0f))return false;
            if(open)return prop.getSpeed()==-8f*engine.getGeneratedSpeed()&&!prop.isOverStressed()&&prop.isActive()&&Math.abs(prop.rotationSpeed)>1f
                &&Objects.equals(prop.network,engine.network)&&read(capacity,prop)==2048f&&read(stress,prop)==1024f;
            return propStopped();
        }
        boolean emptyStop(){
            if(!fuelEmpty()||!burningSeen||engine.getCurrentBurnTime()!=0||engine.getGeneratedSpeed()!=0f||engine.getSpeed()!=0f
                ||level.getBlockState(enginePos).getValue(BlockStateProperties.LIT)||!propStopped())return false;
            for(var k:gear)if(k.getSpeed()!=0f)return false;return true;
        }
    }
    private boolean loaded(){
        for(var c:held)if(level.getChunkSource().getChunkNow(c.x,c.z)==null||!level.getChunkSource().isPositionTicking(c.toLong()))return false;return true;
    }
    private boolean independent(){return a.engine.hasNetwork()&&b.engine.hasNetwork()&&!Objects.equals(a.engine.network,b.engine.network);}
    private void advance() {phase++;ticks=stable=0;}
    private boolean dwell(boolean ok,int n){stable=ok?stable+1:0;return stable>=n;}
    private void row(String name,int observedTicks)throws Exception{
        System.out.printf(Locale.ROOT,"TLC_AIRSURV_PHASE stage=%s ticks=%d a_rpm=%d b_rpm=%d a_burn=%d b_burn=%d a_cap=%d b_cap=%d a_load=%d b_load=%d a_active=%d b_active=%d actors=0%n",
            name,observedTicks,Math.round(a.prop.getSpeed()),Math.round(b.prop.getSpeed()),a.engine.getCurrentBurnTime(),b.engine.getCurrentBurnTime(),
            Math.round(read(capacity,a.engine)),Math.round(read(capacity,b.engine)),Math.round(read(stress,a.engine)),Math.round(read(stress,b.engine)),a.prop.isActive()?1:0,b.prop.isActive()?1:0);
    }
    private void tick(ServerTickEvent.Post e){
        if(!scoped||finished||e.getServer()!=server)return;
        try{
            scope();long now=level.getGameTime();must(lastTick<0||now==lastTick+1);lastTick=now;must(++ticks<=MAX[phase]);
            if(phase==0){if(dwell(loaded(),10)){a=new Branch(0);b=new Branch(20);a.build();b.build();System.out.println("TLC_AIRSURV_BUILT branches=2 cells=22 gear_pairs=6 actors=0");advance();}return;}
            must(loaded());a.guard();b.guard();
            switch(phase){
                case 1 -> {if(dwell(a.powered()&&b.powered()&&a.clutchPowered()&&b.clutchPowered()&&a.propStopped()&&b.propStopped()
                    &&a.engine.getGeneratedSpeed()==0f&&b.engine.getGeneratedSpeed()==0f,20)){
                    row("idle",ticks);a.fuel();b.fuel();System.out.println("TLC_AIRSURV_FUEL inserted=2 coal_native=1 actors=0");advance();}}
                case 2 -> {if(dwell(a.operating(false)&&b.operating(false)&&independent(),20)){burnA0=a.engine.getCurrentBurnTime();burnB0=b.engine.getCurrentBurnTime();row("warm",ticks);a.brake(false);advance();}}
                case 3 -> {if(dwell(a.operating(true)&&b.operating(false)&&independent(),20)){row("only_a",ticks);b.brake(false);advance();}}
                case 4 -> {if(dwell(a.operating(true)&&b.operating(true)&&independent(),20)){row("both",ticks);a.brake(true);advance();}}
                case 5 -> {must(b.operating(true)&&independent());if(dwell(a.operating(false),5)){stopA=ticks-4;row("stop_a",stopA);a.brake(false);advance();}}
                case 6 -> {if(dwell(a.operating(true)&&b.operating(true)&&independent(),20)){row("resume",ticks);a.brake(true);b.brake(true);advance();}}
                case 7 -> {if(dwell(a.operating(false)&&b.operating(false)&&independent(),5)){stopBoth=ticks-4;row("stop_both",stopBoth);a.brake(false);advance();}}
                case 8 -> {if(dwell(a.operating(true)&&b.operating(false)&&independent(),20)){row("fuel_run",ticks);advance();}}
                case 9 -> {
                    must(b.propStopped()&&b.powered()&&b.clutchPowered());
                    if(a.engine.getCurrentBurnTime()>2&&b.engine.getCurrentBurnTime()>2)must(a.operating(true)&&b.operating(false)&&independent());
                    if(dwell(a.emptyStop()&&b.emptyStop(),5)){row("fuel_out",ticks-4);a.brake(true);advance();}
                }
                case 10 -> {if(dwell(a.emptyStop()&&b.emptyStop()&&a.powered()&&b.powered()&&a.clutchPowered()&&b.clutchPowered(),5)){
                    must(burnA0>0&&burnB0>0&&stopA>0&&stopA<=100&&stopBoth>0&&stopBoth<=100);
                    System.out.printf(Locale.ROOT,"TLC_AIRSURV_RESULT branch_capacity=2048 branch_load=1024 target_rpm=256 independent=1 stop_a_ticks=%d stop_both_ticks=%d fuel_depleted=2 actors=0 flight=0%n",stopA,stopBoth);finish(true);}}
                default -> throw new IllegalStateException("phase");
            }
        }catch(Exception invalid){finish(false);}
    }
    private void finish(boolean ok){
        if(finished)return;finished=true;
        if(scoped){
            if(!ok&&a!=null&&b!=null&&server.getPlayerList().getPlayerCount()==0){try{a.brake(true);b.brake(true);}catch(Exception ignored){}}
            try{for(var c:forced){must(level.getForcedChunks().contains(c.toLong())&&level.setChunkForced(c.x,c.z,false));}forced.clear();must(level.getForcedChunks().isEmpty());
                System.out.println("TLC_AIRSURV_FORCED_RELEASED remaining=0");
            }catch(Exception bad){ok=false;}
            for(var c:held)level.getChunkSource().removeRegionTicket(T,c,2,c,false);
        }
        System.out.println(ok?"TLC_AIRSURV_PASS native_transmission=1 fuel=1 actors=0 flight=0":"TLC_AIRSURV_REFUSED stage="+NAMES[phase]+" ticks="+ticks);
    }
}
