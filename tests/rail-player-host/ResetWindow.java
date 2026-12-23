package fr.tlc.playlab;

/** Pure monotonic two-read decision window; world/identity assertions are supplied by the actual host. */
final class ResetWindow {
    enum Result { PENDING, COMPLETE, REFUSED }
    private final long start;
    private int reads;
    private boolean done,refused;
    ResetWindow(long start) {
        if(start<0||start>Long.MAX_VALUE-2)throw new IllegalArgumentException("invalid start");
        this.start=start;
    }
    static boolean canStart(int stable,boolean terminal,boolean clear) {
        return stable>=21&&terminal&&clear;
    }
    Result observe(long now,boolean fresh,boolean physical) {
        if(refused||done)return Result.REFUSED;
        if(!physical){refused=true;return Result.REFUSED;}
        // A callback in the same game tick as the click is not a readback.
        if(now==start&&reads==0)return Result.PENDING;
        if(now!=start+reads+1||!fresh){refused=true;return Result.REFUSED;}
        if(++reads==2){done=true;return Result.COMPLETE;}
        return Result.PENDING;
    }
}
