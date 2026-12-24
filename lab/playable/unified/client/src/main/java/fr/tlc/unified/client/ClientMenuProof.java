package fr.tlc.unified.client;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.TitleScreen;
import net.neoforged.fml.ModList;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.client.event.ScreenEvent;
import net.neoforged.neoforge.common.NeoForge;

/** Official ModDevGradle development client only; no account or server interaction. */
@Mod("tlc_unified_client_proof")
public final class ClientMenuProof {
    private int frames;
    private boolean done;
    public ClientMenuProof(){
        if(Boolean.getBoolean("tlc.unified.client.proof"))NeoForge.EVENT_BUS.addListener(this::render);
    }
    private static boolean mod(String id,String expected){
        return ModList.get().getModContainerById(id).map(m->expected.equals(m.getModInfo().getVersion().toString())).orElse(false);
    }
    private void render(ScreenEvent.Render.Post e){
        if(done||!(e.getScreen() instanceof TitleScreen))return;
        Minecraft mc=Minecraft.getInstance();
        if(mc.level!=null||mc.player!=null||mc.getConnection()!=null){
            done=true;System.out.println("TLC_UNIFIED_CLIENT_REFUSED stage=unexpected_world");mc.stop();return;
        }
        boolean mods=mod("minecraft","1.21.1")&&mod("neoforge","21.1.268")&&mod("create","6.0.10")&&mod("sable","2.0.6")
            &&mod("aeronautics_bundled","1.3.3")&&mod("create_submarine","3.4.8")&&mod("create_high_seas","0.1.2")
            &&mod("immersive_aircraft","1.7.0+1.21.1")&&mod("ad_astra","1.16.26")&&mod("resourcefullib","3.0.12")
            &&mod("resourcefulconfig","3.0.11")&&mod("common_storage_lib","0.0.10")&&mod("sodium","0.8.12+mc1.21.1");
        if(!mods){done=true;System.out.println("TLC_UNIFIED_CLIENT_REFUSED stage=versions");mc.stop();return;}
        if(++frames==40){
            done=true;System.out.println("TLC_UNIFIED_CLIENT_MENU_PASS frames=40 mods=11 world=0 connection=0 account=0 gpu_qualified=0");mc.stop();
        }
    }
}
