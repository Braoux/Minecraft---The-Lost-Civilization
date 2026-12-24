import java.util.List;

/** Pure verifier for future pinned native Minecraft observation adapter. Not a game test. */
public final class CrewAirshipOracle {
    private CrewAirshipOracle() {}
    public record Frame(long tick, double x,double y,double z,double up,double angular,
                        double leftRpm,double rightRpm,double gas,double lift,
                        int balloonCapacity,int bodies,int players,boolean trackingSameParent) {
        public Frame {
            if(tick<0 || !finite(x,y,z,up,angular,leftRpm,rightRpm,gas,lift)
                || up<-1 || up>1 || angular<0 || gas<0 || lift<0 || balloonCapacity<0
                || bodies<0 || players<0) throw new IllegalArgumentException("invalid native sample");
        }
        private static boolean finite(double... values){for(double v:values)if(!Double.isFinite(v))return false;return true;}
    }
    public record Verdict(boolean filled,boolean held,boolean cruise,boolean stop,boolean tracked) {}
    private static double distance(Frame a, Frame b){return Math.hypot(b.x-a.x,b.z-a.z);}
    private static void stage(List<Frame> frames,int minDuration){
        if(frames.size()<3||frames.getLast().tick-frames.getFirst().tick<minDuration)throw new IllegalArgumentException("missing duration");
        long last=-1;for(Frame f:frames){if(f.tick<=last||(last>=0&&f.tick-last>20)||f.bodies!=1||f.players!=0)throw new IllegalArgumentException("cadence / physical identity refusal");last=f.tick;}
    }
    public static Verdict evaluate(List<Frame> fill,List<Frame> hover,List<Frame> cruise,List<Frame> stop){
        stage(fill,40);stage(hover,100);stage(cruise,160);stage(stop,100);
        if(fill.getLast().tick>=hover.getFirst().tick||hover.getLast().tick>=cruise.getFirst().tick||cruise.getLast().tick>=stop.getFirst().tick)throw new IllegalArgumentException("overlapping stages");
        boolean f=fill.stream().allMatch(v->v.balloonCapacity>0)&&fill.getLast().gas>0&&fill.getLast().lift>0;
        Frame h=hover.getFirst(), c=cruise.getFirst(), ce=cruise.getLast(), s=stop.getFirst();
        boolean hv=hover.stream().allMatch(v->v.up>=.94&&v.angular<=.25&&Math.abs(v.y-h.y)<=2&&distance(h,v)<=2&&Math.abs(v.leftRpm)<.01&&Math.abs(v.rightRpm)<.01)&&h.y-fill.getFirst().y>=3;
        double seconds=(ce.tick-c.tick)/20.0;
        boolean cv=distance(c,ce)/seconds>=6&&distance(c,ce)>=48&&cruise.stream().allMatch(v->v.up>=.94&&Math.abs(v.y-c.y)<=4&&v.angular<=.3&&v.leftRpm*v.rightRpm>0);
        boolean st=stop.stream().allMatch(v->Math.abs(v.leftRpm)<.01&&Math.abs(v.rightRpm)<.01&&v.up>=.94&&Math.abs(v.y-s.y)<=3)&&distance(stop.get(stop.size()-2),stop.getLast())<=1;
        // A nonplayer contact probe is only a collision/tracking diagnostic, never player walking.
        boolean t=hover.stream().allMatch(Frame::trackingSameParent)&&cruise.stream().allMatch(Frame::trackingSameParent);
        return new Verdict(f,hv,cv,st,t);
    }
}
