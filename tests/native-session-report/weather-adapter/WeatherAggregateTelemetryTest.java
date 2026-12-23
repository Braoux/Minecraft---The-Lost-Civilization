package fr.tlc.weather.lab;

import java.nio.charset.StandardCharsets;
import static fr.tlc.weather.lab.WeatherAggregateTelemetry.*;

public final class WeatherAggregateTelemetryTest {
    private static int checks=0;
    private static void check(boolean b){if(!b)throw new AssertionError("synthetic check failed");checks++;}
    private static void refused(Runnable r){
        try{r.run();throw new AssertionError("synthetic refusal missing");}
        catch(IllegalStateException expected){checks++;}
    }
    private static Binding binding(Mode m){return new Binding("0.2.0-prequalification","a".repeat(64),"b".repeat(64),"c".repeat(64),"d".repeat(32),"e".repeat(32),m);}
    private static WeatherAggregateTelemetry fixture(){return synthetic(binding(Mode.SYNTHETIC));}
    private static String raw(WeatherAggregateTelemetry t){return new String(t.terminal(),StandardCharsets.US_ASCII);}
    private static boolean count(String s,Metric m,int n){return s.contains("\""+m.name()+"\":{\"value\":"+n+",\"coverage\":\"partial\"");}
    public static void main(String[] args)throws Exception {
        refused(()->openNative(binding(Mode.PLAYER)));
        refused(()->openNative(binding(Mode.CLOSED_SMOKE)));
        refused(()->new Binding("bad","a".repeat(64),"b".repeat(64),"c".repeat(64),"d".repeat(32),"e".repeat(32),Mode.SYNTHETIC));
        WeatherState clear=new WeatherState(false,false,false);
        WeatherState rain=new WeatherState(true,false,false);
        WeatherState storm=new WeatherState(true,true,false);
        WeatherAggregateTelemetry t=fixture();
        t.postTick(1,1,true);t.postTick(1,1,true);t.postTick(2,1,true);
        t.systemApplied(Command.RESET,2,false);refused(()->t.readback(121,clear));t.readback(122,clear);
        t.recognizedCommand(Command.RAIN,1,true);t.appliedCommand(123);
        t.recognizedCommand(Command.STORM,1,true);t.appliedCommand(124); // replaces RAIN
        t.readback(244,storm);refused(()->t.readback(244,storm));
        t.recognizedCommand(Command.STORM,1,true);t.refusedCommand();
        t.systemApplied(Command.CLEAR,245,true);t.readback(365,clear);
        t.actorSample(false,1,true);t.actorSample(true,1,true);
        t.recognizedCommand(Command.RESET,1,true);t.appliedCommand(366);t.readback(486,clear);
        String out=raw(t);
        check(out.contains("\"source\":\"simulated\",\"mode\":\"fixture\""));
        check(out.contains("\"ticks_observed\":{\"value\":null"));check(out.contains("\"authenticated_peak\":{\"value\":null"));
        check(count(out,Metric.actor_weather_command_attempt,4));
        check(count(out,Metric.actor_weather_command_applied,3));
        check(count(out,Metric.actor_weather_command_refused,1));
        check(count(out,Metric.weather_command_verified,2));
        check(count(out,Metric.weather_command_superseded,1));
        check(count(out,Metric.weather_state_transition_observed,2));
        check(count(out,Metric.weather_storm_safety_cancel,1));
        check(count(out,Metric.weather_restore_observed,2));
        check(count(out,Metric.actor_reset_request,1));
        check(count(out,Metric.actor_weather_sample_request,2));
        check(count(out,Metric.actor_weather_sample_verified,1));
        check(count(out,Metric.actor_weather_sample_refused,1));
        refused(t::terminal);refused(()->t.actorSample(true,1,true));
        WeatherAggregateTelemetry u=fixture();
        u.recognizedCommand(Command.RAIN,1,true);u.appliedCommand(1);
        refused(()->u.readback(121,clear));u.readbackUnknown(121);
        String unknown=raw(u);
        check(unknown.contains("\"weather_command_verified\":{\"value\":null,\"coverage\":\"unavailable\",\"failures\":1}"));
        check(unknown.contains("\"weather_state_transition_observed\":{\"value\":null,\"coverage\":\"unavailable\",\"failures\":1}"));
        WeatherAggregateTelemetry v=fixture();
        v.recognizedCommand(Command.RESET,1,false);v.applicationUnknown();
        String fail=raw(v);check(fail.contains("\"actor_weather_command_applied\":{\"value\":null,\"coverage\":\"unavailable\",\"failures\":1}"));
        WeatherAggregateTelemetry w=fixture();w.postTick(1,1,true);w.postTick(3,1,true);w.scopeLost();w.recognizedCommand(Command.RAIN,1,true);
        String frozen=raw(w);check(frozen.contains("\"actor_weather_command_attempt\":{\"value\":null"));
        WeatherAggregateTelemetry x=fixture();x.recognizedCommand(Command.RAIN,1,true);x.appliedCommand(1);
        String pending=raw(x);check(pending.contains("\"weather_command_verified\":{\"value\":null,\"coverage\":\"unavailable\",\"failures\":1}"));
        WeatherAggregateTelemetry capped=fixture();
        for(int i=0;i<MAX_COUNT;i++)capped.actorSample(true,1,true);
        capped.actorSample(false,1,true);capped.recognizedCommand(Command.RAIN,1,true);
        String cappedRaw=raw(capped);
        check(count(cappedRaw,Metric.actor_weather_sample_request,MAX_COUNT));
        check(count(cappedRaw,Metric.actor_weather_sample_verified,MAX_COUNT));
        check(cappedRaw.contains("\"actor_weather_sample_refused\":{\"value\":null"));
        check(cappedRaw.contains("\"actor_weather_command_attempt\":{\"value\":null"));
        WeatherAggregateTelemetry y=fixture();refused(()->y.actorSample(true,0,true));
        try{y.publishTerminal(java.nio.file.Path.of("/synthetic/no-write"));throw new AssertionError("publication hardblock missing");}
        catch(IllegalStateException expected){checks++;}
        System.out.println("TLC_WEATHER_AGGREGATE_PURE_PASS checks="+checks+" native=0");
        // For Python receiver parity only: synthetic receipt with synthetic pins.
        if(args.length==1&&args[0].equals("fixture-json"))System.out.print(out);
    }
}
