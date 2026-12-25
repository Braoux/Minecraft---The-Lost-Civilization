package fr.tlc.expedition.core;

import java.util.Arrays;
import java.util.ArrayList;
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
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.component.DataComponents;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.component.Tool;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ChunkHolder;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.chunk.LevelChunk;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.ServerGamePacketListenerImpl;
import net.neoforged.neoforge.common.util.FakePlayer;
import fr.tlc.expedition.core.CampPreparationGuide.Kit;
import fr.tlc.expedition.core.CampPreparationGuide.Plan;
import fr.tlc.expedition.core.CampPreparationGuide.Snapshot;

/** Optional signed route into the existing camp inventory service (#519).
 * Exact optional contemporary reference material preparation uses the same
 * signed owner and direct own inventory bounds. Separate voluntary weather
 * read uses only current Overworld flags and a loaded native column cache;
 * no coordinates or site data are emitted.
 * No auto-registration, actor selection, equipment mutation, world actions,
 * player scan, persistence, tracking, rewards or progression. */
public final class SignedCampGuide implements AutoCloseable {
    private static final String COMMAND="tlc-camp", ARGUMENT="tlc_camp_action";
    private static final Set<String> ACTIONS=Set.of("aide","preparer court","preparer bivouac",
        "preparer expose","halte","repartir","foyer","repere a","repere b","outil main","outil secondaire","meteo","abri leger","abri collectif");
    private static final int CAP=256;
    /** Fixed contemporary reference supply counts only; no shape, location,
     * geometry, function, ownership, construction or progression claim. */
    private record ReferenceMaterial(String id,Item item,String label,int units){}
    private record ProvisionRequest(String alias,int units){}
    /** Strict small personal list; the signed text selects only these plain
     * aliases and canonical quantities. No arbitrary registry ID or formula. */
    private static List<ProvisionRequest> provisionRequest(String action){
        final String prefix="ravitailler ";
        if(action==null||action.length()>96||!action.startsWith(prefix))return null;
        String[] fields=action.substring(prefix.length()).split(" ",-1);
        if(fields.length<2||fields.length>8||fields.length%2!=0)return null;
        var selected=new ArrayList<ProvisionRequest>();var seen=new HashSet<String>();
        for(int i=0;i<fields.length;i+=2){
            String alias=fields[i],amount=fields[i+1];
            if(!Set.of("pain","pomme","patatecuite","moruecuite","torche","charbon").contains(alias)
                    ||!seen.add(alias)||!amount.matches("[1-9][0-9]?"))return null;
            int units=Integer.parseInt(amount);if(units>64)return null;
            selected.add(new ProvisionRequest(alias,units));
        }
        return List.copyOf(selected);
    }
    private static List<ReferenceMaterial> provisionMaterials(List<ProvisionRequest> request){
        var selected=new ArrayList<ReferenceMaterial>();
        for(var row:request){
            int n=row.units();
            selected.add(switch(row.alias()){
                case "pain" -> new ReferenceMaterial("minecraft:bread",Items.BREAD,"Pain",n);
                case "pomme" -> new ReferenceMaterial("minecraft:apple",Items.APPLE,"Pomme",n);
                case "patatecuite" -> new ReferenceMaterial("minecraft:baked_potato",Items.BAKED_POTATO,"Pomme de terre cuite",n);
                case "moruecuite" -> new ReferenceMaterial("minecraft:cooked_cod",Items.COOKED_COD,"Morue cuite",n);
                case "torche" -> new ReferenceMaterial("minecraft:torch",Items.TORCH,"Torche ordinaire",n);
                case "charbon" -> new ReferenceMaterial("minecraft:coal",Items.COAL,"Charbon ordinaire",n);
                default -> throw new IllegalStateException("unknown provision alias");
            });
        }
        return List.copyOf(selected);
    }
    /** Exact selected item type only (including non-block items). Does not
     * loosen the independent exact block/item inverse of the plan references. */
    private static boolean exactProvisions(List<ReferenceMaterial> materials){
        if(materials.isEmpty()||materials.size()>4)return false;
        var seen=new HashSet<ResourceLocation>();
        for(var row:materials){
            var id=ResourceLocation.tryParse(row.id());
            if(id==null||!seen.add(id)||row.units()<1||row.units()>64
                    ||BuiltInRegistries.ITEM.getOptional(id).orElse(null)!=row.item()
                    ||!id.equals(BuiltInRegistries.ITEM.getKey(row.item())))return false;
        }
        return true;
    }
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
    /** Material units of the two published relative shelter plans; all slabs
     * are single, not doubled. No geometry, placement or recipe cost here. */
    private static List<ReferenceMaterial> shelter(boolean collective){
        return List.of(new ReferenceMaterial("minecraft:spruce_log",Items.SPRUCE_LOG,"Bûches de sapin",12),
            new ReferenceMaterial("minecraft:spruce_slab",Items.SPRUCE_SLAB,"Dalles de sapin",collective?35:20),
            new ReferenceMaterial("minecraft:white_wool",Items.WHITE_WOOL,"Laine blanche",collective?12:8));
    }
    private static boolean exactReference(List<ReferenceMaterial> materials){return exactReference(materials,12);}
    private static boolean exactReference(List<ReferenceMaterial> materials,int expectedTotal){
        if((expectedTotal!=12&&expectedTotal!=40&&expectedTotal!=59)||materials.size()<3||materials.size()>4)return false;
        int total=0;var seen=new HashSet<ResourceLocation>();
        for(var row:materials){
            var id=ResourceLocation.tryParse(row.id());
            if(id==null||!seen.add(id)||row.units()<1||row.units()>expectedTotal
                ||!(row.item() instanceof BlockItem block)
                ||BuiltInRegistries.ITEM.getOptional(id).orElse(null)!=row.item()
                ||!id.equals(BuiltInRegistries.ITEM.getKey(row.item()))
                ||BuiltInRegistries.BLOCK.getOptional(id).orElse(null)!=block.getBlock()
                ||!id.equals(BuiltInRegistries.BLOCK.getKey(block.getBlock()))
                ||block.getBlock().asItem()!=row.item())return false;
            total+=row.units();
        }
        return total==expectedTotal;
    }
    private record Bound(ServerPlayer player, ServerGamePacketListenerImpl connection) {
        @Override public String toString(){return "Bound[redacted]";}
    }
    private final ServerLevel level;
    private final MinecraftServer server;
    private final Thread lane;
    private CommandDispatcher<CommandSourceStack> dispatcher;
    private boolean registered,closed;
    private long requestTick=-1;
    private final Set<UUID> requested=new HashSet<>();

    public SignedCampGuide(ServerLevel level){
        this.level=Objects.requireNonNull(level);
        server=level.getServer();lane=Thread.currentThread();
        if(!host())throw new IllegalStateException("camp guide scope refused");
    }
    private void retire(){
        if(Thread.currentThread()!=lane)return;
        closed=true;registered=false;dispatcher=null;requested.clear();
    }
    private boolean host(){
        if(Thread.currentThread()!=lane||closed)return false;
        try{
            if(!server.isSameThread()||!server.isDedicatedServer()||!server.usesAuthentication()
                ||!server.enforceSecureProfile()||level.getServer()!=server||server.getLevel(level.dimension())!=level
                ||(registered&&(dispatcher==null||dispatcher!=server.getCommands().getDispatcher()))){
                retire();return false;
            }
            return true;
        }catch(RuntimeException|LinkageError refused){retire();return false;}
    }
    private boolean live(Bound b){
        if(!host()||b==null)return false;
        try{
            var p=b.player();var c=b.connection();
            return p!=null&&c!=null&&!(p instanceof FakePlayer)&&!p.isRemoved()&&p.isAlive()
                &&!p.isSpectator()&&p.serverLevel()==level&&p.connection==c&&c.player==p
                &&c.isAcceptingMessages()&&p.getGameProfile()!=null&&p.getUUID().equals(p.getGameProfile().getId())
                &&server.getPlayerList().getPlayer(p.getUUID())==p&&host();
        }catch(RuntimeException|LinkageError refused){retire();return false;}
    }
    /** Explicit trusted owner only. Old unsigned route and new route share the
     * exact root: any existing root refuses registration rather than merging. */
    public void register(CommandDispatcher<CommandSourceStack> selected){
        if(Thread.currentThread()!=lane)throw new IllegalStateException("camp registration refused");
        try{
            if(!host()||registered||selected==null||selected!=server.getCommands().getDispatcher()
                ||selected.getRoot().getChild(COMMAND)!=null)throw new IllegalStateException("camp registration refused");
            selected.register(Commands.literal(COMMAND)
                .then(Commands.argument(ARGUMENT,MessageArgument.message()).executes(this::execute)));
            dispatcher=selected;registered=true;
            if(!host())throw new IllegalStateException("camp registration refused");
        }catch(RuntimeException|LinkageError failure){
            retire();throw new IllegalStateException("camp registration refused");
        }
    }
    private boolean quota(UUID actor){
        long tick=level.getGameTime();
        if(tick<0||tick<requestTick)return false;
        if(tick!=requestTick){requested.clear();requestTick=tick;}
        return requested.size()<CAP&&requested.add(actor);
    }
    private int execute(CommandContext<CommandSourceStack> context){
        Bound bound=null;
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
            if(action==null)return 0;
            var provisions=provisionRequest(action);
            if((!ACTIONS.contains(action)&&provisions==null)||!quota(actor.getUUID()))return 0;
            final long acceptedTick=requestTick; // Exact tick admitted by the existing quota.
            final boolean instantRead=action.equals("outil main")||action.equals("outil secondaire")||action.equals("meteo")
                ||action.equals("abri leger")||action.equals("abri collectif")||provisions!=null;
            if(instantRead&&(acceptedTick<0||level.getGameTime()!=acceptedTick))return 0;
            String body=provisions!=null?provisionPreview(bound,provisions,acceptedTick):switch(action){
                case "aide" -> "Guide facultatif de campement : choisissez librement.\n"
                    +"/tlc-camp preparer court | preparer bivouac | preparer expose\n"
                    +"/tlc-camp halte | repartir | foyer\n"
                    +"/tlc-camp repere a | repere b : préparation matérielle facultative d'un repère contemporain, sans indication de lieu.\n"
                    +"/tlc-camp outil main | outil secondaire : lire les valeurs brutes du seul outil tenu dans cette main.\n"
                    +"/tlc-camp meteo : indicateurs actuels du niveau Overworld ; aucune prévision ni garantie locale.\n"
                    +"/tlc-camp abri leger | abri collectif : comparer vos objets aux matériaux des plans facultatifs.\n"
                    +"/tlc-camp ravitailler pain 8 torche 16 charbon 4 : exemple de liste personnelle, choisissez 1 à 4 types et 1 à 64 unités chacun.\n"
                    +"Types possibles : pain, pomme, patatecuite, moruecuite, torche, charbon. Aucun montant recommandé.\n"
                    +"Aucun prérequis, récompense ni contrôle de progression.";
                case "halte" -> "Halte libre : choisissez un endroit accessible et sûr, installez votre abri ou votre feu si vous le souhaitez. Gardez une possibilité de retour. Laissez le camp avec accord ou démontez-le vous-mêmes.";
                case "repartir" -> "Reprise libre : revérifiez ce que vous emportez, récupérez ce que vous voulez garder et choisissez de continuer ou de rentrer. Ni téléportation ni obligation de dormir.";
                case "foyer" -> "Foyer : utilisez vos ateliers, cuisine, coffres et salle des cartes à votre convenance. Préparez un repas, rangez du matériel ou invitez vos amis. Ne modifiez pas sans accord les animaux et biens des autres. Rien n'est exigé chaque jour.";
                case "preparer court" -> preview(bound,Plan.SHORT);
                case "preparer bivouac" -> preview(bound,Plan.BIVOUAC);
                case "preparer expose" -> preview(bound,Plan.EXPOSED);
                case "repere a" -> referencePreview(bound,true);
                case "repere b" -> referencePreview(bound,false);
                case "outil main" -> toolPreview(bound,true,acceptedTick);
                case "outil secondaire" -> toolPreview(bound,false,acceptedTick);
                case "meteo" -> weatherPreview(bound,acceptedTick);
                case "abri leger" -> shelterPreview(bound,false,acceptedTick);
                case "abri collectif" -> shelterPreview(bound,true,acceptedTick);
                default -> throw new IllegalStateException("unknown camp action");
            };
            if(!live(bound)||(instantRead&&level.getGameTime()!=acceptedTick))return 0;
            actor.sendSystemMessage(Component.literal(body));
            return 1; // Not a readiness/quantity outcome.
        }catch(RuntimeException|LinkageError refused){
            retire();return 0; // Native uncertainty cannot revive this scope.
        }
    }
    /** Exact current Overworld-level indicators only. Vanilla uses interpolated
     * native thresholds; this is not rain or thunder at the actor. */
    private record WeatherFlags(boolean rain,boolean thunder){}
    /** Internal single native static-column cache. No coordinates, height,
     * chunk identity or geometry leave this call. */
    private record Column(ChunkHolder holder,LevelChunk chunk,Heightmap heights,BlockPos eye,int highest){
        @Override public String toString(){return "WeatherColumn[redacted]";}
    }
    private boolean weatherLevel(){
        return level.dimension()==Level.OVERWORLD&&server.overworld()==level
            &&level.dimensionType().hasSkyLight()&&!level.dimensionType().hasCeiling();
    }
    private WeatherFlags weatherFlags(){
        return weatherLevel()?new WeatherFlags(level.isRaining(),level.isThundering()):null;
    }
    private BlockPos weatherEye(ServerPlayer actor){
        // Current native coordinates, never a request, target, raycast or
        // transformed body witness. Do not query a different position.
        if(actor.isPassenger())return null;
        double x=actor.getX(), y=actor.getEyeY(), z=actor.getZ();
        if(!Double.isFinite(x)||!Double.isFinite(y)||!Double.isFinite(z)
            ||x< -30_000_000||x>=30_000_000||z< -30_000_000||z>=30_000_000
            ||y<level.getMinBuildHeight()||y>=level.getMaxBuildHeight())return null;
        BlockPos eye=BlockPos.containing(x,y,z),feet=actor.blockPosition();
        return feet!=null&&feet.getX()==eye.getX()&&feet.getZ()==eye.getZ()?eye:null;
    }
    private Column weatherColumn(Bound actor){
        BlockPos eye=weatherEye(actor.player());if(eye==null)return null;
        var pos=new ChunkPos(eye);
        // Vanilla visible map + already-ticking future, never getChunkNow,
        // getChunk, heightmap priming, biome, canSeeSky or isRainingAt.
        var holder=level.getChunkSource().chunkMap.getVisibleChunkIfPresent(pos.toLong());
        if(holder==null||holder.getClass()!=ChunkHolder.class)return null;
        var chunk=holder.getTickingChunk();
        if(chunk==null||chunk.getClass()!=LevelChunk.class||chunk.getLevel()!=level||!pos.equals(chunk.getPos()))return null;
        var maps=chunk.getHeightmaps();if(maps==null||maps.size()>Heightmap.Types.values().length)return null;
        Heightmap heights=null;
        for(var entry:maps){
            if(entry==null)return null;
            if(entry.getKey()!=Heightmap.Types.MOTION_BLOCKING)continue;
            if(heights!=null||entry.getValue()==null||entry.getValue().getClass()!=Heightmap.class)return null;
            heights=entry.getValue();
        }
        if(heights==null)return null;
        int highest=heights.getHighestTaken(Math.floorMod(eye.getX(),16),Math.floorMod(eye.getZ(),16));
        // An empty/default column value is ambiguous (map entry existence
        // alone does not establish priming). Never turn it into clear sky.
        if(highest<level.getMinBuildHeight()||highest>=level.getMaxBuildHeight())return null;
        if(!eye.equals(weatherEye(actor.player()))||holder.getTickingChunk()!=chunk
            ||level.getChunkSource().chunkMap.getVisibleChunkIfPresent(pos.toLong())!=holder)return null;
        return new Column(holder,chunk,heights,eye,highest);
    }
    private static boolean sameColumn(Column a,Column b){
        return a!=null&&b!=null&&a.holder()==b.holder()&&a.chunk()==b.chunk()&&a.heights()==b.heights()
            &&a.eye().equals(b.eye())&&a.highest()==b.highest();
    }
    private String weatherPreview(Bound actor,long acceptedTick){
        String unknown="Météo du niveau non confirmée. Précipitations et exposition locales indéterminées ; aucune prévision.";
        if(!live(actor)||acceptedTick<0||level.getGameTime()!=acceptedTick||!weatherLevel())return unknown;
        var first=weatherFlags();if(first==null||!live(actor)||level.getGameTime()!=acceptedTick)return unknown;
        var firstColumn=weatherColumn(actor);
        if(!live(actor)||level.getGameTime()!=acceptedTick||!weatherLevel())return unknown;
        var second=weatherFlags();if(second==null||!live(actor)||level.getGameTime()!=acceptedTick)return unknown;
        var secondColumn=weatherColumn(actor);
        if(!first.equals(second)||!live(actor)||level.getGameTime()!=acceptedTick||!weatherLevel())return unknown;
        String column="Indice de colonne native indisponible.";
        if(sameColumn(firstColumn,secondColumn)&&secondColumn.eye().equals(weatherEye(actor.player())))
            column=secondColumn.highest()>=secondColumn.eye().getY()
                ?"Indice de colonne native : le cache recense une cellule bloquant le mouvement ou contenant un fluide au niveau des yeux ou au-dessus."
                :"Indice de colonne native : le sommet recensé par le cache est sous le niveau des yeux.";
        return "Météo actuelle — indicateurs globaux Overworld, au tick de la demande.\n"
            +"Pluie : "+(second.rain()?"actif":"inactif")+" ; orage : "+(second.thunder()?"actif":"inactif")+".\n"
            +column+"\nLa colonne est un cache statique natif, pas une preuve d'abri ou de ciel ouvert. "
            +"Les biomes, précipitations et corps mobiles ne sont pas évalués : pluie/exposition locales indéterminées. "
            +"Aucune prévision, température, vent, protection ou sûreté déduits. Vous choisissez votre halte ou votre retour.";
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

    private String shelterPreview(Bound actor,boolean collective,long tick){
        final String unavailable="Comparaison des matériaux de halte indisponible. Aucun stock confirmé.";
        if(!live(actor)||tick<0||level.getGameTime()!=tick)return unavailable;
        var materials=shelter(collective);int expected=collective?59:40;
        if(!exactReference(materials,expected))return unavailable;
        Inventory inv=actor.player().getInventory();
        if(inv==null||inv.player!=actor.player())return unavailable;
        var first=referenceCounts(inv,materials);
        if(first==null||!live(actor)||level.getGameTime()!=tick||actor.player().getInventory()!=inv||inv.player!=actor.player())
            return unavailable;
        var second=referenceCounts(inv,materials);
        if(second==null||!Arrays.equals(first,second)||!exactReference(materials,expected)||!live(actor)
                ||level.getGameTime()!=tick||actor.player().getInventory()!=inv||inv.player!=actor.player())return unavailable;
        StringBuilder text=new StringBuilder("HALTE FACULTATIVE — ")
            .append(collective?"collective":"légère").append(" (").append(expected).append(" unités de référence)");
        for(int i=0;i<materials.size();i++){
            var row=materials.get(i);
            text.append("\n").append(row.label()).append(" : plan ").append(row.units())
                .append(" | objets portés ").append(second[i])
                .append(" | écart à la référence ").append(Math.max(0,row.units()-second[i]));
        }
        return text.append("\nComparaison personnelle des 36 emplacements principaux et de la main secondaire. ")
            .append("Ni recette, ni réserve commune, mobilier, équipement, emplacement, capacité ou pose confirmés. ")
            .append("Un écart nul ne prouve ni disponibilité future, ni protection, ni sûreté. ")
            .append("Vous choisissez librement de construire autrement ou de ne rien construire. Aucun objet déplacé, aucune pose ni progression.").toString();
    }

    private String provisionPreview(Bound actor,List<ProvisionRequest> request,long tick){
        final String unavailable="Comparaison de votre liste indisponible. Aucune quantité confirmée.";
        if(!live(actor)||tick<0||level.getGameTime()!=tick)return unavailable;
        var materials=provisionMaterials(request);
        if(!exactProvisions(materials))return unavailable;
        Inventory inv=actor.player().getInventory();
        if(inv==null||inv.player!=actor.player())return unavailable;
        var first=referenceCounts(inv,materials);
        if(first==null||!live(actor)||level.getGameTime()!=tick||actor.player().getInventory()!=inv||inv.player!=actor.player())
            return unavailable;
        var second=referenceCounts(inv,materials);
        if(second==null||!Arrays.equals(first,second)||!exactProvisions(materials)||!live(actor)
                ||level.getGameTime()!=tick||actor.player().getInventory()!=inv||inv.player!=actor.player())return unavailable;
        StringBuilder text=new StringBuilder("RAVITAILLEMENT FACULTATIF — votre liste de types et quantités choisies");
        for(int i=0;i<materials.size();i++){
            var row=materials.get(i);
            text.append("\n").append(row.label()).append(" : votre objectif ").append(row.units())
                .append(" | objets portés ").append(second[i])
                .append(" | écart à votre liste ").append(Math.max(0,row.units()-second[i]));
        }
        return text.append("\n36 emplacements principaux et main secondaire uniquement ; autres types non comptés, autres réserves non lues. ")
            .append("Ni ration recommandée, recette, combustible utilisable, disponibilité future, autonomie ni sûreté déduits. ")
            .append("Vous choisissez vos provisions et pouvez changer de liste ou vous passer de ce guide. Aucune liste conservée, aucun objet déplacé, aucune progression.").toString();
    }

    /** Chosen direct hand only. Classify by exact native TOOL and damageable
     * stack, never by display name, nested contents, other hand or inventory.
     * Hold the component only to compare exact object identity on recheck;
     * never inspect or render mining rules, attributes, enchantments or names. */
    private record HeldTool(ItemStack stack,Item item,ResourceLocation id,Tool tool,int damage,int maximum){
        @Override public String toString(){return "HeldTool[redacted]";}
    }
    private static HeldTool captureTool(ItemStack stack){
        if(stack==null||stack.isEmpty()||stack.getCount()!=1||!stack.isDamageableItem())return null;
        Tool tool=stack.get(DataComponents.TOOL);
        Integer damage=stack.get(DataComponents.DAMAGE),maximum=stack.get(DataComponents.MAX_DAMAGE);
        // No default or clamped getDamageValue/getMaxDamage fallback.
        if(tool==null||damage==null||maximum==null||maximum<=0||damage<0||damage>=maximum)return null;
        Item item=stack.getItem();ResourceLocation id=BuiltInRegistries.ITEM.getKey(item);
        if(item==Items.AIR||id==null||id.toString().length()>128
            ||BuiltInRegistries.ITEM.getOptional(id).orElse(null)!=item)return null;
        return new HeldTool(stack,item,id,tool,damage,maximum);
    }
    private static boolean sameTool(HeldTool first,HeldTool second){
        return first!=null&&second!=null&&first.stack()==second.stack()&&first.item()==second.item()
            &&first.tool()==second.tool()&&first.id().equals(second.id())
            &&first.damage()==second.damage()&&first.maximum()==second.maximum();
    }
    private static ItemStack chosenHand(ServerPlayer actor,boolean main){
        return main?actor.getMainHandItem():actor.getOffhandItem();
    }
    private String toolPreview(Bound actor,boolean main,long acceptedTick){
        String hand=main?"main principale":"main secondaire";
        String unknown="État d'outil non confirmé — "+hand+". Seul un outil tenu, avec composant TOOL natif, "
            + "pile unique et valeurs d'usure brutes cohérentes est pris en compte. "
            + "Aucune conclusion sur votre autre main, un autre objet ou son usage.";
        if(!live(actor)||acceptedTick<0||level.getGameTime()!=acceptedTick)return unknown;
        HeldTool first=captureTool(chosenHand(actor.player(),main));
        if(first==null||!live(actor)||level.getGameTime()!=acceptedTick)return unknown;
        HeldTool second=captureTool(chosenHand(actor.player(),main));
        if(!sameTool(first,second)||!live(actor)||level.getGameTime()!=acceptedTick)return unknown;
        return "OUTIL TENU — "+hand+" (instantané personnel facultatif)\n"
            +"Type natif exact : "+second.id()+"\n"
            +"Valeur brute DAMAGE : "+second.damage()+" ; MAX_DAMAGE : "+second.maximum()+"\n"
            +"Ces valeurs ne prédisent ni usages restants, durée de vie, réparation, sécurité, "
            +"disponibilité future ni aptitude à une opération. Elles ne prouvent ni propriété, prêt, retour ou usage. "
            +"Choisissez vous-même de préparer un autre outil ou de reporter votre tâche. Aucun objet déplacé, changé ou prêté.";
    }

    private static String stock(Snapshot s,Kit kit){
        int count=s.count(kit);
        return count==0?"non repéré":count+" repéré(s)";
    }
    @Override public void close(){
        if(Thread.currentThread()!=lane)throw new IllegalStateException("camp guide owner thread required");
        retire();
    }
}
