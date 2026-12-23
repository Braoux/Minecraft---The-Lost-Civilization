package fr.tlc.acoustic.lab;

import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.*;
import com.google.gson.*;
import net.minecraft.commands.arguments.blocks.BlockStateParser;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BarrelBlockEntity;
import net.minecraft.world.level.block.entity.JukeboxBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;

/** Fixed stock acoustic geometry only. No sound API, signal injection, audio recording or voice. */
final class AcousticFixture {
    static final int Y=-60;
    static final String RECIPE="0a1661e632b0304bc46177a97f7a0676526efdc8af9a641e9f43a2c0c4cf29b1";
    enum Phase { NONE, PREFLIGHT_SCOPE, PREFLIGHT_ENTITIES, PREFLIGHT_BLOCKS, WRITE, SHAPE, VERIFY_SCOPE, VERIFY_ENTITIES, VERIFY_BLOCKS, STOCK, JUKEBOX, SPAWN }
    private Phase phase=Phase.NONE;
    String phase(){return phase.name();}
    private final Map<BlockPos,BlockState> before=new LinkedHashMap<>(),writes=new LinkedHashMap<>();
    private static final BlockPos JUKE=xyz(0,0,0),BARREL=xyz(1,0,2),SPAWN=xyz(4,0,0);
    static void need(boolean b){if(!b)throw new IllegalStateException("acoustic fixture refused");}
    static BlockPos xyz(int x,int y,int z){return new BlockPos(x,Y+y,z);}
    static BlockPos pos(JsonElement e){
        JsonArray a=e.getAsJsonArray();need(a.size()==3);
        int x=a.get(0).getAsInt(),y=a.get(1).getAsInt(),z=a.get(2).getAsInt();
        need(x>=-9&&x<=13&&y>=-1&&y<=4&&z>=-5&&z<=5);return xyz(x,y,z);
    }
    static BlockState state(String s)throws Exception{
        return BlockStateParser.parseForBlock(BuiltInRegistries.BLOCK.asLookup(),s,false).blockState();
    }
    static AcousticFixture load()throws Exception{
        AcousticFixture out=new AcousticFixture();byte[] raw;
        try(InputStream in=AcousticFixture.class.getResourceAsStream("/acoustic_recipe.json")){
            need(in!=null);raw=in.readNBytes(52863);
        }
        need(raw.length==52862&&HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(raw)).equals(RECIPE));
        JsonObject j=JsonParser.parseString(new String(raw,StandardCharsets.US_ASCII)).getAsJsonObject();
        for(String key:List.of("preflight","writes")){
            Map<BlockPos,BlockState> target=key.equals("preflight")?out.before:out.writes;
            for(JsonElement record:j.getAsJsonArray(key)){
                JsonArray row=record.getAsJsonArray();need(row.size()==2&&target.put(pos(row.get(0)),state(row.get(1).getAsString()))==null);
            }
        }
        need(out.before.size()==1518&&out.writes.size()==129&&out.before.keySet().containsAll(out.writes.keySet()));
        for(BlockPos p:out.writes.keySet())need(out.before.get(p).isAir());
        need(out.writes.get(JUKE).equals(state("minecraft:jukebox[has_record=false]"))&&out.writes.get(BARREL).equals(state("minecraft:barrel[facing=up,open=false]")));
        need(out.writes.get(xyz(0,0,-2)).equals(state("minecraft:note_block[instrument=harp,note=12,powered=false]")));
        need(out.writes.get(xyz(1,1,-2)).equals(state("minecraft:stone_button[face=floor,facing=north,powered=false]")));
        need(out.writes.get(xyz(-2,0,0)).equals(state("minecraft:oak_door[facing=east,half=lower,hinge=left,open=false,powered=false]")));
        need(out.writes.get(xyz(-2,1,0)).equals(state("minecraft:oak_door[facing=east,half=upper,hinge=left,open=false,powered=false]")));
        JsonObject inv=j.getAsJsonObject("inventory");need(pos(inv.get("pos")).equals(BARREL)&&inv.get("type").getAsString().equals("minecraft:barrel"));
        var slots=inv.getAsJsonArray("slots");need(slots.size()==1);var slot=slots.get(0).getAsJsonArray();
        need(slot.size()==3&&slot.get(0).getAsInt()==0&&slot.get(1).getAsString().equals("minecraft:music_disc_cat")&&slot.get(2).getAsInt()==1);
        return out;
    }
    private static AABB whole(){return new AABB(-9,Y-1,-5,14,Y+5,6);}
    private static BlockState current(ServerLevel l,BlockPos p){
        var c=l.getChunkSource().getChunkNow(p.getX()>>4,p.getZ()>>4);need(c!=null);return c.getBlockState(p);
    }
    private void scope(ServerLevel l,Phase scope,Phase entities){
        phase=scope;need(l.getServer().isSameThread()&&l.getServer().getPlayerList().getPlayers().isEmpty()&&l.players().isEmpty()&&l.getForcedChunks().isEmpty());
        phase=entities;need(l.getEntitiesOfClass(Entity.class,whole()).isEmpty());
    }
    void preflight(ServerLevel l){
        scope(l,Phase.PREFLIGHT_SCOPE,Phase.PREFLIGHT_ENTITIES);
        phase=Phase.PREFLIGHT_BLOCKS;
        for(var e:before.entrySet())need(current(l,e.getKey()).equals(e.getValue())&&l.getBlockEntity(e.getKey())==null);
        phase=Phase.NONE;
    }
    private void blocks(ServerLevel l){
        phase=Phase.VERIFY_BLOCKS;
        for(var e:before.entrySet()){
            BlockPos p=e.getKey();BlockState expected=writes.getOrDefault(p,e.getValue());
            need(current(l,p).equals(expected));var be=l.getBlockEntity(p);
            need(expected.hasBlockEntity()==(be!=null));
            if(be!=null)need(be.getType().isValid(expected));
        }
    }
    private void stock(ServerLevel l,boolean seed){
        phase=Phase.STOCK;
        need(l.getBlockEntity(BARREL) instanceof BarrelBlockEntity);
        var barrel=(BarrelBlockEntity)l.getBlockEntity(BARREL);need(barrel.getContainerSize()==27);
        var disc=new ItemStack(BuiltInRegistries.ITEM.get(ResourceLocation.parse("minecraft:music_disc_cat")),1);need(!disc.isEmpty());
        for(int i=0;i<barrel.getContainerSize();i++){
            ItemStack expected=i==0?disc:ItemStack.EMPTY;
            if(seed)need(barrel.getItem(i).isEmpty());
            if(seed&&!expected.isEmpty())barrel.setItem(i,expected.copy());
            need(ItemStack.matches(barrel.getItem(i),expected));
        }
        if(seed)barrel.setChanged();
        phase=Phase.JUKEBOX;
        need(l.getBlockEntity(JUKE) instanceof JukeboxBlockEntity);
        var jukebox=(JukeboxBlockEntity)l.getBlockEntity(JUKE);
        need(jukebox.getTheItem().isEmpty()); // not merely has_record=false block property
    }
    void install(ServerLevel l){
        preflight(l);phase=Phase.WRITE;
        for(var e:writes.entrySet())need(l.setBlock(e.getKey(),e.getValue(),Block.UPDATE_CLIENTS|Block.UPDATE_KNOWN_SHAPE));
        phase=Phase.SHAPE;
        for(var e:writes.entrySet()){
            need(Block.updateFromNeighbourShapes(e.getValue(),l,e.getKey()).equals(e.getValue()));
            l.updateNeighborsAt(e.getKey(),e.getValue().getBlock());
        }
        blocks(l);stock(l,true);phase=Phase.SPAWN;l.setDefaultSpawnPos(SPAWN,0);verify(l);
    }
    void verify(ServerLevel l){
        scope(l,Phase.VERIFY_SCOPE,Phase.VERIFY_ENTITIES);phase=Phase.SPAWN;need(l.getSharedSpawnPos().equals(SPAWN));
        blocks(l);stock(l,false);phase=Phase.NONE;
    }
}
