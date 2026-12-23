package fr.tlc.playlab;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.vehicle.Minecart;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BarrelBlockEntity;
import net.minecraft.world.level.block.entity.SignBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.Property;
import net.minecraft.world.level.levelgen.FlatLevelSource;
import net.minecraft.world.phys.AABB;
import net.neoforged.neoforge.common.util.FakePlayer;

/**
 * Inert source candidate for a dedicated fictional geography lab seed.
 * No event registration, no runtime activation, no player-world migration.
 * The reviewed outer lab host must pin and enforce world/port/roster/session.
 */
public final class GeographyFixture {
    private static final boolean ACTIVATION_REVIEWED=false;
    // Global to this single fictional lab host only. A partial mutation
    // permanently refuses further fixture work during this process.
    // The future host must persist/quarantine the generation on failure.
    private static boolean quarantined=false;
    private static final String WORLD="tlc-geography-lab";
    private static final BlockPos ANCHOR=new BlockPos(0,-60,0);
    private static final int FLAGS=Block.UPDATE_CLIENTS|Block.UPDATE_KNOWN_SHAPE;
    private static BlockPos at(int x,int y,int z){return ANCHOR.offset(x,y,z);}
    private static void need(boolean b){if(!b)throw new IllegalStateException("geography fixture refused");}
    private static <T extends Comparable<T>> BlockState property(BlockState s,Property<T> p,String v){
        return s.setValue(p,p.getValue(v).orElseThrow());
    }
    private static BlockState state(String text){
        int i=text.indexOf('[');ResourceLocation id=ResourceLocation.parse(i<0?text:text.substring(0,i));
        Block b=BuiltInRegistries.BLOCK.get(id);need(BuiltInRegistries.BLOCK.getKey(b).equals(id));
        BlockState s=b.defaultBlockState();
        if(i>=0)for(String spec:text.substring(i+1,text.length()-1).split(",")){
            String[] pair=spec.split("=");Property<?> p=b.getStateDefinition().getProperty(pair[0]);need(p!=null);s=property(s,p,pair[1]);
        }
        return s;
    }
    private static DedicatedServer scope(ServerLevel l){
        need(ACTIVATION_REVIEWED&&!quarantined&&l.dimension().equals(Level.OVERWORLD)&&l.getServer() instanceof DedicatedServer&&l.getServer().isSameThread());
        DedicatedServer s=(DedicatedServer)l.getServer();
        var p=s.getProperties();need(WORLD.equals(p.levelName)&&s.usesAuthentication()&&s.getPlayerList().isUsingWhitelist()
           &&p.enforceWhitelist&&!p.enableRcon&&!p.enableQuery&&!p.enableStatus&&s.getPlayerList().getOps().getUserList().length==0
           &&l.getChunkSource().getGenerator() instanceof FlatLevelSource);
        return s;
    }
    private static boolean exact(ServerLevel l,BlockPos p,Block b){return l.hasChunkAt(p)&&l.getBlockState(p).is(b);}
    private static boolean exactState(ServerLevel l,BlockPos p,String expected){
        return l.hasChunkAt(p)&&l.getBlockState(p).equals(state(expected));
    }
    private static boolean plain(ServerLevel l,BlockPos p,Block block){
        return exact(l,p,block)&&l.getBlockEntity(p)==null;
    }
    private static boolean targetClear(ServerLevel l,BlockPos target){
        if(!plain(l,target,Blocks.AIR))return false;
        AABB box=new AABB(target.getX(),target.getY(),target.getZ(),
                         target.getX()+1,target.getY()+1,target.getZ()+1);
        return l.getEntities((Entity)null,box,e->true).isEmpty();
    }
    private static boolean stock(BarrelBlockEntity barrel,boolean funded){
        if(funded?!ItemStack.matches(barrel.getItem(0),new ItemStack(Items.STONE,1)):!barrel.getItem(0).isEmpty())return false;
        for(int i=1;i<barrel.getContainerSize();i++)if(!barrel.getItem(i).isEmpty())return false;
        return true;
    }
    private static BarrelBlockEntity reserve(ServerLevel l,int x){
        BlockPos p=at(x,GeographyPlan.height(x)+1,7);
        need(exactState(l,p,"minecraft:barrel[facing=up,open=false]")&&l.getBlockEntity(p) instanceof BarrelBlockEntity);
        return (BarrelBlockEntity)l.getBlockEntity(p);
    }
    private static void board(ServerLevel l,BlockPos p,String... lines){
        need(lines.length==4&&l.getBlockState(p).isAir());
        need(l.setBlock(p,state("minecraft:oak_sign[rotation=0,waterlogged=false]"),FLAGS));
        need(l.getBlockEntity(p) instanceof SignBlockEntity);
        SignBlockEntity b=(SignBlockEntity)l.getBlockEntity(p);var t=b.getFrontText();
        for(int i=0;i<4;i++)t=t.setMessage(i,Component.literal(lines[i]));
        b.setText(t,true);b.setChanged();
        for(int i=0;i<4;i++)need(b.getFrontText().getMessage(i,false).getString().equals(lines[i]));
    }
    /** One-shot seed only: no players, isolated loopback port zero, loaded and pristine lab envelope. */
    public static UUID prepare(ServerLevel l){
        DedicatedServer s=scope(l);var p=s.getProperties();
        need(s.getPlayerList().getPlayerCount()==0&&p.serverPort==0&&"127.0.0.1".equals(p.serverIp)
            &&s.getPlayerList().getWhiteListNames().length==0&&l.getForcedChunks().isEmpty());
        BlockPos lo=at(-11,0,-3),hi=at(12,6,10);AABB box=new AABB(lo.getX(),lo.getY(),lo.getZ(),hi.getX(),hi.getY(),hi.getZ());need(l.getEntities((Entity)null,box,e->true).isEmpty());
        for(int x=-11;x<=11;x++)for(int z=-3;z<=9;z++)for(int y=0;y<=5;y++){
            BlockPos b=at(x,y,z);need(l.hasChunkAt(b)&&l.getBlockState(b).isAir()&&l.getBlockEntity(b)==null);
        }
        var cells=GeographyPlan.layout();
        quarantined=true; // no retry on failed partial seed authoring
        for(var c:cells){BlockPos b=at(c.x(),c.y(),c.z());need(l.setBlock(b,state(c.state()),FLAGS));}
        for(var c:cells){BlockPos b=at(c.x(),c.y(),c.z());l.updateNeighborsAt(b,l.getBlockState(b).getBlock());}
        for(var c:cells){BlockPos b=at(c.x(),c.y(),c.z());need(l.getBlockState(b).equals(state(c.state())));}
        for(int x:new int[]{-8,-4}){
            BarrelBlockEntity b=reserve(l,x);for(int i=0;i<b.getContainerSize();i++)need(b.getItem(i).isEmpty());
            b.setItem(0,new ItemStack(Items.STONE,1));b.setChanged();need(stock(b,true));
        }
        board(l,at(-8,1,1),"DEPART OUEST","Levier: wagon","Route: +2 niveaux","Retour a pied");
        board(l,at(8,3,1),"ARRIVEE EST","Coupe le levier","Retour wagon","Route: -2 niveaux");
        board(l,at(-8,1,5),"CHANTIER A","Reserve: 1 bloc","Bouton: essai","Cible libre");
        board(l,at(-4,1,5),"CHANTIER B","Reserve: 1 bloc","Bouton: refus","Bati a conserver");
        BlockPos rail=at(-8,1,4);Minecart cart=new Minecart(EntityType.MINECART,l);
        cart.setPos(rail.getX()+.5,rail.getY()+.0625,rail.getZ()+.5);
        need(l.addFreshEntity(cart));need(l.getEntity(cart.getUUID())==cart);
        l.setDefaultSpawnPos(at(-8,1,0),0);
        need(l.getSharedSpawnPos().equals(at(-8,1,0)));
        quarantined=false;
        return cart.getUUID();
    }
    public enum Result { BUILT, CONFLICT, REFUSED }
    /**
     * Candidate for reviewed host RightClickBlock integration only. Actual
     * authenticated online player, existing button, no generic coordinates.
     * Synchronous #142 style compare/debit; no durable transaction claim.
     */
    public static Result interact(ServerPlayer player,BlockPos clicked,InteractionHand hand){
        ServerLevel l=player.serverLevel();DedicatedServer s=scope(l);
        if(player instanceof FakePlayer||player.getServer()!=s||player.connection==null||hand!=InteractionHand.MAIN_HAND||!player.isAlive()||player.isSpectator()
          ||player.gameMode.getGameModeForPlayer()!=GameType.ADVENTURE||s.getPlayerList().getPlayer(player.getUUID())!=player
          ||!s.getPlayerList().isWhiteListed(player.getGameProfile())||!player.getMainHandItem().isEmpty()
          ||!Double.isFinite(player.getX())||!Double.isFinite(player.getY())||!Double.isFinite(player.getZ())
          ||player.distanceToSqr(clicked.getX()+.5,clicked.getY()+.5,clicked.getZ()+.5)>16)return Result.REFUSED;
        int x=clicked.equals(at(-8,2,6))?-8:clicked.equals(at(-4,2,6))?-4:999;
        if(x==999||!exactState(l,clicked,"minecraft:stone_button[face=floor,facing=north,powered=false]")
            ||l.getBlockEntity(clicked)!=null||!plain(l,clicked.below(),Blocks.STONE_BRICKS))return Result.REFUSED;
        BlockPos target=at(x,1,8),support=at(x,0,8),witness=at(x+1,1,8);
        if(!plain(l,support,Blocks.STONE)||!plain(l,witness,Blocks.AIR))return Result.REFUSED;
        BarrelBlockEntity barrel=reserve(l,x);
        if(!stock(barrel,true))return Result.REFUSED;
        if(!plain(l,target,Blocks.AIR)){
            if(x==-4&&plain(l,target,Blocks.OAK_PLANKS)&&stock(barrel,true))return Result.CONFLICT;
            return Result.REFUSED;
        }
        if(x!=-8||!targetClear(l,target))return Result.REFUSED;
        // Set before the first write. Any thrown exception or rejected
        // postcondition leaves the entire generation quarantined in-process.
        // Never debit again, repair or roll back an ambiguous mutation.
        quarantined=true;
        need(l.setBlock(target,Blocks.STONE.defaultBlockState(),FLAGS));
        need(plain(l,target,Blocks.STONE)&&plain(l,support,Blocks.STONE)&&plain(l,witness,Blocks.AIR)
            &&reserve(l,x)==barrel&&stock(barrel,true));
        barrel.setItem(0,ItemStack.EMPTY);barrel.setChanged();
        need(reserve(l,x)==barrel&&stock(barrel,false)&&plain(l,target,Blocks.STONE)
            &&plain(l,support,Blocks.STONE)&&plain(l,witness,Blocks.AIR));
        quarantined=false;
        return Result.BUILT;
    }
}
