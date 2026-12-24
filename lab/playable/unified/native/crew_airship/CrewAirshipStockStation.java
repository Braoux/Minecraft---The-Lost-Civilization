package fr.tlc.unified;

import com.google.gson.JsonParser;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;
import net.minecraft.commands.arguments.blocks.BlockStateParser;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.Registries;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.chunk.LevelChunk;
import net.minecraft.world.level.levelgen.FlatLevelSource;
import net.minecraft.world.level.storage.LevelResource;
import net.neoforged.fml.ModList;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LeverBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.SignBlockEntity;
import net.minecraft.world.level.block.entity.SignText;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/** Inactive adapter candidate. Only a future exact disposable common-world owner
 * may invoke it; no event registration, tickets, player access, drive, reset,
 * cross-world import, or alpha mutation. #407 native ready proof uses same stock. */
final class CrewAirshipStockStation {
    static final boolean ACTIVATION=false;
    static final String PLAN_SHA="80b31a84efc0f2f916353a80de0c97b0ecd9f3cdb4bfe995af6d910675fead4d";
    private static final String S="dev.ryanhcode.sable.",LINK="com.simibubi.create.content.redstone.link.", BURNER="dev.eriksonn.aeronautics.content.blocks.hot_air.hot_air_burner.HotAirBurnerBlockEntity";
    private static final BlockPos ANCHOR=new BlockPos(4608,80,40),MIN=ANCHOR.offset(-10,-1,-10),MAX=ANCHOR.offset(10,15,15);
    private static final BlockPos ENTRY=ANCHOR.offset(0,0,14),EXIT=ANCHOR.offset(-2,0,14);
    private static final BlockPos ROOF_DOCK=new BlockPos(0,13,0),ROOF_LEVER=new BlockPos(1,13,0);
    private static final ResourceLocation LINK_ID=ResourceLocation.parse("create:redstone_link");
    private static final int KNOB=91,RPM=256;
    private final ServerLevel level;private final SableLedger ledger;private final Path root,plan,receipt;
    private final Map<BlockPos,BlockState> hull=new LinkedHashMap<>(),quay=new LinkedHashMap<>();
    private final List<List<String>> signs=new ArrayList<>();
    private Object body;private UUID id;private int slot,phase,ticks;private BlockPos plot;private long lastTick=-1;
    private String gate="guard";
    CrewAirshipStockStation(ServerLevel level,Path root,SableLedger ledger){this.level=Objects.requireNonNull(level);this.ledger=Objects.requireNonNull(ledger);this.root=Objects.requireNonNull(root);plan=root.resolve("crew-airship-plan.json");receipt=root.resolve(".crew-airship-stock");}
    String gate(){return gate;}boolean ready(){return phase==6;}boolean begun(){return phase>0;}
    private static void must(boolean v){if(!v)throw new IllegalStateException("crew airship stock guard");}
    private static boolean mod(String id,String expected){return ModList.get().getModContainerById(id).map(m->expected.equals(m.getModInfo().getVersion().toString())).orElse(false);}
    private static String ownerMode(){return System.getProperty("tlc.unified.qa.mode","");}
    private void guard()throws Exception{
        must(ACTIVATION&&level.getServer().isSameThread()&&level.players().isEmpty()&&level.getServer().getPlayerList().getPlayers().isEmpty()&&level.getServer() instanceof DedicatedServer);
        var server=(DedicatedServer)level.getServer();var p=server.getProperties();var ps=server.getPlayerList();
        must(server.overworld()==level&&server.usesAuthentication()&&p.onlineMode&&p.enforceSecureProfile&&p.enforceWhitelist&&ps.isUsingWhitelist()&&ps.getWhiteListNames().length==0&&ps.getOps().getUserList().length==0&&"127.0.0.1".equals(p.serverIp)&&"127.0.0.1".equals(server.getLocalIp())&&!p.enableRcon&&!p.enableQuery&&!p.enableStatus&&!p.enableJmxMonitoring&&"tlc-unified-core".equals(p.levelName)&&p.serverPort==0&&level.getSeed()==5462026L&&"minecraft:overworld".equals(level.dimension().location().toString())&&level.getForcedChunks().isEmpty()&&level.getChunkSource().getGenerator() instanceof FlatLevelSource&&server.getPackRepository().getSelectedIds().contains("file/tlc_unified_closed"));
        must(mod("minecraft","1.21.1")&&mod("neoforge","21.1.268")&&mod("create","6.0.10")&&mod("sable","2.0.6")&&mod("aeronautics_bundled","1.3.3")&&!ModList.get().isLoaded("tlc_atlas")&&!ModList.get().isLoaded("tlc_expedition")&&!ModList.get().isLoaded("sodium"));
        must(mod("create_submarine","3.4.8")&&mod("create_high_seas","0.1.2")&&mod("immersive_aircraft","1.7.0+1.21.1")&&mod("ad_astra","1.16.26")&&mod("resourcefullib","3.0.12")&&mod("resourcefulconfig","3.0.11")&&mod("common_storage_lib","0.0.10"));
        var worlds=new HashSet<String>();for(var w:server.getAllLevels())worlds.add(w.dimension().location().toString());must(worlds.containsAll(Set.of("ad_astra:earth_orbit","ad_astra:glacio","ad_astra:glacio_orbit","ad_astra:mars","ad_astra:mars_orbit","ad_astra:mercury","ad_astra:mercury_orbit","ad_astra:moon","ad_astra:moon_orbit","ad_astra:venus","ad_astra:venus_orbit")));
        must(!level.getGameRules().getBoolean(GameRules.RULE_DOMOBSPAWNING)&&!level.getGameRules().getBoolean(GameRules.RULE_DOFIRETICK));
        String mode=ownerMode(),nonce=System.getProperty("tlc.unified.qa.nonce",""),profile=System.getProperty("tlc.unified.qa.profile","");
        must((mode.equals("seed")||mode.equals("cold"))&&nonce.matches("[0-9a-f]{32}")&&profile.equals("union")&&root.isAbsolute()&&root.normalize().equals(root)&&root.toRealPath().equals(root)&&root.getFileName().toString().equals("tlc-unified-core-"+nonce)&&Path.of("").toRealPath().equals(root));
        Path world=root.resolve("tlc-unified-core"),seal=root.resolve(".tlc-unified-seal");String expected="TLC_UNIFIED_CORE "+mode+" "+nonce+" "+profile+"\n";
        must(world.toRealPath().equals(world)&&server.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize().equals(world)&&Files.isRegularFile(seal,LinkOption.NOFOLLOW_LINKS)&&Files.size(seal)==expected.length()&&Files.readString(seal,StandardCharsets.US_ASCII).equals(expected));
    }
    private void loadedGuard(){must(level.getEntitiesOfClass(net.minecraft.world.entity.Entity.class,new AABB(MIN.getX(),MIN.getY(),MIN.getZ(),MAX.getX()+1,MAX.getY()+1,MAX.getZ()+1)).isEmpty());for(int x=MIN.getX()>>4;x<=MAX.getX()>>4;x++)for(int z=MIN.getZ()>>4;z<=MAX.getZ()>>4;z++)must(level.hasChunkAt(new BlockPos(x<<4,ANCHOR.getY(),z<<4)));}
    private void tickGuard()throws Exception{guard();loadedGuard();long now=level.getGameTime();must(lastTick<0||now==lastTick+1);lastTick=now;}
    private static Object call(Object o,String n)throws ReflectiveOperationException{return GroundWitness.call(o,n);}
    private static Object call(Object o,String n,Class<?> p,Object v)throws ReflectiveOperationException{return o.getClass().getMethod(n,p).invoke(o,v);}
    private static double num(Object o,String n)throws ReflectiveOperationException{double d=((Number)call(o,n)).doubleValue();must(Double.isFinite(d));return d;}
    private static Vec3 vec(Object o)throws ReflectiveOperationException{return new Vec3(num(o,"x"),num(o,"y"),num(o,"z"));}
    private static BlockPos pilot(int side){return new BlockPos(side,1,-5);}private static BlockPos sender(int side){return new BlockPos(side,1,-7);}private static BlockPos receiver(int side){return new BlockPos(side*7,3,-1);}
    private static BlockPos inverter(int side){return new BlockPos(side*7,4,0);}private static BlockPos clutch(int side){return new BlockPos(side*7,5,0);}
    private static ItemStack frequencySecond(int side){return new ItemStack(side<0?Items.BLUE_DYE:Items.RED_DYE);}
    private BlockState decode(String text)throws Exception{var s=BlockStateParser.parseForBlock(level.holderLookup(Registries.BLOCK),text,false).blockState();must(!s.isAir());return s;}
    private void load()throws Exception{
        must(hull.isEmpty()&&quay.isEmpty()&&Files.isRegularFile(plan,LinkOption.NOFOLLOW_LINKS)&&plan.toRealPath().equals(plan)&&Files.size(plan)<100000);
        byte[] raw=Files.readAllBytes(plan);must(HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(raw)).equals(PLAN_SHA));
        var j=JsonParser.parseString(new String(raw,StandardCharsets.UTF_8)).getAsJsonObject();must(j.get("schema").getAsInt()==1&&!j.get("activation").getAsBoolean()&&j.get("station").getAsString().equals("civilair")&&j.get("variant").getAsString().equals("crew-airship"));
        for(var item:j.getAsJsonArray("hull")){var row=item.getAsJsonObject();var p=new BlockPos(row.get("x").getAsInt(),row.get("y").getAsInt(),row.get("z").getAsInt());must(Math.abs(p.getX())<=7&&Math.abs(p.getZ())<=7&&p.getY()>=0&&p.getY()<=13&&hull.put(p,decode(row.get("state").getAsString()))==null);}
        for(var item:j.getAsJsonArray("quay")){var row=item.getAsJsonObject();var p=new BlockPos(row.get("x").getAsInt(),row.get("y").getAsInt(),row.get("z").getAsInt());must(!hull.containsKey(p)&&quay.put(p,decode(row.get("state").getAsString()))==null);}
        for(var sign:j.getAsJsonArray("signs")){List<String> lines=new ArrayList<>();for(var v:sign.getAsJsonArray())lines.add(v.getAsString());must(lines.size()==4);signs.add(List.copyOf(lines));}
        must(hull.size()==698&&quay.size()==11&&signs.size()==2&&j.get("ledger_before").getAsInt()==3&&j.get("ledger_after").getAsInt()==4);
    }
    private void roster(int n)throws Exception{ledger.verify();var c=GroundWitness.container(level);must(c.bodies().size()==n&&c.occupied().cardinality()==n);}
    private void clear(BlockPos p){must(level.hasChunkAt(p)&&level.getBlockState(p).isAir()&&level.getBlockEntity(p)==null);}
    private void place(BlockPos p,BlockState state){clear(p);must(level.setBlockAndUpdate(p,state));}
    private boolean attached(BlockState s){return s.getBlock() instanceof LeverBlock||s.is(Blocks.REDSTONE_TORCH)||LINK_ID.equals(BuiltInRegistries.BLOCK.getKey(s.getBlock()));}
    void begin()throws Exception{
        guard();loadedGuard();must(ownerMode().equals("seed")&&phase==0&&!Files.exists(receipt,LinkOption.NOFOLLOW_LINKS));gate="roster_before";roster(3);gate="plan";load();
        gate="pristine";must(level.getEntitiesOfClass(net.minecraft.world.entity.Entity.class,new AABB(MIN.getX(),MIN.getY(),MIN.getZ(),MAX.getX()+1,MAX.getY()+1,MAX.getZ()+1)).isEmpty());
        for(int x=MIN.getX();x<=MAX.getX();x++)for(int z=MIN.getZ();z<=MAX.getZ();z++)for(int y=MIN.getY();y<=MAX.getY();y++)clear(new BlockPos(x,y,z));
        gate="floor";for(int x=MIN.getX();x<=MAX.getX();x++)for(int z=MIN.getZ();z<=MAX.getZ();z++)place(new BlockPos(x,MIN.getY(),z),Blocks.STONE.defaultBlockState());
        gate="hull";for(var e:hull.entrySet())if(!attached(e.getValue()))place(ANCHOR.offset(e.getKey()),e.getValue());
        for(var e:hull.entrySet())if(attached(e.getValue())){BlockPos p=ANCHOR.offset(e.getKey());must(e.getValue().canSurvive(level,p));place(p,e.getValue());}
        gate="quay";for(var e:quay.entrySet())if(!e.getValue().is(Blocks.OAK_SIGN))place(ANCHOR.offset(e.getKey()),e.getValue());
        for(int i=0;i<2;i++){BlockPos rel=new BlockPos(1,0,12+i),p=ANCHOR.offset(rel);place(p,quay.get(rel));must(level.getBlockEntity(p) instanceof SignBlockEntity);var sign=(SignBlockEntity)level.getBlockEntity(p);SignText t=new SignText();for(int k=0;k<4;k++)t=t.setMessage(k,Component.literal(signs.get(i).get(k)));sign.setText(t,true);sign.setText(t,false);sign.setWaxed(true);sign.setChanged();}
        gate="links_fresh";for(int side:new int[]{-1,1})for(boolean receive:new boolean[]{false,true}){
            var be=level.getBlockEntity(ANCHOR.offset(receive?receiver(side):sender(side)));Object link=liveLink(be);
            if(link==null){var tag=be.saveWithoutMetadata(level.registryAccess());tag.putBoolean("Transmitter",!receive);be.loadWithComponents(tag,level.registryAccess());link=liveLink(be);}must(link!=null&&Boolean.valueOf(receive).equals(call(link,"isListening")));be.setChanged();}
        phase=1;ticks=0;lastTick=-1;
    }
    private Object liveLink(BlockEntity be)throws ReflectiveOperationException{must(be!=null&&be.getClass().getName().equals(LINK+"RedstoneLinkBlockEntity"));var f=be.getClass().getDeclaredField("link");must(f.trySetAccessible());return f.get(be);}
    private void tuneLinks()throws Exception{
        for(int side:new int[]{-1,1})for(boolean receive:new boolean[]{false,true}){
            var be=level.getBlockEntity(ANCHOR.offset(receive?receiver(side):sender(side)));Object l=liveLink(be);must(l!=null&&Boolean.valueOf(receive).equals(call(l,"isListening")));var set=l.getClass().getMethod("setFrequency",boolean.class,ItemStack.class);set.invoke(l,true,new ItemStack(Items.COPPER_INGOT));set.invoke(l,false,frequencySecond(side));be.setChanged();}
    }
    private void neutralLinks(BlockPos center)throws Exception{
        for(int side:new int[]{-1,1}){
            must(!level.getBlockState(center.offset(pilot(side))).getValue(BlockStateProperties.POWERED));
            for(boolean receive:new boolean[]{false,true}){
                BlockPos p=center.offset(receive?receiver(side):sender(side));var be=level.getBlockEntity(p);must(!level.getBlockState(p).getValue(BlockStateProperties.POWERED));Object l=liveLink(be);must(l!=null&&Boolean.valueOf(receive).equals(call(l,"isListening")));Object key=call(l,"getNetworkKey");must(ItemStack.isSameItemSameComponents((ItemStack)call(call(key,"getFirst"),"getStack"),new ItemStack(Items.COPPER_INGOT))&&ItemStack.isSameItemSameComponents((ItemStack)call(call(key,"getSecond"),"getStack"),frequencySecond(side)));must(num(be,receive?"getReceivedSignal":"getSignal")==0);}
            must(level.getBlockState(center.offset(inverter(side))).getValue(BlockStateProperties.LIT)&&level.getBlockState(center.offset(clutch(side))).getValue(BlockStateProperties.POWERED));
        }
    }
    private void tuneMotors()throws Exception{
        for(int x:new int[]{-7,7}){BlockPos p=ANCHOR.offset(x,5,1);var b=level.getBlockEntity(p);must(b!=null&&b.getClass().getName().equals("com.simibubi.create.content.kinetics.motor.CreativeMotorBlockEntity")&&level.getBlockState(p).getValue(BlockStateProperties.FACING)==Direction.NORTH);Object k=b.getClass().getField("generatedSpeed").get(b);call(k,"setValue",int.class,RPM);must(num(k,"getValue")==RPM&&num(b,"getGeneratedSpeed")==-RPM);}
    }
    private Object heatKnob(BlockEntity b)throws Exception{must(b!=null&&b.getClass().getName().equals(BURNER));Object k=null;for(Object o:(Collection<?>)call(b,"getAllBehaviours"))if(o.getClass().getName().equals("dev.eriksonn.aeronautics.content.blocks.hot_air.hot_air_burner.HotAirBurnerValueBehaviour")){must(k==null);k=o;}must(k!=null);return k;}
    private void assemble()throws Exception{
        roster(3);neutralLinks(ANCHOR);tuneMotors();
        var a=Class.forName(S+"companion.math.BoundingBox3i").getConstructor(int.class,int.class,int.class,int.class,int.class,int.class).newInstance(ANCHOR.getX()-7,ANCHOR.getY(),ANCHOR.getZ()-7,ANCHOR.getX()+7,ANCHOR.getY()+13,ANCHOR.getZ()+7);
        body=Class.forName(S+"api.SubLevelAssemblyHelper").getMethod("assembleBlocks",ServerLevel.class,BlockPos.class,Iterable.class,Class.forName(S+"companion.math.BoundingBox3ic")).invoke(null,level,ANCHOR,hull.keySet().stream().map(ANCHOR::offset).toList(),a);
        must(body!=null&&body.getClass().getName().equals(S+"sublevel.ServerSubLevel"));id=(UUID)call(body,"getUniqueId");slot=ledger.register(body);roster(4);bindBody();
        for(BlockPos b:hull.keySet())must(level.getBlockState(ANCHOR.offset(b)).isAir());
    }
    private void bindBody()throws Exception{Object current=ledger.body(id);must(body==null||body==current);body=current;plot=(BlockPos)call(call(body,"getPlot"),"getCenterBlock");must(!plot.equals(ANCHOR)&&id.equals(call(body,"getUniqueId"))&&!Boolean.TRUE.equals(call(body,"isRemoved")));}
    private void setHeat()throws Exception{for(int z:new int[]{-3,3}){var b=level.getBlockEntity(plot.offset(0,5,z));Object k=heatKnob(b);must(!level.getBlockState(plot.offset(0,4,z)).getValue(BlockStateProperties.POWERED)&&num(b,"getSignalStrength")==0);call(k,"setValue",int.class,KNOB);must(num(k,"getValue")==KNOB);b.setChanged();}}
    void tickSeed()throws Exception{
        tickGuard();must(phase>=1&&phase<=4);++ticks;
        if(phase==1&&ticks==40){gate="tune";tuneLinks();phase=2;ticks=0;}
        else if(phase==2&&ticks==40){gate="assemble";assemble();phase=3;ticks=0;}
        else if(phase==3&&ticks==40){gate="heat_preset";setHeat();phase=4;ticks=0;}
        else if(phase==4&&ticks>=40){gate="idle";readback();if(ticks==79){gate="receipt";Files.writeString(receipt,id+" "+slot+" "+KNOB+"\n",StandardCharsets.US_ASCII,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS);phase=6;}}
    }
    void cold()throws Exception{
        guard();must(ownerMode().equals("cold")&&phase==0&&Files.isRegularFile(receipt,LinkOption.NOFOLLOW_LINKS)&&receipt.toRealPath().equals(receipt)&&Files.size(receipt)<128);gate="cold_receipt";load();String raw=Files.readString(receipt,StandardCharsets.US_ASCII);String[] p=raw.stripTrailing().split(" ",-1);must(p.length==3&&p[1].matches("0|[1-9][0-9]{0,6}")&&p[2].equals(Integer.toString(KNOB)));id=UUID.fromString(p[0]);slot=Integer.parseInt(p[1]);must(slot>=0&&slot<1048576&&raw.equals(id+" "+slot+" "+KNOB+"\n"));ledger.bind(id,slot);phase=5;ticks=0;lastTick=-1;
    }
    void tickCold()throws Exception{tickGuard();must(phase==5);gate="cold_readback";readback();if(++ticks==40)phase=6;}
    void verify()throws Exception{guard();loadedGuard();must(ready());gate="final_readback";readback();}
    private Vec3 transform(Vec3 p)throws Exception{return (Vec3)call(call(body,"logicalPose"),"transformPosition",Vec3.class,p);}
    private void readback()throws Exception{
        roster(4);bindBody();neutralLinks(plot);must(!level.getBlockState(plot.offset(ROOF_LEVER)).getValue(BlockStateProperties.POWERED));var dock=level.getBlockState(plot.offset(ROOF_DOCK));must(!dock.getValue(BlockStateProperties.POWERED)&&!dock.getValue(BlockStateProperties.EXTENDED));
        for(var e:hull.entrySet()){
            must(level.getBlockState(ANCHOR.offset(e.getKey())).isAir()&&level.getBlockEntity(ANCHOR.offset(e.getKey()))==null);
            // Ready stock has no mutable signal switched; full exact state readback.
            must(level.getBlockState(plot.offset(e.getKey())).equals(e.getValue()));
        }
        for(var e:quay.entrySet())must(level.getBlockState(ANCHOR.offset(e.getKey())).equals(e.getValue()));
        for(int i=0;i<2;i++){var be=level.getBlockEntity(ANCHOR.offset(1,0,12+i));must(be instanceof SignBlockEntity);var sign=(SignBlockEntity)be;must(sign.isWaxed());for(int j=0;j<4;j++)must(sign.getFrontText().getMessage(j,false).getString().equals(signs.get(i).get(j))&&sign.getBackText().getMessage(j,false).getString().equals(signs.get(i).get(j)));}
        // Exclusivity, not just expected cells: fixed source volume has floor and
        // eleven quay blocks only; mapped padded hull volume has exactly the stock.
        for(int x=MIN.getX();x<=MAX.getX();x++)for(int z=MIN.getZ();z<=MAX.getZ();z++)for(int y=MIN.getY();y<=MAX.getY();y++){
            BlockPos p=new BlockPos(x,y,z),rel=p.subtract(ANCHOR);BlockState expected=y==MIN.getY()?Blocks.STONE.defaultBlockState():quay.get(rel);
            if(expected==null)must(level.getBlockState(p).isAir()&&level.getBlockEntity(p)==null);else must(level.getBlockState(p).equals(expected));
        }
        // Exact Sable plot ownership, including padded +8 border. A null holder
        // in an owned plot is unallocated, not an invitation to load a chunk.
        var ownerPlot=call(body,"getPlot");must(call(ownerPlot,"getSubLevel")==body&&plot.equals(call(ownerPlot,"getCenterBlock")));
        Map<ChunkPos,LevelChunk> chunks=new HashMap<>();Set<ChunkPos> absent=new HashSet<>();
        for(int x=-8;x<=8;x++)for(int z=-8;z<=8;z++){
            ChunkPos global=new ChunkPos(plot.offset(x,0,z));if(chunks.containsKey(global)||absent.contains(global))continue;
            must(Boolean.TRUE.equals(call(ownerPlot,"contains",ChunkPos.class,global)));
            ChunkPos local=(ChunkPos)call(ownerPlot,"toLocal",ChunkPos.class,global);Object holder=call(ownerPlot,"getChunkHolder",ChunkPos.class,local);Object chunk=call(ownerPlot,"getChunk",ChunkPos.class,local);
            if(holder==null){must(chunk==null);absent.add(global);continue;}
            must(chunk instanceof LevelChunk&&((LevelChunk)chunk).getPos().equals(global)&&((LevelChunk)chunk).getLevel()==level);chunks.put(global,(LevelChunk)chunk);
        }
        must(chunks.containsKey(new ChunkPos(plot)));
        must(level.getEntitiesOfClass(net.minecraft.world.entity.Entity.class,new AABB(plot.getX()-8,plot.getY()-1,plot.getZ()-8,plot.getX()+9,plot.getY()+15,plot.getZ()+9)).isEmpty());
        for(int x=-8;x<=8;x++)for(int z=-8;z<=8;z++)for(int y=-1;y<=14;y++){
            BlockPos rel=new BlockPos(x,y,z),p=plot.offset(rel);ChunkPos key=new ChunkPos(p);LevelChunk chunk=chunks.get(key);
            if(chunk==null){must(absent.contains(key)&&!hull.containsKey(rel));continue;}
            if(!hull.containsKey(rel))must(chunk.getBlockState(p).isAir()&&chunk.getBlockEntity(p,LevelChunk.EntityCreationType.CHECK)==null);
            else must(chunk.getBlockState(p).equals(hull.get(rel)));
        }
        for(BlockPos p:List.of(ENTRY,EXIT))must(level.getBlockState(p.below()).is(Blocks.STONE)&&level.getBlockState(p).isAir()&&level.getBlockState(p.above()).isAir());
        for(int x:new int[]{-7,7}){var motor=level.getBlockEntity(plot.offset(x,5,1));var prop=level.getBlockEntity(plot.offset(x,5,-1));must(motor!=null&&motor.getClass().getName().equals("com.simibubi.create.content.kinetics.motor.CreativeMotorBlockEntity")&&num(motor,"getGeneratedSpeed")==-RPM&&num(motor.getClass().getField("generatedSpeed").get(motor),"getValue")==RPM);must(prop!=null&&prop.getClass().getName().equals("dev.eriksonn.aeronautics.content.blocks.propeller.small.wooden.WoodenPropellerBlockEntity")&&Boolean.FALSE.equals(call(prop,"isActive"))&&num(prop,"getSpeed")==0&&num(prop,"getThrust")==0&&num(prop,"getScaledThrust")==0&&num(prop,"getAirflow")==0&&prop.getClass().getField("rotationSpeed").getFloat(prop)==0);}
        for(int z:new int[]{-3,3}){must(!level.getBlockState(plot.offset(0,4,z)).getValue(BlockStateProperties.POWERED));var b=level.getBlockEntity(plot.offset(0,5,z));must(num(heatKnob(b),"getValue")==KNOB&&num(b,"getSignalStrength")==0&&num(b,"getGasOutput")==0);Object balloon=call(b,"getBalloon");if(balloon!=null)must(num(balloon,"getTotalFilledVolume")<=.01&&num(balloon,"getTotalLift")<=.01);}
        for(int x:new int[]{-7,8})for(int y:new int[]{0,14})for(int z:new int[]{-7,8}){Vec3 in=new Vec3(plot.getX()+x,plot.getY()+y,plot.getZ()+z),want=new Vec3(ANCHOR.getX()+x,ANCHOR.getY()+y,ANCHOR.getZ()+z);must(transform(in).distanceTo(want)<=.005);}
        Class<?> hc=Class.forName(S+"api.physics.handle.RigidBodyHandle"),vc=Class.forName("org.joml.Vector3d");Object h=hc.getMethod("of",Class.forName(S+"sublevel.ServerSubLevel")).invoke(null,body);must(h!=null&&Boolean.TRUE.equals(call(h,"isValid")));Vec3 v=vec(call(h,"getLinearVelocity",vc,vc.getConstructor().newInstance()));must(Math.hypot(v.x,v.z)<=.05&&Math.abs(v.y)<=.05&&vec(call(h,"getAngularVelocity",vc,vc.getConstructor().newInstance())).length()<=.01);
    }
}
