package fr.tlc.unified;

/** Pure finite/range admission checks, never sends or changes a native payload. */
final class VehicleInputBounds {
    private VehicleInputBounds(){}
    static boolean unit(float n){return Float.isFinite(n)&&n>=-1&&n<=1;}
    static boolean throttle(float n){return Float.isFinite(n)&&n>=0&&n<=1;}
    static boolean steering(float n,int limit){return Float.isFinite(n)&&limit>=1&&limit<=360&&Math.abs(n)<=limit;}
    static boolean helmMask(byte value){return (value&0xf0)==0&&(value&3)!=3&&(value&12)!=12;}
    static boolean throttleCap(int value){return value>=0&&value<=15;}
    static boolean stoppedDismount(double x,double y,double z,double sx,double sy,double sz){
        return Double.isFinite(x)&&Double.isFinite(y)&&Double.isFinite(z)&&Double.isFinite(sx)&&Double.isFinite(sy)&&Double.isFinite(sz)
            &&sq(sx,sy,sz)<=.03*.03&&sq(x,y,z)<=.05*.05&&sq(x-sx,y-sy,z-sz)<=.05*.05;
    }
    private static double sq(double x,double y,double z){return x*x+y*y+z*z;}
}
