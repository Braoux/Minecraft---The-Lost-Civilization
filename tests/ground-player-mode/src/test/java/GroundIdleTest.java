package fr.tlc.playlab;
public final class GroundIdleTest {
    static final double[] P={0,-56,0}, Q={0,0,0,1};
    static void need(boolean b){if(!b)throw new AssertionError();}
    public static void main(String[] args){
        need(GroundIdle.stable(0,0,P,P,Q,Q));
        need(!GroundIdle.stable(0,.01,P,P,Q,Q));
        need(GroundIdle.stable(0,0,P,P,Q,new double[]{0,0,0,-1}));
        need(!GroundIdle.stable(0,0,P,P,Q,new double[]{0,Math.sin(.02),0,Math.cos(.02)}));
        need(!GroundIdle.stable(Double.NaN,0,P,P,Q,Q));
        need(!GroundIdle.stable(0,0,P,P,Q,new double[]{0,0,0,2}));
        need(!GroundIdle.stable(0,0,P,new double[]{.03,-56,0},Q,Q));
        need(!GroundIdle.stable(0,0,P,new double[]{0,Double.NaN,0},Q,Q));
        need(GroundIdle.reason(.003,0,P,P,Q,Q).equals("linear_speed"));
        need(GroundIdle.reason(0,.003,P,P,Q,Q).equals("angular_speed"));
        need(GroundIdle.reason(0,0,P,P,null,Q).equals("first_sample"));
        need(GroundIdle.reason(0,0,P,P,Q,new double[]{0,Math.sin(.02),0,Math.cos(.02)}).equals("orientation_drift"));
        System.out.println("12 exact idle assertions passed");
    }
}
