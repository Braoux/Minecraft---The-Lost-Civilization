package fr.tlc.crewair;
public final class HeatTrimTest {
    private static void must(boolean c){if(!c)throw new AssertionError("trim synthetic predicate");}
    private static int knob(double e,double vy,double filled){return HeatTrim.knob(206,1.5,.892,e,vy,filled,455);}
    public static void main(String[] args){
        double n=HeatTrim.neutral(206,1.5,.892);int steady=knob(0,0,n);
        must(steady==77);must(knob(2,1.5,163.64)<steady);must(knob(-2,-1.5,145)>steady);
        must(knob(0,0,163.64)<steady);must(knob(0,0,145)>steady);
        must(knob(20,10,200)>=Math.floor(.55*n/2));must(knob(-20,-10,50)<=Math.ceil(1.45*n/2));
        try{knob(0,Double.NaN,n);throw new AssertionError("nonfinite accepted");}catch(IllegalArgumentException expected){}
        try{HeatTrim.knob(206,1.5,.892,0,0,100,150);throw new AssertionError("insufficient capacity accepted");}catch(IllegalArgumentException expected){}
        System.out.println("TLC_CREWAIR_TRIM_SYNTHETIC_9_PASS");
    }
}
