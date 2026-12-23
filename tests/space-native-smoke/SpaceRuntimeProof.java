package fr.tlc.proof;

import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.world.level.storage.LevelResource;
import net.neoforged.fml.common.Mod;
import net.neoforged.fml.ModList;
import net.neoforged.fml.loading.FMLPaths;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.server.ServerStartedEvent;

@Mod("tlc_space_proof")
public final class SpaceRuntimeProof {
    private static final String P="tlc.qa.space264.", WORLD="tlc-space-264-fixture";
    private boolean entered;
    public SpaceRuntimeProof(){
        if(System.getProperty(P+"nonce")!=null){
            var supplied=Path.of(System.getProperty(P+"root",""));
            // Exact NeoForge Sable platform calls this same FML game directory accessor.
            must(supplied.isAbsolute() && supplied.normalize().equals(supplied)
                && FMLPaths.GAMEDIR.get().toAbsolutePath().normalize().equals(supplied));
            System.out.println("TLC_264_PROOF_STEP game_directory");
            NeoForge.EVENT_BUS.addListener(this::started);
            System.out.println("TLC_264_PROOF_STEP constructed");
        }
    }
    private static void must(boolean condition){if(!condition)throw new IllegalStateException("264 proof guard");}
    private static boolean mod(String id,String expected){
        return ModList.get().getModContainerById(id).map(m -> expected.equals(m.getModInfo().getVersion().toString())).orElse(false);
    }
    private void started(ServerStartedEvent event){
        if(entered)return;
        entered=true;
        System.out.println("TLC_264_PROOF_STEP server_event");
        if(!(event.getServer() instanceof DedicatedServer s)){System.out.println("TLC_264 REFUSED");return;}
        try {
            must(s.isSameThread()&&mod("minecraft","1.21.1")&&mod("neoforge","21.1.268")
                &&mod("create","6.0.10")&&mod("sable","2.0.6")&&mod("aeronautics_bundled","1.3.3")
                &&mod("create_aeronauten","0.2.0-alpha6c")&&mod("dimensional_sable","1.1.0"));
            System.out.println("TLC_264_PROOF_STEP exact_mods");
            var props=s.getProperties(); var players=s.getPlayerList();var world=s.overworld();
            must(WORLD.equals(props.levelName)&&"127.0.0.1".equals(props.serverIp)&&"127.0.0.1".equals(s.getLocalIp())
                &&props.serverPort==0&&!props.enableRcon&&!props.enableQuery&&props.enforceWhitelist
                &&s.usesAuthentication()&&players.isUsingWhitelist()&&players.getPlayerCount()==0
                &&players.getWhiteListNames().length==0&&players.getOps().getUserList().length==0
                &&world.getSeed()==424264L&&world.getForcedChunks().isEmpty()
                &&"minecraft:overworld".equals(world.dimension().location().toString()));
            System.out.println("TLC_264_PROOF_STEP dedicated_policy");
            String nonce=System.getProperty(P+"nonce",""), value=System.getProperty(P+"root","");
            must(nonce.matches("[0-9a-f]{32}")&&!value.isEmpty()&&value.length()<=1024);
            Path dir=Path.of(value),mark=dir.resolve(".tlc-264-proof"),selected=dir.resolve(WORLD);
            must(dir.isAbsolute()&&dir.normalize().equals(dir)&&dir.toRealPath().equals(dir)
                &&dir.getFileName()!=null&&dir.getFileName().toString().equals(WORLD+"-"+nonce));
            byte[] expected=("TLC_SPACE_264_V1\n"+nonce+"\n").getBytes(StandardCharsets.US_ASCII);
            must(Files.isRegularFile(mark,LinkOption.NOFOLLOW_LINKS)&&Files.size(mark)==expected.length
                &&Arrays.equals(Files.readAllBytes(mark),expected));
            must(s.getWorldPath(LevelResource.ROOT).toAbsolutePath().normalize().equals(selected)
                &&selected.toRealPath().equals(selected));
            System.out.println("TLC_264_PROOF_STEP world_scope");
            String declared=System.getProperty(P+"dimensions","");
            Set<String> dimensions=declared.isEmpty()?Set.of():Set.of(declared.split(",",-1));
            must(dimensions.size()<=128&&dimensions.stream().allMatch(k->k.matches("[a-z0-9_.-]+:[a-z0-9_./-]+")));
            Set<String> loaded=new HashSet<>();
            for(var key:s.levelKeys()) {
                must(s.getLevel(key)!=null);
                loaded.add(key.location().toString());
            }
            must(loaded.size()>=3&&loaded.size()<=128&&loaded.containsAll(Set.of("minecraft:overworld","minecraft:the_nether","minecraft:the_end"))
                &&loaded.containsAll(dimensions));
            System.out.println("TLC_264_PROOF_STEP dimension_registry");
            System.out.printf(Locale.ROOT,"TLC_264 PASS started=1 mods=5 static_dimensions=%d loaded_dimensions=%d players=0%n",dimensions.size(),loaded.size());
        }catch(Exception ex){System.out.println("TLC_264 REFUSED");}
        finally{s.halt(false);}
    }
}
