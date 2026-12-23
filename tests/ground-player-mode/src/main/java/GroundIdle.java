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
    static boolean stable(double speed2,double omega2,double[] priorPos,double[] currentPos,double[] priorQ,double[] currentQ){
        if(!Double.isFinite(speed2)||!Double.isFinite(omega2)||speed2<0||omega2<0||speed2>.0025||omega2>.0025
           ||!finite(priorPos,3)||!finite(currentPos,3))return false;
        double[] a=normalize(priorQ),b=normalize(currentQ);
        if(a==null||b==null)return false;
        double dot=0;for(int i=0;i<4;i++)dot+=a[i]*b[i];
        double angle=2*Math.acos(Math.min(1,Math.abs(dot)));
        return angle<=.01&&Math.hypot(currentPos[0]-priorPos[0],currentPos[2]-priorPos[2])<=.02
               &&Math.abs(currentPos[1]-priorPos[1])<=.02;
    }
}
