package fr.tlc.unified;

import java.nio.file.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;

/** Closed shared-world owner only. No canonical input, no spawn or player actions. */
final class AncillaryStations {
    private final ServerLevel level;
    private final Path receipt;
    private final CampStockStation camp;
    private final BlockPos commonSpawn;
    private List<UUID> animalIds;
    private int[] previous={-1,-1};
    AncillaryStations(ServerLevel level,Path root)throws Exception{
        this.level=level;this.receipt=root.resolve(".camp-stock");this.camp=CampStockStation.load();
        commonSpawn=level.getSharedSpawnPos();
    }
    private static void must(boolean v){if(!v)throw new IllegalStateException("ancillary stock guard");}
    void seed()throws Exception{
        must(!Files.exists(receipt,LinkOption.NOFOLLOW_LINKS)&&level.getServer().isSameThread());
        camp.preflight(level);DiscoveryStockStation.sample(level,false);
        animalIds=camp.install(level);DiscoveryStockStation.install(level);
        must(animalIds.size()==2&&!animalIds.get(0).equals(animalIds.get(1))&&commonSpawn.equals(level.getSharedSpawnPos()));
        Files.writeString(receipt,animalIds.get(0)+"\n"+animalIds.get(1)+"\n",StandardCharsets.US_ASCII,
            StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS);
    }
    void cold()throws Exception{
        must(Files.isRegularFile(receipt,LinkOption.NOFOLLOW_LINKS)&&receipt.toRealPath().equals(receipt)&&Files.size(receipt)==74);
        var parts=Files.readString(receipt,StandardCharsets.US_ASCII).split("\n",-1);
        must(parts.length==3&&parts[2].isEmpty());var ids=new ArrayList<UUID>();
        for(int i=0;i<2;i++){var id=UUID.fromString(parts[i]);must(id.toString().equals(parts[i]));ids.add(id);}
        must(!ids.get(0).equals(ids.get(1)));animalIds=List.copyOf(ids);
    }
    void verify(){
        must(animalIds!=null&&commonSpawn.equals(level.getSharedSpawnPos()));
        camp.verify(level,animalIds);DiscoveryStockStation.sample(level,true);
        for(int i=0;i<2;i++){
            Entity a=level.getEntity(animalIds.get(i));must(a!=null);
            if(previous[i]>=0)must(a.tickCount>previous[i]);previous[i]=a.tickCount;
        }
    }
    void diagnostic(){System.out.println("TLC_UNIFIED_CORE_ANCILLARY_REFUSAL camp_phase="+camp.phase().name());}
}
