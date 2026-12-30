package fr.tlc.expedition.core;

import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.context.CommandContext;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.Collection;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;
import java.util.function.BiPredicate;
import java.util.function.Function;
import java.util.function.Predicate;
import java.util.regex.Pattern;
import java.util.stream.Collectors;
import net.minecraft.commands.Commands;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.arguments.MessageArgument;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.ClickEvent;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.ServerGamePacketListenerImpl;
import net.neoforged.neoforge.common.util.FakePlayer;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import fr.tlc.expedition.core.SharedPhaseNotes.AudienceStamp;
import fr.tlc.expedition.core.SharedPhaseNotes.Change;
import fr.tlc.expedition.core.TrialClock.Post;

/** Opt-in online-mode dedicated-server integration. No automatic registration; current shared read only on request. */
public final class AuthoredTrialConsentCommands implements AutoCloseable {
    private static final String COMMAND = "tlc-notes";
    private static final String PREFIX = "/" + COMMAND;
    private static final String ACTION = "tlc_consent_action";
    private static final Pattern REPLY = Pattern.compile("^(confirm|decline) ([a-f0-9-]{36})$");
    private static final Pattern WITHDRAW = Pattern.compile("^withdraw ([0-9]{1,19}) (first|second)$");
    private static final Pattern VIEW = Pattern.compile("^view(?: ([1-9][0-9]{0,2}))?$");
    private static final Pattern RECAP = Pattern.compile("^reprise sommaire(?: (incompletes|ambigues|documentees))?(?: ([1-9][0-9]{0,2}))?$");
    private static final Pattern COMPARE = Pattern.compile("^comparer (0|[1-9][0-9]{0,18}) (0|[1-9][0-9]{0,18})$");
    private static final Pattern LOCAL_COMPARE = Pattern.compile("^carnet rapprocher (0|[1-9][0-9]{0,18})$");
    private static final int PAGE_SIZE = RecapSummaryProjection.PAGE_SIZE;
    private static final Pattern KEEP = Pattern.compile("^garder ([a-f0-9-]{36})$");
    private static final Pattern ERASE_OWN = Pattern.compile("^carnet effacer ([12]) ([ab])$");
    private static final Pattern REMOVE_UNDO = Pattern.compile("^carnet retirer ([12] [ab](?: [12] [ab]){0,3})$");
    private static final Pattern BOOK_OWN = Pattern.compile("^carnet copier-livre main ([12] [ab](?: [12] [ab]){0,3})$");
    private static final Pattern UNDO_OWN = Pattern.compile("^carnet annuler ([a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12})$");
    private record Live(ExpeditionAudienceRoster.Member member, ServerPlayer player,
                        ServerGamePacketListenerImpl listener) {}
    private record Attachment(ServerPlayer player, ServerGamePacketListenerImpl listener, AuthoredPhaseTrialHost.Session session) {}
    private record Prompt(AuthoredPhaseTrialHost.Session session, AuthoredPhaseTrialHost.ConsentKey key,
                          UUID challenge, AudienceStamp stamp, long displayedAt) {}

    private final ServerLevel level;
    private final MinecraftServer server;
    private final ExpeditionAudienceRoster roster;
    private final AuthoredPhaseTrialHost host;
    private final Map<UUID, Prompt> prompts = new HashMap<>();
    private final Map<UUID, Attachment> attachments = new HashMap<>();
    private Map<UUID, Live> listed = Map.of();
    private boolean closed;
    // Existing historical journal primitive, private to this trial lifetime.
    // Old constructor/lifecycle remains disabled; no persistence or global share.
    private ObservationJournalState notebook;
    private final PersonalNotebookOwner durableNotebook;
    private final Map<UUID,Long> notebookRequestTicks = new HashMap<>();

    public AuthoredTrialConsentCommands(ServerLevel level, UUID trial, int quietTicks,
            AuthoredPhaseObservationProvider.Spec first, AuthoredPhaseObservationProvider.Spec second,
            Predicate<ServerPlayer> eligibleAtSite, BiPredicate<ServerPlayer, Post> access) {
        this(level,trial,quietTicks,first,second,eligibleAtSite,access,false);
    }

    /** Trusted owner opt-in only, scoped to this one disposable trial.
     * No existing lifecycle enables it; never make this a client parameter. */
    public AuthoredTrialConsentCommands(ServerLevel level, UUID trial, int quietTicks,
            AuthoredPhaseObservationProvider.Spec first, AuthoredPhaseObservationProvider.Spec second,
            Predicate<ServerPlayer> eligibleAtSite, BiPredicate<ServerPlayer, Post> access,
            boolean enablePrivateNotebook) {
        this(level,trial,quietTicks,first,second,eligibleAtSite,access,enablePrivateNotebook,null,null);
    }

    /** Explicit owner injection only. The historical lifecycle uses neither
     * notebook; the old optional boolean route remains ephemeral only. */
    public AuthoredTrialConsentCommands(ServerLevel level, UUID trial, int quietTicks,
            AuthoredPhaseObservationProvider.Spec first, AuthoredPhaseObservationProvider.Spec second,
            Predicate<ServerPlayer> eligibleAtSite, BiPredicate<ServerPlayer, Post> access,
            PersonalNotebookOwner durableNotebook) {
        this(level,trial,quietTicks,first,second,eligibleAtSite,access,false,Objects.requireNonNull(durableNotebook),null);
    }
    /** Optional reference-bearing shared experiment; exact author selection,
     * same existing host/route, no reference-less fallback. Disabled at source. */
    public AuthoredTrialConsentCommands(ServerLevel level,UUID trial,int quietTicks,
            AuthoredPhaseObservationProvider.Spec first,AuthoredPhaseObservationProvider.Spec second,
            AuthoredPhaseObservationProvider.Reference reference,Predicate<ServerPlayer> eligibleAtSite,
            BiPredicate<ServerPlayer,Post> access){
        this(level,trial,quietTicks,first,second,eligibleAtSite,access,false,null,Objects.requireNonNull(reference));
    }
    public AuthoredTrialConsentCommands(ServerLevel level,UUID trial,int quietTicks,
            AuthoredPhaseObservationProvider.Spec first,AuthoredPhaseObservationProvider.Spec second,
            AuthoredPhaseObservationProvider.Reference reference,Predicate<ServerPlayer> eligibleAtSite,
            BiPredicate<ServerPlayer,Post> access,PersonalNotebookOwner durableNotebook){
        this(level,trial,quietTicks,first,second,eligibleAtSite,access,false,Objects.requireNonNull(durableNotebook),Objects.requireNonNull(reference));
    }
    private AuthoredTrialConsentCommands(ServerLevel level, UUID trial, int quietTicks,
            AuthoredPhaseObservationProvider.Spec first, AuthoredPhaseObservationProvider.Spec second,
            Predicate<ServerPlayer> eligibleAtSite, BiPredicate<ServerPlayer, Post> access,
            boolean enablePrivateNotebook,PersonalNotebookOwner durableNotebook,AuthoredPhaseObservationProvider.Reference reference) {
        if(reference!=null&&!AuthoredPhaseObservationProvider.referenceEnabled())throw new IllegalStateException("observation reference disabled");
        this.level = Objects.requireNonNull(level);
        server = level.getServer();
        requireThread();
        if (!server.isDedicatedServer() || !server.usesAuthentication() || !server.enforceSecureProfile())
            throw new IllegalStateException("authenticated dedicated server required");
        if(durableNotebook!=null&&(enablePrivateNotebook||!durableNotebook.ownsHost(level,trial)))
            throw new IllegalArgumentException("notebook owner scope refused");
        this.durableNotebook=durableNotebook;
        roster = new ExpeditionAudienceRoster(trial, UUID.randomUUID());
        // Site eligibility and current audience are separate: revocation of the audience
        // does not prevent an otherwise eligible actor from deleting their quarantined data.
        PhaseObservationNativeAdapter.AudienceAuthority audience=(scope, actor) -> scope == level ? current(actor) : Optional.empty();
        host = reference==null?new AuthoredPhaseTrialHost(level, trial, quietTicks, first, second, eligibleAtSite, access,audience)
            :new AuthoredPhaseTrialHost(level, trial, quietTicks, first, second, reference,eligibleAtSite, access,audience);
        notebook = enablePrivateNotebook ? new ObservationJournalState() : null;
    }

    private void requireThread() {
        if (!server.isSameThread()) throw new IllegalStateException("server thread required");
    }

    private boolean live(ServerPlayer p, ServerGamePacketListenerImpl listener) {
        return !closed && server.usesAuthentication() && server.enforceSecureProfile() && server.getLevel(level.dimension()) == level
            && p != null && listener != null && !(p instanceof FakePlayer) && !p.isRemoved() && p.isAlive()
            && p.serverLevel() == level && p.connection == listener && listener.isAcceptingMessages()
            && server.getPlayerList().getPlayer(p.getUUID()) == p;
    }

    private Optional<AudienceStamp> current(ServerPlayer actor) {
        if (actor == null || !live(actor, actor.connection)) return Optional.empty();
        var own = listed.get(actor.getUUID());
        if (own == null || own.player() != actor || !allLive()) return Optional.empty();
        return roster.current(own.member());
    }

    private boolean allLive() {
        for (var entry : listed.values())
            if (!live(entry.player(), entry.listener()) ||
                !entry.member().profileName().equals(entry.player().getGameProfile().getName()))
                return false;
        return true;
    }

    /** Explicit trusted author operation only; identities are resolved in the vanilla PlayerList. */
    public boolean replaceAuthorized(Collection<UUID> complete) {
        requireThread();
        if (closed) return false;
        if (complete == null || complete.size() > ExpeditionAudienceRoster.MAX_DISPLAYED) return revoke();
        var next = new HashMap<UUID, Live>();
        var members = new ArrayList<ExpeditionAudienceRoster.Member>();
        for (UUID id : complete) {
            if (id == null || next.containsKey(id) || next.size() >= ExpeditionAudienceRoster.MAX_DISPLAYED)
                return revoke();
            var actor = server.getPlayerList().getPlayer(id);
            if (actor == null || !live(actor, actor.connection)) return revoke();
            final ExpeditionAudienceRoster.Member member;
            try { member = new ExpeditionAudienceRoster.Member(id, actor.getGameProfile().getName()); }
            catch (IllegalArgumentException invalid) { return revoke(); }
            next.put(id, new Live(member, actor, actor.connection));
            members.add(member);
        }
        // A reconnect or replaced listener never revives a prior exact revision, even if
        // the complete authorized UUID/name set is again identical.
        boolean sameBindings = sameBindings(next);
        if (!sameBindings) {
            for (var old : listed.values()) {
                var replacement = next.get(old.member().id());
                if (replacement != null && (old.player() != replacement.player()
                    || old.listener() != replacement.listener())) {
                    roster.replace(List.of());
                    break;
                }
            }
        }
        if (!roster.replace(members)) return revoke();
        listed = Map.copyOf(next);
        if (!sameBindings) prompts.clear();
        return true;
    }

    private boolean sameBindings(Map<UUID, Live> next) {
        if (next.size() != listed.size()) return false;
        for (var entry : next.entrySet()) {
            var a = entry.getValue();
            var b = listed.get(entry.getKey());
            if (b == null || a.player() != b.player() || a.listener() != b.listener()
                || !a.member().equals(b.member())) return false;
        }
        return true;
    }

    private boolean revoke() {
        roster.replace(List.of());
        listed = Map.of();
        prompts.clear();
        return false;
    }

    private Optional<AuthoredPhaseTrialHost.Session> attachBound(ServerPlayer actor) {
        var c=actor.connection;var id=actor.getUUID();
        if(!attachments.containsKey(id)&&attachments.size()>=AuthoredPhaseTrialHost.MAX_ACTORS)return Optional.empty();
        var session=host.attach(actor);
        if(session.isEmpty()){
            var old=attachments.get(id);
            if(old!=null&&old.player()==actor&&old.listener()==c)departed(actor,c);
            return Optional.empty();
        }
        var old=attachments.get(id);
        if(durableNotebook!=null&&old!=null&&(old.player()!=actor||old.listener()!=c||old.session()!=session.get()))
            durableNotebook.revokeUndo(old.player(),old.listener(),old.session());
        attachments.put(id,new Attachment(actor,c,session.get()));
        return session;
    }

    /** Trusted lifecycle hook, mandatory at actual scope departure/logout/despawn, even within a tick.
     * Exact departing identity and listener must match. A stale detach cannot revoke the replacement.
     */
    public void departed(ServerPlayer actor,ServerGamePacketListenerImpl listener){
        requireThread();
        if(closed||actor==null||listener==null)return;
        UUID id=actor.getUUID();
        var binding=attachments.get(id);
        if(binding!=null&&binding.player()==actor&&binding.listener()==listener){
            attachments.remove(id,binding);
            if(durableNotebook!=null)durableNotebook.revokeUndo(actor,listener,binding.session());
            host.detach(actor,listener,binding.session());
            prompts.remove(id);
            notebookRequestTicks.remove(id);
        }
        var listedMember=listed.get(id);
        if(listedMember!=null&&listedMember.player()==actor&&listedMember.listener()==listener)revoke();
    }

    /** Synchronous first-party lifecycle only: resolve retained exact old listener(s)
     * by object identity, not UUID alone and not the current mutable p.connection.
     * Asynchronous integrations must instead carry and use the exact departing pair.
     */
    void departedTrackedActor(ServerPlayer old){
        requireThread();
        if(closed||old==null)return;
        var attachment=attachments.get(old.getUUID());
        var member=listed.get(old.getUUID());
        if(attachment!=null&&attachment.player()==old)departed(old,attachment.listener());
        if(member!=null&&member.player()==old)departed(old,member.listener());
    }

    /** Opt-in fixed server phase before observe/consent. No auto-regrant on return. */
    public boolean advance() {
        requireThread();
        if (closed) return false;
        for(var a:List.copyOf(attachments.values()))if(!live(a.player(),a.listener()))departed(a.player(),a.listener());
        if (!allLive()) revoke();
        if(durableNotebook!=null)durableNotebook.expireUndo();
        long tick = level.getGameTime();
        prompts.entrySet().removeIf(e -> tick < e.getValue().displayedAt() ||
            tick-e.getValue().displayedAt() > SharedPhaseNotes.OFFER_TTL);
        return host.advance();
    }

    /** Forward only actual NeoForge server events, never synthesize an event from client fields. */
    public boolean observe(PlayerInteractEvent.RightClickBlock event) {
        requireThread();
        if (event == null || event.getLevel() != level || !(event.getEntity() instanceof ServerPlayer actor)
            || current(actor).isEmpty()) return false;
        var session = attachBound(actor);
        if (session.isEmpty()) return false;
        var attempt = host.observe(event, session.get());
        if (attempt.status() == PhaseObservationCoordinator.Status.UNQUALIFIED)
            prompts.remove(actor.getUUID());
        if (attempt.consent().isEmpty()) return false;
        var key = attempt.consent().get();
        prompts.remove(actor.getUUID());
        final Prompt[] prompt = new Prompt[1];
        boolean shown = host.presentOwn(actor, session.get(), key, preview -> {
            var own = listed.get(actor.getUUID());
            if (own == null || !current(actor).filter(preview.audience()::equals).isPresent()) return false;
            var audience = roster.recipients(own.member(), preview.audience());
            if (audience.isEmpty()) return false;
            String names = audience.get().stream().map(ExpeditionAudienceRoster.Member::profileName)
                .collect(Collectors.joining(", "));
            UUID token = UUID.randomUUID();
            actor.sendSystemMessage(Component.literal("Lecture personnelle non partagée : "
                + preview.value() + " (" + (preview.post() == Post.FIRST ? "poste 1" : "poste 2")
                + ", phase " + preview.phase() + "). Destinataires exacts, vous inclus : " + names
                + ".\nPour partager : " + PREFIX + " confirm " + token
                + "\nPour décliner : " + PREFIX + " decline " + token
                + (!notebookEnabled() ? "" : "\nGarder pour vous (sans partager) : " + PREFIX + " garder " + token
                    + "\nCarnet facultatif : " + PREFIX + " carnet")
                + "\nRetrait : " + PREFIX + " withdraw " + preview.phase() + " "
                + (preview.post() == Post.FIRST ? "first" : "second")
                + ". Tout oublier : " + PREFIX + " forget"
                + ". Lire les notes déjà partagées : " + PREFIX + " view"));
            prompt[0] = new Prompt(session.get(), key, token, preview.audience(), level.getGameTime());
            return true;
        });
        if (!shown || prompt[0] == null || prompts.size() >= AuthoredPhaseTrialHost.MAX_ACTORS) {
            host.decline(actor, session.get(), key);
            return false;
        }
        prompts.put(actor.getUUID(), prompt[0]);
        return true;
    }

    /** Called only by an opt-in author registration hook with this server's dispatcher. */
    public void register(CommandDispatcher<CommandSourceStack> dispatcher) {
        requireThread();
        if (closed) throw new IllegalStateException("closed");
        registerRoute(dispatcher, source -> !closed && source.getServer()==server ? this : null);
    }

    /** One stable command node per disposable dispatcher. A closed/missing trial returns zero. */
    static void registerRoute(CommandDispatcher<CommandSourceStack> dispatcher,
            Function<CommandSourceStack,AuthoredTrialConsentCommands> resolver){
        Objects.requireNonNull(dispatcher);
        Objects.requireNonNull(resolver);
        if(dispatcher.getRoot().getChild(COMMAND)!=null)
            throw new IllegalStateException("command already installed");
        dispatcher.register(Commands.literal(COMMAND).then(Commands.argument(ACTION,MessageArgument.message())
            .executes(context -> {
                var target=resolver.apply(context.getSource());
                return target==null?0:target.run(context);
            })));
    }

    private int run(CommandContext<CommandSourceStack> context) {
        requireThread();
        var source = context.getSource();
        var actor = source.getPlayer();
        if (source.getServer() != server || source.getLevel() != level || actor == null
            || source.getEntity()!=actor || !live(actor, actor.connection)) return 0;
        // The vanilla dispatcher already validated the signed MessageArgument.
        // Match its actual sender to the actor: console, functions, unsigned requests
        // and operator /execute as a different player do not become that actor.
        var signed = source.getSigningContext().getArgument(ACTION);
        if (signed == null || !signed.hasSignatureFrom(actor.getUUID())) return 0;
        String line = signed.signedContent();
        if(line==null)return 0;
        // The disabled book route is neutral from the already authenticated
        // outer context: no attach, quota, private read or retirement callback.
        if((line.equals("carnet copier-livre")||line.startsWith("carnet copier-livre "))
            &&(durableNotebook==null||!durableNotebook.bookCopyOffered())){
            try{actor.sendSystemMessage(Component.literal("Copie vers un livre indisponible."));}
            catch(RuntimeException|LinkageError refused){/* No retry. */}
            return 1;
        }
        // A genuine signed own permanent or new edit revokes any old receipt
        // even before attachment/quota/host acceptance; never later restore it.
        if(durableNotebook!=null&&(line.equals("forget")||ERASE_OWN.matcher(line).matches()
            ||REMOVE_UNDO.matcher(line).matches()||KEEP.matcher(line).matches()))
            durableNotebook.revokeOwnEdit(source,line);
        var session = attachBound(actor);
        if (session.isEmpty()) return 0;
        if (notebookEnabled() && notebookCommand(source,actor,session.get(),line)) return 1;
        var view = VIEW.matcher(line);
        if (view.matches()) {
            showShared(actor, session.get(), view.group(1) == null ? 1 : Integer.parseInt(view.group(1)));
            return 1;
        }
        if (line.equals("forget")) {
            if(notebookEnabled()&&!notebookQuota(actor)){respond(actor,Change.REFUSED);return 1;}
            prompts.remove(actor.getUUID());
            var result=host.forgetOwn(actor, session.get());
            // Delete personal history only when the existing host accepted
            // this exact actor/session. Never delete on an authorization failure.
            if(durableNotebook!=null){
                // First share withdrawal remains existing host authority. Only
                // an accepted exact actor/session authorizes private deletion.
                if(result!=Change.CHANGED&&result!=Change.NOT_OPEN&&result!=Change.UNCHANGED){
                    if(attached(actor,session.get()))actor.sendSystemMessage(Component.literal("Retrait des partages non confirmé. Suppression du carnet non tentée."));
                    return 1;
                }
                if(!attached(actor,session.get()))return 1;
                var deletion=durableNotebook.forget(source);
                if(!attached(actor,session.get()))return 1;
                if(deletion.status()==PersonalNotebookOwner.Status.CONFIRMED
                    &&deletion.change()!=ObservationJournalState.Change.REFUSED){
                    actor.sendSystemMessage(Component.literal("Oubli confirmé pour les notes privées et les partages propres de cet essai."));
                }else actor.sendSystemMessage(Component.literal(
                    "Retrait de vos partages pris en compte ; suppression durable de votre carnet non confirmée. Aucun oubli complet annoncé."));
                return 1;
            }
            if(notebook!=null&&(result==Change.CHANGED||result==Change.NOT_OPEN)){
                if(notebook.forget(actor.getUUID())==ObservationJournalState.Change.CHANGED)result=Change.CHANGED;
            }
            respond(actor,result);
            return 1;
        }
        var withdrawal = WITHDRAW.matcher(line);
        if (withdrawal.matches()) {
            try {
                long phase = Long.parseLong(withdrawal.group(1));
                var post = withdrawal.group(2).equals("first") ? Post.FIRST : Post.SECOND;
                // The host invalidates a same-reading pending offer; do not indiscriminately
                // clear a different current offer for this actor.
                respond(actor, host.withdrawOwn(actor, session.get(), phase, post));
            } catch (NumberFormatException invalid) { respond(actor, Change.REFUSED); }
            return 1;
        }
        var reply = REPLY.matcher(line);
        var prompt = prompts.get(actor.getUUID());
        if (!reply.matches() || prompt == null || prompt.session() != session.get()
            || !prompt.challenge().toString().equals(reply.group(2))
            || level.getGameTime() <= prompt.displayedAt()) {
            respond(actor, Change.REFUSED);
            return 1;
        }
        if (reply.group(1).equals("decline")) {
            prompts.remove(actor.getUUID(), prompt);
            host.decline(actor, session.get(), prompt.key());
            actor.sendSystemMessage(Component.literal("Partage décliné."));
            return 1;
        }
        prompts.remove(actor.getUUID(), prompt);
        if (current(actor).filter(prompt.stamp()::equals).isEmpty()) {
            host.decline(actor, session.get(), prompt.key());
            respond(actor, Change.REFUSED);
            return 1;
        }
        var result = host.confirmExplicit(actor, session.get(), prompt.key());
        if (result != Change.CHANGED && result != Change.UNCHANGED)
            host.decline(actor, session.get(), prompt.key());
        respond(actor, result);
        return 1;
    }

    /** Called only after the existing signed command and exact host attach.
     * Bounded, one private-notebook command per actor/server tick. No scan
     * of the whole historical journal and no new broadcast/quest action. */
    private boolean notebookEnabled(){return notebook!=null||durableNotebook!=null;}
    /** Exact retained attachment. Never deliver a private/reconciliation result
     * to a new listener after a trusted synchronous owner callback. */
    private boolean attached(ServerPlayer actor,AuthoredPhaseTrialHost.Session session){
        if(actor==null||session==null)return false;
        var binding=attachments.get(actor.getUUID());
        return binding!=null&&binding.player()==actor&&binding.session()==session&&live(actor,binding.listener())
            &&binding.listener().player==actor&&actor.getGameProfile()!=null&&actor.getUUID().equals(actor.getGameProfile().getId());
    }
    /** The receipt belongs to the exact listener/session captured before
     * the private owner callback, not a later attachment with the same UUID. */
    private boolean sameUndoAttachment(ServerPlayer actor,AuthoredPhaseTrialHost.Session session,
            ServerGamePacketListenerImpl listener,long tick){
        var binding=attachments.get(actor.getUUID());
        return binding!=null&&binding.player()==actor&&binding.listener()==listener&&binding.session()==session
            &&level.getGameTime()==tick&&attached(actor,session)&&level.getGameTime()==tick;
    }
    private boolean notebookQuota(ServerPlayer actor){
        long now=level.getGameTime();UUID id=actor.getUUID();Long prior=notebookRequestTicks.get(id);
        if(now<0||(prior!=null&&now<=prior)||(prior==null&&notebookRequestTicks.size()>=AuthoredPhaseTrialHost.MAX_ACTORS))return false;
        notebookRequestTicks.put(id,now);return true;
    }
    private static ObservationJournalState.Observation reading(Post post,TrialClock.Value value){
        if(post==null||value==null||value==TrialClock.Value.UNKNOWN)return null;
        return switch(post){
            case FIRST -> value==TrialClock.Value.A?ObservationJournalState.Observation.FIRST_A:ObservationJournalState.Observation.FIRST_B;
            case SECOND -> value==TrialClock.Value.A?ObservationJournalState.Observation.SECOND_A:ObservationJournalState.Observation.SECOND_B;
        };
    }
    private static String label(ObservationJournalState.Observation value){
        return switch(value){
            case FIRST_A -> "Poste 1 : lecture A";
            case FIRST_B -> "Poste 1 : lecture B";
            case SECOND_A -> "Poste 2 : lecture A";
            case SECOND_B -> "Poste 2 : lecture B";
        };
    }
    private boolean notebookCommand(CommandSourceStack source,ServerPlayer actor,AuthoredPhaseTrialHost.Session session,String line){
        // Neutral return after absence: this route itself never inspects even
        // a count, phase, private value or presence of current shared notes.
        if(line.equals("reprise")){
            if(!notebookQuota(actor)){respond(actor,Change.REFUSED);return true;}
            if(!attached(actor,session))return true;
            long tick=level.getGameTime();
            MutableComponent menu=Component.literal("Reprise facultative. Rien n'est révélé sans votre choix.");
            appendSuggestion(menu,"Relire mes lectures personnelles (valeurs privées)","carnet perso");
            appendSuggestion(menu,"Sommaire sans valeurs","reprise sommaire");
            appendSuggestion(menu,"Comparaisons à compléter (sans valeurs)","reprise sommaire incompletes");
            appendSuggestion(menu,"Comparaisons ambiguës (sans valeurs)","reprise sommaire ambigues");
            appendSuggestion(menu,"Deux postes documentés (sans valeurs)","reprise sommaire documentees");
            appendSuggestion(menu,"Lire le détail partagé (valeurs et phases)","view");
            menu.append(Component.literal("\nUn clic prépare seulement le texte de la commande ; choisissez ensuite de l'envoyer. "
                +"Vous pouvez aussi repartir sans rien lire. Un nouveau public n'hérite pas automatiquement des partages précédents."));
            if(attached(actor,session)&&level.getGameTime()==tick&&tick>=0)actor.sendSystemMessage(menu);
            return true;
        }
        var recap=RECAP.matcher(line);
        if(recap.matches()){
            if(!notebookQuota(actor)){respond(actor,Change.REFUSED);return true;}
            showRecap(actor,session,RecapSummaryProjection.Filter.fromToken(recap.group(1)),
                recap.group(2)==null?1:Integer.parseInt(recap.group(2)));
            return true;
        }
        var compare=COMPARE.matcher(line);
        if(compare.matches()){
            if(!notebookQuota(actor)){respond(actor,Change.REFUSED);return true;}
            try{
                showPhaseDelta(actor,session,Long.parseLong(compare.group(1)),Long.parseLong(compare.group(2)));
            }catch(NumberFormatException invalid){respond(actor,Change.REFUSED);}
            return true;
        }
        var localMatch=LOCAL_COMPARE.matcher(line);
        if(localMatch.matches()){
            if(!notebookQuota(actor)){if(attached(actor,session))respond(actor,Change.REFUSED);return true;}
            try{
                showSelectedNotebookComparison(source,actor,session,Long.parseLong(localMatch.group(1)));
            }catch(RuntimeException|LinkageError refused){
                if(attached(actor,session))respond(actor,Change.REFUSED);
            }
            return true;
        }
        // A neutral entrance never reads the journal, counts notes, shows
        // private values or announces the presence of other people's shares.
        if(line.equals("carnet")){
            if(!notebookQuota(actor)){respond(actor,Change.REFUSED);return true;}
            actor.sendSystemMessage(Component.literal("Carnet facultatif. Rien ne s'affiche sans votre demande.\n"
                + PREFIX+" carnet perso : relire vos notes uniquement.\n"
                + PREFIX+" reprise : reprendre à votre rythme, sans révélation imposée.\n"
                + PREFIX+" view : consulter les notes volontairement partagées avec le public actuel.\n"
                + PREFIX+" comparer <phase 1> <phase 2> : comparer deux phases choisies dans view.\n"
                + PREFIX+" carnet rapprocher <phase> : croiser vos lectures gardées avec une seule phase choisie dans view ; ce rapprochement peut permettre de déduire certaines lectures.\n"
                + PREFIX+" carnet effacer 1 a : supprimer définitivement votre note du poste 1, lecture A (ou 1 b, 2 a, 2 b), sans annulation.\n"
                + (durableNotebook==null?"":PREFIX+" carnet retirer 1 a 2 b : retirer ensemble les catégories indiquées, dans l’ordre 1 a, 1 b, 2 a, 2 b, sans doublon. Une catégorie absente refuse toute sélection multiple. Le retrait d’une seule note reste possible ; annulation temporaire du dernier retrait confirmé seulement.\n"
                    + PREFIX+" carnet annuler <jeton> : restituer seulement cette sélection antérieure si le carnet et votre session n'ont pas changé ; jeton utilisable une fois, 600 ticks natifs maximum.\n")
                + (durableNotebook!=null&&durableNotebook.bookCopyOffered()?PREFIX+" carnet copier-livre main 1 a 2 b : copier uniquement les catégories choisies dans un livre éditable vierge tenu en main. Toute personne qui le lit pourra conserver la copie ; oublis et retraits du carnet ne la rappelleront pas. Aucun partage automatique.\n":"")
                + PREFIX+" forget : oublier vos notes privées et vos partages.\n"
                + "Une lecture n'est ni une conclusion ni une progression. "
                + (durableNotebook==null?"Le carnet de cet essai n'est pas conservé au redémarrage.":
                  "Le carnet durable ne confirme que les données effectivement vérifiées.")));
            return true;
        }
        if(line.equals("carnet perso")){
            if(!notebookQuota(actor)){respond(actor,Change.REFUSED);return true;}
            int mask;
            if(durableNotebook!=null){
                var result=durableNotebook.read(source);
                if(!attached(actor,session))return true;
                if(result.status()!=PersonalNotebookOwner.Status.CONFIRMED){
                    actor.sendSystemMessage(Component.literal("Lecture du carnet non confirmée. Aucune note affichée."));return true;
                }
                mask=result.bits();
            }else mask=notebook.read(actor.getUUID()).map(ObservationJournalState.Entry::personal).orElse(0);
            StringBuilder body=new StringBuilder("Vos lectures personnelles gardées, sans ordre chronologique ni verdict :");
            int count=0;
            for(var item:ObservationJournalState.Observation.values())if((mask&item.bit)!=0){body.append("\n").append(label(item));count++;}
            if(count==0)body.append("\nAucune note gardée.");
            actor.sendSystemMessage(Component.literal(body.toString()));return true;
        }
        var book=BOOK_OWN.matcher(line);
        if(book.matches()){
            if(durableNotebook==null||!durableNotebook.bookCopyOffered())return true;
            if(!notebookQuota(actor)){if(attached(actor,session))respond(actor,Change.REFUSED);return true;}
            var selected=ObservationJournalState.privateSelection(book.group(1));
            long tick=level.getGameTime();var listener=actor.connection;
            if(!sameUndoAttachment(actor,session,listener,tick))return true;
            if(selected.isEmpty()){
                actor.sendSystemMessage(Component.literal("Copie vers un livre refusée. Aucune copie annoncée."));return true;
            }
            var result=durableNotebook.copySelectedToBook(source,selected.getAsInt(),
                ()->sameUndoAttachment(actor,session,listener,tick));
            // The owner holds busy through success/presentation uncertainty.
            // No fresh callback can invalidate its response or permit a retry.
            if(result==PersonalNotebookOwner.BookResult.COPIED
                ||result==PersonalNotebookOwner.BookResult.PRESENTATION_UNCERTAIN)return true;
            try{
                if(!sameUndoAttachment(actor,session,listener,tick))return true;
                actor.sendSystemMessage(Component.literal(result==PersonalNotebookOwner.BookResult.REFUSED
                    ?"Copie vers un livre refusée ou indisponible. Aucun succès annoncé."
                    :"Copie non confirmée. Vérifiez le livre sans retenter ; aucun retour arrière annoncé."));
            }catch(RuntimeException|LinkageError refused){/* Never retry a response. */}
            return true;
        }
        var removal=REMOVE_UNDO.matcher(line);
        if(removal.matches()){
            if(!notebookQuota(actor)){if(attached(actor,session))respond(actor,Change.REFUSED);return true;}
            if(durableNotebook==null){
                if(attached(actor,session))actor.sendSystemMessage(Component.literal("Retrait avec annulation indisponible dans ce mode. Aucune note modifiée. Le choix effacer reste définitif."));
                return true;
            }
            var selected=ObservationJournalState.privateSelection(removal.group(1));
            if(selected.isEmpty()){if(attached(actor,session))respond(actor,Change.REFUSED);return true;}
            long tick=level.getGameTime();var listener=actor.connection;
            if(!sameUndoAttachment(actor,session,listener,tick))return true;
            var removed=durableNotebook.removeWithUndo(source,selected.getAsInt(),session,()->sameUndoAttachment(actor,session,listener,tick));
            if(!sameUndoAttachment(actor,session,listener,tick)){
                durableNotebook.revokeUndo(actor,listener,session);return true;
            }
            if(removed.result().status()==PersonalNotebookOwner.Status.CONFIRMED
                &&removed.result().change()==ObservationJournalState.Change.CHANGED){
                String body=Integer.bitCount(selected.getAsInt())==1?"Note personnelle retirée ; les éventuels partages restent distincts."
                    :"Sélection personnelle retirée en une seule modification ; les éventuels partages restent distincts.";
                if(removed.offer().isPresent()&&durableNotebook.offerStillCurrent(removed.offer().get(),actor,listener,session,tick))
                    body+="\nAnnulation temporaire de ce seul retrait : "+PREFIX+" carnet annuler "+removed.offer().get().token()
                        +". Jeton utilisable une seule fois, 600 ticks natifs maximum, seulement si le carnet et votre session n'ont pas changé. Aucun retour automatique.";
                else body+="\nAucune annulation temporaire confirmée.";
                if(!sameUndoAttachment(actor,session,listener,tick)){durableNotebook.revokeUndo(actor,listener,session);return true;}
                try{actor.sendSystemMessage(Component.literal(body));}
                catch(RuntimeException|LinkageError refused){durableNotebook.revokeUndo(actor,listener,session);}
            }else respondDurable(actor,removed.result(),false);
            return true;
        }
        var undo=UNDO_OWN.matcher(line);
        if(undo.matches()){
            if(!notebookQuota(actor)){if(attached(actor,session))respond(actor,Change.REFUSED);return true;}
            if(durableNotebook==null){
                if(attached(actor,session))actor.sendSystemMessage(Component.literal("Annulation temporaire indisponible dans ce mode. Aucune note modifiée."));
                return true;
            }
            long tick=level.getGameTime();var listener=actor.connection;
            if(!sameUndoAttachment(actor,session,listener,tick))return true;
            var result=durableNotebook.undo(source,UUID.fromString(undo.group(1)),session,
                ()->sameUndoAttachment(actor,session,listener,tick));
            if(!sameUndoAttachment(actor,session,listener,tick))return true;
            actor.sendSystemMessage(Component.literal(result.status()==PersonalNotebookOwner.Status.CONFIRMED
                &&result.change()==ObservationJournalState.Change.CHANGED
                ?"Votre sélection personnelle antérieure a été restaurée. Ce n'est pas une nouvelle observation ni un partage."
                :"Annulation non confirmée. Aucun rétablissement annoncé ; le jeton peut être expiré, utilisé ou invalidé."));
            return true;
        }
        var erase=ERASE_OWN.matcher(line);
        if(erase.matches()){
            if(!notebookQuota(actor)){respond(actor,Change.REFUSED);return true;}
            var item=reading(erase.group(1).equals("1")?Post.FIRST:Post.SECOND,
                erase.group(2).equals("a")?TrialClock.Value.A:TrialClock.Value.B);
            if(durableNotebook!=null){
                var result=durableNotebook.erase(source,item);
                if(attached(actor,session))respondDurable(actor,result,false);
            }else respondNotebook(actor,notebook.erasePrivate(actor.getUUID(),item),false);
            return true;
        }
        var keep=KEEP.matcher(line);
        if(!keep.matches())return false;
        if(!notebookQuota(actor)){respond(actor,Change.REFUSED);return true;}
        var prompt=prompts.get(actor.getUUID());long now=level.getGameTime();
        if(prompt==null||prompt.session()!=session||!prompt.challenge().toString().equals(keep.group(1))
            ||now<=prompt.displayedAt()||now-prompt.displayedAt()>SharedPhaseNotes.OFFER_TTL
            ||current(actor).filter(prompt.stamp()::equals).isEmpty()){
            respond(actor,Change.REFUSED);return true;
        }
        // Re-use the exact existing own preview revalidation. A contested,
        // expired, replaced, foreign or unqualified offer cannot be kept.
        // Presentation is actually performed to the authenticated actor; its
        // return value never comes from client data. No publish/confirm call.
        final ObservationJournalState.Observation[] selected={null};
        boolean shown=host.presentOwn(actor,session,prompt.key(),preview->{
            if(!preview.audience().equals(prompt.stamp())||current(actor).filter(prompt.stamp()::equals).isEmpty())return false;
            var item=reading(preview.post(),preview.value());if(item==null)return false;
            actor.sendSystemMessage(Component.literal("Lecture personnelle sélectionnée : "+label(item)+". Aucun partage demandé."));
            selected[0]=item;return true;
        });
        if(!shown||selected[0]==null||prompts.get(actor.getUUID())!=prompt||current(actor).filter(prompt.stamp()::equals).isEmpty()){
            respond(actor,Change.REFUSED);return true;
        }
        // Same actor, same preview, same scope. Retain the share challenge so
        // an independent later affirmative command may still publish it.
        if(durableNotebook!=null){
            var result=durableNotebook.keepValidated(source,line,selected[0],()->{
                if(!sameNotebookPrompt(actor,session,prompt,now))return false;
                // The exact own reading was already presented above to the same
                // actor. Reaffirm that actual presentation against the host's
                // native pending key, value and audience; no new player message
                // and no new observation/share/history mutation here.
                boolean valid=host.presentOwn(actor,session,prompt.key(),preview->
                    sameNotebookPrompt(actor,session,prompt,now)
                    &&preview.audience().equals(prompt.stamp())
                    &&reading(preview.post(),preview.value())==selected[0]);
                return valid&&sameNotebookPrompt(actor,session,prompt,now);
            });
            if(attached(actor,session))respondDurable(actor,result,true);
        }else respondNotebook(actor,notebook.record(actor.getUUID(),selected[0]),true);
        return true;
    }
    private boolean sameNotebookPrompt(ServerPlayer actor,AuthoredPhaseTrialHost.Session session,Prompt prompt,long tick){
        long t=level.getGameTime();
        return attached(actor,session)&&prompts.get(actor.getUUID())==prompt&&t==tick&&t>prompt.displayedAt()
            &&t-prompt.displayedAt()<=SharedPhaseNotes.OFFER_TTL&&current(actor).filter(prompt.stamp()::equals).isPresent();
    }
    private static void respondDurable(ServerPlayer actor,PersonalNotebookOwner.Result result,boolean keep){
        if(result.status()!=PersonalNotebookOwner.Status.CONFIRMED){
            actor.sendSystemMessage(Component.literal("Modification du carnet durable non confirmée. Aucun changement annoncé."));
            return;
        }
        respondNotebook(actor,result.change(),keep);
    }
    private static void respondNotebook(ServerPlayer actor,ObservationJournalState.Change result,boolean keep){
        String message=switch(result){
            case CHANGED -> keep?"Note gardée pour vous uniquement.":"Note personnelle retirée ; les éventuels partages restent distincts.";
            case UNCHANGED -> keep?"Cette note est déjà dans votre carnet privé.":"Aucun changement de votre carnet privé.";
            case NOT_OPEN -> "Aucune note personnelle concernée.";
            case REFUSED -> "Demande non appliquée. Vos notes précédentes restent intactes.";
        };
        actor.sendSystemMessage(Component.literal(message));
    }

    /** Status-only projection on the current audience's lane; no private
     * diary, history, values, names or global facts read by this summary. */
    private Optional<List<RecapSummaryProjection.Line>> recapSnapshot(ServerPlayer actor,
            AuthoredPhaseTrialHost.Session session,AudienceStamp stamp,long tick){
        if(tick<0||level.getGameTime()!=tick||!attached(actor,session)
            ||current(actor).filter(stamp::equals).isEmpty())return Optional.empty();
        var projected=host.sharedForCurrentAudience(actor,session);
        if(!attached(actor,session)||level.getGameTime()!=tick
            ||current(actor).filter(stamp::equals).isEmpty()||projected.isEmpty())return Optional.empty();
        return RecapSummaryProjection.capture(projected.get());
    }

    /** Suggest only: no automatic execution or disclosure. Server routes
     * still require a separately submitted signed request. The literal
     * command also remains visible for clients without clickable chat. */
    private static void appendSuggestion(MutableComponent body,String label,String arguments){
        String command=PREFIX+" "+arguments;
        body.append(Component.literal("\n["+label+"] "+command)
            .withStyle(style->style.withClickEvent(new ClickEvent(ClickEvent.Action.SUGGEST_COMMAND,command))));
    }

    /** Explicit filtered or historical unfiltered local summary. Validate the
     * entire status projection again after rendering and before presenting. */
    private void showRecap(ServerPlayer actor,AuthoredPhaseTrialHost.Session session,
            RecapSummaryProjection.Filter filter,int page){
        if(!attached(actor,session))return;
        if(filter==null||page<1||page>RecapSummaryProjection.MAX_PAGES){
            actor.sendSystemMessage(Component.literal("Page ou filtre hors limites."));return;
        }
        long tick=level.getGameTime();
        var before=current(actor);
        if(tick<0||before.isEmpty()){respond(actor,Change.REFUSED);return;}
        var first=recapSnapshot(actor,session,before.get(),tick);
        if(first.isEmpty()){if(attached(actor,session))respond(actor,Change.REFUSED);return;}
        var chosen=RecapSummaryProjection.page(first.get(),filter,page);
        if(chosen.isEmpty()){if(attached(actor,session))respond(actor,Change.REFUSED);return;}
        var selection=chosen.get();
        final MutableComponent result;
        if(selection.lines().isEmpty()){
            result=Component.literal((filter==RecapSummaryProjection.Filter.ALL
                ? (page==1?"Aucune comparaison volontairement partagée avec ce public.":"Aucune comparaison sur cette page.")
                : "Aucune comparaison correspondant à ce filtre sur cette page du public actuel.")
                +" Cela ne prouve aucune absence. Vous pouvez changer votre choix ou repartir sans lire.");
        }else{
            result=Component.literal("Sommaire du public actuel : "+filter.label()
                +". États des lectures partagées, sans leurs valeurs. Ordre des phases locales uniquement.");
            for(var row:selection.lines()){
                String state=switch(row.comparison()){
                    case INCOMPLETE -> "incomplet : au moins un poste sans lecture partagée ; inconnu, non absent";
                    case AMBIGUOUS -> "ambigu : lectures partagées divergentes ; conclusion ouverte";
                    case TWO_POSTS_SAME_PHASE -> "deux postes documentés dans la même phase ; pas de simultanéité ni de causalité prouvée";
                };
                result.append(Component.literal("\nPhase "+row.phase()+" | "+state));
                var chosenPhase=RecapSummaryProjection.chosenPhaseArguments(selection,row);
                if(chosenPhase.isEmpty())return;
                appendSuggestion(result,"Rapprocher cette phase avec mon carnet (déductions possibles)",chosenPhase.get());
            }
            result.append(Component.literal("\nFaits : état des lectures effectivement partagées. Une hypothèse, un indice futur ou une solution ne sont pas déduits."));
        }
        // Keep the selected filter on both directions. A stale suggestion
        // selects the new current projection, not a prior audience snapshot.
        if(page>1)appendSuggestion(result,"Page précédente",RecapSummaryProjection.recapArguments(filter,page-1).orElseThrow());
        if(selection.hasNext())appendSuggestion(result,"Page suivante",RecapSummaryProjection.recapArguments(filter,page+1).orElseThrow());
        appendSuggestion(result,"Changer de filtre / retour neutre","reprise");
        appendSuggestion(result,"Lire le détail partagé (valeurs et phases)","view");
        result.append(Component.literal("\nLes clics préparent seulement une commande à envoyer volontairement. "
            +"Toute nouvelle demande relit le public actuel ; aucune suggestion ne conserve un ancien droit."));
        // A withdrawal/addition may change the summary even at the same
        // audience revision. Recheck all status lines including page/filter
        // membership. If only a value changes and phase/status remain identical,
        // this status-only result is unchanged by construction.
        var after=recapSnapshot(actor,session,before.get(),tick);
        if(!attached(actor,session)||level.getGameTime()!=tick)return;
        if(after.isEmpty()||!first.get().equals(after.get())||!before.equals(current(actor))){
            if(attached(actor,session))respond(actor,Change.REFUSED);return;
        }
        if(!attached(actor,session)||level.getGameTime()!=tick)return;
        actor.sendSystemMessage(result);
    }

    /** Reuse the current authorized phase list; never request an arbitrary
     * historical phase or any private row of another actor. The exact row
     * and stamp must still be current after every private-store/read callback.
     * A same-tick withdrawal of a shared value invalidates the selected row
     * even if the audience itself did not change. */
    private Optional<SharedPhaseNotes.View> selectedSharedPhase(ServerPlayer actor,
            AuthoredPhaseTrialHost.Session session,AudienceStamp stamp,long phase,long tick){
        if(phase<0||tick<0||level.getGameTime()!=tick||!attached(actor,session)
            ||current(actor).filter(stamp::equals).isEmpty())return Optional.empty();
        var projected=host.sharedForCurrentAudience(actor,session);
        if(!attached(actor,session)||level.getGameTime()!=tick
            ||current(actor).filter(stamp::equals).isEmpty()||projected.isEmpty()
            ||projected.get().size()>SharedPhaseNotes.MAX_SHARED_KEYS)return Optional.empty();
        SharedPhaseNotes.View found=null;
        long previous=-1;
        for(var row:projected.get()){
            if(row==null||row.phase()<=previous)return Optional.empty();
            previous=row.phase();
            if(row.phase()==phase)found=row;
        }
        return Optional.ofNullable(found);
    }

    /** Voluntary signed personal comparison, not a reconstruction of past
     * participation: the existing private notebook has no phase or time.
     * No additional value is displayed, no broadcast or storage mutation. */
    private void showSelectedNotebookComparison(CommandSourceStack source,ServerPlayer actor,
            AuthoredPhaseTrialHost.Session session,long phase){
        if(!attached(actor,session))return;
        var before=current(actor);
        long now=level.getGameTime();
        if(before.isEmpty()||phase<0||now<0){respond(actor,Change.REFUSED);return;}
        var stamp=before.get();
        var first=selectedSharedPhase(actor,session,stamp,phase,now);
        if(first.isEmpty()){if(attached(actor,session))respond(actor,Change.REFUSED);return;}
        var row=first.get();
        java.util.function.BooleanSupplier stillSelected=()->
            selectedSharedPhase(actor,session,stamp,phase,now).filter(row::equals).isPresent();
        final int mask;
        if(durableNotebook!=null){
            var own=durableNotebook.readForSelectedPhase(source,phase,stillSelected);
            if(!attached(actor,session))return;
            if(own.status()!=PersonalNotebookOwner.Status.CONFIRMED){
                respond(actor,Change.REFUSED);return;
            }
            mask=own.bits();
        }else{
            // Same exact ephemeral journal and own entry, revalidated after
            // the trusted current-audience read. No fallback from durable.
            var journal=notebook;
            if(journal==null){respond(actor,Change.REFUSED);return;}
            mask=journal.read(actor.getUUID()).map(ObservationJournalState.Entry::personal).orElse(0);
            if(!stillSelected.getAsBoolean()||!attached(actor,session)||notebook!=journal
                ||mask!=journal.read(actor.getUUID()).map(ObservationJournalState.Entry::personal).orElse(0)){
                if(attached(actor,session))respond(actor,Change.REFUSED);return;
            }
        }
        String result="RAPPROCHEMENT PERSONNEL — phase locale choisie "+phase
            +"\nPoste 1 : "+localOverlap(mask,ObservationJournalState.Observation.FIRST_A,
                ObservationJournalState.Observation.FIRST_B,row.first())
            +"\nPoste 2 : "+localOverlap(mask,ObservationJournalState.Observation.SECOND_A,
                ObservationJournalState.Observation.SECOND_B,row.second())
            +"\nVotre carnet ne date pas vos lectures ; un rapprochement ne prouve ni présence dans cette phase, ni même mesure, ni cause. "
            +"Une lecture non gardée ne signifie pas que vous ne l'avez jamais observée. "
            +"Vous pouvez poursuivre vos propres observations ou demander volontairement le détail partagé via "+PREFIX+" view. Aucun partage ni changement de note.";
        // No callback between the pure rendering and final exact attachment/
        // audience/tick check. The durable owner checked the row after its last
        // storage read; both owner callbacks must be serialized on this lane.
        if(!attached(actor,session)||level.getGameTime()!=now||!before.equals(current(actor)))return;
        actor.sendSystemMessage(Component.literal(result));
    }

    private static String localOverlap(int mask,ObservationJournalState.Observation a,
            ObservationJournalState.Observation b,Set<TrialClock.Value> shared){
        if(shared.isEmpty())return "aucune lecture volontairement partagée pour ce poste ; inconnu, non absent";
        boolean savedA=(mask&a.bit)!=0,savedB=(mask&b.bit)!=0;
        if(!savedA&&!savedB)return "aucune lecture gardée dans votre carnet pour ce poste";
        int matching=(savedA&&shared.contains(TrialClock.Value.A)?1:0)
            +(savedB&&shared.contains(TrialClock.Value.B)?1:0);
        return matching==0?"aucune catégorie partagée ne figure dans vos lectures gardées":
            matching==shared.size()?"toutes les catégories partagées figurent dans vos lectures gardées":
            "une partie des catégories partagées figure dans vos lectures gardées";
    }

    /** Cross-phase material comparison for two player-chosen local phases.
     * Only the same current-audience projection used by view; no own notebook,
     * frame, hidden value, timing, global fact, or persisted hypothesis read. */
    private void showPhaseDelta(ServerPlayer actor,AuthoredPhaseTrialHost.Session session,long first,long second){
        if(!attached(actor,session))return;
        if(first<0||second<0||first==second){respond(actor,Change.REFUSED);return;}
        var before=current(actor);
        if(before.isEmpty()){respond(actor,Change.REFUSED);return;}
        var projected=host.sharedForCurrentAudience(actor,session);
        if(!attached(actor,session))return;
        if(projected.isEmpty()||!before.equals(current(actor))
            ||projected.get().size()>SharedPhaseNotes.MAX_SHARED_KEYS){respond(actor,Change.REFUSED);return;}
        SharedPhaseNotes.View a=null,b=null;
        long previous=-1;
        for(var row:projected.get()){
            if(row==null||row.phase()<=previous){respond(actor,Change.REFUSED);return;}
            previous=row.phase();
            if(row.phase()==first)a=row;
            if(row.phase()==second)b=row;
        }
        // No arbitrary phase lookup or disclosure beyond the exact authorized list.
        // Missing and invalid pair produce the same fixed refusal.
        if(a==null||b==null){respond(actor,Change.REFUSED);return;}
        String result="COMPARAISON — Deux phases locales choisies"
            +"\nPoste 1 : "+phaseDelta(a.first(),b.first())
            +"\nPoste 2 : "+phaseDelta(a.second(),b.second())
            +"\nLes rapprochements concernent les lectures partagées, pas la chronologie du monde ni une preuve de cause."
            +"\nSi vous souhaitez poursuivre : formulez une prédiction pour chaque poste, ne changez qu'une condition d'un dispositif prévu pour l'expérience"
            +", observez à nouveau les deux postes (ensemble ou chacun à son tour), puis partagez si vous le souhaitez."
            +" Ne touchez pas aux vestiges. Une répétition peut contredire votre hypothèse ; aucun résultat n'est présumé.";
        if(!attached(actor,session))return;
        if(!before.equals(current(actor))){respond(actor,Change.REFUSED);return;}
        actor.sendSystemMessage(Component.literal(result));
    }

    private static String phaseDelta(java.util.Set<TrialClock.Value> a,java.util.Set<TrialClock.Value> b){
        if(a.size()!=1||b.size()!=1)return "indéterminé : lecture manquante ou divergente";
        return a.equals(b)?"même lecture partagée":"lectures partagées différentes";
    }

    /** No private frame. This projection includes only voluntary shares of the CURRENT audience. */
    private void showShared(ServerPlayer actor, AuthoredPhaseTrialHost.Session session, int page) {
        var before = current(actor);
        if (before.isEmpty()) { respond(actor, Change.REFUSED); return; }
        var projected = host.sharedForCurrentAudience(actor, session);
        if (projected.isEmpty() || !before.equals(current(actor))) {
            respond(actor, Change.REFUSED); return;
        }
        var rows = projected.get();
        int start = (page-1)*PAGE_SIZE;
        if (start >= rows.size()) {
            actor.sendSystemMessage(Component.literal(page == 1
                ? "Aucune note volontairement partagée dans ce public."
                : "Aucune note sur cette page."));
            return;
        }
        StringBuilder text = new StringBuilder("Notes volontaires de votre public actuel :");
        int end = Math.min(start+PAGE_SIZE, rows.size());
        for (var entry : rows.subList(start,end)) {
            text.append("\nPhase ").append(entry.phase())
                .append(" | poste 1 : ").append(values(entry.first()))
                .append(" | poste 2 : ").append(values(entry.second()));
        }
        if (end < rows.size()) text.append("\nSuite : ").append(PREFIX).append(" view ").append(page+1);
        actor.sendSystemMessage(Component.literal(text.toString()));
    }

    private static String values(java.util.Set<TrialClock.Value> values) {
        return values.isEmpty() ? "aucune note" : values.stream().sorted(Comparator.naturalOrder())
            .map(Enum::name).collect(Collectors.joining(", "));
    }

    private static void respond(ServerPlayer actor, Change result) {
        actor.sendSystemMessage(Component.literal(switch (result) {
            case CHANGED, UNCHANGED -> "Demande prise en compte.";
            case NOT_OPEN -> "Aucune note personnelle concernée.";
            case REFUSED, EXPIRED, CAPACITY -> "Demande non appliquée. Refaites la démarche si nécessaire.";
        }));
    }

    @Override public void close() {
        requireThread();
        if (closed) return;
        revoke();
        closed = true;
        if(durableNotebook!=null)for(var binding:attachments.values())
            durableNotebook.revokeUndo(binding.player(),binding.listener(),binding.session());
        attachments.clear();
        notebookRequestTicks.clear();
        notebook=null; // ephemeral historical journal, no persistence claim
        host.close();
    }
}
