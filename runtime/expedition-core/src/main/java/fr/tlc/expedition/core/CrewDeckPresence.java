package fr.tlc.expedition.core;

/** Pure, conservative geometry for the stock #407 deck. Inputs must be
 * calculated by the owning native server, never by a packet or role claimant.
 * This class does not authenticate, attest contact, or control anything. */
final class CrewDeckPresence {
    enum Cell { SPRUCE_FLOOR, AIR, OTHER_OR_UNAVAILABLE }
    @FunctionalInterface interface ReadCell { Cell read(int x,int y,int z); }
    record Box(double minX,double minY,double minZ,double maxX,double maxY,double maxZ) {}
    private static boolean finite(double... values){for(double v:values)if(!Double.isFinite(v))return false;return true;}

    /** Exact 5x11 interior of the known 698-cell cabin, excluding the side
     * nacelles/roof/quay. A conservative inverse projection of the complete
     * world body must fit. Any non-air cell in the occupied headroom fails,
     * including desks, links or levers touched by the resulting envelope. */
    static boolean supported(Box b,double feetY,ReadCell read){
        if(b==null||read==null||!finite(b.minX,b.minY,b.minZ,b.maxX,b.maxY,b.maxZ,feetY)
            ||b.minX>=b.maxX||b.minY>=b.maxY||b.minZ>=b.maxZ
            ||b.minX < -2||b.maxX > 3||b.minZ < -5||b.maxZ > 6
            ||b.minY < .75||b.minY > 1.15||feetY < .9||feetY > 1.10||b.maxY > 3.25
            ||b.maxX-b.minX>1.5||b.maxZ-b.minZ>1.5||b.maxY-b.minY>2.5)return false;
        int x0=(int)Math.floor(b.minX),x1=(int)Math.floor(Math.nextDown(b.maxX));
        int z0=(int)Math.floor(b.minZ),z1=(int)Math.floor(Math.nextDown(b.maxZ));
        int y1=(int)Math.floor(Math.nextDown(b.maxY));
        if(x1<x0||z1<z0||y1<1||y1>3)return false;
        for(int x=x0;x<=x1;x++)for(int z=z0;z<=z1;z++){
            if(read.read(x,0,z)!=Cell.SPRUCE_FLOOR)return false;
            for(int y=1;y<=y1;y++)if(read.read(x,y,z)!=Cell.AIR)return false;
        }
        return true;
    }
    private CrewDeckPresence(){}
}
