package fr.tlc.expedition.core;

import java.util.ArrayList;
import java.util.List;
import java.util.Objects;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.server.network.Filterable;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.component.WritableBookContent;
import net.minecraft.world.item.component.WrittenBookContent;
import static fr.tlc.expedition.core.CrewVoyageRoles.Role;

/**
 * Native vanilla hand-held book candidates for a future, explicitly reviewed
 * habitable airship expedition. Content factory only: no world, inventory,
 * block, actor, owner registry, control, route, recipe or event registration.
 * Constructing a book does not issue it or grant authority to its holder.
 */
public final class CrewAirshipBriefing {
    private CrewAirshipBriefing() {}
    private static final String AUTHOR="Équipage TLC";

    /** Proposed logical slots in a NEW isolated empty dedicated briefing
     * stock, not a reservation or permission to write the current barrel. */
    public record BookSlot(int slot, ItemStack stack) {
        public BookSlot {
            if(slot<0||slot>=6||stack==null||stack.isEmpty()||stack.getCount()!=1||
                (!stack.is(Items.WRITTEN_BOOK)&&!stack.is(Items.WRITABLE_BOOK)))
                throw new IllegalArgumentException("briefing book");
            stack=stack.copy();
        }
        @Override public ItemStack stack(){return stack.copy();}
    }

    private static ItemStack written(String title,String... pages) {
        if(title==null||title.isBlank()||title.length()>32||pages.length==0||pages.length>8)
            throw new IllegalArgumentException("briefing title/pages");
        var content=new ArrayList<Filterable<Component>>(pages.length);
        for(String page:pages){
            if(page==null||page.isBlank()||page.length()>220||page.lines().count()>10)
                throw new IllegalArgumentException("briefing page");
            // Fully literal, already resolved: no selector, score, NBT,
            // click action, URL, hidden text or player-derived content.
            content.add(Filterable.passThrough(Component.literal(page)));
        }
        var result=new ItemStack(Items.WRITTEN_BOOK);
        result.set(DataComponents.WRITTEN_BOOK_CONTENT,new WrittenBookContent(
            Filterable.passThrough(title),AUTHOR,0,List.copyOf(content),true));
        return result;
    }

    public static ItemStack commonManual(){
        return written("Vie à bord",
            "UN ÉQUIPAGE\n\nQuatre fonctions, une aventure commune. Préparez le départ à quai. Les postes se choisissent et s'échangent volontairement.",
            "AVANT DE PARTIR\n\nPilote : cap et arrêt.\nMachines : réserves.\nNavigation : route.\nOpérations : matériel.\nChacun annonce prêt ou attente.",
            "PARLEZ ENSEMBLE\n\nNavigation annonce le prochain repère ; pilote répète ; machines indique la marge ; opérations note le relevé utile.",
            "VIVRE À BORD\n\nPendant la croisière calme, discutez des découvertes et préparez l'escale. Un changement de poste se convient, jamais par surprise.",
            "ATTENTE OU DOUTE\n\nDites « attente ». Le groupe choisit une solution. Ne descendez jamais d'un appareil non sécurisé. Une lecture ne commande rien.",
            "AU RETOUR\n\nAttendez l'arrêt et l'accès sûr constatés. Comparez le matériel et les relevés. Un absent peut lire le résumé volontaire de l'expédition.",
            "MODE D'EMPLOI\n\nCe guide est indicatif. Il ne rend pas le vol, la sortie, le carburant ou les postes opérationnels. N'essayez que les fonctions autorisées."
        );
    }

    public static ItemStack roleManual(Role role){
        return switch(Objects.requireNonNull(role)){
            case DRIVER->written("Fiche pilotage",
                "PILOTAGE\n\nÀ l'avant, repérez les deux commandes de propulsion de la cabine. Attendez l'accord de départ et les indications de navigation.",
                "DÉCIDER\n\nRépétez le cap proposé. Demandez aux machines si la manœuvre est possible. Anticipez les obstacles et le lieu d'arrêt.",
                "À L'APPROCHE\n\nAnnoncez le ralentissement et l'attente. Si une commande de secours existe, elle reste indépendante des postes. N'annoncez pas d'arrêt sans constat.",
                "PASSATION\n\nLe poste pilote n'est échangeable qu'en état sûr vérifié. Décrivez le cap, le prochain repère et l'état réel du mouvement."
            );
            case ENGINEER->written("Fiche machines",
                "MACHINES\n\nRepérez les commandes de chauffe au plafond, l'établi à l'arrière et les circuits de propulsion. N'actionnez rien sans consigne de l'essai.",
                "DÉCIDER\n\nAvant le départ, annoncez les réserves constatées et ce qui reste inconnu. Proposez un rythme ou une pause au pilote.",
                "EN ROUTE\n\nSurveillez les signes de chauffe et de mouvement réellement visibles. Signalez une perte de marge ; demandez un arrêt si nécessaire.",
                "ATTENTION\n\nLa coque historique possède des moteurs créatifs et une chauffe abstraite. Ne confondez pas ce banc avec une autonomie au charbon qualifiée."
            );
            case NAVIGATION->written("Fiche navigation",
                "NAVIGATION\n\nÀ la table de cartographie avant, comparez les repères déjà visibles et les deux options d'itinéraire, si elles sont disponibles.",
                "DÉCIDER\n\nProposez une voie directe ou un détour selon le relief, les indications machines et la marge de retour. Le pilote confirme le choix.",
                "EN ROUTE\n\nAnnoncez les repères vus, obstacles et écarts. Distinguez une hypothèse d'un passage réellement observé. Préparez le point de retour.",
                "TRANSMETTRE\n\nIndiquez le prochain repère et les questions ouvertes. N'inscrivez aucune zone secrète ou position réelle dans un rapport automatique."
            );
            case OPERATIONS->written("Fiche opérations",
                "OPÉRATIONS\n\nÀ l'arrière, repérez le tonneau et l'établi. Avant le départ, vérifiez le matériel réellement présent avec l'équipage.",
                "DÉCIDER\n\nConvenez du matériel à rapporter et de ce qu'il faut observer. Annoncez les manquants au groupe. Ne prenez rien sans accord.",
                "EN ROUTE\n\nPréparez le relevé au moment convenu avec navigation. Notez le repère réellement vu, pas une réponse attendue ou une preuve inventée.",
                "AU RETOUR\n\nComparez vos observations et le contenu du stock. Proposez un résumé commun et les questions pour une prochaine expédition."
            );
        };
    }

    /** A voluntary verbal handoff rehearsal for two future crew members.
     * Literal prompts, not readings or instructions to operate controls.
     * Separate from the six historical books, no item or state created. */
    static List<String> handoffQuestions(Role role){
        return switch(Objects.requireNonNull(role)){
            case DRIVER->List.of(
                "Quel déplacement est réellement constaté, et qu'est-ce qui reste inconnu ?",
                "Quel prochain repère a été annoncé par navigation ?",
                "Quelles limites ont été signalées par machines ? Que faut-il encore vérifier ?");
            case ENGINEER->List.of(
                "Quelles réserves ont réellement été constatées et lesquelles restent inconnues ?",
                "Quelle modification ou anomalie a été observée depuis la dernière escale ?",
                "Quelle limite reste à transmettre au pilote, et quel manque aux opérations ?");
            case NAVIGATION->List.of(
                "Quel repère a été observé, et quelle hypothèse reste à vérifier ?",
                "Quelle option de route ou de retour a été discutée, sans la considérer sûre ?",
                "Quelle incertitude faut-il transmettre au pilote et aux opérations ?");
            case OPERATIONS->List.of(
                "Quel matériel a réellement été compté, et quel manque reste inconnu ?",
                "Quelle observation ou intervention reste à reprendre ?",
                "Quel point faut-il transmettre aux machines et à navigation ?");
        };
    }

    /** Voluntary shared manual notes, editable with the vanilla book UI.
     * Never auto-read, auto-export, author-sign or treat as native evidence. */
    public static ItemStack sharedLogTemplate(){
        var pages=List.of(
            "CARNET COLLECTIF\nFacultatif. Écrivez ici uniquement ce que vous souhaitez partager avec l'équipage.\n\nObjectif :\n",
            "AVANT LE DÉPART\nRoute proposée :\nMatériel constaté :\nRéserves connues :\nPoint de retour :\n",
            "EN ROUTE\nRepère observé :\nDécision commune :\nQuestion ouverte :\n",
            "AU RETOUR\nMatériel retrouvé :\nÀ revoir :\nRésumé pour un absent :\n"
        );
        List<Filterable<String>> content=pages.stream().map(Filterable::passThrough).toList();
        var result=new ItemStack(Items.WRITABLE_BOOK);
        result.set(DataComponents.WRITABLE_BOOK_CONTENT,new WritableBookContent(content));
        result.set(DataComponents.CUSTOM_NAME,Component.literal("Carnet collectif facultatif"));
        return result;
    }

    /** Optional separate writable maintenance/return notebook. Fresh vanilla
     * item and literal editable pages only; no observed data, automatic
     * record/reading, repair, delivery or slot in the historical six books. */
    public static ItemStack maintenanceLogTemplate(){
        var pages=List.of(
            "CARNET D'INTERVENTION\n\nFacultatif. Écrivez uniquement ce que vous voulez partager. Pas de noms, coordonnées ou secrets. Si vous ignorez une chose, notez inconnu.",
            "1 — SIGNAL OBSERVÉ\n\nCe qui a été réellement vu :\n\nHypothèse (pas une preuve) :\n\nCe qui reste inconnu :\n\nDécision du groupe :",
            "2 — RETOUR\nPilote / navigation\n\nProcédure réellement choisie :\n\nÉtat du retour constaté :\n\nSûreté inconnue ? Pas de descente ni réparation.",
            "3 — DIAGNOSTIC\nMachines\n\nÉlément observé :\n\nÉtat relevé avant :\n\nPièce suspectée / à vérifier :\n\nConfiguration inconnue :",
            "4 — STOCK\nOpérations\n\nPièce effectivement retirée :\n\nQuantité constatée avant :\n\nQuantité constatée après :\n\nRetour au stock / inconnu :",
            "5 — INTERVENTION\nMachines / opérations\n\nCe qui a réellement été fait :\n\nRéférences de réglage vérifiées ou inconnues :\n\nCe qui reste à faire :",
            "6 — RELECTURE\nÉquipage\n\nContrôle réellement effectué :\n\nRésultat observé / inconnu :\n\nDécision du groupe :\n\nRésumé volontaire pour un absent :"
        );
        if(pages.size()>8||pages.stream().anyMatch(page->page.isBlank()||page.length()>220||page.lines().count()>10))
            throw new IllegalStateException("maintenance notebook template");
        List<Filterable<String>> content=pages.stream().map(Filterable::passThrough).toList();
        var result=new ItemStack(Items.WRITABLE_BOOK);
        result.set(DataComponents.WRITABLE_BOOK_CONTENT,new WritableBookContent(content));
        result.set(DataComponents.CUSTOM_NAME,Component.literal("Carnet d'intervention facultatif"));
        return result;
    }

    /** Six material candidates, new in-memory copies each call. If reviewed
     * later, a separate owner may offer this set in a clean dedicated stock;
     * this factory does not inspect, fill, grant or reserve anything. */
    public static List<BookSlot> proposedBriefingStock(){
        return List.of(new BookSlot(0,commonManual()),
            new BookSlot(1,roleManual(Role.DRIVER)),
            new BookSlot(2,roleManual(Role.ENGINEER)),
            new BookSlot(3,roleManual(Role.NAVIGATION)),
            new BookSlot(4,roleManual(Role.OPERATIONS)),
            new BookSlot(5,sharedLogTemplate()));
    }
}
