package fr.tlc.unified;

import java.nio.charset.StandardCharsets;
import java.util.*;
import com.simibubi.create.Create;
import fr.tlc.trainhabitable.TrainHabitablePlan;
import com.simibubi.create.content.trains.entity.CarriageContraption;
import com.simibubi.create.content.trains.entity.CarriageContraptionEntity;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.Container;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.TamableAnimal;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/** Read-only per-station identity/parked/neutral-layout reobservation for
 * access, not a second installer, closed-seed oracle, pilot or playable claim.
 * Roster only from the strict schema-7 archive/proof/provenance synthetic markers.
 * The owning launcher must pin roster bytes + exact export lineage. */
final class StockReadback {
    private static final List<String> NAMES=List.of(".attempt",".camp-stock",".cart",".crew-airship-stock",".crew-train-stock",".ground-stock",".naval-stock",".stocks",".sub415-stock",".train-stock");
    private record Pose(UUID id,Vec3 at){}
    private record Sable(UUID id,int slot,Vec3 saved){}
    private final ServerLevel level;
    private final Sable ground,naval,sub,crewAirship;
    private final Pose train,crew;
    private final UUID rocket,plane,airship,wolf,cat;
    private final Set<UUID> identities=new HashSet<>();
    private String diagnostic="scope";
    String diagnostic(){return diagnostic;}
    private static final String ARCHIVE="1a4441b829f01c83ad462e28cee79f9c6c099c469135987da11a692d2f33fadc";
    private static final String PROOF="225ed7643c817be477456ef92ea7fa57cd4988db61ddccccf6f852789b9f59d7";
    private static final String PROVENANCE="bcebb34536b87d88159e11a99dd051baf35d4f32086453711a2cfae7a3317790";
    private static final String SOURCE="334fc3523895b5a06ed5251ef7981da45bcd74f9";
    private static final BlockPos CREW_ANCHOR=new BlockPos(4608,80,40);
    private static final AABB CREW_RESERVE=new AABB(4598,79,30,4619,96,56);
    StockReadback(ServerLevel level,byte[] raw,UUID world,UUID rail,String archive,String proof,String provenance,String source){
        this.level=Objects.requireNonNull(level);
        must(raw.length>0&&raw.length<=2048&&world.version()==4&&world.variant()==2&&ARCHIVE.equals(archive)&&PROOF.equals(proof)&&PROVENANCE.equals(provenance)&&SOURCE.equals(source));
        String text=new String(raw,StandardCharsets.US_ASCII);must(Arrays.equals(raw,text.getBytes(StandardCharsets.US_ASCII)));
        var rows=text.split("\n",-1);must(rows.length==12&&rows[11].isEmpty()&&rows[0].equals("TLC_STOCK_ACCESS_7 "+world+" "+archive+" "+proof+" "+provenance+" "+source));
        var marker=new HashMap<String,String[]>();
        for(int i=0;i<NAMES.size();i++){
            String n=NAMES.get(i);var fields=rows[i+1].split(" ",-1);must(fields.length==2&&fields[0].equals(n));
            byte[] b=Base64.getDecoder().decode(fields[1]);must(b.length>0&&b.length<=128&&Base64.getEncoder().encodeToString(b).equals(fields[1]));
            String markerText=new String(b,StandardCharsets.US_ASCII);must(Arrays.equals(b,markerText.getBytes(StandardCharsets.US_ASCII))&&markerText.endsWith("\n"));
            marker.put(n,markerText.substring(0,markerText.length()-1).split("\n",-1));
        }
        must(Arrays.equals(marker.get(".attempt"),new String[]{"ONE CLOSED INSTALL"}));
        String[] r=marker.get(".cart");must(r.length==1&&id(r[0]).equals(rail));
        String[] s=marker.get(".stocks");must(s.length==3);rocket=id(s[0]);plane=id(s[1]);airship=id(s[2]);
        String[] a=marker.get(".camp-stock");must(a.length==2);wolf=id(a[0]);cat=id(a[1]);
        train=pose(marker.get(".train-stock"));crew=pose(marker.get(".crew-train-stock"));
        ground=sable(marker.get(".ground-stock"),false);naval=sable(marker.get(".naval-stock"),true);sub=sable(marker.get(".sub415-stock"),false);
        String[] c=marker.get(".crew-airship-stock");must(c.length==1);
        String[] parts=c[0].split(" ",-1);must(parts.length==3&&parts[2].equals("91"));
        crewAirship=sable(new String[]{parts[0],parts[1]},false);
        must(identities.size()==12&&Set.of(ground.slot,naval.slot,sub.slot,crewAirship.slot).size()==4);
    }
    private static void must(boolean ok){if(!ok)throw new IllegalStateException("stock readback");}
    private UUID id(String s){var v=UUID.fromString(s);must(v.toString().equals(s)&&(v.getLeastSignificantBits()!=0L||v.getMostSignificantBits()!=0L));must(identities.add(v));return v;}
    private static double number(String s){double d=Double.valueOf(s);must(Double.isFinite(d)&&Double.toHexString(d).equals(s));return d;}
    private static Vec3 xyz(String[] f,int i){return new Vec3(number(f[i]),number(f[i+1]),number(f[i+2]));}
    private Pose pose(String[] f){must(f.length==4);return new Pose(id(f[0]),xyz(f,1));}
    private Sable sable(String[] f,boolean position){must(f.length==(position?5:2)&&f[1].matches("0|[1-9][0-9]{0,4}"));int slot=Integer.parseInt(f[1]);must(slot<16384);return new Sable(id(f[0]),slot,position?xyz(f,2):null);}
    private boolean identityIn(Entity e,UUID id,String type,String clazz,StockTransitWitness.Station station){
        return e!=null&&e.getUUID().equals(id)&&e.level()==level&&e.isAlive()&&!e.isRemoved()
            &&BuiltInRegistries.ENTITY_TYPE.getKey(e.getType()).toString().equals(type)&&e.getClass().getName().equals(clazz)
            &&StockPlayerAccess.contains(station,e.getBoundingBox());
    }
    private boolean emptyVehicle(Entity e){return e.getPassengers().isEmpty()&&e.getVehicle()==null&&!e.isPassenger();}
    private boolean air(UUID id,String type,String clazz,double x,double z,int seats){
        Entity e=level.getEntity(id);
        if(!identityIn(e,id,type,clazz,StockTransitWitness.Station.CIVILAIR)||!emptyVehicle(e)||!e.onGround()
            ||Math.abs(e.getX()-x)>1||Math.abs(e.getZ()-z)>1||e.getY()<70.9||e.getY()>72.5||e.getDeltaMovement().length()>.03
            ||!(e instanceof Container inv))return false;
        try{
            if(((Number)GroundWitness.call(e,"getPassengerSpace")).intValue()!=seats)return false;
            int coal=0;for(int k=0;k<inv.getContainerSize();k++){var item=inv.getItem(k);if(!item.isEmpty()){if(!item.is(Items.COAL))return false;coal+=item.getCount();}}return coal==32;
        }catch(ReflectiveOperationException|RuntimeException invalid){return false;}
    }
    private boolean space(){
        Entity e=level.getEntity(rocket);
        if(!identityIn(e,rocket,"ad_astra:tier_1_rocket","earth.terrarium.adastra.common.entities.vehicles.Rocket",StockTransitWitness.Station.SPACE)
            ||!emptyVehicle(e)||e.position().distanceTo(new Vec3(-767.5,65.125,.5))>.05||e.getDeltaMovement().length()>.05)return false;
        try{return Boolean.FALSE.equals(GroundWitness.call(e,"isLaunching"))&&Boolean.FALSE.equals(GroundWitness.call(e,"hasLaunched"))
            &&((Number)GroundWitness.call(e,"tier")).intValue()==1;}
        catch(ReflectiveOperationException|RuntimeException invalid){return false;}
    }
    private boolean animal(UUID id,EntityType<?> type,AABB pen){
        if(!(level.getEntity(id) instanceof TamableAnimal a))return false;
        return a.getUUID().equals(id)&&a.level()==level&&a.getType()==type&&a.isAlive()&&!a.isRemoved()&&!a.isTame()
            &&a.getOwnerUUID()==null&&a.isPersistenceRequired()&&!a.isBaby()&&pen.contains(a.position());
    }
    private boolean train(Pose p,boolean isCrew){
        var nativeTrains=Create.RAILWAYS.sided(level).trains;
        if(!nativeTrains.keySet().equals(Set.of(train.id,crew.id)))return false;
        var t=nativeTrains.get(p.id);var other=nativeTrains.get(isCrew?train.id:crew.id);
        if(t==null||other==null||!t.id.equals(p.id)||t.owner!=null||t.graph==null||other.graph==null||t.graph==other.graph
            ||t.invalid||t.derailed||!t.doubleEnded||t.carriages.size()!=1||!t.carriages.get(0).isOnTwoBogeys()
            ||t.getCurrentStation()==null||t.runtime.getSchedule()!=null||Math.abs(t.speed)>=.0001||Math.abs(t.targetSpeed)>=.0001)return false;
        var e=t.carriages.get(0).anyAvailableEntity();
        return e!=null&&e.level()==level&&!e.isRemoved()&&e.getPassengers().isEmpty()&&e.getContraption() instanceof CarriageContraption cc
            &&cc.hasForwardControls()&&cc.hasBackwardControls()&&cc.getSeats().size()==4&&cc.getBlocks().size()==(isCrew?25:204)
            &&(isCrew||habitableShape(cc))
            &&e.position().distanceTo(p.at)<.05; // Create expands carriage AABB beyond its parked stock. Actor transit still checks full foreign AABB.
    }
    /** Live archive-bound carriage identity, not a parked-entry authorization.
     * Moving cabin interaction is limited to this one train and this route. */
    CarriageContraptionEntity habitableEntity(int target){
        if(!level.getServer().isSameThread()||!level.getForcedChunks().isEmpty())return null;
        try{
            var nativeTrains=Create.RAILWAYS.sided(level).trains;
            if(!nativeTrains.keySet().equals(Set.of(train.id,crew.id)))return null;
            var t=nativeTrains.get(train.id);var other=nativeTrains.get(crew.id);
            if(t==null||other==null||!t.id.equals(train.id)||t.owner!=null||t.graph==null||other.graph==null||t.graph==other.graph
                ||t.invalid||t.derailed||!t.doubleEnded||t.carriages.size()!=1||!t.carriages.get(0).isOnTwoBogeys())return null;
            var carriage=t.carriages.get(0);var e=carriage.anyAvailableEntity();
            if(e==null||e.getId()!=target||level.getEntity(target)!=e||e.getCarriage()!=carriage||e.level()!=level||e.isRemoved()||!e.isAlive()
                ||!(e.getContraption() instanceof CarriageContraption cc)||!cc.hasForwardControls()||!cc.hasBackwardControls()
                ||cc.getSeats().size()!=4||cc.getBlocks().size()!=204||!habitableShape(cc)||cc.getStorage()!=carriage.storage)return null;
            var pos=e.position();if(!Double.isFinite(pos.x)||!Double.isFinite(pos.y)||!Double.isFinite(pos.z)
                ||!StockPlayerAccess.contains(StockTransitWitness.Station.TRAIN,new AABB(pos.x-.01,pos.y-.01,pos.z-.01,pos.x+.01,pos.y+.01,pos.z+.01)))return null;
            var stores=cc.getStorage().getAllItemStorages();
            if(!stores.keySet().equals(Set.of(localPoint(cc,TrainHabitablePlan.SCHEDULE_BARREL),localPoint(cc,TrainHabitablePlan.SUPPLY_BARREL)))
                ||stores.values().stream().anyMatch(box->box.getSlots()!=27))return null;
            return e;
        }catch(RuntimeException refused){return null;}
    }
    private static BlockPos origin(CarriageContraption cc){
        return new BlockPos(cc.getBlocks().keySet().stream().mapToInt(BlockPos::getX).min().orElseThrow(),
            cc.getBlocks().keySet().stream().mapToInt(BlockPos::getY).min().orElseThrow(),
            cc.getBlocks().keySet().stream().mapToInt(BlockPos::getZ).min().orElseThrow());
    }
    private static BlockPos localPoint(BlockPos origin,TrainHabitablePlan.Point q){return origin.offset(q.x(),q.y()-1,q.z()+2);}
    static BlockPos localPoint(CarriageContraption cc,TrainHabitablePlan.Point q){return localPoint(origin(cc),q);}
    private boolean habitableShape(CarriageContraption cc){
        if(!Boolean.TRUE.equals(cc.blockConductors.getFirst())||!Boolean.TRUE.equals(cc.blockConductors.getSecond()))return false;
        var origin=origin(cc);
        for(var c:TrainHabitablePlan.body()){
            var info=cc.getBlocks().get(localPoint(origin,c.point()));
            if(info==null||!BuiltInRegistries.BLOCK.getKey(info.state().getBlock()).toString().equals(c.block()))return false;
        }
        return true;
    }
    /** Exact real native UUID -> allocation slot association, not only
     * equality of two unordered sets. Sable pinned getSubLevel(x,z) reads
     * relative 128x128 slots using x+(z<<7), no loading/allocation. */
    private Map<UUID,Object> sableBodies()throws ReflectiveOperationException{
        diagnostic="container";var container=GroundWitness.container(level);var ids=new HashMap<UUID,Object>();var slots=new BitSet();
        List<Sable> roster=List.of(ground,naval,sub,crewAirship);
        for(Sable r:roster)slots.set(r.slot);
        diagnostic="occupancy";if(!container.occupied().equals(slots)||container.bodies().size()!=4)return null;
        // Use the typed pinned native API here, not the reflective boxed
        // width comparison which refused the actual four-body restore.
        diagnostic="log_side";var nativeContainer=dev.ryanhcode.sable.api.sublevel.SubLevelContainer.getContainer(level);
        if(nativeContainer!=container.value())return null;
        int side=nativeContainer.getLogSideLength();
        if(side!=7){diagnostic=side>=0&&side<=16?"log_side_"+side:"log_side_invalid";return null;}
        diagnostic="identity";
        for(Object b:container.bodies()){
            if(b==null||GroundWitness.call(b,"getLevel")!=level||!Boolean.FALSE.equals(GroundWitness.call(b,"isRemoved"))
                ||!(GroundWitness.call(b,"getUniqueId") instanceof UUID id)||ids.put(id,b)!=null)return null;
        }
        diagnostic="id_set";if(!ids.keySet().equals(Set.of(ground.id,naval.id,sub.id,crewAirship.id)))return null;
        for(Sable r:roster){
            diagnostic="slot_lookup";Object b=ids.get(r.id),nativeSlot=nativeContainer.getSubLevel(r.slot&127,r.slot>>7);
            if(nativeSlot!=b)return null;
            diagnostic="plot_owner";if(GroundWitness.call(GroundWitness.call(b,"getPlot"),"getSubLevel")!=b)return null;
        }
        diagnostic="sable_ok";return ids;
    }
    private static AABB bounds(Object body)throws ReflectiveOperationException{
        Object box=GroundWitness.call(body,"boundingBox");double[] a=new double[6];String[] fields={"minX","minY","minZ","maxX","maxY","maxZ"};
        for(int i=0;i<6;i++)a[i]=((Number)GroundWitness.call(box,fields[i])).doubleValue();
        for(int i=0;i<3;i++)if(!Double.isFinite(a[i])||!Double.isFinite(a[i+3])||a[i]>=a[i+3])return null;
        return new AABB(a[0],a[1],a[2],a[3],a[4],a[5]);
    }
    private static double num(Object target,String method)throws ReflectiveOperationException{
        return ((Number)GroundWitness.call(target,method)).doubleValue();
    }
    private static Vec3 vec(Object target)throws ReflectiveOperationException{
        return new Vec3(num(target,"x"),num(target,"y"),num(target,"z"));
    }
    private boolean sable(Sable selected,StockTransitWitness.Station station)throws ReflectiveOperationException{
        Map<UUID,Object> ids=sableBodies();if(ids==null)return false;
        diagnostic="ground_bounds";Object body=ids.get(selected.id);AABB box=bounds(body);
        if(box==null||!StockPlayerAccess.contains(station,box))return false;
        diagnostic="saved_pose";if(selected.saved!=null){
            Vec3 actual=vec(GroundWitness.call(GroundWitness.call(body,"logicalPose"),"position"));
            if(!Double.isFinite(actual.x)||!Double.isFinite(actual.y)||!Double.isFinite(actual.z)||actual.distanceTo(selected.saved)>.6)return false;
        }
        diagnostic="stock_ok";return true;
    }
    /** Initial parked crew airship readback: no global zero-actor assumption.
     * Refuse if local physical reserve occupied, pose/drift or stock idle
     * machinery differs. Not route, control, launch or player credit. */
    boolean crewAirshipReady(){
        if(!level.getServer().isSameThread()||!level.getForcedChunks().isEmpty())return false;
        try{
            Map<UUID,Object> ids=sableBodies();if(ids==null)return false;
            diagnostic="crew_bounds";Object body=ids.get(crewAirship.id);AABB box=bounds(body);
            if(box==null||!TransitSafety.inside(CREW_RESERVE,box)
                ||!level.getEntitiesOfClass(Entity.class,CREW_RESERVE).isEmpty())return false;
            diagnostic="crew_chunks";for(int x=4598>>4;x<=4618>>4;x++)for(int z=30>>4;z<=55>>4;z++)
                if(level.getChunkSource().getChunkNow(x,z)==null)return false;
            diagnostic="crew_pose";Object plot=GroundWitness.call(body,"getPlot");BlockPos center=(BlockPos)GroundWitness.call(plot,"getCenterBlock");
            if(center.equals(CREW_ANCHOR))return false;
            Object pose=GroundWitness.call(body,"logicalPose");
            for(int x:new int[]{-7,8})for(int y:new int[]{0,14})for(int z:new int[]{-7,8}){
                Vec3 in=new Vec3(center.getX()+x,center.getY()+y,center.getZ()+z),want=new Vec3(CREW_ANCHOR.getX()+x,CREW_ANCHOR.getY()+y,CREW_ANCHOR.getZ()+z);
                Object got=pose.getClass().getMethod("transformPosition",Vec3.class).invoke(pose,in);
                if(!(got instanceof Vec3 actual)||!Double.isFinite(actual.x)||!Double.isFinite(actual.y)||!Double.isFinite(actual.z)||actual.distanceTo(want)>.005)return false;
            }
            // Same exact read-only native body handle and velocity thresholds
            // as closed stock proof. No tick, force, teleport or actuator.
            diagnostic="crew_velocity";Class<?> hc=Class.forName("dev.ryanhcode.sable.api.physics.handle.RigidBodyHandle"),vc=Class.forName("org.joml.Vector3d");
            Object handle=hc.getMethod("of",Class.forName("dev.ryanhcode.sable.sublevel.ServerSubLevel")).invoke(null,body);
            if(handle==null||!Boolean.TRUE.equals(GroundWitness.call(handle,"isValid")))return false;
            Vec3 v=vec(handle.getClass().getMethod("getLinearVelocity",vc).invoke(handle,vc.getConstructor().newInstance()));
            Vec3 av=vec(handle.getClass().getMethod("getAngularVelocity",vc).invoke(handle,vc.getConstructor().newInstance()));
            if(!(Math.hypot(v.x,v.z)<=.05&&Math.abs(v.y)<=.05&&av.length()<=.01))return false;
            diagnostic="crew_links";for(int side:new int[]{-1,1})for(boolean receive:new boolean[]{false,true}){
                BlockPos at=receive?center.offset(side*7,3,-1):center.offset(side,1,-7);
                var state=blockState(plot,at);var be=blockEntity(plot,at);
                if(state==null||be==null||!BuiltInRegistries.BLOCK.getKey(state.getBlock()).toString().equals("create:redstone_link")
                   ||!state.hasProperty(net.minecraft.world.level.block.state.properties.BlockStateProperties.POWERED)
                   ||state.getValue(net.minecraft.world.level.block.state.properties.BlockStateProperties.POWERED)
                   ||num(be,receive?"getReceivedSignal":"getSignal")!=0)return false;
            }
            diagnostic="crew_motors";for(int x:new int[]{-7,7}){
                var prop=blockEntity(plot,center.offset(x,5,-1));var motor=blockEntity(plot,center.offset(x,5,1));
                if(prop==null||motor==null||!prop.getClass().getName().equals("dev.eriksonn.aeronautics.content.blocks.propeller.small.wooden.WoodenPropellerBlockEntity")
                   ||!motor.getClass().getName().equals("com.simibubi.create.content.kinetics.motor.CreativeMotorBlockEntity")
                   ||num(motor,"getGeneratedSpeed")!=-256||num(motor.getClass().getField("generatedSpeed").get(motor),"getValue")!=256
                   ||!Boolean.FALSE.equals(GroundWitness.call(prop,"isActive"))||num(prop,"getSpeed")!=0||num(prop,"getThrust")!=0
                   ||num(prop,"getScaledThrust")!=0||num(prop,"getAirflow")!=0||prop.getClass().getField("rotationSpeed").getFloat(prop)!=0)return false;
            }
            diagnostic="crew_heat";for(int z:new int[]{-3,3}){
                var lever=blockState(plot,center.offset(0,4,z));var b=blockEntity(plot,center.offset(0,5,z));
                if(lever==null||!lever.hasProperty(net.minecraft.world.level.block.state.properties.BlockStateProperties.POWERED)
                   ||lever.getValue(net.minecraft.world.level.block.state.properties.BlockStateProperties.POWERED)||b==null
                   ||!b.getClass().getName().equals("dev.eriksonn.aeronautics.content.blocks.hot_air.hot_air_burner.HotAirBurnerBlockEntity")
                   ||num(b,"getSignalStrength")!=0||num(b,"getGasOutput")!=0)return false;
                Object knob=null;
                for(Object k:(Collection<?>)GroundWitness.call(b,"getAllBehaviours"))
                    if(k.getClass().getName().equals("dev.eriksonn.aeronautics.content.blocks.hot_air.hot_air_burner.HotAirBurnerValueBehaviour")){if(knob!=null)return false;knob=k;}
                if(knob==null||num(knob,"getValue")!=91)return false;
                Object balloon=GroundWitness.call(b,"getBalloon");
                if(balloon!=null&&!(num(balloon,"getTotalFilledVolume")<=.01&&num(balloon,"getTotalLift")<=.01))return false;
            }
            diagnostic="crew_roof";var roofLever=blockState(plot,center.offset(1,13,0));var roofDock=blockState(plot,center.offset(0,13,0));
            return roofLever!=null&&roofDock!=null&&roofLever.hasProperty(net.minecraft.world.level.block.state.properties.BlockStateProperties.POWERED)
                &&!roofLever.getValue(net.minecraft.world.level.block.state.properties.BlockStateProperties.POWERED)
                &&roofDock.hasProperty(net.minecraft.world.level.block.state.properties.BlockStateProperties.POWERED)
                &&!roofDock.getValue(net.minecraft.world.level.block.state.properties.BlockStateProperties.POWERED)
                &&roofDock.hasProperty(net.minecraft.world.level.block.state.properties.BlockStateProperties.EXTENDED)
                &&!roofDock.getValue(net.minecraft.world.level.block.state.properties.BlockStateProperties.EXTENDED);
        }catch(ReflectiveOperationException|RuntimeException invalid){return false;}
    }
    private net.minecraft.world.level.chunk.LevelChunk plotChunk(Object plot,BlockPos p)throws ReflectiveOperationException{
        var global=new net.minecraft.world.level.ChunkPos(p);Class<?> cp=net.minecraft.world.level.ChunkPos.class;
        if(!Boolean.TRUE.equals(plot.getClass().getMethod("contains",cp).invoke(plot,global)))return null;
        Object local=plot.getClass().getMethod("toLocal",cp).invoke(plot,global);
        Object holder=plot.getClass().getMethod("getChunkHolder",cp).invoke(plot,local);
        Object chunk=plot.getClass().getMethod("getChunk",cp).invoke(plot,local);
        if(holder==null||!(chunk instanceof net.minecraft.world.level.chunk.LevelChunk c)||!c.getPos().equals(global)||c.getLevel()!=level)return null;
        return c;
    }
    private BlockState blockState(Object plot,BlockPos p)throws ReflectiveOperationException{
        var c=plotChunk(plot,p);return c==null?null:c.getBlockState(p);
    }
    private net.minecraft.world.level.block.entity.BlockEntity blockEntity(Object plot,BlockPos p)throws ReflectiveOperationException{
        var c=plotChunk(plot,p);return c==null?null:c.getBlockEntity(p,net.minecraft.world.level.chunk.LevelChunk.EntityCreationType.CHECK);
    }
    private boolean discovery(){
        var states=Map.of(new BlockPos(-1796,-60,1022),Blocks.EMERALD_BLOCK.defaultBlockState(),
            new BlockPos(-1794,-60,1022),Blocks.LAPIS_BLOCK.defaultBlockState(),new BlockPos(-1792,-60,1022),Blocks.DIAMOND_BLOCK.defaultBlockState(),
            new BlockPos(-1790,-60,1022),Blocks.REDSTONE_BLOCK.defaultBlockState(),new BlockPos(-1800,-60,1032),Blocks.IRON_BLOCK.defaultBlockState(),
            new BlockPos(-1784,-60,1032),Blocks.GOLD_BLOCK.defaultBlockState(),new BlockPos(-1788,-60,1022),Blocks.COPPER_BLOCK.defaultBlockState(),
            new BlockPos(-1786,-60,1022),Blocks.BOOKSHELF.defaultBlockState());
        for(var e:states.entrySet()){
            var p=e.getKey();var chunk=level.getChunkSource().getChunkNow(p.getX()>>4,p.getZ()>>4);
            if(chunk==null||!chunk.getBlockState(p).equals(e.getValue())||chunk.getBlockEntity(p)!=null)return false;
        }
        return true;
    }
    UUID groundId(){return ground.id;}
    boolean ready(StockTransitWitness.Station station){
        if(station==null||!level.getServer().isSameThread()||!level.getForcedChunks().isEmpty())return false;
        try{return switch(station){
            case GROUND -> sable(ground,station);
            case NAVAL -> sable(naval,station);
            case SUB415 -> sable(sub,station);
            case TRAIN -> train(train,false);
            case CREW120 -> train(crew,true);
            case CIVILAIR -> air(plane,"immersive_aircraft:biplane","immersive_aircraft.entity.BiplaneEntity",4063.5,.5,1)
                &&air(airship,"immersive_aircraft:airship","immersive_aircraft.entity.AirshipEntity",4096.5,24.5,2);
            case SPACE -> space();
            case DISCOVERY -> discovery();
            case CAMP -> animal(wolf,EntityType.WOLF,new AABB(-757,-60,-1025,-752,-57,-1021))
                &&animal(cat,EntityType.CAT,new AABB(-757,-60,-1020,-752,-57,-1016));
        };}catch(ReflectiveOperationException|RuntimeException refused){return false;}
    }
}
