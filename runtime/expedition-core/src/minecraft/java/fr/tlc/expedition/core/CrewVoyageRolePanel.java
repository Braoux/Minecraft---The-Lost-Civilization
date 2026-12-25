package fr.tlc.expedition.core;

import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.context.CommandContext;
import java.util.LinkedHashMap;
import java.util.ArrayList;
import java.util.List;
import java.util.IdentityHashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;
import java.util.regex.Pattern;
import net.minecraft.commands.Commands;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.arguments.MessageArgument;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.block.BarrelBlock;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BarrelBlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.chunk.LevelChunk;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.item.Items;
import net.minecraft.network.chat.ClickEvent;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.ServerGamePacketListenerImpl;
import net.neoforged.neoforge.common.util.FakePlayer;
import static fr.tlc.expedition.core.CrewVoyageRoles.*;

/**
 * Private, explicit crew desk UI for ONE live owner model. No model creation,
 * observe, contribution, resume, flight/control, persistence or event hook.
 * Disabled until the exact native owner and independent presence are reviewed.
 */
public final class CrewVoyageRolePanel implements AutoCloseable {
    private static final boolean ACTIVATION=false;
    private static final String COMMAND="tlc-equipage", ARG="tlc_role_action";
    private static final Pattern REPLY=Pattern.compile("([a-z]+(?:\\.[a-z]+)?) ([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})");
    private static final long PROMPT_TICKS=200;

    /** Trusted live vehicle owner only. Verify discovered exact dock or real
     * board-use locality/current accessibility, same loaded body, session and
     * same-tick independent complete presence. Never turn geometry, tracking,
     * seat occupancy, client request or model state itself into proof. Dock
     * reading may be permitted without an onboard presence witness. */
    interface Authority {
        boolean dockBriefAllowed(ServerPlayer actor, ServerLevel level, Fence expected);
        Optional<BoardAccess> currentBoard(ServerPlayer actor, ServerLevel level, Fence expected);
        /** Additional independent owner assertion: the local quay is for the
         * exact reviewed airship whose cabin fittings match #729. Existing
         * hosts decline this automatically; never infer type from roles. */
        default boolean dockAirshipManualAllowed(ServerPlayer actor, ServerLevel level, Fence expected){return false;}
        /** Independent real dock/item-stock authority for fuel710 only.
         * Same exact current selector object must be returned on recheck;
         * after any revocation/reselection it must NEVER be reused. No
         * fallback to the documentary barrel or an inferred empty site. */
        default Optional<RepairStockAccess> currentRepairStock(ServerPlayer actor,ServerLevel level,Fence expected){
            return Optional.empty();
        }
    }
    record BoardAccess(CrewPresenceObservation presence, boolean independentlySafeHandoff) {
        BoardAccess { Objects.requireNonNull(presence); }
        @Override public String toString(){return "BoardAccess[redacted]";}
    }

    /** Trusted host selection only: independently reviewed dedicated repair
     * stock, live local access, same fuel710 dock, exact historical exclusion.
     * Neither receipt shape nor this selector authenticates review provenance.
     * Identity of this object is the revocable scope; never reissue it. */
    record RepairStockAccess(ServerLevel level,BlockPos position,BarrelBlockEntity barrel,
            BlockPos protectedDocumentPosition,UUID repairLineage,UUID documentLineage,
            String reviewReceipt,Fence fence,long tick){
        RepairStockAccess{
            Objects.requireNonNull(level);position=Objects.requireNonNull(position).immutable();
            Objects.requireNonNull(barrel);
            protectedDocumentPosition=Objects.requireNonNull(protectedDocumentPosition).immutable();
            Objects.requireNonNull(repairLineage);Objects.requireNonNull(documentLineage);Objects.requireNonNull(fence);
            if(position.equals(protectedDocumentPosition)||repairLineage.equals(documentLineage)||tick<0
                ||reviewReceipt==null||!reviewReceipt.matches("[0-9a-f]{64}"))
                throw new IllegalArgumentException("repair stock review refused");
        }
        @Override public String toString(){return "RepairStockAccess[redacted]";}
    }
    private record RepairPart(String item,String label,int required){}
    // Exact structural scope from merged #750 v0.1.1. No fuel, configuration
    // references, books, supplementary supports or installed reserve promise.
    private static final List<RepairPart> REPAIR_BILL=List.of(
        new RepairPart("simulated:white_portable_engine","Moteur blanc",1),
        new RepairPart("create:large_cogwheel","Grande roue dentée",3),
        new RepairPart("create:cogwheel","Petite roue dentée",3),
        new RepairPart("create:clutch","Embrayage",1),
        new RepairPart("aeronautics:wooden_propeller","Hélice",1),
        new RepairPart("minecraft:spruce_planks","Support en planche de sapin",1),
        new RepairPart("minecraft:lever","Levier",1),
        new RepairPart("create:redstone_link","Lien redstone",2),
        new RepairPart("minecraft:redstone_torch","Torche redstone",1));

    private record Current(Snapshot snapshot, Offer offer, Set<UUID> present, boolean driverSafe) {
        @Override public String toString(){return "Current[redacted]";}
    }
    private enum Kind { CLAIM, RELEASE, OFFER, ACCEPT, CANCEL, PERSONAL_HISTORY }
    private record Action(Kind kind, Role from, Role to){}
    private record Prompt(ServerPlayer actor, ServerGamePacketListenerImpl listener,
                          Fence fence, UUID nonce, long tick, Map<String,Action> actions) {
        @Override public String toString(){return "Prompt[redacted]";}
    }

    private final ServerLevel level;
    private final MinecraftServer server;
    private final Thread lane;
    private final CrewVoyageRoles owner;
    private final Fence initial;
    private final Authority authority;
    private final Map<UUID,Prompt> prompts=new LinkedHashMap<>();
    private boolean closed,registered;
    private CommandDispatcher<CommandSourceStack> registeredDispatcher;
    private static final int MANUAL_CAP=256;
    private long manualTick=-1;
    private final Set<UUID> manualReaders=new HashSet<>();

    CrewVoyageRolePanel(ServerLevel level, CrewVoyageRoles exactOwner, Authority authority) {
        this.level=Objects.requireNonNull(level);
        server=level.getServer();lane=Thread.currentThread();
        owner=Objects.requireNonNull(exactOwner);
        this.authority=Objects.requireNonNull(authority);
        requireThread();
        if(!ACTIVATION||!scope())
            throw new IllegalStateException("crew panel locked");
        initial=owner.snapshot().fence();
    }
    private void requireThread(){
        if(Thread.currentThread()!=lane)throw new IllegalStateException("server thread required");
    }
    /** Owner-lane only; an observed scope loss is irreversible. A later
     * reload of the same dispatcher object cannot revive stale prompts. */
    private void retire(){
        if(Thread.currentThread()!=lane)return;
        closed=true;registered=false;registeredDispatcher=null;prompts.clear();manualReaders.clear();
    }
    private boolean scope(){
        if(Thread.currentThread()!=lane||closed)return false;
        try{
            if(!server.isSameThread()||!server.isDedicatedServer()||!server.usesAuthentication()
                ||!server.enforceSecureProfile()||server.getLevel(level.dimension())!=level
                ||(registered&&(registeredDispatcher==null||registeredDispatcher!=server.getCommands().getDispatcher()))){
                retire();return false;
            }
            return true;
        }catch(RuntimeException|LinkageError refused){retire();return false;}
    }
    private boolean currentDispatcher(){
        return scope()&&registered;
    }
    private boolean sameOwner(Fence fence){
        return fence!=null&&initial.session().equals(fence.session())&&initial.vehicle().equals(fence.vehicle())&&
            initial.incarnation().equals(fence.incarnation());
    }
    private boolean live(ServerPlayer actor,ServerGamePacketListenerImpl listener){
        if(!scope())return false;
        try{
            return actor!=null&&listener!=null&&!(actor instanceof FakePlayer)&&!actor.isRemoved()&&actor.isAlive()
                &&!actor.isSpectator()&&actor.serverLevel()==level&&actor.connection==listener&&listener.player==actor
                &&actor.getGameProfile()!=null&&actor.getUUID().equals(actor.getGameProfile().getId())
                &&listener.isAcceptingMessages()&&server.getPlayerList().getPlayer(actor.getUUID())==actor&&scope();
        }catch(RuntimeException|LinkageError refused){retire();return false;}
    }
    private Optional<Current> current(ServerPlayer actor, ServerGamePacketListenerImpl listener) {
        if(!live(actor,listener))return Optional.empty();
        Snapshot snapshot=owner.snapshot();
        if(!sameOwner(snapshot.fence()))return Optional.empty();
        var access=authority.currentBoard(actor,level,snapshot.fence());
        if(!scope()||access==null||access.isEmpty())return Optional.empty();
        long tick=level.getGameTime();
        CrewPresenceObservation observation=access.get().presence();
        // Today presentForModel() is ALWAYS null, including GEOMETRY_ONLY.
        // Never ask geometryCandidates() for role authorization.
        Set<UUID> present=observation.presentForModel();
        if(present==null||!observation.currentFor(snapshot.fence(),tick)||
            present.size()>MAX_ABOARD||present.size()!=snapshot.aboard()||
            !present.contains(actor.getUUID())||!present.containsAll(snapshot.owners().values()))return Optional.empty();
        Optional<Offer> offer=owner.pendingExchange();
        if(snapshot.pendingExchange()!=offer.isPresent()||
            offer.filter(o->!o.fence().equals(snapshot.fence())).isPresent()||
            !snapshot.equals(owner.snapshot())||!live(actor,listener)||level.getGameTime()!=tick)return Optional.empty();
        return Optional.of(new Current(snapshot,offer.orElse(null),Set.copyOf(present),
            snapshot.safe()&&access.get().independentlySafeHandoff()));
    }

    private static String label(Role role){
        return switch(role){
            case DRIVER->"Pilotage"; case ENGINEER->"Machines";
            case NAVIGATION->"Navigation"; case OPERATIONS->"Opérations";
        };
    }
    private static String code(Role role){return role.name().toLowerCase(java.util.Locale.ROOT);}
    private static String brief(Role role){
        return switch(role){
            case DRIVER->"Tenir le cap, préparer les virages et l'arrêt.";
            case ENGINEER->"Contrôler chauffe, propulsion et réserves avec le pilote.";
            case NAVIGATION->"Comparer les routes visibles, annoncer les repères et le retour.";
            case OPERATIONS->"Préparer le matériel, consigner le relevé et contrôler le retour du stock.";
        };
    }
    private static Role own(Snapshot snapshot, UUID actor){
        for(var e:snapshot.owners().entrySet())if(actor.equals(e.getValue()))return e.getKey();
        return null;
    }
    private static boolean safe(Current c,Role from,Role to){
        return c.driverSafe()||(from!=Role.DRIVER&&to!=Role.DRIVER);
    }
    private static Map<String,Action> available(Current c,UUID actor){
        var s=c.snapshot();var a=new LinkedHashMap<String,Action>();
        // Same local board and one-use challenge, but this explicit signed
        // read-only choice never reaches any model mutation. Even a terminal
        // model is readable for the actual current authenticated actor.
        a.put("historique",new Action(Kind.PERSONAL_HISTORY,null,null));
        if(s.phase()==Phase.MODEL_COMPLETE||s.fence().revision()==Long.MAX_VALUE)
            return java.util.Collections.unmodifiableMap(a);
        Role own=own(s,actor);
        if(own==null){
            for(Role role:Role.values())if(!s.owners().containsKey(role)&&safe(c,role,role))
                a.put("claim."+code(role),new Action(Kind.CLAIM,role,null));
        }else{
            if(safe(c,own,own))a.put("release",new Action(Kind.RELEASE,own,null));
            if(c.offer()==null){
                for(Role to:Role.values())if(to!=own&&s.owners().containsKey(to)&&safe(c,own,to))
                    a.put("exchange."+code(to),new Action(Kind.OFFER,own,to));
            }else{
                var offer=c.offer();
                if(actor.equals(offer.recipient())&&safe(c,offer.from(),offer.to()))
                    a.put("accept",new Action(Kind.ACCEPT,offer.from(),offer.to()));
                if(actor.equals(offer.recipient())||actor.equals(offer.proposer()))
                    a.put("cancel",new Action(Kind.CANCEL,offer.from(),offer.to()));
            }
        }
        return java.util.Collections.unmodifiableMap(a);
    }

    /** Explicit real dock interaction only. No current owner roster is shown,
     * no token or claim, no physical authority derived from a dock reading. */
    public boolean presentDockBrief(ServerPlayer actor,ServerGamePacketListenerImpl listener){
        if(!scope())return false;
        try{
            if(!live(actor,listener))return false;
            Fence f=owner.snapshot().fence();
            if(!sameOwner(f)||!authority.dockBriefAllowed(actor,level,f)||
                !f.equals(owner.snapshot().fence())||!live(actor,listener))return unavailable(actor,listener);
            MutableComponent text=Component.literal("Préparer l'expédition — quatre fonctions complémentaires");
            for(Role role:Role.values())text.append(Component.literal("\n"+label(role)+" : "+brief(role)));
            text.append(Component.literal("\nLecture à quai seulement. Aucun poste attribué, aucune machine commandée."));
            actor.sendSystemMessage(text);return true;
        }catch(RuntimeException|LinkageError invalid){retire();return false;}
    }

    private boolean manualQuota(UUID actor,long tick){
        if(tick<0||tick<manualTick)return false;
        if(tick!=manualTick){manualReaders.clear();manualTick=tick;}
        return manualReaders.size()<MANUAL_CAP&&manualReaders.add(actor);
    }
    private boolean dockManualScope(ServerPlayer actor,ServerGamePacketListenerImpl listener,
            Fence fence,long tick){
        if(!live(actor,listener)||!sameOwner(fence)||level.getGameTime()!=tick
            ||!fence.equals(owner.snapshot().fence()))return false;
        boolean briefAllowed=authority.dockBriefAllowed(actor,level,fence);
        if(!scope()||!briefAllowed||!live(actor,listener)
            ||level.getGameTime()!=tick||!fence.equals(owner.snapshot().fence()))return false;
        boolean manualAllowed=authority.dockAirshipManualAllowed(actor,level,fence);
        return scope()&&manualAllowed&&live(actor,listener)
            &&level.getGameTime()==tick&&fence.equals(owner.snapshot().fence());
    }

    /** Explicit reviewed local quay request only, with the player-selected
     * common manual (empty) or role sheet. Reading is not claiming a role.
     * Render literal pages from the existing #729 catalog, without issuing
     * a book, using a lectern, inspecting stock or reading the editable log.
     * The owner must independently verify a genuine chosen local gesture;
     * this is neither a registered command nor a remote reading route. */
    public boolean presentDockManual(ServerPlayer actor,ServerGamePacketListenerImpl listener,
            Optional<Role> chosen){
        if(!scope())return false;
        try{
            if(chosen==null||!live(actor,listener))return false;
            long tick=level.getGameTime();Fence f=owner.snapshot().fence();
            if(!manualQuota(actor.getUUID(),tick)||!dockManualScope(actor,listener,f,tick))return false;
            var book=chosen.isPresent()?CrewAirshipBriefing.roleManual(chosen.get()):CrewAirshipBriefing.commonManual();
            var content=book.get(DataComponents.WRITTEN_BOOK_CONTENT);
            if(!book.is(Items.WRITTEN_BOOK)||book.getCount()!=1||content==null
                ||!content.resolved()||content.pages().isEmpty()||content.pages().size()>8)return false;
            MutableComponent text=Component.literal(chosen.isPresent()
                ?"Fiche de préparation — "+label(chosen.get()):"Guide commun — Vie à bord");
            for(var page:content.pages()){
                // The exact in-memory factory contains only resolved literals.
                // Flatten to a new literal; never carry links, style actions,
                // mutable book components or user text into the response.
                String plain=page.raw().getString();
                if(plain.isBlank()||plain.length()>220||plain.lines().count()>10)return false;
                text.append(Component.literal("\n\n"+plain));
            }
            text.append(Component.literal("\n\nLecture privée à quai : aucun livre distribué, aucune fonction attribuée, aucune autorisation de partir."));
            if(!dockManualScope(actor,listener,f,tick))return false;
            actor.sendSystemMessage(text);return true;
        }catch(RuntimeException|LinkageError refused){retire();return false;}
    }

    private boolean repairActorScope(ServerPlayer actor,ServerGamePacketListenerImpl listener,
            Fence fence,long tick){
        return live(actor,listener)&&sameOwner(fence)&&level.getGameTime()==tick
            &&fence.equals(owner.snapshot().fence());
    }
    private RepairStockAccess repairAccess(ServerPlayer actor,ServerGamePacketListenerImpl listener,
            Fence fence,long tick){
        if(!repairActorScope(actor,listener,fence,tick))return null;
        boolean briefAllowed=authority.dockBriefAllowed(actor,level,fence);
        if(!scope()||!briefAllowed||!repairActorScope(actor,listener,fence,tick))return null;
        var found=authority.currentRepairStock(actor,level,fence);
        if(!scope()||found==null||found.isEmpty()||!repairActorScope(actor,listener,fence,tick))return null;
        var access=found.get();
        return access.level()==level&&fence.equals(access.fence())&&access.tick()==tick
            &&actor.distanceToSqr(Vec3.atCenterOf(access.position()))<=36.0?access:null;
    }

    /** Single exact, already loaded, closed vanilla barrel. Like #736, never
     * call getBlockEntity(CHECK), never unpack a loot table or force a chunk.
     * Dedicated status and separation from all documentary/old stocks are
     * additionally independent host assertions, not inferred from contents. */
    private static LevelChunk repairLoaded(RepairStockAccess access){
        ServerLevel level=access.level();MinecraftServer server=level.getServer();
        var pos=access.position();var barrel=access.barrel();
        if(!server.isSameThread()||!server.isDedicatedServer()||!server.usesAuthentication()
            ||!server.enforceSecureProfile()||server.getLevel(level.dimension())!=level
            ||level.isOutsideBuildHeight(pos)||pos.equals(access.protectedDocumentPosition())
            ||access.repairLineage().equals(access.documentLineage()))return null;
        var chunk=level.getChunkSource().getChunkNow(pos.getX()>>4,pos.getZ()>>4);
        if(chunk==null||chunk.getLevel()!=level||chunk.getPos().x!=(pos.getX()>>4)||chunk.getPos().z!=(pos.getZ()>>4)
            ||barrel.getClass()!=BarrelBlockEntity.class||barrel.getType()!=BlockEntityType.BARREL
            ||barrel.isRemoved()||barrel.getLevel()!=level||!pos.equals(barrel.getBlockPos())
            ||chunk.getBlockEntities().get(pos)!=barrel)return null;
        var state=chunk.getBlockState(pos);
        if(!state.is(Blocks.BARREL)||state.getValue(BarrelBlock.OPEN)||!state.equals(barrel.getBlockState())
            ||barrel.getContainerSize()!=27||barrel.getLootTable()!=null||barrel.getLootTableSeed()!=0L)return null;
        return chunk;
    }

    /** Exact item registry IDs only. Default registry fallback, malformed
     * counts, other items (including books) and non-current scope refuse.
     * No component/NBT content or configuration interpretation. */
    private static List<Integer> repairCounts(RepairStockAccess access){
        var chunk=repairLoaded(access);if(chunk==null)return null;
        var indexes=new IdentityHashMap<Item,Integer>();
        for(int i=0;i<REPAIR_BILL.size();i++){
            var id=ResourceLocation.parse(REPAIR_BILL.get(i).item());
            Item item=BuiltInRegistries.ITEM.get(id);
            if(item==null||item==Items.AIR||!id.equals(BuiltInRegistries.ITEM.getKey(item))
                ||indexes.put(item,i)!=null)return null;
        }
        int[] counts=new int[REPAIR_BILL.size()];
        var barrel=access.barrel();
        for(int slot=0;slot<27;slot++){
            if(barrel.getLootTable()!=null||barrel.getLootTableSeed()!=0L)return null;
            var stack=barrel.getItem(slot);if(stack==null)return null;
            if(stack.isEmpty())continue;
            Integer part=indexes.get(stack.getItem());int n=stack.getCount();
            if(part==null||n<=0||n>99||n>stack.getMaxStackSize())return null;
            counts[part]=Math.addExact(counts[part],n);
        }
        if(repairLoaded(access)!=chunk)return null;
        var result=new ArrayList<Integer>(counts.length);
        for(int n:counts)result.add(n);
        return List.copyOf(result);
    }

    /** Voluntary real local dock gesture, no new route. This displays only
     * the nine structural counts of the independently selected repair
     * barrel. It does NOT issue, reserve, inspect books, configure a link,
     * recognize installed components, or certify vehicle readiness. */
    public boolean presentDockRepairStock(ServerPlayer actor,ServerGamePacketListenerImpl listener){
        if(!scope())return false;
        try{
            if(!live(actor,listener))return false;
            long tick=level.getGameTime();Fence f=owner.snapshot().fence();
            if(!manualQuota(actor.getUUID(),tick))return false;
            var first=repairAccess(actor,listener,f,tick);
            if(first==null)return false;
            var counts=repairCounts(first);
            if(repairAccess(actor,listener,f,tick)!=first)return false;
            var refreshed=repairCounts(first);
            if(!repairActorScope(actor,listener,f,tick)||repairLoaded(first)==null)return false;
            if(counts==null||!counts.equals(refreshed)){
                actor.sendSystemMessage(Component.literal("Lecture du lot structurel indisponible. Aucun stock confirmé."));
                return false;
            }
            MutableComponent text=Component.literal("Rechange à quai — comptage instantané du lot structurel (une branche)");
            for(int i=0;i<REPAIR_BILL.size();i++){
                var part=REPAIR_BILL.get(i);int n=counts.get(i);
                text.append(Component.literal("\n"+part.label()+" : "+n+" présent(s) / "+part.required()
                    +" prévu(s) ; manque "+Math.max(0,part.required()-n)));
            }
            text.append(Component.literal("\nRéférences d'objets seulement, état et composants non vérifiés."
                +" Ni configuration, consommables, autres supports, réserve installée, réparation ni départ validés. Rien n'est réservé ou déplacé."));
            if(!repairActorScope(actor,listener,f,tick)||repairLoaded(first)==null)return false;
            actor.sendSystemMessage(text);return true;
        }catch(RuntimeException|LinkageError refused){retire();return false;}
    }

    /** Explicit real body-panel interaction, never a periodic broadcast. */
    public boolean presentBoard(ServerPlayer actor,ServerGamePacketListenerImpl listener){
        if(!scope())return false;
        try{
            if(!live(actor,listener))return false;
            UUID id=actor.getUUID();prompts.remove(id);
            var view=current(actor,listener);
            if(view.isEmpty()||!currentDispatcher())return unavailable(actor,listener);
            var c=view.get();var s=c.snapshot();
            MutableComponent text=Component.literal("Équipage — attribution des fonctions (pas de commande du véhicule)");
            for(Role role:Role.values()){
                UUID holder=s.owners().get(role);
                text.append(Component.literal("\n"+label(role)+" : "+(holder==null?"libre":id.equals(holder)?"votre poste":"occupé")));
            }
            Role assigned=own(s,id);
            if(assigned!=null)text.append(Component.literal("\nVotre responsabilité : "+brief(assigned)));
            text.append(Component.literal("\nPilotage : "+(c.driverSafe()?"transfert sûr observé.":"transfert indisponible.")));
            var offer=c.offer();
            if(offer!=null&&id.equals(offer.recipient()))
                text.append(Component.literal("\nProposition reçue : passer de "+label(offer.to())+" à "+label(offer.from())+". Accepter ou annuler librement."));
            else if(offer!=null&&id.equals(offer.proposer()))
                text.append(Component.literal("\nVotre proposition : passer de "+label(offer.from())+" à "+label(offer.to())+". En attente de l'autre titulaire."));
            Map<String,Action> actions=available(c,id);
            var refreshed=current(actor,listener);
            if(refreshed.isEmpty()||!refreshed.get().equals(c)||!currentDispatcher())return unavailable(actor,listener);
            long now=level.getGameTime();
            prompts.entrySet().removeIf(e->expired(e.getValue(),s.fence(),now));
            if(!actions.isEmpty()){
                if(prompts.size()>=MAX_ABOARD)return unavailable(actor,listener);
                UUID nonce=UUID.randomUUID();
                for(var entry:actions.entrySet()){
                    var a=entry.getValue();
                    String caption=switch(a.kind()){
                        case CLAIM->"Prendre "+label(a.from());
                        case RELEASE->"Libérer mon poste";
                        case OFFER->"Proposer l'échange avec "+label(a.to());
                        case ACCEPT->"Accepter cette proposition";
                        case CANCEL->"Annuler cette proposition";
                        case PERSONAL_HISTORY->"Relire mes catégories de contribution enregistrées (historique)";
                    };
                    String command="/"+COMMAND+" "+entry.getKey()+" "+nonce;
                    text.append(Component.literal("\n["+caption+"]")
                        .withStyle(style->style.withClickEvent(new ClickEvent(ClickEvent.Action.RUN_COMMAND,command))));
                }
                text.append(Component.literal("\nChoix valable pour cette lecture ; toute modification d'autorité impose de relire."));
                prompts.put(id,new Prompt(actor,listener,s.fence(),nonce,now,actions));
            }
            actor.sendSystemMessage(text);return true;
        }catch(RuntimeException|LinkageError invalid){retire();return false;}
    }
    /** Affirmative signed own history read, not a second board/ledger. The
     * historical categories must still belong to this exact actor and fence,
     * and an independently qualified native board/presence must remain current. */
    private boolean presentPersonalHistory(ServerPlayer actor,ServerGamePacketListenerImpl listener,
            Current expected,long tick){
        if(!live(actor,listener)||!currentDispatcher()||level.getGameTime()!=tick
            ||!expected.present().contains(actor.getUUID()))return false;
        UUID id=actor.getUUID();var snapshot=expected.snapshot();Fence fence=snapshot.fence();
        var personal=owner.recordedRolesForPresentActor(fence,id);
        if(personal.isEmpty())return false;
        StringBuilder text=new StringBuilder("Vos catégories de contribution enregistrées par ce modèle : ");
        if(personal.get().isEmpty())text.append("aucune catégorie enregistrée pour vous.");
        else{
            boolean first=true;
            for(Role role:Role.values())if(personal.get().contains(role)){
                if(!first)text.append(", ");
                text.append(label(role));first=false;
            }
            text.append(".");
        }
        text.append("\nCes enregistrements historiques restent liés à vos contributions, même après échange de poste ou reprise. ")
            .append("Ils ne prouvent ni une action physique réelle, ni votre préparation, ni un objectif atteint. ")
            .append("Une catégorie non enregistrée ne prouve pas une action absente. Aucun poste changé.");
        Component body=Component.literal(text.toString());
        var refreshed=current(actor,listener);
        // An observation can append without changing the fence. Recheck
        // the actual category set too, not only the owner snapshot.
        if(refreshed.isEmpty()||!refreshed.get().equals(expected)
            ||!personal.equals(owner.recordedRolesForPresentActor(fence,id))
            ||!snapshot.equals(owner.snapshot())||!live(actor,listener)||!currentDispatcher()
            ||level.getGameTime()!=tick)return false;
        actor.sendSystemMessage(body);return true;
    }
    private static boolean expired(Prompt p,Fence fence,long now){
        return !p.fence().equals(fence)||now<p.tick()||now-p.tick()>PROMPT_TICKS;
    }
    /** Owner only, exact dispatcher, explicitly activated. No global route. */
    public void register(CommandDispatcher<CommandSourceStack> dispatcher){
        requireThread();
        try{
            if(!scope()||registered||dispatcher==null||dispatcher!=server.getCommands().getDispatcher()
                ||dispatcher.getRoot().getChild(COMMAND)!=null)
                throw new IllegalStateException("crew panel command unavailable");
            dispatcher.register(Commands.literal(COMMAND)
                .then(Commands.argument(ARG,MessageArgument.message()).executes(this::run)));
            registeredDispatcher=dispatcher;registered=true;
            if(!currentDispatcher())throw new IllegalStateException("crew panel command unavailable");
        }catch(RuntimeException|LinkageError failure){
            retire();throw new IllegalStateException("crew panel command unavailable");
        }
    }
    private int run(CommandContext<CommandSourceStack> context){
        if(!currentDispatcher())return 0;
        ServerPlayer actor=null;ServerGamePacketListenerImpl listener=null;boolean applied=false;
        try{
            var source=context.getSource();
            actor=source.getPlayer();
            listener=actor==null?null:actor.connection;
            if(!currentDispatcher()||source.getServer()!=server||source.getLevel()!=level
                ||source.getEntity()!=actor||!live(actor,listener))return 0;
            var signed=source.getSigningContext().getArgument(ARG);
            if(signed==null||!signed.hasSignatureFrom(actor.getUUID()))return 0;
            var request=REPLY.matcher(signed.signedContent());
            var p=prompts.get(actor.getUUID());
            if(!request.matches()||p==null||p.actor()!=actor||p.listener()!=listener||
                !p.nonce().toString().equals(request.group(2)))return refused(actor,listener);
            var action=p.actions().get(request.group(1));
            if(action==null||level.getGameTime()<=p.tick())return refused(actor,listener);
            long tick=level.getGameTime();
            var observed=current(actor,listener);
            if(observed.isEmpty()||tick<0||level.getGameTime()!=tick
                ||expired(p,observed.get().snapshot().fence(),tick)||
                !action.equals(available(observed.get(),actor.getUUID()).get(request.group(1)))
                ||!currentDispatcher()||!live(actor,listener)||level.getGameTime()!=tick)
                return refused(actor,listener);
            // Exact token and fresh native owner context validated. Consume
            // this UI challenge once before the synchronized model call.
            if(!prompts.remove(actor.getUUID(),p))return refused(actor,listener);
            // The one-use existing UI prompt is consumed, not a role or
            // model mutation. History never reaches the switch below.
            if(action.kind()==Kind.PERSONAL_HISTORY)
                return presentPersonalHistory(actor,listener,observed.get(),tick)?1:refused(actor,listener);
            if(!currentDispatcher()||!live(actor,listener)||level.getGameTime()!=tick)return 0;
            Fence f=p.fence();UUID id=actor.getUUID();
            Result result=switch(action.kind()){
                case CLAIM->owner.claim(f,id,action.from());
                case RELEASE->owner.release(f,id,action.from());
                case OFFER->owner.offerExchange(f,id,action.from(),action.to());
                case ACCEPT->owner.acceptExchange(f,id);
                case CANCEL->owner.cancelExchange(f,id);
                case PERSONAL_HISTORY->throw new IllegalStateException("read-only choice");
            };
            if(result!=Result.APPLIED)return refused(actor,listener);
            applied=true;
            if(live(actor,listener))actor.sendSystemMessage(Component.literal("Choix pris en compte. Relisez le tableau. Aucun déplacement ni crédit de voyage."));
            return 1;
        }catch(RuntimeException|LinkageError invalid){retire();return applied?1:0;}
    }
    private int refused(ServerPlayer actor,ServerGamePacketListenerImpl listener){
        unavailable(actor,listener);return 0;
    }
    private boolean unavailable(ServerPlayer actor,ServerGamePacketListenerImpl listener){
        try{
            if(live(actor,listener)){
                var old=prompts.get(actor.getUUID());
                if(old!=null&&old.actor()==actor&&old.listener()==listener)prompts.remove(actor.getUUID(),old);
                actor.sendSystemMessage(Component.literal("Attribution indisponible. Relisez le tableau lorsque les conditions seront vérifiées."));
            }
        }catch(RuntimeException|LinkageError ignored){retire();}
        return false;
    }
    /** Exact departing binding only; the true owner must revoke physical authority. */
    public void departed(ServerPlayer actor,ServerGamePacketListenerImpl listener){
        if(!scope())return;
        if(actor==null||listener==null)return;
        try{
            var p=prompts.get(actor.getUUID());
            if(p!=null&&p.actor()==actor&&p.listener()==listener)prompts.remove(actor.getUUID(),p);
        }catch(RuntimeException|LinkageError refused){retire();}
    }
    @Override public void close(){requireThread();retire();}
}
