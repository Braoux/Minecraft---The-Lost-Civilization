package fr.tlc.expedition.core;

import java.util.HashSet;
import java.util.Objects;
import java.util.Set;
import java.util.UUID;
import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.context.CommandContext;
import net.minecraft.commands.Commands;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.arguments.MessageArgument;
import net.minecraft.network.chat.Component;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.ServerGamePacketListenerImpl;
import net.neoforged.neoforge.common.util.FakePlayer;
import fr.tlc.expedition.core.CampPreparationGuide.Kit;
import fr.tlc.expedition.core.CampPreparationGuide.Plan;
import fr.tlc.expedition.core.CampPreparationGuide.Snapshot;

/** Optional signed route into the existing camp inventory service (#519).
 * No auto-registration, actor selection, equipment mutation, world actions,
 * player scan, persistence, tracking, rewards or progression. */
public final class SignedCampGuide implements AutoCloseable {
    private static final String COMMAND="tlc-camp", ARGUMENT="tlc_camp_action";
    private static final Set<String> ACTIONS=Set.of("aide","preparer court","preparer bivouac",
        "preparer expose","halte","repartir","foyer");
    private static final int CAP=256;
    private record Bound(ServerPlayer player, ServerGamePacketListenerImpl connection) {
        @Override public String toString(){return "Bound[redacted]";}
    }
    private final ServerLevel level;
    private final MinecraftServer server;
    private CommandDispatcher<CommandSourceStack> dispatcher;
    private boolean registered,closed;
    private long requestTick=-1;
    private final Set<UUID> requested=new HashSet<>();

    public SignedCampGuide(ServerLevel level){
        this.level=Objects.requireNonNull(level);
        server=level.getServer();
        if(!host())throw new IllegalStateException("camp guide scope refused");
    }
    private boolean host(){
        return !closed&&server.isSameThread()&&server.isDedicatedServer()
            &&server.usesAuthentication()&&server.enforceSecureProfile()
            &&server.getLevel(level.dimension())==level
            &&(!registered||(dispatcher!=null&&dispatcher==server.getCommands().getDispatcher()));
    }
    private boolean live(Bound b){
        if(!host()||b==null)return false;
        var p=b.player();var c=b.connection();
        return p!=null&&c!=null&&!(p instanceof FakePlayer)&&!p.isRemoved()&&p.isAlive()
            &&!p.isSpectator()&&p.serverLevel()==level&&p.connection==c&&c.player==p
            &&c.isAcceptingMessages()&&p.getGameProfile()!=null&&p.getUUID().equals(p.getGameProfile().getId())
            &&server.getPlayerList().getPlayer(p.getUUID())==p;
    }
    /** Explicit trusted owner only. Old unsigned route and new route share the
     * exact root: any existing root refuses registration rather than merging. */
    public void register(CommandDispatcher<CommandSourceStack> selected){
        if(!host()||registered||selected==null||selected!=server.getCommands().getDispatcher()
            ||selected.getRoot().getChild(COMMAND)!=null)throw new IllegalStateException("camp registration refused");
        try{
            selected.register(Commands.literal(COMMAND)
                .then(Commands.argument(ARGUMENT,MessageArgument.message()).executes(this::execute)));
            dispatcher=selected;registered=true;
        }catch(RuntimeException|LinkageError failure){
            close();throw failure;
        }
    }
    private boolean quota(UUID actor){
        long tick=level.getGameTime();
        if(tick<0||tick<requestTick)return false;
        if(tick!=requestTick){requested.clear();requestTick=tick;}
        return requested.size()<CAP&&requested.add(actor);
    }
    private int execute(CommandContext<CommandSourceStack> context){
        Bound bound=null;boolean authorized=false;
        try{
            if(!host()||!registered||context==null)return 0;
            var src=context.getSource();
            if(src.getServer()!=server||src.getLevel()!=level)return 0;
            var actor=src.getPlayer();
            if(actor==null||src.getEntity()!=actor)return 0;
            bound=new Bound(actor,actor.connection);
            if(!live(bound))return 0;
            var message=src.getSigningContext().getArgument(ARGUMENT);
            if(message==null||!message.hasSignatureFrom(actor.getUUID()))return 0;
            String action=message.signedContent();
            if(action==null||!ACTIONS.contains(action)||!quota(actor.getUUID()))return 0;
            authorized=true;
            String body=switch(action){
                case "aide" -> "Guide facultatif de campement : choisissez librement.\n"
                    +"/tlc-camp preparer court | preparer bivouac | preparer expose\n"
                    +"/tlc-camp halte | repartir | foyer\n"
                    +"Aucun prérequis, récompense ni contrôle de progression.";
                case "halte" -> "Halte libre : choisissez un endroit accessible et sûr, installez votre abri ou votre feu si vous le souhaitez. Gardez une possibilité de retour. Laissez le camp avec accord ou démontez-le vous-mêmes.";
                case "repartir" -> "Reprise libre : revérifiez ce que vous emportez, récupérez ce que vous voulez garder et choisissez de continuer ou de rentrer. Ni téléportation ni obligation de dormir.";
                case "foyer" -> "Foyer : utilisez vos ateliers, cuisine, coffres et salle des cartes à votre convenance. Préparez un repas, rangez du matériel ou invitez vos amis. Ne modifiez pas sans accord les animaux et biens des autres. Rien n'est exigé chaque jour.";
                case "preparer court" -> preview(bound,Plan.SHORT);
                case "preparer bivouac" -> preview(bound,Plan.BIVOUAC);
                case "preparer expose" -> preview(bound,Plan.EXPOSED);
                default -> throw new IllegalStateException("unknown camp action");
            };
            if(!live(bound))return 0;
            actor.sendSystemMessage(Component.literal(body));
            return 1; // Not a readiness/quantity outcome.
        }catch(RuntimeException|LinkageError refused){
            try{
                if(authorized&&live(bound))bound.player().sendSystemMessage(Component.literal(
                    "Lecture indisponible. Vous restez libre de préparer et de repartir."));
            }catch(RuntimeException|LinkageError ignored){/* no output */}
            return 0;
        }
    }
    /** Reads only the existing pinned classification. No additional inventory,
     * item-tag, block, container, environmental or equipment API. */
    private String preview(Bound actor,Plan plan){
        var result=CampPreparationGuide.readOwn(server,actor.player(),actor.connection());
        if(result.isEmpty())return "Lecture des poches indisponible. Vous restez libre de préparer et de repartir.";
        Snapshot s=result.get();
        String intro=switch(plan){
            case SHORT -> "Sortie courte : privilégiez ce que vous pouvez rapporter et prévoyez un retour simple.";
            case BIVOUAC -> "Bivouac : prévoyez de quoi vous abriter, éclairer, manger et reprendre la route.";
            case EXPOSED -> "Terrain exposé : prévoyez un abri de repli, une lumière accessible et des vivres supplémentaires si besoin.";
        };
        String advice=switch(plan){
            case SHORT -> s.count(Kit.SIMPLE_MEAL)==0||s.count(Kit.LIGHT)==0
                ? "Si vous prolongez la sortie, vérifiez un repas simple et de quoi éclairer. Le couchage et le stockage peuvent rester au foyer."
                : "Repas simples et lumière repérés. Le couchage et le stockage peuvent rester au foyer.";
            case BIVOUAC -> s.count(Kit.SHELTER)==0
                ? "Aucun matériau d'abri usuel repéré : choisissez un refuge accessible ou préparez ce que vous souhaitez emporter."
                : s.count(Kit.COOKING)==0
                    ? "Matériaux d'abri repérés : choisissez votre halte. Si vous voulez cuisiner, emportez un équipement ou utilisez une installation accessible."
                    : "Abri et équipement de cuisine repérés : choisissez votre halte, vérifiez nourriture et combustible.";
            case EXPOSED -> s.count(Kit.SHELTER)==0||s.count(Kit.LIGHT)==0
                ? "Privilégiez un refuge accessible ou emportez de quoi vous couvrir et éclairer. Faire demi-tour reste possible."
                : "Abri et lumière repérés : choisissez un site de repli, gardez de quoi revenir et vérifiez les réserves avec votre groupe.";
        };
        return intro+"\nAbri : "+stock(s,Kit.SHELTER)+" ; couchage (facultatif) : "+stock(s,Kit.BED)
            +" ; éclairage : "+stock(s,Kit.LIGHT)+"\nRepas simples : "+stock(s,Kit.SIMPLE_MEAL)
            +" ; autres comestibles non évalués : "+stock(s,Kit.OTHER_EDIBLE)
            +"\nStockage (contenu non lu) : "+stock(s,Kit.STORAGE)+" ; cuisine : "+stock(s,Kit.COOKING)
            +"\n"+advice+"\nInventaire principal et main secondaire uniquement ; catégories possiblement recoupées."
            +" Ni réserve commune, ni garantie de protection, de combustible ou de sécurité. Aucun objet déplacé.";
    }
    private static String stock(Snapshot s,Kit kit){
        int count=s.count(kit);
        return count==0?"non repéré":count+" repéré(s)";
    }
    @Override public void close(){
        if(!server.isSameThread())throw new IllegalStateException("camp guide owner thread required");
        closed=true;requested.clear();
    }
}
