package fr.tlc.lab;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import fr.tlc.expedition.core.WorkFundingSavedData;
import fr.tlc.expedition.core.WorkFundingLedger;
import fr.tlc.expedition.core.WorkFundingNbt;
import static fr.tlc.expedition.core.WorkFundingSavedData.*;
import static fr.tlc.expedition.core.WorkFundingLedger.*;
import net.minecraft.nbt.*;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.world.level.storage.LevelResource;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.common.IOUtilities;
import net.neoforged.neoforge.event.server.ServerStartedEvent;

/** Test-only. Harness must isolate before Minecraft startup, not rely on this post-start guard. */
@EventBusSubscriber(modid="tlc_gametest")
public final class FundingStorageRuntimeProof {
    private static final String MODE = "tlc.qa.funding.mode";
    private static final String WORLD = "tlc-funding-world";
    private static final byte[] CORRUPT = {0, 1, 2, 3};
    private static final long REVISION = 9;
    private static final long FIXTURE_SEED = 424243L;
    private static final int COMPRESSED_LIMIT=131072;
    private static final long NBT_LIMIT=4_194_304L;
    private static boolean entered;

    private static UUID id(long n) { return new UUID(0x55,n); }
    private static void must(boolean yes) { if (!yes) throw new IllegalStateException("funding proof refused"); }

    // Rebuilt from independent synthetic constants in every process. No state read from the save.
    private static Expected expected() {
        String item="minecraft:stone";
        var plan=new Plan(id(1),"a".repeat(64),Map.of(item,MAX_RECEIPTS));
        var ledger=open(plan);
        for(int i=0;i<MAX_RECEIPTS;i++) {
            ledger=ledger.recordVerifiedDeposit(new Deposit(id(1000+i),plan.workId(),
                plan.exactDigest(),id(10000+i),item,1));
        }
        ledger=ledger.prepareProposal().requestReturn();
        for(int i=0;i<MAX_RECEIPTS-1;i++) {
            ledger=ledger.recordVerifiedReturn(new ReturnReceipt(id(2000+i),plan.workId(),
                plan.exactDigest(),id(1000+i),id(10000+i),item,1));
        }
        return new Expected(new Scope(id(8),"minecraft:overworld"),plan,REVISION,ledger);
    }

    @SubscribeEvent
    public static void onStarted(ServerStartedEvent event) {
        String mode=System.getProperty(MODE);
        if(mode==null||entered)return;
        entered=true;
        if (!(event.getServer() instanceof DedicatedServer server)) {
            System.out.println("TLC_FUNDING_RUNTIME REFUSED"); return;
        }
        Path world;
        try { world=guard(server,mode); }
        catch(IOException|RuntimeException e) { System.out.println("TLC_FUNDING_RUNTIME REFUSED"); return; }
        // Only a positively identified disposable, dedicated server is halted.
        try {
            run(server,world,mode);
            System.out.println(switch(mode){
                case "write" -> "TLC_FUNDING_RUNTIME WRITE_OK";
                case "read" -> "TLC_FUNDING_RUNTIME READ_OK";
                case "corrupt" -> "TLC_FUNDING_RUNTIME CORRUPT_REFUSED";
                default -> throw new IllegalStateException();
            });
        } catch(IOException|RuntimeException e) {
            System.out.println("TLC_FUNDING_RUNTIME FAILED");
        } finally { server.halt(false); }
    }

    private static Path guard(DedicatedServer server,String mode)throws IOException {
        must(Set.of("write","read","corrupt").contains(mode) && server.isSameThread());
        var props=server.getProperties(); var players=server.getPlayerList();
        must(WORLD.equals(props.levelName) && "127.0.0.1".equals(props.serverIp)
             && "127.0.0.1".equals(server.getLocalIp()) && props.serverPort==0
             && !props.enableRcon && !props.enableQuery && props.enforceWhitelist
             && server.usesAuthentication() && players.isUsingWhitelist() && players.getPlayers().isEmpty()
             && players.getWhiteListNames().length==0 && players.getOps().getUserList().length==0
             && server.overworld().getSeed()==FIXTURE_SEED);
        String nonce=System.getProperty("tlc.qa.funding.nonce", "");
        must(nonce.matches("[0-9a-f]{32}"));
        String value=System.getProperty("tlc.qa.funding.root", "");
        must(!value.isEmpty()&&value.length()<=1024);
        Path root=Path.of(value);
        must(root.isAbsolute() && root.normalize().equals(root) && root.toRealPath().equals(root)
             && root.getFileName()!=null && root.getFileName().toString().equals("tlc-funding-proof-"+nonce));
        Path marker=root.resolve(".tlc-funding-proof");
        byte[] expectedMarker=("TLC_FUNDING_PROOF_V1\n"+nonce+"\n").getBytes(StandardCharsets.US_ASCII);
        must(Files.isRegularFile(marker,LinkOption.NOFOLLOW_LINKS));
        try(var in=Files.newInputStream(marker,LinkOption.NOFOLLOW_LINKS)) {
            must(Arrays.equals(expectedMarker,in.readNBytes(expectedMarker.length+1)));
        }
        Path selected=root.resolve(WORLD);
        Path actual=server.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize();
        must(actual.equals(selected) && selected.toRealPath().equals(selected));
        Path data=selected.resolve("data");
        must(Files.isDirectory(data,LinkOption.NOFOLLOW_LINKS) && data.toRealPath().equals(data));
        return selected;
    }

    private static CompoundTag boundedFile(Path file)throws IOException {
        must(Files.isRegularFile(file,LinkOption.NOFOLLOW_LINKS) && Files.size(file)>0
             && Files.size(file)<=COMPRESSED_LIMIT);
        try(var in=Files.newInputStream(file,LinkOption.NOFOLLOW_LINKS)) {
            return NbtIo.readCompressed(in,NbtAccounter.create(NBT_LIMIT));
        }
    }

    private static void modelWitnesses(Expected e,net.minecraft.core.HolderLookup.Provider registry)throws IOException {
        // Full bounds fixture in memory; no production resource policy or disk write here.
        var p=e.plan();
        var full=e.knownLedger().recordVerifiedReturn(new ReturnReceipt(id(2000+MAX_RECEIPTS-1),
            p.workId(),p.exactDigest(),id(1000+MAX_RECEIPTS-1),id(10000+MAX_RECEIPTS-1),"minecraft:stone",1));
        must(full.returns().size()==MAX_RECEIPTS && full.deposits().size()==MAX_RECEIPTS && full.phase()==Phase.RETURNED);
        var bytes=new ByteArrayOutputStream();
        NbtIo.writeCompressed(WorkFundingNbt.encode(full),bytes);
        must(bytes.size()<=COMPRESSED_LIMIT);
        var tag=NbtIo.readCompressed(new ByteArrayInputStream(bytes.toByteArray()),NbtAccounter.create(NBT_LIMIT));
        must(WorkFundingNbt.decode(tag,p).equals(full));
        var partial=e.knownLedger();
        var dropped=new HashMap<>(partial.returns());
        dropped.remove(id(2000));
        var coherent=new WorkFundingLedger(p,Phase.RETURNING,partial.deposits(),dropped);
        must(!coherent.equals(partial) && WorkFundingNbt.decode(WorkFundingNbt.encode(coherent),p).equals(coherent));
        var altered=WorkFundingSavedData.create(new Snapshot(e.scope(),e.revision(),coherent),
            new Expected(e.scope(),p,e.revision(),coherent)).save(new CompoundTag(),registry);
        boolean denied=false;
        try { WorkFundingSavedData.load(altered,e); } catch(IllegalArgumentException ex) { denied=true; }
        must(denied);
        System.out.println("TLC_FUNDING_RUNTIME MAX_MODEL_OK");
    }

    private static void run(DedicatedServer server,Path world,String mode)throws IOException {
        Expected expected=expected();
        var level=server.overworld();
        must(level.dimension().location().toString().equals(expected.scope().dimension()));
        var storage=level.getDataStorage();
        String key=fileKey(expected.plan());
        Path file=world.resolve("data").resolve(key+".dat");
        if(mode.equals("write")) {
            modelWitnesses(expected,level.registryAccess());
            // is-not-exists (rather than !exists) fails if the path cannot be inspected.
            must(Files.notExists(file,LinkOption.NOFOLLOW_LINKS) && storage.get(existingOnly(expected),key)==null);
            var snap=new Snapshot(expected.scope(),expected.revision(),expected.knownLedger());
            storage.set(key,WorkFundingSavedData.create(snap,expected));
            must(server.saveEverything(true,true,true));
            IOUtilities.waitUntilIOWorkerComplete();
            var tag=boundedFile(file);
            must(tag.contains("data",Tag.TAG_COMPOUND)
                 && WorkFundingSavedData.load(tag.getCompound("data"),expected).snapshot().equals(snap));
            return;
        }
        must(Files.isRegularFile(file,LinkOption.NOFOLLOW_LINKS) && Files.size(file)>0
             && Files.size(file)<=COMPRESSED_LIMIT);
        byte[] before=Files.readAllBytes(file);
        if(mode.equals("read")) {
            var tag=boundedFile(file);
            must(tag.contains("data",Tag.TAG_COMPOUND));
            var loaded=requireExisting(storage,expected);
            must(!loaded.isDirty() && loaded.snapshot().revision()==expected.revision()
                 && loaded.snapshot().scope().equals(expected.scope())
                 && loaded.snapshot().ledger().equals(expected.knownLedger())
                 && WorkFundingSavedData.load(tag.getCompound("data"),expected).snapshot().equals(loaded.snapshot()));
        } else {
            must(Arrays.equals(before,CORRUPT));
            boolean refused=false;
            try{requireExisting(storage,expected);}catch(IllegalStateException bad){refused=true;}
            must(refused);
        }
        must(Arrays.equals(before,Files.readAllBytes(file)));
        // No set/save in read/corrupt; harness also compares files after graceful shutdown.
    }
}
