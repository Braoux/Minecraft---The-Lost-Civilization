package fr.tlc.unified;

import java.nio.file.*;
import java.nio.file.attribute.PosixFilePermissions;
import java.util.UUID;

/** Real Linux filesystem tests, no Minecraft and no claimed station execution. */
public final class SessionJournalTest {
    private static final UUID SESSION=UUID.fromString("11111111-1111-4111-8111-111111111111"),
        WORLD=UUID.fromString("22222222-2222-4222-8222-222222222222");
    private static final String HASH="a".repeat(64);
    private static void must(boolean condition){if(!condition)throw new AssertionError();}
    @FunctionalInterface interface Operation {void run()throws Exception;}
    private static void refused(Operation op)throws Exception{
        try{op.run();}catch(java.io.IOException|IllegalArgumentException expected){return;}throw new AssertionError();
    }
    private static Path root(Path parent,String name)throws Exception{
        return Files.createDirectory(parent.resolve(name),
            PosixFilePermissions.asFileAttribute(PosixFilePermissions.fromString("rwx------")));
    }
    private static Path file(Path root){return root.resolve("session-"+SESSION).resolve("events.ndjson");}
    public static void main(String[] args)throws Exception{
        Path parent=Path.of(args[0]);
        Path good=root(parent,"good");
        SessionJournal journal=SessionJournal.open(good,SESSION,WORLD,HASH);
        must(journal.record(SessionJournal.Event.CREATE_ENTER,SessionJournal.Outcome.PASS));
        must(journal.record(SessionJournal.Event.CREATE_RESET,SessionJournal.Outcome.BLOCKED));
        must(journal.record(SessionJournal.Event.CREATE_RESET,SessionJournal.Outcome.PASS));
        must(journal.record(SessionJournal.Event.RAIL_RETURN,SessionJournal.Outcome.FAIL));
        boolean[] cross={true};Thread worker=new Thread(()->cross[0]=journal.record(SessionJournal.Event.RAIL_ENTER,SessionJournal.Outcome.PASS));
        worker.start();worker.join();must(!cross[0]);
        must(journal.finish(SessionJournal.EndReason.SERVER_STOP));
        must(journal.isClosed()&&!journal.finish(SessionJournal.EndReason.SERVER_STOP));
        must(!journal.record(SessionJournal.Event.RAIL_ENTER,SessionJournal.Outcome.PASS));
        byte[] before=Files.readAllBytes(file(good));
        refused(()->SessionJournal.open(good,SESSION,WORLD,HASH));
        must(java.util.Arrays.equals(before,Files.readAllBytes(file(good))));
        must(Files.getPosixFilePermissions(file(good)).equals(PosixFilePermissions.fromString("rw-------")));
        // Extended vocabulary fixture, not an actual game route. The old
        // six-event journal above remains byte-shape compatible.
        Path extended=root(parent,"extended");
        SessionJournal stock=SessionJournal.open(extended,SESSION,WORLD,HASH);
        String[] stationNames={"GROUND","TRAIN","CREW120","NAVAL","SUB415","CIVILAIR","SPACE","DISCOVERY","CAMP"};
        must(SessionJournal.Event.values().length==6+2*stationNames.length);
        for(String name:stationNames){
            must(stock.record(SessionJournal.Event.valueOf(name+"_ENTER"),SessionJournal.Outcome.PASS));
            must(stock.record(SessionJournal.Event.valueOf(name+"_RETURN"),SessionJournal.Outcome.BLOCKED));
            refused(()->SessionJournal.Event.valueOf(name+"_RESET"));
            refused(()->SessionJournal.Event.valueOf(name+"_PILOT"));
        }
        must(stock.finish(SessionJournal.EndReason.SERVER_STOP));
        Path stockInterrupted=root(parent,"stock-interrupted");
        SessionJournal partialStock=SessionJournal.open(stockInterrupted,SESSION,WORLD,HASH);
        must(partialStock.record(SessionJournal.Event.SUB415_ENTER,SessionJournal.Outcome.PASS));
        must(partialStock.record(SessionJournal.Event.SPACE_RETURN,SessionJournal.Outcome.FAIL));
        Path bad=root(parent,"bad");
        refused(()->SessionJournal.open(bad,SESSION,SESSION,HASH));
        refused(()->SessionJournal.open(bad,SESSION,new UUID(0,0),HASH));
        refused(()->SessionJournal.open(bad,SESSION,WORLD,"secret"));
        Files.setPosixFilePermissions(bad,PosixFilePermissions.fromString("rwxrwx---"));
        refused(()->SessionJournal.open(bad,SESSION,WORLD,HASH));
        Path alias=parent.resolve("alias");Files.createSymbolicLink(alias,good);
        refused(()->SessionJournal.open(alias,SESSION,WORLD,HASH));
        Path occupied=root(parent,"occupied");Files.createSymbolicLink(occupied.resolve("session-"+SESSION),good);
        refused(()->SessionJournal.open(occupied,SESSION,WORLD,HASH));
        Path interrupted=root(parent,"interrupted");
        SessionJournal incomplete=SessionJournal.open(interrupted,SESSION,WORLD,HASH);
        must(incomplete.record(SessionJournal.Event.RAIL_ENTER,SessionJournal.Outcome.BLOCKED));
        Path changed=root(parent,"changed");
        SessionJournal changedJournal=SessionJournal.open(changed,SESSION,WORLD,HASH);
        Path moved=file(changed).resolveSibling("old.ndjson");Files.move(file(changed),moved);
        Files.createSymbolicLink(file(changed),moved);byte[] partial=Files.readAllBytes(moved);
        must(!changedJournal.record(SessionJournal.Event.RAIL_ENTER,SessionJournal.Outcome.PASS)&&changedJournal.isClosed());
        must(java.util.Arrays.equals(partial,Files.readAllBytes(moved)));
        Path linked=root(parent,"linked");
        SessionJournal linkedJournal=SessionJournal.open(linked,SESSION,WORLD,HASH);
        Path hard=file(linked).resolveSibling("link.ndjson");Files.createLink(hard,file(linked));
        must(!linkedJournal.finish(SessionJournal.EndReason.SERVER_STOP)&&linkedJournal.isClosed());
        Path cap=root(parent,"cap");
        SessionJournal capped=SessionJournal.open(cap,SESSION,WORLD,HASH);
        for(int i=0;i<4094;i++)must(capped.record(SessionJournal.Event.CREATE_ENTER,SessionJournal.Outcome.BLOCKED));
        must(!capped.record(SessionJournal.Event.CREATE_ENTER,SessionJournal.Outcome.PASS)&&capped.isClosed());
    }
}
