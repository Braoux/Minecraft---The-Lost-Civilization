package fr.tlc.playlab;

import java.nio.file.*;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.TicketType;
import net.minecraft.world.Container;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.entity.SignBlockEntity;
import net.minecraft.world.level.levelgen.FlatLevelSource;
import net.minecraft.world.level.storage.LevelResource;
import net.minecraft.world.phys.AABB;
import net.neoforged.fml.ModList;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.common.IOUtilities;
import net.neoforged.neoforge.event.server.ServerStartedEvent;
import net.neoforged.neoforge.event.server.ServerStoppingEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/** Separate civilian stock-aircraft fallback lab seed/cold proof. No player mode or campaign. */
@Mod("tlc_air_fallback_host")
public final class CivilAirFallbackHost {
    private static final String P="tlc.playerlab.civilair.",WORLD="tlc-civilair-fallback";
    private static final long SEED=407170L;
    private static final int FLOOR=-55;
    private static final int FUEL=32;
    private static final String BIPLANE="immersive_aircraft:biplane",AIRSHIP="immersive_aircraft:airship";
    private static final String ATTEMPT=".civilair-seed-attempt",PROOF=".civilair-seed-proof",COLD=".civilair-cold-done";
    private static final TicketType<ChunkPos> T=TicketType.create("tlc_civilair_fallback",Comparator.comparingLong(ChunkPos::toLong));
    private static final BlockPos HUB=new BlockPos(0,FLOOR+1,-16);
    private static final Map<BlockPos,List<String>> SIGNS=Map.of(
        new BlockPos(-7,FLOOR+1,-17),List.of("LAB VOL CIVIL","Biplan : piste","Dirigeable : quai","Pas de quete"),
        new BlockPos(-3,FLOOR+1,-17),List.of("MONTER : clic","Accroupi + clic","Combustible","Dans le foyer"),
        new BlockPos(3,FLOOR+1,-17),List.of("Touches du jeu","Biplan : gaz","Espace / Maj","Cap : gauche/droite"),
        new BlockPos(7,FLOOR+1,-17),List.of("DIRIGEABLE","Espace / Maj","Avancer / reculer","R : quitter au sol"));
    private enum Mode{SEED,COLD}
    private enum Phase{WAIT,SETTLE,OBSERVE,DONE,FAIL}
    private record Spec(String registry,String className,double x,double z,float yaw,int seats){}
    private static final Spec A=new Spec(BIPLANE,"immersive_aircraft.entity.BiplaneEntity",-32.5,0.5,-90,1);
    private static final Spec B=new Spec(AIRSHIP,"immersive_aircraft.entity.AirshipEntity",0.5,24.5,0,2);
    private static final AABB ZONE=new AABB(-49,FLOOR-1,-21,49,FLOOR+20,33);
    private DedicatedServer server;private ServerLevel level;private Path root;private String nonce;private Mode mode;
    private Phase phase=Phase.WAIT;private boolean scoped,released;private long start,last=Long.MIN_VALUE,waitStart;
    private final Set<ChunkPos> held=new LinkedHashSet<>();
    private final Map<BlockPos,BlockState> floor=new LinkedHashMap<>();
    private Entity plane,airship;private UUID planeId,airshipId;
    public CivilAirFallbackHost(){
        NeoForge.EVENT_BUS.addListener(this::started);NeoForge.EVENT_BUS.addListener(this::tick);NeoForge.EVENT_BUS.addListener(this::stopping);
    }
    private static void must(boolean v){if(!v)throw new IllegalStateException("CIVILAIR_REFUSED");}
    private static boolean mod(String id,String version){return ModList.get().getModContainerById(id).map(m->m.getModInfo().getVersion().toString().equals(version)).orElse(false);}
    private static String exact(Path p,int limit)throws java.io.IOException{
        must(p.toRealPath().equals(p)&&Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS)&&Files.size(p)<=limit);
        try(var in=Files.newInputStream(p,LinkOption.NOFOLLOW_LINKS)){byte[] b=in.readNBytes(limit+1);must(b.length<=limit);return new String(b,StandardCharsets.US_ASCII);}
    }
    private boolean exists(String n){return Files.exists(root.resolve(n),LinkOption.NOFOLLOW_LINKS);}
    private void journal(String n,String value)throws java.io.IOException{
        Path p=root.resolve(n);Files.writeString(p,value,StandardCharsets.US_ASCII,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS);
        try(var f=FileChannel.open(p,StandardOpenOption.WRITE)){f.force(true);}
        try(var f=FileChannel.open(root,StandardOpenOption.READ)){f.force(true);}
    }
    private void guard(){
        must(server.isSameThread()&&server.usesAuthentication()&&level.dimension().equals(Level.OVERWORLD));
        var p=server.getProperties();var ps=server.getPlayerList();
        must(WORLD.equals(p.levelName)&&p.serverPort==0&&"127.0.0.1".equals(p.serverIp)&&"127.0.0.1".equals(server.getLocalIp())
            &&!p.enableRcon&&!p.enableQuery&&!p.enableStatus&&!p.enableJmxMonitoring&&p.enforceWhitelist&&ps.isUsingWhitelist()
            &&ps.getOps().getUserList().length==0&&ps.getWhiteListNames().length==0&&ps.getPlayerCount()==0&&level.players().isEmpty()
            &&p.maxPlayers==1&&level.getSeed()==SEED&&level.getChunkSource().getGenerator() instanceof FlatLevelSource&&level.getForcedChunks().isEmpty()
            &&server.getDefaultGameType()==GameType.ADVENTURE&&!Boolean.getBoolean("neoforge.gameTestServer")&&!Boolean.getBoolean("neoforge.enableGameTest")
            &&mod("minecraft","1.21.1")&&mod("neoforge","21.1.268")&&mod("immersive_aircraft","1.7.0+1.21.1")
            &&mod("tlc_air_fallback_host","0.1.0")&&!ModList.get().isLoaded("create")&&!ModList.get().isLoaded("sable")
            &&!ModList.get().isLoaded("tlc_gametest")&&!ModList.get().isLoaded("tlc_atlas")&&!ModList.get().isLoaded("tlc_expedition"));
    }
    private String seedReceipt(){return "TLC_CIVILAIR_SEED_V1\n"+nonce+"\n"+planeId+"\n"+airshipId+"\n";}
    private void started(ServerStartedEvent e){
        if(!Boolean.getBoolean(P+"armed"))return;
        if(!(e.getServer() instanceof DedicatedServer ds))throw new IllegalStateException("CIVILAIR_DEDICATED_ONLY");
        server=ds;level=ds.overworld();
        try{
            mode=Mode.valueOf(System.getProperty(P+"mode",""));
            nonce=System.getProperty(P+"nonce","");root=Path.of(System.getProperty(P+"root",""));
            must(nonce.matches("[0-9a-f]{32}")&&root.isAbsolute()&&root.normalize().equals(root)&&root.toRealPath().equals(root)
                 &&root.getFileName().toString().equals(WORLD+"-"+nonce)&&Path.of(".").toRealPath().equals(root));
            Path w=root.resolve(WORLD);must(w.toRealPath().equals(w)&&server.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize().equals(w));
            guard();must(!exists(COLD));
            if(mode==Mode.SEED){
                must(exact(root.resolve(".civilair-seed-seal"),128).equals("TLC_CIVILAIR_SEED_ARM_V1\n"+nonce+"\n")
                     &&!exists(ATTEMPT)&&!exists(PROOF)&&!exists(".civilair-cold-seal"));
                scoped=true;journal(ATTEMPT,"TLC_CIVILAIR_ONE_ATTEMPT_V1\n"+nonce+"\n");
            }else{
                must(!exists(".civilair-seed-seal")&&exact(root.resolve(ATTEMPT),128).equals("TLC_CIVILAIR_ONE_ATTEMPT_V1\n"+nonce+"\n"));
                String[] p=exact(root.resolve(PROOF),256).split("\n",-1);
                must(p.length==5&&p[0].equals("TLC_CIVILAIR_SEED_V1")&&p[1].equals(nonce)&&p[4].isEmpty());
                planeId=uuid(p[2]);airshipId=uuid(p[3]);must(!planeId.equals(airshipId));
                must(exact(root.resolve(".civilair-cold-seal"),256).equals("TLC_CIVILAIR_COLD_V1\n"+nonce+"\n"+planeId+"\n"+airshipId+"\n"));
                scoped=true;
            }
            buildFloor();
            for(int x=-4;x<=3;x++)for(int z=-2;z<=2;z++)held.add(new ChunkPos(x,z));
            must(held.size()==40);for(var pos:held)level.getChunkSource().addRegionTicket(T,pos,2,pos,false);
            waitStart=level.getGameTime();System.out.println("TLC_CIVILAIR_HOST_ARMED mode="+mode.name()+" tickets=40 players=0");
        }catch(Exception|LinkageError failure){fail();}
    }
    private static UUID uuid(String text){UUID u=UUID.fromString(text);must(u.toString().equals(text)&&!u.equals(new UUID(0,0)));return u;}
    private void release(){if(released)return;released=true;for(var p:held)level.getChunkSource().removeRegionTicket(T,p,2,p,false);held.clear();}
    private void stopping(ServerStoppingEvent e){if(e.getServer()==server&&scoped)release();}
    private void fail(){
        System.out.println("TLC_CIVILAIR_REFUSED phase="+phase.name());phase=Phase.FAIL;
        if(scoped)release();if(server!=null)server.halt(false);
    }
    private boolean liveChunks(){if(held.size()!=40)return false;for(var p:held)if(level.getChunkSource().getChunkNow(p.x,p.z)==null||!level.getChunkSource().isPositionTicking(p.toLong()))return false;return true;}
    private void rectangle(int x0,int x1,int z0,int z1,BlockState s){for(int x=x0;x<=x1;x++)for(int z=z0;z<=z1;z++)floor.put(new BlockPos(x,FLOOR,z),s);}
    private void buildFloor(){
        rectangle(-48,47,-5,5,Blocks.STONE.defaultBlockState());
        rectangle(-8,8,17,31,Blocks.STONE_BRICKS.defaultBlockState());
        rectangle(-10,10,-20,-10,Blocks.STONE_BRICKS.defaultBlockState());
        rectangle(-2,2,-9,-6,Blocks.STONE_BRICKS.defaultBlockState());
        rectangle(-2,2,6,16,Blocks.STONE_BRICKS.defaultBlockState());
        // Civilian runway center markers, no obstructing structures in runway or airship pad.
        for(int x=-44;x<=43;x+=8)floor.put(new BlockPos(x,FLOOR,0),Blocks.WHITE_CONCRETE.defaultBlockState());
        must(floor.size()==1617);
        for(BlockPos b:SIGNS.keySet())must(floor.get(b.below()).is(Blocks.STONE_BRICKS));
    }
    private void air(BlockPos p){must(level.getBlockState(p).isAir()&&level.getBlockEntity(p)==null);}
    private void preflight(){
        must(level.getEntities((Entity)null,ZONE).isEmpty());
        for(var p:floor.keySet()){
            air(p);for(int y=1;y<=4;y++)air(p.above(y));
        }
        clearLanes();
    }
    private void clearLanes(){
        for(int x=-48;x<=47;x++)for(int z=-8;z<=8;z++)for(int y=FLOOR+1;y<=FLOOR+12;y++)air(new BlockPos(x,y,z));
        for(int x=-10;x<=10;x++)for(int z=15;z<=32;z++)for(int y=FLOOR+1;y<=FLOOR+12;y++)air(new BlockPos(x,y,z));
    }
    private static BlockState signState(){return Blocks.OAK_SIGN.defaultBlockState().setValue(BlockStateProperties.ROTATION_16,0).setValue(BlockStateProperties.WATERLOGGED,false);}
    private void install(){
        preflight();for(var e:floor.entrySet())must(level.setBlock(e.getKey(),e.getValue(),Block.UPDATE_ALL));
        for(var e:SIGNS.entrySet()){
            must(level.setBlock(e.getKey(),signState(),Block.UPDATE_ALL));must(level.getBlockEntity(e.getKey()) instanceof SignBlockEntity);
            SignBlockEntity b=(SignBlockEntity)level.getBlockEntity(e.getKey());var t=b.getFrontText();var back=b.getBackText();
            for(int i=0;i<4;i++){Component line=Component.literal(e.getValue().get(i));t=t.setMessage(i,line);back=back.setMessage(i,line);}
            b.setText(t,true);b.setText(back,false);b.setWaxed(true);b.setChanged();
        }
        level.getGameRules().getRule(GameRules.RULE_SPAWN_RADIUS).set(0,server);
        level.getGameRules().getRule(GameRules.RULE_DOMOBSPAWNING).set(false,server);
        level.setDefaultSpawnPos(HUB,0);checkStatic();clearLanes();
    }
    private void checkStatic(){
        for(var e:floor.entrySet())must(level.getBlockState(e.getKey()).equals(e.getValue()));
        for(var e:SIGNS.entrySet()){
            must(level.getBlockState(e.getKey()).equals(signState())&&level.getBlockEntity(e.getKey()) instanceof SignBlockEntity);
            var b=(SignBlockEntity)level.getBlockEntity(e.getKey());must(b.isWaxed());
            for(int i=0;i<4;i++)must(b.getFrontText().getMessage(i,false).getString().equals(e.getValue().get(i))
                &&b.getBackText().getMessage(i,false).getString().equals(e.getValue().get(i)));
        }
        air(HUB);air(HUB.above());must(level.getSharedSpawnPos().equals(HUB)
             &&level.getGameRules().getInt(GameRules.RULE_SPAWN_RADIUS)==0&&!level.getGameRules().getBoolean(GameRules.RULE_DOMOBSPAWNING));
        // No reset button, elevated bridge, or fake gameplay path.
    }
    private static Object invoke(Object o,String n,Class<?>[] p,Object...args)throws ReflectiveOperationException{return o.getClass().getMethod(n,p).invoke(o,args);}
    private static Object call(Object o,String n)throws ReflectiveOperationException{return invoke(o,n,new Class<?>[0]);}
    private void exactEntity(Entity e,Spec spec)throws ReflectiveOperationException{
        must(e!=null&&e.getClass().getName().equals(spec.className)&&BuiltInRegistries.ENTITY_TYPE.getKey(e.getType()).toString().equals(spec.registry)
             &&e.level()==level&&!e.isRemoved()&&e.getPassengers().isEmpty()&&e.getVehicle()==null&&e instanceof Container
             &&((Number)call(e,"getPassengerSpace")).intValue()==spec.seats);
    }
    private int boiler(Entity e)throws ReflectiveOperationException{
        call(e,"getInventory");Object desc=call(e,"getInventoryDescription");
        must(desc.getClass().getName().equals("immersive_aircraft.entity.inventory.VehicleInventoryDescription"));
        Object ls=invoke(desc,"getSlots",new Class<?>[]{String.class},"boiler");must(ls instanceof List<?> list&&list.size()==1);
        Object slot=((List<?>)ls).get(0);must(slot.getClass().getName().equals("immersive_aircraft.entity.inventory.slots.FuelSlotDescription")
            &&"boiler".equals(call(slot,"type")));
        int index=((Number)call(slot,"index")).intValue();must(index>=0&&index<((Container)e).getContainerSize());return index;
    }
    private void stock(Entity e,Spec spec)throws ReflectiveOperationException{
        exactEntity(e,spec);Container inv=(Container)e;int i=boiler(e);
        for(int k=0;k<inv.getContainerSize();k++)must(inv.getItem(k).isEmpty());
        ItemStack coal=new ItemStack(Items.COAL,FUEL);must(inv.canPlaceItem(i,coal));inv.setItem(i,coal);inv.setChanged();checkFuel(e);
    }
    private void checkFuel(Entity e)throws ReflectiveOperationException{
        Container inv=(Container)e;int i=boiler(e);
        for(int k=0;k<inv.getContainerSize();k++){
            ItemStack item=inv.getItem(k);
            if(k==i)must(item.is(Items.COAL)&&item.getCount()==FUEL);else must(item.isEmpty());
        }
    }
    private Entity place(Spec spec)throws ReflectiveOperationException{
        ResourceLocation id=ResourceLocation.parse(spec.registry);
        EntityType<?> type=BuiltInRegistries.ENTITY_TYPE.get(id);must(BuiltInRegistries.ENTITY_TYPE.getKey(type).equals(id));
        Entity e=type.create(level);exactEntity(e,spec);
        // Initial placement only; no motion injection, fake pilot, or claimed travel.
        e.moveTo(spec.x,FLOOR+1,spec.z,spec.yaw,0);
        must(level.noCollision(e,e.getBoundingBox()));stock(e,spec);
        must(level.addFreshEntity(e));return e;
    }
    private void checkActors(boolean stable)throws ReflectiveOperationException{
        exactEntity(plane,A);exactEntity(airship,B);
        must(planeId.equals(plane.getUUID())&&airshipId.equals(airship.getUUID())&&!planeId.equals(airshipId));
        List<Entity> es=level.getEntities((Entity)null,ZONE);must(es.size()==2&&es.contains(plane)&&es.contains(airship));
        checkFuel(plane);checkFuel(airship);
        checkPose(plane,A,stable);checkPose(airship,B,stable);
    }
    private void checkPose(Entity e,Spec s,boolean stable){
        must(Double.isFinite(e.getX())&&Double.isFinite(e.getY())&&Double.isFinite(e.getZ())
             &&Math.abs(e.getX()-s.x)<=1&&Math.abs(e.getZ()-s.z)<=1&&e.getY()>=FLOOR+0.9&&e.getY()<=FLOOR+2.5
             &&e.getBoundingBox().minY>=FLOOR+0.9&&e.getBoundingBox().maxY<=FLOOR+8);
        if(stable)must(e.onGround()&&e.getDeltaMovement().length()<=0.03);
    }
    private void save()throws Exception{
        must(server.saveEverything(true,true,true));IOUtilities.waitUntilIOWorkerComplete();
    }
    private void tick(ServerTickEvent.Post e){
        if(!scoped||server!=e.getServer()||phase==Phase.DONE||phase==Phase.FAIL)return;
        try{
            guard();long now=level.getGameTime();must(last==Long.MIN_VALUE?(now>=waitStart&&now<=waitStart+1):now==last+1);last=now;
            if(phase==Phase.WAIT){
                if(!liveChunks()){must(now-waitStart<=200);return;}
                if(mode==Mode.SEED){
                    install();plane=place(A);airship=place(B);
                    planeId=plane.getUUID();airshipId=airship.getUUID();must(!planeId.equals(airshipId)&&!planeId.equals(new UUID(0,0))&&!airshipId.equals(new UUID(0,0)));
                    System.out.println("TLC_CIVILAIR_SEED_INSTALL floors="+floor.size()+" signs=4 civilian_entities=2 fuel_per_entity=32");
                }else{
                    plane=level.getEntity(planeId);airship=level.getEntity(airshipId);
                    if(plane==null||airship==null){must(now-waitStart<=200);return;}
                    checkStatic();clearLanes();System.out.println("TLC_CIVILAIR_COLD_IDENTITIES same=2");
                }
                checkActors(false);start=now;phase=Phase.SETTLE;return;
            }
            must(liveChunks());checkActors(false);
            if(phase==Phase.SETTLE&&now-start==40){checkActors(true);phase=Phase.OBSERVE;start=now;return;}
            if(phase==Phase.OBSERVE){
                checkActors(true);checkStatic();
                if(now-start==20){
                    clearLanes();save();
                    if(mode==Mode.SEED){journal(PROOF,seedReceipt());System.out.println("TLC_CIVILAIR_SEED_PASS same_uuid=2 idle_samples=21 actors=0 fuel=64 gameplay=0");}
                    else{journal(COLD,"TLC_CIVILAIR_COLD_PASS_V1\n"+nonce+"\n"+planeId+"\n"+airshipId+"\n");System.out.println("TLC_CIVILAIR_COLD_PASS same_uuid=2 idle_samples=21 actors=0 fuel=64 gameplay=0");}
                    phase=Phase.DONE;release();server.halt(false);
                }
            }
        }catch(Exception|LinkageError failure){fail();}
    }
}
