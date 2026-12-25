package fr.tlc.expedition.core;

import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.channels.FileChannel;
import java.nio.channels.OverlappingFileLockException;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.nio.file.attribute.PosixFileAttributeView;
import java.nio.file.attribute.PosixFileAttributes;
import java.nio.file.attribute.PosixFilePermission;
import java.nio.file.attribute.PosixFilePermissions;
import java.nio.file.attribute.UserPrincipal;
import java.util.Arrays;
import java.util.HashSet;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.Semaphore;
import fr.tlc.expedition.core.FundingTransferRecovery.Intent;

/**
 * Inactive, single-intent Linux/POSIX owner store. Dedicated pre-provisioned
 * directory and stable exclusive lock inode; no new lock, overwrite, rename,
 * deletion, recovery write, automatic retry, receipt or resource transfer.
 * A trusted independently durable one-shot reservation must exist OUTSIDE
 * the restore domain before any prepare call. No same-UID attacker, hostile
 * ancestor, noncooperating writer, network filesystem or world transaction.
 */
public final class FundingPreparedIntentStore {
    private static final LinkOption NOFOLLOW=LinkOption.NOFOLLOW_LINKS;
    private static final Set<PosixFilePermission> DIRECTORY=PosixFilePermissions.fromString("rwx------");
    private static final Set<PosixFilePermission> WRITABLE=PosixFilePermissions.fromString("rw-------");
    private static final Set<PosixFilePermission> SEALED=PosixFilePermissions.fromString("r--------");
    private static final String LOCK="intent.lock", PAYLOAD="intent.prepared";
    private static final UUID ZERO=new UUID(0,0);
    // POSIX locks may be released when any channel on the same inode closes.
    // Serialize even opening the lock inode in every instance of this store.
    private static final Semaphore[] STRIPES=new Semaphore[64];
    static{Arrays.setAll(STRIPES,i->new Semaphore(1));}

    private static boolean id(UUID id){return id!=null&&!ZERO.equals(id);}
    private static boolean pin(String digest){return digest!=null&&digest.matches("[0-9a-f]{64}");}
    private static boolean dimension(String value){
        return value!=null&&value.length()<=128&&value.matches("[a-z0-9_.-]+:[a-z0-9_./-]+");
    }
    /** Private owner binding, never a UI/log/packet. Compare independently
     * established actual owner and file identities, not arbitrary client paths.
     * File-key availability/stability is a host qualification prerequisite. */
    public record Binding(UUID lineage,Path directory,UserPrincipal owner,Object directoryKey,Object lockKey){
        public Binding{
            if(!id(lineage)||directory==null||owner==null||directoryKey==null||lockKey==null
                ||directoryKey.equals(lockKey))throw new IllegalArgumentException("funding intent binding refused");
        }
        @Override public String toString(){return "FundingIntentBinding[redacted]";}
    }
    public enum Purpose { PREPARE_ONCE, INSPECTION_ONLY }
    /** Independent durable reservation: exact lineage, directory/lock binding,
     * scope, identity and canonical bytes commitment, never inferred from local
     * file absence. Inspection purpose cannot be used for preparation. */
    public record Reservation(Binding binding,UUID reservationId,UUID prepareAttempt,UUID world,String dimension,
            UUID work,UUID receipt,String commitment,Purpose purpose){
        public Reservation{
            if(binding==null||!id(reservationId)||!id(prepareAttempt)||!id(world)||!FundingPreparedIntentStore.dimension(dimension)
                ||!id(work)||!id(receipt)||!pin(commitment)||purpose==null)
                throw new IllegalArgumentException("funding intent reservation refused");
        }
        @Override public String toString(){return "FundingIntentReservation[redacted]";}
    }
    /** Trusted server-owner independent, read-only durable authority. Must
     * establish an exclusive single-attempt reservation before entry, prevent
     * replay even after crash/loss and serialize its state and revocation with
     * this owner lane/lock. No side effects or reentry from the callback.
     * A reservation value is not proof: provider provenance must be qualified. */
    @FunctionalInterface public interface Authority {
        Optional<Reservation> current(Binding exactBinding,UUID reservationId)throws IOException;
    }
    /** Only evidence of successful local sealed file + sync + exact readback.
     * Does not authorize a transfer, confirm a receipt, settle a journal or
     * atomically consume the independent external reservation. */
    public static final class PreparedEvidence {
        private final Reservation reservation;
        private final Object sealedFileKey;
        private PreparedEvidence(Reservation reservation,Object sealedFileKey){
            this.reservation=reservation;this.sealedFileKey=sealedFileKey;
        }
        public Reservation reservation(){return reservation;}
        /** Trusted owner may independently retain this observed identity;
         * not a transferable capability or substitute for reconciliation. */
        public Object sealedFileKey(){return sealedFileKey;}
        @Override public String toString(){return "FundingPreparedEvidence[redacted]";}
    }
    public static final class PreparationUncertain extends IOException {
        private PreparationUncertain(){super("funding intent preparation may be incomplete; quarantine");}
    }

    private final Path directory,lockFile,payload;
    private final UserPrincipal owner;
    private final Binding binding;
    private final Authority authority;
    private final Thread lane;
    // A replacement owner cannot reuse a stale PREPARE_ONCE permit even if
    // some external reader erroneously repeats the old record. The real
    // reservation authority must also refuse replay across process loss.
    private final UUID prepareAttempt=UUID.randomUUID();
    private boolean busy,spent,quarantined;

    /** Existing dedicated root and zero-length lock only, no creation. Never
     * select from an untrusted request. Host provisions/fsyncs them separately
     * and anchors this exact binding in the independent reservation system. */
    public FundingPreparedIntentStore(Path root,UserPrincipal expectedOwner,UUID lineage,Authority authority)
            throws IOException {
        try{
            if(root==null||!root.isAbsolute()||!root.equals(root.normalize())||root.getNameCount()==0
                ||expectedOwner==null||!id(lineage)||authority==null)throw refused();
            directory=root;owner=expectedOwner;this.authority=authority;lane=Thread.currentThread();
            lockFile=directory.resolve(LOCK);payload=directory.resolve(PAYLOAD);
            var directoryKey=directoryIdentity();
            var lock=regular(lockFile,WRITABLE);
            if(lock.size()!=0)throw refused();
            binding=new Binding(lineage,directory,owner,directoryKey,lock.fileKey());
            roots();
        }catch(IOException|RuntimeException|LinkageError failure){throw refused();}
    }
    public Binding binding(){return binding;}
    /** Owner must bind this exact attempt nonce in the independent durable
     * reservation BEFORE prepare; never make it a client argument. */
    public UUID prepareAttempt(){return prepareAttempt;}
    public boolean quarantined(){return Thread.currentThread()!=lane||quarantined;}

    /**
     * At most one local attempt, no retry even after a preflight refusal.
     * Exact independent reservation, original registry base and (for refunds)
     * attested original deposit are supplied by the already trusted owner.
     * Existing file or missing authority is never a successful preparation.
     */
    public PreparedEvidence prepare(Reservation requested,Intent intent,
            WorldFundingRegistry independentBase,Intent independentlyAttestedDeposit)throws IOException{
        if(Thread.currentThread()!=lane||busy||spent||quarantined)throw refused();
        busy=true;spent=true;
        boolean[] attempted={false};boolean complete=false;
        try{
            requireRequested(requested,Purpose.PREPARE_ONCE);
            if(intent==null||independentBase==null||!intent.base().equals(independentBase))throw refused();
            byte[] raw=FundingTransferIntentCodec.encode(intent,independentlyAttestedDeposit);
            var rebuilt=checked(raw,requested,independentBase,independentlyAttestedDeposit);
            if(!sameIntent(intent,rebuilt))throw refused();
            var evidence=locked(()->writeNew(requested,raw,independentBase,independentlyAttestedDeposit,attempted));
            complete=true;
            return evidence;
        }catch(IOException|RuntimeException|LinkageError failure){
            if(attempted[0])throw new PreparationUncertain();
            throw refused();
        }finally{
            if(attempted[0]&&!complete)quarantined=true;
            busy=false;
        }
    }

    private PreparedEvidence writeNew(Reservation requested,byte[] raw,
            WorldFundingRegistry base,Intent original,boolean[] attempted)throws IOException {
        current(requested);
        inventory(Set.of(LOCK)); // Neither existing file nor an orphan is reusable.
        try(var dir=FileChannel.open(directory,StandardOpenOption.READ,NOFOLLOW)){
            // Verify future directory fsync is supported BEFORE creating a file.
            dir.force(true);
            current(requested);inventory(Set.of(LOCK));roots();
            attempted[0]=true;
            final Object writtenKey;
            try(var out=FileChannel.open(payload,Set.of(StandardOpenOption.WRITE,
                    StandardOpenOption.CREATE_NEW,NOFOLLOW),PosixFilePermissions.asFileAttribute(WRITABLE))){
                var first=regular(payload,WRITABLE);
                if(first.size()!=0||first.fileKey().equals(binding.lockKey()))throw refused();
                writtenKey=first.fileKey();
                var bytes=ByteBuffer.wrap(raw);
                while(bytes.hasRemaining())if(out.write(bytes)<=0)throw refused();
                out.force(true);
                current(requested);inventory(Set.of(LOCK,PAYLOAD));roots();
                var prior=regular(payload,WRITABLE);
                if(!writtenKey.equals(prior.fileKey())||prior.size()!=raw.length)throw refused();
                // Seal against ordinary accidental write. Same-UID malicious
                // chmod/replacement is not within this local trust boundary.
                var view=Files.getFileAttributeView(payload,PosixFileAttributeView.class,NOFOLLOW);
                if(view==null)throw refused();
                view.setPermissions(SEALED);
                var sealed=regular(payload,SEALED);
                if(!writtenKey.equals(sealed.fileKey())||sealed.size()!=raw.length)throw refused();
                out.force(true);
            }
            dir.force(true);
            current(requested);inventory(Set.of(LOCK,PAYLOAD));
            var actual=readSealed(writtenKey);
            if(!Arrays.equals(actual,raw))throw refused();
            checked(actual,requested,base,original);
            current(requested);inventory(Set.of(LOCK,PAYLOAD));roots();
            byte[] finalRaw=readSealed(writtenKey);
            if(!Arrays.equals(finalRaw,raw))throw refused();
            roots();
            return new PreparedEvidence(requested,writtenKey);
        }
        // Every exceptional exit preserves any incomplete payload for manual
        // independent reconciliation. No temp file, chmod retry or cleanup.
    }

    /**
     * Read-only exact existing sealed intent for reconciliation on an owner
     * selected by the INDEPENDENT reservation authority for inspection only.
     * No file sync/repair, proof of original fsync, confirmation of receipt,
     * recovery order, world-state observation or permission to replay.
     */
    public Intent inspectOnly(Reservation requested,WorldFundingRegistry independentBase,
            Intent independentlyAttestedDeposit)throws IOException{
        if(Thread.currentThread()!=lane||busy||quarantined)throw refused();
        busy=true;spent=true; // No later preparation with this inspection owner.
        boolean complete=false;
        try{
            requireRequested(requested,Purpose.INSPECTION_ONLY);
            var result=locked(()->{
                current(requested);inventory(Set.of(LOCK,PAYLOAD));
                var before=regular(payload,SEALED);
                var first=readSealed(before.fileKey());
                var intent=checked(first,requested,independentBase,independentlyAttestedDeposit);
                current(requested);inventory(Set.of(LOCK,PAYLOAD));
                var second=readSealed(before.fileKey());
                if(!Arrays.equals(first,second))throw refused();
                roots();
                var last=regular(payload,SEALED);
                if(!before.fileKey().equals(last.fileKey())||last.size()!=second.length
                    ||!before.lastModifiedTime().equals(last.lastModifiedTime()))throw refused();
                return intent;
            });
            complete=true;
            return result;
        }catch(IOException|RuntimeException|LinkageError failure){throw refused();}
        finally{if(!complete)quarantined=true;busy=false;}
    }

    private void requireRequested(Reservation requested,Purpose purpose)throws IOException{
        if(requested==null||requested.purpose()!=purpose||!binding.equals(requested.binding())
            ||(purpose==Purpose.PREPARE_ONCE&&!prepareAttempt.equals(requested.prepareAttempt())))throw refused();
    }
    private void current(Reservation exact)throws IOException{
        roots();
        var observed=authority.current(binding,exact.reservationId());
        if(observed==null||observed.isEmpty()||!exact.equals(observed.get()))throw refused();
        roots();
    }
    private static boolean sameIntent(Intent a,Intent b){
        return a.direction()==b.direction()&&a.receiptId().equals(b.receiptId())
            &&a.before().equals(b.before())&&a.after().equals(b.after())
            &&a.base().equals(b.base())&&a.candidate().equals(b.candidate());
    }
    private static Intent checked(byte[] raw,Reservation exact,WorldFundingRegistry base,Intent original)throws IOException{
        if(base==null||!exact.world().equals(base.worldId()))throw refused();
        var intent=FundingTransferIntentCodec.restore(raw,exact.commitment(),base,original);
        var selected=intent.candidate().receiptOwner(intent.receiptId()).orElseThrow(FundingPreparedIntentStore::refused);
        if(!exact.world().equals(intent.before().worldId())||!exact.dimension().equals(intent.before().dimension())
            ||!exact.receipt().equals(intent.receiptId())||!exact.work().equals(selected.workId())
            ||!exact.dimension().equals(selected.dimension()))throw refused();
        return intent;
    }

    @FunctionalInterface private interface Operation<T>{T run()throws IOException;}
    private <T> T locked(Operation<T> op)throws IOException{
        var stripe=STRIPES[Math.floorMod(binding.lockKey().hashCode(),STRIPES.length)];
        // Nonreentrant and nonblocking: even a second instance on this lane
        // cannot open another descriptor for the protected inode.
        if(!stripe.tryAcquire())throw refused();
        try{
            roots();
            try(var channel=FileChannel.open(lockFile,StandardOpenOption.WRITE,NOFOLLOW);
                var held=channel.tryLock()){
                if(held==null||!held.isValid())throw refused();
                roots();
                var result=op.run();
                roots();
                if(!held.isValid())throw refused();
                return result;
            }catch(OverlappingFileLockException busy){throw refused();}
        }finally{stripe.release();}
    }
    private void inventory(Set<String> expected)throws IOException{
        roots();
        try(var stream=Files.newDirectoryStream(directory)){
            var seen=new HashSet<String>();
            for(Path path:stream){
                String name=path.getFileName().toString();
                if(seen.size()>=expected.size()||!expected.contains(name)||!seen.add(name))throw refused();
            }
            if(!expected.equals(seen))throw refused();
        }
        roots();
    }
    private byte[] readSealed(Object expectedKey)throws IOException{
        var before=regular(payload,SEALED);
        int cap=FundingTransferIntentCodec.MAX_BYTES;
        if(!expectedKey.equals(before.fileKey())||before.size()<1||before.size()>cap)throw refused();
        try(var in=Files.newInputStream(payload,StandardOpenOption.READ,NOFOLLOW)){
            byte[] bytes=in.readNBytes(cap+1);
            var after=regular(payload,SEALED);
            if(bytes.length!=before.size()||after.size()!=before.size()
                ||!expectedKey.equals(after.fileKey())
                ||!before.lastModifiedTime().equals(after.lastModifiedTime()))throw refused();
            return bytes;
        }
    }
    private static PosixFileAttributes attrs(Path p)throws IOException{
        return Files.readAttributes(p,PosixFileAttributes.class,NOFOLLOW);
    }
    private static boolean unixMode(Path path,int expected)throws IOException{
        var mode=Files.getAttribute(path,"unix:mode",NOFOLLOW);
        return mode instanceof Integer n&&(n&07777)==expected;
    }
    private PosixFileAttributes regular(Path path,Set<PosixFilePermission> exactMode)throws IOException{
        var a=attrs(path);
        if(!a.isRegularFile()||a.isSymbolicLink()||a.fileKey()==null
            ||!owner.equals(a.owner())||!exactMode.equals(a.permissions())
            ||!unixMode(path,exactMode.equals(SEALED)?0400:0600)
            ||!Integer.valueOf(1).equals(Files.getAttribute(path,"unix:nlink",NOFOLLOW)))throw refused();
        return a;
    }
    private Object directoryIdentity()throws IOException{
        Path cursor=directory.getRoot();
        if(cursor==null)throw refused();
        var top=attrs(cursor);
        if(!top.isDirectory()||top.isSymbolicLink())throw refused();
        for(Path component:directory){
            cursor=cursor.resolve(component);
            var a=attrs(cursor);
            if(!a.isDirectory()||a.isSymbolicLink())throw refused();
        }
        var a=attrs(directory);
        if(!a.isDirectory()||a.isSymbolicLink()||a.fileKey()==null||!owner.equals(a.owner())
            ||!DIRECTORY.equals(a.permissions())||!unixMode(directory,0700))throw refused();
        return a.fileKey();
    }
    private void roots()throws IOException{
        if(!binding.directoryKey().equals(directoryIdentity()))throw refused();
        var lock=regular(lockFile,WRITABLE);
        if(lock.size()!=0||!binding.lockKey().equals(lock.fileKey()))throw refused();
    }
    private static IOException refused(){return new IOException("funding prepared-intent store refused");}
}
