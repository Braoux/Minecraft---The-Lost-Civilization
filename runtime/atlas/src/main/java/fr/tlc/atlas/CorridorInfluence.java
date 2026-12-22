package fr.tlc.atlas;
import java.util.List;
/** Bounded rectangular author influence in a new world only. Pure math, no block operations. */
public record CorridorInfluence(int startX,int axisZ,List<Integer> heights) {
 public CorridorInfluence {
  if(Math.abs((long)startX)>1000000||Math.abs((long)axisZ)>1000000||heights==null||heights.size()!=9)throw new IllegalArgumentException("corridor bounds");
  heights=List.copyOf(heights);
  for(int i=0;i<heights.size();i++){int h=heights.get(i);if(h<70||h>200||(i>0&&Math.abs(h-heights.get(i-1))>2))throw new IllegalArgumentException("corridor profile");}
 }
 private static double smooth(double t){t=Math.max(0,Math.min(1,t));return t*t*(3-2*t);}
 public double heightAt(int x){double u=Math.max(0,Math.min(128,(long)x-startX));int i=Math.min(7,(int)(u/16));double v=(u-i*16)/16;return heights.get(i)*(1-v)+heights.get(i+1)*v;}
 public double weightAt(int x,int y,int z){long u=(long)x-startX,d=Math.abs((long)z-axisZ);if(u<=0||u>=128||d>=15)return 0;double target=heightAt(x);return smooth(Math.min(u,128-u)/16.0)*smooth((15-d)/12.0)*smooth((16-Math.abs(y-target))/13.0);}
}
