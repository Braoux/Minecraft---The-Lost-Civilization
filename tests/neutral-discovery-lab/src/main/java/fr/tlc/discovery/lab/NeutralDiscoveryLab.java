package fr.tlc.discovery.lab;

import fr.tlc.expedition.core.AuthoredPhaseObservationProvider;
import fr.tlc.expedition.core.AuthoredTrialLabLifecycle;
import fr.tlc.expedition.core.TrialClock;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.Tag;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.ServerGamePacketListenerImpl;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.level.GameType;
import net.minecraft.world.Difficulty;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.neoforge.common.util.FakePlayer;
import net.neoforged.neoforge.event.RegisterCommandsEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.event.level.LevelEvent;
import net.neoforged.neoforge.event.server.ServerStoppingEvent;
import net.neoforged.neoforge.event.tick.LevelTickEvent;
import java.util.*;

/** Inert until a separately reviewed disposable bootstrap calls enable and forwards real events.
 * No global subscriber, arbitrary commands, production authority, world writes, or canonical data. */
public final class NeutralDiscoveryLab {
    private static final ResourceLocation RECAP = ResourceLocation.parse("tlc_recap_fixture:world");
    private static final int CAP=4;
    private static final long TTL=1200;
    public record Cells(BlockPos join, BlockPos propose, BlockPos agree, BlockPos leave,
                        BlockPos a, BlockPos b, BlockPos publicConfirm, BlockPos publicRead) {
        public Cells {
            join=Objects.requireNonNull(join).immutable();propose=Objects.requireNonNull(propose).immutable();agree=Objects.requireNonNull(agree).immutable();leave=Objects.requireNonNull(leave).immutable();
            a=Objects.requireNonNull(a).immutable();b=Objects.requireNonNull(b).immutable();publicConfirm=Objects.requireNonNull(publicConfirm).immutable();publicRead=Objects.requireNonNull(publicRead).immutable();
            if(Set.of(join,propose,agree,leave,a,b,publicConfirm,publicRead).size()!=8)throw new IllegalArgumentException("fixture");
        }
        public List<BlockPos> all(){return List.of(join,propose,agree,leave,a,b,publicConfirm,publicRead);}
    }
    private record Bound(ServerPlayer player, ServerGamePacketListenerImpl listener) {}
    private record Proposal(AuthoredTrialLabLifecycle.Agreement ticket, List<Bound> group, Set<UUID> accepted,long at) {}
    private record PublicOffer(Bound actor,TrialClock.Post post,TrialClock.Value exact,long at) {}
    private final AuthoredTrialLabLifecycle lifecycle=new AuthoredTrialLabLifecycle();
    private ServerLevel level;
    private MinecraftServer server;
    private Cells cells;
    private AuthoredPhaseObservationProvider provider;
    private final Map<UUID,Bound> requested=new LinkedHashMap<>();
    private final Map<UUID,PublicOffer> offers=new HashMap<>();
    private Proposal proposal;
    private boolean closed;
    public void registerCommands(RegisterCommandsEvent event){lifecycle.registerCommands(event);}
    public void enable(ServerLevel scope,Cells fixture){
        if(level!=null||closed||!scope.getServer().isSameThread()||!scope.getServer().isDedicatedServer()||
           !scope.getServer().usesAuthentication()||!scope.getServer().enforceSecureProfile())throw new IllegalStateException("isolated authenticated lab required");
        level=Objects.requireNonNull(scope);server=scope.getServer();cells=Objects.requireNonNull(fixture);
        if(!fixtureIntact())throw new IllegalStateException("neutral fixture absent");
        var first=spec(cells.a());var second=spec(cells.b());
        provider=new AuthoredPhaseObservationProvider(level,first,second,this::liveAtSite,(p,post)->liveAtSite(p));
        lifecycle.enable(level,UUID.randomUUID(),2,first,second,this::liveAtSite,(p,post)->liveAtSite(p));
    }
    private AuthoredPhaseObservationProvider.Spec spec(BlockPos p){
        return new AuthoredPhaseObservationProvider.Spec(p,Direction.SOUTH,Blocks.IRON_BLOCK.defaultBlockState(),
          Blocks.GOLD_BLOCK.defaultBlockState(),Blocks.STONE.defaultBlockState(),5.0);
    }
    private boolean liveAtSite(ServerPlayer p){
        if(level==null||closed||!server.isSameThread()||!server.usesAuthentication()||!server.enforceSecureProfile()||
           !server.getPlayerList().isUsingWhitelist()||server.getPlayerList().getOps().getUserList().length!=0||
           server.getDefaultGameType()!=GameType.ADVENTURE||level.getDifficulty()!=Difficulty.PEACEFUL||
           p==null||p instanceof FakePlayer||p.isRemoved()||!p.isAlive()||p.isSpectator()||p.gameMode.getGameModeForPlayer()!=GameType.ADVENTURE||
           !server.getPlayerList().isWhiteListed(p.getGameProfile())||p.serverLevel()!=level||
           p.connection==null||!p.connection.isAcceptingMessages()||server.getPlayerList().getPlayer(p.getUUID())!=p)return false;
        // Finite neutral lab envelope; no chunk access or identity supplied by client.
        return cells.all().stream().anyMatch(pos->p.position().distanceToSqr(net.minecraft.world.phys.Vec3.atCenterOf(pos))<=256);
    }
    private boolean live(Bound b){return b!=null&&liveAtSite(b.player())&&b.player().connection==b.listener();}
    private Bound binding(ServerPlayer p){return liveAtSite(p)?new Bound(p,p.connection):null;}
    private BlockState read(BlockPos p){
        var chunk=level.getChunkSource().getChunkNow(p.getX()>>4,p.getZ()>>4);
        return chunk==null?null:chunk.getBlockState(p);
    }
    private boolean fixtureIntact(){
        if(level==null||cells==null)return false;
        return read(cells.join())==Blocks.EMERALD_BLOCK.defaultBlockState()&&read(cells.propose())==Blocks.LAPIS_BLOCK.defaultBlockState()
         &&read(cells.agree())==Blocks.DIAMOND_BLOCK.defaultBlockState()&&read(cells.leave())==Blocks.REDSTONE_BLOCK.defaultBlockState()
         &&read(cells.a())==Blocks.IRON_BLOCK.defaultBlockState()&&read(cells.b())==Blocks.GOLD_BLOCK.defaultBlockState()
         &&read(cells.publicConfirm())==Blocks.COPPER_BLOCK.defaultBlockState()&&read(cells.publicRead())==Blocks.BOOKSHELF.defaultBlockState();
    }
    private void say(ServerPlayer p,String text){p.sendSystemMessage(Component.literal(text));}
    private void resetAudience(){proposal=null;if(server!=null&&!closed)lifecycle.emptyAudience(server);}
    private List<Bound> exactGroup(){
        if(requested.isEmpty()||requested.size()>CAP||requested.values().stream().anyMatch(b->!live(b)))return List.of();
        return requested.values().stream().sorted(Comparator.comparing(b->b.player().getUUID())).toList();
    }
    private static List<AuthoredTrialLabLifecycle.ModeratedAdmission> admissions(List<Bound> group){
        return group.stream().map(b->new AuthoredTrialLabLifecycle.ModeratedAdmission(b.player(),b.listener())).toList();
    }
    private void propose(ServerPlayer actor){
        var group=exactGroup();
        if(group.isEmpty()||group.stream().noneMatch(b->b.player()==actor)){say(actor,"Demandez d'abord à rejoindre le groupe.");return;}
        resetAudience();
        var ticket=lifecycle.beginAgreement(server,admissions(group));
        proposal=new Proposal(ticket,group,new HashSet<>(),level.getGameTime());
        String names=String.join(", ",group.stream().map(b->b.player().getGameProfile().getName()).toList());
        for(var b:group)say(b.player(),"Groupe proposé : "+names+". Si vous acceptez ce public exact, cliquez le bloc diamant. Sinon, sortez via le bloc rouge.");
    }
    private void agree(ServerPlayer actor){
        var p=proposal;var group=exactGroup();long now=level.getGameTime();
        if(p==null||now<=p.at()||now-p.at()>TTL||!group.equals(p.group())||p.group().stream().noneMatch(b->b.player()==actor)){
            say(actor,"Accord absent, expiré ou groupe modifié. Reproposez.");return;
        }
        p.accepted().add(actor.getUUID());
        if(p.accepted().size()!=p.group().size()){say(actor,"Accord reçu; il manque des réponses.");return;}
        proposal=null;
        if(!lifecycle.replaceAgreed(server,p.ticket(),admissions(group))){resetAudience();say(actor,"Groupe refusé.");return;}
        for(var b:group)say(b.player(),"Groupe accepté. Observez les deux blocs et suivez les invitations de partage privées.");
    }
    public void rightClick(PlayerInteractEvent.RightClickBlock event){
        if(level==null||closed||event.getLevel()!=level||event.isCanceled()||event.getHand()!=InteractionHand.MAIN_HAND||
           !(event.getEntity() instanceof ServerPlayer actor)||!liveAtSite(actor)||!fixtureIntact())return;
        var pos=event.getPos();var hit=event.getHitVec();
        if(!cells.all().contains(pos)||hit==null||!hit.getBlockPos().equals(pos)||actor.getEyePosition().distanceToSqr(net.minecraft.world.phys.Vec3.atCenterOf(pos))>36)return;
        if(pos.equals(cells.join())){
            if(!requested.containsKey(actor.getUUID())&&requested.size()>=CAP){say(actor,"Groupe complet.");return;}
            var b=binding(actor);if(b==null)return;var old=requested.put(actor.getUUID(),b);
            if(!Objects.equals(old,b))resetAudience();
            say(actor,"Demande de rejoindre enregistrée. Cliquez le bloc bleu pour proposer le groupe exact.");
        } else if(pos.equals(cells.propose()))propose(actor);
        else if(pos.equals(cells.agree()))agree(actor);
        else if(pos.equals(cells.leave())){
            var own=requested.get(actor.getUUID());offers.remove(actor.getUUID());
            if(own!=null&&own.player()==actor&&own.listener()==actor.connection){requested.remove(actor.getUUID(),own);resetAudience();say(actor,"Groupe retiré; aucun partage réactivé.");}
            else say(actor,"Aucune demande de groupe à retirer.");
        } else if(pos.equals(cells.a())||pos.equals(cells.b())){
            // Existing real main-hand callback provides private preview; no auto-publication.
            lifecycle.rightClick(event);
            // Separate neutral recap observation: not private notes, no actor persisted.
            var post=pos.equals(cells.a())?TrialClock.Post.FIRST:TrialClock.Post.SECOND;
            var value=provider.localMeasurement(level,actor,post,level.getGameTime());
            var expected=post==TrialClock.Post.FIRST?TrialClock.Value.A:TrialClock.Value.B;
            if(hit.getDirection()==Direction.SOUTH&&value.filter(expected::equals).isPresent()){
                if(!offers.containsKey(actor.getUUID())&&offers.size()>=CAP){say(actor,"Banc complet.");return;}
                PublicOffer previous=offers.get(actor.getUUID());
                if(previous!=null&&(!live(previous.actor())||previous.actor().player()!=actor||previous.post()!=post||previous.exact()!=expected)){
                    offers.remove(actor.getUUID(),previous);
                    say(actor,"Ancienne offre publique annulée. Cliquez de nouveau le poste pour proposer explicitement le fait "+expected+". Aucun fait nouveau n’a été proposé.");
                    return;
                }
                var own=binding(actor);if(own==null)return;
                offers.put(actor.getUUID(),new PublicOffer(own,post,expected,level.getGameTime()));
                say(actor,"Offre publique : fait fictif "+expected+" uniquement. Le bloc cuivre à la base publie ce fait "+expected+" à tous les visiteurs du banc, y compris après redémarrage. Ne cliquez pas si vous préférez garder "+expected+" non publié. Aucun nom ni note privée conservé.");
            }
        }else if(pos.equals(cells.publicConfirm()))publish(actor);
        else if(pos.equals(cells.publicRead()))readPublic(actor);
    }
    /** Existing #103 public fixture storage schema, distinct from private phase notes.
     * Byte flags only; no actor, coordinates, pending consent, or private reading persisted. */
    private static CompoundTag checkedRoot(MinecraftServer server){
        var tag=server.getCommandStorage().get(RECAP).copy();
        if(tag.isEmpty())return tag;
        if(!tag.getAllKeys().equals(Set.of("facts"))||!tag.contains("facts",Tag.TAG_COMPOUND))throw new IllegalStateException("recap schema");
        var facts=tag.getCompound("facts");
        if(!facts.contains("schema",Tag.TAG_BYTE)||facts.getByte("schema")!=1)throw new IllegalStateException("recap version");
        for(String key:facts.getAllKeys())if(!Set.of("schema","a","b").contains(key)||!facts.contains(key,Tag.TAG_BYTE)||facts.getByte(key)!=1)throw new IllegalStateException("recap field");
        return tag;
    }
    /** Read-only bootstrap gate. New trial may not inherit pre-existing public facts. */
    static void preflightRecap(MinecraftServer server, boolean resumed){
        if(!server.isSameThread())throw new IllegalStateException("recap thread");
        var root=checkedRoot(server);
        if(!resumed&&!root.isEmpty())throw new IllegalStateException("recap not fresh");
    }
    private void publish(ServerPlayer actor){
        var offer=offers.remove(actor.getUUID());long now=level.getGameTime();
        if(offer==null||!live(offer.actor())||offer.actor().player()!=actor||now<=offer.at()||now-offer.at()>TTL){say(actor,"Offre publique absente ou expirée.");return;}
        TrialClock.Value exact=offer.post()==TrialClock.Post.FIRST?TrialClock.Value.A:TrialClock.Value.B;
        if(offer.exact()!=exact){say(actor,"Offre publique incohérente; rien publié.");return;}
        var key=offer.post()==TrialClock.Post.FIRST?"a":"b";
        var pos=offer.post()==TrialClock.Post.FIRST?cells.a():cells.b();
        var expected=offer.post()==TrialClock.Post.FIRST?Blocks.IRON_BLOCK.defaultBlockState():Blocks.GOLD_BLOCK.defaultBlockState();
        if(read(pos)!=expected||!fixtureIntact()){say(actor,"Observation modifiée; rien publié.");return;}
        final CompoundTag root;
        try{root=checkedRoot(server);}catch(IllegalStateException bad){say(actor,"Carnet indisponible; aucune écriture.");return;}
        var facts=root.getCompound("facts");
        if(!facts.contains(key)){facts.putByte("schema",(byte)1);facts.putByte(key,(byte)1);root.put("facts",facts);server.getCommandStorage().set(RECAP,root);}
        say(actor,"Fait fictif public "+exact+" enregistré; aucune progression.");
    }
    private void readPublic(ServerPlayer actor){
        try{
            var f=checkedRoot(server).getCompound("facts");
            say(actor,"Carnet public neutre : "+(f.getByte("a")==1?"A observé; ":"A non publié; ")+(f.getByte("b")==1?"B observé.":"B non publié."));
        }catch(IllegalStateException bad){say(actor,"Carnet indisponible.");}
    }
    public void afterLevelTick(LevelTickEvent.Post event){
        if(level==null||closed||event.getLevel()!=level)return;
        if(!fixtureIntact()){requested.clear();offers.clear();resetAudience();return;}
        if(requested.entrySet().removeIf(e->!live(e.getValue())))resetAudience();
        long now=level.getGameTime();
        offers.entrySet().removeIf(e->!live(e.getValue().actor())||now<e.getValue().at()||now-e.getValue().at()>TTL);
        if(proposal!=null&&(now<proposal.at()||now-proposal.at()>TTL))resetAudience();
        lifecycle.afterLevelTick(event);
    }
    private void departed(ServerPlayer actor){
        if(actor==null||closed)return;
        var old=requested.get(actor.getUUID());if(old!=null&&old.player()==actor){requested.remove(actor.getUUID(),old);resetAudience();}
        var offer=offers.get(actor.getUUID());if(offer!=null&&offer.actor().player()==actor)offers.remove(actor.getUUID(),offer);
    }
    public void logout(PlayerEvent.PlayerLoggedOutEvent e){if(level!=null&&e.getEntity() instanceof ServerPlayer p&&p.getServer()==server){departed(p);lifecycle.logout(e);}}
    public void dimensionChanged(PlayerEvent.PlayerChangedDimensionEvent e){if(level!=null&&e.getFrom().equals(level.dimension())&&e.getEntity() instanceof ServerPlayer p&&p.getServer()==server){departed(p);lifecycle.dimensionChanged(e);}}
    public void cloned(PlayerEvent.Clone e){if(level!=null&&e.getOriginal() instanceof ServerPlayer p&&p.getServer()==server){departed(p);lifecycle.cloned(e);}}
    public void unloaded(LevelEvent.Unload e){if(level!=null&&e.getLevel()==level){lifecycle.unloaded(e);closeLocal();}}
    public void stopping(ServerStoppingEvent e){if(server!=null&&e.getServer()==server){lifecycle.stopping(e);closeLocal();}}
    private void closeLocal(){closed=true;requested.clear();offers.clear();proposal=null;}
}
