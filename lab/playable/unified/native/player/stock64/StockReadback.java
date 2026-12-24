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
 * Roster only from the strict schema-2 archive's verified synthetic markers.
 * The owning launcher must pin roster bytes + exact export lineage. */
final class StockReadback {
    private static final List<String> NAMES=List.of(".attempt",".camp-stock",".cart",".crew-train-stock",".ground-stock",".naval-stock",".stocks",".sub415-stock",".train-stock");
    private record Pose(UUID id,Vec3 at){}
    private record Sable(UUID id,int slot,Vec3 saved){}
    private final ServerLevel level;
    private final Sable ground,naval,sub;
    private final Pose train,crew;
    private final UUID rocket,plane,airship,wolf,cat;
    private final Set<UUID> identities=new HashSet<>();
    StockReadback(ServerLevel level,byte[] raw,UUID world,UUID rail,String proof){
        this.level=Objects.requireNonNull(level);
        must(raw.length>0&&raw.length<=2048&&proof.matches("[a-f0-9]{64}"));
        String text=new String(raw,StandardCharsets.US_ASCII);must(Arrays.equals(raw,text.getBytes(StandardCharsets.US_ASCII)));
        var rows=text.split("\n",-1);must(rows.length==11&&rows[10].isEmpty()&&rows[0].equals("TLC_STOCK_ACCESS_1 "+world+" "+proof));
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
        must(identities.size()==11&&Set.of(ground.slot,naval.slot,sub.slot).size()==3);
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
    private boolean sable(Sable selected,StockTransitWitness.Station station)throws ReflectiveOperationException{
        var container=GroundWitness.container(level);var ids=new HashMap<UUID,Object>();var slots=new BitSet();
        for(Sable r:List.of(ground,naval,sub))slots.set(r.slot);
        if(!container.occupied().equals(slots))return false;
        for(Object b:container.bodies()){
            if(b==null||GroundWitness.call(b,"getLevel")!=level||!Boolean.FALSE.equals(GroundWitness.call(b,"isRemoved"))
                ||!(GroundWitness.call(b,"getUniqueId") instanceof UUID id)||ids.put(id,b)!=null)return false;
        }
        if(!ids.keySet().equals(Set.of(ground.id,naval.id,sub.id)))return false;
        Object body=ids.get(selected.id),box=GroundWitness.call(body,"boundingBox");double[] a=new double[6];String[] fields={"minX","minY","minZ","maxX","maxY","maxZ"};
        for(int i=0;i<6;i++)a[i]=((Number)GroundWitness.call(box,fields[i])).doubleValue();
        for(int i=0;i<3;i++)if(!Double.isFinite(a[i])||!Double.isFinite(a[i+3])||a[i]>=a[i+3])return false;
        if(!StockPlayerAccess.contains(station,new AABB(a[0],a[1],a[2],a[3],a[4],a[5])))return false;
        if(selected.saved!=null){Object p=GroundWitness.call(GroundWitness.call(body,"logicalPose"),"position");
            var actual=new Vec3(((Number)GroundWitness.call(p,"x")).doubleValue(),((Number)GroundWitness.call(p,"y")).doubleValue(),((Number)GroundWitness.call(p,"z")).doubleValue());
            if(!Double.isFinite(actual.x)||!Double.isFinite(actual.y)||!Double.isFinite(actual.z)||actual.distanceTo(selected.saved)>.6)return false;}
        return true;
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
