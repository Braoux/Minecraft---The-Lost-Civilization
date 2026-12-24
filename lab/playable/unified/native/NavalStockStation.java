package fr.tlc.unified;

import com.google.gson.JsonParser;
import com.google.gson.JsonObject;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.SignBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/** Relocated naval294 fixture, native stock only. Owned by the common host. */
final class NavalStockStation {
    private static final String S="dev.ryanhcode.sable.",ENGINE="create_high_seas:boat_engine",SEAT="create:white_seat";
    private static final String RLE="fd59077972baf33f92255672dd3344219712a158f7d8afe26d3a7842ee92433f";
    private static final BlockPos O=new BlockPos(768,-53,-1024),ANCHOR=O.offset(-9,3,-3);
    private static final Map<BlockPos,List<String>> SIGNS=Map.of(
        O.offset(-15,2,-2),List.of("BATEAU D'ESSAI","Quai : retour","Main vide","Clic droit"),
        O.offset(-15,2,0),List.of("Accroupi + clic","Moteur : ON","Attends fuel","Clic : barre"),
        O.offset(-15,2,2),List.of("RETOUR / RESET","Tous au quai","Moteur arrete","Clic : reset"));
    private final ServerLevel level;
    private final SableLedger ledger;
    private final GroundStockStation ground;
    private final Path receipt;
    private Map<BlockPos,BlockState> guard,solid,water,hull,expected,after;
    private Object rig;
    private UUID id;
    private int slot,ticks,samples,verifySamples,foreignCount;
    private String foreignFamily="none";
    private BlockPos center,engine;
    private BlockEntity be;
    private Pose initial,steady,stocked,saved,lastPose;
    private Vec3 berth;
    private enum Phase {NEW,INSTALLED,ASSEMBLED,STOCKED,READY}
    private Phase phase=Phase.NEW;
    private String gate="scope";
    private record Pose(double x,double y,double z){
        double horiz(Pose p){return Math.hypot(x-p.x,z-p.z);}
        boolean near(Pose p,double horizontal,double vertical){return horiz(p)<=horizontal&&Math.abs(y-p.y)<=vertical;}
    }
    NavalStockStation(ServerLevel level,Path root,SableLedger ledger,GroundStockStation ground){
        this.level=level;this.ledger=ledger;this.ground=ground;receipt=root.resolve(".naval-stock");
    }
    String gate(){return gate;}
    String refusalMetrics(){
        Pose p=lastPose;
        int dx=p==null||initial==null?-1:mm(Math.abs(p.x-initial.x));
        int dz=p==null||initial==null?-1:mm(Math.abs(p.z-initial.z));
        int drop=p==null||initial==null?0:mm(initial.y-p.y);
        int height=p==null?0:mm(p.y-O.getY());
        int steadyH=p==null||steady==null?-1:mm(p.horiz(steady));
        int steadyV=p==null||steady==null?-1:mm(Math.abs(p.y-steady.y));
        return "TLC_UNIFIED_CORE_NAVAL_METRICS tick="+Math.min(ticks,500)+" samples="+Math.min(samples,81)
            +" pose="+(p==null?0:1)+" dx_mm="+dx+" dz_mm="+dz+" drop_mm="+drop+" height_mm="+height+" steady_h_mm="+steadyH+" steady_v_mm="+steadyV;
    }
    String actorMetrics(){return "TLC_UNIFIED_CORE_NAVAL_ACTORS count="+Math.min(foreignCount,999)+" family="+foreignFamily;}
    private static int mm(double n){return (int)Math.round(Math.max(-999999,Math.min(999999,n*1000.0)));}
    boolean begun(){return phase!=Phase.NEW;}
    boolean ready(){return phase==Phase.READY;}
    private static void must(boolean v){if(!v)throw new IllegalStateException("naval stock guard");}
    private void readPlan()throws Exception{
        JsonObject plan;
        try(var in=getClass().getResourceAsStream("/tlc294/naval-basin-v0.1-fixture-rle.json")){
            must(in!=null);byte[] data=in.readNBytes(65536);
            must(in.read()==-1&&HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(data)).equals(RLE));
            plan=JsonParser.parseString(new String(data,StandardCharsets.UTF_8)).getAsJsonObject();
        }
        guard=expand(plan,"guard",18060);solid=expand(plan,"solid_stage",2319);water=expand(plan,"water_stage",6003);hull=expand(plan,"boat_stage",58);
        expected=new LinkedHashMap<>(guard);
        for(var part:List.of(solid,water,hull))for(var e:part.entrySet()){
            must(expected.get(e.getKey())!=null&&expected.get(e.getKey()).isAir());expected.put(e.getKey(),e.getValue());
        }
        after=new LinkedHashMap<>(expected);for(var p:hull.keySet())after.put(p,Blocks.AIR.defaultBlockState());
    }
    private Map<BlockPos,BlockState> expand(JsonObject plan,String key,int count){
        var out=new LinkedHashMap<BlockPos,BlockState>();
        for(var item:plan.getAsJsonArray(key)){
            var r=item.getAsJsonArray();int y=r.get(0).getAsInt(),z=r.get(1).getAsInt(),a=r.get(2).getAsInt(),b=r.get(3).getAsInt();
            must(r.size()==5&&y>=-5&&y<=6&&z>=-21&&z<=21&&a>=-17&&b<=17&&a<=b);
            BlockState state=state(r.get(4).getAsString());for(int x=a;x<=b;x++)must(out.put(O.offset(x,y,z),state)==null);
        }
        must(out.size()==count);return out;
    }
    private BlockState state(String expr){
        int i=expr.indexOf('[');ResourceLocation loc=ResourceLocation.parse(i<0?expr:expr.substring(0,i));
        var b=BuiltInRegistries.BLOCK.get(loc);must(loc.equals(BuiltInRegistries.BLOCK.getKey(b)));
        if(i<0)return b.defaultBlockState();
        return switch(expr){
            case "minecraft:water[level=0]"->Blocks.WATER.defaultBlockState();
            case "create:white_seat[waterlogged=false]"->b.defaultBlockState().setValue(BlockStateProperties.WATERLOGGED,false);
            case "create_high_seas:boat_engine[facing=north,powered=false]"->b.defaultBlockState().setValue(BlockStateProperties.HORIZONTAL_FACING,Direction.NORTH).setValue(BlockStateProperties.POWERED,false);
            default->throw new IllegalStateException("NAVAL294_STATE_REFUSED");
        };
    }
    private void place(Map<BlockPos,BlockState> m){
        for(var e:m.entrySet()){
            must(level.hasChunkAt(e.getKey())&&level.getBlockState(e.getKey()).isAir()&&level.getBlockEntity(e.getKey())==null);
            must(level.setBlock(e.getKey(),e.getValue(),3));
        }
    }
    private void check(Map<BlockPos,BlockState> m,boolean signs){
        for(var e:m.entrySet()){
            BlockPos p=e.getKey();BlockState want=e.getValue();
            if(signs&&SIGNS.containsKey(p))want=signState();
            must(level.hasChunkAt(p)&&level.getBlockState(p).equals(want));
            if(signs&&SIGNS.containsKey(p)){
                must(level.getBlockEntity(p) instanceof SignBlockEntity);
                var sign=(SignBlockEntity)level.getBlockEntity(p);
                for(int i=0;i<4;i++)must(sign.getFrontText().getMessage(i,false).getString().equals(SIGNS.get(p).get(i))
                    &&sign.getBackText().getMessage(i,false).getString().equals(SIGNS.get(p).get(i)));
                must(sign.isWaxed());
            }else if(BuiltInRegistries.BLOCK.getKey(want.getBlock()).toString().equals(ENGINE)){
                var b=level.getBlockEntity(p);must(b!=null&&b.getClass().getName().equals("com.maxenonyme.highseas.block.entity.BoatEngineBlockEntity"));
            }else must(level.getBlockEntity(p)==null);
        }
    }
    private BlockState signState(){return Blocks.OAK_SIGN.defaultBlockState().setValue(BlockStateProperties.ROTATION_16,12).setValue(BlockStateProperties.WATERLOGGED,false);}
    private void addSigns(){
        for(var e:SIGNS.entrySet()){
            BlockPos p=e.getKey();must(after.get(p)!=null&&after.get(p).isAir()&&level.getBlockState(p).isAir()
                &&level.getBlockEntity(p)==null&&level.getBlockState(p.below()).is(Blocks.SPRUCE_PLANKS));
            must(level.setBlock(p,signState(),3)&&level.getBlockEntity(p) instanceof SignBlockEntity);
            var b=(SignBlockEntity)level.getBlockEntity(p);var f=b.getFrontText();var back=b.getBackText();
            for(int i=0;i<4;i++){var line=Component.literal(e.getValue().get(i));f=f.setMessage(i,line);back=back.setMessage(i,line);}
            b.setText(f,true);b.setText(back,false);b.setWaxed(true);b.setChanged();
        }
    }
    private static Object call(Object o,String m){
        try{return o.getClass().getMethod(m).invoke(o);}
        catch(ReflectiveOperationException e){throw new IllegalStateException("NAVAL294_ABI_REFUSED");}
    }
    private static double number(Object o,String m){double n=((Number)call(o,m)).doubleValue();must(Double.isFinite(n));return n;}
    private Pose pose(){Object p=call(call(rig,"logicalPose"),"position");return new Pose(number(p,"x"),number(p,"y"),number(p,"z"));}
    private void assemble()throws Exception{
        ground.verify();ledger.verify();check(expected,false);
        for(int x=-9;x<=-5;x++)for(int y=3;y<=4;y++)for(int z=-3;z<=4;z++){
            var p=O.offset(x,y,z);must(level.getFluidState(p).isEmpty()&&(hull.containsKey(p)?level.getBlockState(p).equals(hull.get(p)):level.getBlockState(p).isAir()));
        }
        Class<?> intf=Class.forName(S+"companion.math.BoundingBox3ic");
        Object box=Class.forName(S+"companion.math.BoundingBox3i").getConstructor(int.class,int.class,int.class,int.class,int.class,int.class)
            .newInstance(ANCHOR.getX(),ANCHOR.getY(),ANCHOR.getZ(),ANCHOR.getX()+4,ANCHOR.getY()+1,ANCHOR.getZ()+7);
        rig=Class.forName(S+"api.SubLevelAssemblyHelper").getMethod("assembleBlocks",ServerLevel.class,BlockPos.class,Iterable.class,intf)
            .invoke(null,level,ANCHOR,new ArrayList<>(hull.keySet()),box);
        must(rig!=null&&rig.getClass().getName().equals(S+"sublevel.ServerSubLevel"));
        id=(UUID)call(rig,"getUniqueId");must(id!=null&&!id.equals(new UUID(0,0)));slot=ledger.register(rig);ground.verify();bindRig();check(after,false);checkRig(0,false);
        initial=pose();
    }
    private void bindRig()throws ReflectiveOperationException{
        must(ledger.body(id)==rig&&id.equals(call(rig,"getUniqueId"))&&call(rig,"getLevel")==level&&!(boolean)call(rig,"isRemoved"));
        center=(BlockPos)call(call(rig,"getPlot"),"getCenterBlock");must(!center.equals(ANCHOR));
        engine=center.offset(O.offset(-7,4,4).subtract(ANCHOR));be=level.getBlockEntity(engine);
        must(be!=null&&be.getClass().getName().equals("com.maxenonyme.highseas.block.entity.BoatEngineBlockEntity"));
    }
    private void checkRig(int coal,boolean parked)throws ReflectiveOperationException{
        gate="rig_identity";
        must(ledger.body(id)==rig&&id.equals(call(rig,"getUniqueId"))&&call(rig,"getLevel")==level
            &&!(boolean)call(rig,"isRemoved")&&center.equals(call(call(rig,"getPlot"),"getCenterBlock"))&&level.getBlockEntity(engine)==be);
        int seats=0,engines=0;
        for(var e:hull.entrySet()){
            gate="rig_hull_state";var p=center.offset(e.getKey().subtract(ANCHOR));var observed=level.getBlockState(p);must(observed.equals(e.getValue()));
            String key=BuiltInRegistries.BLOCK.getKey(observed.getBlock()).toString();
            if(key.equals(SEAT))seats++;
            if(!key.equals(ENGINE)){gate="rig_foreign_be";must(level.getBlockEntity(p)==null);}
            if(key.equals(ENGINE)){
                engines++;gate="rig_fuel";var f=(SimpleContainer)call(be,"getFuelSlot");
                must(f.getContainerSize()==1&&(coal==0?f.isEmpty():f.getItem(0).is(Items.COAL)&&f.getItem(0).getCount()==coal));
                gate="rig_controls";must(!(boolean)call(be,"hasDriver")&&!(boolean)call(be,"hasFuel")&&Math.abs(number(be,"getThrottle"))<=0.001&&Math.abs(number(be,"getSteer"))<=0.001);
                if(parked){gate="rig_disabled";must(!(boolean)call(be,"isEnabled")&&number(be,"getThrottleCap")==2);}
            }
        }
        gate="rig_cell_counts";must(seats==3&&engines==1);
    }
    private Vec3 checkBerth()throws Exception{
        Vec3 a=(Vec3)be.getClass().getMethod("helmAnchor",BlockPos.class,Direction.class).invoke(null,engine,Direction.NORTH);
        must(Math.abs(a.x-(engine.getX()+0.1875))<=1e-6&&Math.abs(a.y-engine.getY())<=1e-6&&Math.abs(a.z-(engine.getZ()-1.25))<=1e-6);
        AABB seat=new AABB(a.x-.25,a.y+.3,a.z-.25,a.x+.25,a.y+1.5,a.z+.25);
        must(level.noBlockCollision(null,seat)&&!level.noBlockCollision(null,seat.move(0,-1,0)));
        BlockPos foot=center.offset(O.offset(-9,3,0).subtract(ANCHOR));Vec3 local=new Vec3(foot.getX()+.5,foot.getY()+1.01,foot.getZ()+.5);
        must(level.getBlockState(foot).is(Blocks.SPRUCE_PLANKS)&&level.noBlockCollision(null,body(local)));
        Object p=call(rig,"logicalPose");
        Vec3 world=(Vec3)p.getClass().getMethod("transformPosition",Vec3.class).invoke(p,local);
        BlockPos dock=O.offset(-10,1,0);Vec3 standing=new Vec3(dock.getX()+.5,dock.getY()+1.01,dock.getZ()+.5);
        must(level.getBlockState(dock).is(Blocks.SPRUCE_PLANKS)&&level.noBlockCollision(null,body(standing))
            &&Double.isFinite(world.x)&&Double.isFinite(world.y)&&Double.isFinite(world.z)
            &&Math.hypot(world.x-standing.x,world.z-standing.z)<=1.75&&Math.abs(world.y-standing.y)<=1);
        for(int x=-14;x<=-10;x++){
            BlockPos q=O.offset(x,1,0);Vec3 walk=new Vec3(q.getX()+.5,q.getY()+1.01,q.getZ()+.5);
            must(level.getBlockState(q).is(Blocks.SPRUCE_PLANKS)&&level.noBlockCollision(null,body(walk))&&level.getFluidState(q.above()).isEmpty());
        }
        return world;
    }
    private static AABB body(Vec3 p){return new AABB(p.x-.25,p.y,p.z-.25,p.x+.25,p.y+1.8,p.z+.25);}
    private void stock()throws Exception{
        berth=checkBerth();
        if((boolean)call(be,"isEnabled"))call(be,"toggleEnabled");
        be.getClass().getMethod("setThrottleCap",int.class).invoke(be,2);
        var f=(SimpleContainer)call(be,"getFuelSlot");must(f.getContainerSize()==1&&f.isEmpty());
        f.setItem(0,new ItemStack(Items.COAL,8));be.setChanged();checkRig(8,true);
        addSigns();check(after,true);stocked=pose();
    }
    private void noActors(){
        gate="actor_scope";foreignCount=0;foreignFamily="none";
        must(level.getServer().isSameThread()&&level.getServer().getPlayerList().getPlayers().isEmpty()&&level.players().isEmpty());
        gate="foreign_entities";
        var found=level.getEntities((Entity)null,new AABB(O.getX()-18,O.getY()-6,O.getZ()-22,O.getX()+19,O.getY()+8,O.getZ()+23));
        foreignCount=found.size();
        var families=new HashSet<String>();
        for(var entity:found){
            String key=BuiltInRegistries.ENTITY_TYPE.getKey(entity.getType()).toString();
            families.add(key.equals("minecraft:item")?"item":key.equals("minecraft:experience_orb")?"xp":key.equals("minecraft:armor_stand")?"armor_stand":key.equals("create:seat")?"create_seat":key.startsWith("minecraft:")?"vanilla":key.startsWith("sable:")?"sable":key.startsWith("create_high_seas:")?"high_seas":"other");
        }
        if(!families.isEmpty())foreignFamily=families.size()==1?families.iterator().next():"mixed";
        must(found.isEmpty());
    }
    void begin()throws Exception{
        noActors();gate="begin_state";must(phase==Phase.NEW&&ground.ready()&&!Files.exists(receipt,LinkOption.NOFOLLOW_LINKS));
        gate="plan";readPlan();ground.verify();ledger.verify();
        gate="pristine";check(guard,false);for(var p:guard.keySet())must(level.getBlockEntity(p)==null);
        gate="place";place(solid);check(solid,false);place(water);check(water,false);place(hull);check(expected,false);
        phase=Phase.INSTALLED;ticks=0;
    }
    void tickSeed()throws Exception{
        noActors();gate="tick_state";must(begun()&&!ready());long t=++ticks;
        if(phase==Phase.INSTALLED){
            if(t<20)return;
            gate="assemble";must(t==20);assemble();phase=Phase.ASSEMBLED;return;
        }
        if(phase==Phase.ASSEMBLED){
            gate="settle";checkRig(0,false);gate="settle_pose";Pose p=pose();lastPose=p;gate="settle_bounds";must(Math.abs(p.x-initial.x)<=2&&Math.abs(p.z-initial.z)<=2&&p.y>O.getY()-4&&p.y<O.getY()+6);
            if(t==120)steady=p;
            if(t>=120){samples++;gate="settle_window";must(steady!=null&&p.near(steady,.5,.25));}
            if(t==200){
                gate="settle_layout";check(after,false);gate="settle_depth";must(samples==81&&initial.y-p.y>=1.5&&p.y>=O.getY()-1&&p.y<=O.getY()+1.5);
                gate="stock";stock();phase=Phase.STOCKED;
            }
            return;
        }
        gate="idle";must(phase==Phase.STOCKED);checkRig(8,true);gate="idle_pose";Pose p=pose();lastPose=p;must(p.near(stocked,.5,.25));
        if(++verifySamples==20){
            check(after,true);must(checkBerth().distanceTo(berth)<=.5);ground.verify();
            gate="receipt";saved=p;String raw=id+"\n"+slot+"\n"+Double.toHexString(p.x)+"\n"+Double.toHexString(p.y)+"\n"+Double.toHexString(p.z)+"\n";
            Files.writeString(receipt,raw,StandardCharsets.US_ASCII,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS);
            phase=Phase.READY;verify();
        }
    }
    void cold()throws Exception{
        must(phase==Phase.NEW&&Files.isRegularFile(receipt,LinkOption.NOFOLLOW_LINKS)&&receipt.toRealPath().equals(receipt)&&Files.size(receipt)<=128);
        String raw=Files.readString(receipt,StandardCharsets.US_ASCII);String[] p=raw.split("\n",-1);
        must(p.length==6&&p[5].isEmpty());id=UUID.fromString(p[0]);slot=Integer.parseInt(p[1]);double x=Double.parseDouble(p[2]),y=Double.parseDouble(p[3]),z=Double.parseDouble(p[4]);
        must(Double.isFinite(x)&&Double.isFinite(y)&&Double.isFinite(z)&&Math.abs(x-O.getX())<=128&&Math.abs(z-O.getZ())<=128&&y>=O.getY()-1&&y<=O.getY()+1.5);
        saved=new Pose(x,y,z);must(raw.equals(id+"\n"+slot+"\n"+Double.toHexString(x)+"\n"+Double.toHexString(y)+"\n"+Double.toHexString(z)+"\n"));
        ledger.bind(id,slot);readPlan();phase=Phase.READY;
    }
    void verify()throws Exception{
        noActors();gate="verify_state";must(ready()&&id!=null&&saved!=null);
        gate="identity";Object current=ledger.body(id);must(rig==null||rig==current);
        if(rig==null){rig=current;bindRig();berth=checkBerth();}
        gate="cold_or_seed_readback";checkRig(8,true);check(after,true);must(pose().near(saved,.5,.25)&&checkBerth().distanceTo(berth)<=.5);
        ground.verify();
    }
}
