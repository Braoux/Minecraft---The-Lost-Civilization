package fr.tlc.expedition.core;

import java.util.*;
import static fr.tlc.expedition.core.NarrativeProfile.*;
import static fr.tlc.expedition.core.NarrativeProfile.Axis.*;

/** Initial explicit authored example, not adopted scenes or questionnaire. */
public final class NarrativeProfileCatalog {
    private NarrativeProfileCatalog(){}
    public static Catalog synthetic(){
        var types=List.of(
            new Archetype("protector",Set.of(PRUDENCE,SOLIDARITY)),
            new Archetype("visionary",Set.of(AMBITION,CURIOSITY)),
            new Archetype("explorer",Set.of(CURIOSITY,AUTONOMY)),
            new Archetype("scientist",Set.of(EVIDENCE,CURIOSITY)),
            new Archetype("strategist",Set.of(PRUDENCE,COORDINATION)),
            new Archetype("survivor",Set.of(AUTONOMY,PRAGMATISM)),
            new Archetype("altruist",Set.of(SOLIDARITY,TRUST)),
            new Archetype("conservator",Set.of(PRESERVATION,PRUDENCE)),
            new Archetype("skeptic",Set.of(EVIDENCE,PRUDENCE)),
            new Archetype("opportunist",Set.of(AMBITION,PRAGMATISM)),
            new Archetype("leader",Set.of(COORDINATION,TRUST)),
            new Archetype("rebel",Set.of(AUTONOMY,AMBITION)),
            new Archetype("idealist",Set.of(SOLIDARITY,AMBITION)),
            new Archetype("mystic",Set.of(CURIOSITY,TRUST)),
            new Archetype("artisan",Set.of(PRAGMATISM,PRESERVATION)),
            new Archetype("knowledge-keeper",Set.of(PRESERVATION,EVIDENCE)));
        var byId=new TreeMap<String,Archetype>();
        for(var type:types)byId.put(type.id(),type);
        // Eight unrelated fictional opportunities. Two contexts for each possible pair.
        // Choice labels are opaque fixtures, not player-facing text or canon.
        var contexts=new TreeMap<String,Context>();
        add(contexts,"fixture-1",byId.get("protector"),byId.get("visionary"),byId.get("explorer"),byId.get("scientist"));
        add(contexts,"fixture-2",byId.get("strategist"),byId.get("survivor"),byId.get("altruist"),byId.get("conservator"));
        add(contexts,"fixture-3",byId.get("skeptic"),byId.get("opportunist"),byId.get("leader"),byId.get("rebel"));
        add(contexts,"fixture-4",byId.get("idealist"),byId.get("mystic"),byId.get("artisan"),byId.get("knowledge-keeper"));
        add(contexts,"fixture-5",byId.get("protector"),byId.get("strategist"),byId.get("skeptic"),byId.get("idealist"));
        add(contexts,"fixture-6",byId.get("visionary"),byId.get("survivor"),byId.get("opportunist"),byId.get("mystic"));
        add(contexts,"fixture-7",byId.get("explorer"),byId.get("altruist"),byId.get("leader"),byId.get("artisan"));
        add(contexts,"fixture-8",byId.get("scientist"),byId.get("conservator"),byId.get("rebel"),byId.get("knowledge-keeper"));
        return new Catalog(1,byId,contexts);
    }
    private static void add(Map<String,Context> out,String context,Archetype... hints){
        var choices=new TreeMap<String,Choice>();
        for(int i=0;i<hints.length;i++){
            var choice="choice-"+(char)('a'+i);
            var weights=new EnumMap<Axis,Integer>(Axis.class);
            for(var axis:hints[i].axes())weights.put(axis,2);
            choices.put(choice,new Choice(choice,weights));
        }
        out.put(context,new Context(context,choices));
    }
}
