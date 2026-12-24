package fr.tlc.unified;

import java.nio.file.*;
import java.util.*;
import java.nio.charset.StandardCharsets;
import net.minecraft.commands.arguments.blocks.BlockStateParser;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.Registries;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.ChestBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;

/** Native #289 stock, relocated into the shared ground reserve. Never drives
 * or teleports a body; the shared host owns all lifecycle and chunk tickets. */
final class GroundStockStation {
    private static final int X=768,FLOOR=-59;
    private static final BlockPos ANCHOR=new BlockPos(X-1,FLOOR+1,34),CHEST=new BlockPos(X+20,FLOOR+1,34);
    private static final String SABLE="dev.ryanhcode.sable.",OFFROAD="dev.ryanhcode.offroad.",LINK="com.simibubi.create.content.redstone.link.";
    private final ServerLevel level;
    private final SableLedger ledger;
    private final Path receipt;
    private Object body;
    private BlockPos mapped;
    private UUID id;
    private int phase,ticks,slot;
    private String step="scope";
    GroundStockStation(ServerLevel level,Path root,SableLedger ledger){this.level=level;this.ledger=ledger;receipt=root.resolve(".ground-stock");}
    static void need(boolean yes){if(!yes)throw new IllegalStateException("ground stock guard");}
    private static Object call(Object o,String m)throws ReflectiveOperationException{return GroundWitness.call(o,m);}
    String gate(){return step;}
    boolean ready(){return phase==4;}
    private void guard(){need(level.getServer().isSameThread()&&level.players().isEmpty()&&level.getServer().getPlayerList().getPlayers().isEmpty());}
    void begin()throws Exception{
        guard();need(phase==0&&!Files.exists(receipt,LinkOption.NOFOLLOW_LINKS));
            step="pristine_volume";ledger.initialize();
            // Fixed disposable geometry. Refuse all existing non-air cells and any entity.
            need(level.getEntitiesOfClass(net.minecraft.world.entity.Entity.class,new AABB(X-22,FLOOR,-52,X+23,FLOOR+10,53)).isEmpty());
            for(int x=-22;x<=22;x++)for(int z=-52;z<=52;z++)for(int y=FLOOR;y<=FLOOR+9;y++)
                need(level.hasChunkAt(new BlockPos(X+x,y,z))&&level.getBlockState(new BlockPos(X+x,y,z)).isAir()&&level.getBlockEntity(new BlockPos(X+x,y,z))==null);
            step="registry_states";Map<GroundPlan.Cell,BlockState> decoded=new LinkedHashMap<>();
            for(var c:GroundPlan.CELLS){
                BlockState state=BlockStateParser.parseForBlock(level.holderLookup(Registries.BLOCK),c.state(),false).blockState();
                need(!state.isAir());decoded.put(c,state);
            }
            need(decoded.size()==53);
            step="floor";for(int x=-22;x<=22;x++)for(int z=-52;z<=52;z++)need(level.setBlock(new BlockPos(X+x,FLOOR,z),Blocks.STONE.defaultBlockState(),3));
            for(int x=-22;x<=22;x++)for(int z=-52;z<=52;z++)
                if(Math.abs(x)==22||Math.abs(z)==52)
                    need(level.setBlock(new BlockPos(X+x,FLOOR+1,z),Blocks.OAK_FENCE.defaultBlockState(),3));
            step="fixed_cells";
            // Supports before attached links; comparator and screw-on receivers last.
            for(var c:GroundPlan.CELLS)if(c.role().equals("frame")||c.role().equals("mount")||c.role().equals("engine")||c.role().equals("engine_input")||c.role().equals("rear_axle"))
                need(level.setBlock(at(ANCHOR,c),decoded.get(c),3));
            for(var c:GroundPlan.CELLS)if(!(c.role().equals("frame")||c.role().equals("mount")||c.role().equals("engine")||c.role().equals("engine_input")||c.role().equals("rear_axle")))
                need(level.setBlock(at(ANCHOR,c),decoded.get(c),3));
            // Fresh direct-set Create receiver may never create deferred link
            // behaviour by ticking: its transmitter flag already equals false.
            // Use the native BlockEntity save/load lifecycle before first tick,
            // changing only the exact persisted mode to match the actual block.
            step="fresh_link_lifecycle";
            for(var c:GroundPlan.CELLS)if(!c.channel().isEmpty())initializeFreshLink(at(ANCHOR,c),c);
            step="signs";sign(new BlockPos(X+20,FLOOR+1,36),"VEHICULE","Monte au poste","Frein avant depart","Relache puis dirige");
            sign(new BlockPos(X+20,FLOOR+1,49),"RETOUR A PIED","Freine puis sors","Retour a pied","Reset hors ligne");
        phase=1;ticks=0;
    }
    void tickSeed()throws Exception{
        guard();need(phase>=1&&phase<=3);++ticks;
        if(phase==1&&ticks==40){step="stock_tires_and_frequencies";tune(ANCHOR);phase=2;ticks=0;}
        else if(phase==2&&ticks==40){step="source_components";checkComponents(ANCHOR);brakes(ANCHOR);step="native_assembly";assemble();phase=3;ticks=0;}
        else if(phase==3&&ticks==40){
            step="native_verify";id=(UUID)call(body,"getUniqueId");need(id!=null&&ledger.body(id)==body);
            checkComponents(mapped);brakes(mapped);checkBounds(body);
            step="fuel_chest";need(level.getBlockState(CHEST).isAir()&&level.getBlockState(CHEST.below()).is(Blocks.STONE));
            need(level.setBlock(CHEST,Blocks.CHEST.defaultBlockState(),3));
            need(level.getBlockEntity(CHEST) instanceof ChestBlockEntity);
            var chest=(ChestBlockEntity)level.getBlockEntity(CHEST);need(chest.isEmpty());
            chest.setItem(0,new ItemStack(Items.COAL,8));chest.setChanged();
            step="receipt";Files.writeString(receipt,id+"\n"+slot+"\n",StandardCharsets.US_ASCII,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS);
            phase=4;verify();
        }
    }
    void cold()throws Exception{
        guard();need(phase==0&&Files.isRegularFile(receipt,LinkOption.NOFOLLOW_LINKS)&&receipt.toRealPath().equals(receipt)&&Files.size(receipt)<=64);
        String raw=Files.readString(receipt,StandardCharsets.US_ASCII);String[] p=raw.split("\n",-1);
        need(p.length==3&&p[2].isEmpty());id=UUID.fromString(p[0]);slot=Integer.parseInt(p[1]);need(slot>=0&&raw.equals(id+"\n"+slot+"\n"));
        ledger.bind(id,slot);phase=4;
    }
    private void checkBounds(Object b)throws ReflectiveOperationException{
        Object box=call(b,"boundingBox");
        double[] a=new double[6];String[] names={"minX","minY","minZ","maxX","maxY","maxZ"};
        for(int i=0;i<6;i++){a[i]=((Number)call(box,names[i])).doubleValue();need(Double.isFinite(a[i]));}
        need(a[0]>=X-16&&a[3]<=X+16&&a[1]>=-60&&a[4]<=-49&&a[2]>=-46&&a[5]<=46);
        for(int i=0;i<3;i++)need(a[i]<a[i+3]&&a[i+3]-a[i]<=12);
    }
    void verify()throws ReflectiveOperationException{
        guard();need(ready()&&id!=null);step="ledger_verify";
        Object current=ledger.body(id);need(body==null||body==current);body=current;
        mapped=(BlockPos)call(call(body,"getPlot"),"getCenterBlock");need(!mapped.equals(ANCHOR));
        step="components";checkComponents(mapped);brakes(mapped);checkBounds(body);
        for(var c:GroundPlan.CELLS)need(level.getBlockState(at(ANCHOR,c)).isAir());
        step="stock_verify";need(level.getBlockEntity(CHEST) instanceof ChestBlockEntity);
        var chest=(ChestBlockEntity)level.getBlockEntity(CHEST);
        need(ItemStack.matches(chest.getItem(0),new ItemStack(Items.COAL,8)));
        for(int i=1;i<chest.getContainerSize();i++)need(chest.getItem(i).isEmpty());
    }
    private void sign(BlockPos p,String... rows){
        need(level.setBlock(p,Blocks.OAK_SIGN.defaultBlockState(),3));
        var b=level.getBlockEntity(p);
        need(b instanceof net.minecraft.world.level.block.entity.SignBlockEntity);
        var sign=(net.minecraft.world.level.block.entity.SignBlockEntity)b;
        var text=new net.minecraft.world.level.block.entity.SignText();
        for(int i=0;i<rows.length;i++)text=text.setMessage(i,net.minecraft.network.chat.Component.literal(rows[i]));
        sign.setText(text,true);sign.setChanged();
    }
    private static BlockPos at(BlockPos o,GroundPlan.Cell c){return o.offset(c.x(),c.y(),c.z());}
    private void checkComponents(BlockPos o)throws ReflectiveOperationException{GroundWitness.verify(level,o);}
    private Object liveLink(BlockEntity be)throws ReflectiveOperationException{
        need(be!=null&&be.getClass().getName().equals(LINK+"RedstoneLinkBlockEntity"));
        var field=be.getClass().getDeclaredField("link");need(field.trySetAccessible());
        return field.get(be);
    }
    private void initializeFreshLink(BlockPos p,GroundPlan.Cell c)throws ReflectiveOperationException{
        BlockEntity be=level.getBlockEntity(p);
        boolean transmitter=c.role().equals("transmitter");
        Object link=liveLink(be);
        if(link==null){
            var tag=be.saveWithoutMetadata(level.registryAccess());
            // Exact Create 6.0.10 RedstoneLinkBlockEntity.read consumes
            // Transmitter before SmartBlockEntity.read creates deferred link.
            // No signal, receive, strength, frequency or position injection.
            tag.putBoolean("Transmitter",transmitter);
            be.loadWithComponents(tag,level.registryAccess());
            link=liveLink(be);
        }
        need(link!=null&&link.getClass().getName().equals(LINK+"LinkBehaviour")
             &&Boolean.valueOf(!transmitter).equals(call(link,"isListening")));
        be.setChanged();
    }
    private void tune(BlockPos o)throws ReflectiveOperationException{
        var item=BuiltInRegistries.ITEM.get(ResourceLocation.parse("offroad:tire"));
        need(BuiltInRegistries.ITEM.getKey(item).toString().equals("offroad:tire"));
        for(var c:GroundPlan.CELLS){
            BlockEntity be=level.getBlockEntity(at(o,c));
            if(c.role().equals("mount")){
                step="stock_tire_insert";
                need(be!=null&&be.getClass().getName().equals(OFFROAD+"content.blocks.wheel_mount.WheelMountBlockEntity"));
                var inv=call(be,"getInventory");var slot=inv.getClass().getField("slot").get(inv);
                var tire=new ItemStack(item);
                slot.getClass().getMethod("setStack",ItemStack.class).invoke(slot,tire.copy());
                call(be,"onStackChanged");be.setChanged();need(ItemStack.matches(tire,(ItemStack)call(be,"getHeldItem")));
            }else if(!c.channel().isEmpty()){
                step="link_lookup";Object link=liveLink(be);
                need(link!=null&&link.getClass().getName().equals(LINK+"LinkBehaviour")
                    &&Boolean.valueOf(c.role().equals("receiver")).equals(call(link,"isListening")));
                step="link_frequency_first";var set=link.getClass().getMethod("setFrequency",boolean.class,ItemStack.class);
                set.invoke(link,true,new ItemStack(Items.STICK));
                step="link_frequency_second";set.invoke(link,false,new ItemStack(switch(c.channel()){case "brake"->Items.RED_DYE;case "yaw-positive"->Items.LIME_DYE;case "yaw-negative"->Items.ORANGE_DYE;default->throw new IllegalStateException();}));
                be.setChanged();
            }
        }
    }
    private void brakes(BlockPos o){
        for(var c:GroundPlan.CELLS)if(c.role().equals("mount")){
            BlockPos p=at(o,c);need(level.getSignal(p.above(),Direction.UP)==15);
            need(level.getSignal(p.north(),Direction.NORTH)==0&&level.getSignal(p.south(),Direction.SOUTH)==0);
        }
    }
    private void assemble()throws ReflectiveOperationException{
        List<BlockPos> blocks=new ArrayList<>();
        for(var c:GroundPlan.CELLS){BlockPos p=at(ANCHOR,c);need(!level.getBlockState(p).isAir());blocks.add(p);}
        var bounds=Class.forName(SABLE+"companion.math.BoundingBox3ic");
        var area=Class.forName(SABLE+"companion.math.BoundingBox3i").getConstructor(int.class,int.class,int.class,int.class,int.class,int.class)
            .newInstance(ANCHOR.getX()-1,ANCHOR.getY(),ANCHOR.getZ()-3,ANCHOR.getX()+3,ANCHOR.getY()+3,ANCHOR.getZ()+3);
        ledger.verify();body=Class.forName(SABLE+"api.SubLevelAssemblyHelper").getMethod("assembleBlocks",ServerLevel.class,BlockPos.class,Iterable.class,bounds).invoke(null,level,ANCHOR,blocks,area);
        need(body!=null&&call(body,"getLevel")==level);slot=ledger.register(body);
        mapped=(BlockPos)call(call(body,"getPlot"),"getCenterBlock");need(!mapped.equals(ANCHOR));
        for(BlockPos b:blocks)need(level.getBlockState(b).isAir());
    }
}
