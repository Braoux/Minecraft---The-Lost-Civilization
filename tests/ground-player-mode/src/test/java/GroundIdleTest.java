package fr.tlc.playlab;
import java.util.ArrayList;
import java.util.List;
public final class GroundIdleTest {
    static final double[] P={0,-56,0}, Q={0,0,0,1}, STOP={0,0,0}, SUSP={0,.13,0};
    static void need(boolean b){if(!b)throw new AssertionError();}
    static String r(double[] v,double w,double[] p,double[] q){return GroundIdle.reason(v,w,List.of(P),List.of(Q),p,q);}
    public static void main(String[] args){
        need(r(STOP,0,P,Q).equals("stable"));
        need(r(SUSP,0,P,Q).equals("stable"));
        need(r(new double[]{0,-.13,0},0,P,Q).equals("stable"));
        need(r(new double[]{.04,.13,.04},0,P,Q).equals("horizontal_speed"));
        need(r(new double[]{0,.151,0},0,P,Q).equals("vertical_speed"));
        need(r(STOP,.003,P,Q).equals("angular_speed"));
        need(r(STOP,0,P,new double[]{0,0,0,-1}).equals("stable"));
        need(r(STOP,0,P,new double[]{0,Math.sin(.02),0,Math.cos(.02)}).equals("orientation_drift"));
        need(r(new double[]{Double.NaN,0,0},0,P,Q).equals("nonfinite"));
        need(r(STOP,0,P,new double[]{0,0,0,2}).equals("nonfinite"));
        need(r(STOP,0,new double[]{.03,-56,0},Q).equals("horizontal_drift"));
        need(r(STOP,0,new double[]{0,Double.NaN,0},Q).equals("nonfinite"));
        need(r(STOP,0,new double[]{0,-55.997,0},Q).equals("vertical_drift"));
        need(GroundIdle.reason(STOP,0,List.of(),List.of(),P,Q).equals("first_sample"));
        var ps=new ArrayList<double[]>();var qs=new ArrayList<double[]>();
        for(int i=0;i<20;i++){ps.add(new double[]{0,-56+i*.0012,0});qs.add(Q);}
        need(GroundIdle.reason(SUSP,0,ps,qs,new double[]{0,-56+.024,0},Q).equals("window_vertical"));
        need(GroundIdle.excursion(ps,qs,new double[]{0,-56+.024,0},Q)[1]>.02);
        ps.clear();qs.clear();
        for(int i=0;i<20;i++){ps.add(new double[]{i*.0012,-56,0});qs.add(Q);}
        need(GroundIdle.reason(STOP,0,ps,qs,new double[]{.024,-56,0},Q).equals("window_horizontal"));
        ps.clear();qs.clear();
        for(int i=0;i<20;i++){ps.add(P);qs.add(new double[]{0,Math.sin(i*.0005),0,Math.cos(i*.0005)});}
        need(GroundIdle.reason(STOP,0,ps,qs,P,new double[]{0,Math.sin(.01),0,Math.cos(.01)}).equals("window_orientation"));
        ps.clear();qs.clear();
        for(int i=0;i<20;i++){ps.add(new double[]{0,-56+(i%2)*.001,0});qs.add(Q);}
        need(GroundIdle.reason(SUSP,0,ps,qs,P,Q).equals("stable"));
        need(GroundIdle.excursion(ps,qs,P,Q)[1]<.002);
        System.out.println("20 exact axis-aware idle assertions passed");
    }
}
