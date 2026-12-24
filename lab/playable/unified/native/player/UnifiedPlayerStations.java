package fr.tlc.unified;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.vehicle.Minecart;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.entity.SignBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.*;
import net.minecraft.world.level.levelgen.FlatLevelSource;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;

/** Inert candidate: a future independently reviewed single-world owner alone
 * may dispatch the real server event and end-of-tick callback. No event bus,
 * server launch, player creation, configuration, commands, ticket acquisition,
 * world installation or report/session opening. */
final class UnifiedPlayerStations {
    private static final boolean ACTIVATION=false;
    enum Station { CREATE, RAIL }
    enum Event { CREATE_ENTER, CREATE_RETURN, CREATE_RESET, RAIL_ENTER, RAIL_RETURN, RAIL_RESET }
    enum Outcome { PASS, FAIL, BLOCKED }
    interface Owner {
        // Owner must guard private canonical world root + seal, exact profile/artifacts,
        // per-station complete fixture and isolated player launch independently of journal health.
        boolean admitted(ServerLevel level);
        boolean hubReady();
        boolean stationReady(Station station);
        UUID railId(); // already captured same native entity, independent of player IDs
        boolean record(Event event, Outcome outcome); // exact finite event; adapter to SessionJournal
        int localPort(); // reviewed fixed loopback port; helper does not bind or widen
    }
    private final DedicatedServer server;
    private final ServerLevel level;
    private final Owner owner;
    private boolean failed, pendingCreate;
    private long started, lastTick;
    private int stable;
    private static final String TAG="tlc_rail_lab_cart";
    private static final AABB CREATE_BOX=new AABB(90,70,-12,115,79,13);
    UnifiedPlayerStations(ServerLevel level, Owner owner) {
        this.level=Objects.requireNonNull(level);
        this.server=(DedicatedServer)level.getServer();
        this.owner=Objects.requireNonNull(owner);
    }
    private static void must(boolean condition){if(!condition)throw new IllegalStateException("guard");}
    private CompoundTag state(ResourceLocation id){return server.getCommandStorage().get(id);}
    private void sign(BlockPos p,List<String> lines){
        must(level.getBlockEntity(p) instanceof SignBlockEntity);
        var sign=(SignBlockEntity)level.getBlockEntity(p);
        for(int i=0;i<4;i++)must(sign.getFrontText().getMessage(i,false).getString().equals(lines.get(i)));
    }
    private boolean scope(){
        try{return guardScope();}catch(RuntimeException invalid){failed=true;return false;}
    }
    private boolean guardScope(){
        var p=server.getProperties(); var list=server.getPlayerList();
        return server.isSameThread()&&owner.admitted(level)&&owner.localPort()>0&&owner.localPort()<=65535
            &&p.serverPort==owner.localPort()&&"127.0.0.1".equals(p.serverIp)&&"127.0.0.1".equals(server.getLocalIp())
            &&server.usesAuthentication()&&server.enforceSecureProfile()&&p.onlineMode&&p.enforceSecureProfile
            &&!p.enableStatus&&!p.enableRcon&&!p.enableQuery&&!p.enableJmxMonitoring&&p.enforceWhitelist
            &&list.isUsingWhitelist()&&list.getOps().getUserList().length==0&&list.getWhiteListNames().length>=1&&list.getWhiteListNames().length<=4
            &&list.getPlayerCount()<=4&&"tlc-unified-core".equals(p.levelName)&&level.getSeed()==5462026L
            &&"minecraft:overworld".equals(level.dimension().location().toString())&&level.getChunkSource().getGenerator() instanceof FlatLevelSource
            &&level.getForcedChunks().isEmpty()&&!level.getGameRules().getBoolean(GameRules.RULE_DOMOBSPAWNING)
            &&!level.getGameRules().getBoolean(GameRules.RULE_DOFIRETICK);
    }
    boolean fixture(Station station,boolean initial){
        try{
            if(station==Station.CREATE){
                if(!loaded(CREATE_BOX))return false;
                createLayout();
                // Exact bounded block roster from pinned build_station; water depth and
                // inter-fence properties are native dynamic states, not guessed constants.
                for(int x=90;x<=114;x++)for(int y=70;y<=78;y++)for(int z=-12;z<=12;z++){
                    var pos=new BlockPos(x,y,z);var state=level.getBlockState(pos);
                    if(y==70){
                        var expected=x==94&&z==8?Blocks.GOLD_BLOCK:x==110&&z==8?Blocks.REDSTONE_BLOCK:Blocks.SMOOTH_STONE;
                        must(state.is(expected));
                    }else if(y==71&&(x==90||x==114||z==-12||z==12))must(state.is(Blocks.OAK_FENCE));
                    else if(y==71&&(x==99||x==101)&&z>=-4&&z<=4||y==71&&x==100&&(z==-5||z==4))must(state.is(Blocks.GLASS));
                    else if(y==71&&x==100&&z>=-4&&z<=3)must(state.is(Blocks.WATER)||state.isAir());
                    else if(CREATE_SIGNS.containsKey(pos))must(state.is(Blocks.OAK_SIGN));
                    else if(pos.equals(CREATE_LEVER))must(state.is(Blocks.LEVER));
                    else if(y==72&&z==0&&x>=100&&x<=105)must(!state.isAir()&&level.getBlockEntity(pos)!=null);
                    else if(y==72&&x==102&&z==1)must(state.is(Blocks.SMOOTH_STONE));
                    else must(state.isAir());
                    if(!CREATE_SIGNS.containsKey(pos)&&!(y==72&&z==0&&x>=100&&x<=105))must(level.getBlockEntity(pos)==null);
                }
                return !initial||readCreateBaseline();
            }
            if(!loaded(HALO))return false;
            boolean powered=leverPower(LEVER);railLayout(powered);
            var c=cart(initial);
            if(!initial)return true;
            var es=intersecting();
            return powered==startPowered()&&powered==level.hasNeighborSignal(START)&&es.size()==1&&es.getFirst()==c
                &&c.getDeltaMovement().lengthSqr()<=MAX_IDLE_SPEED_SQUARED;
        }catch(Exception invalid){return false;}
    }
    boolean pendingReset(){return pendingCreate;}
    boolean faulted(){return failed;}
    private boolean readCreateActive() throws ReflectiveOperationException {return readCreateKinetics(true);}
    private boolean readCreateBaseline() throws ReflectiveOperationException {return readCreateKinetics(!leverPower(CREATE_LEVER));}
    private boolean readCreateKinetics(boolean on) throws ReflectiveOperationException {
        Class<?> kinetic=Class.forName("com.simibubi.create.content.kinetics.base.KineticBlockEntity");
        double[] speed=new double[6]; int i=0;
        for(var pos:List.of(WHEEL,UP,CLUTCH,COG,SHAFT,END)){
            var be=level.getBlockEntity(pos);must(be!=null&&kinetic.isInstance(be));
            speed[i++]=((Number)be.getClass().getMethod("getSpeed").invoke(be)).doubleValue();
        }
        var wheel=level.getBlockEntity(WHEEL);
        double generated=((Number)wheel.getClass().getMethod("getGeneratedSpeed").invoke(wheel)).doubleValue();
        int flow=wheel.getClass().getField("flowScore").getInt(wheel);
        if(!Double.isFinite(generated)||Math.abs(generated)<=0.001||flow==0)return false;
        for(double value:speed)if(!Double.isFinite(value))return false;
        if(Math.abs(speed[0]-generated)>=0.001||Math.abs(speed[1]-generated)>=0.001)return false;
        if(on){for(double value:speed)if(Math.abs(value-generated)>=0.001)return false;}
        else if(Math.abs(speed[3])>=0.001||Math.abs(speed[4])>=0.001||Math.abs(speed[5])>=0.001)return false;
        return leverPower(CREATE_LEVER)==!on&&level.hasNeighborSignal(CLUTCH)==!on
            &&level.getBlockState(CLUTCH).getValue(BlockStateProperties.POWERED)==!on;
    }
    private boolean leverPower(BlockPos pos){var s=level.getBlockState(pos);must(s.is(Blocks.LEVER));return s.getValue(BlockStateProperties.POWERED);}
    private boolean startPowered(){var s=level.getBlockState(START);must(s.is(Blocks.POWERED_RAIL));return s.getValue(PoweredRailBlock.POWERED);}
    private List<Entity> intersecting(){return level.getEntities((Entity)null,HALO);}
    private List<Entity> tagged(){
        var out=new ArrayList<Entity>();
        for(var world:server.getAllLevels())for(var e:world.getAllEntities())if(e.getTags().contains(TAG))out.add(e);
        return out;
    }
    private static boolean inside(AABB zone,AABB body){return TransitSafety.inside(zone,body);}
    private boolean loaded(AABB box){
        for(int x=((int)Math.floor(box.minX)-1)>>4;x<=((int)Math.floor(box.maxX)+1)>>4;x++)
            for(int z=((int)Math.floor(box.minZ)-1)>>4;z<=((int)Math.floor(box.maxZ)+1)>>4;z++)
                if(level.getChunkSource().getChunkNow(x,z)==null||!level.getChunkSource().isPositionTicking(ChunkPos.asLong(x,z)))return false;
        return true;
    }
    private boolean resetCreate(){
        if(pendingCreate||!loaded(CREATE_BOX)||!level.getEntities((Entity)null,CREATE_BOX).isEmpty())return false;
        createLayout();
        // Only the native exact lever state is changed; never regenerate or fill blocks.
        // Full initial layout was asserted by owner before attempting this operation.
        boolean powered=leverPower(CREATE_LEVER);
        must(level.hasNeighborSignal(CLUTCH)==powered);
        if(powered){var s=level.getBlockState(CREATE_LEVER);((LeverBlock)s.getBlock()).pull(s,level,CREATE_LEVER,null);}
        must(!leverPower(CREATE_LEVER)&&!level.hasNeighborSignal(CLUTCH));
        createLayout();
        pendingCreate=true; started=lastTick=level.getGameTime();stable=0;
        return true;
    }
    private boolean resetRail(){
        if(!loaded(HALO))return false;
        var entities=intersecting();
        if(entities.size()!=1||!(entities.getFirst() instanceof Minecart candidate)||!candidate.getPassengers().isEmpty())return false;
        var c=cart(true);if(candidate!=c)return false;
        boolean powered=leverPower(LEVER);railLayout(powered);
        boolean parked=c.position().distanceToSqr(BERTH)<=0.0225&&c.getDeltaMovement().lengthSqr()<=MAX_IDLE_SPEED_SQUARED;
        if(parked&&!powered&&!startPowered()&&!level.hasNeighborSignal(START))return true;
        if(c.getDeltaMovement().lengthSqr()>MAX_IDLE_SPEED_SQUARED
            ||startPowered()!=powered||level.hasNeighborSignal(START)!=powered)return false;
        if(powered){var before=level.getBlockState(LEVER);((LeverBlock)before.getBlock()).pull(before,level,LEVER,null);}
        must(!leverPower(LEVER)&&!level.hasNeighborSignal(START)&&!startPowered());
        railLayout(false);
        var observed=intersecting();must(observed.size()==1&&observed.get(0)==c);
        c.setPos(BERTH.x,BERTH.y,BERTH.z);c.setDeltaMovement(Vec3.ZERO);
        must(cart(true)==c&&c.position().distanceToSqr(BERTH)<=0.0225&&c.getDeltaMovement().lengthSqr()<=MAX_IDLE_SPEED_SQUARED);
        return true;
    }
    private enum Request {
        CREATE(Station.CREATE,TransitSafety.Point.CREATE_PAD,TransitSafety.Point.CREATE_ENTRY,Event.CREATE_ENTER,Event.CREATE_RESET),
        RAIL(Station.RAIL,TransitSafety.Point.RAIL_PAD,TransitSafety.Point.RAIL_ENTRY,Event.RAIL_ENTER,Event.RAIL_RESET),
        CREATE_BACK(Station.CREATE,TransitSafety.Point.CREATE_RETURN,TransitSafety.Point.HUB,Event.CREATE_RETURN,null),
        RAIL_BACK(Station.RAIL,TransitSafety.Point.RAIL_RETURN,TransitSafety.Point.HUB,Event.RAIL_RETURN,null);
        final Station station; final TransitSafety.Point from,to; final Event enter,reset;
        Request(Station station,TransitSafety.Point from,TransitSafety.Point to,Event enter,Event reset){
            this.station=station;this.from=from;this.to=to;this.enter=enter;this.reset=reset;
        }
    }
    void onRightClick(PlayerInteractEvent.RightClickBlock e){
        if(!ACTIVATION||e.getLevel()!=level||e.getHand()!=InteractionHand.MAIN_HAND||e.getFace()!=Direction.UP
            ||!(e.getEntity() instanceof ServerPlayer p)||!scope()||!TransitSafety.auth(level,p)||!p.connection.isAcceptingMessages()
            ||!p.getOffhandItem().isEmpty())return;
        Request found=null;
        for(var candidate:Request.values())if(e.getPos().equals(candidate.from.block.below())){found=candidate;break;}
        if(found==null||!TransitSafety.safe(level,found.from,p,p.getBoundingBox()))return;
        e.setCanceled(true);e.setCancellationResult(InteractionResult.SUCCESS);
        boolean reset=found.reset!=null&&p.isShiftKeyDown();
        Event event=reset?found.reset:found.enter;
        try{
            boolean ready=found.reset==null||owner.stationReady(found.station);
            if(!owner.hubReady()||!ready||(found.reset!=null&&(failed||(found.station==Station.CREATE&&pendingCreate)))){
                report(event,Outcome.BLOCKED);return;
            }
            if(reset){
                boolean ok=found.station==Station.CREATE?resetCreate():resetRail();
                if(found.station!=Station.CREATE||!ok)report(event,ok?Outcome.PASS:Outcome.BLOCKED);
                p.displayClientMessage(Component.literal(ok?"Réinitialisation demandée.":"Banc occupé ou non vérifié."),true);
            }else{
                boolean ok=TransitSafety.transfer(level,p,found.from,found.to,ready,owner.hubReady());
                report(event,ok?Outcome.PASS:Outcome.BLOCKED);
            }
        }catch(Exception failure){report(event,Outcome.FAIL);failed=true;}
    }
    // Called after genuine server tick, never invoked to advance a synthetic clock.
    void afterTick(){
        if(!ACTIVATION||!pendingCreate)return;
        try{
            long tick=level.getGameTime();
            if(failed||!scope()||!owner.stationReady(Station.CREATE)||tick!=lastTick+1
                ||tick-started>120||!loaded(CREATE_BOX)||!level.getEntities((Entity)null,CREATE_BOX).isEmpty())throw new IllegalStateException("settle");
            lastTick=tick;createLayout();
            stable=readCreateActive()?stable+1:0;
            if(stable>=3){pendingCreate=false;report(Event.CREATE_RESET,Outcome.PASS);}
        }catch(Exception failure){pendingCreate=false;report(Event.CREATE_RESET,Outcome.FAIL);failed=true;}
    }
    private void report(Event event,Outcome outcome){
        try{if(!owner.record(event,outcome))failed=true;}catch(RuntimeException failure){failed=true;}
    }
    private static final ResourceLocation CREATE_STATE=ResourceLocation.parse("tlc_playlab:state"), RAIL_STATE=ResourceLocation.parse("tlc_rail_lab:state");
    private static final BlockPos WHEEL=new BlockPos(100,72,0), UP=new BlockPos(101,72,0), CLUTCH=new BlockPos(102,72,0),
        COG=new BlockPos(103,72,0), SHAFT=new BlockPos(104,72,0), END=new BlockPos(105,72,0), CREATE_LEVER=new BlockPos(102,73,1);
    private static final BlockPos LEVER=new BlockPos(200,72,0), START=new BlockPos(201,71,0), OUTSIDE=new BlockPos(198,70,-5);
    private static final Vec3 BERTH=new Vec3(201.5,71.0625,0.5);
    private static final AABB HALO=new AABB(198,69,-5,227,75,6), LANE=new AABB(200,70.8,-0.1,225,73,1.1);
    private static final double MAX_IDLE_SPEED_SQUARED=0.0001;
    private static final Map<BlockPos,List<String>> SIGNS=Map.of(
        new BlockPos(201,71,-2),List.of("Rail Vanilla","Cart au quai","Levier: départ","Pas de train Create"),
        new BlockPos(219,71,-2),List.of("Arrêt automatique","Descendre du cart","Retour à pied","Allée latérale"),
        new BlockPos(203,71,2),List.of("Reset ici","Descendre d'abord","Retour au hub","Suivre le panneau"));
    private static final Map<BlockPos,List<String>> CREATE_SIGNS=Map.of(
        new BlockPos(96,71,5),List.of("TRANSMISSION","Observe la roue","Actionne le","levier deux fois"),
        new BlockPos(104,71,4),List.of("Roue en amont","Toujours active","Sortie stop puis","redémarre"),
        new BlockPos(94,71,7),List.of("HUB","Marche sur or","pour revenir",""),
        new BlockPos(110,71,7),List.of("RESET ATELIER","Marche sur rouge","Remet en état","cette station"));
    private boolean block(BlockPos p,String id){return BuiltInRegistries.BLOCK.getKey(level.getBlockState(p).getBlock()).equals(ResourceLocation.parse(id));}
    private void createLayout(){
        var c=state(CREATE_STATE);must(c.getAllKeys().equals(Set.of("installed","version"))&&c.getBoolean("installed")&&c.getInt("version")==1);
        for(var e:CREATE_SIGNS.entrySet())sign(e.getKey(),e.getValue());
        must(block(WHEEL,"create:water_wheel")&&level.getBlockState(WHEEL).getValue(BlockStateProperties.FACING)==Direction.EAST);
        for(var p:List.of(UP,SHAFT))must(block(p,"create:shaft")&&level.getBlockState(p).getValue(BlockStateProperties.AXIS)==Direction.Axis.X);
        for(var p:List.of(COG,END))must(block(p,"create:cogwheel")&&level.getBlockState(p).getValue(BlockStateProperties.AXIS)==Direction.Axis.X);
        must(block(CLUTCH,"create:clutch")&&level.getBlockState(CLUTCH).getValue(BlockStateProperties.AXIS)==Direction.Axis.X
            &&level.getBlockState(CREATE_LEVER).is(Blocks.LEVER)
            &&level.getBlockState(CREATE_LEVER).getValue(BlockStateProperties.ATTACH_FACE)==AttachFace.FLOOR
            &&level.getBlockState(CREATE_LEVER).getValue(BlockStateProperties.HORIZONTAL_FACING)==Direction.NORTH
            &&level.getBlockState(new BlockPos(100,71,-4)).is(Blocks.WATER)&&level.getFluidState(new BlockPos(100,71,-4)).isSource());
        for(int x=94;x<=110;x++){
            var p=new BlockPos(x,70,8);must(level.getBlockState(p).is(x==94?Blocks.GOLD_BLOCK:x==110?Blocks.REDSTONE_BLOCK:Blocks.SMOOTH_STONE));
            must(level.getBlockState(p.above()).isAir()&&level.getBlockState(p.above(2)).isAir());
        }
    }
    private static BlockState rail(boolean special,boolean powered){
        return special?Blocks.POWERED_RAIL.defaultBlockState().setValue(PoweredRailBlock.SHAPE,RailShape.EAST_WEST)
            .setValue(PoweredRailBlock.POWERED,powered).setValue(BlockStateProperties.WATERLOGGED,false):
            Blocks.RAIL.defaultBlockState().setValue(RailBlock.SHAPE,RailShape.EAST_WEST).setValue(BlockStateProperties.WATERLOGGED,false);
    }
    private static BlockState expected(BlockPos p,boolean on){
        if(p.equals(OUTSIDE))return Blocks.GOLD_BLOCK.defaultBlockState();
        int x=p.getX(),y=p.getY(),z=p.getZ();
        if(x<200||x>224||y<70||y>72||z< -3||z>3)return Blocks.AIR.defaultBlockState();
        if(y==70)return z==0&&x>=205&&x<=216?Blocks.REDSTONE_BLOCK.defaultBlockState():Blocks.SMOOTH_STONE.defaultBlockState();
        if(SIGNS.containsKey(p))return Blocks.OAK_SIGN.defaultBlockState().setValue(BlockStateProperties.ROTATION_16,0).setValue(BlockStateProperties.WATERLOGGED,false);
        if(p.equals(LEVER))return Blocks.LEVER.defaultBlockState().setValue(BlockStateProperties.ATTACH_FACE,AttachFace.FLOOR)
            .setValue(BlockStateProperties.HORIZONTAL_FACING,Direction.NORTH).setValue(BlockStateProperties.POWERED,on);
        if(y==71&&z==0){
            if(x==200)return Blocks.STONE.defaultBlockState();
            if(x==224)return Blocks.SMOOTH_STONE.defaultBlockState();
            if(x==201)return rail(true,on);
            if(x>=205&&x<=216)return rail(true,true);
            if(x>=219)return rail(true,false);
            return rail(false,false);
        }
        return Blocks.AIR.defaultBlockState();
    }
    private void railLayout(boolean on){
        must(state(RAIL_STATE).getAllKeys().equals(Set.of("attempted","attempt_complete"))&&state(RAIL_STATE).getBoolean("attempted")&&state(RAIL_STATE).getBoolean("attempt_complete"));
        int stationBlocks=0;
        for(int x=198;x<=226;x++)for(int y=69;y<=74;y++)for(int z=-5;z<=5;z++){
            var p=new BlockPos(x,y,z);var wanted=expected(p,on);
            if(!wanted.isAir()&&!p.equals(OUTSIDE))stationBlocks++;
            must(level.hasChunkAt(p)&&level.getBlockState(p).equals(wanted));
            var be=level.getBlockEntity(p);
            if(SIGNS.containsKey(p)){
                must(be instanceof SignBlockEntity);
                var sign=(SignBlockEntity)be;
                for(int i=0;i<4;i++)must(sign.getFrontText().getMessage(i,false).getString().equals(SIGNS.get(p).get(i)));
            }else must(be==null);
        }
        must(stationBlocks==204);
    }
    private Minecart cart(boolean empty){
        must(owner.railId()!=null);var e=level.getEntity(owner.railId());
        must(e instanceof Minecart&&e.getType()==EntityType.MINECART&&e.isAlive()&&(!empty||e.getPassengers().isEmpty())
            &&e.getPassengers().stream().allMatch(p->p instanceof ServerPlayer sp&&level.getServer().getPlayerList().getPlayer(sp.getUUID())==sp)
            &&e.getTags().equals(Set.of(TAG))&&e.getCustomName()!=null&&"Cart du laboratoire".equals(e.getCustomName().getString()));
        List<Entity> tagged=tagged();must(tagged.size()==1&&tagged.get(0)==e);
        must(inside(LANE,e.getBoundingBox())&&Math.abs(e.getZ()-BERTH.z)<0.20&&Math.abs(e.getY()-BERTH.y)<0.45);
        return (Minecart)e;
    }
}
