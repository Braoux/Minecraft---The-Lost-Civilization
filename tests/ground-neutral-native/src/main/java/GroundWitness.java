package fr.tlc.playlab;
import java.lang.invoke.MethodHandles;
import java.lang.invoke.MethodType;
import java.util.*;
import net.minecraft.commands.arguments.blocks.BlockStateParser;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.Registries;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.neoforge.capabilities.Capabilities;
/** Exact Core ABI, shared by author and independent cold readback. Read only. */
final class GroundWitness {
    static void need(boolean b){if(!b)throw new IllegalStateException("guard refused");}
    static Object call(Object o,String m)throws ReflectiveOperationException{return o.getClass().getMethod(m).invoke(o);}
    record Container(Object value,java.lang.invoke.MethodHandle loaded,java.lang.invoke.MethodHandle occupancy){
        List<?> bodies(){try{return (List<?>)loaded.invoke(value);}catch(Throwable e){throw fail(e);}}
        BitSet occupied(){try{return (BitSet)occupancy.invoke(value);}catch(Throwable e){throw fail(e);}}
    }
    private static RuntimeException fail(Throwable e){
        if(e instanceof VirtualMachineError v)throw v;if(e instanceof ThreadDeath t)throw t;
        return new IllegalStateException("exact container ABI refused",e);
    }
    static Container container(ServerLevel level){
        try{
            Class<?> base=Class.forName("dev.ryanhcode.sable.api.sublevel.SubLevelContainer");
            Class<?> server=Class.forName("dev.ryanhcode.sable.api.sublevel.ServerSubLevelContainer");
            var l=MethodHandles.publicLookup();
            var getter=l.findStatic(base,"getContainer",MethodType.methodType(server,ServerLevel.class));
            var loads=l.findVirtual(base,"getAllSubLevels",MethodType.methodType(List.class));
            var occupancy=l.findVirtual(base,"getOccupancy",MethodType.methodType(BitSet.class));
            var getLevel=l.findVirtual(server,"getLevel",MethodType.methodType(ServerLevel.class));
            Object c=getter.invoke(level);need(c!=null&&server.isInstance(c)&&getLevel.invoke(c)==level);
            return new Container(c,loads,occupancy);
        }catch(Throwable e){throw fail(e);}
    }
    static void verify(ServerLevel level,BlockPos origin)throws ReflectiveOperationException{
        var item=BuiltInRegistries.ITEM.get(ResourceLocation.parse("offroad:tire"));
        need(BuiltInRegistries.ITEM.getKey(item).toString().equals("offroad:tire"));
        for(var c:GroundPlan.CELLS){
            BlockPos p=origin.offset(c.x(),c.y(),c.z());
            var actual=level.getBlockState(p);
            BlockState expected;
            try{expected=BlockStateParser.parseForBlock(level.holderLookup(Registries.BLOCK),c.state(),false).blockState();}
            catch(com.mojang.brigadier.exceptions.CommandSyntaxException e){throw new IllegalStateException("fixture state refused");}
            need(actual.getBlock()==expected.getBlock());
            // Only Create link powered state is mutable. Its actual brake and
            // signal are separately measured. Lever remains powered=true.
            for(var key:expected.getProperties()){
                if(!c.channel().isEmpty()&&key.getName().equals("powered"))continue;
                need(Objects.equals(expected.getValue(key),actual.getValue(key)));
            }
            var be=level.getBlockEntity(p);
            if(c.role().equals("mount")){
                need(be!=null&&be.getClass().getName().equals("dev.ryanhcode.offroad.content.blocks.wheel_mount.WheelMountBlockEntity"));
                need(ItemStack.matches(new ItemStack(item),(ItemStack)call(be,"getHeldItem")));
                need(level.getSignal(p.above(),Direction.UP)==15);
                need(level.getSignal(p.north(),Direction.NORTH)==0&&level.getSignal(p.south(),Direction.SOUTH)==0);
            }else if(c.role().equals("engine")){
                var fuel=level.getCapability(Capabilities.ItemHandler.BLOCK,p,null);
                need(fuel!=null&&fuel.getSlots()>0);
                for(int i=0;i<fuel.getSlots();i++)need(fuel.getStackInSlot(i).isEmpty());
            }else if(!c.channel().isEmpty()){
                need(be!=null&&be.getClass().getName().equals("com.simibubi.create.content.redstone.link.RedstoneLinkBlockEntity"));
                var field=be.getClass().getDeclaredField("link");need(field.trySetAccessible());
                Object link=field.get(be);need(link!=null&&link.getClass().getName().equals("com.simibubi.create.content.redstone.link.LinkBehaviour"));
                Object key=call(link,"getNetworkKey");
                ItemStack first=(ItemStack)call(call(key,"getFirst"),"getStack");
                ItemStack second=(ItemStack)call(call(key,"getSecond"),"getStack");
                need(ItemStack.isSameItemSameComponents(first,new ItemStack(Items.STICK)));
                need(ItemStack.isSameItemSameComponents(second,new ItemStack(switch(c.channel()){
                    case "brake"->Items.RED_DYE;case "yaw-positive"->Items.LIME_DYE;case "yaw-negative"->Items.ORANGE_DYE;
                    default->throw new IllegalStateException("channel refused");})));
                if(c.role().equals("receiver"))need(((Number)call(be,"getReceivedSignal")).intValue()==(c.channel().equals("brake")?15:0));
            }
        }
        need(GroundPlan.CELLS.length==53);
    }
}
