package fr.tlc.expedition.core;

import java.util.Map;
import java.util.Objects;
import java.util.Optional;
import net.minecraft.network.chat.Component;

/**
 * Redacted worksite footprint display (#123). Pure rendering only. The existing
 * trusted site/board owner must independently authorize the exact Selection and
 * verify issuer/content of the private summary; the digest is not a signature.
 * No event, command, world, data read, placement, or automatic registration.
 */
public final class WorkFootprintCard {
    private WorkFootprintCard() {}
    private static final int CAP = 512;
    public static final String SCHEMA = "tlc-work-footprint-v1";

    /** Internal typed bridge from the pinned author-side compiler. Never a UI/log/packet. */
    public record Summary(String schema, String fingerprint, Map<String,Integer> bill,
                          int placements, int removals, int alreadyFinal,
                          int foundations, int clearance, int protectedCells) {
        public Summary {
            Objects.requireNonNull(bill);
            if (!SCHEMA.equals(schema) || fingerprint == null || !fingerprint.matches("[a-f0-9]{64}")
                || bill.isEmpty() || bill.size() > WorkFundingLedger.MAX_MATERIALS)
                throw new IllegalArgumentException("work footprint unavailable");
            bill = Map.copyOf(bill);
            long units=0;
            for(var e:bill.entrySet()) {
                String item=e.getKey();int amount=e.getValue();
                if(item.length()>128||!item.matches("[a-z0-9_.-]+:[a-z0-9_./-]+")||amount<1||amount>WorkFundingLedger.MAX_UNITS)
                    throw new IllegalArgumentException("work footprint unavailable");
                units+=amount;
            }
            long total=(long)placements+removals+alreadyFinal+foundations+clearance+protectedCells;
            if(placements<1||removals<0||alreadyFinal<0||foundations<0||clearance<0||protectedCells<0
                ||units!=placements||units>WorkFundingLedger.MAX_UNITS||total<1||total>CAP)
                throw new IllegalArgumentException("work footprint unavailable");
        }
        @Override public String toString(){return "WorkFootprintSummary[redacted]";}
    }

    /** Render only after the actual worksite owner has revalidated discovery, current
     * selection and authoritative private compiler evidence. This method cannot
     * perform those checks itself or establish whether a work is safe/allowed. */
    public static Optional<Component> render(WorkFundingLedger.Plan exactPlan, Summary summary) {
        if(exactPlan==null||summary==null||!exactPlan.exactDigest().equals(summary.fingerprint())
            ||!exactPlan.bill().equals(summary.bill()))return Optional.empty();
        // Every displayed string is fixed or bounded numeric content. No identifier,
        // material registry key, position, author string or future location escapes.
        var text=Component.literal("CHANTIER — Emprise prévue (aperçu non cartographique)");
        text.append(Component.literal("\nPoses envisagées : "+summary.placements()
            +" | retraits envisagés : "+summary.removals()+" | cellules déjà à l'état final constaté : "+summary.alreadyFinal()));
        text.append(Component.literal("\nContrôles du plan : "+summary.foundations()+" fondations, "
            +summary.clearance()+" dégagements, "+summary.protectedCells()+" cellules protégées prévues."));
        text.append(Component.literal("\nDevis lié : "+summary.placements()+" unités de matériaux ("
            +summary.bill().size()+" types). Les matériaux détaillés et vos reçus restent au tableau de chantier."));
        text.append(Component.literal("\nCe sont des comptes de cellules du plan observé, pas une carte, une distance, une largeur, un temps de trajet ou un état de chantier réalisé."));
        text.append(Component.literal("\nComparez avec un passage déjà accessible. Vous pouvez reporter, contourner ou revenir plus tard. Aucun droit de poser, retirer ou migrer n'est déduit de cet aperçu."));
        return Optional.of(text);
    }
}
