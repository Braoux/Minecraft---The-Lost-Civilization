package fr.tlc.expedition.core;

import java.util.ArrayList;
import java.util.Collections;
import java.util.IdentityHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.ServerGamePacketListenerImpl;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.util.FakePlayer;

/** Explicitly wired server-only presenter; no event bus, route, packet,
 * storage open, provisioning, inventory movement, construction or broadcast. */
public final class WorkFundingBoardPresenter implements AutoCloseable {
    private static final boolean ACTIVATION = false;

    /**
     * Server-owned current read authority. Return a selection only after
     * resolving exact installed site, discovery/eligibility, active world,
     * independently anchored reconciled registry and current per-work/public
     * aggregate grants. No client supplies these facts. Reading must not
     * create data, reserve stock or recover an intent. Absence fails closed.
     */
    @FunctionalInterface
    public interface Authority {
        Optional<Selection> current(ServerPlayer actor, ServerLevel level, BlockPos installedSite);

        /** Same owner, explicit alternate read of the current installed site.
         * Return an atomic, independently read-authorized pair for this actor:
         * first is the current primary selection; second is separately disclosed
         * and eligible at this same site, for equivalent purpose. Establish
         * compiler evidence origin, integrity, freshness and exact common scope;
         * both selections use the same anchored, reconciled current registry.
         * No client work ID, cached proof, side effect or authority expansion.
         * Existing owners that cannot establish this return no comparison. */
        default Optional<Alternatives> currentAlternatives(ServerPlayer actor,ServerLevel level,
                BlockPos installedSite) {
            return Optional.empty();
        }

        /** Same owner and pair schema, explicit materials comparison only.
         * Independently establish the genuine voluntary detailed-quote
         * gesture for this exact actor/listener, site, primary and tick,
         * and the existing detailed read authorization for BOTH plans.
         * A summary-only permission or the old callback is never sufficient.
         * Perform all currentAlternatives provenance/scope checks too, not
         * a fallback or separate source of authority. Existing owners deny.
         * All callbacks must be synchronous, read-only and nonreentrant;
         * hold this genuine gesture, the authorized pair and current scope
         * stable on the owner lane through the individual send. Refuse when
         * continuity cannot be established. */
        default Optional<Alternatives> currentAlternativesMaterials(ServerPlayer actor,
                ServerGamePacketListenerImpl exactListener,ServerLevel level,BlockPos installedSite,
                long requestTick,Selection primary){
            return Optional.empty();
        }

        /** Same owner, distinct voluntary local read of the current primary
         * work. Return only after independently authenticating the exact
         * current private #760 binding (complete source/provenance/selection
         * and canonical digest), its plan/devis, the same actual discovered
         * site, current actor read authorization and the independently anchored
         * worldPin-to-registry-world identity. Never trust a client or cache.
         * No real provider is installed; all existing owners deny by default.
         * Synchronous, read-only and nonreentrant on the server thread. */
        default Optional<SelectedNetworkWork> currentSelectedNetworkWork(ServerPlayer actor,ServerLevel level,
                BlockPos installedSite) {
            return Optional.empty();
        }

        /** Independently establish THIS genuine voluntary personal inventory
         * inspection gesture at this installed site, exact live actor/listener,
         * owner-issued gesture object and nonreused authorization epoch. The
         * current board-read grant alone is insufficient. Repeated synchronous
         * reads must resolve the same currently authorized object/epoch, never
         * reconstruct it from player input or resurrect a revoked gesture.
         * No callback may mutate, open inventory, publish or reenter the owner. */
        default Optional<PreparationGesture> currentContributionPreparationGesture(ServerPlayer actor,
                ServerGamePacketListenerImpl exactListener,ServerLevel level,BlockPos installedSite,
                long requestTick,Selection primary) {
            return Optional.empty();
        }
    }

    /** Internal current owner projection; object identity, not equals/hash,
     * binds the observed gesture. It is not evidence or a permit by itself. */
    public record PreparationGesture(Object exactGesture,long epoch){
        public PreparationGesture {
            Objects.requireNonNull(exactGesture);
            if(epoch<0)throw new IllegalArgumentException("preparation gesture unavailable");
        }
        @Override public String toString(){return "PreparationGesture[redacted]";}
    }

    /** Internal server input, never a packet, UI DTO, or log record. */
    public record Selection(UUID world, String dimension, WorkFundingLedger.Plan exactPlan,
            WorldFundingRegistry registry, boolean actorMayReadAggregate, Set<UUID> aggregateGrants) {
        public Selection {
            Objects.requireNonNull(world);
            Objects.requireNonNull(dimension);
            Objects.requireNonNull(exactPlan);
            Objects.requireNonNull(registry);
            if (aggregateGrants == null || aggregateGrants.size() > WorkFundingLedger.MAX_RECEIPTS)
                throw new IllegalArgumentException("aggregate grant bounds");
            aggregateGrants = Set.copyOf(aggregateGrants);
        }
        @Override public String toString() { return "Selection[redacted]"; }
    }

    /** Private owner projection, never a packet, UI DTO or log record. */
    public record Alternatives(Selection primary, Selection alternative,
            WorkAlternativesCard.Comparison comparison) {
        public Alternatives {
            Objects.requireNonNull(primary);
            Objects.requireNonNull(alternative);
            Objects.requireNonNull(comparison);
        }
        @Override public String toString(){return "WorkAlternatives[redacted]";}
    }

    /** Redacted internal projection after independent verification of the full
     * #760 binding by the same trusted owner. No segment/geometry/source
     * document, no UI DTO or client-authorized proof. The digest is not a
     * signature. WorldPin is private and linked to primary.world by owner. */
    public record SelectedNetworkWork(Selection primary,int version,String kind,String authority,
            String worldPin,String dimension,String bindingDigest,String planDigest,
            Map<String,Integer> bill,int plannedCells,int placements) {
        private static final Set<String> SURFACE=Set.of("minecraft:stone","minecraft:cobblestone",
            "minecraft:stone_bricks","minecraft:polished_andesite");
        public SelectedNetworkWork {
            Objects.requireNonNull(primary);
            if(version!=1||!"selected-partial-surface-work".equals(kind)||!"none".equals(authority)
                ||!pin(worldPin)||!pin(bindingDigest)||!pin(planDigest)||dimension==null
                ||!dimension.equals(primary.dimension())||!planDigest.equals(primary.exactPlan().exactDigest())
                ||bill==null||bill.isEmpty()||bill.size()>SURFACE.size()||!bill.equals(primary.exactPlan().bill())
                ||plannedCells<1||plannedCells>128||placements!=plannedCells)
                throw new IllegalArgumentException("selected network quote unavailable");
            bill=Map.copyOf(bill);
            long units=0;
            for(var row:bill.entrySet()){
                if(!SURFACE.contains(row.getKey())||row.getValue()<1||row.getValue()>128)
                    throw new IllegalArgumentException("selected network quote unavailable");
                units+=row.getValue();
            }
            if(units!=placements)throw new IllegalArgumentException("selected network quote unavailable");
        }
        private static boolean pin(String digest){return digest!=null&&digest.matches("[0-9a-f]{64}");}
        @Override public String toString(){return "SelectedNetworkWork[redacted]";}
    }

    private final ServerLevel level;
    private final MinecraftServer server;
    private final Authority authority;
    private final Thread ownerLane;
    private boolean closed;
    private boolean readInFlight;

    public WorkFundingBoardPresenter(ServerLevel level, Authority authority) {
        this.level = Objects.requireNonNull(level);
        this.server = level.getServer();
        this.authority = Objects.requireNonNull(authority);
        this.ownerLane=Thread.currentThread();
        requireThread();
        if (!ACTIVATION || !server.isDedicatedServer() || !server.usesAuthentication() ||
            !server.enforceSecureProfile()) throw new IllegalStateException("funding board locked");
    }

    private void requireThread() {
        if(Thread.currentThread()!=ownerLane||!server.isSameThread())
            throw new IllegalStateException("server thread required");
    }

    // Owner lane only. An observed global scope loss is permanent; no
    // dispatcher/level restoration can revive this owner. Off-lane callers
    // do not inspect native scope, clear state or retire another lane's owner.
    private boolean globalLive(){
        if(Thread.currentThread()!=ownerLane||closed)return false;
        try{
            if(!server.isSameThread()||!server.isDedicatedServer()||!server.usesAuthentication()
                ||!server.enforceSecureProfile()||server.getLevel(level.dimension())!=level){
                closed=true;return false;
            }
            return true;
        }catch(RuntimeException|LinkageError invalid){closed=true;return false;}
    }
    private boolean beginRead(){
        if(Thread.currentThread()!=ownerLane||readInFlight||!globalLive())return false;
        readInFlight=true;return true;
    }
    private void endRead(){readInFlight=false;}
    private boolean failNative(){closed=true;return false;}

    private boolean live(ServerPlayer actor, ServerGamePacketListenerImpl listener, BlockPos site) {
        return globalLive() && actor != null && listener != null &&
            !(actor instanceof FakePlayer) && !actor.isRemoved() && actor.isAlive() &&
            actor.serverLevel() == level && actor.connection == listener && listener.player == actor &&
            actor.getGameProfile() != null && actor.getUUID().equals(actor.getGameProfile().getId()) &&
            listener.isAcceptingMessages() && server.getPlayerList().getPlayer(actor.getUUID()) == actor &&
            site != null && level.hasChunkAt(site) && actor.distanceToSqr(Vec3.atCenterOf(site)) <= 36.0;
    }

    /** Genuine worksite-use handler only. Exact live listener and installed
     * site, no command, client-selected work ID, async callback or poll. */
    public boolean present(ServerPlayer actor, ServerGamePacketListenerImpl listener, BlockPos site) {
        if(!beginRead())return false;
        BlockPos at = null;
        try {
            if (!live(actor, listener, site)) return false;
            at = site.immutable();
            var first = authority.current(actor, level, at);
            if (first == null || first.isEmpty() || !live(actor, listener, at)) return unavailable(actor, listener, at);
            var selection = first.get();
            if (!selection.dimension().equals(level.dimension().location().toString()))
                return unavailable(actor, listener, at);
            var view = WorkFundingBoard.project(selection.registry(), selection.world(), selection.dimension(),
                selection.exactPlan(), actor.getUUID(), selection.actorMayReadAggregate(), selection.aggregateGrants());
            if (view.isEmpty()) return unavailable(actor, listener, at);
            var component = render(view.get());
            // Do not deliver a stale snapshot or revoked scope; host reads
            // are synchronous; a replaced listener never inherits access.
            var last = authority.current(actor, level, at);
            if (component.isEmpty() || !first.equals(last) || !live(actor, listener, at))
                return unavailable(actor, listener, at);
            actor.sendSystemMessage(component.get());
            return true;
        } catch (RuntimeException | LinkageError invalid) {
            // Unexpected native/owner failure retires the owner permanently.
            return failNative();
        }finally{endRead();}
    }

    /** A separate, personally requested worksite gesture, never the default
     * board read. The future host must establish genuine intent to consult
     * own carried material at this authorized installed site. No deposit,
     * item reservation, inventory operation, receipt or construction. */
    public boolean presentContributionPreparation(ServerPlayer actor,
            ServerGamePacketListenerImpl listener, BlockPos site) {
        if(!beginRead())return false;
        BlockPos at=null;
        try {
            if(!comparisonLive(actor,listener,site))return false;
            at=site.immutable();
            long tick=level.getGameTime();
            var first=authority.current(actor,level,at);
            if(first==null||first.isEmpty()||!preparationLive(actor,listener,at,tick))
                return preparationUnavailable(actor,listener,at,tick);
            var selection=first.get();
            if(!selection.dimension().equals(level.dimension().location().toString()))
                return preparationUnavailable(actor,listener,at,tick);
            var gesture=authority.currentContributionPreparationGesture(actor,listener,level,at,tick,selection);
            if(gesture==null||gesture.isEmpty()||!preparationLive(actor,listener,at,tick))
                return preparationUnavailable(actor,listener,at,tick);
            var view=WorkFundingBoard.project(selection.registry(),selection.world(),selection.dimension(),
                selection.exactPlan(),actor.getUUID(),selection.actorMayReadAggregate(),selection.aggregateGrants());
            if(view.isEmpty()||view.get().collective().isEmpty())
                return preparationUnavailable(actor,listener,at,tick);
            var collective=view.get().collective().get();
            // No actionable shortfall after cancellation, no automatic read
            // when the quote is already funded, and no inferred aggregate.
            if(collective.phase()!=WorkFundingLedger.Phase.FUNDING)
                return preparationUnavailable(actor,listener,at,tick);
            var materials=preparationMaterials(view.get(),selection.exactPlan());
            if(materials==null||!preparationLive(actor,listener,at,tick))
                return preparationUnavailable(actor,listener,at,tick);
            var beforeGesture=authority.currentContributionPreparationGesture(actor,listener,level,at,tick,selection);
            if(!sameGesture(gesture,beforeGesture)||!preparationLive(actor,listener,at,tick))
                return preparationUnavailable(actor,listener,at,tick);
            Inventory inventory=actor.getInventory();
            if(inventory==null||inventory.player!=actor)
                return preparationUnavailable(actor,listener,at,tick);
            var before=observeCarried(inventory,materials);
            if(before==null||actor.getInventory()!=inventory||!preparationLive(actor,listener,at,tick))
                return preparationUnavailable(actor,listener,at,tick);
            // The very same independently anchored selection, phase/revision,
            // actor eligibility and all grants must still be current. Pure,
            // synchronous, nonreentrant owner callback on the server lane.
            var last=authority.current(actor,level,at);
            if(!first.equals(last)||actor.getInventory()!=inventory||inventory.player!=actor
                ||!preparationLive(actor,listener,at,tick))
                return preparationUnavailable(actor,listener,at,tick);
            var afterGesture=authority.currentContributionPreparationGesture(actor,listener,level,at,tick,last.orElseThrow());
            if(!sameGesture(gesture,afterGesture)||actor.getInventory()!=inventory||inventory.player!=actor
                ||!preparationLive(actor,listener,at,tick))
                return preparationUnavailable(actor,listener,at,tick);
            var after=observeCarried(inventory,materials);
            if(after==null||!sameCarried(before,after)||!currentMaterialTypes(materials)
                ||actor.getInventory()!=inventory||inventory.player!=actor||!preparationLive(actor,listener,at,tick))
                return preparationUnavailable(actor,listener,at,tick);
            var card=renderContributionPreparation(materials,after);
            if(!preparationLive(actor,listener,at,tick)||actor.getInventory()!=inventory||inventory.player!=actor)
                return false;
            // Rendering may invoke native item description lookup. Repeat the
            // authorization and exact observation checkpoint after rendering;
            // the owner oracle itself must remain pure/nonreentrant and reject
            // a revoked epoch even if its projection becomes equal again.
            var finalPrimary=authority.current(actor,level,at);
            if(!first.equals(finalPrimary)||!preparationLive(actor,listener,at,tick))
                return preparationUnavailable(actor,listener,at,tick);
            var finalGesture=authority.currentContributionPreparationGesture(actor,listener,level,at,tick,finalPrimary.orElseThrow());
            if(!sameGesture(gesture,finalGesture)||actor.getInventory()!=inventory||inventory.player!=actor
                ||!preparationLive(actor,listener,at,tick))
                return preparationUnavailable(actor,listener,at,tick);
            var finalObservation=observeCarried(inventory,materials);
            if(finalObservation==null||!sameCarried(after,finalObservation)||!currentMaterialTypes(materials)
                ||actor.getInventory()!=inventory||inventory.player!=actor||!preparationLive(actor,listener,at,tick))
                return preparationUnavailable(actor,listener,at,tick);
            actor.sendSystemMessage(card);
            return true;
        }catch(RuntimeException|LinkageError refused){
            // Never disclose a slot, custom component, raw exception or ID.
            return failNative();
        }finally{endRead();}
    }

    private static boolean sameGesture(Optional<PreparationGesture> a,Optional<PreparationGesture> b){
        return a!=null&&b!=null&&a.isPresent()&&b.isPresent()
            &&a.get().exactGesture()==b.get().exactGesture()&&a.get().epoch()==b.get().epoch();
    }
    private boolean preparationLive(ServerPlayer actor,ServerGamePacketListenerImpl listener,BlockPos site,long tick){
        return comparisonLive(actor,listener,site)&&level.getGameTime()==tick;
    }
    private boolean preparationUnavailable(ServerPlayer actor,ServerGamePacketListenerImpl listener,BlockPos at,long tick){
        if(preparationLive(actor,listener,at,tick))
            actor.sendSystemMessage(Component.literal("Préparation de contribution indisponible. Aucun dépôt demandé."));
        return false;
    }

    private record PreparationMaterial(ResourceLocation key,Item item,int missing){
        @Override public String toString(){return "PreparationMaterial[redacted]";}
    }
    private record CarriedSlot(int index,ItemStack exactStack,Item item,int count){
        @Override public String toString(){return "CarriedSlot[redacted]";}
    }
    private static List<PreparationMaterial> preparationMaterials(WorkFundingBoard.View view,WorkFundingLedger.Plan plan){
        var rows=view.collective().orElseThrow().materials();
        if(rows.size()!=view.materials().size()||rows.size()!=plan.bill().size())return null;
        var result=new ArrayList<PreparationMaterial>();
        var seen=Collections.newSetFromMap(new IdentityHashMap<Item,Boolean>());
        for(int i=0;i<rows.size();i++){
            var row=rows.get(i);var own=view.materials().get(i);
            if(!row.material().equals(own.material())||!plan.bill().containsKey(row.material())
                ||own.quote()!=plan.bill().get(row.material())||row.missingToFund().isEmpty())return null;
            int missing=row.missingToFund().getAsInt();
            if(missing<0||missing>own.quote())return null;
            if(missing==0)continue; // do not inspect stock for funded materials
            ResourceLocation key=ResourceLocation.tryParse(row.material());
            if(key==null||!key.toString().equals(row.material()))return null;
            Item item=BuiltInRegistries.ITEM.getOptional(key).orElse(null);
            if(item==null||item==Items.AIR||!key.equals(BuiltInRegistries.ITEM.getKey(item))||!seen.add(item))return null;
            // This gesture is deliberately limited to ordinary stackable
            // items in their native default component state.
            int max=new ItemStack(item).getMaxStackSize();
            if(max<=1||max>99)return null;
            result.add(new PreparationMaterial(key,item,missing));
        }
        return result.isEmpty()?null:List.copyOf(result);
    }
    private static boolean currentMaterialTypes(List<PreparationMaterial> materials){
        for(var row:materials)
            if(BuiltInRegistries.ITEM.getOptional(row.key()).orElse(null)!=row.item()
                ||!row.key().equals(BuiltInRegistries.ITEM.getKey(row.item())))return false;
        return true;
    }
    private static List<CarriedSlot> observeCarried(Inventory inv,List<PreparationMaterial> materials){
        if(inv.items.size()!=Inventory.INVENTORY_SIZE||inv.items.size()!=36)return null;
        var result=new ArrayList<CarriedSlot>();
        var seen=Collections.newSetFromMap(new IdentityHashMap<ItemStack,Boolean>());
        for(int i=0;i<36;i++){
            ItemStack stack=inv.items.get(i);
            if(stack==null)return null;
            if(stack.isEmpty())continue;
            for(var row:materials){
                if(stack.getItem()!=row.item())continue;
                int count=stack.getCount(),maximum=stack.getMaxStackSize();
                if(!seen.add(stack)||count<=0||count>99||count>maximum
                    ||!ItemStack.isSameItemSameComponents(stack,new ItemStack(row.item())))return null;
                result.add(new CarriedSlot(i,stack,row.item(),count));
                break;
            }
        }
        return List.copyOf(result);
    }
    private static boolean sameCarried(List<CarriedSlot> a,List<CarriedSlot> b){
        if(a.size()!=b.size())return false;
        for(int i=0;i<a.size();i++){
            var x=a.get(i);var y=b.get(i);
            if(x.index()!=y.index()||x.exactStack()!=y.exactStack()||x.item()!=y.item()||x.count()!=y.count())return false;
        }
        return true;
    }
    private static Component renderContributionPreparation(List<PreparationMaterial> materials,List<CarriedSlot> observed){
        var text=Component.literal("CHANTIER — Préparer votre contribution (facultatif)");
        for(var row:materials){
            int carried=0;
            for(var slot:observed)if(slot.item()==row.item())carried=Math.addExact(carried,slot.count());
            int hypothetical=Math.min(carried,row.missing());
            text.append(Component.literal("\n")).append(Component.translatable(row.item().getDescriptionId()))
                .append(Component.literal(" : manque comptabilisé " +row.missing()+" | unités simples portées " +carried
                    +" | exemple de lot " +hypothetical+" | écart si ce lot comptait " +(row.missing()-hypothetical)));
        }
        text.append(Component.literal("\nHypothèse arithmétique, non promesse de dépôt. 36 emplacements personnels principaux seulement ;"
            +" ni main secondaire, armure, coffre, sac ni stock collectif inspecté. Un objet personnalisé du type demandé rend l'aperçu indisponible."));
        text.append(Component.literal("\nLes reçus ne prouvent pas le stock physique ; les objets portés ne prouvent ni propriété, prêt, éligibilité au financement,"
            +" ni possibilité de don. Vous pouvez garder toutes vos ressources ou reporter le projet. Aucun objet déplacé, lot réservé, reçu ou droit de travaux."));
        return text;
    }

    /** Distinct deliberate comparison gesture at the installed worksite, using
     * only the existing current authority. No automatic display alongside a
     * normal board read; no caller or path to activation is established here. */
    public boolean presentAlternatives(ServerPlayer actor,ServerGamePacketListenerImpl listener,BlockPos site) {
        return presentAlternatives(actor,listener,site,false);
    }

    /** Explicit detailed-quote comparison gesture. Same already authorized
     * pair; host must not dispatch this from a summary-only gesture/grant. */
    public boolean presentAlternativesMaterials(ServerPlayer actor,ServerGamePacketListenerImpl listener,BlockPos site){
        return presentAlternatives(actor,listener,site,true);
    }

    private boolean presentAlternatives(ServerPlayer actor,ServerGamePacketListenerImpl listener,BlockPos site,boolean materials){
        if(!beginRead())return false;
        BlockPos at=null;
        try{
            if(!comparisonLive(actor,listener,site))return false;
            at=site.immutable();
            long tick=level.getGameTime();
            var primary=authority.current(actor,level,at);
            if(primary==null||primary.isEmpty()||!preparationLive(actor,listener,at,tick))
                return comparisonUnavailable(actor,listener,at);
            var pair=materials
                ? authority.currentAlternativesMaterials(actor,listener,level,at,tick,primary.get())
                : authority.currentAlternatives(actor,level,at);
            if(pair==null||pair.isEmpty()||!preparationLive(actor,listener,at,tick))
                return comparisonUnavailable(actor,listener,at);
            var exact=pair.get();
            if(!primary.get().equals(exact.primary())
                ||!exact.primary().dimension().equals(level.dimension().location().toString()))
                return comparisonUnavailable(actor,listener,at);
            var card=materials
                ? WorkAlternativesCard.renderMaterials(exact.primary(),exact.alternative(),exact.comparison())
                : WorkAlternativesCard.render(exact.primary(),exact.alternative(),exact.comparison());
            if(card.isEmpty())return comparisonUnavailable(actor,listener,at);
            // Revalidate the primary authority and BOTH exact selections/proof;
            // both reads are synchronous on the same thread, pure/non-reentrant.
            var lastPrimary=authority.current(actor,level,at);
            if(!primary.equals(lastPrimary)||!preparationLive(actor,listener,at,tick))
                return comparisonUnavailable(actor,listener,at);
            var lastPair=materials
                ? authority.currentAlternativesMaterials(actor,listener,level,at,tick,lastPrimary.get())
                : authority.currentAlternatives(actor,level,at);
            if(!pair.equals(lastPair)||!preparationLive(actor,listener,at,tick))
                return comparisonUnavailable(actor,listener,at);
            actor.sendSystemMessage(card.get());
            return true;
        }catch(RuntimeException|LinkageError invalid){return failNative();}
        finally{endRead();}
    }

    /** Distinct genuine local read gesture, never a request to choose a
     * segment or issue a work order. Uses the same existing current owner. */
    public boolean presentSelectedNetworkWork(ServerPlayer actor,ServerGamePacketListenerImpl listener,BlockPos site){
        if(!beginRead())return false;
        BlockPos at=null;
        try{
            if(!comparisonLive(actor,listener,site))return false;
            at=site.immutable();
            var primary=authority.current(actor,level,at);
            if(primary==null||primary.isEmpty()||!comparisonLive(actor,listener,at))
                return networkUnavailable(actor,listener,at);
            var proposed=authority.currentSelectedNetworkWork(actor,level,at);
            if(proposed==null||proposed.isEmpty()||!comparisonLive(actor,listener,at))
                return networkUnavailable(actor,listener,at);
            var exact=proposed.get();
            if(!primary.get().equals(exact.primary())
                ||!exact.dimension().equals(level.dimension().location().toString()))
                return networkUnavailable(actor,listener,at);
            var card=renderNetworkWork(exact);
            if(card.isEmpty())return networkUnavailable(actor,listener,at);
            // Both the existing board selection and exact attested network
            // bridge are re-read; no actor/connection or grant survives a change.
            var lastPrimary=authority.current(actor,level,at);
            if(!primary.equals(lastPrimary)||!comparisonLive(actor,listener,at))
                return networkUnavailable(actor,listener,at);
            var last=authority.currentSelectedNetworkWork(actor,level,at);
            if(!proposed.equals(last)||!comparisonLive(actor,listener,at))
                return networkUnavailable(actor,listener,at);
            actor.sendSystemMessage(card.get());return true;
        }catch(RuntimeException|LinkageError invalid){return failNative();}
        finally{endRead();}
    }

    private static Optional<Component> renderNetworkWork(SelectedNetworkWork quote){
        var s=quote.primary();
        if(!s.world().equals(s.registry().worldId()))return Optional.empty();
        var entry=s.registry().works().get(s.exactPlan().workId());
        if(entry==null||!entry.dimension().equals(s.dimension())||!entry.ledger().plan().equals(s.exactPlan()))
            return Optional.empty();
        // No receipt, phase, stock, other work, segment, pin or identity is
        // read into the player-facing text. The usual board remains separate.
        var text=Component.literal("CHANTIER — Proposition partielle de revêtement local");
        text.append(Component.literal("\nCe devis est lié à une proposition de réseau examinée par le propriétaire. "
            +quote.placements()+" poses envisagées, "+quote.bill().size()+" types de matériaux."));
        text.append(Component.literal("\nIl ne décrit pas un tronçon terminé, une voie praticable, un financement acquis"
            +" ou une mesure de coût/temps de voyage. Consultez le devis détaillé au tableau si vous le souhaitez."));
        text.append(Component.literal("\nVous pouvez reporter, contourner ou poursuivre votre propre projet. Aucun transfert, travail ou choix déclenché."));
        return Optional.of(text);
    }

    private boolean networkUnavailable(ServerPlayer actor,ServerGamePacketListenerImpl listener,BlockPos at){
        try{
            if(comparisonLive(actor,listener,at))
                actor.sendSystemMessage(Component.literal("Aperçu de chantier indisponible. Aucun transfert demandé."));
        }catch(RuntimeException|LinkageError invalid){ return failNative(); }
        return false;
    }

    private boolean comparisonLive(ServerPlayer actor,ServerGamePacketListenerImpl listener,BlockPos site){
        return live(actor,listener,site)&&!actor.isSpectator();
    }

    private boolean comparisonUnavailable(ServerPlayer actor,ServerGamePacketListenerImpl listener,BlockPos at){
        try{
            if(comparisonLive(actor,listener,at))
                actor.sendSystemMessage(Component.literal("Comparaison indisponible. Aucun transfert demandé."));
        }catch(RuntimeException|LinkageError invalid){ return failNative(); }
        return false;
    }

    private boolean unavailable(ServerPlayer actor, ServerGamePacketListenerImpl listener, BlockPos at) {
        try {
            if (live(actor, listener, at))
                actor.sendSystemMessage(Component.literal("Tableau indisponible. Aucun transfert demandé."));
        } catch (RuntimeException | LinkageError invalid) {
            // The unavailable response is itself best-effort; do not expose exceptions.
            return failNative();
        }
        return false;
    }

    private static Optional<Component> render(WorkFundingBoard.View view) {
        MutableComponent text = Component.literal("CHANTIER — Devis et contributions constatées");
        var collective = view.collective();
        if (collective.isEmpty()) {
            text.append(Component.literal("\nÉtat collectif non partagé. Vos reçus restent personnels."));
        } else {
            text.append(Component.literal("\n" + switch (collective.get().phase()) {
                case FUNDING -> collective.get().materials().stream().allMatch(row -> row.missingToFund().orElse(-1) == 0)
                    ? "Collecte complète, proposition non préparée. Aucun travail autorisé par ce statut."
                    : "Collecte ouverte. Le devis n'autorise aucun travail.";
                case READY_TO_PROPOSE -> "Devis financé : proposition prête, chantier non autorisé par ce statut.";
                case RETURNING -> "Retours en cours : seules les restitutions constatées comptent.";
                case RETURNED -> "Tous les dépôts enregistrés ont un reçu de restitution.";
            }));
        }
        int index = 0;
        for (var row : view.materials()) {
            var key = ResourceLocation.tryParse(row.material());
            if (key == null) return Optional.empty();
            var item = BuiltInRegistries.ITEM.getOptional(key).orElse(Items.AIR);
            if (item == Items.AIR) return Optional.empty();
            text.append(Component.literal("\n")).append(Component.translatable(item.getDescriptionId()))
                .append(Component.literal(" : devis " + row.quote() + " | vos dépôts " + row.deposited()
                    + ", restitués " + row.returned() + ", non restitués " + row.notReturned()));
            if (collective.isPresent()) {
                var shared = collective.get().materials().get(index);
                if (!shared.material().equals(row.material())) return Optional.empty();
                text.append(Component.literal(" | total collectif déposé " + shared.deposited()
                    + ", restitué " + shared.returned() + ", non restitué " + shared.notReturned()));
                if (shared.missingToFund().isPresent())
                    text.append(Component.literal(", manque " + shared.missingToFund().getAsInt()));
            }
            index++;
        }
        text.append(Component.literal("\nComptabilité des reçus, pas inventaire ni avancement du bâti. "
            + "Aucune ressource prélevée, aucune restitution lancée, aucune pose déclenchée."));
        return Optional.of(text);
    }

    @Override public void close() {
        if(Thread.currentThread()!=ownerLane)return;
        // Explicit same-lane host retirement BEFORE every replacement/unload,
        // including changes not observed by a read. No resurrection.
        closed = true;
    }
}
