package fr.tlc.unified;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.Container;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.entity.SignBlockEntity;
import net.minecraft.world.phys.AABB;

/** Exact civil stock fixture oracle adapted by X=4096, floor Y=70.
 * No global settings, spawn, border, permissions, player host, tickets or motion controller. */
final class AirStockStation {
    private static final int X=4096,FLOOR=70,FUEL=32;
    private static final String BIPLANE="immersive_aircraft:biplane",AIRSHIP="immersive_aircraft:airship";
    private static final BlockPos HUB=new BlockPos(X,FLOOR+1,-16);
    private static final Map<BlockPos,List<String>> SIGNS=Map.of(
        new BlockPos(X-7,FLOOR+1,-17),List.of("LAB VOL CIVIL","Biplan : piste","Dirigeable : quai","Pas de quete"),
        new BlockPos(X-3,FLOOR+1,-17),List.of("MONTER : clic","Accroupi + clic","Combustible","Dans le foyer"),
        new BlockPos(X+3,FLOOR+1,-17),List.of("Touches du jeu","Biplan : gaz","Espace / Maj","Cap : gauche/droite"),
        new BlockPos(X+7,FLOOR+1,-17),List.of("DIRIGEABLE","Espace / Maj","Avancer / reculer","R : quitter au sol"));
    private record Spec(String registry,String className,double x,double z,float yaw,int seats){}
    private static final Spec A=new Spec(BIPLANE,"immersive_aircraft.entity.BiplaneEntity",X-32.5,0.5,-90,1);
    private static final Spec B=new Spec(AIRSHIP,"immersive_aircraft.entity.AirshipEntity",X+0.5,24.5,0,2);
    private static final AABB ZONE=new AABB(X-49,FLOOR-1,-21,X+49,FLOOR+20,33);

    private final ServerLevel level;
    private final Map<BlockPos,BlockState> floor=new LinkedHashMap<>();
    private Entity plane,airship;
    private UUID planeId,airshipId;
    private int priorPlane=-1,priorAirship=-1;
    private String gate="guard";
    String gate(){return gate;}
    AirStockStation(ServerLevel l){level=l;buildFloor();}
    private static void must(boolean v){if(!v)throw new IllegalStateException("civil stock refused");}
    List<UUID> seed()throws ReflectiveOperationException{
        must(planeId==null&&airshipId==null);
        install();gate="plane";plane=place(A);gate="airship";airship=place(B);
        planeId=plane.getUUID();airshipId=airship.getUUID();must(!planeId.equals(airshipId));
        gate="initial_actors";checkActors(false);return List.of(planeId,airshipId);
    }
    void bind(UUID a,UUID b){must(a!=null&&b!=null&&!a.equals(b));planeId=a;airshipId=b;}
    void verify(boolean stable)throws ReflectiveOperationException{
        must(planeId!=null&&airshipId!=null);
        plane=level.getEntity(planeId);airship=level.getEntity(airshipId);
        gate="static";checkStatic();gate="lanes";clearLanes();gate="actors";checkActors(stable);
        gate="ticks";if(priorPlane>=0)must(plane.tickCount>priorPlane&&airship.tickCount>priorAirship);
        priorPlane=plane.tickCount;priorAirship=airship.tickCount;
    }
    private void rectangle(int x0,int x1,int z0,int z1,BlockState s){for(int x=x0;x<=x1;x++)for(int z=z0;z<=z1;z++)floor.put(new BlockPos(X+x,FLOOR,z),s);}
    private void buildFloor(){
        rectangle(-48,47,-5,5,Blocks.STONE.defaultBlockState());
        rectangle(-8,8,17,31,Blocks.STONE_BRICKS.defaultBlockState());
        rectangle(-10,10,-20,-10,Blocks.STONE_BRICKS.defaultBlockState());
        rectangle(-2,2,-9,-6,Blocks.STONE_BRICKS.defaultBlockState());
        rectangle(-2,2,6,16,Blocks.STONE_BRICKS.defaultBlockState());
        // Civilian runway center markers, no obstructing structures in runway or airship pad.
        for(int x=-44;x<=43;x+=8)floor.put(new BlockPos(X+x,FLOOR,0),Blocks.WHITE_CONCRETE.defaultBlockState());
        must(floor.size()==1617);
        for(BlockPos b:SIGNS.keySet())must(floor.get(b.below()).is(Blocks.STONE_BRICKS));
    }
    private void air(BlockPos p){must(level.getBlockState(p).isAir()&&level.getBlockEntity(p)==null);}
    void preflight(){
        gate="preflight_entities";must(level.getEntities((Entity)null,ZONE).isEmpty());
        gate="preflight_floor";for(var p:floor.keySet()){
            air(p);for(int y=1;y<=4;y++)air(p.above(y));
        }
        gate="preflight_lanes";clearLanes();
    }
    private void clearLanes(){
        for(int x=-48;x<=47;x++)for(int z=-8;z<=8;z++)for(int y=FLOOR+1;y<=FLOOR+12;y++)air(new BlockPos(X+x,y,z));
        for(int x=-10;x<=10;x++)for(int z=15;z<=32;z++)for(int y=FLOOR+1;y<=FLOOR+12;y++)air(new BlockPos(X+x,y,z));
    }
    private static BlockState signState(){return Blocks.OAK_SIGN.defaultBlockState().setValue(BlockStateProperties.ROTATION_16,0).setValue(BlockStateProperties.WATERLOGGED,false);}
    private void install(){
        preflight();gate="write_floor";for(var e:floor.entrySet())must(level.setBlock(e.getKey(),e.getValue(),Block.UPDATE_ALL));
        gate="write_signs";for(var e:SIGNS.entrySet()){
            must(level.setBlock(e.getKey(),signState(),Block.UPDATE_ALL));must(level.getBlockEntity(e.getKey()) instanceof SignBlockEntity);
            SignBlockEntity b=(SignBlockEntity)level.getBlockEntity(e.getKey());var t=b.getFrontText();var back=b.getBackText();
            for(int i=0;i<4;i++){Component line=Component.literal(e.getValue().get(i));t=t.setMessage(i,line);back=back.setMessage(i,line);}
            b.setText(t,true);b.setText(back,false);b.setWaxed(true);b.setChanged();
        }
        gate="static";checkStatic();gate="lanes";clearLanes();
    }
    private void checkStatic(){
        for(var e:floor.entrySet())must(level.getBlockState(e.getKey()).equals(e.getValue()));
        for(var e:SIGNS.entrySet()){
            must(level.getBlockState(e.getKey()).equals(signState())&&level.getBlockEntity(e.getKey()) instanceof SignBlockEntity);
            var b=(SignBlockEntity)level.getBlockEntity(e.getKey());must(b.isWaxed());
            for(int i=0;i<4;i++)must(b.getFrontText().getMessage(i,false).getString().equals(e.getValue().get(i))
                &&b.getBackText().getMessage(i,false).getString().equals(e.getValue().get(i)));
        }
        air(HUB);air(HUB.above());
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
}
