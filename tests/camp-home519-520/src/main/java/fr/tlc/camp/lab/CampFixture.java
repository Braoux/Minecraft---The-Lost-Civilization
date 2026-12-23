package fr.tlc.camp.lab;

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
import net.minecraft.world.Container;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.TamableAnimal;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;

/** Exact author recipe, never accepting arbitrary plans. Stock block/entity APIs. */
final class CampFixture {
    static final int Y=-60;
    static final String RECIPE="b1291f8ece91b30efb1363c33e3dac0b4c0fe7df39922bb9baf4af31bf72e717";
    enum Phase { NONE, PRECHECK_ENTITY, PRECHECK_BLOCK, WRITE, SHAPE, BLOCKS, STOCK, SPAWN, ANIMAL, VERIFY_BLOCKS, VERIFY_STOCK, VERIFY_ANIMALS, ANIMAL_COUNT, ANIMAL_COUNT_LOW, ANIMAL_ID_NOT_LOADED, ANIMAL_ID_NOT_ALIVE, ANIMAL_OUTSIDE_REGION, ANIMAL_QUERY_MISMATCH, ANIMAL_COUNT_HIGH, ANIMAL_PEN_COUNT, ANIMAL_PEN_EMPTY, ANIMAL_PEN_MULTIPLE, ANIMAL_KIND, ANIMAL_ALIVE, ANIMAL_TYPE, ANIMAL_TAME, ANIMAL_OWNER, ANIMAL_PERSISTENCE, ANIMAL_AGE, ANIMAL_POSITION, ANIMAL_UUID }
    private Phase phase=Phase.NONE;
    Phase phase(){return phase;}
    private final Map<BlockPos,BlockState> before=new LinkedHashMap<>(), writes=new LinkedHashMap<>();
    private final Map<BlockPos,Map<Integer,ItemStack>> stock=new LinkedHashMap<>();
    private final Map<BlockPos,Integer> stockSize=new LinkedHashMap<>();
    private final Map<BlockPos,EntityType<? extends TamableAnimal>> animals=new LinkedHashMap<>();
    static void need(boolean b){if(!b)throw new IllegalStateException("camp fixture refused");}
    static BlockPos xyz(int x,int y,int z){return new BlockPos(x,Y+y,z);}
    static BlockPos pos(JsonElement e){
        JsonArray a=e.getAsJsonArray();need(a.size()==3);
        int x=a.get(0).getAsInt(),y=a.get(1).getAsInt(),z=a.get(2).getAsInt();
        need(x>=-2&&x<=25&&y>=-1&&y<=5&&z>=-2&&z<=13);return xyz(x,y,z);
    }
    static BlockState state(String s) throws Exception{
        return BlockStateParser.parseForBlock(BuiltInRegistries.BLOCK.asLookup(),s,false).blockState();
    }
    static CampFixture load() throws Exception{
        CampFixture out=new CampFixture();
        byte[] raw;
        try(InputStream in=CampFixture.class.getResourceAsStream("/camp_recipe.json")){
            need(in!=null);raw=in.readNBytes(108294);
        }
        need(raw.length==108293&&HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(raw)).equals(RECIPE));
        JsonObject j=JsonParser.parseString(new String(raw,StandardCharsets.UTF_8)).getAsJsonObject();
        for(String key:List.of("preflight","writes")){
            Map<BlockPos,BlockState> target=key.equals("preflight")?out.before:out.writes;
            for(JsonElement record:j.getAsJsonArray(key)){
                JsonArray row=record.getAsJsonArray();
                need(row.size()==2&&target.put(pos(row.get(0)),state(row.get(1).getAsString()))==null);
            }
        }
        need(out.before.size()==3136&&out.writes.size()==307&&out.before.keySet().containsAll(out.writes.keySet()));
        for(JsonElement record:j.getAsJsonArray("inventories")){
            JsonObject row=record.getAsJsonObject();BlockPos p=pos(row.get("pos"));
            int size=row.get("type").getAsString().equals("minecraft:furnace")?3:27;
            Map<Integer,ItemStack> items=new LinkedHashMap<>();
            for(JsonElement item:row.getAsJsonArray("slots")){
                JsonArray slot=item.getAsJsonArray();int n=slot.get(0).getAsInt(),count=slot.get(2).getAsInt();
                var type=BuiltInRegistries.ITEM.get(ResourceLocation.parse(slot.get(1).getAsString()));
                ItemStack stack=new ItemStack(type,count);
                need(n>=0&&n<size&&count>0&&count<=stack.getMaxStackSize()&&!stack.isEmpty()&&items.put(n,stack)==null);
            }
            need(out.stock.put(p,items)==null&&out.stockSize.put(p,size)==null&&out.writes.containsKey(p));
        }
        need(out.stock.size()==4);
        for(JsonElement record:j.getAsJsonArray("native_animals")){
            JsonObject row=record.getAsJsonObject();BlockPos p=pos(row.get("spawn_block"));String type=row.get("type").getAsString();
            need((type.equals("minecraft:wolf")||type.equals("minecraft:cat"))&&!row.get("tamed").getAsBoolean()&&row.get("owner").isJsonNull());
            need(out.animals.put(p,type.equals("minecraft:wolf")?EntityType.WOLF:EntityType.CAT)==null);
        }
        need(out.animals.size()==2);
        return out;
    }
    private static AABB whole(){return new AABB(-2,Y-1,-2,26,Y+6,14);}
    private static AABB pen(BlockPos p){return new AABB(11,Y,p.getZ()-1,16,Y+3,p.getZ()+3);}
    private static List<Entity> entities(ServerLevel l,AABB box){return l.getEntitiesOfClass(Entity.class,box);}
    private static BlockState current(ServerLevel l,BlockPos p){
        var c=l.getChunkSource().getChunkNow(p.getX()>>4,p.getZ()>>4);need(c!=null);return c.getBlockState(p);
    }
    void preflight(ServerLevel l){
        need(l.getServer().isSameThread()&&l.getServer().getPlayerList().getPlayers().isEmpty()&&l.players().isEmpty()&&l.getForcedChunks().isEmpty());
        phase=Phase.PRECHECK_ENTITY;need(entities(l,whole()).isEmpty());
        phase=Phase.PRECHECK_BLOCK;
        for(var e:before.entrySet()){
            BlockPos p=e.getKey();need(current(l,p).equals(e.getValue())&&l.getBlockEntity(p)==null);
        }
    }
    private void blocks(ServerLevel l){
        for(var e:before.entrySet()){
            BlockPos p=e.getKey();need(current(l,p).equals(writes.getOrDefault(p,e.getValue())));
            if(!writes.containsKey(p))need(l.getBlockEntity(p)==null);
            else {
                var be=l.getBlockEntity(p);BlockState state=writes.get(p);
                need(state.hasBlockEntity()==(be!=null));
                if(be!=null)need(be.getType().isValid(state));
            }
        }
    }
    private void items(ServerLevel l,boolean seed){
        for(var e:stock.entrySet()){
            BlockPos p=e.getKey();need(l.getBlockEntity(p) instanceof Container);
            Container box=(Container)l.getBlockEntity(p);need(box.getContainerSize()==stockSize.get(p));
            need(stockSize.get(p)==3?box instanceof net.minecraft.world.level.block.entity.FurnaceBlockEntity:
                box instanceof net.minecraft.world.level.block.entity.BarrelBlockEntity);
            for(int i=0;i<box.getContainerSize();i++){
                ItemStack expected=e.getValue().getOrDefault(i,ItemStack.EMPTY);
                if(seed){need(box.getItem(i).isEmpty());if(!expected.isEmpty())box.setItem(i,expected.copy());}
                need(ItemStack.matches(box.getItem(i),expected));
            }
            if(seed)box.setChanged();
        }
    }
    private UUID validateAnimal(TamableAnimal a,EntityType<?> type,AABB pen){
        phase=Phase.ANIMAL_ALIVE;need(a.isAlive());
        phase=Phase.ANIMAL_TYPE;need(a.getType()==type);
        phase=Phase.ANIMAL_TAME;need(!a.isTame());
        phase=Phase.ANIMAL_OWNER;need(a.getOwnerUUID()==null);
        phase=Phase.ANIMAL_PERSISTENCE;need(a.isPersistenceRequired());
        phase=Phase.ANIMAL_AGE;need(!a.isBaby());
        phase=Phase.ANIMAL_POSITION;need(pen.contains(a.position()));
        return a.getUUID();
    }
    List<UUID> install(ServerLevel l){
        preflight(l);
        // Place exact two-part beds/walls as a whole; after all cells exist, prove
        // neighbor shape compatibility and notify the vanilla neighborhood.
        phase=Phase.WRITE;for(var e:writes.entrySet())need(l.setBlock(e.getKey(),e.getValue(),Block.UPDATE_CLIENTS|Block.UPDATE_KNOWN_SHAPE));
        phase=Phase.SHAPE;for(var e:writes.entrySet()){
            need(Block.updateFromNeighbourShapes(e.getValue(),l,e.getKey()).equals(e.getValue()));
            l.updateNeighborsAt(e.getKey(),e.getValue().getBlock());
        }
        phase=Phase.BLOCKS;blocks(l);phase=Phase.STOCK;items(l,true);List<UUID> ids=new ArrayList<>();
        phase=Phase.ANIMAL;
        for(var e:animals.entrySet()){
            BlockPos p=e.getKey();TamableAnimal a=e.getValue().create(l);need(a!=null);
            a.moveTo(p.getX()+0.5,p.getY(),p.getZ()+0.5,0,0);
            a.setPersistenceRequired();need(l.noCollision(a)&&l.addFreshEntity(a));
            ids.add(validateAnimal(a,e.getValue(),pen(p)));
        }
        phase=Phase.SPAWN;l.setDefaultSpawnPos(xyz(4,1,4),0);
        need(l.getSharedSpawnPos().equals(xyz(4,1,4)));
        verify(l,ids);return List.copyOf(ids);
    }
    void verifyStatic(ServerLevel l,List<UUID> ids){
        need(l.getServer().isSameThread()&&l.getServer().getPlayerList().getPlayers().isEmpty()&&l.players().isEmpty()&&l.getForcedChunks().isEmpty());
        phase=Phase.VERIFY_BLOCKS;need(ids.size()==2&&!ids.get(0).equals(ids.get(1))&&l.getSharedSpawnPos().equals(xyz(4,1,4)));blocks(l);phase=Phase.VERIFY_STOCK;items(l,false);
    }
    void verify(ServerLevel l,List<UUID> ids){
        verifyStatic(l,ids);
        phase=Phase.ANIMAL_COUNT;List<Entity> present=entities(l,whole());
        phase=Phase.ANIMAL_COUNT_LOW;
        if(present.size()<2){
            // Diagnose only; never promote an animal found outside the exact
            // region, or restore/teleport an animal to force a passing test.
            for(UUID id:ids){
                Entity actual=l.getEntity(id);
                phase=Phase.ANIMAL_ID_NOT_LOADED;need(actual!=null);
                phase=Phase.ANIMAL_ID_NOT_ALIVE;need(actual.isAlive());
                phase=Phase.ANIMAL_OUTSIDE_REGION;need(whole().intersects(actual.getBoundingBox()));
                phase=Phase.ANIMAL_QUERY_MISMATCH;need(present.contains(actual));
            }
            phase=Phase.ANIMAL_COUNT_LOW;need(false);
        }
        phase=Phase.ANIMAL_COUNT_HIGH;need(present.size()<=2);
        int index=0;
        for(var e:animals.entrySet()){
            phase=Phase.ANIMAL_PEN_COUNT;AABB pen=pen(e.getKey());List<Entity> inside=entities(l,pen);
            phase=Phase.ANIMAL_PEN_EMPTY;need(!inside.isEmpty());
            phase=Phase.ANIMAL_PEN_MULTIPLE;need(inside.size()==1);
            phase=Phase.ANIMAL_KIND;need(inside.get(0) instanceof TamableAnimal);
            UUID observed=validateAnimal((TamableAnimal)inside.get(0),e.getValue(),pen);
            phase=Phase.ANIMAL_UUID;need(observed.equals(ids.get(index++)));
        }
    }
}
