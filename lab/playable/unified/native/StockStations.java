package fr.tlc.unified;

import java.nio.file.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.AABB;

/** One common owner invokes these bounded stock adapters, never on a player save. */
final class StockStations {
    private final ServerLevel level;
    private final Path receipt;
    private final AirStockStation air;
    private UUID rocket;
    private int rocketPrevious=-1;
    private String gate="guard";
    StockStations(ServerLevel level,Path root){
        this.level=level;this.receipt=root.resolve(".stocks");this.air=new AirStockStation(level);
    }
    private static void must(boolean v){if(!v)throw new IllegalStateException("stock guard");}
    void seed()throws Exception{
        must(level.getServer().isSameThread()&&level.getServer().getPlayerList().getPlayers().isEmpty()&&!Files.exists(receipt,LinkOption.NOFOLLOW_LINKS));
        // Space reserve only: exact 15x15 stone floor, whole 10-block body
        // halo air and no pre-existing entity before first write.
        gate="air_preflight";air.preflight();
        gate="space_clear";must(level.getEntities((Entity)null,new AABB(-775,64,-7,-760,75,8)).isEmpty());
        for(int x=-775;x<=-761;x++)for(int z=-7;z<=7;z++)for(int y=64;y<=74;y++){
            var p=new BlockPos(x,y,z);must(level.hasChunkAt(p)&&level.getBlockState(p).isAir()&&level.getBlockEntity(p)==null);
        }
        gate="space_floor";for(int x=-775;x<=-761;x++)for(int z=-7;z<=7;z++)must(level.setBlockAndUpdate(new BlockPos(x,64,z),Blocks.STONE.defaultBlockState()));
        gate="space_seed";rocket=SpaceStockStation.seed(level);
        gate="air_seed";var ids=air.seed();
        must(new HashSet<>(List.of(rocket,ids.get(0),ids.get(1))).size()==3);
        gate="receipt";Files.writeString(receipt,rocket+"\n"+ids.get(0)+"\n"+ids.get(1)+"\n",StandardCharsets.US_ASCII,
            StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS);
    }
    void cold()throws Exception{
        // Never seed on cold. Exact private identities, not public markers.
        must(Files.isRegularFile(receipt,LinkOption.NOFOLLOW_LINKS)&&receipt.toRealPath().equals(receipt)&&Files.size(receipt)==111);
        String raw=Files.readString(receipt,StandardCharsets.US_ASCII);String[] parts=raw.split("\n",-1);
        must(parts.length==4&&parts[3].isEmpty());var ids=new ArrayList<UUID>();
        for(int i=0;i<3;i++){UUID u=UUID.fromString(parts[i]);must(u.toString().equals(parts[i]));ids.add(u);}
        must(new HashSet<>(ids).size()==3);rocket=ids.get(0);air.bind(ids.get(1),ids.get(2));
    }
    void verify(boolean stable)throws Exception{
        must(level.getServer().isSameThread()&&level.getServer().getPlayerList().getPlayers().isEmpty()&&rocket!=null);
        for(int x=-775;x<=-761;x++)for(int z=-7;z<=7;z++)must(level.getBlockState(new BlockPos(x,64,z)).is(Blocks.STONE));
        gate="space_verify";int ticks=SpaceStockStation.verify(level,rocket);
        if(rocketPrevious>=0)must(ticks>rocketPrevious);
        rocketPrevious=ticks;gate="air_verify";air.verify(stable);
    }
    void diagnostic(Exception e){
        String detail="none";
        if(gate.startsWith("air_"))detail=air.gate();
        else if(gate.startsWith("space_")&&e instanceof IllegalStateException&&e.getMessage()!=null){
            String msg=e.getMessage();
            if(msg.matches("TLC_ADASTRA_STATION_REFUSED stage=[a-z_]{1,32}"))detail=msg.substring(msg.lastIndexOf('=')+1);
        }
        System.out.printf("TLC_UNIFIED_CORE_STOCK_REFUSAL gate=%s detail=%s%n",gate,detail);
    }
}
