package fr.tlc.unified;

import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.nio.file.attribute.*;
import java.time.Instant;
import java.time.temporal.ChronoUnit;
import java.util.Objects;
import java.util.Set;
import java.util.UUID;
import java.util.regex.Pattern;

/** Local, bounded observations sink for the future guarded common player host.
 * Does not register events, authorize or execute stations, read world/player data,
 * or publish reports. Caller supplies independently verified synthetic binding and
 * invokes record only after actual authenticated attempt and native postcondition.
 * Owner-private Linux staging is required; launcher must verify ownership, clean
 * stop and exact journal before invoking the separate untrusted-data aggregator. */
final class SessionJournal {
    private static final int MAX_EVENTS=4096, MAX_BYTES=2<<20;
    private static final Pattern SHA=Pattern.compile("[a-f0-9]{64}");
    private static final Set<PosixFilePermission> DIR_MODE=PosixFilePermissions.fromString("rwx------"),
        FILE_MODE=PosixFilePermissions.fromString("rw-------");
    // Additional station events are transit observations only; SPACE is
    // the surface fixture. No piloting, reset or campaign progression implied.
    enum Event {
        CREATE_ENTER("create","enter"), CREATE_RETURN("create","return"),CREATE_RESET("create","reset"),
        RAIL_ENTER("rail","enter"), RAIL_RETURN("rail","return"),RAIL_RESET("rail","reset"),
        GROUND_ENTER("ground","enter"), GROUND_RETURN("ground","return"),
        TRAIN_ENTER("train","enter"), TRAIN_RETURN("train","return"),
        CREW120_ENTER("crew120","enter"), CREW120_RETURN("crew120","return"),
        NAVAL_ENTER("naval","enter"), NAVAL_RETURN("naval","return"),
        SUB415_ENTER("sub415","enter"), SUB415_RETURN("sub415","return"),
        CIVILAIR_ENTER("civilair","enter"), CIVILAIR_RETURN("civilair","return"),
        SPACE_ENTER("space","enter"), SPACE_RETURN("space","return"),
        DISCOVERY_ENTER("discovery","enter"), DISCOVERY_RETURN("discovery","return"),
        CAMP_ENTER("camp","enter"), CAMP_RETURN("camp","return");
        private final String station,check;
        Event(String station,String check){this.station=station;this.check=check;}
    }
    enum Outcome {
        PASS("pass"),FAIL("fail"),BLOCKED("blocked");
        private final String wire; Outcome(String wire){this.wire=wire;}
    }
    enum EndReason {
        SERVER_STOP("server_stop"),ERROR("error");
        private final String wire; EndReason(String wire){this.wire=wire;}
    }
    private final Path root,dir,file;
    private final Object rootKey,dirKey,fileKey;
    private final UserPrincipal owner;
    private final FileChannel channel;
    private final Thread authority;
    private long bytes;
    private int events;
    private Instant last;
    private boolean closed;

    private SessionJournal(Path root,Path dir,Path file,Object rootKey,Object dirKey,Object fileKey,UserPrincipal owner,FileChannel channel){
        this.root=root;this.dir=dir;this.file=file;this.rootKey=rootKey;this.dirKey=dirKey;this.fileKey=fileKey;
        this.owner=owner;this.channel=channel;this.authority=Thread.currentThread();
    }
    private static void must(boolean c)throws IOException{if(!c)throw new IOException("session journal refused");}
    private static boolean synthetic(UUID id){return id!=null&&id.version()==4&&id.variant()==2&&!id.equals(new UUID(0,0));}
    private static BasicFileAttributes attributes(Path p)throws IOException{return Files.readAttributes(p,BasicFileAttributes.class,LinkOption.NOFOLLOW_LINKS);}
    private static void privateDirectory(Path p,Object key,UserPrincipal owner)throws IOException{
        var a=attributes(p);must(p.isAbsolute()&&p.normalize().equals(p)&&p.toRealPath().equals(p)&&a.isDirectory()&&!a.isSymbolicLink()
            &&key!=null&&key.equals(a.fileKey())&&owner.equals(Files.getOwner(p,LinkOption.NOFOLLOW_LINKS))
            &&DIR_MODE.equals(Files.getPosixFilePermissions(p,LinkOption.NOFOLLOW_LINKS)));
    }
    private static void syncDir(Path p)throws IOException{
        try(var c=FileChannel.open(p,StandardOpenOption.READ,LinkOption.NOFOLLOW_LINKS)){c.force(true);}
    }
    /** reportRoot is an already-owned, private, canonical staging directory, not arbitrary game/world path. */
    static SessionJournal open(Path reportRoot,UUID sessionId,UUID worldId,String profileSha256)throws IOException{
        if(!synthetic(sessionId)||!synthetic(worldId)||sessionId.equals(worldId)||profileSha256==null||!SHA.matcher(profileSha256).matches())
            throw new IllegalArgumentException("session binding refused");
        Objects.requireNonNull(reportRoot);
        var rootAttrs=attributes(reportRoot);var owner=Files.getOwner(reportRoot,LinkOption.NOFOLLOW_LINKS);
        privateDirectory(reportRoot,rootAttrs.fileKey(),owner);
        Path dir=reportRoot.resolve("session-"+sessionId),file=dir.resolve("events.ndjson");
        Files.createDirectory(dir,PosixFilePermissions.asFileAttribute(DIR_MODE));
        var dirAttrs=attributes(dir);
        privateDirectory(dir,dirAttrs.fileKey(),owner);syncDir(reportRoot);
        FileChannel c=FileChannel.open(file,Set.<OpenOption>of(StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS),PosixFilePermissions.asFileAttribute(FILE_MODE));
        try{
            var fileAttrs=attributes(file);
            SessionJournal journal=new SessionJournal(reportRoot,dir,file,rootAttrs.fileKey(),dirAttrs.fileKey(),fileAttrs.fileKey(),owner,c);
            journal.append("{\"event\":\"session_start\",\"journal_kind\":\"unified_native_player_host\",\"session\":\""+sessionId+"\",\"world\":\""+worldId+"\",\"profile_sha256\":\""+profileSha256+"\"",journal.stamp());
            syncDir(dir);return journal;
        }catch(IOException|RuntimeException failure){try{c.close();}catch(IOException ignored){}throw failure;}
    }
    private void verifyFile()throws IOException{
        privateDirectory(root,rootKey,owner);privateDirectory(dir,dirKey,owner);
        var a=attributes(file);
        must(file.toRealPath().equals(file)&&a.isRegularFile()&&!a.isSymbolicLink()&&fileKey!=null&&fileKey.equals(a.fileKey())&&a.size()==bytes
            &&owner.equals(Files.getOwner(file,LinkOption.NOFOLLOW_LINKS))&&FILE_MODE.equals(Files.getPosixFilePermissions(file,LinkOption.NOFOLLOW_LINKS))
            &&((Number)Files.getAttribute(file,"unix:nlink",LinkOption.NOFOLLOW_LINKS)).longValue()==1&&channel.position()==bytes&&channel.size()==bytes);
    }
    private Instant stamp()throws IOException{
        Instant now=Instant.now().truncatedTo(ChronoUnit.SECONDS);
        must(last==null||!now.isBefore(last));return now;
    }
    private void append(String fixedFields,Instant utc)throws IOException{
        must(Thread.currentThread()==authority&&!closed&&events<MAX_EVENTS);verifyFile();
        byte[] raw=(fixedFields+",\"utc\":\""+utc+"\"}\n").getBytes(StandardCharsets.US_ASCII);
        must(raw.length<=512&&bytes+raw.length<=MAX_BYTES);
        var buffer=ByteBuffer.wrap(raw);while(buffer.hasRemaining())must(channel.write(buffer)>0);
        channel.force(true);bytes+=raw.length;verifyFile();events++;last=utc;
    }
    /** Must be called on the owning server thread. No implicit success, and no retry after I/O failure. */
    synchronized boolean record(Event event,Outcome outcome){
        if(event==null||outcome==null||Thread.currentThread()!=authority||closed)return false;
        if(events>=MAX_EVENTS-1){finish(EndReason.ERROR);return false;}
        try{
            append("{\"event\":\"station_result\",\"station\":\""+event.station+"\",\"source\":\"server_observation\",\"check\":\""+event.check+"\",\"outcome\":\""+outcome.wire+"\"",stamp());
            return true;
        }catch(IOException|RuntimeException failure){closeIncomplete();return false;}
    }
    /** A terminal journal is only the host's session stop callback, never proof of clean native save. */
    synchronized boolean finish(EndReason reason){
        if(reason==null||Thread.currentThread()!=authority||closed)return false;
        try{
            append("{\"event\":\"session_end\",\"reason\":\""+reason.wire+"\"",stamp());
            channel.close();closed=true;return true;
        }catch(IOException|RuntimeException failure){closeIncomplete();return false;}
    }
    private void closeIncomplete(){closed=true;try{channel.close();}catch(IOException ignored){}}
    synchronized boolean isClosed(){return closed;}
}
