package fr.tlc.expedition.core;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Set;
import fr.tlc.expedition.core.SharedPhaseNotes.Comparison;
import fr.tlc.expedition.core.RecapSummaryProjection.Filter;
import fr.tlc.expedition.core.RecapSummaryProjection.Line;
import fr.tlc.expedition.core.RecapSummaryProjection.Page;
import fr.tlc.expedition.core.TrialClock.Value;

/** Offline pure status/page contract. All phases and values are synthetic. */
public final class RecapSummaryProjectionTest {
    private static int checks;
    private static void check(boolean value){
        if(!value)throw new AssertionError("recap projection check "+checks);
        checks++;
    }
    private static SharedPhaseNotes.View row(long phase,Comparison comparison){
        return switch(comparison){
            case INCOMPLETE -> new SharedPhaseNotes.View(phase,Set.of(Value.A),Set.of(),comparison);
            case AMBIGUOUS -> new SharedPhaseNotes.View(phase,Set.of(Value.A,Value.B),Set.of(Value.A),comparison);
            case TWO_POSTS_SAME_PHASE -> new SharedPhaseNotes.View(phase,Set.of(Value.A),Set.of(Value.B),comparison);
        };
    }
    private static Page page(List<Line> lines,Filter filter,int number){
        return RecapSummaryProjection.page(lines,filter,number).orElseThrow();
    }
    public static void main(String[] args){
        check(Filter.fromToken(null)==Filter.ALL);
        check(Filter.fromToken("incompletes")==Filter.INCOMPLETE);
        check(Filter.fromToken("ambigues")==Filter.AMBIGUOUS);
        check(Filter.fromToken("documentees")==Filter.TWO_POSTS);
        check(Filter.fromToken("unknown")==null);
        check(Filter.ALL.suffix().isEmpty());
        check(Filter.INCOMPLETE.suffix().equals(" incompletes"));
        check(RecapSummaryProjection.recapArguments(Filter.ALL,1).orElseThrow().equals("reprise sommaire 1"));
        check(RecapSummaryProjection.recapArguments(Filter.AMBIGUOUS,2).orElseThrow().equals("reprise sommaire ambigues 2"));
        check(RecapSummaryProjection.recapArguments(Filter.ALL,0).isEmpty());
        check(RecapSummaryProjection.recapArguments(Filter.ALL,RecapSummaryProjection.MAX_PAGES+1).isEmpty());
        check(RecapSummaryProjection.recapArguments(null,1).isEmpty());

        var rows=new ArrayList<SharedPhaseNotes.View>();
        for(int i=0;i<27;i++)rows.add(row(i,Comparison.values()[i%3]));
        var snapshot=RecapSummaryProjection.capture(rows).orElseThrow();
        check(snapshot.size()==27);
        check(page(snapshot,Filter.ALL,1).lines().size()==8);
        check(page(snapshot,Filter.ALL,1).lines().get(7).phase()==7);
        check(page(snapshot,Filter.ALL,1).hasNext());
        var displayed=page(snapshot,Filter.ALL,1);
        check(RecapSummaryProjection.chosenPhaseArguments(displayed,snapshot.get(7)).orElseThrow().equals("carnet rapprocher 7"));
        check(RecapSummaryProjection.chosenPhaseArguments(displayed,snapshot.get(8)).isEmpty());
        check(RecapSummaryProjection.chosenPhaseArguments(displayed,new Line(7, snapshot.get(7).comparison()==Comparison.AMBIGUOUS?Comparison.INCOMPLETE:Comparison.AMBIGUOUS)).isEmpty());
        check(RecapSummaryProjection.chosenPhaseArguments(displayed,null).isEmpty());
        check(RecapSummaryProjection.chosenPhaseArguments(null,snapshot.get(0)).isEmpty());
        for(Filter filter:List.of(Filter.INCOMPLETE,Filter.AMBIGUOUS,Filter.TWO_POSTS)){
            var first=page(snapshot,filter,1);
            var second=page(snapshot,filter,2);
            int offset=switch(filter){case INCOMPLETE -> 0; case TWO_POSTS -> 1; case AMBIGUOUS -> 2; default -> throw new AssertionError();};
            check(first.lines().size()==8&&first.hasNext());
            for(int i=0;i<8;i++)check(first.lines().get(i).phase()==offset+3L*i);
            check(second.lines().equals(List.of(snapshot.get(offset+24)))&&!second.hasNext());
            check(page(snapshot,filter,3).lines().isEmpty()&&!page(snapshot,filter,3).hasNext());
        }
        check(page(List.of(),Filter.AMBIGUOUS,1).lines().isEmpty());
        check(RecapSummaryProjection.page(snapshot,Filter.ALL,0).isEmpty());
        check(RecapSummaryProjection.page(snapshot,Filter.ALL,RecapSummaryProjection.MAX_PAGES+1).isEmpty());
        check(RecapSummaryProjection.page(snapshot,null,1).isEmpty());
        check(RecapSummaryProjection.page(List.of(new Line(-1,Comparison.INCOMPLETE)),Filter.ALL,1).isEmpty());
        check(RecapSummaryProjection.page(List.of(new Line(1,null)),Filter.ALL,1).isEmpty());
        check(RecapSummaryProjection.capture(Arrays.asList(rows.get(0),null)).isEmpty());
        check(RecapSummaryProjection.capture(List.of(rows.get(1),rows.get(0))).isEmpty());
        check(RecapSummaryProjection.capture(List.of(rows.get(0),rows.get(0))).isEmpty());
        check(RecapSummaryProjection.capture(null).isEmpty());

        var bounded=new ArrayList<SharedPhaseNotes.View>();
        for(int i=0;i<SharedPhaseNotes.MAX_SHARED_KEYS;i++)bounded.add(row(i,Comparison.INCOMPLETE));
        var exact=RecapSummaryProjection.capture(bounded).orElseThrow();
        var last=page(exact,Filter.INCOMPLETE,RecapSummaryProjection.MAX_PAGES);
        check(last.lines().size()==8&&!last.hasNext());
        bounded.add(row(SharedPhaseNotes.MAX_SHARED_KEYS,Comparison.INCOMPLETE));
        check(RecapSummaryProjection.capture(bounded).isEmpty());

        var one=RecapSummaryProjection.capture(List.of(row(5,Comparison.TWO_POSTS_SAME_PHASE))).orElseThrow();
        var changedValues=RecapSummaryProjection.capture(List.of(new SharedPhaseNotes.View(5,
            Set.of(Value.B),Set.of(Value.A),Comparison.TWO_POSTS_SAME_PHASE))).orElseThrow();
        check(one.equals(changedValues)); // a status-only summary has no value-bearing state
        check(!one.equals(RecapSummaryProjection.capture(List.of(row(5,Comparison.INCOMPLETE))).orElseThrow()));
        check(!one.equals(RecapSummaryProjection.capture(List.of(row(6,Comparison.TWO_POSTS_SAME_PHASE))).orElseThrow()));
        check(!one.equals(RecapSummaryProjection.capture(List.of()).orElseThrow()));
        boolean immutable=false;
        try{snapshot.add(new Line(99,Comparison.INCOMPLETE));}catch(UnsupportedOperationException expected){immutable=true;}
        check(immutable);
        immutable=false;
        try{page(snapshot,Filter.ALL,1).lines().clear();}catch(UnsupportedOperationException expected){immutable=true;}
        check(immutable);
        System.out.println("RecapSummaryProjection offline: "+checks+" checks; no game, private material or observation.");
    }
}
