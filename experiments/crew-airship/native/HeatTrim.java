package fr.tlc.crewair;

/** Closed-test stock burner knob policy. No solver calls, no synthetic force. */
public final class HeatTrim {
    private HeatTrim(){}
    private static double clamp(double n,double lo,double hi){return Math.max(lo,Math.min(hi,n));}
    public static double neutral(double mass,double strength,double pressure){
        if(!Double.isFinite(mass)||!Double.isFinite(strength)||!Double.isFinite(pressure)||mass<=0||strength<=0||pressure<=0)throw new IllegalArgumentException("invalid trim inputs");
        double neutral=mass/(strength*pressure);if(!Double.isFinite(neutral)||neutral<2)throw new IllegalArgumentException("invalid neutral volume");return neutral;
    }
    public static int knob(double mass,double strength,double pressure,double errorY,double verticalSpeed,double filled,int capacity){
        double n=neutral(mass,strength,pressure);
        if(!Double.isFinite(errorY)||!Double.isFinite(verticalSpeed)||!Double.isFinite(filled)||Math.abs(errorY)>30||Math.abs(verticalSpeed)>20||filled<0||capacity<1||filled>capacity+.01||n*1.02>=capacity)throw new IllegalArgumentException("trim envelope refused");
        // Negative command for too-high/rising craft. Stock gas takes time to fill or
        // empty, so temporarily bias the target against measured residual gas error.
        double correction=clamp(-.035*errorY-.09*verticalSpeed,-.18,.18);
        double desired=n*(1+correction);
        double lag=clamp(1.5*(desired-filled),-.35*n,.35*n);
        double target=clamp(desired+lag,.55*n,Math.min(1.45*n,capacity*.95));
        int knob=(int)Math.round(target/2);
        if(knob<1||knob>500)throw new IllegalArgumentException("stock knob refused");
        return knob;
    }
}
