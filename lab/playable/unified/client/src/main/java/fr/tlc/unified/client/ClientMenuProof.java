package fr.tlc.unified.client;

import java.lang.management.ManagementFactory;
import java.lang.management.ThreadInfo;
import java.util.HashSet;
import java.util.Set;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.gui.components.Checkbox;
import net.minecraft.client.gui.components.Button;
import net.minecraft.network.chat.contents.TranslatableContents;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.client.gui.screens.AccessibilityOnboardingScreen;
import net.neoforged.fml.ModList;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.client.event.ScreenEvent;
import net.neoforged.neoforge.common.NeoForge;

/** Official ModDevGradle development client only; no account or server interaction. */
@Mod("tlc_unified_client_proof")
public final class ClientMenuProof {
    private int frames,onboardingFrames,otherFrames,safetyFrames,pressureFrames;
    private boolean safetyClosed,pressureClosed,firstRenderReported,safetyObserved,pressureObserved;
    private long otherSince;
    private Screen otherScreen;
    private final Set<String> screenTuples=new HashSet<>();
    private boolean onboardingClosed;
    private volatile boolean done;
    private volatile String screen="none";
    public ClientMenuProof(){
        if(Boolean.getBoolean("tlc.unified.client.proof")){
            NeoForge.EVENT_BUS.addListener(this::render);
            Thread.ofPlatform().daemon().name("tlc-client-diagnostics").start(this::watch);
        }
    }
    private static boolean mod(String id,String expected){
        return ModList.get().getModContainerById(id).map(m->expected.equals(m.getModInfo().getVersion().toString())).orElse(false);
    }
    // A native render-thread sample distinguishes a loading stall from a
    // missing title callback. Never print stack traces, thread IDs or paths.
    private static String category(StackTraceElement[] frames){
        for(StackTraceElement frame:frames){
            String c=frame.getClassName();
            if(c.startsWith("com.mojang.text2speech")||c.startsWith("com.sun.jna"))return "speech_or_jna";
            if(c.startsWith("org.lwjgl")||c.startsWith("com.mojang.blaze3d"))return "graphics";
            if(c.startsWith("com.mojang.authlib")||c.startsWith("java.net.")||c.startsWith("sun.nio.ch.Net"))return "network_or_auth";
            if(c.startsWith("foundry.veil"))return "veil";
            if(c.startsWith("net.caffeinemc"))return "sodium";
            if(c.startsWith("dev.ryanhcode"))return "sable_or_aeronautics";
            if(c.startsWith("net.minecraft.server.packs.resources")||c.startsWith("net.minecraft.client.resources"))return "resource_reload";
            if(c.startsWith("net.minecraft.client.gui.screens"))return "screen";
            if(c.startsWith("net.neoforged")||c.startsWith("net.minecraftforge"))return "mod_loader";
        }
        for(StackTraceElement frame:frames)
            if(frame.getClassName().startsWith("java.util.concurrent."))return "concurrency";
        return "other";
    }
    private void watch(){
        var bean=ManagementFactory.getThreadMXBean();
        for(int sample=1;sample<=12&&!done;sample++){
            try{Thread.sleep(20_000);}catch(InterruptedException e){Thread.currentThread().interrupt();return;}
            if(done)return;
            String state="ABSENT",family="none";
            for(ThreadInfo info:bean.getThreadInfo(bean.getAllThreadIds(),0)){
                if(info!=null&&info.getThreadName().equals("Render thread")){
                    ThreadInfo render=bean.getThreadInfo(info.getThreadId(),24);
                    if(render!=null){state=render.getThreadState().name();family=category(render.getStackTrace());}
                    break;
                }
            }
            System.out.printf("TLC_CLIENT_WATCH sample=%d state=%s family=%s screen=%s%n",sample,state,family,screen);
        }
    }
    // Keep diagnostics public and bounded: no raw components, arguments,
    // paths, screen object strings or stack traces.
    private static String identity(Object o){
        if(o==null)return "none";
        String n=o.getClass().getName();
        return n.length()<=160&&n.matches("[A-Za-z_$][A-Za-z0-9_$]*(?:\\.[A-Za-z_$][A-Za-z0-9_$]*)*")?n:"other";
    }
    private static String titleKey(Screen s){
        if(s==null)return "none";
        if(s.getTitle().getContents() instanceof TranslatableContents t){
            String key=t.getKey();
            if(key.length()<=100&&key.matches("(?:menu|gui|title|options|accessibility|multiplayer|connect|disconnect|resourcePack|neoforge|fml|forge|create|create_submarine|sodium|veil|sable)\\.[A-Za-z0-9_.-]+"))return key;
        }
        return "other";
    }
    private static String screenKind(Screen s){
        if(s==null)return "none";
        if(s instanceof TitleScreen)return "title";
        if(s instanceof AccessibilityOnboardingScreen)return "onboarding";
        if(s.getClass().getName().equals("com.maxenonyme.createsubmarine.submarine.client.DeepSeasSafetyScreen")&&titleKey(s).equals("create_submarine.safety.title"))return "safety";
        if(s.getClass().getName().equals("com.maxenonyme.createsubmarine.submarine.client.PressureModelScreen")&&titleKey(s).equals("create_submarine.pressure_choice.title"))return "pressure";
        return "other";
    }
    private static void phase(String stage,Screen actual){
        System.out.printf("TLC_CLIENT_PHASE stage=%s screen=%s%n",stage,screenKind(actual));
    }
    private void render(ScreenEvent.Render.Post e){
        if(done)return;
        boolean onboarding=e.getScreen() instanceof AccessibilityOnboardingScreen;
        boolean title=e.getScreen() instanceof TitleScreen;
        boolean safety=e.getScreen().getClass().getName().equals("com.maxenonyme.createsubmarine.submarine.client.DeepSeasSafetyScreen")
            &&titleKey(e.getScreen()).equals("create_submarine.safety.title");
        boolean pressure=e.getScreen().getClass().getName().equals("com.maxenonyme.createsubmarine.submarine.client.PressureModelScreen")
            &&titleKey(e.getScreen()).equals("create_submarine.pressure_choice.title");
        screen=title?"title":onboarding?"onboarding":safety?"safety":pressure?"pressure":"other";
        if(!title)frames=0;
        if(!onboarding)onboardingFrames=0;
        if(!safety)safetyFrames=0;
        if(!pressure)pressureFrames=0;
        Minecraft mc=Minecraft.getInstance();
        String tuple="event="+identity(e.getScreen())+" actual="+identity(mc.screen)+" overlay="+identity(mc.getOverlay())+" key="+titleKey(mc.screen);
        if(screenTuples.size()<8&&screenTuples.add(tuple))System.out.println("TLC_CLIENT_SCREEN "+tuple);
        if(mc.screen!=e.getScreen())return;
        if(!firstRenderReported){firstRenderReported=true;phase("first_render",mc.screen);}
        if(!title&&!onboarding&&!safety&&!pressure){
            if(otherScreen!=mc.screen){otherScreen=mc.screen;otherFrames=0;otherSince=System.nanoTime();}
            // Do not click or dismiss unknown UI. A stable real screen is
            // a diagnostic refusal, not a successful menu or loading proof.
            if(++otherFrames>=40&&System.nanoTime()-otherSince>=45_000_000_000L){
                done=true;System.out.println("TLC_UNIFIED_CLIENT_REFUSED stage=stable_other_screen");mc.stop();
            }
            return;
        }
        otherScreen=null;otherFrames=0;
        if(mc.level!=null||mc.player!=null||mc.getConnection()!=null){
            done=true;System.out.println("TLC_UNIFIED_CLIENT_REFUSED stage=unexpected_world");mc.stop();return;
        }
        boolean mods=mod("minecraft","1.21.1")&&mod("neoforge","21.1.268")&&mod("create","6.0.10")&&mod("sable","2.0.6")
            &&mod("aeronautics_bundled","1.3.3")&&mod("create_submarine","3.4.8")&&mod("create_high_seas","0.1.2")
            &&mod("immersive_aircraft","1.7.0+1.21.1")&&mod("ad_astra","1.16.26")&&mod("resourcefullib","3.0.12")
            &&mod("resourcefulconfig","3.0.11")&&mod("common_storage_lib","0.0.10")&&mod("sodium","0.8.12+mc1.21.1");
        if(!mods){done=true;System.out.println("TLC_UNIFIED_CLIENT_REFUSED stage=versions");mc.stop();return;}
        // The fresh disposable dev instance has no human to close the first
        // run accessibility prompt. Exercise its native close callback once
        // only after 20 real render events. Never install this QA mod or
        // force an accessibility setting in any actual player profile.
        if(onboarding){
            if(!onboardingClosed&&++onboardingFrames==20){
                onboardingClosed=true;
                System.out.println("TLC_UNIFIED_CLIENT_ONBOARDING_PASS frames=20 native_close=1");
                e.getScreen().onClose();
            }
            return;
        }
        // The exact 3.4.8 screen interrupts TitleScreen on first launch.
        // In the disposable, non-human software-rendered test only, choose
        // the native reduced-effects checkbox, then exercise the native
        // close callback. Never ship this QA mod or any seen/config state.
        if(safety){
            if(!safetyObserved){safetyObserved=true;phase("safety_observed",mc.screen);}
            if(!safetyClosed&&++safetyFrames==20){
                Checkbox option=null;
                for(var entry:e.getScreen().children()){
                    if(entry instanceof Checkbox box&&box.getMessage().getContents() instanceof TranslatableContents t
                        &&t.getKey().equals("create_submarine.safety.checkbox")){
                        if(option!=null){done=true;System.out.println("TLC_UNIFIED_CLIENT_REFUSED stage=safety_widget");mc.stop();return;}
                        option=box;
                    }
                }
                if(option==null){done=true;System.out.println("TLC_UNIFIED_CLIENT_REFUSED stage=safety_widget");mc.stop();return;}
                if(!option.selected())option.onPress();
                if(!option.selected()){done=true;System.out.println("TLC_UNIFIED_CLIENT_REFUSED stage=safety_widget");mc.stop();return;}
                safetyClosed=true;
                phase("safety_callback_enter",mc.screen);
                e.getScreen().onClose();
                phase("safety_callback_return",mc.screen);
                System.out.println("TLC_UNIFIED_CLIENT_SAFETY_PASS frames=20 checkbox_selected=1 native_close=1 qa_only=1");
            }
            return;
        }
        // The exact upstream screen initializes its model from the fresh
        // synthetic config (HYBRID default). Confirm via the native callback
        // only after observing the exact confirm button; do not select a
        // different model or persist any player config. The runner separately
        // verifies the newly generated config on disk.
        if(pressure){
            if(!pressureObserved){pressureObserved=true;phase("pressure_observed",mc.screen);}
            if(!pressureClosed&&++pressureFrames==20){
                int confirm=0;
                for(var entry:e.getScreen().children())
                    if(entry instanceof Button button&&button.getMessage().getContents() instanceof TranslatableContents t
                        &&t.getKey().equals("create_submarine.pressure_choice.confirm"))confirm++;
                if(!safetyClosed||confirm!=1){
                    done=true;System.out.println("TLC_UNIFIED_CLIENT_REFUSED stage=pressure_widget");mc.stop();return;
                }
                pressureClosed=true;
                phase("pressure_widget_verified",mc.screen);
                phase("pressure_callback_enter",mc.screen);
                e.getScreen().onClose();
                phase("pressure_callback_return",mc.screen);
                System.out.println("TLC_UNIFIED_CLIENT_PRESSURE_PASS frames=20 native_confirm=1 qa_only=1");
            }
            return;
        }
        if(++frames==40){
            done=true;System.out.println("TLC_UNIFIED_CLIENT_MENU_PASS frames=40 mods=11 world=0 connection=0 account=0 gpu_qualified=0");mc.stop();
        }
    }
}
