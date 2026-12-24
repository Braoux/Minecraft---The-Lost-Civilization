package fr.tlc.unified;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.util.FakePlayer;
import net.minecraft.network.chat.Component;

/** Native geometry contract. This is NOT a registered player event handler.
 * Only the common owner should invoke transfer, after fixture and pad readback.
 * No acquisition of chunks, permissions, global settings or fixture state here. */
public final class TransitSafety {
    private TransitSafety(){}
    public enum Point {
        HUB(new BlockPos(0,71,0),Blocks.SMOOTH_STONE.defaultBlockState()),
        CREATE_ENTRY(new BlockPos(96,71,8),Blocks.SMOOTH_STONE.defaultBlockState()),
        CREATE_RETURN(new BlockPos(94,71,8),Blocks.GOLD_BLOCK.defaultBlockState()),
        RAIL_ENTRY(new BlockPos(204,71,2),Blocks.SMOOTH_STONE.defaultBlockState()),
        RAIL_RETURN(new BlockPos(206,71,2),Blocks.SMOOTH_STONE.defaultBlockState()),
        CREATE_PAD(new BlockPos(-20,71,-20),Blocks.GRAY_CONCRETE.defaultBlockState()),
        RAIL_PAD(new BlockPos(-10,71,-20),Blocks.GRAY_CONCRETE.defaultBlockState());
        final BlockPos block; final BlockState floor;
        Point(BlockPos block,BlockState floor){this.block=block;this.floor=floor;}
        Vec3 center(){return new Vec3(block.getX()+0.5,block.getY(),block.getZ()+0.5);}
        AABB zone(){return new AABB(block.getX(),block.getY(),block.getZ(),block.getX()+1,block.getY()+2,block.getZ()+1);}
    }
    static boolean inside(AABB zone,AABB body){
        return Double.isFinite(body.minX)&&Double.isFinite(body.minY)&&Double.isFinite(body.minZ)
            &&Double.isFinite(body.maxX)&&Double.isFinite(body.maxY)&&Double.isFinite(body.maxZ)
            &&body.maxX>body.minX&&body.maxY>body.minY&&body.maxZ>body.minZ
            &&body.minX>=zone.minX&&body.minY>=zone.minY&&body.minZ>=zone.minZ
            &&body.maxX<=zone.maxX&&body.maxY<=zone.maxY&&body.maxZ<=zone.maxZ;
    }
    enum Check { OK, SCOPE, BODY, CHUNK, FLOOR, OBSTRUCTION, COLLISION, FOREIGN }
    static boolean safe(ServerLevel level,Point point,Entity except,AABB body){return check(level,point,except,body)==Check.OK;}
    static Check check(ServerLevel level,Point point,Entity except,AABB body){
        if(level==null||point==null||body==null||!level.getServer().isSameThread()
            ||!"minecraft:overworld".equals(level.dimension().location().toString()))return Check.SCOPE;
        if(!inside(point.zone(),body)||Math.abs(body.minY-point.block.getY())>1e-6)return Check.BODY;
        int x0=(int)Math.floor(body.minX),x1=(int)Math.floor(Math.nextDown(body.maxX));
        int y0=(int)Math.floor(body.minY),y1=(int)Math.floor(Math.nextDown(body.maxY));
        int z0=(int)Math.floor(body.minZ),z1=(int)Math.floor(Math.nextDown(body.maxZ));
        for(int x=(x0-1)>>4;x<=(x1+1)>>4;x++)for(int z=(z0-1)>>4;z<=(z1+1)>>4;z++){
            if(level.getChunkSource().getChunkNow(x,z)==null||!level.getChunkSource().isPositionTicking(ChunkPos.asLong(x,z)))return Check.CHUNK;
        }
        for(int x=x0;x<=x1;x++)for(int z=z0;z<=z1;z++){
            var base=new BlockPos(x,y0-1,z);var floor=level.getBlockState(base);
            if(!floor.equals(point.floor)||!floor.isFaceSturdy(level,base,Direction.UP)||!level.getFluidState(base).isEmpty())return Check.FLOOR;
            for(int y=y0;y<=y1;y++){
                var at=new BlockPos(x,y,z);if(!level.getBlockState(at).isAir()||!level.getFluidState(at).isEmpty())return Check.OBSTRUCTION;
            }
        }
        // Native shape/body checks, including a foreign body whose origin
        // is outside the destination cell, and all protruding block shapes.
        if(!level.getEntities((Entity)null,body).stream().allMatch(e->e==except))return Check.FOREIGN;
        if(!level.noCollision(except,body))return Check.COLLISION;
        return Check.OK;
    }
    static boolean validPair(Point from,Point to,boolean stationReady){
        if(from==null||to==null)return false;
        // A disabled station must not strand a player. Hub availability
        // itself remains independently checked by the common owner.
        return (from==Point.CREATE_PAD&&to==Point.CREATE_ENTRY&&stationReady)
            ||(from==Point.RAIL_PAD&&to==Point.RAIL_ENTRY&&stationReady)
            ||((from==Point.CREATE_RETURN||from==Point.RAIL_RETURN)&&to==Point.HUB);
    }
    static boolean auth(ServerLevel level,ServerPlayer p){
        if(p==null||p instanceof FakePlayer||p.level()!=level||p.connection==null||!p.isAlive()||p.isSpectator()
            ||p.isPassenger()||!p.getPassengers().isEmpty()||!p.getMainHandItem().isEmpty())return false;
        var s=level.getServer();var list=s.getPlayerList();
        return s.isSameThread()&&s.usesAuthentication()&&s.enforceSecureProfile()
            &&list.isUsingWhitelist()&&list.getPlayer(p.getUUID())==p&&list.isWhiteListed(p.getGameProfile())
            &&list.getOps().getUserList().length==0&&p.gameMode.getGameModeForPlayer()==GameType.ADVENTURE;
    }
    static boolean transfer(ServerLevel level,ServerPlayer p,Point from,Point to,boolean stationReady,boolean hubReady){
        if(!hubReady||!validPair(from,to,stationReady)||!auth(level,p)||!inside(from.zone(),p.getBoundingBox())
            ||!safe(level,from,p,p.getBoundingBox()))return false;
        Vec3 at=to.center(),delta=at.subtract(p.position());
        if(!safe(level,to,p,p.getBoundingBox().move(delta.x,delta.y,delta.z)))return false;
        p.teleportTo(level,at.x,at.y,at.z,180f,0f);
        if(p.position().distanceToSqr(at)>1e-12||!safe(level,to,p,p.getBoundingBox())){
            // Never report a post-transfer mismatch as success.
            p.connection.disconnect(Component.literal("Transfert non vérifié, laboratoire fermé."));
            throw new IllegalStateException("transit postcondition");
        }
        return true;
    }
    static AABB standingWitness(Point p){
        // Native type body only; not a fake player or an actual route proof.
        return EntityType.PLAYER.getDimensions().makeBoundingBox(p.center());
    }
}
