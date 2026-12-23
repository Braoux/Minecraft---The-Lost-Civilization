import fr.tlc.expedition.core.*;
import static fr.tlc.expedition.core.NarrativeProfile.*;
import static fr.tlc.expedition.core.NarrativeProfile.Axis.*;
import java.util.*;

public final class NarrativeProfileTest {
    private static int checks;
    private static void must(boolean condition){checks++;if(!condition)throw new AssertionError("check "+checks);}
    private static UUID id(long n){return new UUID(0,n);}
    private static final UUID CAM=id(1), PLAYER=id(2), OTHER=id(3);
    private static Profile view(NarrativeProfile p){return p.personal(CAM,PLAYER).orElseThrow();}
    private static long epoch(NarrativeProfile p){return p.epoch(CAM,PLAYER).orElseThrow();}
    private static Change note(NarrativeProfile p,String context,String choice){
        return p.observe(CAM,PLAYER,epoch(p),Participation.PERSONAL,context,choice);
    }
    private static NarrativeProfile enabled(Catalog c){
        var p=new NarrativeProfile(CAM,PLAYER,c);
        must(p.consent(CAM,PLAYER,0,true)==Change.APPLIED&&epoch(p)==1);
        return p;
    }
    private static void choose(NarrativeProfile p,List<Map.Entry<String,String>> zs){
        for(var z:zs)must(note(p,z.getKey(),z.getValue())==Change.APPLIED);
    }
    private static List<Map.Entry<String,String>> matches(Catalog c,Archetype a){
        var matches=new ArrayList<Map.Entry<String,String>>();
        for(var context:c.contexts().values())
            for(var choice:context.choices().values())
                if(choice.weights().keySet().equals(a.axes()))matches.add(Map.entry(context.id(),choice.id()));
        matches.sort(Map.Entry.comparingByKey());
        return matches;
    }
    private static void invalid(Runnable r){
        try{r.run();throw new AssertionError("invalid input accepted");}catch(IllegalArgumentException ex){checks++;}
    }
    public static void main(String[] args){
        var c=NarrativeProfileCatalog.synthetic();
        must(c.contexts().size()==8&&c.archetypes().size()==16);
        // Every defined archetype reachable with two unique positive contexts, never one.
        for(var a:c.archetypes().values()){
            var zs=matches(c,a);must(zs.size()==2&&!zs.get(0).getKey().equals(zs.get(1).getKey()));
            var p=enabled(c);choose(p,zs.subList(0,1));must(view(p).kind()==Kind.INDETERMINATE);
            choose(p,zs.subList(1,2));must(view(p).equals(new Profile(Kind.DOMINANT,List.of(a.id()))));
            var q=enabled(c);var reversed=new ArrayList<>(zs);Collections.reverse(reversed);choose(q,reversed);
            must(view(q).equals(view(p)));
        }

        var p=new NarrativeProfile(CAM,PLAYER,c);
        must(view(p).kind()==Kind.NEUTRAL&&note(p,"fixture-1","choice-a")==Change.NO_EVIDENCE);
        must(p.personal(CAM,OTHER).isEmpty()&&p.personal(id(10),PLAYER).isEmpty()
            &&p.epoch(CAM,OTHER).isEmpty());
        must(p.consent(CAM,OTHER,0,true)==Change.REFUSED
            &&p.consent(id(10),PLAYER,0,true)==Change.REFUSED
            &&p.consent(CAM,PLAYER,0,true)==Change.APPLIED);
        must(p.consent(CAM,PLAYER,1,true)==Change.REPLAY&&epoch(p)==1);
        for(var kind:List.of(Participation.ABSENT,Participation.REFUSED,Participation.COLLECTIVE,Participation.PASSIVE))
            must(p.observe(CAM,PLAYER,1,kind,null,null)==Change.NO_EVIDENCE);
        must(view(p).kind()==Kind.INDETERMINATE);
        must(note(p,"fixture-1","choice-a")==Change.APPLIED&&note(p,"fixture-1","choice-a")==Change.REPLAY
            &&note(p,"fixture-1","choice-b")==Change.REFUSED&&view(p).kind()==Kind.INDETERMINATE);
        must(note(p,"unknown","choice-a")==Change.REFUSED&&note(p,"fixture-5",null)==Change.REFUSED);
        must(p.observe(CAM,OTHER,1,Participation.PERSONAL,"fixture-5","choice-a")==Change.REFUSED);
        must(note(p,"fixture-5","choice-a")==Change.APPLIED&&view(p).labels().equals(List.of("protector")));
        var q=new NarrativeProfile(CAM,OTHER,c);
        must(q.consent(CAM,OTHER,0,true)==Change.APPLIED);
        for(var z:matches(c,c.archetypes().get("protector")))
            must(q.observe(CAM,OTHER,1,Participation.PERSONAL,z.getKey(),z.getValue())==Change.APPLIED);
        must(q.personal(CAM,OTHER).orElseThrow().equals(view(p))&&q.personal(CAM,PLAYER).isEmpty());
        must(!view(p).toString().contains("protector"));
        must(p.consent(CAM,PLAYER,1,false)==Change.APPLIED&&view(p).kind()==Kind.NEUTRAL&&epoch(p)==2);
        must(p.observe(CAM,PLAYER,1,Participation.PERSONAL,"fixture-5","choice-a")==Change.REFUSED);
        must(p.consent(CAM,PLAYER,2,true)==Change.APPLIED&&view(p).kind()==Kind.INDETERMINATE);
        must(note(p,"fixture-1","choice-a")==Change.APPLIED&&p.reset(CAM,OTHER,3)==Change.REFUSED);
        must(p.reset(CAM,PLAYER,3)==Change.APPLIED&&epoch(p)==4&&view(p).kind()==Kind.INDETERMINATE);
        must(p.observe(CAM,PLAYER,3,Participation.PERSONAL,"fixture-5","choice-a")==Change.REFUSED);
        must(note(p,"fixture-5","choice-a")==Change.APPLIED&&view(p).kind()==Kind.INDETERMINATE);

        // Two different ranked archetypes, exact tie, secondary tie, broad tie.
        var archetypes=Map.of("left",new Archetype("left",Set.of(CURIOSITY,AUTONOMY)),
            "right",new Archetype("right",Set.of(PRUDENCE,SOLIDARITY)),
            "extra",new Archetype("extra",Set.of(EVIDENCE,PRESERVATION)));
        var work=new HashMap<String,Context>();
        for(int i=0;i<6;i++){
            Axis x=i<2?CURIOSITY:i<4?PRUDENCE:EVIDENCE, y=i<2?AUTONOMY:i<4?SOLIDARITY:PRESERVATION;
            var context="context-"+i;
            var strong=new Choice("strong",Map.of(x,3,y,3));
            var weak=new Choice("weak",Map.of(x,2,y,2));
            work.put(context,new Context(context,Map.of("strong",strong,"weak",weak)));
        }
        var variant=new Catalog(2,archetypes,work);
        var h=enabled(variant);
        for(int i=0;i<4;i++)must(note(h,"context-"+i,"strong")==Change.APPLIED);
        must(view(h).equals(new Profile(Kind.HYBRID,List.of("left","right"))));
        for(int i=4;i<6;i++)must(note(h,"context-"+i,"strong")==Change.APPLIED);
        must(view(h).kind()==Kind.INDETERMINATE);
        var d=enabled(variant);
        for(int i=0;i<4;i++)must(note(d,"context-"+i,i<2?"strong":"weak")==Change.APPLIED);
        must(view(d).equals(new Profile(Kind.DOMINANT,List.of("left","right"))));
        for(int i=4;i<6;i++)must(note(d,"context-"+i,"weak")==Change.APPLIED);
        must(view(d).equals(new Profile(Kind.DOMINANT,List.of("left"))));

        // Maximum context count with all positive weights, still bounded and deterministic.
        var max=new HashMap<String,Context>();
        for(int i=0;i<MAX_CONTEXTS;i++){
            var x="bounded-"+i;max.put(x,new Context(x,work.get("context-0").choices()));
        }
        var cap=new Catalog(3,archetypes,max);
        var bounded=enabled(cap);
        for(var x:max.keySet())must(note(bounded,x,"strong")==Change.APPLIED);
        must(view(bounded).equals(new Profile(Kind.DOMINANT,List.of("left"))));
        must(note(bounded,"bounded-0","strong")==Change.REPLAY);
        max.put("overflow",new Context("overflow",work.get("context-0").choices()));
        invalid(()->new Catalog(4,archetypes,max));
        invalid(()->new Choice("invalid",Map.of(CURIOSITY,0)));
        invalid(()->new Choice("invalid",Map.of(CURIOSITY,MAX_WEIGHT+1)));
        invalid(()->new Archetype("invalid",Set.of(CURIOSITY)));
        invalid(()->new Context("invalid",Map.of("wrong",new Choice("right",Map.of(CURIOSITY,1)))));
        must(cap.contexts().size()==MAX_CONTEXTS&&!cap.contexts().containsKey("overflow"));
        System.out.println("NarrativeProfileTest: "+checks+" checks passed");
    }
}
