package fr.tlc.expedition.core;

import java.io.*;
import java.nio.ByteBuffer;
import java.nio.channels.FileChannel;
import java.nio.channels.OverlappingFileLockException;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.nio.file.attribute.*;
import java.util.*;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtAccounter;
import net.minecraft.nbt.NbtIo;
import fr.tlc.expedition.core.PersonalNotebookSavedData.Expected;
import fr.tlc.expedition.core.PersonalNotebookSavedData.Scope;

/** Inactive Linux/POSIX owner store. Both roots and all three fixed files
 * must already exist and be trusted. The separate witness directory is not
 * in the data restore domain. Cooperating writers share one pre-provisioned
 * stable lock. No same-UID attacker, hostile ancestor or NFS guarantee. */
public final class PosixNotebookAuthority implements PersonalNotebookOwner.Authority {
    private static final LinkOption NOFOLLOW=LinkOption.NOFOLLOW_LINKS;
    private static final Set<PosixFilePermission> DIR_MODE=PosixFilePermissions.fromString("rwx------");
    private static final Set<PosixFilePermission> FILE_MODE=PosixFilePermissions.fromString("rw-------");
    private static final int MAX_NBT=8192,MAX_WITNESS=384;
    private static final Object[] STRIPES=new Object[64];
    // POSIX may release a process-held lock when ANY descriptor on the same
    // inode closes, even if a nested tryLock failed. Refuse all same-thread
    // nested lock operations before opening a descriptor (one classloader).
    private static final ThreadLocal<Boolean> LOCKED=new ThreadLocal<>();
    static{Arrays.setAll(STRIPES,i->new Object());}
    private final Path dataRoot,witnessRoot,dataFile,witnessFile,lockFile;
    private final UserPrincipal owner;
    private final Scope scope;
    private final HolderLookup.Provider registry;
    private final Object dataKey,witnessKey,lockKey;

    public PosixNotebookAuthority(Path dataRoot,Path witnessRoot,UserPrincipal expectedOwner,Scope scope,
                                  HolderLookup.Provider registry)throws IOException{
        this.dataRoot=normalized(dataRoot);this.witnessRoot=normalized(witnessRoot);
        if(this.dataRoot.startsWith(this.witnessRoot)||this.witnessRoot.startsWith(this.dataRoot))throw denied();
        owner=Objects.requireNonNull(expectedOwner);this.scope=Objects.requireNonNull(scope);
        this.registry=Objects.requireNonNull(registry);
        dataKey=directoryIdentity(this.dataRoot);witnessKey=directoryIdentity(this.witnessRoot);
        if(dataKey.equals(witnessKey))throw denied();
        dataFile=this.dataRoot.resolve("notebook.nbt");
        witnessFile=this.witnessRoot.resolve("notebook.witness");
        lockFile=this.witnessRoot.resolve("notebook.lock");
        var lock=regular(lockFile);if(lock.size()!=0)throw denied();lockKey=lock.fileKey();
        // Pre-provisioned only, no creation or fallback.
        regular(dataFile);regular(witnessFile);
    }
    private static IOException denied(){return new IOException("private notebook storage refused");}
    private static Path normalized(Path path)throws IOException{
        if(path==null||!path.isAbsolute()||!path.equals(path.normalize())||path.getNameCount()==0)throw denied();
        return path;
    }
    private static PosixFileAttributes attrs(Path p)throws IOException{
        return Files.readAttributes(p,PosixFileAttributes.class,NOFOLLOW);
    }
    private Object directoryIdentity(Path root)throws IOException{
        Path cursor=root.getRoot();
        if(cursor==null||!attrs(cursor).isDirectory())throw denied();
        for(Path component:root){
            cursor=cursor.resolve(component);var a=attrs(cursor);
            if(!a.isDirectory()||a.isSymbolicLink())throw denied();
        }
        var a=attrs(root);
        if(a.fileKey()==null||!a.owner().equals(owner)||!a.permissions().equals(DIR_MODE))throw denied();
        return a.fileKey();
    }
    private PosixFileAttributes regular(Path path)throws IOException{
        var a=attrs(path);
        if(!a.isRegularFile()||a.isSymbolicLink()||a.fileKey()==null||!a.owner().equals(owner)||
            !a.permissions().equals(FILE_MODE)||!Integer.valueOf(1).equals(Files.getAttribute(path,"unix:nlink",NOFOLLOW)))throw denied();
        return a;
    }
    private void roots()throws IOException{
        if(!dataKey.equals(directoryIdentity(dataRoot))||!witnessKey.equals(directoryIdentity(witnessRoot)))throw denied();
        var a=regular(lockFile);if(!lockKey.equals(a.fileKey())||a.size()!=0)throw denied();
    }
    private void inventory(Path root,Set<String> exact)throws IOException{
        try(var stream=Files.newDirectoryStream(root)){
            var seen=new HashSet<String>();
            for(Path p:stream)if(seen.size()>=exact.size()||!exact.contains(p.getFileName().toString())||!seen.add(p.getFileName().toString()))throw denied();
            if(!seen.equals(exact))throw denied();
        }
    }
    private void cleanInventory()throws IOException{
        inventory(dataRoot,Set.of("notebook.nbt"));
        inventory(witnessRoot,Set.of("notebook.witness","notebook.lock"));
    }
    private byte[] read(Path path,int cap)throws IOException{
        var before=regular(path);if(before.size()<1||before.size()>cap)throw denied();
        try(var in=Files.newInputStream(path,StandardOpenOption.READ,NOFOLLOW)){
            byte[] raw=in.readNBytes(cap+1);var after=regular(path);
            if(raw.length!=before.size()||after.size()!=before.size()||!before.fileKey().equals(after.fileKey())
                ||!before.lastModifiedTime().equals(after.lastModifiedTime()))throw denied();
            return raw;
        }
    }
    private byte[] witness(Expected expected){
        return ("TLC_NOTEBOOK_WITNESS_1\n"+scope.world()+"\n"+scope.lineage()+"\n"+scope.catalogue()+"\n"+
                scope.trial()+"\n"+expected.revision()+"\n"+expected.digest()+"\n").getBytes(StandardCharsets.US_ASCII);
    }
    private Expected authoritative()throws IOException{
        byte[] raw=read(witnessFile,MAX_WITNESS);
        String[] parts=new String(raw,StandardCharsets.US_ASCII).split("\n",-1);
        try{
            if(parts.length!=8||!parts[0].equals("TLC_NOTEBOOK_WITNESS_1")||!parts[1].equals(scope.world().toString())
                ||!parts[2].equals(scope.lineage().toString())||!parts[3].equals(scope.catalogue())
                ||!parts[4].equals(scope.trial().toString())||!parts[5].matches("0|[1-9][0-9]{0,18}")
                ||!parts[6].matches("[0-9a-f]{64}")||!parts[7].isEmpty())throw denied();
            var e=new Expected(scope,Long.parseLong(parts[5]),parts[6]);
            if(!Arrays.equals(raw,witness(e)))throw denied();return e;
        }catch(IllegalArgumentException ex){throw denied();}
    }
    private byte[] serialize(PersonalNotebookSavedData data)throws IOException{
        var buffer=new ByteArrayOutputStream();
        try(var out=new DataOutputStream(buffer)){NbtIo.write(data.save(new CompoundTag(),registry),out);}
        var raw=buffer.toByteArray();if(raw.length<1||raw.length>MAX_NBT)throw denied();return raw;
    }
    private PersonalNotebookSavedData strictData(byte[] raw,Expected expected)throws IOException{
        if(raw.length<1||raw.length>MAX_NBT)throw denied();
        try(var input=new DataInputStream(new ByteArrayInputStream(raw))){
            var tag=NbtIo.read(input,new NbtAccounter(65536,8));
            if(tag==null||input.read()!=-1)throw denied();
            var value=PersonalNotebookSavedData.load(tag,expected);
            if(value.isDirty()||!expected.equals(value.expected())||!Arrays.equals(raw,serialize(value)))throw denied();
            return value;
        }catch(RuntimeException refused){throw denied();}
    }
    private PersonalNotebookSavedData current()throws IOException{
        roots();cleanInventory();
        Expected e=authoritative();
        var data=strictData(read(dataFile,MAX_NBT),e);
        if(!e.equals(authoritative()))throw denied();
        return data;
    }
    @FunctionalInterface private interface Operation<T>{T run()throws IOException;}
    private <T> T locked(Operation<T> op)throws IOException{
        if(Boolean.TRUE.equals(LOCKED.get()))throw denied();
        synchronized(STRIPES[Math.floorMod(lockKey.hashCode(),STRIPES.length)]){
            LOCKED.set(Boolean.TRUE);
            try{
                roots();
                try(var channel=FileChannel.open(lockFile,StandardOpenOption.WRITE,NOFOLLOW);
                    var held=channel.tryLock()){
                    if(held==null||!held.isValid())throw denied();
                    roots();
                    T result=op.run();
                    if(!held.isValid())throw denied();
                    return result;
                }catch(OverlappingFileLockException busy){throw denied();}
            }finally{LOCKED.remove();}
        }
    }
    private void forceFile(Path file)throws IOException{
        var before=regular(file);
        try(var channel=FileChannel.open(file,StandardOpenOption.WRITE,NOFOLLOW)){channel.force(true);}
        var after=regular(file);if(!before.fileKey().equals(after.fileKey())||before.size()!=after.size())throw denied();
    }
    private static void forceDir(Path dir)throws IOException{
        try(var channel=FileChannel.open(dir,StandardOpenOption.READ,NOFOLLOW)){channel.force(true);}
    }
    private PersonalNotebookSavedData settledData()throws IOException{
        var first=current();
        // A previous rename might have returned uncertain after fsync. In a
        // consistent pair, make both selected files and directories durable.
        forceFile(dataFile);forceFile(witnessFile);forceDir(dataRoot);forceDir(witnessRoot);
        var second=current();
        if(!first.expected().equals(second.expected()))throw denied();
        return second;
    }
    @Override public Expected settled(Scope requested)throws IOException{
        if(!scope.equals(requested))throw denied();
        return locked(()->settledData().expected());
    }
    @Override public PersonalNotebookSavedData reopen(Expected requested)throws IOException{
        if(requested==null||!scope.equals(requested.scope()))throw denied();
        return locked(()->{
            var data=settledData();if(!requested.equals(data.expected()))throw denied();return data;
        });
    }
    @FunctionalInterface interface PrivateReadLease {
        boolean use(Expected exact,int ownBits)throws IOException;
    }
    /** Internal same-lane operation only; hold the existing independent
     * exclusive revision authority through one bounded operation. No snapshot
     * or other actor's bits escape. The operation must not reenter, schedule,
     * open lock files, perform persistence or call a mutable authority.
     * An exception after a native effect is uncertainty, never rollback. */
    boolean withSettledPersonal(Scope requested,UUID actor,PrivateReadLease operation)throws IOException{
        if(!scope.equals(requested)||actor==null||operation==null)throw denied();
        return locked(()->{
            var data=settledData();var exact=data.expected();
            boolean result=operation.use(exact,data.personal(actor).orElse(0));
            var after=current();
            if(!exact.equals(after.expected()))throw denied();
            return result;
        });
    }
    private Path temporary(Path root,byte[] raw)throws IOException{
        // A failed prepare leaves an orphan, never silently ignored or reused.
        Path path=Files.createTempFile(root,".notebook-candidate-",".tmp",PosixFilePermissions.asFileAttribute(FILE_MODE));
        regular(path);
        try(var out=FileChannel.open(path,StandardOpenOption.WRITE,NOFOLLOW)){
            var b=ByteBuffer.wrap(raw);
            while(b.hasRemaining())if(out.write(b)<=0)throw denied();
            out.force(true);
        }
        if(!Arrays.equals(raw,read(path,Math.max(MAX_NBT,MAX_WITNESS))))throw denied();
        return path;
    }
    @Override public void commit(Expected prior,PersonalNotebookSavedData next)throws IOException{
        if(prior==null||next==null||!next.isDirty()||!scope.equals(prior.scope())||!scope.equals(next.expected().scope())
            ||prior.revision()==Long.MAX_VALUE||next.expected().revision()!=prior.revision()+1)throw denied();
        byte[] nextRaw=serialize(next);Expected wanted=next.expected();strictData(nextRaw,wanted);
        locked(()->{
            var previous=settledData();if(!prior.equals(previous.expected()))throw denied();
            byte[] priorRaw=read(dataFile,MAX_NBT);byte[] priorWitness=read(witnessFile,MAX_WITNESS);
            strictData(priorRaw,prior);
            if(!Arrays.equals(priorWitness,witness(prior)))throw denied();
            Path d=temporary(dataRoot,nextRaw), w=temporary(witnessRoot,witness(wanted));
            roots();
            inventory(dataRoot,Set.of("notebook.nbt",d.getFileName().toString()));
            inventory(witnessRoot,Set.of("notebook.witness","notebook.lock",w.getFileName().toString()));
            if(!Arrays.equals(priorRaw,read(dataFile,MAX_NBT))||!Arrays.equals(priorWitness,read(witnessFile,MAX_WITNESS))
                ||!prior.equals(authoritative()))throw denied();
            // The two roots are deliberately NOT an atomic transaction. Data is
            // replaced first and made durable. A crash before witness publication
            // leaves mismatch / orphan and is a strict HOLD, never old fallback.
            Files.move(d,dataFile,StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);
            forceDir(dataRoot);
            roots();if(!prior.equals(authoritative())||!Arrays.equals(nextRaw,read(dataFile,MAX_NBT)))throw denied();
            Files.move(w,witnessFile,StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);
            forceDir(witnessRoot);
            if(!wanted.equals(settledData().expected()))throw denied();
            // No deletion/cleanup, retry, or rollback on exceptional exit.
            return null;
        });
    }
}
