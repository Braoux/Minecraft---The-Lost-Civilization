package fr.tlc.expedition.core;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.UUID;

public final class ExpeditionAudienceRosterTest {
    private static int checks;
    private static void check(boolean yes) {
        checks++;
        if (!yes) throw new AssertionError();
    }
    private static UUID id(long x) { return new UUID(0,x); }
    private static ExpeditionAudienceRoster.Member m(long x, String name) {
        return new ExpeditionAudienceRoster.Member(id(x), name);
    }
    public static void main(String[] args) {
        var roster = new ExpeditionAudienceRoster(id(20), id(21));
        var alice = m(1, "Alice_1");
        var bob = m(2, "Bob_22");
        var chad = m(3, "Chad_3");
        check(roster.current(alice).isEmpty() && roster.current(null).isEmpty());
        var caller = new ArrayList<>(List.of(bob, alice));
        check(roster.replace(caller));
        caller.clear();
        var original = roster.current(alice).orElseThrow();
        check(original.trial().equals(id(20)) && original.audience().equals(id(21)) && original.revision()==1);
        var originalList = roster.recipients(alice, original).orElseThrow();
        check(originalList.equals(List.of(alice,bob)));
        try { originalList.clear(); throw new AssertionError(); }
        catch (UnsupportedOperationException expected) {checks++;}
        check(roster.recipients(chad, original).isEmpty());
        check(roster.recipients(null, original).isEmpty());
        check(roster.recipients(alice, null).isEmpty());
        check(roster.current(m(1, "Different_Name")).isEmpty());
        check(roster.replace(List.of(alice,bob)) && roster.current(bob).orElseThrow().equals(original));

        check(roster.replace(List.of(alice,bob,chad)));
        var late = roster.current(chad).orElseThrow();
        check(late.revision()==2 && roster.recipients(alice,original).isEmpty());
        check(roster.recipients(chad,late).orElseThrow().equals(List.of(alice,bob,chad)));
        check(roster.replace(List.of(alice)));
        var split = roster.current(alice).orElseThrow();
        check(split.revision()==3 && roster.current(bob).isEmpty() && roster.current(chad).isEmpty());
        check(roster.replace(List.of()));
        check(roster.current(alice).isEmpty() && roster.recipients(alice,split).isEmpty());
        check(roster.replace(List.of()));
        check(roster.replace(List.of(bob,alice)));
        var reunited = roster.current(alice).orElseThrow();
        check(reunited.revision()==5 && roster.recipients(alice,original).isEmpty());

        check(!roster.replace(List.of(alice, m(4, "aLiCe_1"))));
        check(roster.current(alice).isEmpty() && roster.recipients(bob,reunited).isEmpty());
        check(roster.replace(List.of(alice)) && roster.current(alice).orElseThrow().revision()==7);
        check(!roster.replace(List.of(alice,m(1,"Another_1"))) && roster.current(alice).isEmpty());
        check(!roster.replace(Arrays.asList(alice,null)));
        check(!roster.replace(null));
        try { m(9, "chat\nname"); throw new AssertionError(); }
        catch (IllegalArgumentException expected) {checks++;}
        var tooMany = new ArrayList<ExpeditionAudienceRoster.Member>();
        for (int i=0;i<9;i++) tooMany.add(m(i,"Member_"+i));
        check(!roster.replace(tooMany) && roster.current(tooMany.getFirst()).isEmpty());

        // Generation replacement is forced through explicit empty + grant by the native host.
        check(roster.replace(List.of(alice,bob)));
        long beforeGeneration = roster.current(alice).orElseThrow().revision();
        check(roster.replace(List.of()) && roster.replace(List.of(alice,bob)));
        check(roster.current(alice).orElseThrow().revision()==beforeGeneration+2);
        System.out.println("ExpeditionAudienceRosterTest passed "+checks+" checks");
    }
}
