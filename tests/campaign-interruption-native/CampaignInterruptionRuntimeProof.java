package fr.tlc.proof;

import fr.tlc.expedition.core.CampaignFacts;
import fr.tlc.expedition.core.CampaignSnapshotStore;
import static fr.tlc.expedition.core.CampaignFacts.*;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.NoiseBasedChunkGenerator;
import net.minecraft.world.level.storage.LevelResource;
import net.neoforged.fml.common.Mod;
import net.neoforged.fml.ModList;
import net.neoforged.neoforge.common.IOUtilities;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.server.ServerStartedEvent;

@Mod("tlc_campaign_interruption_proof")
public final class CampaignInterruptionRuntimeProof {
    private static final String P="tlc.qa.campaign268.", WORLD="tlc-campaign-268-fixture";
    private static final long SEED=424268L;
    private static final String A="fact-alpha", B="fact-beta", C="fact-common", F="fact-result";
    private static final String EVENT="event-demo", EFFECT="effect-block";
    private static UUID id(long n){return new UUID(0x544c432d32363800L,n);}
    private static final UUID SCOPE=id(1);
    private static final Catalog CAT=new Catalog(1,Set.of(A,B,C),Set.of(EFFECT),
        Map.of(EVENT,new Rule(EVENT,EFFECT,1,List.of(List.of(A,C),List.of(B,C)),Set.of(F))));
    private static final Witnessed WA=new Witnessed(SCOPE,A,id(2)), WB=new Witnessed(SCOPE,B,id(3)),
        WC=new Witnessed(SCOPE,C,id(4));
    private static final Requested REQ=new Requested(SCOPE,id(5),EVENT,0);
    private static final Proposal PROPOSAL=new Proposal(SCOPE,REQ,EFFECT);
    private static final Requested NEW_REQ=new Requested(SCOPE,id(7),EVENT,0);
    private static final Snapshot PENDING=new Snapshot(SCHEMA,CAT.revision(),CAT.identity(),SCOPE,List.of(WA,WC,REQ));
    private static final BlockState EMPTY=Blocks.AIR.defaultBlockState(), EFFECT_STATE=Blocks.COPPER_BLOCK.defaultBlockState(),
        ALPHA=Blocks.IRON_BLOCK.defaultBlockState(), BETA=Blocks.GOLD_BLOCK.defaultBlockState(),
        COMMON=Blocks.DIAMOND_BLOCK.defaultBlockState(), CONTROL=Blocks.EMERALD_BLOCK.defaultBlockState(), CONFLICT=Blocks.STONE.defaultBlockState();
    private boolean entered;

    public CampaignInterruptionRuntimeProof(){
        if(System.getProperty(P+"mode")!=null)NeoForge.EVENT_BUS.addListener(this::started);
    }
    private static void must(boolean condition){if(!condition)throw new IllegalStateException("268 proof guard");}
    private static boolean same(ServerLevel l,BlockPos p,BlockState s){return l.getBlockState(p).equals(s);}
    private static void sameAll(ServerLevel l,Layout f) {
        must(same(l,f.a(),ALPHA)&&same(l,f.b(),BETA)&&same(l,f.c(),COMMON)&&same(l,f.control(),CONTROL));
    }
    private record Layout(BlockPos a,BlockPos b,BlockPos c,BlockPos control,BlockPos target) {}
    private static Layout fixture(ServerLevel level) {
        var spawn=new ChunkPos(level.getSharedSpawnPos());
        must(level.getChunkSource().getChunkNow(spawn.x,spawn.z)!=null);
        var base=new BlockPos(spawn.getMinBlockX()+4,250,spawn.getMinBlockZ()+4);
        must(level.isInWorldBounds(base)&&level.isInWorldBounds(base.offset(4,0,0)));
        return new Layout(base,base.offset(1,0,0),base.offset(2,0,0),base.offset(3,0,0),base.offset(4,0,0));
    }
    private static String scope(Layout l){
        return l.a().getX()+"\n"+l.a().getY()+"\n"+l.a().getZ()+"\n";
    }

    private static Path guard(DedicatedServer s,String mode)throws IOException{
        must(Set.of("stage-none","stage-effect","stage-ambiguous","clone-none","clone-effect","clone-ambiguous").contains(mode)&&s.isSameThread());
        must(mod("minecraft","1.21.1")&&mod("neoforge","21.1.268")&&mod("create","6.0.10")
            &&mod("sable","2.0.6")&&mod("aeronautics_bundled","1.3.3"));
        var props=s.getProperties();var players=s.getPlayerList();var world=s.overworld();
        must(WORLD.equals(props.levelName)&&"127.0.0.1".equals(props.serverIp)&&"127.0.0.1".equals(s.getLocalIp())
            &&props.serverPort==0&&!props.enableRcon&&!props.enableQuery&&props.enforceWhitelist
            &&s.usesAuthentication()&&players.isUsingWhitelist()&&players.getPlayerCount()==0
            &&players.getWhiteListNames().length==0&&players.getOps().getUserList().length==0
            &&world.getSeed()==SEED&&world.getForcedChunks().isEmpty()
            &&"minecraft:overworld".equals(world.dimension().location().toString()));
        must(world.getChunkSource().getGenerator() instanceof NoiseBasedChunkGenerator gen
            &&gen.generatorSettings().unwrapKey().orElseThrow().location().toString().equals("minecraft:overworld"));
        String nonce=System.getProperty(P+"nonce",""),value=System.getProperty(P+"root","");
        must(nonce.matches("[0-9a-f]{32}")&&!value.isEmpty()&&value.length()<=1024);
        Path dir=Path.of(value);
        must(dir.isAbsolute()&&dir.normalize().equals(dir)&&dir.toRealPath().equals(dir)
            &&dir.getFileName()!=null&&dir.getFileName().toString().equals("tlc-campaign-268-fixture-"+nonce));
        Path mark=dir.resolve(".tlc-268-proof"), selected=dir.resolve(WORLD);
        byte[] expected=("TLC_CAMPAIGN_268_V1\n"+nonce+"\n"+mode+"\n").getBytes(StandardCharsets.US_ASCII);
        readExact(mark,expected);
        must(s.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize().equals(selected)
            &&selected.toRealPath().equals(selected));
        return dir;
    }
    private static boolean mod(String id,String expected){
        return ModList.get().getModContainerById(id).map(m -> expected.equals(m.getModInfo().getVersion().toString())).orElse(false);
    }

    private static void readExact(Path path,byte[] bytes)throws IOException{
        must(Files.isRegularFile(path,LinkOption.NOFOLLOW_LINKS));
        try(var in=Files.newInputStream(path,LinkOption.NOFOLLOW_LINKS)){
            must(Arrays.equals(bytes,in.readNBytes(bytes.length+1)));
        }
    }

    private void started(ServerStartedEvent event){
        if(entered)return;
        entered=true;
        String mode=System.getProperty(P+"mode","");
        if(!(event.getServer() instanceof DedicatedServer s)){System.out.println("TLC_268 REFUSED");return;}
        Path root;
        try{root=guard(s,mode);}
        catch(IOException|RuntimeException ex){System.out.println("TLC_268 REFUSED");return;}
        try{
            ServerLevel level=s.overworld();Layout l=fixture(level);
            Path dir=root.resolve("checkpoint"), anchor=root.resolve("layout-anchor");
            var owner=Files.getOwner(root,LinkOption.NOFOLLOW_LINKS);
            var store=new CampaignSnapshotStore(dir,owner,CAT,SCOPE);
            byte[] anchored=scope(l).getBytes(StandardCharsets.US_ASCII);
            if(mode.startsWith("stage-")){
                must(store.load().isEmpty());
                stage(s,level,l,store,anchor,anchored,mode);
                throw new IllegalStateException("halt returned");
            } else {
                readExact(anchor,anchored);
                cloneProof(level,l,store,mode);
            }
        }catch(IOException|RuntimeException ex){System.out.println("TLC_268 FAILED");}
        finally{s.halt(false);}
    }

    private static void saved(DedicatedServer s){
        must(s.saveEverything(true,true,true));IOUtilities.waitUntilIOWorkerComplete();
    }

    private static void stage(DedicatedServer s,ServerLevel level,Layout l,CampaignSnapshotStore store,Path anchor,byte[] anchored,String mode)throws IOException{
        for(var p:List.of(l.a(),l.b(),l.c(),l.control(),l.target()))must(same(level,p,EMPTY)&&level.getBlockEntity(p)==null);
        // Fixture setup only. Persist all witnesses and the original target before requesting.
        must(level.setBlock(l.a(),ALPHA,3)&&level.setBlock(l.b(),BETA,3)
            &&level.setBlock(l.c(),COMMON,3)&&level.setBlock(l.control(),CONTROL,3));
        sameAll(level,l);
        Files.write(anchor,anchored,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS);
        try(var channel=java.nio.channels.FileChannel.open(anchor,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS)){channel.force(true);}
        saved(s);
        var book=new CampaignFacts(SCOPE,CAT);
        must(book.admitPositive(WA)==Result.APPLIED&&book.admitPositive(WC)==Result.APPLIED
            &&book.request(REQ)==Result.PROPOSED&&book.snapshot().equals(PENDING)
            &&book.pending().equals(List.of(PROPOSAL)));
        var pending=store.save(Optional.empty(),book.snapshot());
        must(store.load().orElseThrow().equals(pending)
            &&CampaignFacts.restore(CAT,SCOPE,pending.snapshot()).pending().equals(List.of(PROPOSAL)));
        sameAll(level,l);must(same(level,l.target(),EMPTY)&&level.getBlockEntity(l.target())==null&&level.players().isEmpty());
        if(mode.equals("stage-effect")){
            // Exactly one admitted dispatch. No settlement occurs on any stage branch.
            must(level.setBlock(l.target(),EFFECT_STATE,3));
            saved(s);
        } else if(mode.equals("stage-ambiguous")){
            // Intentional synthetic interference, not the requested effect.
            must(level.setBlock(l.target(),CONFLICT,3));
            saved(s);
        }
        sameAll(level,l);
        must(level.getBlockEntity(l.target())==null
            &&same(level,l.target(),switch(mode){case "stage-effect" -> EFFECT_STATE;case "stage-ambiguous" -> CONFLICT;default -> EMPTY;})
            &&store.load().orElseThrow().equals(pending));
        System.out.println("TLC_268 HALT_"+mode.substring(6).toUpperCase(Locale.ROOT)+" pending=1 settlement=0");
        System.out.flush();
        // Abrupt JVM termination: no shutdown hooks, no final Minecraft shutdown save.
        // This is an interruption at a deliberately flushed boundary, not a power-loss test.
        Runtime.getRuntime().halt(77);
    }

    private static EffectWitness classify(ServerLevel level,Layout l){
        if(!same(level,l.a(),ALPHA)||!same(level,l.b(),BETA)||!same(level,l.c(),COMMON)
            ||!same(level,l.control(),CONTROL)||level.getBlockEntity(l.target())!=null)
            return EffectWitness.UNKNOWN;
        if(same(level,l.target(),EMPTY))return EffectWitness.VERIFIED_NO_EFFECT;
        if(same(level,l.target(),EFFECT_STATE))return EffectWitness.VERIFIED_EFFECT;
        return EffectWitness.UNKNOWN;
    }

    private static void cloneProof(ServerLevel level,Layout l,CampaignSnapshotStore store,String mode)throws IOException{
        must(level.players().isEmpty());
        var stored=store.load().orElseThrow();
        must(stored.snapshot().equals(PENDING));
        var book=CampaignFacts.restore(CAT,SCOPE,stored.snapshot());
        must(book.pending().equals(List.of(PROPOSAL))&&book.positiveFacts().equals(Set.of(A,C))
            &&book.request(REQ)==Result.REPLAY&&book.request(NEW_REQ)==Result.OCCUPIED
            &&book.snapshot().equals(PENDING));
        // The outcome is computed from physical evidence, never inferred from mode or saved ledger.
        var outcome=classify(level,l);
        must(outcome==switch(mode){case "clone-effect" -> EffectWitness.VERIFIED_EFFECT;
            case "clone-none" -> EffectWitness.VERIFIED_NO_EFFECT;default -> EffectWitness.UNKNOWN;});
        if(outcome==EffectWitness.UNKNOWN){
            sameAll(level,l);must(same(level,l.target(),CONFLICT)&&level.getBlockEntity(l.target())==null);
            must(book.settle(new Settled(PROPOSAL,outcome,null))==Result.UNCERTAIN
                &&book.pending().equals(List.of(PROPOSAL))&&book.snapshot().equals(PENDING)
                &&book.request(NEW_REQ)==Result.OCCUPIED&&store.load().orElseThrow().equals(stored));
            System.out.println("TLC_268 PASS_AMBIGUOUS pending=1 effects=0 grant=0");
            return;
        }
        var receipt=new Settled(PROPOSAL,outcome,id(6));
        must(book.settle(receipt)==Result.APPLIED&&book.pending().isEmpty()
            &&book.request(REQ)==Result.REPLAY&&book.settle(receipt)==Result.REPLAY);
        boolean witnessed=outcome==EffectWitness.VERIFIED_EFFECT;
        must(book.positiveFacts().equals(witnessed?Set.of(A,C,F):Set.of(A,C)));
        var committed=store.save(Optional.of(stored.digest()),book.snapshot());
        must(!committed.digest().equals(stored.digest())&&store.load().orElseThrow().equals(committed));
        var replay=CampaignFacts.restore(CAT,SCOPE,committed.snapshot());
        must(replay.request(REQ)==Result.REPLAY&&replay.settle(receipt)==Result.REPLAY);
        // Explicit new request, tested in a separate in-memory copy, cannot dispatch anything.
        must(replay.request(NEW_REQ)==(witnessed?Result.OCCUPIED:Result.PROPOSED));
        if(!witnessed)must(replay.pending().equals(List.of(new Proposal(SCOPE,NEW_REQ,EFFECT))));
        must(store.load().orElseThrow().equals(committed)&&classify(level,l)==outcome);
        System.out.println(witnessed?"TLC_268 PASS_EFFECT pending=0 effects=0 grant=1":
            "TLC_268 PASS_NONE pending=0 effects=0 grant=0 new_explicit=1");
    }
}
