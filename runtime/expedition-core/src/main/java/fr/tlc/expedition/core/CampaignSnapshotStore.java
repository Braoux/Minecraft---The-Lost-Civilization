package fr.tlc.expedition.core;

import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.channels.FileChannel;
import java.nio.channels.OverlappingFileLockException;
import java.nio.charset.StandardCharsets;
import java.nio.file.AtomicMoveNotSupportedException;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.NoSuchFileException;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.nio.file.StandardOpenOption;
import java.nio.file.attribute.PosixFileAttributes;
import java.nio.file.attribute.PosixFilePermission;
import java.nio.file.attribute.PosixFilePermissions;
import java.nio.file.attribute.UserPrincipal;
import java.util.Arrays;
import java.util.Objects;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;
import fr.tlc.expedition.core.CampaignFacts.Catalog;
import fr.tlc.expedition.core.CampaignFacts.Snapshot;

/**
 * POSIX/Linux, local trusted-owner prototype. Cooperating writers must all take the
 * same lock. No same-UID adversary, untrusted ancestor, networked FS, or world transaction.
 */
public final class CampaignSnapshotStore {
    private static final Set<PosixFilePermission> DIR_MODE=PosixFilePermissions.fromString("rwx------");
    private static final Set<PosixFilePermission> FILE_MODE=PosixFilePermissions.fromString("rw-------");
    private static final LinkOption NOFOLLOW=LinkOption.NOFOLLOW_LINKS;
    private static final String DATA=".campaign.snapshot", LOCK=".campaign.lock", ROOT_MARKER=".campaign.initialized";
    // POSIX may release a process lock when ANY channel for its inode closes.
    // Serialize all same-directory operations in this JVM before even opening the lock inode.
    private static final Object[] JVM_STRIPES=new Object[64];
    static{Arrays.setAll(JVM_STRIPES,i->new Object());}

    private final Path directory, file, lockFile, marker;
    private final UserPrincipal owner;
    private final Object directoryKey;
    private final Catalog catalog;
    private final UUID scope;
    private final byte[] markerPayload;

    public record Loaded(Snapshot snapshot,String digest){}
    public static final class Conflict extends IOException {
        private Conflict(){super("campaign checkpoint expectation not met");}
    }
    public static final class CommitUncertain extends IOException {
        private CommitUncertain(IOException cause){
            super("campaign checkpoint write may have committed; reconcile under lock",cause);
        }
    }

    /** Must be an existing dedicated 0700 directory; caller supplies its trusted process owner. */
    public CampaignSnapshotStore(Path root,UserPrincipal expectedOwner,Catalog catalog,UUID scope)throws IOException{
        if(root==null||!root.isAbsolute()||!root.equals(root.normalize())||root.getNameCount()==0)
            throw new IOException("invalid dedicated checkpoint directory");
        directory=root;owner=Objects.requireNonNull(expectedOwner);this.catalog=Objects.requireNonNull(catalog);
        this.scope=Objects.requireNonNull(scope);directoryKey=directoryIdentity();
        file=directory.resolve(DATA);lockFile=directory.resolve(LOCK);marker=directory.resolve(ROOT_MARKER);
        markerPayload=("TLC-CAMPAIGN-STORE-1\n"+scope+"\n"+catalog.identity()+"\n").getBytes(StandardCharsets.US_ASCII);
    }

    /** Exact immutable owner binding, no filesystem access. Distinct from
     * equality of two catalogue contents: composition uses one object. */
    boolean boundTo(Catalog exactCatalog,UUID expectedScope){
        return catalog==exactCatalog&&scope.equals(expectedScope);
    }

    /** Empty means both marker and data are currently absent. This structural
     * observation alone cannot distinguish fresh provisioning from loss or
     * coordinated restoration. The owner must independently authorize initialization. */
    public Optional<Loaded> load() throws IOException {
        return locked(this::current);
    }

    /**
     * expected empty = explicit initialize; present = append-only CAS from exact prior digest.
     * Identical data is a no-op. No sync-forced overwrite, fallback copy, automatic repair or reset.
     */
    public Loaded save(Optional<String> expected,Snapshot snapshot)throws IOException{
        Objects.requireNonNull(expected);
        if(expected.isPresent()&&!expected.get().matches("[0-9a-f]{64}"))throw new Conflict();
        var data=CampaignSnapshotCodec.encode(catalog,scope,snapshot);
        var digest=CampaignSnapshotCodec.digest(data);
        try{return locked(() -> {
            var previous=current();
            if(!expected.equals(previous.map(Loaded::digest)))throw new Conflict();
            if(previous.isPresent()){
                var prior=previous.get().snapshot().ledger();
                var next=snapshot.ledger();
                if(next.size()<prior.size()||!next.subList(0,prior.size()).equals(prior))throw new Conflict();
                if(previous.get().digest().equals(digest))return previous.get();
            }
            return write(previous,expected,snapshot,data,digest);
        });}catch(Conflict|CommitUncertain explicit){throw explicit;}
        catch(IOException possibleCommit){throw new CommitUncertain(possibleCommit);}
    }

    private Loaded write(Optional<Loaded> previous,Optional<String> expected,Snapshot snapshot,
            byte[] data,String digest)throws IOException{
        guardRoot();
        // Preflight dir fsync strictly before preparing any durable initialization marker.
        try(var dir=FileChannel.open(directory,StandardOpenOption.READ,NOFOLLOW)){
            dir.force(true);
            Path temp=Files.createTempFile(directory,".campaign-candidate-",".tmp",
                PosixFilePermissions.asFileAttribute(FILE_MODE));
            boolean preserve=false, moved=false;
            try{
                requireRegular(temp);
                try(var output=FileChannel.open(temp,StandardOpenOption.WRITE,NOFOLLOW)){
                    writeAll(output,data);
                    output.force(true);
                }
                if(!Arrays.equals(data,read(temp,CampaignSnapshotCodec.MAX_BYTES)))throw unsafe();
                guardRoot();
                if(!expected.equals(current().map(Loaded::digest)))throw new Conflict();
                if(previous.isEmpty()){
                    // Marker precedes first commit. Loss/crash at this stage is not "new empty store".
                    try(var out=FileChannel.open(marker,Set.of(StandardOpenOption.WRITE,
                            StandardOpenOption.CREATE_NEW,NOFOLLOW),
                            PosixFilePermissions.asFileAttribute(FILE_MODE))){
                        writeAll(out,markerPayload);
                        out.force(true);
                    }catch(IOException failed){preserve=true;throw new CommitUncertain(failed);}
                    try{dir.force(true);}
                    catch(IOException failed){preserve=true;throw new CommitUncertain(failed);}
                }
                try{
                    Files.move(temp,file,StandardCopyOption.ATOMIC_MOVE);
                    moved=true;
                }catch(AtomicMoveNotSupportedException unsupported){
                    if(previous.isEmpty()){preserve=true;throw new CommitUncertain(unsupported);}
                    throw unsupported;
                }catch(IOException uncertain){preserve=true;throw new CommitUncertain(uncertain);}
                try{
                    dir.force(true);
                    var committed=current().orElseThrow(CampaignSnapshotStore::unsafe);
                    if(!digest.equals(committed.digest())||!snapshot.equals(committed.snapshot()))throw unsafe();
                    return committed;
                }catch(IOException uncertain){preserve=true;throw new CommitUncertain(uncertain);}
            }finally{
                if(!preserve&&!moved){guardRoot();Files.deleteIfExists(temp);}
            }
        }
    }

    private Optional<Loaded> current()throws IOException{
        guardRoot();
        var haveMarker=attributes(marker);
        var haveData=attributes(file);
        if(haveMarker.isEmpty()&&haveData.isEmpty())return Optional.empty();
        if(haveMarker.isEmpty()||haveData.isEmpty()||!Arrays.equals(markerPayload,read(marker,markerPayload.length)))
            throw unsafe();
        byte[] raw=read(file,CampaignSnapshotCodec.MAX_BYTES);
        return Optional.of(new Loaded(CampaignSnapshotCodec.decode(catalog,scope,raw),CampaignSnapshotCodec.digest(raw)));
    }

    @FunctionalInterface private interface Operation<T>{T run()throws IOException;}
    private <T> T locked(Operation<T> op)throws IOException{
        synchronized(JVM_STRIPES[Math.floorMod(directoryKey.hashCode(),JVM_STRIPES.length)]){
            return osLocked(op);
        }
    }
    private <T> T osLocked(Operation<T> op)throws IOException{
        guardRoot();
        try{
            try(var created=FileChannel.open(lockFile,Set.of(StandardOpenOption.WRITE,
                    StandardOpenOption.CREATE_NEW,NOFOLLOW),PosixFilePermissions.asFileAttribute(FILE_MODE))){
                // Stable lock inode, never unlink/recreate it while a store might exist.
                created.force(true);
            }
        }catch(java.nio.file.FileAlreadyExistsException exists){/* validate, then take existing lock */}
        var before=requireRegular(lockFile);
        if(before.size()!=0)throw unsafe();
        try(var channel=FileChannel.open(lockFile,StandardOpenOption.WRITE,NOFOLLOW);
            var held=channel.lock()){
            guardRoot();
            var now=requireRegular(lockFile);
            if(!held.isValid()||!before.fileKey().equals(now.fileKey())||now.size()!=0)throw unsafe();
            return op.run();
        }catch(OverlappingFileLockException busy){throw new Conflict();}
    }

    private byte[] read(Path path,int bound)throws IOException{
        var before=requireRegular(path);
        if(before.size()>bound)throw unsafe();
        try(var input=Files.newInputStream(path,StandardOpenOption.READ,NOFOLLOW)){
            var raw=input.readNBytes(bound+1);
            var after=requireRegular(path);
            if(raw.length!=before.size()||after.size()!=before.size()
                ||!before.fileKey().equals(after.fileKey())||!before.lastModifiedTime().equals(after.lastModifiedTime()))
                throw unsafe();
            return raw;
        }
    }

    private static void writeAll(FileChannel channel,byte[] bytes)throws IOException{
        var buffer=ByteBuffer.wrap(bytes);
        while(buffer.hasRemaining())if(channel.write(buffer)<=0)throw unsafe();
    }

    private Optional<PosixFileAttributes> attributes(Path path)throws IOException{
        try{return Optional.of(Files.readAttributes(path,PosixFileAttributes.class,NOFOLLOW));}
        catch(NoSuchFileException missing){return Optional.empty();}
    }

    private PosixFileAttributes requireRegular(Path path)throws IOException{
        var a=attributes(path).orElseThrow(CampaignSnapshotStore::unsafe);
        if(!a.isRegularFile()||a.isSymbolicLink()||a.fileKey()==null||!a.owner().equals(owner)
            ||!a.permissions().equals(FILE_MODE)
            ||!Integer.valueOf(1).equals(Files.getAttribute(path,"unix:nlink",NOFOLLOW)))throw unsafe();
        return a;
    }

    private Object directoryIdentity()throws IOException{
        Path p=directory.getRoot();
        for(Path component:directory){
            p=p.resolve(component);
            var a=attributes(p).orElseThrow(CampaignSnapshotStore::unsafe);
            if(!a.isDirectory()||a.isSymbolicLink())throw unsafe();
        }
        var a=attributes(directory).orElseThrow(CampaignSnapshotStore::unsafe);
        if(!a.isDirectory()||a.isSymbolicLink()||!a.owner().equals(owner)||!a.permissions().equals(DIR_MODE)
            ||a.fileKey()==null)throw unsafe();
        return a.fileKey();
    }
    private void guardRoot()throws IOException{
        if(!directoryKey.equals(directoryIdentity()))throw unsafe();
    }
    private static IOException unsafe(){return new IOException("checkpoint store missing, unsafe or inconsistent");}
}
