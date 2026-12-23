package fr.tlc.playlab;
import java.util.List;
/** Pure consecutive native idle-sample rule; no world operations. */
final class GroundIdle {
    static boolean finite(double[] x,int size){
        if(x==null||x.length!=size)return false;
        for(double n:x)if(!Double.isFinite(n))return false;
        return true;
    }
    static double[] normalize(double[] q){
        if(!finite(q,4))return null;
        double n=0;for(double v:q)n+=v*v;
        if(!Double.isFinite(n)||Math.abs(n-1)>.001)return null;
        double[] unit=q.clone();for(int i=0;i<4;i++)unit[i]/=Math.sqrt(n);
        return unit;
    }
    static double angle(double[] priorQ,double[] currentQ){
        double[] a=normalize(priorQ),b=normalize(currentQ);
        if(a==null||b==null)return Double.NaN;
        double dot=0;for(int i=0;i<4;i++)dot+=a[i]*b[i];
        return 2*Math.acos(Math.min(1,Math.abs(dot)));
    }
    // Maximum excursion over a window, not a velocity estimate. Y includes
    // both extrema, even if a body returned to its original position.
    static double[] excursion(List<double[]> positions,List<double[]> orientations,double[] p,double[] q){
        if(!finite(p,3)||normalize(q)==null||positions.size()!=orientations.size()||positions.size()>20)
            return new double[]{Double.NaN,Double.NaN,Double.NaN};
        double xz=0,lo=p[1],hi=p[1],a=0;
        for(int i=0;i<positions.size();i++){
            double[] previous=positions.get(i),r=orientations.get(i);
            if(!finite(previous,3)||normalize(r)==null)return new double[]{Double.NaN,Double.NaN,Double.NaN};
            lo=Math.min(lo,previous[1]);hi=Math.max(hi,previous[1]);
            xz=Math.max(xz,Math.hypot(previous[0]-p[0],previous[2]-p[2]));
            a=Math.max(a,angle(q,r));
        }
        return new double[]{xz,hi-lo,a};
    }
    static String reason(double[] velocity,double omega2,List<double[]> positions,List<double[]> orientations,double[] p,double[] q){
        if(!finite(velocity,3)||!Double.isFinite(omega2)||omega2<0)return "nonfinite";
        if(Math.hypot(velocity[0],velocity[2])>.05)return "horizontal_speed";
        if(Math.abs(velocity[1])>.15)return "vertical_speed";
        if(omega2>.0025)return "angular_speed";
        double[] window=excursion(positions,orientations,p,q);
        if(!finite(window,3))return "nonfinite";
        if(positions.isEmpty())return "first_sample";
        double[] prior=positions.getLast(),priorQ=orientations.getLast();
        if(angle(priorQ,q)>.01)return "orientation_drift";
        if(Math.hypot(p[0]-prior[0],p[2]-prior[2])>.02)return "horizontal_drift";
        if(Math.abs(p[1]-prior[1])>.002)return "vertical_drift";
        if(window[0]>.02)return "window_horizontal";
        if(window[1]>.02)return "window_vertical";
        if(window[2]>.01)return "window_orientation";
        return "stable";
    }
}
