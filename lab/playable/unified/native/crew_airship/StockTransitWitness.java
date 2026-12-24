package fr.tlc.unified;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.util.FakePlayer;

/**
 * Closed-source geometry witness for existing native stock benches. No registration,
 * movement, command, ticket acquisition, permission change, player creation or route authority.
 * An eventual player owner must independently qualify the exact build, authorize a
 * real player, preserve same-tick destination readback, and prove actual dismount.
 * No station is enabled by this class, including the submarine candidate.
 */
final class StockTransitWitness {
    private StockTransitWitness(){}
    enum Station {
        GROUND(2,786,-58,36,786,-58,49,Blocks.STONE.defaultBlockState()),
        TRAIN(4,624,-60,1029,622,-60,1029,Blocks.GRASS_BLOCK.defaultBlockState()),
        CREW120(5,1776,-60,1029,1774,-60,1029,Blocks.GRASS_BLOCK.defaultBlockState()),
        NAVAL(6,755,-51,-1027,755,-51,-1021,Blocks.SPRUCE_PLANKS.defaultBlockState()),
        SUB415(7,1792,-31,-1053,1794,-31,-1053,Blocks.STONE_BRICKS.defaultBlockState()),
        CIVILAIR(8,4096,71,-16,4098,71,-16,Blocks.STONE_BRICKS.defaultBlockState()),
        SPACE(9,-773,65,4,-772,65,4,Blocks.STONE.defaultBlockState()),
        DISCOVERY(11,-1792,-60,1024,-1792,-60,1026,Blocks.GRASS_BLOCK.defaultBlockState()),
        CAMP(12,-764,-60,-1017,-764,-60,-1016,Blocks.GRASS_BLOCK.defaultBlockState());
        final Point pad,entry,exit;
        Station(int hubIndex,int x,int y,int z,int rx,int ry,int rz,BlockState floor){
            pad=new Point(new BlockPos(-20+10*(hubIndex%5),71,-20+10*(hubIndex/5)),Blocks.GRAY_CONCRETE.defaultBlockState());
            entry=new Point(new BlockPos(x,y,z),floor);
            exit=new Point(new BlockPos(rx,ry,rz),floor);
        }
    }
    record Point(BlockPos block,BlockState floor) {
        Vec3 center(){return new Vec3(block.getX()+.5,block.getY(),block.getZ()+.5);}
        AABB zone(){return new AABB(block.getX(),block.getY(),block.getZ(),block.getX()+1,block.getY()+2,block.getZ()+1);}
    }
    static final Point HUB=new Point(new BlockPos(0,71,5),Blocks.SMOOTH_STONE.defaultBlockState());
    static final Point CREW_AIRSHIP_ENTRY=new Point(new BlockPos(4608,80,54),Blocks.STONE.defaultBlockState()), CREW_AIRSHIP_EXIT=new Point(new BlockPos(4606,80,54),Blocks.STONE.defaultBlockState());
    enum Check { OK, SCOPE, BODY, CHUNK, FLOOR, OBSTRUCTION, FOREIGN, COLLISION, SABLE, ACTOR, NATIVE_ERROR }
    private static boolean finite(AABB a){
        return Double.isFinite(a.minX)&&Double.isFinite(a.minY)&&Double.isFinite(a.minZ)
            &&Double.isFinite(a.maxX)&&Double.isFinite(a.maxY)&&Double.isFinite(a.maxZ)
            &&a.minX<a.maxX&&a.minY<a.maxY&&a.minZ<a.maxZ;
    }
    private static boolean inside(AABB zone,AABB body){
        return finite(body)&&body.minX>=zone.minX&&body.minY>=zone.minY&&body.minZ>=zone.minZ
            &&body.maxX<=zone.maxX&&body.maxY<=zone.maxY&&body.maxZ<=zone.maxZ;
    }
    private static boolean known(Point p){
        if(p==HUB||p==CREW_AIRSHIP_ENTRY||p==CREW_AIRSHIP_EXIT)return true;
        for(var s:Station.values())if(p==s.pad||p==s.entry||p==s.exit)return true;
        return false;
    }
    private static BlockState physical(ServerLevel level,BlockPos p){
        // Deep Seas can present AIR in a sealed compartment. A safe dry
        // destination must agree with physical block storage, not that projection.
        var chunk=level.getChunkSource().getChunkNow(p.getX()>>4,p.getZ()>>4);
        if(chunk==null)return null;
        int i=chunk.getSectionIndex(p.getY());var sections=chunk.getSections();
        if(i<0||i>=sections.length||sections[i]==null)return null;
        return sections[i].getBlockState(p.getX()&15,p.getY()&15,p.getZ()&15);
    }
    private enum SableCheck { CLEAR, OVERLAP, REFUSED }
    private static List<AABB> projectedSable(ServerLevel level)throws ReflectiveOperationException{
        var container=GroundWitness.container(level);
        var bodies=container.bodies();var slots=container.occupied();
        if(bodies.size()!=slots.cardinality())throw new IllegalStateException("Sable occupancy");
        var ids=new HashSet<UUID>();var result=new ArrayList<AABB>();
        for(Object rig:bodies){
            if(rig==null||GroundWitness.call(rig,"getLevel")!=level
                ||!Boolean.FALSE.equals(GroundWitness.call(rig,"isRemoved"))
                ||!(GroundWitness.call(rig,"getUniqueId") instanceof UUID id)||!ids.add(id))throw new IllegalStateException("Sable identity");
            Object box=GroundWitness.call(rig,"boundingBox");
            String[] fields={"minX","minY","minZ","maxX","maxY","maxZ"};
            double[] a=new double[6];
            for(int i=0;i<6;i++)a[i]=((Number)GroundWitness.call(box,fields[i])).doubleValue();
            for(int i=0;i<3;i++)if(!Double.isFinite(a[i])||!Double.isFinite(a[i+3])||a[i]>=a[i+3])throw new IllegalStateException("Sable bounds");
            result.add(new AABB(a[0],a[1],a[2],a[3],a[4],a[5]));
        }
        return result;
    }
    private static SableCheck sableCheck(ServerLevel level,AABB body){
        try{
            for(var projected:projectedSable(level))if(projected.intersects(body.inflate(.25)))return SableCheck.OVERLAP;
            return SableCheck.CLEAR;
        }catch(ReflectiveOperationException|RuntimeException failure){return SableCheck.REFUSED;}
    }
    private static boolean clearSable(ServerLevel level,AABB body){return sableCheck(level,body)==SableCheck.CLEAR;}
    private static boolean foreign(ServerLevel level,AABB body,Entity except){
        return !level.getEntities((Entity)null,body).stream().allMatch(e->e==except);
    }
    /** Actual existing three physical bodies; distinguish overlap from unreadable ABI. */
    static boolean closedSableNegative(ServerLevel level){
        try{
            var boxes=projectedSable(level);
            if(boxes.size()!=4)return false;
            for(var b:boxes){
                AABB probe=new AABB(b.minX+(b.maxX-b.minX)*.25,b.minY+(b.maxY-b.minY)*.25,b.minZ+(b.maxZ-b.minZ)*.25,
                    b.minX+(b.maxX-b.minX)*.75,b.minY+(b.maxY-b.minY)*.75,b.minZ+(b.maxZ-b.minZ)*.75);
                if(!finite(probe)||sableCheck(level,probe)!=SableCheck.OVERLAP)return false;
            }
            return true;
        }catch(ReflectiveOperationException|RuntimeException failure){return false;}
    }
    /** Existing genuine stock only, no spawn or fabricated actor. Narrow query overlaps
     * each actual bounding box but excludes the native entity's origin. */
    static boolean closedForeignNegative(ServerLevel level){
        var classes=Set.of("immersive_aircraft.entity.BiplaneEntity","immersive_aircraft.entity.AirshipEntity","earth.terrarium.adastra.common.entities.vehicles.Rocket");
        var found=new HashSet<String>();
        for(Entity e:level.getAllEntities()){
            String name=e.getClass().getName();
            if(!classes.contains(name))continue;
            if(!found.add(name)||!e.isAlive()||e.isRemoved())return false;
            AABB b=e.getBoundingBox();
            if(!finite(b))return false;
            double mid=(b.minX+b.maxX)*.5,w=b.maxX-b.minX;
            double x0=e.getX()>mid?b.minX+.10*w:b.minX+.80*w;
            AABB probe=new AABB(x0,b.minY+(b.maxY-b.minY)*.25,b.minZ+(b.maxZ-b.minZ)*.25,
                x0+.10*w,b.minY+(b.maxY-b.minY)*.75,b.minZ+(b.maxZ-b.minZ)*.75);
            if(!finite(probe)||!b.intersects(probe)||probe.contains(e.position())
                ||!level.getEntities((Entity)null,probe).contains(e)||!foreign(level,probe,null))return false;
        }
        return found.equals(classes);
    }
    static Check check(ServerLevel level,Point point,ServerPlayer except,AABB body){
        if(level==null||body==null||point==null||!known(point)||!level.getServer().isSameThread()
            ||!level.dimension().equals(Level.OVERWORLD)||!level.getForcedChunks().isEmpty())return Check.SCOPE;
        if(!inside(point.zone(),body)||Math.abs(body.minY-point.block.getY())>1e-6
            ||!level.getWorldBorder().isWithinBounds(body))return Check.BODY;
        int x0=(int)Math.floor(body.minX),x1=(int)Math.floor(Math.nextDown(body.maxX));
        int y0=(int)Math.floor(body.minY),y1=(int)Math.floor(Math.nextDown(body.maxY));
        int z0=(int)Math.floor(body.minZ),z1=(int)Math.floor(Math.nextDown(body.maxZ));
        // One block neighborhood, including protruding block shapes and entity
        // chunks; never load absent chunks or assume block readiness is actor readiness.
        for(int x=(x0-1)>>4;x<=(x1+1)>>4;x++)for(int z=(z0-1)>>4;z<=(z1+1)>>4;z++){
            long key=ChunkPos.asLong(x,z);BlockPos center=new BlockPos((x<<4)+8,y0,(z<<4)+8);
            if(level.getChunkSource().getChunkNow(x,z)==null||!level.getChunkSource().isPositionTicking(key)
                ||!level.areEntitiesLoaded(key)||!level.isPositionEntityTicking(center))return Check.CHUNK;
        }
        for(int x=x0;x<=x1;x++)for(int z=z0;z<=z1;z++){
            var base=new BlockPos(x,y0-1,z);var floor=level.getBlockState(base);
            if(!floor.equals(point.floor)||!floor.equals(physical(level,base))||!floor.isFaceSturdy(level,base,Direction.UP)
                ||!level.getFluidState(base).isEmpty()||!floor.getFluidState().isEmpty()||level.getBlockEntity(base)!=null)return Check.FLOOR;
            for(int y=y0;y<=y1;y++){
                var at=new BlockPos(x,y,z);var actual=physical(level,at);var projected=level.getBlockState(at);
                if(actual==null||!actual.equals(Blocks.AIR.defaultBlockState())||!projected.equals(Blocks.AIR.defaultBlockState())||!actual.getFluidState().isEmpty()
                    ||!level.getFluidState(at).isEmpty()||level.getBlockEntity(at)!=null)return Check.OBSTRUCTION;
            }
        }
        if(foreign(level,body,except))return Check.FOREIGN;
        if(!clearSable(level,body))return Check.SABLE;
        if(!level.noCollision(except,body))return Check.COLLISION;
        return Check.OK;
    }
    static AABB standing(Point point){return EntityType.PLAYER.getDimensions().makeBoundingBox(point.center());}
    static Check closedPoint(ServerLevel level,Point point){
        if(level==null||point==null||!known(point))return Check.SCOPE;
        if(!level.players().isEmpty()||!level.getServer().getPlayerList().getPlayers().isEmpty())return Check.ACTOR;
        return check(level,point,null,standing(point));
    }
    // Read-only dismount precondition: neither entering nor leaving is an
    // implicit dismount, escape from a moving vehicle, or teleport to a dry deck.
    // The future authenticated owner supplies real vehicle stop proof separately.
    static Check stoodAtExit(ServerLevel level,Station station,ServerPlayer player){
        if(level==null||station==null||player==null||player instanceof FakePlayer||player.level()!=level
            ||!level.getServer().isSameThread()||player.connection==null||!player.isAlive()
            ||player.isSpectator()||player.isPassenger()||player.isVehicle()||!player.getPassengers().isEmpty()
            ||!player.onGround()||player.isSwimming()||player.isFallFlying()||player.isSleeping()
            ||level.getServer().getPlayerList().getPlayer(player.getUUID())!=player)return Check.ACTOR;
        Check physical=check(level,station.exit,player,player.getBoundingBox());
        if(physical!=Check.OK)return physical;
        // A crouched or otherwise smaller body does not waive standing clearance.
        return check(level,station.exit,player,standing(station.exit));
    }
}
