package fr.tlc.unified.client;

import java.lang.management.ManagementFactory;
import java.lang.management.ThreadInfo;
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
    private int frames,onboardingFrames;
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
    private void render(ScreenEvent.Render.Post e){
        if(done)return;
        boolean onboarding=e.getScreen() instanceof AccessibilityOnboardingScreen;
        boolean title=e.getScreen() instanceof TitleScreen;
        screen=title?"title":onboarding?"onboarding":"other";
        if(!title)frames=0;
        if(!onboarding)onboardingFrames=0;
        if(!title&&!onboarding)return;
        Minecraft mc=Minecraft.getInstance();
        if(mc.screen!=e.getScreen())return;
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
        if(++frames==40){
            done=true;System.out.println("TLC_UNIFIED_CLIENT_MENU_PASS frames=40 mods=11 world=0 connection=0 account=0 gpu_qualified=0");mc.stop();
        }
    }
}
