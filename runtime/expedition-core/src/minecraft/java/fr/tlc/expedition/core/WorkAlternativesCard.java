package fr.tlc.expedition.core;

import java.util.Objects;
import java.util.Optional;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.Item;

/** Private, passive #123 comparison of two disclosed equivalent-purpose plans.
 * No host invocation, installation, event, inventory read, transaction or mutation. */
public final class WorkAlternativesCard {
    private WorkAlternativesCard() {}
    public static final String SCHEMA = "tlc-work-alternatives-v1";

    /** Internal bridge from the independently authenticated current compiler.
     * The owner checks issuer, integrity, freshness, same installed site and
     * equivalent purpose. Neither these objects nor their digest are permits. */
    public record Comparison(String schema, WorkFootprintCard.Summary first, WorkFootprintCard.Summary second) {
        public Comparison {
            if (!SCHEMA.equals(schema)) throw new IllegalArgumentException("work comparison unavailable");
            Objects.requireNonNull(first);
            Objects.requireNonNull(second);
            if (first.fingerprint().equals(second.fingerprint())
                || first.foundations()!=second.foundations()
                || first.clearance()!=second.clearance()
                || first.protectedCells()!=second.protectedCells()
                || cells(first)!=cells(second))
                throw new IllegalArgumentException("work comparison unavailable");
        }
        @Override public String toString(){return "WorkComparison[redacted]";}
    }

    private static int cells(WorkFootprintCard.Summary s) {
        return s.placements()+s.removals()+s.alreadyFinal();
    }
    private static boolean anchored(WorkFundingBoardPresenter.Selection s, WorkFootprintCard.Summary summary) {
        if (!s.world().equals(s.registry().worldId())) return false;
        var entry=s.registry().works().get(s.exactPlan().workId());
        return entry!=null && s.dimension().equals(entry.dimension())
            && s.exactPlan().equals(entry.ledger().plan())
            && s.exactPlan().exactDigest().equals(summary.fingerprint())
            && s.exactPlan().bill().equals(summary.bill());
    }

    /** Owner only: BOTH selections independently read-authorized for the same
     * actor and installed site, against current anchored/reconciled registry;
     * comparison independently verified and revalidated before private display.
     * A same-world identity alone cannot establish site identity or permission. */
    public static Optional<Component> render(WorkFundingBoardPresenter.Selection a,
            WorkFundingBoardPresenter.Selection b, Comparison comparison) {
        if (a==null||b==null||comparison==null
            || !a.world().equals(b.world()) || !a.dimension().equals(b.dimension())
            || !a.registry().equals(b.registry())
            || a.exactPlan().workId().equals(b.exactPlan().workId())
            || !anchored(a,comparison.first()) || !anchored(b,comparison.second()))
            return Optional.empty();
        var first=comparison.first();var second=comparison.second();
        var text=Component.literal("CHANTIER — Deux variantes du même périmètre");
        text.append(Component.literal(row("A",first)));
        text.append(Component.literal(row("B",second)));
        int delta=second.placements()-first.placements();
        text.append(Component.literal("\nÉcart de devis B par rapport à A : "
            +(delta==0?"même total":delta>0?"+"+delta+" unités":delta+" unités")+"."));
        text.append(Component.literal("\nCe sont des quantités prévues, pas une mesure de coût, de solidité,"
            +" de sécurité ou de performance. Les matériaux peuvent être différents ; voir chaque devis."));
        text.append(Component.literal("\nAucune option recommandée ni sélectionnée : vous pouvez comparer,"
            +" reporter, choisir un détour ou revenir plus tard. Aucun dépôt, transfert ou travail lancé."));
        return Optional.of(text);
    }
    /** Explicit detail of the already authorized two quotes. Never
     * uses receipts, stock, other actors, work IDs or any raw item key in the
     * message. The normal summary remains separate and unchanged. */
    static Optional<Component> renderMaterials(WorkFundingBoardPresenter.Selection a,
            WorkFundingBoardPresenter.Selection b,Comparison comparison){
        var summary=render(a,b,comparison);
        if(summary.isEmpty())return Optional.empty();
        var rows=WorkFundingBoard.differences(a.exactPlan(),b.exactPlan());
        if(rows.isEmpty())return Optional.empty();
        MutableComponent text=Component.literal("CHANTIER — Différences de matériaux prévues (B par rapport à A)");
        if(rows.get().isEmpty())text.append(Component.literal("\nAucun type ni quantité ne diffère entre ces devis."));
        var seen=java.util.Collections.newSetFromMap(new java.util.IdentityHashMap<Item,Boolean>());
        for(var row:rows.get()){
            var key=ResourceLocation.tryParse(row.material());
            if(key==null)return Optional.empty();
            var item=BuiltInRegistries.ITEM.getOptional(key).orElse(Items.AIR);
            if(item==Items.AIR||!key.equals(BuiltInRegistries.ITEM.getKey(item))||!seen.add(item))
                return Optional.empty();
            text.append(Component.literal("\n")).append(Component.translatable(item.getDescriptionId()))
                .append(Component.literal(" : A "+row.first()+" | B "+row.second()+" | écart "+(row.delta()>0?"+":"")+row.delta()));
        }
        text.append(Component.literal("\nSeuls les matériaux dont la quantité prévue diffère sont affichés. "
            +"Zéro signifie absent du devis concerné, pas du monde ou du stock. "
            +"N'en déduisez ni achat, matériaux disponibles, manque de financement, coût réel, sécurité ou travaux à exécuter. "
            +"Aucune variante choisie, aucune contribution ni transfert."));
        return Optional.of(text);
    }
    private static String row(String label, WorkFootprintCard.Summary s){
        return "\n"+label+" : "+s.placements()+" unités ("+s.bill().size()+" types), "
            +s.removals()+" retraits envisagés, "+s.alreadyFinal()+" cellules déjà constatées finales.";
    }
}
