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

@Mod("tlc_campaign_conditional_proof")
public final class CampaignConditionalRuntimeProof {
    private static final String P="tlc.qa.campaign259.", WORLD="tlc-campaign-259-fixture";
    private static final long SEED=424259L;
    private static final String A="fact-alpha", B="fact-beta", C="fact-common", F="fact-result";
    private static final String EVENT="event-demo", EFFECT="effect-block";
    private static UUID id(long n){return new UUID(0x544c432d32353900L,n);}
    private static final UUID SCOPE=id(1);
    private static final Catalog CAT=new Catalog(1,Set.of(A,B,C),Set.of(EFFECT),
        Map.of(EVENT,new Rule(EVENT,EFFECT,1,List.of(List.of(A,C),List.of(B,C)),Set.of(F))));
    private static final Witnessed WA=new Witnessed(SCOPE,A,id(2)), WB=new Witnessed(SCOPE,B,id(3)),
        WC=new Witnessed(SCOPE,C,id(4));
    private static final Requested REQ=new Requested(SCOPE,id(5),EVENT,0);
    private static final Proposal PROPOSAL=new Proposal(SCOPE,REQ,EFFECT);
    private static final Settled RECEIPT=new Settled(PROPOSAL,EffectWitness.VERIFIED_EFFECT,id(6));
    private static final Snapshot EXPECTED=new Snapshot(SCHEMA,CAT.revision(),CAT.identity(),SCOPE,List.of(WA,WC,REQ,RECEIPT));
    private static final BlockState EMPTY=Blocks.AIR.defaultBlockState(), EFFECT_STATE=Blocks.COPPER_BLOCK.defaultBlockState(),
        ALPHA=Blocks.IRON_BLOCK.defaultBlockState(), BETA=Blocks.GOLD_BLOCK.defaultBlockState(),
        COMMON=Blocks.DIAMOND_BLOCK.defaultBlockState(), CONTROL=Blocks.EMERALD_BLOCK.defaultBlockState();
    private boolean entered;

    public CampaignConditionalRuntimeProof(){
        if(System.getProperty(P+"mode")!=null)NeoForge.EVENT_BUS.addListener(this::started);
    }
    private static void must(boolean condition){if(!condition)throw new IllegalStateException("259 proof guard");}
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
        must(Set.of("stage","clone").contains(mode)&&s.isSameThread());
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
            &&dir.getFileName()!=null&&dir.getFileName().toString().equals("tlc-campaign-259-fixture-"+nonce));
        Path mark=dir.resolve(".tlc-259-proof"), selected=dir.resolve(WORLD);
        byte[] expected=("TLC_CAMPAIGN_259_V1\n"+nonce+"\n"+mode+"\n").getBytes(StandardCharsets.US_ASCII);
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
        if(!(event.getServer() instanceof DedicatedServer s)){System.out.println("TLC_259 REFUSED");return;}
        Path root;
        try{root=guard(s,mode);}
        catch(IOException|RuntimeException ex){System.out.println("TLC_259 REFUSED");return;}
        try{
            ServerLevel level=s.overworld();Layout l=fixture(level);
            Path dir=root.resolve("checkpoint"), anchor=root.resolve("layout-anchor");
            var owner=Files.getOwner(root,LinkOption.NOFOLLOW_LINKS);
            var store=new CampaignSnapshotStore(dir,owner,CAT,SCOPE);
            byte[] anchored=scope(l).getBytes(StandardCharsets.US_ASCII);
            if("stage".equals(mode)){
                must(store.load().isEmpty());
                stage(level,l,store,anchor,anchored);
                must(s.saveEverything(true,true,true));IOUtilities.waitUntilIOWorkerComplete();
                System.out.println("TLC_259 PASS_STAGE branches=2 effects=1 settled=1");
            } else {
                readExact(anchor,anchored);
                cloneProof(level,l,store);
                System.out.println("TLC_259 PASS_CLONE effects=0 receipt=1 digest_unchanged=1");
            }
        }catch(IOException|RuntimeException ex){System.out.println("TLC_259 FAILED");}
        finally{s.halt(false);}
    }

    private static void stage(ServerLevel level,Layout l,CampaignSnapshotStore store,Path anchor,byte[] anchored)throws IOException{
        for(var p:List.of(l.a(),l.b(),l.c(),l.control(),l.target()))must(same(level,p,EMPTY)&&level.getBlockEntity(p)==null);
        // Temporary synthetic witness setup, expressly separate from the one requested effect.
        must(level.setBlock(l.a(),ALPHA,3)&&level.setBlock(l.b(),BETA,3)
            &&level.setBlock(l.c(),COMMON,3)&&level.setBlock(l.control(),CONTROL,3));
        sameAll(level,l);
        Files.write(anchor,anchored,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS);

        var missingCommon=new CampaignFacts(SCOPE,CAT);
        must(same(level,l.a(),ALPHA)&&same(level,l.b(),BETA));
        must(missingCommon.admitPositive(WA)==Result.APPLIED&&missingCommon.admitPositive(WB)==Result.APPLIED
            &&missingCommon.request(REQ)==Result.NOT_ELIGIBLE&&missingCommon.pending().isEmpty());
        var beta=new CampaignFacts(SCOPE,CAT);
        must(same(level,l.c(),COMMON));
        must(beta.admitPositive(WC)==Result.APPLIED&&beta.request(REQ)==Result.NOT_ELIGIBLE
            &&beta.admitPositive(WB)==Result.APPLIED&&beta.request(REQ)==Result.PROPOSED
            &&beta.pending().equals(List.of(PROPOSAL))&&same(level,l.target(),EMPTY)&&store.load().isEmpty());

        // Only this scoped maintenance path may dispatch. The beta proof was eligibility only.
        var alpha=new CampaignFacts(SCOPE,CAT);
        must(same(level,l.a(),ALPHA)&&same(level,l.c(),COMMON)&&same(level,l.target(),EMPTY));
        must(alpha.admitPositive(WA)==Result.APPLIED&&alpha.admitPositive(WC)==Result.APPLIED
            &&alpha.request(REQ)==Result.PROPOSED&&alpha.pending().equals(List.of(PROPOSAL))
            &&!alpha.positiveFacts().contains(F));
        var pending=store.save(Optional.empty(),alpha.snapshot());
        must(store.load().orElseThrow().equals(pending)
            &&CampaignFacts.restore(CAT,SCOPE,pending.snapshot()).pending().equals(List.of(PROPOSAL)));
        sameAll(level,l);
        must(same(level,l.target(),EMPTY)&&level.getBlockEntity(l.target())==null&&level.players().isEmpty());
        // Exactly one irreversible-by-this-proof attempt. Failure or ambiguity = stop; no replay/repair.
        must(level.setBlock(l.target(),EFFECT_STATE,3));

        // Independently read physical target and independent unchanged control BEFORE settlement.
        sameAll(level,l);
        must(same(level,l.target(),EFFECT_STATE)&&level.getBlockEntity(l.target())==null);
        must(alpha.settle(RECEIPT)==Result.APPLIED&&alpha.snapshot().equals(EXPECTED)
            &&alpha.pending().isEmpty()&&alpha.positiveFacts().contains(F));
        var done=store.save(Optional.of(pending.digest()),alpha.snapshot());
        must(done.snapshot().equals(EXPECTED)&&store.load().orElseThrow().equals(done));
    }

    private static void cloneProof(ServerLevel level,Layout l,CampaignSnapshotStore store)throws IOException{
        sameAll(level,l);
        must(same(level,l.target(),EFFECT_STATE)&&level.getBlockEntity(l.target())==null&&level.players().isEmpty());
        var stored=store.load().orElseThrow();
        must(stored.snapshot().equals(EXPECTED));
        var book=CampaignFacts.restore(CAT,SCOPE,stored.snapshot());
        must(book.pending().isEmpty()&&book.positiveFacts().equals(Set.of(A,C,F))
            &&book.request(REQ)==Result.REPLAY&&book.settle(RECEIPT)==Result.REPLAY
            &&book.snapshot().equals(EXPECTED)&&store.load().orElseThrow().equals(stored));
        // No setBlock or save/cas is called on this branch.
        sameAll(level,l);must(same(level,l.target(),EFFECT_STATE));
    }
}
