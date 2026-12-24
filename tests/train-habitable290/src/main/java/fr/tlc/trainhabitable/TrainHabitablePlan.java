package fr.tlc.trainhabitable;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Pure stock carriage plan. Coordinates are relative to the first station,
 * never an existing world's position. Native fixture must assemble this via
 * Create's station and super-glue and read it back; this is not movement proof.
 */
public final class TrainHabitablePlan {
    public record Point(int x,int y,int z) {}
    public record Cell(Point point,String block,Map<String,String> states) {
        public Cell { states=Map.copyOf(states); }
    }
    public static final int CAR_LENGTH=11,CAR_WIDTH=5;
    public static final int ROUTE_LENGTH=384,DESTINATION_X=320;
    public static final int BOARD_X=5,BOARD_Z=2;
    public static final Point SCHEDULE_BARREL=new Point(4,3,-1);
    public static final Point SUPPLY_BARREL=new Point(6,3,1);
    public static final String STATION_A="TLC - Gare A",STATION_B="TLC - Gare B";
    private TrainHabitablePlan(){}
    private static void cell(Map<Point,Cell> map,int x,int y,int z,String block,String... properties){
        if(properties.length%2!=0)throw new IllegalArgumentException("properties");
        Map<String,String> states=new LinkedHashMap<>();
        for(int i=0;i<properties.length;i+=2)if(states.put(properties[i],properties[i+1])!=null)throw new IllegalArgumentException("property");
        Point point=new Point(x,y,z);
        if(map.putIfAbsent(point,new Cell(point,block,states))!=null)throw new IllegalArgumentException("cell");
    }
    public static List<Cell> body(){
        Map<Point,Cell> map=new LinkedHashMap<>();
        for(int x:new int[]{1,9})cell(map,x,1,0,"create:small_bogey","axis","x","waterlogged","false");
        for(int x=0;x<CAR_LENGTH;x++)for(int z=-2;z<=2;z++){
            cell(map,x,2,z,"minecraft:spruce_planks");
            cell(map,x,6,z,"minecraft:spruce_planks");
        }
        // Opposed native controls, with a stock block conductor on each side.
        // Train handling stays Create-native and player may take manual control.
        cell(map,2,3,-1,"create:controls","facing","east","open","false","virtual","false","waterlogged","false");
        cell(map,8,3,1,"create:controls","facing","west","open","false","virtual","false","waterlogged","false");
        cell(map,3,3,-1,"create:blaze_burner","blaze","smouldering");
        cell(map,7,3,1,"create:blaze_burner","blaze","smouldering");
        for(int[] seat:new int[][]{{5,-1},{9,-1},{3,1},{9,1}})cell(map,seat[0],3,seat[1],"create:white_seat");
        for(Point p:List.of(SCHEDULE_BARREL,SUPPLY_BARREL))cell(map,p.x(),p.y(),p.z(),"minecraft:barrel","facing","up","open","false");
        for(int x=0;x<CAR_LENGTH;x++)for(int z=-2;z<=2;z++){
            if(x!=0&&x!=CAR_LENGTH-1&&Math.abs(z)!=2)continue;
            for(int y=3;y<=5;y++){
                // Doorway has two clear blocks; no forced gate or teleporter.
                if(x==BOARD_X&&z==BOARD_Z&&y<=4)continue;
                cell(map,x,y,z,y==4?"minecraft:glass":"minecraft:spruce_planks");
            }
        }
        verify(new ArrayList<>(map.values()));
        return List.copyOf(map.values());
    }
    public static void verify(List<Cell> body){
        Map<Point,Cell> map=new LinkedHashMap<>();
        for(Cell cell:body)if(map.putIfAbsent(cell.point(),cell)!=null)throw new IllegalArgumentException("duplicate");
        if(map.size()!=204)throw new IllegalArgumentException("body count "+map.size());
        for(int x=1;x<CAR_LENGTH-1;x++){
            if(!map.containsKey(new Point(x,2,0)))throw new IllegalArgumentException("aisle floor");
            for(int y=3;y<=5;y++)if(map.containsKey(new Point(x,y,0)))throw new IllegalArgumentException("aisle blocked");
        }
        for(int z=0;z<=2;z++)for(int y=3;y<=4;y++)if(map.containsKey(new Point(BOARD_X,y,z)))throw new IllegalArgumentException("door blocked");
        if(!"create:controls".equals(map.get(new Point(2,3,-1)).block())||!"east".equals(map.get(new Point(2,3,-1)).states().get("facing"))
            ||!"create:blaze_burner".equals(map.get(new Point(3,3,-1)).block())
            ||!"create:controls".equals(map.get(new Point(8,3,1)).block())||!"west".equals(map.get(new Point(8,3,1)).states().get("facing"))
            ||!"create:blaze_burner".equals(map.get(new Point(7,3,1)).block()))throw new IllegalArgumentException("opposed controls");
        for(Point p:List.of(SCHEDULE_BARREL,SUPPLY_BARREL))if(!"minecraft:barrel".equals(map.get(p).block()))throw new IllegalArgumentException("barrel");
    }
}
