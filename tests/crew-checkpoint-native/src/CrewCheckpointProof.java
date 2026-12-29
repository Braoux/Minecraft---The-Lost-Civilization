package fr.tlc.crewproof;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.Arrays;
import java.util.Set;
import java.util.UUID;
import fr.tlc.expedition.core.CrewVoyageRoles;
import fr.tlc.expedition.core.CrewVoyageCheckpointCodec;
import fr.tlc.expedition.core.CrewVoyageSavedData;
import static fr.tlc.expedition.core.CrewVoyageRoles.*;
import net.minecraft.nbt.*;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.world.level.storage.LevelResource;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.Mod;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.common.IOUtilities;
import net.neoforged.neoforge.event.server.ServerStartedEvent;

@Mod("tlc_crew_checkpoint_proof")
@EventBusSubscriber(modid="tlc_crew_checkpoint_proof")
public final class CrewCheckpointProof {
    private static final String WORLD="tlc-crew-proof-world", MARKER=".tlc-crew-proof";
    private static final long SEED=424244L;
    private static final int COMPRESSED_LIMIT=131072;
    private static final long NBT_LIMIT=4_194_304L;
    private static final UUID[] ACTORS={id(1),id(2),id(3),id(4)};
    private static final Set<UUID> CREW=Set.of(ACTORS);
    private static final CrewVoyageCheckpointCodec.Scope SCOPE=
        new CrewVoyageCheckpointCodec.Scope(id(50),id(51),id(52));
    private static boolean entered;
    private static UUID id(long n){return new UUID(0x55,n);}
    private static void must(boolean yes){if(!yes)throw new IllegalStateException("crew proof refused");}
    private static Fence f(CrewVoyageRoles v){return v.snapshot().fence();}
    public CrewCheckpointProof(){}

    @SubscribeEvent
    public static void onStarted(ServerStartedEvent event){
        String mode=System.getProperty("tlc.qa.crew.mode");
        if(mode==null||entered)return;
        entered=true;
        if(!(event.getServer() instanceof DedicatedServer server)){
            System.out.println("TLC_CREW_NATIVE_REFUSED stage=server");return;
        }
        try{
            Path world=guard(server,mode);
            run(server,world,mode);
            System.out.println("TLC_CREW_NATIVE_"+mode.toUpperCase(java.util.Locale.ROOT)+"_PASS synthetic_model=1 players=0");
            // Runner checks the real local listener and requests ordinary stop.
        }catch(IOException|RuntimeException e){
            System.out.println("TLC_CREW_NATIVE_REFUSED stage=proof cause="+(e instanceof IOException?"IO":"GUARD"));
        }
    }

    private static Path guard(DedicatedServer server,String mode)throws IOException{
        must(Set.of("write","read","corrupt").contains(mode)&&server.isSameThread());
        var props=server.getProperties();var players=server.getPlayerList();
        must(WORLD.equals(props.levelName)&&"127.0.0.1".equals(props.serverIp)
            &&"127.0.0.1".equals(server.getLocalIp())&&props.serverPort>0
            &&!props.enableRcon&&!props.enableQuery&&props.enforceWhitelist
            &&server.usesAuthentication()&&players.isUsingWhitelist()&&players.getPlayers().isEmpty()
            &&players.getWhiteListNames().length==0&&players.getOps().getUserList().length==0
            &&server.overworld().getSeed()==SEED);
        String nonce=System.getProperty("tlc.qa.crew.nonce","");
        must(nonce.matches("[0-9a-f]{32}"));
        Path root=Path.of(System.getProperty("tlc.qa.crew.root",""));
        must(root.isAbsolute()&&root.normalize().equals(root)&&root.toRealPath().equals(root)
            &&root.getFileName().toString().equals("tlc-crew-proof-"+nonce));
        var marker=root.resolve(MARKER);
        byte[] expected=("TLC_CREW_PROOF_V1\n"+nonce+"\n").getBytes(StandardCharsets.US_ASCII);
        must(Files.isRegularFile(marker,LinkOption.NOFOLLOW_LINKS));
        try(var in=Files.newInputStream(marker,LinkOption.NOFOLLOW_LINKS)){
            must(Arrays.equals(expected,in.readNBytes(expected.length+1)));
        }
        Path world=root.resolve(WORLD),data=world.resolve("data");
        must(server.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize().equals(world)
            &&world.toRealPath().equals(world)&&Files.isDirectory(data,LinkOption.NOFOLLOW_LINKS)
            &&data.toRealPath().equals(data));
        return world;
    }

    private static void claim(CrewVoyageRoles v){
        must(v.observe(f(v),CREW,true)==Result.APPLIED);
        for(int i=0;i<4;i++)must(v.claim(f(v),ACTORS[i],Role.values()[i])==Result.APPLIED);
        must(v.observeOperationalClearance(f(v),Set.of(),100)==Result.APPLIED);
        // Synthetic readiness in this storage fixture, no real player
        // confirmation or native clock/authority assertion.
        for(int i=0;i<4;i++)must(v.setReadiness(f(v),ACTORS[i],Role.values()[i],true,100)==Result.APPLIED);
        must(v.observeOperationalClearance(f(v),Set.of(),100)==Result.DUPLICATE); // synthetic refresh after final vote
        must(v.beginOrResume(f(v),100)==Result.APPLIED);
        must(v.observeOperationalClearance(f(v),Set.of(),100)==Result.DUPLICATE); // synthetic refresh at new fence
    }
    // Synthetic identity/ledger regenerated independently in each process.
    private static Checkpoint fixture(){
        var v=new CrewVoyageRoles(SCOPE.session(),SCOPE.vehicle(),Mode.TEAM);
        claim(v);
        for(int i=0;i<4;i++)must(v.observeContribution(f(v),ACTORS[i],Role.values()[i],id(100+i),100)==Result.APPLIED);
        return v.checkpoint(f(v)).orElseThrow();
    }
    private static CompoundTag read(Path file)throws IOException{
        must(Files.isRegularFile(file,LinkOption.NOFOLLOW_LINKS)&&Files.size(file)>0&&Files.size(file)<=COMPRESSED_LIMIT);
        try(var in=Files.newInputStream(file,LinkOption.NOFOLLOW_LINKS)){
            var root=NbtIo.readCompressed(in,NbtAccounter.create(NBT_LIMIT));
            must(root.contains("data",Tag.TAG_COMPOUND));return root.getCompound("data");
        }
    }
    private static void run(DedicatedServer server,Path world,String mode)throws IOException{
        var fixture=fixture();var expected=new CrewVoyageSavedData.Expected(SCOPE,
            CrewVoyageSavedData.digest(CrewVoyageCheckpointCodec.encode(SCOPE,fixture)));
        var storage=server.overworld().getDataStorage();String key=CrewVoyageSavedData.fileKey(SCOPE);
        Path file=world.resolve("data").resolve(key+".dat");
        if(mode.equals("write")){
            must(Files.notExists(file,LinkOption.NOFOLLOW_LINKS)&&storage.get(CrewVoyageSavedData.existingOnly(expected),key)==null);
            storage.set(key,CrewVoyageSavedData.create(fixture,expected));
            must(server.saveEverything(true,true,true));IOUtilities.waitUntilIOWorkerComplete();
            must(CrewVoyageSavedData.load(read(file),expected).checkpoint().equals(fixture));
        }else if(mode.equals("read")){
            must(Files.size(file)<=COMPRESSED_LIMIT);byte[] before=Files.readAllBytes(file);
            must(CrewVoyageSavedData.load(read(file),expected).checkpoint().equals(fixture));
            var loaded=CrewVoyageSavedData.requireExisting(storage,expected);
            var v=CrewVoyageRoles.recover(SCOPE.session(),SCOPE.vehicle(),loaded.checkpoint());
            must(v.snapshot().phase()==Phase.PAUSED_UNCREDITED&&!v.snapshot().safe()&&v.snapshot().aboard()==0
                &&v.snapshot().owners().isEmpty()&&v.beginOrResume(f(v),100)==Result.REFUSED);
            claim(v);
            for(int i=0;i<4;i++)must(v.observeContribution(f(v),ACTORS[i],Role.values()[i],id(100+i),100)==Result.DUPLICATE);
            must(v.modelComplete(f(v),false,100)==Result.REFUSED);
            var wrong=new CrewVoyageSavedData.Expected(SCOPE,"0".repeat(64));boolean denied=false;
            try{CrewVoyageSavedData.requireExisting(storage,wrong);}catch(IllegalStateException refused){denied=true;}
            must(denied&&!loaded.isDirty()&&Arrays.equals(before,Files.readAllBytes(file)));
        }else{
            // Valid NBT with exact fixture payload changed in the clone, not a partial file.
            must(Files.size(file)<=COMPRESSED_LIMIT);byte[] before=Files.readAllBytes(file);
            var corrupt=read(file);boolean direct=false,storageDenied=false;
            try{CrewVoyageSavedData.load(corrupt,expected);}catch(IllegalArgumentException refused){direct=true;}
            try{CrewVoyageSavedData.requireExisting(storage,expected);}catch(IllegalStateException refused){storageDenied=true;}
            must(direct&&storageDenied&&Arrays.equals(before,Files.readAllBytes(file)));
        }
    }
}
