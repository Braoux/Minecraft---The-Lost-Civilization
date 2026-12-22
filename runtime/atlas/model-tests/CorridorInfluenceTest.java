import fr.tlc.atlas.CorridorInfluence;
import java.util.*;
public class CorridorInfluenceTest{
 static int n=0;
 static void c(boolean b,String m){if(!b)throw new AssertionError(m);n++;}
 public static void main(String[] args){
  // Synthetic fixture, deliberately unrelated to any generated world.
  var l=new ArrayList<>(List.of(80,81,81,82,83,83,84,85,86));var a=new CorridorInfluence(0,0,l);l.set(4,200);
  c(a.heightAt(64)==83,"copy");c(a.weightAt(64,83,0)==1,"core");
  for(int x:new int[]{-1,0,128,129})c(a.weightAt(x,83,0)==0,"end");
  for(int z:new int[]{-16,-15,15,16})c(a.weightAt(64,83,z)==0,"lateral");
  for(int y:new int[]{66,67,99,100})c(a.weightAt(64,y,0)==0,"vertical");
  c(a.weightAt(64,83,11)==a.weightAt(64,83,-11),"symmetry");
  c(a.weightAt(64,83,10)>a.weightAt(64,83,14),"falloff");
  c(a.weightAt(Integer.MIN_VALUE,83,Integer.MIN_VALUE)==0,"integer bounds");
  c(a.heightAt(Integer.MAX_VALUE)==86,"endpoint bound");
  boolean denied=false;try{new CorridorInfluence(0,0,List.of(80,85,85,85,85,85,85,85,85));}catch(IllegalArgumentException ex){denied=true;}c(denied,"grade refusal");
  denied=false;try{new CorridorInfluence(0,0,List.of(80));}catch(IllegalArgumentException ex){denied=true;}c(denied,"count refusal");
  double lo=1,hi=0;int samples=0;for(int x=-2;x<=130;x++)for(int z=-16;z<=16;z+=2)for(int y=60;y<=105;y+=3){
   double w=a.weightAt(x,y,z);lo=Math.min(lo,w);hi=Math.max(hi,w);samples++;}
  c(lo>=0&&hi<=1,"range");System.out.println("PASS "+n+" Java assertions; "+samples+" bounded samples");
 }
}
