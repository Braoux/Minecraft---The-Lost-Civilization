package fr.tlc.expedition.core;

import java.io.*;
import java.nio.ByteBuffer;
import java.nio.channels.FileChannel;
import java.nio.channels.OverlappingFileLockException;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.nio.file.attribute.*;
import java.security.*;
import java.util.*;
import java.util.concurrent.Semaphore;
import fr.tlc.expedition.core.FundingPreparedIntentStore.Binding;
import fr.tlc.expedition.core.FundingPreparedIntentStore.Reservation;
import fr.tlc.expedition.core.FundingPreparedIntentStore.Purpose;

/**
 * Single immutable reservation in a dedicated external Linux/POSIX root.
 * The actual independent antirollback authority is NOT implemented here.
 * Its durable one-shot decision must precede every local authority write.
 * Directory separation/metadata do not prove a separate backup/restore
 * domain. No inventory, move, receipt, effect, transfer or settlement.
 */
public final class FundingOneShotReservationAuthority implements FundingPreparedIntentStore.Authority {
    private static final LinkOption NOFOLLOW=LinkOption.NOFOLLOW_LINKS;
    private static final Set<PosixFilePermission> DIRECTORY=PosixFilePermissions.fromString("rwx------");
    private static final Set<PosixFilePermission> WRITABLE=PosixFilePermissions.fromString("rw-------");
    private static final Set<PosixFilePermission> SEALED=PosixFilePermissions.fromString("r--------");
    private static final String LOCK="reservation.lock", ONCE="reservation.once", CLOSED="reservation.closed";
    private static final int MAX_BYTES=1024;
    private static final UUID ZERO=new UUID(0,0);
    private static final Semaphore[] STRIPES=new Semaphore[64];
    static{Arrays.setAll(STRIPES,i->new Semaphore(1));}

    /** Persistent stage of the INDEPENDENT antirollback witness, not a local
     * derived authorization. The only possible evolution is to inspection. */
    public enum Stage { RESERVED_ONCE, INSPECTION_ONLY }
    public record ExternalBinding(Path directory,UserPrincipal owner,Object directoryKey,Object lockKey,String commitment){
        @Override public String toString(){return "FundingExternalBinding[redacted]";}
    }
    public record Anchored(UUID reservationId,String externalBinding,String localBinding,String recordDigest,Stage stage){
        public Anchored{
            if(!id(reservationId)||!pin(externalBinding)||!pin(localBinding)||!pin(recordDigest)||stage==null)
                throw new IllegalArgumentException("reservation witness refused");
        }
        @Override public String toString(){return "FundingReservationWitness[redacted]";}
    }
    public enum WriteKind { CREATE_RESERVATION, CREATE_CLOSURE }
    /** Distinct independently durable one-shot write grant. The authority
     * must have irrevocably burned it to this exact writer attempt BEFORE
     * entry, even if the operation refuses or the process crashes without a
     * file. A historical read witness cannot substitute for either grant. */
    public record WriteGrant(UUID grantId,UUID reservationId,UUID writerAttempt,WriteKind kind,
            String externalBinding,String localBinding,String recordDigest){
        public WriteGrant{
            if(!id(grantId)||!id(reservationId)||!id(writerAttempt)||kind==null
                ||grantId.equals(reservationId)||grantId.equals(writerAttempt)
                ||!pin(externalBinding)||!pin(localBinding)||!pin(recordDigest))
                throw new IllegalArgumentException("reservation write grant refused");
        }
        @Override public String toString(){return "FundingReservationWriteGrant[redacted]";}
    }
    /** Current independently retained durable stage/content, selected only
     * by external identity and reservation ID. Never derive from the records
     * this authority reads. Globally forbid reuse/regression/restore of a
     * retired reservation, including before a record exists. Read-only,
     * synchronous/nonreentrant on the exact owner lane; MUST NOT open either
     * lock inode or mutate local/unrelated state. Real provider remains HOLD. */
    @FunctionalInterface public interface IndependentAnchor {
        Optional<Anchored> current(ExternalBinding exactExternal,UUID reservationId)throws IOException;
        /** Read-only retrieval of the separate, already burned, independent
         * write grant. Do not mint, renew or consume on this callback; never
         * reissue for the same reservation/root/kind after attempt, refusal
         * or process loss, irrespective of record/marker absence. Existing
         * witness-only providers cannot authorize any file creation. */
        default Optional<WriteGrant> writeGrant(ExternalBinding exactExternal,UUID reservationId,WriteKind kind)
                throws IOException{return Optional.empty();}
    }
    private record Node(Object key,long device,long inode,long uid,long size,FileTime modified){
        boolean sameInode(Node other){return device==other.device&&inode==other.inode;}
        @Override public String toString(){return "ReservationNode[redacted]";}
    }
    private record Local(Binding exact,Node directory,Node lock,String commitment){
        @Override public String toString(){return "ReservationLocal[redacted]";}
    }
    private record Read(Reservation reservation,byte[] raw,String digest,Object key){
        @Override public String toString(){return "ReservationRead[redacted]";}
    }

    private final Path directory,lockFile,onceFile,closedFile;
    private final UserPrincipal owner;
    private final Thread lane;
    private final Node externalRoot,externalLock;
    private final ExternalBinding external;
    private final IndependentAnchor anchor;
    // Separate exact instance nonces for the two irreversible file-creation
    // attempts, never the local intent-store prepareAttempt or a read anchor.
    private final UUID reservationWriterAttempt=UUID.randomUUID();
    private final UUID closureWriterAttempt=UUID.randomUUID();
    private boolean busy,reserveSpent,closeSpent,blocked,inspectionObserved;
    private UUID seenId,seenReservationGrant,seenClosureGrant;
    private String seenDigest;

    /** Existing external private root and stable empty lock, no provisioning.
     * Host proves separate custody/restore domain and local POSIX filesystem. */
    public FundingOneShotReservationAuthority(Path root,UserPrincipal expectedOwner,IndependentAnchor anchor)throws IOException{
        try{
            if(!normalized(root)||expectedOwner==null||anchor==null)throw refused();
            directory=root;owner=expectedOwner;this.anchor=anchor;lane=Thread.currentThread();
            lockFile=directory.resolve(LOCK);onceFile=directory.resolve(ONCE);closedFile=directory.resolve(CLOSED);
            externalRoot=directoryNode(directory);externalLock=fileNode(lockFile,WRITABLE);
            if(externalLock.size()!=0||externalRoot.sameInode(externalLock))throw refused();
            external=new ExternalBinding(directory,owner,externalRoot.key(),externalLock.key(),
                bindingDigest("TLC_FUNDING_EXTERNAL_1",directory,null,externalRoot,externalLock));
            roots();
        }catch(IOException|RuntimeException|LinkageError failure){throw refused();}
    }
    public ExternalBinding externalBinding(){return external;}
    public UUID reservationWriterAttempt(){return reservationWriterAttempt;}
    public UUID closureWriterAttempt(){return closureWriterAttempt;}
    public boolean blocked(){return Thread.currentThread()!=lane||blocked;}

    /** Content commitments offered to the trusted independent anchor owner.
     * These values are proposed, not authority or confirmation of custody. */
    public record ProposedCommitments(String externalBinding,String localBinding,String recordDigest){
        public ProposedCommitments{
            if(!pin(externalBinding)||!pin(localBinding)||!pin(recordDigest))
                throw new IllegalArgumentException("reservation commitment refused");
        }
        @Override public String toString(){return "FundingReservationCommitments[redacted]";}
    }
    /** Pure record preparation plus bounded metadata checks only; computes
     * what the external independent authority must durably reserve BEFORE
     * reserveOnce. This commitment is not itself a durable witness or permit. */
    public ProposedCommitments commitmentFor(Reservation intended)throws IOException{
        if(!enter())throw refused();
        try{
            if(intended==null||intended.purpose()!=Purpose.PREPARE_ONCE)throw refused();
            Local local=local(intended.binding());
            return new ProposedCommitments(external.commitment(),local.commitment(),digest(record(intended,local)));
        }catch(IOException|RuntimeException|LinkageError invalid){throw refused();}
        finally{busy=false;}
    }

    /** Explicit single external record preparation, no replay even on same
     * bytes. The independent durable reservation/attempt is ALREADY fenced
     * before entry. Direct CREATE_NEW; any failed attempt stays fail-closed. */
    public void reserveOnce(Reservation intended)throws IOException{
        if(Thread.currentThread()!=lane||blocked||busy||reserveSpent||closeSpent||inspectionObserved||seenId!=null)
            throw refused();
        busy=true;reserveSpent=true;boolean complete=false;
        try{
            if(intended==null||intended.purpose()!=Purpose.PREPARE_ONCE)throw refused();
            Local local=local(intended.binding());
            byte[] raw=record(intended,local);String digest=digest(raw);
            locked(()->{
                requireAnchor(intended.reservationId(),local,digest,Stage.RESERVED_ONCE);
                var grant=writeGrant(intended.reservationId(),local,digest,WriteKind.CREATE_RESERVATION);
                Check fresh=()->{
                    requireAnchor(intended.reservationId(),local,digest,Stage.RESERVED_ONCE);
                    requireWriteGrant(grant,local);
                };
                inventory(Set.of(LOCK));localCurrent(local);
                Object written=writeNew(onceFile,raw,Set.of(LOCK),Set.of(LOCK,ONCE),fresh);
                fresh.run();
                inventory(Set.of(LOCK,ONCE));localCurrent(local);
                if(!Arrays.equals(readSealed(onceFile,written),raw))throw refused();
                remember(intended.reservationId(),digest,Stage.RESERVED_ONCE);
                return null;
            });
            complete=true;
        }catch(IOException|RuntimeException|LinkageError invalid){throw refused();}
        finally{if(!complete)blocked=true;busy=false;}
    }

    /** Explicit irreversible external inspection marker, only after the
     * independent witness has already advanced irreversibly. Never performs
     * a local intent inspection, transfer or recovery. A stale/partial marker
     * refuses; never overwrite, remove or retry a closure on this owner. */
    public void sealInspectionOnly(Binding exactLocal,UUID reservationId)throws IOException{
        if(Thread.currentThread()!=lane||blocked||busy||closeSpent)throw refused();
        busy=true;reserveSpent=true;closeSpent=true;inspectionObserved=true;boolean complete=false;
        try{
            Local local=local(exactLocal);
            locked(()->{
                inventory(Set.of(LOCK,ONCE));
                var stored=readReservation(local,reservationId,Purpose.INSPECTION_ONLY);
                requireAnchor(reservationId,local,stored.digest(),Stage.INSPECTION_ONLY);
                var grant=writeGrant(reservationId,local,stored.digest(),WriteKind.CREATE_CLOSURE);
                Check fresh=()->{
                    requireAnchor(reservationId,local,stored.digest(),Stage.INSPECTION_ONLY);
                    requireWriteGrant(grant,local);
                };
                var marker=closure(local,reservationId,stored.digest());
                Object written=writeNew(closedFile,marker,Set.of(LOCK,ONCE),Set.of(LOCK,ONCE,CLOSED),fresh);
                fresh.run();
                inventory(Set.of(LOCK,ONCE,CLOSED));localCurrent(local);
                if(!Arrays.equals(readSealed(onceFile,stored.key()),stored.raw())
                    ||!Arrays.equals(readSealed(closedFile,written),marker))throw refused();
                remember(reservationId,stored.digest(),Stage.INSPECTION_ONLY);
                return null;
            });
            complete=true;
        }catch(IOException|RuntimeException|LinkageError invalid){throw refused();}
        finally{if(!complete)blocked=true;busy=false;}
    }

    /**
     * Read-only existing provider called by FundingPreparedIntentStore while
     * it holds its local lock: take external lock only and NEVER open/acquire
     * the local lock inode (metadata only). No missing-file initialization.
     * Independent witness must still be exact and monotonic; absence, partial
     * record/marker, scope loss, regression or error never grants a permit.
     */
    @Override public Optional<Reservation> current(Binding exactLocal,UUID reservationId)throws IOException{
        if(!enter())return Optional.empty();
        boolean complete=false;
        try{
            if(!id(reservationId))throw refused();
            Local local=local(exactLocal);
            var result=locked(()->{
                var first=independent(reservationId,local);
                Stage stage=first.stage();
                if(inspectionObserved&&stage!=Stage.INSPECTION_ONLY)throw refused();
                if(stage==Stage.INSPECTION_ONLY)inspectionObserved=true;
                var files=stage==Stage.RESERVED_ONCE?Set.of(LOCK,ONCE):Set.of(LOCK,ONCE,CLOSED);
                inventory(files);
                var stored=readReservation(local,reservationId,
                    stage==Stage.RESERVED_ONCE?Purpose.PREPARE_ONCE:Purpose.INSPECTION_ONLY);
                if(!stored.digest().equals(first.recordDigest()))throw refused();
                byte[] marker=stage==Stage.INSPECTION_ONLY?closure(local,reservationId,stored.digest()):null;
                Object markerKey=marker==null?null:fileNode(closedFile,SEALED).key();
                if(marker!=null&&!Arrays.equals(marker,readSealed(closedFile,markerKey)))throw refused();
                requireAnchor(reservationId,local,stored.digest(),stage);
                inventory(files);localCurrent(local);
                byte[] second=readSealed(onceFile,stored.key());
                if(!Arrays.equals(second,stored.raw())
                    ||(marker!=null&&!Arrays.equals(marker,readSealed(closedFile,markerKey))))throw refused();
                remember(reservationId,stored.digest(),stage);
                reserveSpent=true;
                return Optional.of(stored.reservation());
            });
            complete=true;return result;
        }catch(IOException|RuntimeException|LinkageError invalid){return Optional.empty();}
        finally{if(!complete)blocked=true;busy=false;}
    }

    private boolean enter(){
        if(Thread.currentThread()!=lane||busy||blocked)return false;
        busy=true;return true;
    }
    private void remember(UUID id,String digest,Stage stage)throws IOException{
        if((seenId!=null&&!seenId.equals(id))||(seenDigest!=null&&!seenDigest.equals(digest))
            ||(inspectionObserved&&stage!=Stage.INSPECTION_ONLY))throw refused();
        seenId=id;seenDigest=digest;
        if(stage==Stage.INSPECTION_ONLY)inspectionObserved=true;
    }
    private Anchored independent(UUID id,Local local)throws IOException{
        if(!id(id)||(seenId!=null&&!seenId.equals(id)))throw refused();
        roots();localCurrent(local);
        var found=anchor.current(external,id);
        if(found==null||found.isEmpty())throw refused();
        var e=found.get();
        if(!id.equals(e.reservationId())||!external.commitment().equals(e.externalBinding())
            ||!local.commitment().equals(e.localBinding())
            ||(seenDigest!=null&&!seenDigest.equals(e.recordDigest()))
            ||(inspectionObserved&&e.stage()!=Stage.INSPECTION_ONLY))throw refused();
        roots();localCurrent(local);return e;
    }
    private void requireAnchor(UUID id,Local local,String digest,Stage stage)throws IOException{
        var e=independent(id,local);
        if(stage!=e.stage()||!digest.equals(e.recordDigest()))throw refused();
    }

    private WriteGrant writeGrant(UUID id,Local local,String digest,WriteKind kind)throws IOException{
        roots();localCurrent(local);
        var found=anchor.writeGrant(external,id,kind);
        if(found==null||found.isEmpty())throw refused();
        var grant=found.get();
        UUID writer=kind==WriteKind.CREATE_RESERVATION?reservationWriterAttempt:closureWriterAttempt;
        if(!id.equals(grant.reservationId())||grant.kind()!=kind||!writer.equals(grant.writerAttempt())
            ||!external.commitment().equals(grant.externalBinding())
            ||!local.commitment().equals(grant.localBinding())||!digest.equals(grant.recordDigest()))throw refused();
        roots();localCurrent(local);
        // Keep the two grant identities distinct even within this owner.
        // Global uniqueness/nonreissuance across owner replacement belongs
        // to the independently durable authority, not these local fences.
        UUID same=kind==WriteKind.CREATE_RESERVATION?seenReservationGrant:seenClosureGrant;
        UUID other=kind==WriteKind.CREATE_RESERVATION?seenClosureGrant:seenReservationGrant;
        if((same!=null&&!same.equals(grant.grantId()))||grant.grantId().equals(other))throw refused();
        if(kind==WriteKind.CREATE_RESERVATION)seenReservationGrant=grant.grantId();
        else seenClosureGrant=grant.grantId();
        return grant;
    }
    private void requireWriteGrant(WriteGrant expected,Local local)throws IOException{
        if(!expected.equals(writeGrant(expected.reservationId(),local,expected.recordDigest(),expected.kind())))
            throw refused();
    }

    /** Canonical private ASCII record, only scopes/identities/commitments.
     * No path text or live inventory fields persisted here; root commitments
     * include exact observed Linux device/inode/owner and normalized path. */
    private byte[] record(Reservation r,Local local)throws IOException{
        if(!local.exact().equals(r.binding()))throw refused();
        return ascii("TLC_FUNDING_RESERVATION_1\n"+external.commitment()+"\n"+local.commitment()+"\n"
            +r.binding().lineage()+"\n"+r.reservationId()+"\n"+r.prepareAttempt()+"\n"
            +r.world()+"\n"+r.dimension()+"\n"+r.work()+"\n"+r.receipt()+"\n"+r.commitment()+"\n");
    }
    private Read readReservation(Local local,UUID expectedId,Purpose purpose)throws IOException{
        Object key=fileNode(onceFile,SEALED).key();
        byte[] raw=readSealed(onceFile,key);
        for(byte b:raw)if(b!=10&&(b<32||b>126))throw refused();
        String[] parts=new String(raw,StandardCharsets.US_ASCII).split("\n",-1);
        if(parts.length!=12||!parts[0].equals("TLC_FUNDING_RESERVATION_1")
            ||!parts[1].equals(external.commitment())||!parts[2].equals(local.commitment())
            ||!parts[3].equals(local.exact().lineage().toString())||!parts[4].equals(expectedId.toString())
            ||!parts[11].isEmpty())throw refused();
        try{
            var value=new Reservation(local.exact(),UUID.fromString(parts[4]),UUID.fromString(parts[5]),
                UUID.fromString(parts[6]),parts[7],UUID.fromString(parts[8]),UUID.fromString(parts[9]),parts[10],purpose);
            if(!Arrays.equals(raw,record(value,local)))throw refused();
            return new Read(value,raw,digest(raw),key);
        }catch(IllegalArgumentException invalid){throw refused();}
    }
    private byte[] closure(Local local,UUID id,String digest)throws IOException{
        return ascii("TLC_FUNDING_INSPECTION_ONLY_1\n"+external.commitment()+"\n"+local.commitment()+"\n"+id+"\n"+digest+"\n");
    }
    private static byte[] ascii(String text)throws IOException{
        byte[] bytes=text.getBytes(StandardCharsets.US_ASCII);
        if(bytes.length<1||bytes.length>MAX_BYTES||!text.equals(new String(bytes,StandardCharsets.US_ASCII)))throw refused();
        return bytes;
    }
    private static MessageDigest sha(){
        try{return MessageDigest.getInstance("SHA-256");}
        catch(NoSuchAlgorithmException unavailable){throw new IllegalStateException("funding reservation digest unavailable");}
    }
    private static String digest(byte[] raw){return HexFormat.of().formatHex(sha().digest(raw));}
    private static String bindingDigest(String domain,Path root,UUID lineage,Node dir,Node lock)throws IOException{
        var md=sha();
        try(var out=new DataOutputStream(new DigestOutputStream(OutputStream.nullOutputStream(),md))){
            out.writeUTF(domain);out.writeUTF(root.toString());
            if(lineage!=null){out.writeLong(lineage.getMostSignificantBits());out.writeLong(lineage.getLeastSignificantBits());}
            for(Node node:List.of(dir,lock)){out.writeLong(node.device());out.writeLong(node.inode());out.writeLong(node.uid());}
        }
        return HexFormat.of().formatHex(md.digest());
    }

    @FunctionalInterface private interface Check{void run()throws IOException;}
    /** Direct CREATE_NEW, no overwrite/rename/delete/repair/cleanup. Called
     * with external lock held and exact independent stage already selected. */
    private Object writeNew(Path path,byte[] bytes,Set<String> before,Set<String> after,Check fresh)throws IOException{
        inventory(before);fresh.run();
        try(var dir=FileChannel.open(directory,StandardOpenOption.READ,NOFOLLOW)){
            dir.force(true);fresh.run();inventory(before);roots();
            final Object written;
            try(var out=FileChannel.open(path,Set.of(StandardOpenOption.WRITE,StandardOpenOption.CREATE_NEW,NOFOLLOW),
                    PosixFilePermissions.asFileAttribute(WRITABLE))){
                var first=fileNode(path,WRITABLE);
                if(first.size()!=0||first.sameInode(externalLock))throw refused();
                written=first.key();var raw=ByteBuffer.wrap(bytes);
                while(raw.hasRemaining())if(out.write(raw)<=0)throw refused();
                out.force(true);fresh.run();inventory(after);
                var prior=fileNode(path,WRITABLE);
                if(!written.equals(prior.key())||prior.size()!=bytes.length)throw refused();
                var view=Files.getFileAttributeView(path,PosixFileAttributeView.class,NOFOLLOW);
                if(view==null)throw refused();view.setPermissions(SEALED);
                var sealed=fileNode(path,SEALED);
                if(!written.equals(sealed.key())||sealed.size()!=bytes.length)throw refused();
                out.force(true);
            }
            dir.force(true);fresh.run();inventory(after);
            if(!Arrays.equals(readSealed(path,written),bytes))throw refused();
            fresh.run();inventory(after);
            if(!Arrays.equals(readSealed(path,written),bytes))throw refused();
            return written;
        }
    }

    @FunctionalInterface private interface Operation<T>{T run()throws IOException;}
    private <T> T locked(Operation<T> op)throws IOException{
        // Nonreentrant JVM gate before ANY external lock descriptor is opened.
        // Do not share the inode with another owner; local lock is never opened.
        var stripe=STRIPES[Math.floorMod(externalLock.key().hashCode(),STRIPES.length)];
        if(!stripe.tryAcquire())throw refused();
        try{
            roots();
            try(var c=FileChannel.open(lockFile,StandardOpenOption.WRITE,NOFOLLOW);var held=c.tryLock()){
                if(held==null||!held.isValid())throw refused();
                roots();var value=op.run();roots();
                if(!held.isValid())throw refused();return value;
            }catch(OverlappingFileLockException contention){throw refused();}
        }finally{stripe.release();}
    }

    private Local local(Binding exact)throws IOException{
        if(exact==null||!id(exact.lineage())||!normalized(exact.directory())||!owner.equals(exact.owner())
            ||exact.directory().startsWith(directory)||directory.startsWith(exact.directory()))throw refused();
        roots();
        var dir=directoryNode(exact.directory());
        // Metadata ONLY, never open local intent.lock or intent.prepared.
        var lock=fileNode(exact.directory().resolve("intent.lock"),WRITABLE);
        if(!exact.directoryKey().equals(dir.key())||!exact.lockKey().equals(lock.key())||lock.size()!=0
            ||dir.sameInode(lock)||dir.sameInode(externalRoot)||dir.sameInode(externalLock)
            ||lock.sameInode(externalRoot)||lock.sameInode(externalLock))throw refused();
        return new Local(exact,dir,lock,bindingDigest("TLC_FUNDING_LOCAL_1",exact.directory(),exact.lineage(),dir,lock));
    }
    private void localCurrent(Local expected)throws IOException{
        var actual=local(expected.exact());
        if(!actual.commitment().equals(expected.commitment())
            ||!actual.directory().key().equals(expected.directory().key())
            ||!actual.lock().key().equals(expected.lock().key()))throw refused();
    }
    private void roots()throws IOException{
        var root=directoryNode(directory);var lock=fileNode(lockFile,WRITABLE);
        if(!root.key().equals(externalRoot.key())||!root.sameInode(externalRoot)||root.uid()!=externalRoot.uid()
            ||!lock.key().equals(externalLock.key())||!lock.sameInode(externalLock)||lock.uid()!=externalLock.uid()
            ||lock.size()!=0)throw refused();
    }
    private void inventory(Set<String> exact)throws IOException{
        roots();
        try(var entries=Files.newDirectoryStream(directory)){
            var seen=new HashSet<String>();
            for(Path p:entries){
                String name=p.getFileName().toString();
                if(seen.size()>=exact.size()||!exact.contains(name)||!seen.add(name))throw refused();
            }
            if(!seen.equals(exact))throw refused();
        }
        roots();
    }
    private byte[] readSealed(Path path,Object expectedKey)throws IOException{
        var before=fileNode(path,SEALED);
        if(expectedKey==null||!expectedKey.equals(before.key())||before.size()<1||before.size()>MAX_BYTES)throw refused();
        try(var in=Files.newInputStream(path,StandardOpenOption.READ,NOFOLLOW)){
            byte[] bytes=in.readNBytes(MAX_BYTES+1);var after=fileNode(path,SEALED);
            if(bytes.length!=before.size()||before.size()!=after.size()||!before.key().equals(after.key())
                ||!before.sameInode(after)||!before.modified().equals(after.modified()))throw refused();
            return bytes;
        }
    }
    /** Deliberately narrow portable-to-this-Linux-host ASCII paths. No
     * ambiguous text serialization, relative/normalized aliases, or long input. */
    private static boolean normalized(Path root){
        if(root==null||!root.isAbsolute()||!root.equals(root.normalize())||root.getNameCount()==0)return false;
        var name=root.toString();return name.length()<=512&&name.matches("/[A-Za-z0-9_./-]+");
    }
    private static PosixFileAttributes attrs(Path p)throws IOException{
        return Files.readAttributes(p,PosixFileAttributes.class,NOFOLLOW);
    }
    private Node directoryNode(Path root)throws IOException{
        if(!normalized(root))throw refused();
        Path p=root.getRoot();var top=attrs(p);
        if(!top.isDirectory()||top.isSymbolicLink())throw refused();
        for(Path component:root){
            p=p.resolve(component);var a=attrs(p);
            if(!a.isDirectory()||a.isSymbolicLink())throw refused();
        }
        return node(root,DIRECTORY,0700,true);
    }
    private Node fileNode(Path path,Set<PosixFilePermission> mode)throws IOException{
        return node(path,mode,mode.equals(SEALED)?0400:0600,false);
    }
    private Node node(Path path,Set<PosixFilePermission> permissions,int mode,boolean directory)throws IOException{
        var a=attrs(path);
        if(a.isSymbolicLink()||(directory?!a.isDirectory():!a.isRegularFile())||a.fileKey()==null
            ||!owner.equals(a.owner())||!permissions.equals(a.permissions()))throw refused();
        Map<String,Object> unix=Files.readAttributes(path,"unix:dev,ino,uid,mode,nlink",NOFOLLOW);
        if(!(unix.get("dev") instanceof Number dev)||!(unix.get("ino") instanceof Number ino)
            ||!(unix.get("uid") instanceof Number uid)||!(unix.get("mode") instanceof Integer bits)
            ||(bits&07777)!=mode||ino.longValue()==0
            ||(!directory&&!Integer.valueOf(1).equals(unix.get("nlink"))))throw refused();
        var after=attrs(path);
        if(after.isSymbolicLink()||(directory?!after.isDirectory():!after.isRegularFile())
            ||!a.fileKey().equals(after.fileKey())||!owner.equals(after.owner())||!permissions.equals(after.permissions())
            ||a.size()!=after.size()||!a.lastModifiedTime().equals(after.lastModifiedTime()))throw refused();
        return new Node(a.fileKey(),dev.longValue(),ino.longValue(),uid.longValue(),a.size(),a.lastModifiedTime());
    }
    private static boolean id(UUID id){return id!=null&&!ZERO.equals(id);}
    private static boolean pin(String digest){return digest!=null&&digest.matches("[0-9a-f]{64}");}
    private static IOException refused(){return new IOException("funding reservation authority refused");}
}
