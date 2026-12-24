package fr.tlc.unified;

import com.simibubi.create.Create;
import fr.tlc.trainhabitable.TrainHabitablePlan;
import fr.tlc.trainhabitable.TrainHabitableSchedule;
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
import net.minecraft.world.level.levelgen.FlatLevelSource;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.SignBlockEntity;
import net.minecraft.world.level.block.entity.BarrelBlockEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import com.simibubi.create.api.contraption.storage.item.MountedItemStorage;
import net.minecraft.world.level.block.entity.SignText;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.Property;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.LinkOption;
import java.nio.file.StandardOpenOption;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/** Native train seed oracles from Train290Seed and TrainCrew120Seed, fixed disjoint relocations.
 * Only common host owns scope, chunks, save/stop and permissions. Stationary
 * train validation only; no player, movement injection or drive claims. */
final class TrainStockStation {
    private final Path receipt;
    private final int X,Z;
    private static final int Y=-60;
    private final boolean crew;
    private final BlockPos A,B,C,SA,SB,SC;
    private final AABB ZONE;
    private TrainStockStation peer;
    // Exact 16 common-host chunks for the translated track volume.
    private final List<ChunkPos> OWNED=new ArrayList<>();
    private final Map<BlockPos,BlockState> TRACK=new LinkedHashMap<>();
    private final Map<BlockPos,BlockState> PLATFORM=new LinkedHashMap<>();
    private final Map<BlockPos,BlockState> CARRIAGE=new LinkedHashMap<>();
    private final Map<BlockPos,List<String>> SIGNS=new LinkedHashMap<>();
    private String phase="INERT",gate="HOST";
    private final MinecraftServer active;
    private final ServerLevel level;
    private int ticks, phaseTicks, idle;
    private UUID trainId;
    private UUID glueId;
    private Vec3 parked;
    TrainStockStation(ServerLevel level,Path root,boolean crew){
        this.level=level;this.active=level.getServer();this.crew=crew;
        this.receipt=root.resolve(crew?".crew-train-stock":".train-stock");
        X=crew?1792:640;Z=1024;
        A=new BlockPos(X,Y,Z);B=A.offset(crew?64:TrainHabitablePlan.DESTINATION_X,0,0);C=A.offset(-24,0,0);
        SA=A.offset(0,0,crew?4:5);SB=B.offset(0,0,crew?4:5);SC=C.offset(0,0,4);
        ZONE=new AABB(X-32,Y-1,Z-8,X+(crew?96:352),Y+8,Z+8);
        for(int cx=(X-32)>>4;cx<=(X+(crew?95:351))>>4;cx++)for(int cz=(Z-8)>>4;cz<=(Z+7)>>4;cz++)OWNED.add(new ChunkPos(cx,cz));
        need(OWNED.size()==(crew?16:48));map();
    }
    void pairWith(TrainStockStation other){
        need(peer==null&&other!=null&&other.peer==null&&other.level==level&&other.crew!=crew&&!ZONE.intersects(other.ZONE));
        peer=other;other.peer=this;
    }
    private void need(boolean b){if(!b)throw new IllegalStateException("guard");}
    private BlockPos p(int x,int y,int z){return new BlockPos(X+x,Y+y,Z+z);}
    private <T extends Comparable<T>> BlockState prop(BlockState s,Property<T> p,String v){
        return s.setValue(p,p.getValue(v).orElseThrow());
    }
    private Block block(String id){
        ResourceLocation key=ResourceLocation.parse(id);Block b=BuiltInRegistries.BLOCK.get(key);
        need(BuiltInRegistries.BLOCK.getKey(b).equals(key));return b;
    }
    private BlockState state(Block block,String... pairs){
        BlockState s=block.defaultBlockState();
        for(String pair:pairs){
            String[] kv=pair.split("=",2); Property<?> property=block.getStateDefinition().getProperty(kv[0]);
            need(property!=null);s=prop(s,property,kv[1]);
        }
        return s;
    }
    private void cell(Map<BlockPos,BlockState> map,BlockPos pos,BlockState state){
        need(map.putIfAbsent(pos,state)==null);
    }
    private void map(){
        if(!crew){mapHabitable();return;}
        BlockState track=state(block("create:track"),"shape=xo","turn=false","waterlogged=false");
        for(int x=-32;x<=95;x++)cell(TRACK,p(x,0,0),track);
        BlockState bogey=state(block("create:small_bogey"),"axis=x","waterlogged=false");
        cell(CARRIAGE,p(1,1,0),bogey);cell(CARRIAGE,p(5,1,0),bogey);
        for(int x=1;x<=5;x++)for(int z=-1;z<=1;z++)cell(CARRIAGE,p(x,2,z),Blocks.SPRUCE_PLANKS.defaultBlockState());
        for(int x:new int[]{2,5})cell(CARRIAGE,p(x,3,0),
            state(block("create:controls"),"facing="+(x==2?"east":"west"),"open=false","virtual=false","waterlogged=false"));
        if(crew){
            cell(CARRIAGE,p(3,3,-1),block("create:red_seat").defaultBlockState());
            cell(CARRIAGE,p(4,3,-1),block("create:blue_seat").defaultBlockState());
            cell(CARRIAGE,p(3,3,1),block("create:yellow_seat").defaultBlockState());
            cell(CARRIAGE,p(4,3,1),block("create:green_seat").defaultBlockState());
            BlockState barrel=state(Blocks.BARREL,"facing=up","open=false");
            cell(CARRIAGE,p(1,3,-1),barrel);cell(CARRIAGE,p(1,3,1),barrel);
            for(int base:new int[]{-24,0,64,2})cell(PLATFORM,p(base,0,6),barrel);
        }else for(int x:new int[]{3,4})cell(CARRIAGE,p(x,3,0),block("create:white_seat").defaultBlockState());
        for(int base:crew?new int[]{-24,0,64}:new int[]{0,64}){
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
            SIGNS.put(p(min,3,3),crew?(base==0?
              List.of("GARE A / HUB","Carburant / fret","Choisir B ou C","Quatre postes"):
              List.of(base==64?"GARE B / EST":"GARE C / OUEST","ARRET avant sortie","Depot de fret","Retour vers A")):(base==0?
              List.of("GARE A / HUB","Clic droit","Commandes natives","Freiner avant B"):
              List.of("GARE B / RETOUR","ARRET avant sortie","Retour vers A","A pied: chemin")));
        }
        need(TRACK.size()==128&&CARRIAGE.size()==(crew?25:21));
        need(java.util.Collections.disjoint(TRACK.keySet(),PLATFORM.keySet())&&
             java.util.Collections.disjoint(TRACK.keySet(),CARRIAGE.keySet())&&
             java.util.Collections.disjoint(CARRIAGE.keySet(),PLATFORM.keySet()));
        need(!PLATFORM.containsKey(SA)&&!PLATFORM.containsKey(SB)&&(!crew||!PLATFORM.containsKey(SC)));
    }
    private void mapHabitable(){
        need(!crew);BlockState track=state(block("create:track"),"shape=xo","turn=false","waterlogged=false");
        for(int x=-32;x<=351;x++)cell(TRACK,p(x,0,0),track);
        for(var c:TrainHabitablePlan.body()){
            var q=c.point();BlockState bs=block(c.block()).defaultBlockState();
            if(!c.states().isEmpty())bs=state(bs.getBlock(),c.states().entrySet().stream().map(v->v.getKey()+"="+v.getValue()).toArray(String[]::new));
            cell(CARRIAGE,p(q.x(),q.y(),q.z()),bs);
        }
        for(int base:new int[]{0,TrainHabitablePlan.DESTINATION_X}){
            int min=base-12,max=base+12;
            for(int x=min;x<=max;x++){
                for(int z=3;z<=4;z++)cell(PLATFORM,p(x,2,z),Blocks.STONE_BRICKS.defaultBlockState());
                for(int y=0;y<2;y++)cell(PLATFORM,p(x,y,4),Blocks.STONE_BRICKS.defaultBlockState());
                cell(PLATFORM,p(x,0,6),Blocks.STONE_BRICKS.defaultBlockState());
                for(int y=0;y<=1;y++)cell(PLATFORM,p(x,y,5),Blocks.STONE_BRICKS.defaultBlockState());
            }
            PLATFORM.remove(p(base,0,5));PLATFORM.remove(p(base,1,5));
            cell(PLATFORM,p(min,3,4),Blocks.OAK_SIGN.defaultBlockState());
            SIGNS.put(p(min,3,4),base==0?
              List.of("GARE A / DEPART","Planning : tonneau","Clic sur le blaze","Ou conduite native"):
              List.of("GARE B / HALTE","Arret avant sortie","Retour automatique","Couloir a bord"));
        }
        need(TRACK.size()==384&&CARRIAGE.size()==204);
        need(java.util.Collections.disjoint(TRACK.keySet(),PLATFORM.keySet())&&
             java.util.Collections.disjoint(TRACK.keySet(),CARRIAGE.keySet())&&
             java.util.Collections.disjoint(CARRIAGE.keySet(),PLATFORM.keySet()));
        need(!PLATFORM.containsKey(SA)&&!PLATFORM.containsKey(SB));
    }
    private AABB glueBox(){return crew?new AABB(X+1,Y+1,Z-1,X+6,Y+4,Z+2):new AABB(X,Y+1,Z-2,X+11,Y+7,Z+3);}
    private void fillHabitable(){
        need(!crew);var a=TrainHabitablePlan.SCHEDULE_BARREL;var b=TrainHabitablePlan.SUPPLY_BARREL;
        BarrelBlockEntity schedule=barrel(p(a.x(),a.y(),a.z())),supply=barrel(p(b.x(),b.y(),b.z()));
        schedule.setItem(0,TrainHabitableSchedule.stockItem(level.registryAccess()));schedule.setChanged();
        supply.setItem(0,new ItemStack(Items.COAL,3));supply.setItem(1,new ItemStack(Items.BREAD,8));supply.setChanged();
        need(TrainHabitableSchedule.isExact(schedule.getItem(0),level.registryAccess()));
    }
    private void verifyHabitable(Train t,CarriageContraption cc){
        need(!crew&&cc.getBlocks().size()==204&&cc.getSeats().size()==4&&cc.hasForwardControls()&&cc.hasBackwardControls()
            &&Boolean.TRUE.equals(cc.blockConductors.getFirst())&&Boolean.TRUE.equals(cc.blockConductors.getSecond()));
        int ox=cc.getBlocks().keySet().stream().mapToInt(BlockPos::getX).min().orElseThrow();
        int oy=cc.getBlocks().keySet().stream().mapToInt(BlockPos::getY).min().orElseThrow();
        int oz=cc.getBlocks().keySet().stream().mapToInt(BlockPos::getZ).min().orElseThrow();
        for(var c:TrainHabitablePlan.body()){
            var q=c.point();var info=cc.getBlocks().get(new BlockPos(ox+q.x(),oy+q.y()-1,oz+q.z()+2));
            need(info!=null&&info.state().getBlock()==block(c.block()));
        }
        need(cc.getStorage()==t.carriages.get(0).storage);
        var all=cc.getStorage().getAllItemStorages();need(all.size()==2);
        int schedules=0,coal=0,bread=0;
        for(var e:all.entrySet()){
            need(cc.getBlocks().get(e.getKey()).state().is(Blocks.BARREL)&&e.getValue().getSlots()==27);
            MountedItemStorage box=e.getValue();
            for(int i=0;i<box.getSlots();i++){
                ItemStack stack=box.getStackInSlot(i);if(stack.isEmpty())continue;
                if(TrainHabitableSchedule.isExact(stack,level.registryAccess()))schedules++;
                else if(stack.is(Items.COAL))coal+=stack.getCount();
                else if(stack.is(Items.BREAD))bread+=stack.getCount();
                else need(false);
            }
        }
        need(schedules==1&&bread==8&&coal==3);
    }
    private void stage(String next){phase=next;phaseTicks=0;}
    private void emptyPlayers(){
        need(active.getPlayerList().getPlayers().isEmpty()&&level.players().isEmpty());
    }
    private void scope(){
        need(active instanceof DedicatedServer&&active.isSameThread()&&active.usesAuthentication()
            &&level.dimension().equals(Level.OVERWORLD)&&level.getForcedChunks().isEmpty()
            &&level.getSeed()==5462026L&&level.getChunkSource().getGenerator() instanceof FlatLevelSource);
        emptyPlayers();
    }
    private void checkNoForeign(boolean permitGlue,boolean permitCarriage){
        emptyPlayers();
        for(Entity e:level.getEntitiesOfClass(Entity.class,ZONE)){
            boolean ownGlue=permitGlue&&glueId!=null&&glueId.equals(e.getUUID())&&e instanceof SuperGlueEntity;
            boolean trainEntity=permitCarriage&&e instanceof com.simibubi.create.content.trains.entity.CarriageContraptionEntity
                &&trainId!=null&&Create.RAILWAYS.sided(level).trains.get(trainId)!=null
                &&Create.RAILWAYS.sided(level).trains.get(trainId).carriages.get(0).anyAvailableEntity()==e;
            need(ownGlue||trainEntity);
        }
    }
    private void preflight(){
        gate="PREFLIGHT_CHUNKS";
        for(ChunkPos cp:OWNED)need(level.hasChunkAt(new BlockPos((cp.x<<4)+8,Y,(cp.z<<4)+8))
            &&level.getChunkSource().isPositionTicking(cp.toLong())&&level.areEntitiesLoaded(cp.toLong())
            &&level.isPositionEntityTicking(new BlockPos((cp.x<<4)+8,Y,(cp.z<<4)+8)));
        for(int x=-32;x<=(crew?95:351);x++)for(int z=-8;z<=7;z++){
            gate="PREFLIGHT_FLOOR";need(level.getBlockState(p(x,-1,z)).equals(Blocks.GRASS_BLOCK.defaultBlockState()));
            gate="PREFLIGHT_AIR";for(int y=0;y<=7;y++)need(level.getBlockState(p(x,y,z)).isAir()&&level.getBlockEntity(p(x,y,z))==null);
        }
        gate="PREFLIGHT_ENTITY";checkNoForeign(false,false);
    }
    private void place(Map<BlockPos,BlockState> map){
        for(var e:map.entrySet()){
            need(level.getBlockState(e.getKey()).isAir());
            need(level.setBlock(e.getKey(),e.getValue(),Block.UPDATE_ALL));
        }
        for(var e:map.entrySet())need(level.getBlockState(e.getKey()).equals(e.getValue()));
    }
    private void placeSigns(){
        for(var e:SIGNS.entrySet()){
            need(level.getBlockEntity(e.getKey()) instanceof SignBlockEntity);
            SignBlockEntity sign=(SignBlockEntity)level.getBlockEntity(e.getKey());
            SignText text=sign.getFrontText();
            for(int i=0;i<4;i++)text=text.setMessage(i,Component.literal(e.getValue().get(i)));
            sign.setText(text,true);sign.setChanged();
        }
    }
    private void validateSigns(){
        for(var e:SIGNS.entrySet()){
            need(level.getBlockEntity(e.getKey()) instanceof SignBlockEntity);
            SignBlockEntity sign=(SignBlockEntity)level.getBlockEntity(e.getKey());
            for(int i=0;i<4;i++)need(sign.getFrontText().getMessage(i,false).getString().equals(e.getValue().get(i)));
        }
    }
    private boolean graphReady(BlockPos target,boolean positive){
        boolean[] valid={false};
        TrackTargetingBlockItem.withGraphLocation(level,target,positive,null,EdgePointType.STATION,
           (result,loc)->valid[0]=result==TrackTargetingBlockItem.OverlapResult.VALID&&loc!=null);
        return valid[0];
    }
    private StationBlockEntity station(BlockPos where){
        need(level.getBlockEntity(where) instanceof StationBlockEntity);
        return (StationBlockEntity)level.getBlockEntity(where);
    }
    private void addStation(BlockPos where,BlockPos target,boolean positive){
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
    private boolean stationsReady(){
        StationBlockEntity a=station(SA),b=station(SB);
        if(a.getStation()==null||b.getStation()==null||a.getStation()==b.getStation())return false;
        var ga=a.edgePoint.determineGraphLocation(); var gb=b.edgePoint.determineGraphLocation();
        if(ga==null||gb==null||ga.graph!=gb.graph
           ||!a.edgePoint.getGlobalPosition().equals(A)||!b.edgePoint.getGlobalPosition().equals(B)
           ||a.getAssemblyDirection()!=Direction.EAST||b.getAssemblyDirection()!=Direction.WEST)return false;
        if(!crew)return true;
        var c=station(SC);
        if(c.getStation()==null||c.getStation()==a.getStation()||c.getStation()==b.getStation())return false;
        var gc=c.edgePoint.determineGraphLocation();
        return gc!=null&&gc.graph==ga.graph&&c.edgePoint.getGlobalPosition().equals(C)&&c.getAssemblyDirection()==Direction.EAST;
    }
    private void registry(){
        need(peer!=null);
        var expected=new java.util.HashSet<UUID>();
        if(trainId!=null)need(expected.add(trainId));
        if(peer.trainId!=null)need(expected.add(peer.trainId));
        need(Create.RAILWAYS.sided(level).trains.keySet().equals(expected));
    }
    private Train train(){
        registry();
        var trains=Create.RAILWAYS.sided(level).trains;
        need(trainId!=null&&trains.containsKey(trainId));
        Train t=trains.get(trainId);
        need(t!=null&&t.id.equals(trainId)&&t.owner==null&&t.graph!=null
            &&!t.invalid&&!t.derailed&&t.doubleEnded&&t.carriages.size()==1&&t.carriages.get(0).isOnTwoBogeys()
            &&station(SA).edgePoint.determineGraphLocation()!=null
            &&t.graph==station(SA).edgePoint.determineGraphLocation().graph
            &&t.getCurrentStation()==station(SA).getStation()&&t.runtime.getSchedule()==null
            &&Math.abs(t.speed)<.0001&&Math.abs(t.targetSpeed)<.0001);
        if(peer.trainId!=null){
            Train other=trains.get(peer.trainId);
            need(other!=null&&other!=t&&other.graph!=null&&other.graph!=t.graph);
        }
        return t;
    }
    private boolean nativeIdle(){
        Train t=train();var c=t.carriages.get(0);var e=c.anyAvailableEntity();
        if(e==null)return false;
        need(e.level()==level&&e.getPassengers().isEmpty()&&e.getContraption() instanceof CarriageContraption);
        var cc=(CarriageContraption)e.getContraption();
        need(cc.hasForwardControls()&&cc.hasBackwardControls()&&cc.getSeats().size()==4&&cc.getBlocks().size()==(crew?25:204));
        Map<Block,Integer> observed=new LinkedHashMap<>(),expected=new LinkedHashMap<>();
        for(var info:cc.getBlocks().values())observed.merge(info.state().getBlock(),1,Integer::sum);
        for(var b:CARRIAGE.values())expected.merge(b.getBlock(),1,Integer::sum);
        need(observed.equals(expected));
        if(crew)verifyStocks(t,cc);else{verifyHabitable(t,cc);if(!TrainHabitableSchedule.nativeReady(t,cc))return false;}
        // Bound native entity against original parking area; no motion or player claim.
        Vec3 pos=e.position(); need(Double.isFinite(pos.x)&&Double.isFinite(pos.y)&&Double.isFinite(pos.z)
            &&pos.x>=X-3&&pos.x<=X+9&&Math.abs(pos.z-Z)<=2&&pos.y>=Y&&pos.y<=Y+5);
        if(parked==null)parked=pos;
        need(pos.distanceTo(parked)<.05);
        for(var b:CARRIAGE.keySet())need(level.getBlockState(b).isAir());
        for(var x:TRACK.entrySet())need(level.getBlockState(x.getKey()).equals(x.getValue()));
        for(var x:PLATFORM.entrySet())need(level.getBlockState(x.getKey()).equals(x.getValue()));
        need(!station(SA).isAssembling()&&!station(SB).isAssembling()&&(!crew||!station(SC).isAssembling())); validateSigns();
        checkNoForeign(false,true);
        return true;
    }

    private BarrelBlockEntity barrel(BlockPos p){
        need(level.getBlockEntity(p) instanceof BarrelBlockEntity);return (BarrelBlockEntity)level.getBlockEntity(p);
    }
    private int count(MountedItemStorage box,net.minecraft.world.item.Item item){
        int total=0;for(int i=0;i<box.getSlots();i++){ItemStack st=box.getStackInSlot(i);if(!st.isEmpty()){need(st.is(item));total+=st.getCount();}}
        return total;
    }
    private int count(BarrelBlockEntity box,net.minecraft.world.item.Item item){
        int total=0;for(int i=0;i<box.getContainerSize();i++){ItemStack st=box.getItem(i);if(!st.isEmpty()){need(st.is(item));total+=st.getCount();}}
        return total;
    }
    private void verifyStocks(Train t,CarriageContraption cc){
        need(cc.getStorage()==t.carriages.get(0).storage);
        var all=cc.getStorage().getAllItemStorages();need(all.size()==2&&cc.getStorage().getFuelItems()!=null);
        int empty=0,loaded=0;
        for(var e:all.entrySet()){
            need(cc.getBlocks().get(e.getKey()).state().is(Blocks.BARREL)&&e.getValue().getSlots()==27);
            int sum=count(e.getValue(),Items.IRON_INGOT);
            if(sum==0)empty++;else{need(sum==3);loaded++;}
        }
        need(empty==1&&loaded==1&&t.fuelTicks==0);
        need(count(barrel(p(0,0,6)),Items.COAL)==2);
        for(int x:new int[]{-24,2,64})need(count(barrel(p(x,0,6)),Items.IRON_INGOT)==0);
    }
    boolean begun(){return !phase.equals("INERT");}
    void begin(){
        scope();need(peer!=null&&phase.equals("INERT")&&!Files.exists(receipt,LinkOption.NOFOLLOW_LINKS));
        registry();
        if(crew){need(peer.ready()&&peer.trainId!=null);peer.verify();}
        else need(!peer.begun()&&Create.RAILWAYS.sided(level).trackNetworks.isEmpty());
        gate="PREFLIGHT";preflight();gate="TRACK";place(TRACK);gate="PLATFORM";place(PLATFORM);gate="SIGNS";placeSigns();
        stage("GRAPH");
    }
    void cold()throws Exception{
        scope();need(phase.equals("INERT")&&Files.isRegularFile(receipt,LinkOption.NOFOLLOW_LINKS)
            &&receipt.toRealPath().equals(receipt)&&Files.size(receipt)>37&&Files.size(receipt)<=128);
        String[] parts=Files.readString(receipt,java.nio.charset.StandardCharsets.US_ASCII).split("\n",-1);
        need(parts.length==5&&parts[4].isEmpty());trainId=UUID.fromString(parts[0]);need(trainId.toString().equals(parts[0]));
        double[] xyz=new double[3];for(int i=0;i<3;i++){xyz[i]=Double.valueOf(parts[i+1]);need(Double.isFinite(xyz[i])&&Double.toHexString(xyz[i]).equals(parts[i+1]));}
        parked=new Vec3(xyz[0],xyz[1],xyz[2]);need(parked.x>=X-3&&parked.x<=X+9&&Math.abs(parked.z-Z)<=2&&parked.y>=Y&&parked.y<=Y+5);
        stage("COLD");
    }
    boolean ready(){return phase.equals("READY");}
    String witness(){return phase+"_"+gate;}
    void verify(){
        scope();need((ready()||phase.equals("COLD"))&&stationsReady()&&nativeIdle());
    }
    void tickSeed()throws Exception{
        scope();if(ready())return;
        need(++ticks<=600);phaseTicks++;
        switch(phase){
        case "GRAPH":
            gate="GRAPH";need(phaseTicks<=120);
            checkNoForeign(false,false);
            if(!graphReady(A,true)||!graphReady(B,false)||(crew&&!graphReady(C,true)))return;
            gate="STATION_PLACEMENT";addStation(SA,A,true);addStation(SB,B,false);if(crew)addStation(SC,C,true);
            stage("STATIONS");return;
        case "STATIONS":
            gate="STATION_GRAPH";need(phaseTicks<=120);
            checkNoForeign(false,false);if(!stationsReady())return;
            gate="STATION_NAME";String prefix=crew?"TLC equipage - Gare ":"TLC - Gare ";
            need(station(SA).updateName(prefix+"A")&&station(SB).updateName(prefix+"B"));
            if(crew)need(station(SC).updateName(prefix+"C"));
            registry();need(station(SA).getStation().getPresentTrain()==null);
            gate="CARRIAGE";place(CARRIAGE);
            if(crew){
                gate="STOCK";barrel(p(0,0,6)).setItem(0,new ItemStack(Items.COAL,2));
                barrel(p(1,3,1)).setItem(0,new ItemStack(Items.IRON_INGOT,3));
                barrel(p(0,0,6)).setChanged();barrel(p(1,3,1)).setChanged();
            }else{gate="STOCK";fillHabitable();}
            gate="GLUE";var glue=new SuperGlueEntity(level,glueBox());
            need(level.addFreshEntity(glue));glueId=glue.getUUID();stage("ASSEMBLY");return;
        case "ASSEMBLY":
            if(phaseTicks<10)return;
            gate="GLUE";checkNoForeign(true,false);
            var sourceGlue=level.getEntitiesOfClass(SuperGlueEntity.class,ZONE);
            need(sourceGlue.size()==1&&sourceGlue.get(0).getUUID().equals(glueId)
                &&sourceGlue.get(0).getBoundingBox().equals(glueBox()));
            registry();need(station(SA).getStation().getPresentTrain()==null);
            gate="ASSEMBLY_MODE";StationBlockEntity st=station(SA);need(st.enterAssemblyMode(null));st.refreshAssemblyInfo();
            gate="NATIVE_ASSEMBLY";st.assemble(null);
            Train nativeTrain=st.getStation().getPresentTrain();
            need(nativeTrain!=null&&Create.RAILWAYS.sided(level).trains.get(nativeTrain.id)==nativeTrain);
            trainId=nativeTrain.id;registry();gate="ASSEMBLY_EXIT";need(st.exitAssemblyMode());stage("VERIFY_IDLE");return;
        case "VERIFY_IDLE":
            gate="NATIVE_IDLE";need(phaseTicks<=180);
            if(!stationsReady()||!nativeIdle()){idle=0;return;}
            if(++idle>=21){
                gate="RECEIPT";
                Files.writeString(receipt,trainId+"\n"+Double.toHexString(parked.x)+"\n"+Double.toHexString(parked.y)+"\n"+Double.toHexString(parked.z)+"\n",
                  java.nio.charset.StandardCharsets.US_ASCII,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS);
                stage("READY");
            }
            return;
        default:throw new IllegalStateException("train stage");
        }
    }
}
