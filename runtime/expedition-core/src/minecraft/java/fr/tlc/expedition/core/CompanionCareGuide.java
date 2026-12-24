package fr.tlc.expedition.core;

import java.util.HashMap;
import java.util.Locale;
import java.util.Map;
import java.util.Objects;
import java.util.UUID;
import net.minecraft.network.chat.Component;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.ServerGamePacketListenerImpl;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.TamableAnimal;
import net.minecraft.world.entity.animal.Cat;
import net.minecraft.world.entity.animal.Wolf;
import net.minecraft.world.item.Items;
import net.neoforged.neoforge.common.util.FakePlayer;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;

/**
 * Voluntary, private Vanilla companion inspection (#520). Source locked.
 * No event registration, event cancellation, animal behavior or item mutation,
 * scans, position disclosure, persistence, feeding or transport.
 */
public final class CompanionCareGuide implements AutoCloseable {
    private static final boolean ACTIVATION=false;
    private static final int CAP=128, TTL_TICKS=200;
    private final ServerLevel level;
    private final MinecraftServer server;
    // Only UI throttling, not a pet registry, ownership cache or tracked companion.
    private final Map<UUID,Integer> lastShown=new HashMap<>();
    private boolean closed;

    public CompanionCareGuide(ServerLevel level){
        this.level=Objects.requireNonNull(level);server=level.getServer();
        requireThread();
        if(!ACTIVATION||!server.isDedicatedServer()||!server.usesAuthentication()||!server.enforceSecureProfile())
            throw new IllegalStateException("companion guide locked");
    }
    private void requireThread(){if(!server.isSameThread())throw new IllegalStateException("server thread required");}
    private boolean live(ServerPlayer p,ServerGamePacketListenerImpl listener){
        return !closed&&server.isDedicatedServer()&&server.usesAuthentication()&&server.enforceSecureProfile()
            &&server.getLevel(level.dimension())==level&&p!=null&&listener!=null&&!(p instanceof FakePlayer)
            &&!p.isRemoved()&&p.isAlive()&&!p.isSpectator()&&p.serverLevel()==level&&p.connection==listener
            &&listener.player==p&&p.getGameProfile()!=null&&p.getUUID().equals(p.getGameProfile().getId())
            &&listener.isAcceptingMessages()&&server.getPlayerList().getPlayer(p.getUUID())==p;
    }
    /**
     * Trusted host calls only for its actual local EntityInteract event when the
     * player deliberately used the advertised crouch + book inspection gesture.
     * The host must have independently consumed ONLY that guide gesture, before
     * ordinary Vanilla interaction can toggle sitting or perform another action.
     * This method never modifies the event, never cancels ordinary pet use, and
     * never creates an event itself. It cannot authenticate a synthesized event.
     */
    public boolean presentConsumedInspection(PlayerInteractEvent.EntityInteract event,
            ServerGamePacketListenerImpl listener){
        requireThread();
        try{
            if(event==null||!(event.getEntity() instanceof ServerPlayer actor)||!live(actor,listener)
                ||event.getLevel()!=level||event.getHand()!=InteractionHand.MAIN_HAND||!actor.isShiftKeyDown()
                ||!actor.getItemInHand(InteractionHand.MAIN_HAND).is(Items.BOOK)||!event.getItemStack().is(Items.BOOK)
                ||!event.isCanceled()||event.getCancellationResult()!=InteractionResult.SUCCESS)return false;
            var target=event.getTarget();
            // Exactly the one native entity actually clicked. Never query neighbors,
            // iterate animals, read a foreign companion's health or infer ownership.
            if(!(target instanceof TamableAnimal pet))return false;
            boolean wolf=pet.getClass()==Wolf.class&&pet.getType()==EntityType.WOLF;
            boolean cat=pet.getClass()==Cat.class&&pet.getType()==EntityType.CAT;
            if(!wolf&&!cat)return false;
            if(!ownedNearby(actor,listener,pet))return false;
            int now=server.getTickCount();UUID id=actor.getUUID();
            lastShown.entrySet().removeIf(e->now<e.getValue()||(long)now-e.getValue()>=TTL_TICKS
                ||server.getPlayerList().getPlayer(e.getKey())==null);
            Integer prior=lastShown.get(id);
            if((prior!=null&&prior==now)||(prior==null&&lastShown.size()>=CAP))return false;
            float health=pet.getHealth(),maximum=pet.getMaxHealth();
            boolean ordered=pet.isOrderedToSit(),posed=pet.isInSittingPose();
            if(!Float.isFinite(health)||!Float.isFinite(maximum)||health<=0||maximum<=0||health>maximum||maximum>2048)return false;
            var text=Component.literal(wolf?"Votre compagnon — loup apprivoisé":"Votre compagnon — chat apprivoisé");
            text.append(Component.literal("\nSanté lue dans Minecraft : "+String.format(Locale.FRANCE,"%.1f / %.1f",health,maximum)+" points."));
            text.append(Component.literal("\nOrdre d'attente assise : "+(ordered?"demandé":"non demandé")
                +" | posture assise observée : "+(posed?"oui":"non")+"."));
            if(ordered&&!posed)text.append(Component.literal("\nL'ordre et la posture ne concordent pas pour l'instant : vérifiez la situation avant de quitter le foyer."));
            if(health<maximum)text.append(Component.literal(wolf?
                "\nSi vous voulez le soigner, utilisez manuellement une nourriture acceptée par les loups dans Minecraft.":
                "\nSi vous voulez le soigner, utilisez manuellement une nourriture acceptée par les chats dans Minecraft."));
            text.append(Component.literal("\nPour une attente au foyer, choisissez un abri protégé, utilisez vous-même l'interaction habituelle et vérifiez sa posture. Pour reprendre une sortie, revenez auprès de lui : aucun suivi, retour ou soin automatique."));
            text.append(Component.literal("\nLecture à cet instant uniquement ; ordre non demandé ne garantit pas qu'il vous suit. Pas de garantie de sécurité pendant une absence."));
            // State and exact living native owner binding rechecked before sending,
            // no identity, animal name, coordinates, or message to anyone else.
            if(!ownedNearby(actor,listener,pet)||event.getTarget()!=pet||!event.isCanceled()
                ||event.getCancellationResult()!=InteractionResult.SUCCESS||server.getTickCount()!=now
                ||Float.compare(health,pet.getHealth())!=0||Float.compare(maximum,pet.getMaxHealth())!=0
                ||ordered!=pet.isOrderedToSit()||posed!=pet.isInSittingPose())return false;
            lastShown.put(id,now);actor.sendSystemMessage(text);return true;
        }catch(RuntimeException|LinkageError invalid){return false;}
    }
    private boolean ownedNearby(ServerPlayer actor,ServerGamePacketListenerImpl listener,TamableAnimal pet){
        return live(actor,listener)&&pet!=null&&!pet.isRemoved()&&pet.isAlive()&&pet.level()==level
            &&pet.isTame()&&actor.getUUID().equals(pet.getOwnerUUID())&&pet.isOwnedBy(actor)
            &&level.hasChunkAt(pet.blockPosition())&&level.getEntity(pet.getUUID())==pet
            &&actor.distanceToSqr(pet)<=36.0&&actor.canInteractWithEntity(pet,0.0)&&actor.hasLineOfSight(pet);
    }
    @Override public void close(){requireThread();closed=true;lastShown.clear();}
}
