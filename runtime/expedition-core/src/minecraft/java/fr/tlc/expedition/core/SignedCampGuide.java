package fr.tlc.expedition.core;

import java.util.Arrays;
import java.util.Collections;
import java.util.HashSet;
import java.util.IdentityHashMap;
import java.util.List;
import java.util.Objects;
import java.util.Set;
import java.util.UUID;
import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.context.CommandContext;
import net.minecraft.commands.Commands;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.arguments.MessageArgument;
import net.minecraft.network.chat.Component;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.ServerGamePacketListenerImpl;
import net.neoforged.neoforge.common.util.FakePlayer;
import fr.tlc.expedition.core.CampPreparationGuide.Kit;
import fr.tlc.expedition.core.CampPreparationGuide.Plan;
import fr.tlc.expedition.core.CampPreparationGuide.Snapshot;

/** Optional signed route into the existing camp inventory service (#519).
 * Exact optional contemporary reference material preparation uses the same
 * signed owner and direct own inventory bounds, without world or site data.
 * No auto-registration, actor selection, equipment mutation, world actions,
 * player scan, persistence, tracking, rewards or progression. */
public final class SignedCampGuide implements AutoCloseable {
    private static final String COMMAND="tlc-camp", ARGUMENT="tlc_camp_action";
    private static final Set<String> ACTIONS=Set.of("aide","preparer court","preparer bivouac",
        "preparer expose","halte","repartir","foyer","repere a","repere b");
    private static final int CAP=256;
    /** Fixed contemporary reference supply counts only; no shape, location,
     * geometry, function, ownership, construction or progression claim. */
    private record ReferenceMaterial(String id,Item item,String label,int units){}
    private static List<ReferenceMaterial> reference(boolean a){
        return a?List.of(
            new ReferenceMaterial("minecraft:polished_andesite",Items.POLISHED_ANDESITE,"Andésite polie",4),
            new ReferenceMaterial("minecraft:stripped_spruce_log",Items.STRIPPED_SPRUCE_LOG,"Bûche de sapin écorcée",4),
            new ReferenceMaterial("minecraft:smooth_stone_slab",Items.SMOOTH_STONE_SLAB,"Dalle de roche lisse",2),
            new ReferenceMaterial("minecraft:spruce_planks",Items.SPRUCE_PLANKS,"Planches de sapin",2)
        ):List.of(
            new ReferenceMaterial("minecraft:polished_andesite",Items.POLISHED_ANDESITE,"Andésite polie",6),
            new ReferenceMaterial("minecraft:stripped_spruce_log",Items.STRIPPED_SPRUCE_LOG,"Bûche de sapin écorcée",3),
            new ReferenceMaterial("minecraft:smooth_stone_slab",Items.SMOOTH_STONE_SLAB,"Dalle de roche lisse",3)
        );
    }
    private static boolean exactReference(List<ReferenceMaterial> materials){
        if(materials.size()<3||materials.size()>4)return false;
        int total=0;var seen=new HashSet<ResourceLocation>();
        for(var row:materials){
            var id=ResourceLocation.tryParse(row.id());
            if(id==null||!seen.add(id)||row.units()<1||row.units()>12
                ||!(row.item() instanceof BlockItem block)
                ||BuiltInRegistries.ITEM.getOptional(id).orElse(null)!=row.item()
                ||!id.equals(BuiltInRegistries.ITEM.getKey(row.item()))
                ||BuiltInRegistries.BLOCK.getOptional(id).orElse(null)!=block.getBlock()
                ||!id.equals(BuiltInRegistries.BLOCK.getKey(block.getBlock()))
                ||block.getBlock().asItem()!=row.item())return false;
            total+=row.units();
        }
        return total==12;
    }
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
                    +"/tlc-camp repere a | repere b : préparation matérielle facultative d'un repère contemporain, sans indication de lieu.\n"
                    +"Aucun prérequis, récompense ni contrôle de progression.";
                case "halte" -> "Halte libre : choisissez un endroit accessible et sûr, installez votre abri ou votre feu si vous le souhaitez. Gardez une possibilité de retour. Laissez le camp avec accord ou démontez-le vous-mêmes.";
                case "repartir" -> "Reprise libre : revérifiez ce que vous emportez, récupérez ce que vous voulez garder et choisissez de continuer ou de rentrer. Ni téléportation ni obligation de dormir.";
                case "foyer" -> "Foyer : utilisez vos ateliers, cuisine, coffres et salle des cartes à votre convenance. Préparez un repas, rangez du matériel ou invitez vos amis. Ne modifiez pas sans accord les animaux et biens des autres. Rien n'est exigé chaque jour.";
                case "preparer court" -> preview(bound,Plan.SHORT);
                case "preparer bivouac" -> preview(bound,Plan.BIVOUAC);
                case "preparer expose" -> preview(bound,Plan.EXPOSED);
                case "repere a" -> referencePreview(bound,true);
                case "repere b" -> referencePreview(bound,false);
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
    /** Own 36 main slots and single offhand only, exactly as the existing
     * camp service. No worn items, menu, chest, nested item contents, other
     * actor or environment. Count only the selected exact 3/4 item identities;
     * reject malformed/aliased relevant stacks instead of treating them as stock. */
    private static int[] referenceCounts(Inventory inv,List<ReferenceMaterial> materials){
        if(inv==null||inv.items.size()!=Inventory.INVENTORY_SIZE
            ||inv.items.size()!=36||inv.offhand.size()!=1)return null;
        int[] counts=new int[materials.size()];
        Set<ItemStack> seen=Collections.newSetFromMap(new IdentityHashMap<>());
        for(int i=0;i<37;i++){
            ItemStack stack=i<36?inv.items.get(i):inv.offhand.getFirst();
            if(stack==null)return null;
            if(stack.isEmpty())continue;
            for(int j=0;j<materials.size();j++){
                if(stack.getItem()!=materials.get(j).item())continue;
                int n=stack.getCount();
                if(!seen.add(stack)||n<=0||n>99||n>stack.getMaxStackSize())return null;
                counts[j]=Math.addExact(counts[j],n);
                break;
            }
        }
        return counts;
    }
    private String referencePreview(Bound actor,boolean a){
        final String unavailable="Préparation matérielle indisponible. Aucun stock confirmé.";
        if(!live(actor))return unavailable;
        var materials=reference(a);
        if(!exactReference(materials))return unavailable;
        Inventory inv=actor.player().getInventory();
        if(inv==null||inv.player!=actor.player())return unavailable;
        var first=referenceCounts(inv,materials);
        if(first==null||!live(actor)||actor.player().getInventory()!=inv||inv.player!=actor.player())
            return unavailable;
        var second=referenceCounts(inv,materials);
        if(second==null||!Arrays.equals(first,second)||!exactReference(materials)||!live(actor)
            ||actor.player().getInventory()!=inv||inv.player!=actor.player())return unavailable;
        StringBuilder text=new StringBuilder("REPÈRE CONTEMPORAIN FACULTATIF — référence ")
            .append(a?"A":"B").append(" (12 unités indicatives de matériau)");
        for(int i=0;i<materials.size();i++){
            var row=materials.get(i);
            text.append("\n").append(row.label()).append(" : référence ").append(row.units())
                .append(" | objets portés ").append(second[i])
                .append(" | écart à la référence ").append(Math.max(0,row.units()-second[i]));
        }
        text.append("\nComparaison personnelle des types d'objets dans les 36 emplacements principaux et la main secondaire. ")
            .append("Ni réserve commune, ni coût réel de construction, ni disponibilité d'un emplacement, recette ou état de pose vérifiés. ")
            .append("Ce repère ne donne aucune direction et ne prouve ni trajet, ni sécurité, ni découverte. ")
            .append("Vous pouvez ne rien construire. Choisissez vous-même une construction et un lieu autorisés, sans modifier les biens d'autrui. ")
            .append("Aucun objet déplacé, aucune pose ni progression.");
        return text.toString();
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
