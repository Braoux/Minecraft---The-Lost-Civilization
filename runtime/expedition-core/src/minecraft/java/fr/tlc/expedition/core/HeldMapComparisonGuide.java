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
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.chat.Component;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.ServerGamePacketListenerImpl;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.saveddata.maps.MapId;
import net.neoforged.neoforge.common.util.FakePlayer;

/** Optional private native comparison of the two actual held vanilla map
 * item references and preparation of an ordinary personal map kit. No map-data lookup, shape/coordinate inference, copying,
 * mutations, publication, tracking, player inventory scan or auto-registration. */
public final class HeldMapComparisonGuide implements AutoCloseable {
    private static final String COMMAND="tlc-cartes", ARGUMENT="tlc_map_action";
    private static final int MAX_REQUESTERS=256;
    private static final Set<String> ACTIONS=Set.of("aide","comparer","preparer");
    private record Bound(ServerPlayer player,ServerGamePacketListenerImpl listener){
        @Override public String toString(){return "Bound[redacted]";}
    }
    private record Held(ItemStack stack,boolean filled,boolean blank,boolean compass,boolean pending,MapId reference){
        @Override public String toString(){return "Held[redacted]";}
    }
    private final ServerLevel level;
    private final MinecraftServer server;
    private CommandDispatcher<CommandSourceStack> registeredDispatcher;
    private boolean registered,closed;
    private long requestTick=-1;
    private final Set<UUID> requested=new HashSet<>();

    public HeldMapComparisonGuide(ServerLevel level){
        this.level=Objects.requireNonNull(level);server=level.getServer();
        if(!host())throw new IllegalStateException("map guide scope refused");
    }
    private boolean host(){return !closed&&server.isSameThread()&&server.isDedicatedServer()
        &&server.usesAuthentication()&&server.enforceSecureProfile()&&server.getLevel(level.dimension())==level
        &&(!registered||(registeredDispatcher!=null&&registeredDispatcher==server.getCommands().getDispatcher()));}
    private boolean live(Bound b){
        if(!host()||b==null)return false;
        var p=b.player();var c=b.listener();
        return p!=null&&c!=null&&!(p instanceof FakePlayer)&&!p.isRemoved()&&p.isAlive()
            &&p.serverLevel()==level&&p.connection==c&&c.player==p&&c.isAcceptingMessages()
            &&p.getGameProfile()!=null&&p.getUUID().equals(p.getGameProfile().getId())
            &&server.getPlayerList().getPlayer(p.getUUID())==p;
    }
    /** Explicit trusted owner hook only; no replacement of previous command. */
    public void register(CommandDispatcher<CommandSourceStack> dispatcher){
        if(!host()||registered||dispatcher==null||dispatcher!=server.getCommands().getDispatcher()
            ||dispatcher.getRoot().getChild(COMMAND)!=null)throw new IllegalStateException("map guide registration refused");
        dispatcher.register(Commands.literal(COMMAND)
            .then(Commands.argument(ARGUMENT,MessageArgument.message()).executes(this::execute)));
        registeredDispatcher=dispatcher;registered=true;
    }
    private boolean quota(UUID actor){
        long tick=level.getGameTime();
        if(tick<0||tick<requestTick)return false;
        if(tick!=requestTick){requested.clear();requestTick=tick;}
        return requested.size()<MAX_REQUESTERS&&requested.add(actor);
    }
    /** Only actual held vanilla item types and filled-map reference component.
     * Never consult dimensions, anchors, compass targets, decoration names,
     * pixels, NBT files or map storage. */
    private static Held capture(ItemStack stack){
        boolean present=stack!=null&&!stack.isEmpty();
        boolean filled=present&&stack.is(Items.FILLED_MAP);
        if(!filled)return new Held(stack,false,present&&stack.is(Items.MAP),
            present&&stack.is(Items.COMPASS),false,null);
        var id=stack.get(DataComponents.MAP_ID);
        boolean pending=stack.has(DataComponents.MAP_POST_PROCESSING);
        if(id!=null&&id.id()<0)id=null;
        return new Held(stack,true,false,false,pending,id);
    }
    private static boolean same(Held original,ItemStack current){
        var now=capture(current);
        return now.stack()==original.stack()&&now.filled()==original.filled()&&now.blank()==original.blank()
            &&now.compass()==original.compass()&&now.pending()==original.pending()
            &&Objects.equals(now.reference(),original.reference());
    }
    private static String reference(Held held){
        if(!held.filled())return "aucune carte remplie Vanilla tenue";
        if(held.pending())return "traitement cartographique prévu ; référence non comparée";
        if(held.reference()==null)return "référence de carte indisponible";
        return "carte remplie Vanilla avec référence";
    }
    private static String compare(Held main,Held off){
        String relation;
        if(!main.filled()||!off.filled())relation="Tenez une carte remplie dans chaque main pour comparer.";
        else if(main.stack()==off.stack())relation="Comparaison refusée : les deux mains renvoient le même objet, pas deux objets distincts.";
        else if(main.pending()||off.pending())relation="Comparaison refusée : une carte indique un traitement en attente.";
        else if(main.reference()==null||off.reference()==null)relation="Comparaison indéterminée : référence manquante ou invalide.";
        else if(main.reference().equals(off.reference()))relation="Les deux objets portent la même référence de carte. Ce n'est pas la preuve que les données ou leur affichage sont disponibles.";
        else relation="Les objets portent des références distinctes. Ils peuvent pourtant représenter la même zone, des zones différentes ou des échelles différentes.";
        return "Comparaison personnelle des deux objets tenus (instantané)\n"
            +"Main principale : "+reference(main)+".\nMain secondaire : "+reference(off)+".\n"+relation+"\n"
            +"Zone, échelle, état verrouillé et contenu non vérifiés par ce contrôle. Consultez l'infobulle avancée Vanilla si les données sont déjà visibles ; comparez vous-même les contours et les repères observés. Ne déduisez pas une zone inconnue d'un blanc.\n"
            +"La possession d'une carte ne vaut pas accord pour la partager. Vous pouvez choisir de la montrer à votre équipage, sans transfert automatique.";
    }
    /** Personal inventory-free preparation: a filled and an empty map are
     * different items for distinct vanilla actions. No recipe, map data,
     * count, compass target, origin or permission to copy is inferred. */
    private static String supply(Held held){
        if(held.blank())return "carte vierge Vanilla";
        if(held.compass())return "boussole Vanilla ; cible non vérifiée";
        if(held.filled())return reference(held);
        return "aucun de ces instruments tenu";
    }
    private static boolean referenceReady(Held held){
        return held.filled()&&!held.pending()&&held.reference()!=null;
    }
    private static String prepare(Held main,Held off){
        String suggestion;
        boolean alias=main.stack()==off.stack()&&(main.filled()||main.blank()||main.compass());
        if(alias)suggestion="Préparation indéterminée : les deux mains renvoient le même objet.";
        else if((referenceReady(main)&&off.blank())||(referenceReady(off)&&main.blank()))
            suggestion="Vous tenez une carte remplie avec référence et une carte vierge. Si vous souhaitez obtenir une copie, vérifiez vous-même l'aperçu d'une table de cartographie autorisée avant toute consommation. Aucun résultat de copie n'est attesté.";
        else if((main.filled()&&!referenceReady(main))||(off.filled()&&!referenceReady(off)))
            suggestion="Une carte présente un traitement potentiel ou une référence indisponible : ne présumez pas qu'une copie est possible.";
        else if(main.blank()||off.blank())
            suggestion="Pour relever une nouvelle zone, une carte vierge peut être utilisée volontairement à l'endroit choisi. Préparer une copie d'une carte existante est une autre action.";
        else if(main.filled()&&off.filled())
            suggestion="Deux cartes remplies sont tenues : /"+COMMAND+" comparer permet de rapprocher leurs références.";
        else if(main.filled()||off.filled())
            suggestion="Une carte remplie est tenue ; emportez une seconde carte ou une carte vierge seulement si votre objectif l'exige.";
        else suggestion="Aucune carte tenue : vous pouvez utiliser des repères visibles, prendre votre propre carte ou reporter.";
        return "Préparation personnelle de cartographie (objets tenus, instantané)\n"
            +"Main principale : "+supply(main)+".\nMain secondaire : "+supply(off)+".\n"
            +suggestion+"\n"
            +"Choisissez un repère de départ et de retour que vous reconnaissez. Une boussole n'atteste pas un cap vers votre base. Aucun lieu, échelle, contenu, recette réelle, portée ni inventaire complet n'est vérifié. "
            +"Ne consommez rien si l'aperçu ne vous convient pas. Aucune carte n'est créée, modifiée, copiée ni partagée par ce guide.";
    }

    private int execute(CommandContext<CommandSourceStack> context){
        Bound b=null;boolean authorized=false;
        try{
            if(!host()||!registered||context==null)return 0;
            var source=context.getSource();
            if(source.getServer()!=server||source.getLevel()!=level)return 0;
            var actor=source.getPlayer();if(actor==null)return 0;
            b=new Bound(actor,actor.connection);if(!live(b))return 0;
            var signed=source.getSigningContext().getArgument(ARGUMENT);
            if(signed==null||!signed.hasSignatureFrom(actor.getUUID()))return 0;
            var action=signed.signedContent();if(action==null||!ACTIONS.contains(action)||!quota(actor.getUUID()))return 0;
            authorized=true;
            if(action.equals("aide")){
                if(!live(b))return 0;
                actor.sendSystemMessage(Component.literal("Cartographie facultative. Tenez deux cartes remplies Vanilla, puis /"
                    +COMMAND+" comparer, ou /"+COMMAND+" preparer pour les instruments réellement tenus. Aucun partage ni changement de carte. Vous pouvez aussi repartir sans rien lire."));
                return 1;
            }
            Held main=capture(actor.getMainHandItem()),off=capture(actor.getOffhandItem());
            String result=action.equals("preparer")?prepare(main,off):compare(main,off);
            // Exact hand objects and map components still held; exact bound
            // actor/listener still active before individualized response.
            if(!live(b)||!same(main,actor.getMainHandItem())||!same(off,actor.getOffhandItem())||!live(b))return 0;
            actor.sendSystemMessage(Component.literal(result));return 1;
        }catch(RuntimeException|LinkageError refused){
            // A broken guard cannot authorize even the generic response.
            try{
                if(authorized&&live(b))b.player().sendSystemMessage(Component.literal("Comparaison indisponible. Aucune information de carte confirmée."));
            }catch(RuntimeException|LinkageError ignored){/* no output */}
            return 0;
        }
    }
    @Override public void close(){
        if(!server.isSameThread())throw new IllegalStateException("map guide owner thread required");
        closed=true;requested.clear();
    }
}
