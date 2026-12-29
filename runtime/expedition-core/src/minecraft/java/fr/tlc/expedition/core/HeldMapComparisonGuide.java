package fr.tlc.expedition.core;

import java.util.HashSet;
import java.util.Map;
import java.util.Optional;
import java.util.OptionalInt;
import java.util.Objects;
import java.util.Set;
import java.util.UUID;
import com.google.common.collect.ImmutableMap;
import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.context.CommandContext;
import net.minecraft.commands.Commands;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.arguments.MessageArgument;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.network.chat.Component;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.ServerGamePacketListenerImpl;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.MapItem;
import net.minecraft.world.item.CompassItem;
import net.minecraft.world.item.BannerItem;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.component.MapDecorations;
import net.minecraft.world.item.component.MapPostProcessing;
import net.minecraft.world.item.component.LodestoneTracker;
import net.minecraft.world.level.saveddata.maps.MapId;
import net.neoforged.neoforge.common.util.FakePlayer;

/** Optional private native comparison of the two actual held vanilla map
 * item references and preparation of an ordinary personal map kit. Separate
 * chosen-hand examination reads only declared item-component metadata.
 * No map-data lookup, target dereference, shape/coordinate inference, copying,
 * mutations, publication, tracking, player inventory scan or auto-registration. */
public final class HeldMapComparisonGuide implements AutoCloseable {
    private static final String COMMAND="tlc-cartes", ARGUMENT="tlc_map_action";
    private static final int MAX_REQUESTERS=256;
    private static final Set<String> ACTIONS=Set.of("aide","comparer","preparer","examiner main","examiner secondaire","annoter");
    private static final int MAX_DECLARED_DECORS=64;
    private record Bound(ServerPlayer player,ServerGamePacketListenerImpl listener){
        @Override public String toString(){return "Bound[redacted]";}
    }
    private record Held(ItemStack stack,boolean filled,boolean blank,boolean compass,boolean pending,MapId reference){
        @Override public String toString(){return "Held[redacted]";}
    }
    private final ServerLevel level;
    private final MinecraftServer server;
    private final Thread lane;
    private CommandDispatcher<CommandSourceStack> registeredDispatcher;
    private boolean registered,closed;
    private long requestTick=-1;
    private final Set<UUID> requested=new HashSet<>();

    public HeldMapComparisonGuide(ServerLevel level){
        this.level=Objects.requireNonNull(level);server=level.getServer();lane=Thread.currentThread();
        if(!host())throw new IllegalStateException("map guide scope refused");
    }
    private void retire(){
        if(Thread.currentThread()!=lane)return;
        closed=true;registered=false;registeredDispatcher=null;requested.clear();
    }
    private boolean host(){
        if(Thread.currentThread()!=lane||closed)return false;
        try{
            if(!server.isSameThread()||!server.isDedicatedServer()||!server.usesAuthentication()
                ||!server.enforceSecureProfile()||level.getServer()!=server||server.getLevel(level.dimension())!=level
                ||(registered&&(registeredDispatcher==null||registeredDispatcher!=server.getCommands().getDispatcher()))){
                retire();return false;
            }
            return true;
        }catch(RuntimeException|LinkageError refused){retire();return false;}
    }
    private boolean live(Bound b){
        if(!host()||b==null)return false;
        try{
            var p=b.player();var c=b.listener();
            return p!=null&&c!=null&&!(p instanceof FakePlayer)&&!p.isRemoved()&&p.isAlive()&&!p.isSpectator()
                &&p.serverLevel()==level&&p.connection==c&&c.player==p&&c.isAcceptingMessages()
                &&p.getGameProfile()!=null&&p.getUUID().equals(p.getGameProfile().getId())
                &&server.getPlayerList().getPlayer(p.getUUID())==p&&host();
        }catch(RuntimeException|LinkageError refused){retire();return false;}
    }
    /** Explicit trusted owner hook only; no replacement of previous command. */
    public void register(CommandDispatcher<CommandSourceStack> dispatcher){
        if(Thread.currentThread()!=lane)throw new IllegalStateException("map guide registration refused");
        try{
            if(!host()||registered||dispatcher==null||dispatcher!=server.getCommands().getDispatcher()
                ||dispatcher.getRoot().getChild(COMMAND)!=null)throw new IllegalStateException("map guide registration refused");
            dispatcher.register(Commands.literal(COMMAND)
                .then(Commands.argument(ARGUMENT,MessageArgument.message()).executes(this::execute)));
            registeredDispatcher=dispatcher;registered=true;
            if(!host())throw new IllegalStateException("map guide registration refused");
        }catch(RuntimeException|LinkageError failure){retire();throw new IllegalStateException("map guide registration refused");}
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

    /** One actual chosen-hand instrument only. No raw component graph,
     * reference ID, map décor entries, compass target or aliases ever leave
     * this synchronous request; do not call record equals on these types. */
    private enum InstrumentKind { MAP, COMPASS }
    private static final class Examined {
        final ItemStack stack;
        final InstrumentKind kind;
        final MapId mapRef;
        final MapPostProcessing post;
        final MapDecorations decors;
        final Map<?,?> decorBacking;
        final OptionalInt decorCount;
        final LodestoneTracker tracker;
        final Optional<?> declaredTarget;
        final boolean hasTarget,tracked;
        Examined(ItemStack stack,InstrumentKind kind,MapId mapRef,MapPostProcessing post,
                MapDecorations decors,Map<?,?> decorBacking,OptionalInt decorCount,
                LodestoneTracker tracker,Optional<?> declaredTarget,boolean hasTarget,boolean tracked){
            this.stack=stack;this.kind=kind;this.mapRef=mapRef;this.post=post;this.decors=decors;
            this.decorBacking=decorBacking;this.decorCount=decorCount;this.tracker=tracker;
            this.declaredTarget=declaredTarget;this.hasTarget=hasTarget;this.tracked=tracked;
        }
        // Identity-only Object.equals/hashCode: no generated traversal of
        // map decorations or compass target even on accidental comparison.
        @Override public String toString(){return "ExaminedInstrument[redacted]";}
    }
    private static boolean exactItem(Item item,String path,Class<?> type){
        var id=ResourceLocation.fromNamespaceAndPath("minecraft",path);
        return item.getClass()==type&&id.equals(BuiltInRegistries.ITEM.getKey(item))&&BuiltInRegistries.ITEM.getOptional(id).orElse(null)==item;
    }
    /** Native MapDecorations record can alias a caller-supplied Map. Only
     * exact reviewed immutable backing types may supply a size, without
     * enumerating/copying entries or invoking arbitrary Map code. Unknown
     * or over-bound backing => no numeric value. */
    private static OptionalInt declaredDecorCount(Map<?,?> backing){
        if(backing==null)return OptionalInt.empty();
        Class<?> type=backing.getClass();String name=type.getName();
        boolean jdk=type.getClassLoader()==null&&(name.equals("java.util.ImmutableCollections$MapN")||name.equals("java.util.ImmutableCollections$Map1"));
        boolean guava=backing instanceof ImmutableMap<?,?>&&type.getClassLoader()==ImmutableMap.class.getClassLoader()
            &&(name.equals("com.google.common.collect.RegularImmutableMap")||name.equals("com.google.common.collect.SingletonImmutableBiMap"));
        if(!jdk&&!guava)return OptionalInt.empty();
        int size=backing.size();return size>=0&&size<=MAX_DECLARED_DECORS?OptionalInt.of(size):OptionalInt.empty();
    }
    private static Examined examineStack(ItemStack stack){
        if(stack==null||stack.getClass()!=ItemStack.class||stack.isEmpty())return null;
        var item=stack.getItem();
        if(item==Items.FILLED_MAP&&exactItem(item,"filled_map",MapItem.class)){
            // No MapId.key, MapItem.getSavedData, dimension store, pixels,
            // actual scale/lock, dynamic decorations or map packet.
            var id=stack.get(DataComponents.MAP_ID);if(id==null||id.id()<0)return null;
            var post=stack.get(DataComponents.MAP_POST_PROCESSING);
            if(stack.has(DataComponents.MAP_POST_PROCESSING)!=(post!=null)
                ||(post!=null&&post!=MapPostProcessing.LOCK&&post!=MapPostProcessing.SCALE))return null;
            var decor=stack.get(DataComponents.MAP_DECORATIONS);
            if(stack.has(DataComponents.MAP_DECORATIONS)!=(decor!=null))return null;
            var backing=decor==null?null:decor.decorations();
            return new Examined(stack,InstrumentKind.MAP,id,post,decor,backing,declaredDecorCount(backing),null,null,false,false);
        }
        if(item==Items.COMPASS&&exactItem(item,"compass",CompassItem.class)){
            var tracker=stack.get(DataComponents.LODESTONE_TRACKER);
            if(stack.has(DataComponents.LODESTONE_TRACKER)!=(tracker!=null))return null;
            // Read only Optional presence, never get()/equals()/toString()
            // of the GlobalPos or its dimension/position, and never tick().
            Optional<?> target=tracker==null?null:tracker.target();
            if(tracker!=null&&target==null)return null;
            return new Examined(stack,InstrumentKind.COMPASS,null,null,null,null,OptionalInt.empty(),tracker,target,
                target!=null&&target.isPresent(),tracker!=null&&tracker.tracked());
        }
        return null;
    }
    private static boolean sameExamined(Examined a,Examined b){
        return a!=null&&b!=null&&a.stack==b.stack&&a.kind==b.kind&&a.mapRef==b.mapRef
            &&a.post==b.post&&a.decors==b.decors&&a.decorBacking==b.decorBacking
            &&a.decorCount.equals(b.decorCount)&&a.tracker==b.tracker&&a.declaredTarget==b.declaredTarget
            &&a.hasTarget==b.hasTarget&&a.tracked==b.tracked;
    }
    private static ItemStack selectedHand(ServerPlayer actor,boolean main){return main?actor.getMainHandItem():actor.getOffhandItem();}
    private String examine(Bound actor,boolean main,long acceptedTick){
        String hand=main?"main principale":"main secondaire";
        String unknown="Instrument non confirmé dans la "+hand+". Tenez une carte remplie Vanilla à référence présente ou une boussole Vanilla ; aucune métadonnée confirmée.";
        if(!live(actor)||acceptedTick<0||level.getGameTime()!=acceptedTick)return unknown;
        var first=examineStack(selectedHand(actor.player(),main));
        if(first==null||!live(actor)||level.getGameTime()!=acceptedTick)return unknown;
        var second=examineStack(selectedHand(actor.player(),main));
        if(!sameExamined(first,second)||!live(actor)||level.getGameTime()!=acceptedTick)return unknown;
        String text;
        if(second.kind==InstrumentKind.MAP){
            String pending=second.post==null?"aucun traitement déclaré dans le composant":
                second.post==MapPostProcessing.LOCK?"verrouillage demandé par le composant, non confirmé effectué":"traitement d'échelle déclaré par le composant, non confirmé effectué";
            String decors=second.decorCount.isPresent()?"Entrées de décors déclarées dans l'objet : "+second.decorCount.orElseThrow()+" (pas les icônes affichées).":
                "Nombre d'entrées de décors de l'objet indéterminé.";
            text="Carte remplie tenue — "+hand+".\nTraitement item : "+pending+".\n"+decors
                +"\nL'échelle, le verrouillage effectif, la zone, les données/repères affichés et la réussite d'une copie ne sont pas vérifiés. "
                +"Si vous envisagez une copie ou un verrouillage, contrôlez manuellement l'aperçu Vanilla autorisé avant de consommer du matériel.";
        }else{
            text="Boussole tenue — "+hand+".\n"+
                (second.tracker==null?"Composant de liaison magnétite absent ; aucune cible confirmée.":
                    "Cible magnétite déclarée dans le composant : "+(second.hasTarget?"oui":"non")+" ; vérification de la cible demandée par le composant (tracked) : "+(second.tracked?"oui":"non")+".")
                +"\nLa cible, sa dimension, sa présence effective, le cap et la validité de l'instrument ne sont pas vérifiés. "
                +"Choisissez un point de retour que vous reconnaissez indépendamment ; ni cap domicile ni trajet garantis.";
        }
        // Reconfirm the exact selected object/components after rendering,
        // without ever observing the other hand or any external data.
        if(!live(actor)||level.getGameTime()!=acceptedTick||!sameExamined(second,examineStack(selectedHand(actor.player(),main)))
            ||!live(actor)||level.getGameTime()!=acceptedTick)return unknown;
        return text+"\nAucun objet, emplacement ou donnée cartographique modifié ou partagé.";
    }

    /** A prospective manual map annotation, using only two explicitly held
     * exact Vanilla types. The banner base colour suggests a convention, never
     * its custom name, pattern, origin, placement or actual map decorations. */
    private enum MarkerBase {
        BLUE("bleue","Retour envisagé"),
        YELLOW("jaune","À revoir"),
        ORANGE("orange","Détour proposé");
        final String colour,legend;
        MarkerBase(String colour,String legend){this.colour=colour;this.legend=legend;}
    }
    private record AnnotationKit(ItemStack map,ItemStack banner,MapId reference,MarkerBase base,boolean mapInMain){
        @Override public String toString(){return "AnnotationKit[redacted]";}
    }
    private static MarkerBase markerBase(Item item){
        if(item==Items.BLUE_BANNER&&exactItem(item,"blue_banner",BannerItem.class))return MarkerBase.BLUE;
        if(item==Items.YELLOW_BANNER&&exactItem(item,"yellow_banner",BannerItem.class))return MarkerBase.YELLOW;
        if(item==Items.ORANGE_BANNER&&exactItem(item,"orange_banner",BannerItem.class))return MarkerBase.ORANGE;
        return null;
    }
    private static AnnotationKit annotationKit(ItemStack main,ItemStack off){
        if(main==null||off==null||main==off||main.getClass()!=ItemStack.class||off.getClass()!=ItemStack.class
            ||main.isEmpty()||off.isEmpty())return null;
        final boolean mapInMain=main.getItem()==Items.FILLED_MAP;
        var map=mapInMain?main:off;
        var banner=mapInMain?off:main;
        if(map.getItem()!=Items.FILLED_MAP||!exactItem(map.getItem(),"filled_map",MapItem.class))return null;
        var base=markerBase(banner.getItem());
        if(base==null||map.has(DataComponents.MAP_POST_PROCESSING))return null;
        var id=map.get(DataComponents.MAP_ID);
        if(id==null||id.id()<0)return null;
        // Never get saved map data or banner data/name/pattern, nor interpret
        // the MapId as a key/field outside the actual held item.
        return new AnnotationKit(map,banner,id,base,mapInMain);
    }
    private static boolean sameAnnotationKit(AnnotationKit a,AnnotationKit b){
        return a!=null&&b!=null&&a.map()==b.map()&&a.banner()==b.banner()
            &&a.reference()==b.reference()&&a.base()==b.base()&&a.mapInMain()==b.mapInMain();
    }
    private AnnotationKit annotationKit(Bound actor,long acceptedTick){
        if(!live(actor)||acceptedTick<0||level.getGameTime()!=acceptedTick)return null;
        return annotationKit(actor.player().getMainHandItem(),actor.player().getOffhandItem());
    }
    private String annotationAdvice(Bound actor,long acceptedTick){
        String unknown="Préparation d'annotation non confirmée. Tenez une carte remplie Vanilla à référence présente, sans traitement déclaré, et une bannière Vanilla bleue, jaune ou orange dans deux mains distinctes. Les autres couleurs restent libres ; aucun geste n'est imposé.";
        var first=annotationKit(actor,acceptedTick);
        var second=first==null?null:annotationKit(actor,acceptedTick);
        if(!sameAnnotationKit(first,second))return unknown;
        String text="Préparation personnelle d'un repère cartographique (objets tenus, instantané).\n"
            +"Carte remplie avec référence tenue ; bannière de base "+second.base().colour+" tenue. Convention facultative proposée pour cette couleur : « "+second.base().legend+" ». "
            +"Ni le nom ni le motif de la bannière, ni la recette, ni le contenu de la carte ne sont vérifiés.\n"
            +"Si vous voulez réellement annoter, choisissez un lieu déjà reconnu où vous êtes autorisé à poser la bannière. Avant le geste manuel Vanilla avec votre carte, vérifiez l'accord des personnes concernées : des copies peuvent partager les mêmes données. "
            +"Si le partage ou le droit est indéterminé, abstenez-vous ; vous pouvez garder vos notes ou choisir un autre repère. "
            +"Vérifiez vous-même ce qui apparaît, sans déduire une destination, un retour sûr ni une découverte d'un marqueur. Retirer un repère ne révoque pas ce que quelqu'un a déjà vu.\n"
            +"Aucune lecture des données de carte, vérification de pose, modification ni partage effectués par le guide.";
        if(!sameAnnotationKit(second,annotationKit(actor,acceptedTick))||!live(actor)||level.getGameTime()!=acceptedTick)return unknown;
        return text;
    }

    private int execute(CommandContext<CommandSourceStack> context){
        try{
            if(!host()||!registered||context==null)return 0;
            var source=context.getSource();
            if(source.getServer()!=server||source.getLevel()!=level)return 0;
            var actor=source.getPlayer();if(actor==null||source.getEntity()!=actor)return 0;
            var b=new Bound(actor,actor.connection);if(!live(b))return 0;
            var signed=source.getSigningContext().getArgument(ARGUMENT);
            if(signed==null||!signed.hasSignatureFrom(actor.getUUID()))return 0;
            var action=signed.signedContent();if(action==null||!ACTIONS.contains(action)||!quota(actor.getUUID()))return 0;
            final long acceptedTick=requestTick;
            if(acceptedTick<0||level.getGameTime()!=acceptedTick)return 0;
            String result;
            if(action.equals("aide")){
                result="Cartographie facultative. Tenez deux cartes remplies Vanilla, puis /"
                    +COMMAND+" comparer, ou /"+COMMAND+" preparer pour les instruments réellement tenus.\n/"
                    +COMMAND+" examiner main | examiner secondaire : métadonnées déclarées d'une carte ou boussole tenue dans la seule main choisie."
                    +"\n/"+COMMAND+" annoter : préparation d'un repère si une carte remplie et une bannière de couleur conventionnelle sont tenues."
                    +" Aucun partage ni changement de carte. Vous pouvez aussi repartir sans rien lire.";
            }else if(action.equals("annoter")){
                result=annotationAdvice(b,acceptedTick);
            }else if(action.equals("examiner main")||action.equals("examiner secondaire")){
                result=examine(b,action.equals("examiner main"),acceptedTick);
            }else{
                Held main=capture(actor.getMainHandItem()),off=capture(actor.getOffhandItem());
                result=action.equals("preparer")?prepare(main,off):compare(main,off);
                // Existing two-hand actions retain their exact held checks.
                if(!live(b)||!same(main,actor.getMainHandItem())||!same(off,actor.getOffhandItem())||!live(b))return 0;
            }
            if(!live(b)||level.getGameTime()!=acceptedTick)return 0;
            actor.sendSystemMessage(Component.literal(result));return 1;
        }catch(RuntimeException|LinkageError refused){retire();return 0;}
    }
    @Override public void close(){
        if(Thread.currentThread()!=lane)throw new IllegalStateException("map guide owner thread required");
        retire();
    }
}
