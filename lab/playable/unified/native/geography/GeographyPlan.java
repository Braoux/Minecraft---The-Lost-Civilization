package fr.tlc.unified;
import java.util.*;
/** Relative fictional laboratory cells; independent of any campaign map. */
final class GeographyPlan {
    record Cell(int x,int y,int z,String state) {}
    static int height(int x){return x<=-3?0:x<=2?1:2;}
    static List<Cell> layout(){
        LinkedHashMap<List<Integer>,Cell> cells=new LinkedHashMap<>();
        for(int x=-10;x<=10;x++)for(int z=-2;z<=8;z++)for(int y=0;y<=height(x);y++){
            String state=y==height(x)&&z==0?"minecraft:stone_bricks":"minecraft:stone";
            if(y==height(x)&&z==4&&x>=-6&&x<=6)state="minecraft:redstone_block";
            put(cells,new Cell(x,y,z,state));
        }
        for(int x=-8;x<=8;x++){
            String shape=(x==-3||x==2)?"ascending_east":"east_west";
            boolean endpoint=Math.abs(x)==8,normal=Math.abs(x)==7;
            put(cells,new Cell(x,height(x)+1,4,normal?"minecraft:rail[shape="+shape+",waterlogged=false]":
                "minecraft:powered_rail[shape="+shape+",powered="+(!endpoint)+",waterlogged=false]"));
        }
        for(int x:new int[]{-9,9}){
            int y=height(x)+1;put(cells,new Cell(x,y,4,"minecraft:stone_bricks"));
            put(cells,new Cell(x,y+1,4,"minecraft:lever[face=floor,facing=north,powered=false]"));
        }
        // Two independent one-cell author work stands; sentinel is existing fictional construction.
        for(int x:new int[]{-8,-4}){
            int y=height(x)+1;
            put(cells,new Cell(x,y,7,"minecraft:barrel[facing=up,open=false]"));
            put(cells,new Cell(x,y,6,"minecraft:stone_bricks"));
            put(cells,new Cell(x,y+1,6,"minecraft:stone_button[face=floor,facing=north,powered=false]"));
        }
        // x=-4 is the intentionally conflicting project. Do not repair or remove it.
        put(cells,new Cell(-4,height(-4)+1,8,"minecraft:oak_planks"));
        return List.copyOf(cells.values());
    }
    private static void put(Map<List<Integer>,Cell> cells,Cell c){
        if(cells.putIfAbsent(List.of(c.x,c.y,c.z),c)!=null)throw new IllegalArgumentException("duplicate fixture cell");
    }
}
