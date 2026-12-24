package fr.tlc.unified;
import java.util.*;
public final class GeographyPlanTest {
    static void need(boolean b){if(!b)throw new AssertionError();}
    public static void main(String[] args){
        var all=GeographyPlan.layout();var by=new HashMap<List<Integer>,String>();
        for(var c:all)need(by.put(List.of(c.x(),c.y(),c.z()),c.state())==null);
        need(by.size()==all.size()&&all.size()==490);
        for(int x=-8;x<=8;x++){
            int y=GeographyPlan.height(x);
            need(by.get(List.of(x,y,0)).equals("minecraft:stone_bricks"));
            String rail=by.get(List.of(x,y+1,4));
            need(rail.startsWith("minecraft:rail[")||rail.startsWith("minecraft:powered_rail["));
            need(rail.contains((x==-3||x==2)?"ascending_east":"east_west"));
            if(x<8)need(Math.abs(GeographyPlan.height(x+1)-y)<=1);
            if(Math.abs(x)==7)need(rail.startsWith("minecraft:rail["));
            if(Math.abs(x)==8)need(rail.contains("powered=false"));
        }
        need(GeographyPlan.height(-8)==0&&GeographyPlan.height(8)==2);
        need(!by.containsKey(List.of(-8,1,8)));
        need(by.get(List.of(-4,1,8)).equals("minecraft:oak_planks"));
        need(by.get(List.of(-8,1,7)).startsWith("minecraft:barrel"));
        need(by.get(List.of(-4,1,7)).startsWith("minecraft:barrel"));
        need(all.equals(GeographyPlan.layout()));
        System.out.println("Geography fictional layout: "+all.size()+" unique blocks, 17 rail cells, 17 road cells, two slope steps, two conflict stands.");
    }
}
