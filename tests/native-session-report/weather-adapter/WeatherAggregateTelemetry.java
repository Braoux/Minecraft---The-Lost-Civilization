package fr.tlc.weather.lab;

import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.nio.file.attribute.*;
import java.util.*;
import static java.nio.file.LinkOption.NOFOLLOW_LINKS;

/** Inactive candidate for future weather host. No Minecraft API calls or external I/O
 * except explicitly reviewed terminal publication. No actor identity is supplied here. */
final class WeatherAggregateTelemetry {
    private static final boolean ACTIVATION_REVIEWED=false;
    static final int MAX_TICKS=432_000, MAX_COUNT=1_000_000;
    enum Mode { PLAYER, CLOSED_SMOKE, SYNTHETIC }
    enum Command { CLEAR, RAIN, STORM, DAY, NIGHT, RESET }
    enum Metric {
        actor_reset_request,actor_reset_refused,
        actor_weather_command_attempt,actor_weather_command_refused,actor_weather_command_applied,
        weather_command_verified,weather_command_superseded,weather_state_transition_observed,
        actor_weather_sample_request,actor_weather_sample_verified,actor_weather_sample_refused,
        weather_storm_safety_cancel,weather_restore_observed
    }
    record Binding(String version,String releaseSha,String seedSha,String hostSha,String session,String generation,Mode mode) {
        Binding {
            need(version!=null&&version.matches("[0-9]{1,3}\\.[0-9]{1,3}\\.[0-9]{1,3}(-prequalification)?"));
            for(String hash:Arrays.asList(releaseSha,seedSha,hostSha))need(hash!=null&&hash.matches("[a-f0-9]{64}"));
            for(String id:Arrays.asList(session,generation))need(id!=null&&id.matches("[a-f0-9]{32}")&&!id.equals("0".repeat(32)));
            need(!session.equals(generation)&&mode!=null);
        }
    }
    record WeatherState(boolean rain,boolean thunder,boolean night) {
        WeatherState { need(!thunder||rain); }
    }
    private static void need(boolean b){if(!b)throw new IllegalStateException("weather aggregate refused");}
    private static final class Counter {
        Integer value;int failures;boolean partial;
        final int cap;
        Counter(int cap){this.cap=cap;}
        void observeZero(){if(value==null)value=0;}
        void add(){
            observeZero();
            if(value<cap)value++;else fail();
        }
        void maximum(int n){need(n>=0&&n<=cap);observeZero();if(n>value)value=n;}
        void fail(){partial=true;if(failures<MAX_COUNT)failures++;}
        void markPartial(){partial=true;}
        String json(){return "{\"value\":"+(value==null?"null":value)+",\"coverage\":\""+(value==null?"unavailable":partial?"partial":"complete")+"\",\"failures\":"+failures+"}";}
    }
    private final Binding binding;
    private final Thread owner;
    private final EnumMap<Metric,Counter> counters=new EnumMap<>(Metric.class);
    private final Counter ticks=new Counter(MAX_TICKS),peak=new Counter(4);
    private long observedTick=-1;
    private boolean frozen=false,closed=false;
    private WeatherState previousVerified;
    private record Pending(Command command,boolean actor,long due) {}
    private Pending pending;
    private Command recognized; // one recognized actor command awaiting apply/refusal
    private WeatherAggregateTelemetry(Binding binding){
        this.binding=Objects.requireNonNull(binding);owner=Thread.currentThread();
        for(Metric m:Metric.values()){Counter c=new Counter(MAX_COUNT);c.markPartial();counters.put(m,c);}
        // Event coverage remains conservative partial when first observed until
        // actual hook coverage is independently qualified. Actor metrics are
        // unavailable in smoke; zero is never fabricated by constructor.
    }
    static WeatherAggregateTelemetry openNative(Binding b){
        need(ACTIVATION_REVIEWED&&b.mode()!=Mode.SYNTHETIC);
        return new WeatherAggregateTelemetry(b);
    }
    static WeatherAggregateTelemetry synthetic(Binding b){need(b.mode()==Mode.SYNTHETIC);return new WeatherAggregateTelemetry(b);}
    private void thread(){need(Thread.currentThread()==owner&&!closed);}
    private boolean active(){thread();return !frozen;}
    private void add(Metric m){
        Counter c=counters.get(m);c.add();
        // Keep this callback atomic: finish its paired outcomes, then no later
        // callback can record more observations. Terminal remains available.
        if(c.value>=MAX_COUNT){partialAll();frozen=true;}
    }
    private void fail(Metric m){counters.get(m).fail();}
    private void partialAll(){
        ticks.markPartial();peak.markPartial();
        counters.values().forEach(Counter::markPartial);
    }
    /** One post-tick after actual scoped host identity check. Count only real, active
     * authenticated ServerPlayers in the future caller. No ID or object is retained. */
    void postTick(long tick,int authenticated,boolean completeCount){
        if(!active())return;
        need(tick>=0&&authenticated>=0&&authenticated<=4);
        need(binding.mode()!=Mode.CLOSED_SMOKE||authenticated==0);
        if(tick==observedTick)return; // duplicated observer callback, not another tick
        need(observedTick<0||tick>observedTick);
        if(observedTick>=0&&tick-observedTick!=1)partialAll();
        observedTick=tick;
        // A simulated receipt cannot assert native ticks or authenticated actors.
        if(binding.mode()!=Mode.SYNTHETIC){
            if(ticks.value!=null&&ticks.value>=MAX_TICKS){partialAll();frozen=true;return;}
            ticks.add();peak.maximum(authenticated);
            if(!completeCount)peak.fail();
            if(ticks.value>=MAX_TICKS){partialAll();frozen=true;}
        }
    }
    private void actorCount(int authenticated,boolean completeCount){
        need(authenticated>=1&&authenticated<=4);
        if(binding.mode()!=Mode.SYNTHETIC){peak.maximum(authenticated);if(!completeCount)peak.fail();}
    }
    /** Called only AFTER the exact recognized player click guard; actor eligibility
     * is checked in WeatherLab before this hook, not inferred from a packet. */
    void recognizedCommand(Command c,int authenticated,boolean completeCount){
        if(!active())return;
        need(binding.mode()!=Mode.CLOSED_SMOKE&&c!=null&&recognized==null);
        actorCount(authenticated,completeCount);
        recognized=c;add(Metric.actor_weather_command_attempt);
        if(c==Command.RESET)add(Metric.actor_reset_request);
    }
    void refusedCommand(){
        if(!active())return;
        need(recognized!=null);add(Metric.actor_weather_command_refused);
        if(recognized==Command.RESET)add(Metric.actor_reset_refused);
        recognized=null;
    }
    /** After actual stock setters completed. Failure is a separate observation,
     * not a positive application. Replacing pending demand is not verification. */
    void appliedCommand(long tick){
        if(!active())return;
        need(recognized!=null&&tick>=0&&tick<=Long.MAX_VALUE-120);
        add(Metric.actor_weather_command_applied);
        replacePending(recognized,true,tick+120);
        recognized=null;
    }
    void applicationUnknown(){
        if(!active())return;
        need(recognized!=null);
        fail(Metric.actor_weather_command_applied);
        fail(Metric.weather_command_verified);
        if(recognized==Command.RESET)fail(Metric.weather_restore_observed);
        recognized=null;
        if(pending!=null){if(pending.actor())fail(Metric.weather_command_superseded);pending=null;}
        previousVerified=null;fail(Metric.weather_state_transition_observed);
    }
    /** System RESET during scoped enable or actual smoke state apply.
     * System application is never an actor attempt/applied count. */
    void systemApplied(Command c,long tick,boolean stormSafetyCancel){
        if(!active())return;
        need(c!=null&&tick>=0&&tick<=Long.MAX_VALUE-120);
        need(!stormSafetyCancel||c==Command.CLEAR);
        if(stormSafetyCancel)add(Metric.weather_storm_safety_cancel);
        replacePending(c,false,tick+120);
    }
    private void replacePending(Command c,boolean actor,long due){
        if(pending!=null&&pending.actor())add(Metric.weather_command_superseded);
        pending=new Pending(c,actor,due);
    }
    /** ONLY on same exact scoped host after native ready() at due tick. A
     * supplied state is a projection of actual rain/thunder/day observations,
     * not the desired command. Early or duplicate callbacks refuse. */
    void readback(long tick,WeatherState state){
        if(!active())return;
        need(pending!=null&&tick>=pending.due()&&state!=null);
        // Ensure readback actually matches the command's affected native field.
        boolean matches=switch(pending.command()){
            case CLEAR -> !state.rain()&&!state.thunder();
            case RAIN -> state.rain()&&!state.thunder();
            case STORM -> state.rain()&&state.thunder();
            case DAY -> !state.night();
            case NIGHT -> state.night();
            case RESET -> !state.rain()&&!state.thunder()&&!state.night();
        };
        need(matches);
        if(pending.actor())add(Metric.weather_command_verified);
        if(pending.command()==Command.RESET)add(Metric.weather_restore_observed);
        if(previousVerified!=null){
            counters.get(Metric.weather_state_transition_observed).observeZero();
            if(!previousVerified.equals(state))add(Metric.weather_state_transition_observed);
        }
        previousVerified=state;pending=null;
    }
    void readbackUnknown(long tick){
        if(!active())return;
        need(pending!=null&&tick>=pending.due());
        if(pending.actor())fail(Metric.weather_command_verified);
        if(pending.command()==Command.RESET)fail(Metric.weather_restore_observed);
        previousVerified=null;fail(Metric.weather_state_transition_observed);pending=null;
    }
    /** Only for a recognized actor SAMPLE click, after the actual ready() result. */
    void actorSample(boolean ready,int authenticated,boolean completeCount){
        if(!active())return;
        need(binding.mode()!=Mode.CLOSED_SMOKE);
        actorCount(authenticated,completeCount);
        add(Metric.actor_weather_sample_request);
        add(ready?Metric.actor_weather_sample_verified:Metric.actor_weather_sample_refused);
    }
    /** Any observed scope/thread/fixture discontinuity, before host fail-closed.
     * Historical counts remain; coverage no longer claims the complete window. */
    void scopeLost(){
        if(!active())return;
        partialAll();
        ticks.fail();peak.fail();
        for(Counter c:counters.values())c.fail();
        frozen=true;
    }
    /** Sequence 0 terminal only; no intermediate file/checkpoint authority.
     * No additional events can mutate this snapshot after closure. */
    byte[] terminal(){
        thread();
        if(recognized!=null||pending!=null){partialAll();if(recognized!=null)fail(Metric.actor_weather_command_applied);
            if(pending!=null&&pending.actor())fail(Metric.weather_command_verified);}
        closed=true;
        StringBuilder s=new StringBuilder("{\"schema\":2,\"profile\":\"weather\"");
        field(s,"release_version",binding.version());field(s,"release_sha256",binding.releaseSha());
        field(s,"seed_sha256",binding.seedSha());field(s,"host_sha256",binding.hostSha());
        field(s,"session_id",binding.session());field(s,"generation",binding.generation());
        field(s,"source",binding.mode()==Mode.SYNTHETIC?"simulated":"native_host");
        field(s,"mode",binding.mode()==Mode.SYNTHETIC?"fixture":binding.mode()==Mode.PLAYER?"player":"closed_smoke");
        s.append(",\"sequence\":0,\"phase\":\"terminal\",\"ticks_observed\":").append(ticks.json())
            .append(",\"authenticated_peak\":").append(peak.json()).append(",\"metrics\":{");
        boolean first=true;
        for(var e:counters.entrySet()){
            if(!first)s.append(',');first=false;s.append('"').append(e.getKey().name()).append("\":").append(e.getValue().json());
        }
        byte[] raw=s.append("}}\n").toString().getBytes(StandardCharsets.US_ASCII);need(raw.length<=16384);return raw;
    }
    private static void field(StringBuilder s,String key,String value){s.append(",\"").append(key).append("\":\"").append(value).append('"');}
    /** Candidate publication; future trusted launcher creates exact owned root +
     * telemetry child. Only Linux POSIX local filesystem; no Windows raw paths. */
    void publishTerminal(Path ownedRoot)throws IOException {
        thread();need(ACTIVATION_REVIEWED&&binding.mode()!=Mode.SYNTHETIC);
        Path root=ownedRoot.toAbsolutePath().normalize();
        need(root.equals(ownedRoot)&&root.equals(root.toRealPath())&&root.getFileName().toString().equals("tlc-weather-lab-"+binding.generation()));
        Path dir=root.resolve("telemetry");
        need(dir.equals(dir.toRealPath())&&Files.isDirectory(dir,NOFOLLOW_LINKS));
        for(Path p:List.of(root,dir)){
            var attr=Files.readAttributes(p,PosixFileAttributes.class,NOFOLLOW_LINKS);
            need(attr.isDirectory()&&!attr.isSymbolicLink()&&attr.permissions().equals(PosixFilePermissions.fromString("rwx------")));
            need(attr.owner().equals(Files.getOwner(root,NOFOLLOW_LINKS)));
        }
        try(var stream=Files.newDirectoryStream(dir)){need(!stream.iterator().hasNext());}
        Path staging=dir.resolve("aggregate.pending"),dest=dir.resolve("aggregate.json");
        byte[] raw=terminal();
        // CREATE_NEW, no overwrite. Hard-link publication is an exclusive atomic
        // directory insertion; remove staging name before fsync. No fallback.
        try(FileChannel f=FileChannel.open(staging,Set.of(StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE,NOFOLLOW_LINKS),
                    PosixFilePermissions.asFileAttribute(PosixFilePermissions.fromString("rw-------")))){
            ByteBuffer b=ByteBuffer.wrap(raw);while(b.hasRemaining())f.write(b);f.force(true);
        }
        Files.createLink(dest,staging);
        Files.delete(staging);
        try(FileChannel fd=FileChannel.open(dir,StandardOpenOption.READ)){fd.force(true);}
        // Future caller only emits fixed terminal-publication marker after this returns.
        // If any operation fails: fail closed; never remove a visible receipt.
    }
}
