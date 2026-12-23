package fr.tlc.expedition.core;

import java.util.List;

public final class DirectorRhythmTest {
    private static int checks;
    private static void ck(boolean ok) { checks++; if (!ok) throw new AssertionError(checks); }
    private static DirectorRhythm.Frame f(long n, int pressure, DirectorRhythm.Mode mode,
            DirectorRhythm.Space space, boolean certain, boolean authored, boolean retreat) {
        return new DirectorRhythm.Frame(n,n,mode,space,pressure,certain,authored,retreat);
    }
    private static DirectorRhythm.Frame ready(long n,int pressure) {
        return f(n,pressure,DirectorRhythm.Mode.EXPEDITION,DirectorRhythm.Space.OPEN,true,false,true);
    }
    private static DirectorRhythm model(int budget) {
        return new DirectorRhythm(List.of(
            new DirectorRhythm.Entry("tone",DirectorRhythm.Phase.EXPLORE,1,6,1,true,true),
            new DirectorRhythm.Entry("trace",DirectorRhythm.Phase.EXPLORE,1,6,1,true,true),
            new DirectorRhythm.Entry("unreviewed",DirectorRhythm.Phase.EXPLORE,1,1,4,false,true),
            new DirectorRhythm.Entry("no-return",DirectorRhythm.Phase.EXPLORE,1,1,4,true,false)),budget,7);
    }
    public static void main(String[] args) {
        var a=model(2);var b=model(2);
        for(long n=1;n<=3;n++){ck(a.observe(ready(n,10)));ck(b.observe(ready(n,10)));}
        ck(a.phase()==DirectorRhythm.Phase.EXPLORE);
        var p=a.suggest().orElseThrow();var foreign=b.suggest().orElseThrow();
        ck(p.id().equals(foreign.id()));ck(!a.accept(foreign,ready(3,10)));
        ck(!a.accept(p,ready(2,11)));ck(a.suggest().orElseThrow()==p);
        ck(a.accept(p,ready(3,10)));ck(!a.accept(p,ready(3,10)));ck(a.remainingBudget()==1);
        for(long n=4;n<7;n++){ck(a.observe(ready(n,10)));ck(a.suggest().isEmpty());}
        ck(a.observe(ready(7,10)));var q=a.suggest().orElseThrow();ck(!p.id().equals(q.id()));
        ck(a.accept(q,ready(7,10)));ck(a.remainingBudget()==0);
        ck(a.observe(ready(20,10)));ck(a.suggest().isEmpty());
        for(var mode:DirectorRhythm.Mode.values()){
            if(mode==DirectorRhythm.Mode.EXPEDITION)continue;
            var x=model(2);for(long n=1;n<=3;n++)x.observe(ready(n,10));var old=x.suggest().orElseThrow();
            var blocked=f(4,10,mode,DirectorRhythm.Space.OPEN,true,false,true);
            ck(x.observe(blocked));ck(x.suggest().isEmpty());ck(!x.accept(old,blocked));
            ck(x.observe(ready(5,10)));ck(x.suggest().isEmpty());
        }
        for(var blocked:List.of(
            f(4,10,DirectorRhythm.Mode.EXPEDITION,DirectorRhythm.Space.PROTECTED,true,false,true),
            f(4,10,DirectorRhythm.Mode.EXPEDITION,DirectorRhythm.Space.UNKNOWN,true,false,true),
            f(4,10,DirectorRhythm.Mode.EXPEDITION,DirectorRhythm.Space.OPEN,false,false,true),
            f(4,10,DirectorRhythm.Mode.EXPEDITION,DirectorRhythm.Space.OPEN,true,true,true),
            f(4,10,DirectorRhythm.Mode.EXPEDITION,DirectorRhythm.Space.OPEN,true,false,false))){
            var x=model(2);for(long n=1;n<=3;n++)x.observe(ready(n,10));var old=x.suggest().orElseThrow();
            ck(x.observe(blocked));ck(x.suggest().isEmpty());ck(!x.accept(old,blocked));
            ck(x.remainingBudget()==2);
        }
        var x=model(2);for(long n=1;n<=3;n++)x.observe(ready(n,10));
        var old=x.suggest().orElseThrow();ck(!x.observe(ready(2,10)));
        ck(x.observe(new DirectorRhythm.Frame(4,3,DirectorRhythm.Mode.EXPEDITION,DirectorRhythm.Space.OPEN,10,true,false,true)));
        ck(!x.accept(old,ready(3,10)));ck(x.suggest().isEmpty());
        x.observe(ready(5,10));x.observe(ready(6,10));ck(x.phase()==DirectorRhythm.Phase.EXPLORE);
        x.observe(ready(7,100));ck(x.phase()==DirectorRhythm.Phase.EXPLORE);
        x.observe(ready(8,100));ck(x.phase()==DirectorRhythm.Phase.BUILD);
        x.observe(ready(9,100));x.observe(ready(10,100));ck(x.phase()==DirectorRhythm.Phase.PEAK);ck(x.suggest().isEmpty());
        x.observe(ready(11,30));ck(x.phase()==DirectorRhythm.Phase.PEAK); // hysteresis
        x.observe(ready(12,0));ck(x.phase()==DirectorRhythm.Phase.RECOVER);
        for(long n=13;n<=17;n++)x.observe(ready(n,0));ck(x.phase()==DirectorRhythm.Phase.EXPLORE);
        ck(x.observe(ready(250,0)));ck(x.suggest().isEmpty());
        var repeat=new DirectorRhythm(List.of(new DirectorRhythm.Entry("tone",DirectorRhythm.Phase.EXPLORE,1,6,2,true,true)),4,7);
        for(long n=1;n<=3;n++)repeat.observe(ready(n,10));
        ck(repeat.accept(repeat.suggest().orElseThrow(),ready(3,10)));
        repeat.observe(ready(7,10));ck(repeat.suggest().isEmpty()); // global delay elapsed, entry still cooling
        repeat.observe(ready(9,10));ck(repeat.accept(repeat.suggest().orElseThrow(),ready(9,10)));
        repeat.observe(ready(20,10));ck(repeat.suggest().isEmpty());ck(repeat.remainingBudget()==2);
        for(boolean viaObserve : List.of(false,true)){
            for(long revision : List.of(3L,4L)){
                var gated=model(2);
                for(long n=1;n<=3;n++)gated.observe(ready(n,10));
                var offer=gated.suggest().orElseThrow();
                var divergent=f(revision,10,DirectorRhythm.Mode.PAUSE,DirectorRhythm.Space.PROTECTED,true,false,true);
                if(viaObserve) ck(gated.observe(divergent)==(revision>3));
                else ck(!gated.accept(offer,divergent));
                ck(!gated.accept(offer,ready(3,10)));ck(gated.suggest().isEmpty());ck(gated.remainingBudget()==2);
                ck(!gated.observe(ready(revision,10)));
                ck(gated.observe(ready(revision+1,10)));ck(gated.suggest().isEmpty());
                ck(gated.observe(ready(revision+2,10)));ck(gated.suggest().isEmpty());
                ck(gated.observe(ready(revision+3,10)));ck(gated.suggest().isPresent());
            }
        }
        var zero=model(0);for(long n=1;n<=3;n++)zero.observe(ready(n,10));ck(zero.suggest().isEmpty());
        System.out.println("DirectorRhythm: "+checks+" checks passed");
    }
}
