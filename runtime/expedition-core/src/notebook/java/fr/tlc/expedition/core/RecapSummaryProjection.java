package fr.tlc.expedition.core;

import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import fr.tlc.expedition.core.SharedPhaseNotes.Comparison;

/** Pure status-only presentation for the optional notebook overlay.
 * Never reads a shared value set, identity, audience, private note or world. */
public final class RecapSummaryProjection {
    public static final int PAGE_SIZE=8;
    public static final int MAX_PAGES=(SharedPhaseNotes.MAX_SHARED_KEYS+PAGE_SIZE-1)/PAGE_SIZE;
    private RecapSummaryProjection(){}

    public enum Filter {
        ALL(null,"tous les états",null),
        INCOMPLETE("incompletes","comparaisons incomplètes",Comparison.INCOMPLETE),
        AMBIGUOUS("ambigues","comparaisons ambiguës",Comparison.AMBIGUOUS),
        TWO_POSTS("documentees","deux postes documentés",Comparison.TWO_POSTS_SAME_PHASE);
        private final String token,label;
        private final Comparison comparison;
        Filter(String token,String label,Comparison comparison){
            this.token=token;this.label=label;this.comparison=comparison;
        }
        public static Filter fromToken(String token){
            if(token==null)return ALL;
            for(var candidate:values())if(token.equals(candidate.token))return candidate;
            return null;
        }
        public String suffix(){return token==null?"":" "+token;}
        public String label(){return label;}
        private boolean includes(Comparison state){return comparison==null||comparison==state;}
    }

    /** Immutable projection containing only fields already shown in the historical recap. */
    public record Line(long phase,Comparison comparison){}
    /** No total count, private values or unrelated categories in the selected page. */
    public record Page(List<Line> lines,boolean hasNext){
        public Page{lines=List.copyOf(lines);}
    }

    /** Fixed arguments for navigating the same signed command. Only
     * synthetic filter tokens and bounded page numbers, never values. */
    static Optional<String> recapArguments(Filter filter,int page){
        if(filter==null||page<1||page>MAX_PAGES)return Optional.empty();
        return Optional.of("reprise sommaire"+filter.suffix()+" "+page);
    }

    /** The row must already belong to the authorized displayed page.
     * This is only an editable command suggestion, never a request. */
    static Optional<String> chosenPhaseArguments(Page selected,Line row){
        if(selected==null||row==null||row.phase()<0||row.comparison()==null
            ||selected.lines().size()>PAGE_SIZE||!selected.lines().contains(row))
            return Optional.empty();
        return Optional.of("carnet rapprocher "+row.phase());
    }

    /** The caller must supply the already authorized current-audience list,
     * not a historical lookup. This helper is not an authority check. */
    public static Optional<List<Line>> capture(List<SharedPhaseNotes.View> rows){
        if(rows==null||rows.size()>SharedPhaseNotes.MAX_SHARED_KEYS)return Optional.empty();
        var result=new ArrayList<Line>(rows.size());
        long previous=-1;
        for(var row:rows){
            if(row==null||row.phase()<=previous||row.comparison()==null
                ||result.size()>=SharedPhaseNotes.MAX_SHARED_KEYS)return Optional.empty();
            previous=row.phase();
            result.add(new Line(row.phase(),row.comparison()));
        }
        if(result.size()!=rows.size())return Optional.empty();
        return Optional.of(List.copyOf(result));
    }

    /** Filter first, then paginate; a missing/empty match is not absence of
     * an observation in the world. The filtered page begins at 1. */
    public static Optional<Page> page(List<Line> snapshot,Filter filter,int page){
        if(snapshot==null||filter==null||page<1||page>MAX_PAGES
            ||snapshot.size()>SharedPhaseNotes.MAX_SHARED_KEYS)return Optional.empty();
        int start=(page-1)*PAGE_SIZE,matched=0,seen=0;
        var lines=new ArrayList<Line>(PAGE_SIZE);
        boolean hasNext=false;
        long previous=-1;
        for(var line:snapshot){
            if(line==null||line.phase()<=previous||line.comparison()==null
                ||seen++>=SharedPhaseNotes.MAX_SHARED_KEYS)return Optional.empty();
            previous=line.phase();
            if(!filter.includes(line.comparison()))continue;
            if(matched>=start&&matched<start+PAGE_SIZE)lines.add(line);
            else if(matched>=start+PAGE_SIZE)hasNext=true;
            matched++;
        }
        if(seen!=snapshot.size())return Optional.empty();
        return Optional.of(new Page(lines,hasNext));
    }
}
