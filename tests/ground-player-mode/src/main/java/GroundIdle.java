package fr.tlc.playlab;
/** Pure conservative successive native idle-sample rule; no world operations. */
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
    static String reason(double speed2,double omega2,double[] priorPos,double[] currentPos,double[] priorQ,double[] currentQ){
        if(!Double.isFinite(speed2)||!Double.isFinite(omega2)||speed2<0||omega2<0)return "nonfinite";
        if(speed2>.0025)return "linear_speed";
        if(omega2>.0025)return "angular_speed";
        if(!finite(currentPos,3)||normalize(currentQ)==null)return "nonfinite";
        if(!finite(priorPos,3)||normalize(priorQ)==null)return "first_sample";
        if(angle(priorQ,currentQ)>.01)return "orientation_drift";
        if(Math.hypot(currentPos[0]-priorPos[0],currentPos[2]-priorPos[2])>.02)return "horizontal_drift";
        if(Math.abs(currentPos[1]-priorPos[1])>.02)return "vertical_drift";
        return "stable";
    }
    static boolean stable(double speed2,double omega2,double[] priorPos,double[] currentPos,double[] priorQ,double[] currentQ){
        return reason(speed2,omega2,priorPos,currentPos,priorQ,currentQ).equals("stable");
    }
}
