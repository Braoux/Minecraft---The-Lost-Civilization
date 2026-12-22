package fr.tlc.expedition.core;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.attribute.PosixFilePermissions;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;
import static fr.tlc.expedition.core.CampaignFacts.*;
import static fr.tlc.expedition.core.CampaignFacts.Result.*;

public final class CampaignSnapshotCodecTest {
    private static final UUID S=id(1);
    private static final String A="fact-red", B="fact-marked", EVENT="event-mark", EFFECT="effect-marker";
    private static int checks;
    private static UUID id(long n){return new UUID(0,n);}
    private static Catalog catalog(String effect){
        return new Catalog(1,Set.of(A),Set.of(effect),Map.of(EVENT,
            new Rule(EVENT,effect,2,java.util.List.of(java.util.List.of(A)),Set.of(B))));
    }
    private static void is(Object actual,Object expected){
        if(!java.util.Objects.equals(actual,expected))throw new AssertionError("case "+checks+": "+actual+" != "+expected);
        checks++;
    }
    @FunctionalInterface private interface IO {void run()throws Exception;}
    private static void fail(IO run)throws Exception{
        try{run.run();}catch(IOException refused){checks++;return;}
        throw new AssertionError("unexpectedly accepted case "+checks);
    }
    private static CampaignFacts fixture(Catalog catalog){
        var model=new CampaignFacts(S,catalog);
        var first=new Requested(S,id(11),EVENT,0);
        var retry=new Requested(S,id(12),EVENT,0);
        is(model.admitPositive(new Witnessed(S,A,id(10))),APPLIED);
        is(model.request(first),PROPOSED);
        is(model.settle(new Settled(model.pending().getFirst(),EffectWitness.VERIFIED_NO_EFFECT,id(13))),APPLIED);
        is(model.request(retry),PROPOSED);
        is(model.settle(new Settled(model.pending().getFirst(),EffectWitness.VERIFIED_EFFECT,id(14))),APPLIED);
        is(model.rearm(new Rearmed(retry)),APPLIED);
        is(model.request(new Requested(S,id(15),EVENT,1)),PROPOSED);
        return model;
    }
    private static byte[] checksum(byte[] logicalBody)throws Exception{
        byte[] raw=Arrays.copyOf(logicalBody,logicalBody.length+32);
        System.arraycopy(MessageDigest.getInstance("SHA-256").digest(logicalBody),0,raw,logicalBody.length,32);
        return raw;
    }
    private static byte[] body(byte[] raw){return Arrays.copyOf(raw,raw.length-32);}
    private static void malformed(Catalog cat,byte[] raw,int index,int replacement)throws Exception{
        var modified=body(raw);
        modified[index]=(byte)replacement;
        fail(()->CampaignSnapshotCodec.decode(cat,S,checksum(modified)));
    }
    private static void wire()throws Exception{
        var cat=catalog(EFFECT);
        var db=fixture(cat);
        var snapshot=db.snapshot();
        byte[] raw=CampaignSnapshotCodec.encode(cat,S,snapshot);
        var read=CampaignSnapshotCodec.decode(cat,S,raw);
        is(read,snapshot);
        is(CampaignFacts.restore(cat,S,read).pending(),db.pending());
        is(CampaignFacts.restore(cat,S,read).positiveFacts(),Set.of(A,B));
        is(Arrays.equals(CampaignSnapshotCodec.encode(cat,S,read),raw),true);
        is(CampaignSnapshotCodec.digest(raw).length(),64);
        fail(()->CampaignSnapshotCodec.decode(catalog("effect-different"),S,raw));
        fail(()->CampaignSnapshotCodec.decode(cat,id(2),raw));
        fail(()->CampaignSnapshotCodec.encode(cat,id(2),snapshot));
        fail(()->CampaignSnapshotCodec.decode(cat,S,new byte[CampaignSnapshotCodec.MAX_BYTES+1]));
        fail(()->CampaignSnapshotCodec.decode(cat,S,Arrays.copyOf(raw,raw.length-1)));
        byte[] flipped=raw.clone();flipped[80]^=1;
        fail(()->CampaignSnapshotCodec.decode(cat,S,flipped));

        malformed(cat,raw,0,0); // magic
        malformed(cat,raw,9,2); // schema
        malformed(cat,raw,13,2); // catalog revision
        malformed(cat,raw,14,0); // catalog identity
        malformed(cat,raw,61,2); // actual scope in header
        malformed(cat,raw,62,3); // count above bound
        malformed(cat,raw,64,5); // entry tag
        malformed(cat,raw,65,255); // ID upper bound
        malformed(cat,raw,66,128); // high bit not ASCII
        byte[] inserted=Arrays.copyOf(body(raw),raw.length-31);
        fail(()->CampaignSnapshotCodec.decode(cat,S,checksum(inserted))); // authentic-shaped checksum but trailing payload
        byte[] truncated=Arrays.copyOf(body(raw),raw.length-33);
        fail(()->CampaignSnapshotCodec.decode(cat,S,checksum(truncated)));

        var entries=new ArrayList<>(snapshot.ledger());entries.add(entries.getFirst());
        var replay=new Snapshot(SCHEMA,cat.revision(),cat.identity(),S,entries);
        fail(()->CampaignSnapshotCodec.encode(cat,S,replay)); // replay refusal independent of framing
        // Substitute a valid ASCII id ("fact-ted") in the first entry; semantic replay still refuses.
        malformed(cat,raw,71,'t');
    }

    private static Path sub(Path root,String name)throws IOException{
        return Files.createDirectory(root.resolve(name),PosixFilePermissions.asFileAttribute(
            PosixFilePermissions.fromString("rwx------")));
    }
    private static void filesystem()throws Exception{
        var cat=catalog(EFFECT);
        var root=Files.createTempDirectory("tlc-campaign-store-test-",
            PosixFilePermissions.asFileAttribute(PosixFilePermissions.fromString("rwx------")));
        try{
            var owner=Files.getOwner(root);
            var first=sub(root,"first");
            var store=new CampaignSnapshotStore(first,owner,cat,S);
            var another=new CampaignSnapshotStore(first,owner,cat,S);
            is(store.load(),Optional.empty());
            var blank=new CampaignFacts(S,cat).snapshot();
            var committed=store.save(Optional.empty(),blank);
            is(another.load().orElseThrow(),committed);
            is(another.save(Optional.of(committed.digest()),blank),committed);
            var model=fixture(cat);var original=model.snapshot();
            var changed=another.save(Optional.of(committed.digest()),original);
            is(store.load().orElseThrow(),changed);
            fail(()->store.save(Optional.of(committed.digest()),original)); // stale
            fail(()->store.save(Optional.of(changed.digest()),blank)); // reset despite correct CAS
            fail(()->store.save(Optional.empty(),original));
            var divergent=new CampaignFacts(S,cat);
            divergent.admitPositive(new Witnessed(S,A,id(999)));
            fail(()->store.save(Optional.of(changed.digest()),divergent.snapshot()));
            var independent=new CampaignSnapshotStore(sub(root,"independent"),owner,cat,S);
            is(independent.save(Optional.empty(),original),changed);
            is(independent.load().orElseThrow(),changed);
            var secondPath=root.resolve("independent/.campaign.snapshot");
            var firstPath=first.resolve(".campaign.snapshot");
            is(Files.isSameFile(firstPath,secondPath),false);
            byte[] pristine=Files.readAllBytes(firstPath);
            byte[] damaged=pristine.clone();damaged[17]^=1;
            Files.write(firstPath,damaged);
            fail(store::load);
            fail(()->store.save(Optional.of(changed.digest()),original));
            is(Arrays.equals(Files.readAllBytes(firstPath),damaged),true);
            Files.delete(firstPath); // deliberate loss, marker remains
            fail(store::load);
            fail(()->store.save(Optional.empty(),blank));
            is(Files.exists(firstPath),false);

            var linked=sub(root,"linked");
            Files.createSymbolicLink(linked.resolve(".campaign.snapshot"),secondPath);
            var refused=new CampaignSnapshotStore(linked,owner,cat,S);
            fail(refused::load);
            fail(()->refused.save(Optional.empty(),blank));
            is(Files.isSymbolicLink(linked.resolve(".campaign.snapshot")),true);
            var alias=root.resolve("alias");
            Files.createSymbolicLink(alias,first);
            fail(()->new CampaignSnapshotStore(alias,owner,cat,S));
            var compromised=sub(root,"hardlinks");
            var hard=new CampaignSnapshotStore(compromised,owner,cat,S);
            hard.save(Optional.empty(),blank);
            Files.createLink(root.resolve("hard-copy"),compromised.resolve(".campaign.snapshot"));
            fail(hard::load);
            fail(()->hard.save(Optional.empty(),blank));
            is(independent.load().orElseThrow(),changed);
            try(var files=Files.list(root.resolve("independent"))){
                is(files.anyMatch(path->path.getFileName().toString().startsWith(".campaign-candidate-")),false);
            }
            var inode=sub(root,"inode");
            var staleDirectory=new CampaignSnapshotStore(inode,owner,cat,S);
            Files.move(inode,root.resolve("retired-inode"));
            sub(root,"inode");
            fail(staleDirectory::load);
            var insecure=sub(root,"insecure");
            Files.setPosixFilePermissions(insecure,PosixFilePermissions.fromString("rwxr-x---"));
            fail(()->new CampaignSnapshotStore(insecure,owner,cat,S));
            var locklink=sub(root,"locklink");
            Files.createSymbolicLink(locklink.resolve(".campaign.lock"),secondPath);
            var blockedLock=new CampaignSnapshotStore(locklink,owner,cat,S);
            fail(blockedLock::load);
            is(independent.load().orElseThrow(),changed);
            processAndThreads(root,cat);
        }finally{
            try(var paths=Files.walk(root)){
                for(var path:paths.sorted(java.util.Comparator.reverseOrder()).toList())Files.delete(path);
            }
        }
    }

    private static Snapshot racingSnapshot(Catalog cat,long witness){
        var m=new CampaignFacts(S,cat);
        if(m.admitPositive(new Witnessed(S,A,id(witness)))!=APPLIED)throw new AssertionError();
        return m.snapshot();
    }
    private static String compete(CampaignSnapshotStore s,String expected,Snapshot snapshot)throws IOException{
        try{s.save(Optional.of(expected),snapshot);return "commit";}
        catch(CampaignSnapshotStore.Conflict stale){return "conflict";}
    }
    private static void processAndThreads(Path root,Catalog cat)throws Exception{
        var dir=sub(root,"race");var owner=Files.getOwner(dir);
        var one=new CampaignSnapshotStore(dir,owner,cat,S);
        var two=new CampaignSnapshotStore(dir,owner,cat,S);
        var base=one.save(Optional.empty(),new CampaignFacts(S,cat).snapshot());
        var gate=root.resolve("race-gate");var ready=root.resolve("race-ready");
        var javaCommand=Path.of(System.getProperty("java.home"),"bin","java").toString();
        var child=new ProcessBuilder(javaCommand,"-cp",System.getProperty("java.class.path"),
            CampaignSnapshotCodecTest.class.getName(),"--cas-child",dir.toString(),base.digest(),
            gate.toString(),ready.toString()).redirectErrorStream(true).start();
        var pool=java.util.concurrent.Executors.newFixedThreadPool(2);
        var start=new java.util.concurrent.CountDownLatch(1);
        try{
            var a=pool.submit(()->{start.await();return compete(one,base.digest(),racingSnapshot(cat,881));});
            var b=pool.submit(()->{start.await();return compete(two,base.digest(),racingSnapshot(cat,882));});
            long deadline=System.nanoTime()+java.util.concurrent.TimeUnit.SECONDS.toNanos(10);
            while(!Files.exists(ready)&&child.isAlive()&&System.nanoTime()<deadline)Thread.sleep(10);
            if(!Files.exists(ready))throw new AssertionError("child did not arm");
            Files.createFile(gate);start.countDown();
            String x=a.get(10,java.util.concurrent.TimeUnit.SECONDS), y=b.get(10,java.util.concurrent.TimeUnit.SECONDS);
            if(!child.waitFor(10,java.util.concurrent.TimeUnit.SECONDS))throw new AssertionError("child timeout");
            String z=new String(child.getInputStream().readAllBytes(),java.nio.charset.StandardCharsets.UTF_8).trim();
            is(child.exitValue(),0);
            is(java.util.List.of(x,y,z).stream().filter("commit"::equals).count(),1L);
            is(java.util.List.of(x,y,z).stream().filter("conflict"::equals).count(),2L);
            var expected=one.load().orElseThrow().snapshot();
            is(expected.ledger().size(),1);
            is(java.util.List.of(racingSnapshot(cat,881),racingSnapshot(cat,882),racingSnapshot(cat,883)).contains(expected),true);
        }finally{
            start.countDown();pool.shutdownNow();if(child.isAlive()){child.destroyForcibly();child.waitFor();}
        }
    }

    private static void childCas(String[] args)throws Exception{
        var dir=Path.of(args[1]);var gate=Path.of(args[3]);var ready=Path.of(args[4]);
        var cat=catalog(EFFECT);
        var s=new CampaignSnapshotStore(dir,Files.getOwner(dir),cat,S);
        Files.createFile(ready);
        long deadline=System.nanoTime()+java.util.concurrent.TimeUnit.SECONDS.toNanos(10);
        while(!Files.exists(gate)&&System.nanoTime()<deadline)Thread.sleep(10);
        if(!Files.exists(gate))throw new AssertionError("gate timeout");
        System.out.println(compete(s,args[2],racingSnapshot(cat,883)));
    }

    public static void main(String[] args)throws Exception{
        if(args.length==5&&args[0].equals("--cas-child")){childCas(args);return;}

        wire();
        System.out.println("CampaignSnapshotCodecTest wire PASS "+checks+" checks");
        if(args.length==1&&args[0].equals("--filesystem")){
            int before=checks;filesystem();
            System.out.println("CampaignSnapshotCodecTest filesystem PASS "+(checks-before)+" checks");
        }else if(args.length!=0)throw new IllegalArgumentException("unexpected test option");
    }
}
