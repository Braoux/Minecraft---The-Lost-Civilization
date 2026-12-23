package fr.tlc.train290;

import com.simibubi.create.Create;
import com.simibubi.create.content.contraptions.glue.SuperGlueEntity;
import com.simibubi.create.content.trains.entity.CarriageContraption;
import com.simibubi.create.content.trains.entity.Train;
import com.simibubi.create.content.trains.graph.EdgePointType;
import com.simibubi.create.content.trains.station.StationBlock;
import com.simibubi.create.content.trains.station.StationBlockEntity;
import com.simibubi.create.content.trains.track.TrackTargetingBlockItem;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtUtils;
import net.minecraft.network.chat.Component;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.levelgen.FlatLevelSource;
import net.neoforged.fml.ModList;
import net.neoforged.neoforge.common.IOUtilities;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.SignBlockEntity;
import net.minecraft.world.level.block.entity.SignText;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.Property;
import net.minecraft.world.level.storage.LevelResource;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.Mod;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.server.ServerStartedEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.LinkOption;
import java.nio.file.StandardOpenOption;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/** Source-only candidate: Create native assembly in an exact, stopped, disposable lab.
 * No normal-player install, commands, synthetic client, or motion/drive claim. */
@Mod("tlc_train290_seed")
@EventBusSubscriber(modid="tlc_train290_seed")
public final class Train290Seed {
    private static final String MODE=System.getProperty("tlc.qa.train290.mode","");
    private static final int Y=-60;
    private static final BlockPos A=new BlockPos(0,Y,0), B=new BlockPos(64,Y,0);
    private static final BlockPos SA=A.offset(0,0,4), SB=B.offset(0,0,4);
    private static final AABB ZONE=new AABB(-32,Y-1,-8,96,Y+8,8);
    // Exact 16 chunks for x=-32..95,z=-8..7. Never force any other chunks.
    private static final List<ChunkPos> OWNED=new ArrayList<>();
    private static final Map<BlockPos,BlockState> TRACK=new LinkedHashMap<>();
    private static final Map<BlockPos,BlockState> PLATFORM=new LinkedHashMap<>();
    private static final Map<BlockPos,BlockState> CARRIAGE=new LinkedHashMap<>();
    private static final Map<BlockPos,List<String>> SIGNS=new LinkedHashMap<>();
    private static String phase="INERT",nonce="",gate="HOST";
    private static MinecraftServer active;
    private static ServerLevel level;
    private static Path root;
    private static int ticks, phaseTicks, idle;
    private static UUID trainId;
    private static UUID glueId;
    private static Vec3 parked;
    public Train290Seed() {}
    private static void need(boolean b){if(!b)throw new IllegalStateException("guard");}
    private static BlockPos p(int x,int y,int z){return new BlockPos(x,Y+y,z);}
    private static <T extends Comparable<T>> BlockState prop(BlockState s,Property<T> p,String v){
        return s.setValue(p,p.getValue(v).orElseThrow());
    }
    private static Block block(String id){
        ResourceLocation key=ResourceLocation.parse(id);Block b=BuiltInRegistries.BLOCK.get(key);
        need(BuiltInRegistries.BLOCK.getKey(b).equals(key));return b;
    }
    private static BlockState state(Block block,String... pairs){
        BlockState s=block.defaultBlockState();
        for(String pair:pairs){
            String[] kv=pair.split("=",2); Property<?> property=block.getStateDefinition().getProperty(kv[0]);
            need(property!=null);s=prop(s,property,kv[1]);
        }
        return s;
    }
    private static void cell(Map<BlockPos,BlockState> map,BlockPos pos,BlockState state){
        need(map.putIfAbsent(pos,state)==null);
    }
    private static void map(){
        BlockState track=state(block("create:track"),"shape=xo","turn=false","waterlogged=false");
        for(int x=-32;x<=95;x++)cell(TRACK,p(x,0,0),track);
        BlockState bogey=state(block("create:small_bogey"),"axis=x","waterlogged=false");
        cell(CARRIAGE,p(1,1,0),bogey);cell(CARRIAGE,p(5,1,0),bogey);
        for(int x=1;x<=5;x++)for(int z=-1;z<=1;z++)cell(CARRIAGE,p(x,2,z),Blocks.SPRUCE_PLANKS.defaultBlockState());
        for(int x:new int[]{2,5})cell(CARRIAGE,p(x,3,0),
            state(block("create:controls"),"facing="+(x==2?"east":"west"),"open=false","virtual=false","waterlogged=false"));
        for(int x:new int[]{3,4})cell(CARRIAGE,p(x,3,0),block("create:white_seat").defaultBlockState());
        for(int base:new int[]{0,64}){
            // Raised boarding platforms touch the deck edge but never enter the glue box.
            int min=base==0?-2:base-8, max=base==0?8:base+2;
            for(int x=min;x<=max;x++){
                for(int z=2;z<=3;z++)cell(PLATFORM,p(x,2,z),Blocks.STONE_BRICKS.defaultBlockState());
                for(int y=0;y<2;y++)cell(PLATFORM,p(x,y,3),Blocks.STONE_BRICKS.defaultBlockState());
                // Step-down to a broad ground walkway. One-block steps, not certified human accessibility.
                cell(PLATFORM,p(x,0,5),Blocks.STONE_BRICKS.defaultBlockState());
                for(int y=0;y<=1;y++)cell(PLATFORM,p(x,y,4),Blocks.STONE_BRICKS.defaultBlockState());
            }
            // Station block is at floor level on the side path; reserve its cell, not a platform block.
            PLATFORM.remove(p(base,0,4)); PLATFORM.remove(p(base,1,4));
            // Sign on the protected outside edge, facing the approach on the side.
            cell(PLATFORM,p(min,3,3),Blocks.OAK_SIGN.defaultBlockState());
            SIGNS.put(p(min,3,3),base==0?
              List.of("GARE A / HUB","Clic droit","Commandes natives","Freiner avant B"):
              List.of("GARE B / RETOUR","ARRET avant sortie","Retour vers A","A pied: chemin"));
        }
        need(TRACK.size()==128&&CARRIAGE.size()==21);
        need(java.util.Collections.disjoint(TRACK.keySet(),PLATFORM.keySet())&&
             java.util.Collections.disjoint(TRACK.keySet(),CARRIAGE.keySet())&&
             java.util.Collections.disjoint(CARRIAGE.keySet(),PLATFORM.keySet()));
        need(!PLATFORM.containsKey(SA)&&!PLATFORM.containsKey(SB));
    }
    private static void stage(String next){phase=next;phaseTicks=0;System.out.println("TLC_TRAIN290_STAGE "+next);}
    private static boolean mod(String id,String version){
        return ModList.get().getModContainerById(id).map(v->v.getModInfo().getVersion().toString().equals(version)).orElse(false);
    }
    private static void emptyPlayers(){
        need(active.getPlayerList().getPlayers().isEmpty()&&level.players().isEmpty());
    }
    private static void scope(){
        need(active instanceof DedicatedServer&&active.isSameThread()&&active.usesAuthentication());
        DedicatedServer ds=(DedicatedServer)active;
        var props=ds.getProperties(); var players=active.getPlayerList();
        need(props.levelName.equals("tlc-create-train290-"+nonce)&&props.serverIp.equals("127.0.0.1")
             &&props.serverPort==0&&!props.enableRcon&&!props.enableQuery&&!props.enableStatus&&!props.enableJmxMonitoring
             &&props.enforceWhitelist&&players.isUsingWhitelist()&&props.maxPlayers==1
             &&players.getOps().getUserList().length==0&&players.getWhiteListNames().length==0
             &&level.dimension().equals(Level.OVERWORLD)&&level.getSeed()==2902026L
             &&level.getChunkSource().getGenerator() instanceof FlatLevelSource
             &&mod("minecraft","1.21.1")&&mod("neoforge","21.1.268")&&mod("create","6.0.10")
             &&mod("sable","2.0.6")&&mod("aeronautics_bundled","1.3.3")
             &&!ModList.get().isLoaded("tlc_gametest"));
        emptyPlayers();
    }
    private static void checkNoForeign(boolean permitGlue,boolean permitCarriage){
        emptyPlayers();
        for(Entity e:level.getEntitiesOfClass(Entity.class,ZONE)){
            boolean ownGlue=permitGlue&&glueId!=null&&glueId.equals(e.getUUID())&&e instanceof SuperGlueEntity;
            boolean trainEntity=permitCarriage&&e instanceof com.simibubi.create.content.trains.entity.CarriageContraptionEntity
                &&trainId!=null&&Create.RAILWAYS.sided(level).trains.get(trainId)!=null
                &&Create.RAILWAYS.sided(level).trains.get(trainId).carriages.get(0).anyAvailableEntity()==e;
            need(ownGlue||trainEntity);
        }
    }
    private static void preflight(){
        gate="PREFLIGHT_CHUNKS";
        for(ChunkPos cp:OWNED)need(level.hasChunkAt(new BlockPos((cp.x<<4)+8,Y,(cp.z<<4)+8)));
        for(int x=-32;x<=95;x++)for(int z=-8;z<=7;z++){
            gate="PREFLIGHT_FLOOR";need(level.getBlockState(p(x,-1,z)).equals(Blocks.GRASS_BLOCK.defaultBlockState()));
            gate="PREFLIGHT_AIR";for(int y=0;y<=7;y++)need(level.getBlockState(p(x,y,z)).isAir());
        }
        gate="PREFLIGHT_ENTITY";checkNoForeign(false,false);
    }
    private static void place(Map<BlockPos,BlockState> map){
        for(var e:map.entrySet()){
            need(level.getBlockState(e.getKey()).isAir());
            need(level.setBlock(e.getKey(),e.getValue(),Block.UPDATE_ALL));
        }
        for(var e:map.entrySet())need(level.getBlockState(e.getKey()).equals(e.getValue()));
    }
    private static void placeSigns(){
        for(var e:SIGNS.entrySet()){
            need(level.getBlockEntity(e.getKey()) instanceof SignBlockEntity);
            SignBlockEntity sign=(SignBlockEntity)level.getBlockEntity(e.getKey());
            SignText text=sign.getFrontText();
            for(int i=0;i<4;i++)text=text.setMessage(i,Component.literal(e.getValue().get(i)));
            sign.setText(text,true);sign.setChanged();
        }
    }
    private static void validateSigns(){
        for(var e:SIGNS.entrySet()){
            need(level.getBlockEntity(e.getKey()) instanceof SignBlockEntity);
            SignBlockEntity sign=(SignBlockEntity)level.getBlockEntity(e.getKey());
            for(int i=0;i<4;i++)need(sign.getFrontText().getMessage(i,false).getString().equals(e.getValue().get(i)));
        }
    }
    private static boolean graphReady(BlockPos target,boolean positive){
        boolean[] valid={false};
        TrackTargetingBlockItem.withGraphLocation(level,target,positive,null,EdgePointType.STATION,
           (result,loc)->valid[0]=result==TrackTargetingBlockItem.OverlapResult.VALID&&loc!=null);
        return valid[0];
    }
    private static StationBlockEntity station(BlockPos where){
        need(level.getBlockEntity(where) instanceof StationBlockEntity);
        return (StationBlockEntity)level.getBlockEntity(where);
    }
    private static void addStation(BlockPos where,BlockPos target,boolean positive){
        need(graphReady(target,positive)&&level.getBlockState(where).isAir());
        need(level.setBlock(where,state(block("create:track_station"),"assembling=false","waterlogged=false"),Block.UPDATE_ALL));
        StationBlockEntity st=station(where);
        need(st.edgePoint!=null&&st.edgePoint.getEdgePoint()==null);
        CompoundTag tag=new CompoundTag();
        tag.put("TargetTrack",NbtUtils.writeBlockPos(target.subtract(where)));
        tag.putBoolean("TargetDirection",positive);
        // Same initial placement fields as Create's own TrackTargetingBlockItem, never a Train or graph record.
        st.edgePoint.read(tag,level.registryAccess(),false);st.setChanged();
        need(st.edgePoint.getGlobalPosition().equals(target)&&st.edgePoint.hasValidTrack());
    }
    private static boolean stationsReady(){
        StationBlockEntity a=station(SA),b=station(SB);
        if(a.getStation()==null||b.getStation()==null||a.getStation()==b.getStation())return false;
        var ga=a.edgePoint.determineGraphLocation(); var gb=b.edgePoint.determineGraphLocation();
        return ga!=null&&gb!=null&&ga.graph==gb.graph
           &&a.edgePoint.getGlobalPosition().equals(A)&&b.edgePoint.getGlobalPosition().equals(B)
           &&a.getAssemblyDirection()==Direction.EAST&&b.getAssemblyDirection()==Direction.WEST;
    }
    private static Train train(){
        var trains=Create.RAILWAYS.sided(level).trains;
        need(trainId!=null&&trains.size()==1&&trains.containsKey(trainId));
        Train t=trains.get(trainId);
        need(t!=null&&t.id.equals(trainId)&&t.owner==null&&t.graph!=null
            &&!t.invalid&&!t.derailed&&t.doubleEnded&&t.carriages.size()==1&&t.carriages.get(0).isOnTwoBogeys()
            &&station(SA).edgePoint.determineGraphLocation()!=null
            &&t.graph==station(SA).edgePoint.determineGraphLocation().graph
            &&t.getCurrentStation()==station(SA).getStation()&&t.runtime.getSchedule()==null
            &&Math.abs(t.speed)<.0001&&Math.abs(t.targetSpeed)<.0001);
        return t;
    }
    private static boolean nativeIdle(){
        Train t=train();var c=t.carriages.get(0);var e=c.anyAvailableEntity();
        if(e==null)return false;
        need(e.level()==level&&e.getPassengers().isEmpty()&&e.getContraption() instanceof CarriageContraption);
        var cc=(CarriageContraption)e.getContraption();
        need(cc.hasForwardControls()&&cc.hasBackwardControls()&&cc.getSeats().size()==2&&cc.getBlocks().size()==21);
        Map<Block,Integer> observed=new LinkedHashMap<>(),expected=new LinkedHashMap<>();
        for(var info:cc.getBlocks().values())observed.merge(info.state().getBlock(),1,Integer::sum);
        for(var b:CARRIAGE.values())expected.merge(b.getBlock(),1,Integer::sum);
        need(observed.equals(expected));
        // Bound native entity against original parking area; no motion or player claim.
        Vec3 pos=e.position(); need(Double.isFinite(pos.x)&&Double.isFinite(pos.y)&&Double.isFinite(pos.z)
            &&pos.x>=-3&&pos.x<=9&&Math.abs(pos.z)<=2&&pos.y>=Y&&pos.y<=Y+5);
        if(parked==null)parked=pos;
        need(pos.distanceTo(parked)<.05);
        for(var b:CARRIAGE.keySet())need(level.getBlockState(b).isAir());
        for(var x:TRACK.entrySet())need(level.getBlockState(x.getKey()).equals(x.getValue()));
        for(var x:PLATFORM.entrySet())need(level.getBlockState(x.getKey()).equals(x.getValue()));
        need(!station(SA).isAssembling()&&!station(SB).isAssembling()); validateSigns();
        checkNoForeign(false,true);
        return true;
    }
    private static void release(){
        if(level==null)return;
        for(var cp:OWNED)need(level.setChunkForced(cp.x,cp.z,false));
        OWNED.clear();need(level.getForcedChunks().isEmpty());
    }
    private static void stopFailed(){
        System.out.println("TLC_TRAIN290_REFUSED stage="+phase+" gate="+gate);
        phase="REFUSED";
        try{release();}catch(RuntimeException ignored){System.out.println("TLC_TRAIN290_TICKET_CLEANUP_REFUSED");}
        if(active!=null)active.halt(false);
    }
    private static void stopSuccess() throws Exception{
        release();scope();
        // Native save call and clean server lifecycle are independently attested by wrapper.
        need(active.saveEverything(true,true,true));IOUtilities.waitUntilIOWorkerComplete();
        String mode=MODE.equals("build")?"BUILD":"VERIFY";
        Path marker=root.resolve("."+MODE+"-result");
        Files.writeString(marker,"TLC_TRAIN290_"+mode+" "+nonce+" "+trainId+"\n",StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE);
        System.out.println("TLC_TRAIN290_"+mode+"_PASS players=0 parked=1 track=128 carriage_blocks=21 seats=2 controls=2 tickets=0");
        phase="DONE";active.halt(false);
    }
    @SubscribeEvent public static void onStart(ServerStartedEvent event){
        if(MODE.isEmpty())return;
        active=event.getServer();
        try{
            need(active instanceof DedicatedServer&&active.overworld().dimension().equals(Level.OVERWORLD)
              &&(MODE.equals("build")||MODE.equals("verify"))&&phase.equals("INERT"));
            nonce=System.getProperty("tlc.qa.train290.nonce","");
            need(nonce.matches("[a-f0-9]{32}"));
            root=Path.of(System.getProperty("tlc.qa.train290.root","")).toAbsolutePath().normalize();
            need(root.toRealPath().equals(root)&&Files.isDirectory(root,LinkOption.NOFOLLOW_LINKS)
                 &&Path.of("").toAbsolutePath().normalize().equals(root));
            Path world=active.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize();
            need(world.toRealPath().equals(world)&&world.equals(root.resolve("tlc-create-train290-"+nonce)));
            Path seal=root.resolve(".tlc-train290-seal");
            need(Files.isRegularFile(seal,LinkOption.NOFOLLOW_LINKS)&&Files.size(seal)<=128
                &&Files.readString(seal).equals("TLC_TRAIN290_"+MODE.toUpperCase(java.util.Locale.ROOT)+" "+nonce+"\n"));
            level=active.overworld();scope();
            // No installed world author authority unless exact private root and native host both match.
            gate="CONSUME";Files.writeString(root.resolve(".attempt-consumed"),"ONE EXACT TRAIN290 ATTEMPT\n",StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE);
            gate="FRESH_WORLD";need(level.getForcedChunks().isEmpty());
            // Explicit lab-only world rule, after exact root/nonce/one-use seal and zero-player checks.
            if(MODE.equals("build"))level.getGameRules().getRule(GameRules.RULE_DOMOBSPAWNING).set(false,active);
            need(!level.getGameRules().getBoolean(GameRules.RULE_DOMOBSPAWNING));
            gate="REGISTRY";map();
            if(MODE.equals("build"))need(Create.RAILWAYS.sided(level).trains.isEmpty()&&Create.RAILWAYS.sided(level).trackNetworks.isEmpty());
            else trainId=UUID.fromString(System.getProperty("tlc.qa.train290.expected",""));
            gate="TICKET_ADD";for(int cx=-2;cx<=5;cx++)for(int cz=-1;cz<=0;cz++){
                ChunkPos cp=new ChunkPos(cx,cz);need(level.setChunkForced(cx,cz,true));OWNED.add(cp);
            }
            need(OWNED.size()==16);stage("LOAD");
        }catch(Exception e){stopFailed();}
    }
    @SubscribeEvent public static void onTick(ServerTickEvent.Post event){
        if(active==null||event.getServer()!=active||phase.equals("DONE")||phase.equals("REFUSED")||phase.equals("INERT"))return;
        try{
            gate="HOST";scope();need(++ticks<=600);phaseTicks++;
            need(!level.getGameRules().getBoolean(GameRules.RULE_DOMOBSPAWNING));
            switch(phase){
            case "LOAD":
                if(phaseTicks<40)return;
                if(MODE.equals("verify")){stage("VERIFY_IDLE");return;}
                gate="PREFLIGHT";preflight();gate="TRACK";place(TRACK);gate="PLATFORM";place(PLATFORM);gate="SIGNS";placeSigns();
                level.setDefaultSpawnPos(p(0,0,7),0);
                stage("GRAPH");return;
            case "GRAPH":
                gate="GRAPH";if(phaseTicks>120)throw new IllegalStateException("graph");
                checkNoForeign(false,false);
                if(!graphReady(A,true)||!graphReady(B,false))return;
                gate="STATION_PLACEMENT";addStation(SA,A,true);addStation(SB,B,false);
                stage("STATIONS");return;
            case "STATIONS":
                gate="STATION_GRAPH";if(phaseTicks>120)throw new IllegalStateException("stations");
                checkNoForeign(false,false);
                if(!stationsReady())return;
                gate="STATION_NAME";need(station(SA).updateName("TLC - Gare A")&&station(SB).updateName("TLC - Gare B"));
                need(Create.RAILWAYS.sided(level).trains.isEmpty()&&station(SA).getStation().getPresentTrain()==null);
                gate="CARRIAGE";place(CARRIAGE);
                gate="GLUE";var glue=new SuperGlueEntity(level,new AABB(1,Y+1,-1,6,Y+4,2));
                need(level.addFreshEntity(glue));glueId=glue.getUUID();
                stage("ASSEMBLY");return;
            case "ASSEMBLY":
                // One call, only after graph/stations/body/glue settled. No retries after mutation.
                if(phaseTicks<10)return;
                gate="GLUE";checkNoForeign(true,false);
                var sourceGlue=level.getEntitiesOfClass(SuperGlueEntity.class,ZONE);
                need(sourceGlue.size()==1&&sourceGlue.get(0).getUUID().equals(glueId)
                     &&sourceGlue.get(0).getBoundingBox().equals(new AABB(1,Y+1,-1,6,Y+4,2)));
                need(Create.RAILWAYS.sided(level).trains.isEmpty()&&station(SA).getStation().getPresentTrain()==null);
                gate="ASSEMBLY_MODE";StationBlockEntity st=station(SA);need(st.enterAssemblyMode(null));st.refreshAssemblyInfo();
                gate="NATIVE_ASSEMBLY";st.assemble(null);
                Train nativeTrain=st.getStation().getPresentTrain();
                need(nativeTrain!=null&&Create.RAILWAYS.sided(level).trains.size()==1
                     &&Create.RAILWAYS.sided(level).trains.get(nativeTrain.id)==nativeTrain);
                trainId=nativeTrain.id;gate="ASSEMBLY_EXIT";need(st.exitAssemblyMode());
                stage("VERIFY_IDLE");return;
            case "VERIFY_IDLE":
                gate="NATIVE_IDLE";if(phaseTicks>180)throw new IllegalStateException("idle");
                if(!stationsReady()||!nativeIdle()){idle=0;return;}
                if(++idle>=21){gate="SAVE";stopSuccess();}return;
            default:throw new IllegalStateException("stage");
            }
        }catch(Exception e){stopFailed();}
    }
}
