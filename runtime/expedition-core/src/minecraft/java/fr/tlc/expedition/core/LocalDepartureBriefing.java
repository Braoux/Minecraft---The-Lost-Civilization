package fr.tlc.expedition.core;

import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.context.CommandContext;
import java.util.EnumMap;
import java.util.EnumSet;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;
import java.util.regex.Pattern;
import java.util.stream.Collectors;
import net.minecraft.commands.Commands;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.arguments.MessageArgument;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.ClickEvent;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.ServerGamePacketListenerImpl;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.util.FakePlayer;
import fr.tlc.expedition.core.CrewVoyageRoles.Fence;
import fr.tlc.expedition.core.ExpeditionAudienceRoster.Member;
import fr.tlc.expedition.core.SharedPhaseNotes.AudienceStamp;

/** Optional LOCAL pre-departure handoff. No radio, packet, telemetry, quest or crew-role mutation. */
public final class LocalDepartureBriefing implements AutoCloseable {
    private static final boolean ACTIVATION=false;
    private static final String COMMAND="tlc-briefing", ARG="tlc_brief_choice";
    private static final Pattern REPLY=Pattern.compile("([a-z]+) ([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})");
    private static final long PROMPT_TICKS=200;

    /** Exact already-existing owner/site authority. Validate the installed physical desk,
     * local current access and correct session/audience. Not a radio transport or client input. */
    @FunctionalInterface interface Authority {
        boolean localAllowed(ServerPlayer actor, ServerLevel level, BlockPos site, Fence fence, AudienceStamp audience);
    }
    private enum Note {
        ROUTE("route", "Je propose de revoir la route et le retour"),
        SUPPLIES("materiel", "Je propose de compléter ou vérifier le matériel"),
        DEPART("depart", "Je propose de discuter du départ"),
        HALT("halte", "Je propose une halte ou un retour au foyer"),
        CONTACT("contact", "Je propose de convenir du prochain rendez-vous");
        final String code,label;
        Note(String code,String label){this.code=code;this.label=label;}
        static Note from(String code){for(var n:values())if(n.code.equals(code))return n;return null;}
    }
    private record Scope(Fence fence, AudienceStamp stamp, List<Member> recipients) {
        Scope { recipients=List.copyOf(recipients); }
        @Override public String toString(){return "BriefingScope[redacted]";}
    }
    private record Prompt(ServerPlayer actor,ServerGamePacketListenerImpl listener,Scope scope,UUID nonce,long at) {
        @Override public String toString(){return "BriefingPrompt[redacted]";}
    }
    private final ServerLevel level;
    private final MinecraftServer server;
    private final BlockPos site;
    private final CrewVoyageRoles owner;
    private final ExpeditionAudienceRoster audience;
    private final Authority authority;
    private final Fence initial;
    private final Thread ownerThread;
    // UI notes only, not membership/role/progression. At most the five
    // declared topics per exact recipient, each chosen/retracted personally.
    private final Map<UUID,Set<Note>> notes=new HashMap<>();
    private final Map<UUID,Prompt> prompts=new HashMap<>();
    private final Map<UUID,Long> lastShown=new HashMap<>();
    private Scope active;
    private long epoch;
    private boolean closed,registered;
    private CommandDispatcher<CommandSourceStack> registeredDispatcher;

    LocalDepartureBriefing(ServerLevel level,BlockPos installedSite,CrewVoyageRoles exactOwner,
            ExpeditionAudienceRoster exactAudience,Authority authority){
        this.level=Objects.requireNonNull(level);server=level.getServer();
        site=Objects.requireNonNull(installedSite).immutable();owner=Objects.requireNonNull(exactOwner);
        audience=Objects.requireNonNull(exactAudience);this.authority=Objects.requireNonNull(authority);
        if(!server.isSameThread())throw new IllegalStateException("server thread required");
        if(!ACTIVATION||!server.isDedicatedServer()||!server.usesAuthentication()||!server.enforceSecureProfile())
            throw new IllegalStateException("local briefing locked");
        ownerThread=Thread.currentThread();
        initial=owner.snapshot().fence();
    }
    /** Post-construction lane guard never calls native scope APIs before
     * registeredScope can retire on a failed native check. */
    private void requireThread(){
        if(Thread.currentThread()!=ownerThread)throw new IllegalStateException("local briefing owner thread required");
    }
    /** Monotone local authority fence. Exhaustion closes and clears, never wraps. */
    private boolean advanceEpoch(){
        if(epoch==Long.MAX_VALUE){closed=true;notes.clear();prompts.clear();lastShown.clear();active=null;return false;}
        epoch++;return true;
    }
    private boolean sameOwner(Fence f){return f!=null&&initial.session().equals(f.session())&&initial.vehicle().equals(f.vehicle())&&initial.incarnation().equals(f.incarnation());}
    private boolean hostScope(){
        return !closed&&server.isSameThread()&&server.isDedicatedServer()&&server.usesAuthentication()
            &&server.enforceSecureProfile()&&server.getLevel(level.dimension())==level;
    }
    /** A replaced dispatcher never regains authority for this instance. This
     * is a local UI retirement only; it erases prompts/notes, not world state. */
    private boolean registeredScope(){
        if(Thread.currentThread()!=ownerThread||closed||!registered)return false;
        try{
            if(hostScope()&&registeredDispatcher!=null
                &&registeredDispatcher==server.getCommands().getDispatcher())return true;
        }catch(RuntimeException|LinkageError failure){
            // A failed native scope inspection is not evidence that the old
            // dispatcher remains authorized. Latch retirement before the
            // outer read/reply path can convert the exception to refusal.
            retireAfterFailure(failure);
            throw failure;
        }
        retireLocal();
        return false;
    }
    private boolean live(ServerPlayer p,ServerGamePacketListenerImpl listener){
        return registeredScope()&&p!=null&&listener!=null&&!(p instanceof FakePlayer)
            &&!p.isRemoved()&&p.isAlive()&&!p.isSpectator()&&p.serverLevel()==level&&p.connection==listener
            &&listener.player==p&&p.getGameProfile()!=null&&p.getUUID().equals(p.getGameProfile().getId())
            &&listener.isAcceptingMessages()&&server.getPlayerList().getPlayer(p.getUUID())==p
            &&level.hasChunkAt(site)&&p.distanceToSqr(Vec3.atCenterOf(site))<=36.0;
    }
    private Optional<Scope> current(ServerPlayer p,ServerGamePacketListenerImpl listener){
        if(!live(p,listener))return Optional.empty();
        Fence f=owner.snapshot().fence();if(!sameOwner(f))return Optional.empty();
        Member member=new Member(p.getUUID(),p.getGameProfile().getName());
        var stamp=audience.current(member);if(stamp.isEmpty())return Optional.empty();
        var recipients=audience.recipients(member,stamp.get());
        if(recipients.isEmpty()||recipients.get().isEmpty()||recipients.get().size()>ExpeditionAudienceRoster.MAX_DISPLAYED)return Optional.empty();
        long beforeCallback=epoch;
        if(!authority.localAllowed(p,level,site,f,stamp.get())||epoch!=beforeCallback||!live(p,listener)||!f.equals(owner.snapshot().fence())
            ||!stamp.equals(audience.current(member))||!recipients.equals(audience.recipients(member,stamp.get())))return Optional.empty();
        return Optional.of(new Scope(f,stamp.get(),recipients.get()));
    }
    private boolean reconcile(Scope scope){
        if(!scope.equals(active)){if(!advanceEpoch())return false;notes.clear();prompts.clear();lastShown.clear();active=scope;}
        return !closed;
    }
    private static boolean expired(Prompt p,Scope scope,long now){return !scope.equals(p.scope())||now<p.at()||now-p.at()>PROMPT_TICKS;}
    private static Component option(String title,String code,UUID nonce){
        return Component.literal("\n["+title+"]").withStyle(s->s.withClickEvent(
            new ClickEvent(ClickEvent.Action.RUN_COMMAND,"/"+COMMAND+" "+code+" "+nonce)));
    }
    /** Genuine local desk use only (no command to open remotely). */
    public boolean present(ServerPlayer actor,ServerGamePacketListenerImpl listener){
        requireThread();
        try{
            var before=current(actor,listener);if(before.isEmpty()||!registered)return false;
            Scope scope=before.get();if(!reconcile(scope))return false;UUID id=actor.getUUID();long now=level.getGameTime();long shownEpoch=epoch;
            if(Long.valueOf(now).equals(lastShown.get(id)))return false;
            var counts=new EnumMap<Note,Integer>(Note.class);
            for(var chosen:notes.values())for(var n:chosen)counts.merge(n,1,Integer::sum);
            MutableComponent text=Component.literal("Briefing local — propositions déclarées, pas état actuel du véhicule.");
            text.append(Component.literal("\nPublic de cette table : "+scope.recipients().stream().map(Member::profileName).collect(Collectors.joining(", "))));
            text.append(Component.literal("\nLes seules personnes de ce public autorisées au pupitre pourront relire votre choix. Une petite équipe peut reconnaître une proposition, même sans nom affiché."));
            if(counts.isEmpty())text.append(Component.literal("\nAucune proposition volontaire dans ce briefing."));
            for(Note n:Note.values())if(counts.containsKey(n))text.append(Component.literal("\n"+n.label+" : "+counts.get(n)+" proposition(s)"));
            text.append(Component.literal("\nUne personne peut proposer plusieurs sujets, une seule fois chacun. Le total de plusieurs sujets n'est pas le nombre de personnes, ni un vote ou un état prêt."));
            var own=notes.getOrDefault(id,Set.of());
            if(!own.isEmpty()){
                text.append(Component.literal("\nVos propositions dans ce public :"));
                for(Note n:Note.values())if(own.contains(n))text.append(Component.literal("\n• "+n.label));
            }
            text.append(Component.literal("\nAjoutez ou retirez personnellement un sujet sans modifier les autres. Rien n'est obligatoire : discuter de vive voix, partir ou revenir selon votre choix."));
            UUID nonce=UUID.randomUUID();
            for(Note n:Note.values()){
                if(own.isEmpty())text.append(option("Partager : "+n.label,n.code,nonce));
                else if(own.contains(n))text.append(option("Retirer seulement : "+n.label,"retirer"+n.code,nonce));
                else text.append(option("Ajouter : "+n.label,"ajouter"+n.code,nonce));
            }
            if(!own.isEmpty())text.append(option("Retirer toutes mes propositions","retirer",nonce));
            var after=current(actor,listener);if(!before.equals(after)||epoch!=shownEpoch||!scope.equals(active)||level.getGameTime()!=now)return false;
            // No stale UI challenge after an authority change; one per exact current recipient.
            if(!advanceEpoch())return false;
            prompts.entrySet().removeIf(e->expired(e.getValue(),scope,now));
            prompts.remove(id);
            if(prompts.size()>=ExpeditionAudienceRoster.MAX_DISPLAYED||(!lastShown.containsKey(id)&&lastShown.size()>=ExpeditionAudienceRoster.MAX_DISPLAYED))return false;
            prompts.put(id,new Prompt(actor,listener,scope,nonce,now));lastShown.put(id,now);
            actor.sendSystemMessage(text);return true;
        }catch(RuntimeException|LinkageError invalid){return false;}
    }
    /** Owner only, no automatic listener or command registration. */
    public void register(CommandDispatcher<CommandSourceStack> dispatcher){
        requireThread();Objects.requireNonNull(dispatcher);
        if(registered){
            registeredScope(); // If already stale, retire rather than bypass scope inspection.
            throw new IllegalStateException("local briefing command unavailable");
        }
        if(!hostScope()||dispatcher!=server.getCommands().getDispatcher()
            ||dispatcher.getRoot().getChild(COMMAND)!=null)
            throw new IllegalStateException("local briefing command unavailable");
        try{
            dispatcher.register(Commands.literal(COMMAND).then(Commands.argument(ARG,MessageArgument.message()).executes(this::run)));
            registeredDispatcher=dispatcher;registered=true;
            if(!registeredScope())throw new IllegalStateException("local briefing scope changed");
        }catch(RuntimeException|LinkageError failure){
            // A partial Brigadier literal cannot safely be removed. Close this
            // object permanently, so its retained command is inert.
            retireAfterFailure(failure);throw failure;
        }
    }
    /** Exact captured owner lane only. No native callback while retiring:
     * even if its thread/scope API failed, closure becomes irreversible. */
    private void retireLocal(){
        if(Thread.currentThread()!=ownerThread)throw new IllegalStateException("local briefing owner thread required");
        closed=true;registered=false;registeredDispatcher=null;
        advanceEpoch();notes.clear();prompts.clear();lastShown.clear();active=null;
    }
    private void retireAfterFailure(Throwable failure){
        try{retireLocal();}
        catch(RuntimeException|LinkageError cleanup){if(cleanup!=failure)failure.addSuppressed(cleanup);}
    }
    private int run(CommandContext<CommandSourceStack> context){
        requireThread();boolean applied=false;try{
            if(!registeredScope())return 0;
            var source=context.getSource();var p=source.getPlayer();var listener=p==null?null:p.connection;
            if(source.getServer()!=server||source.getLevel()!=level||!live(p,listener))return 0;
            var signed=source.getSigningContext().getArgument(ARG);
            if(signed==null||!signed.hasSignatureFrom(p.getUUID()))return 0;
            var request=REPLY.matcher(signed.signedContent());if(!request.matches())return 0;
            UUID id=p.getUUID();Prompt prompt=prompts.get(id);long now=level.getGameTime();long requestEpoch=epoch;
            if(prompt==null||prompt.actor()!=p||prompt.listener()!=listener||!prompt.nonce().toString().equals(request.group(2))||now<=prompt.at())return 0;
            String code=request.group(1);boolean withdrawal=code.equals("retirer");
            boolean adding=code.startsWith("ajouter"),removing=!withdrawal&&code.startsWith("retirer");
            Note note=Note.from(adding?code.substring("ajouter".length()):removing?code.substring("retirer".length()):code);
            if(note==null&&!withdrawal)return 0;
            var before=current(p,listener);if(before.isEmpty()||epoch!=requestEpoch||prompts.get(id)!=prompt||expired(prompt,before.get(),now)||!before.get().equals(active))return 0;
            Set<Note> retained=notes.get(id);
            Set<Note> own=retained==null?Set.of():retained;
            if((withdrawal&&own.isEmpty())||(adding&&own.contains(note))||(removing&&!own.contains(note)))return 0;
            var next=EnumSet.noneOf(Note.class);
            if(!withdrawal){
                // Old exact codes still replace all of this actor's proposals.
                // New explicit add/remove retains only this actor's other topics.
                if(adding||removing)next.addAll(own);
                if(removing)next.remove(note);else next.add(note);
            }
            if(retained==null&&!next.isEmpty()&&notes.size()>=ExpeditionAudienceRoster.MAX_DISPLAYED)return 0;
            var after=current(p,listener);if(!before.equals(after)||epoch!=requestEpoch||!before.get().equals(active)
                ||prompts.get(id)!=prompt||notes.get(id)!=retained||level.getGameTime()!=now)return 0;
            if(!advanceEpoch()||!prompts.remove(id,prompt))return 0;
            if(next.isEmpty())notes.remove(id);else notes.put(id,Set.copyOf(next));
            applied=true;
            if(live(p,listener))p.sendSystemMessage(Component.literal(withdrawal?
                "Vos propositions ont été retirées. Aucun autre état modifié.":removing?
                "Cette seule proposition a été retirée. Vos autres propositions éventuelles sont conservées.":
                adding?"Proposition ajoutée pour la lecture locale de ce public. Ce n'est pas une validation du départ.":
                "Proposition enregistrée pour la lecture locale de ce public. Ce n'est pas une validation du départ."));
            return 1;
        }catch(RuntimeException|LinkageError invalid){return applied?1:0;}
    }
    /** Departed listener cannot reuse its old prompt. Authoritative owner must revoke audience when appropriate. */
    public void departed(ServerPlayer actor,ServerGamePacketListenerImpl listener){
        requireThread();if(actor==null||listener==null||!advanceEpoch())return;var prompt=prompts.get(actor.getUUID());
        if(prompt!=null&&prompt.actor()==actor&&prompt.listener()==listener)prompts.remove(actor.getUUID(),prompt);
    }
    /** Existing owner invokes on audience/fence invalidation; no automatic observation. */
    public void invalidate(){requireThread();advanceEpoch();notes.clear();prompts.clear();lastShown.clear();active=null;}
    @Override public void close(){retireLocal();}
}
