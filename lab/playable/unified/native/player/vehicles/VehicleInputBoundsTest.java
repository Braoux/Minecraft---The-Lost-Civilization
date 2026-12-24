package fr.tlc.unified;

final class VehicleInputBoundsTest {
    private static int cases;
    private static void is(boolean expected,boolean actual){cases++;if(expected!=actual)throw new AssertionError("case "+cases);}
    public static void main(String[] args){
        for(float n:new float[]{Float.NaN,Float.NEGATIVE_INFINITY,Float.POSITIVE_INFINITY,-Float.MAX_VALUE,Float.MAX_VALUE}){
            is(false,VehicleInputBounds.unit(n));is(false,VehicleInputBounds.throttle(n));is(false,VehicleInputBounds.steering(n,180));
        }
        is(true,VehicleInputBounds.unit(-1));is(true,VehicleInputBounds.unit(0));is(true,VehicleInputBounds.unit(1));
        is(false,VehicleInputBounds.unit(Math.nextUp(1f)));is(false,VehicleInputBounds.unit(Math.nextDown(-1f)));
        is(true,VehicleInputBounds.throttle(0));is(true,VehicleInputBounds.throttle(1));is(false,VehicleInputBounds.throttle(-.001f));is(false,VehicleInputBounds.throttle(1.001f));
        is(true,VehicleInputBounds.steering(-180,180));is(true,VehicleInputBounds.steering(180,180));is(false,VehicleInputBounds.steering(181,180));
        is(false,VehicleInputBounds.steering(0,0));is(false,VehicleInputBounds.steering(0,361));is(true,VehicleInputBounds.steering(360,360));
        for(int i=0;i<256;i++)is(i<16&&(i&3)!=3&&(i&12)!=12,VehicleInputBounds.helmMask((byte)i));
        for(int v=-128;v<=127;v++)is(v>=0&&v<=15,VehicleInputBounds.throttleCap(v));
        is(true,VehicleInputBounds.stoppedDismount(0,0,0,0,0,0));
        is(true,VehicleInputBounds.stoppedDismount(.01,0,0,.01,0,0));
        is(false,VehicleInputBounds.stoppedDismount(.1,0,0,0,0,0));
        is(false,VehicleInputBounds.stoppedDismount(.03,0,0,-.03,0,0));
        is(false,VehicleInputBounds.stoppedDismount(0,0,0,.04,0,0));
        is(false,VehicleInputBounds.stoppedDismount(Double.NaN,0,0,0,0,0));
        is(false,VehicleInputBounds.stoppedDismount(Double.POSITIVE_INFINITY,0,0,0,0,0));
        is(false,VehicleInputBounds.stoppedDismount(Double.MAX_VALUE,0,0,0,0,0));
        System.out.println("TLC_VEHICLE_INPUT_BOUNDS_TEST cases="+cases+" passed="+cases+" native=0");
    }
}
