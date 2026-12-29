package fr.tlc.expedition.core;

import java.io.IOException;
import java.util.Objects;
import java.util.List;
import java.util.Optional;
import java.util.OptionalInt;
import java.util.UUID;
import java.util.function.Predicate;
import java.util.function.BooleanSupplier;
import java.util.regex.Pattern;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.Filterable;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.WritableBookItem;
import net.minecraft.world.item.component.WritableBookContent;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.inventory.InventoryMenu;
import net.neoforged.neoforge.common.util.FakePlayer;
import fr.tlc.expedition.core.ObservationJournalState.Change;
import fr.tlc.expedition.core.ObservationJournalState.Observation;
import fr.tlc.expedition.core.PersonalNotebookSavedData.Expected;
import fr.tlc.expedition.core.PersonalNotebookSavedData.Scope;

/** Inactive owner-side command bridge. Not a command registration, storage
 * implementation, or new journal. A trusted host supplies the exact world and
 * the independent durable authority. No uncommitted candidate is displayed. */
public final class PersonalNotebookOwner {
    private static final boolean PRIVATE_BOOK_ACTIVE=false;
    private static final String ARGUMENT="tlc_consent_action";
    private static final Pattern KEEP=Pattern.compile("garder [a-f0-9-]{36}");
    private static final Pattern PRIVATE_EDIT=Pattern.compile("carnet (?:effacer [12] [ab]|retirer [12] [ab](?: [12] [ab]){0,3})");
    static final long UNDO_TICKS=600;
    /** One temporary receipt per owner, not persisted or a second journal. */
    record UndoOffer(UUID token){
        UndoOffer{Objects.requireNonNull(token);}
        @Override public String toString(){return "UndoOffer[redacted]";}
    }
    record ReversibleRemoval(Result result,Optional<UndoOffer> offer){
        ReversibleRemoval{
            Objects.requireNonNull(result);Objects.requireNonNull(offer);
            if(offer.isPresent()&&(result.status()!=Status.CONFIRMED||result.change()!=Change.CHANGED))
                throw new IllegalArgumentException("undo offer");
        }
        @Override public String toString(){return "ReversibleRemoval[redacted]";}
    }
    private static final class UndoRequest {
        final AuthoredPhaseTrialHost.Session session;
        final int mask;
        UndoOffer offer;
        UndoRequest(AuthoredPhaseTrialHost.Session session,int mask){this.session=Objects.requireNonNull(session);this.mask=mask;}
    }
    private record Undo(Bound actor,AuthoredPhaseTrialHost.Session session,UUID token,
                        int removedBits,int afterBits,Expected after,long issuedTick){
        private Undo{
            if(removedBits<1||removedBits>15||afterBits<0||afterBits>15||(removedBits&afterBits)!=0)
                throw new IllegalArgumentException("undo selection");
        }
        @Override public String toString(){return "Undo[redacted]";}
    }
    private record Committed(Result result,PersonalNotebookSavedData data){
        @Override public String toString(){return "Committed[redacted]";}
    }

    /** Trusted server-owned, local storage contract, not implemented by SavedData
     * alone. Calls are bounded, serialized against other writers; a returned
     * settled witness means pending transactions have been reconciled and no
     * earlier in-flight mutation can publish afterwards. Its authority must
     * survive restore of the accessed data file, not derive from that file.
     * Implementations must verify paths, owners, compressed/decompressed bounds,
     * and force durable data + authoritative witness before reporting settled.
     */
    public interface Authority {
        Expected settled(Scope exactScope)throws IOException;
        /** Fresh committed bytes, strict load(expected), never the dirty
         * candidate object, mutable cache, provisional file or fallback copy. */
        PersonalNotebookSavedData reopen(Expected exactExpected)throws IOException;
        /** CAS under exclusive authority, exact predecessor and immutable next
         * snapshot. Return or exception is not evidence; both are reconciled. */
        void commit(Expected exactPrior,PersonalNotebookSavedData next)throws IOException;
    }
    public enum Status { CONFIRMED, REFUSED, UNCERTAIN }
    public record Read(Status status,int bits){
        public Read{if(status==null||bits<0||bits>15||(status!=Status.CONFIRMED&&bits!=0))throw new IllegalArgumentException();}
    }
    public record Result(Status status,Change change){
        public Result{if(status==null||change==null||(status!=Status.CONFIRMED&&change!=Change.REFUSED))throw new IllegalArgumentException();}
    }
    private record Bound(ServerPlayer player,net.minecraft.server.network.ServerGamePacketListenerImpl connection){
        @Override public String toString(){return "Bound[redacted]";}
    }
    private final ServerLevel level;
    private final MinecraftServer server;
    private final Thread lane;
    private final Scope scope;
    private final Authority authority;
    private final Predicate<ServerPlayer> eligibleAtSite;
    // A witness fence, not a second store of private observations.
    private Expected seen;
    private Undo undo;
    // Monotonic transient invalidation fence, including during callbacks before an offer exists.
    private long undoEpoch;
    private boolean blocked,busy,bookUncertain;

    /** Trusted owner chooses a stable scoped catalogue/trial and exact live
     * ServerLevel. No auto-provisioning or selection by a client. */
    public PersonalNotebookOwner(ServerLevel level,Scope scope,Authority authority,Predicate<ServerPlayer> eligibleAtSite){
        this.level=Objects.requireNonNull(level);this.server=level.getServer();this.lane=Thread.currentThread();
        this.scope=Objects.requireNonNull(scope);this.authority=Objects.requireNonNull(authority);
        this.eligibleAtSite=Objects.requireNonNull(eligibleAtSite);
        if(!server.isSameThread()||!server.isDedicatedServer()||!server.usesAuthentication()
            ||!server.enforceSecureProfile()||server.getLevel(level.dimension())!=level)
            throw new IllegalStateException("private notebook owner scope refused");
    }
    /** Exact scope of the owner injected into a trusted command host. */
    boolean ownsHost(ServerLevel exactLevel,UUID trial){
        return globalLive()&&exactLevel==level&&scope.trial().equals(trial);
    }
    // Observed global invalidation is terminal on the captured owner lane.
    // Off-lane callers do not clear state or inspect native world identity.
    private boolean globalLive(){
        if(Thread.currentThread()!=lane||blocked)return false;
        try{
            if(!server.isSameThread()||!server.isDedicatedServer()||!server.usesAuthentication()
                ||!server.enforceSecureProfile()||level.getServer()!=server||server.getLevel(level.dimension())!=level){
                blocked=true;undo=null;return false;
            }
            return true;
        }catch(RuntimeException|LinkageError refused){blocked=true;undo=null;return false;}
    }
    private boolean baseLive(Bound b){
        if(b==null||!globalLive())return false;
        ServerPlayer p=b.player();
        return p!=null&&b.connection()!=null&&!(p instanceof FakePlayer)&&!p.isRemoved()&&p.isAlive()&&!p.isSpectator()
            &&p.serverLevel()==level&&p.connection==b.connection()&&b.connection().player==p
            &&b.connection().isAcceptingMessages()&&p.getGameProfile()!=null
            &&p.getUUID().equals(p.getGameProfile().getId())
            &&server.getPlayerList().getPlayer(p.getUUID())==p;
    }
    // A trusted eligibility callback may itself invalidate an attachment.
    private boolean live(Bound b){return baseLive(b)&&eligibleAtSite.test(b.player())&&baseLive(b);}
    private Bound bound(CommandSourceStack src,String required){
        if(src==null||!globalLive()||src.getServer()!=server||src.getLevel()!=level)return null;
        var p=src.getPlayer();if(p==null||src.getEntity()!=p)return null;
        var msg=src.getSigningContext().getArgument(ARGUMENT);
        if(msg==null||!msg.hasSignatureFrom(p.getUUID())||!required.equals(msg.signedContent()))return null;
        var b=new Bound(p,p.connection);return live(b)?b:null;
    }
    private PersonalNotebookSavedData load(Expected witness)throws IOException{
        if(witness==null||!scope.equals(witness.scope()))throw new IOException("notebook authority refused");
        if(seen!=null&&(witness.revision()<seen.revision()||
            (witness.revision()==seen.revision()&&!witness.equals(seen))))throw new IOException("notebook authority refused");
        var data=authority.reopen(witness);
        if(data==null||data.isDirty()||!witness.equals(data.expected()))throw new IOException("notebook authority refused");
        // Re-read independent settled witness after loading exact bytes. If another
        // commit intervened, refuse this response instead of reporting stale data.
        if(!witness.equals(authority.settled(scope)))throw new IOException("notebook authority refused");
        if(undo!=null&&!undo.after().equals(witness))undo=null;
        seen=witness;return data;
    }
    private PersonalNotebookSavedData current()throws IOException{return load(authority.settled(scope));}
    private static Result refused(){return new Result(Status.REFUSED,Change.REFUSED);}
    private Result uncertain(){blocked=true;undo=null;return new Result(Status.UNCERTAIN,Change.REFUSED);}
    private void bumpUndoEpoch(){
        if(undoEpoch==Long.MAX_VALUE){blocked=true;undo=null;throw new IllegalStateException("undo epoch exhausted");}
        undoEpoch++;
    }

    /** Authenticated private read only. The caller displays bits solely on
     * CONFIRMED; no implicit empty notebook on authority errors. */
    public Read read(CommandSourceStack src){
        return readBound(src,"carnet perso",()->true);
    }
    /** Optional existing command host only: one specifically chosen local
     * phase; exact signed intent and the host's live current-audience fence.
     * The notebook itself remains phase-free. The fence is synchronous,
     * nonmutating (except existing attachment retirement on refusal),
     * nonreentrant and checks the exact authorized projected row. */
    Read readForSelectedPhase(CommandSourceStack src,long phase,BooleanSupplier stillCurrent){
        if(phase<0||stillCurrent==null)return new Read(Status.REFUSED,0);
        return readBound(src,"carnet rapprocher "+phase,stillCurrent);
    }
    private Read readBound(CommandSourceStack src,String exactAction,BooleanSupplier fence){
        if(Thread.currentThread()!=lane)return new Read(Status.REFUSED,0);
        if(!globalLive())return new Read(blocked?Status.UNCERTAIN:Status.REFUSED,0);
        if(busy||blocked)return new Read(blocked?Status.UNCERTAIN:Status.REFUSED,0);
        busy=true;
        try{
            Bound b=bound(src,exactAction);
            if(b==null||!fence.getAsBoolean()||!baseLive(b))return new Read(Status.REFUSED,0);
            var data=current();OptionalInt value=data.personal(b.player().getUUID());
            // Current private committed witness was independently reread by
            // current(); check the selected shared row after this I/O and
            // trusted eligibility callback, not just before it.
            return live(b)&&fence.getAsBoolean()&&baseLive(b)
                ?new Read(Status.CONFIRMED,value.orElse(0)):new Read(Status.REFUSED,0);
        }catch(IOException|RuntimeException|LinkageError refused){
            blocked=true;undo=null;return new Read(Status.UNCERTAIN,0);
        }finally{busy=false;}
    }

    enum BookResult { COPIED, REFUSED, UNCERTAIN, PRESENTATION_UNCERTAIN }
    boolean bookCopyOffered(){return PRIVATE_BOOK_ACTIVE&&Thread.currentThread()==lane&&!blocked&&!bookUncertain
        &&authority instanceof PosixNotebookAuthority;}
    /** Attachment check before/after eligibility. The exact host callback
     * must not change eligibility; the host holds both current facts on the
     * same owner lane through the native effect and response. */
    private boolean bookCurrent(Bound actor,BooleanSupplier stillCurrent){
        return baseLive(actor)&&stillCurrent.getAsBoolean()&&live(actor)
            &&stillCurrent.getAsBoolean()&&baseLive(actor);
    }
    private record BookSlot(Inventory inventory,int index,ItemStack original){
        @Override public String toString(){return "BookSlot[redacted]";}
    }
    private static boolean stockBookType(ItemStack stack){
        if(stack==null||stack.getClass()!=ItemStack.class||stack.isEmpty()||stack.getCount()!=1
            ||stack.getItem()!=Items.WRITABLE_BOOK||stack.getItem().getClass()!=WritableBookItem.class)return false;
        var key=ResourceLocation.withDefaultNamespace("writable_book");
        return key.equals(BuiltInRegistries.ITEM.getKey(stack.getItem()))
            &&BuiltInRegistries.ITEM.get(key)==stack.getItem()&&stack.getEntityRepresentation()==null&&stack.getPopTime()==0;
    }
    /** Only the exact native, single, unmodified empty stock book. Refuse
     * even an empty edited/customized item, not an attempt to sanitize it. */
    private static boolean emptyStockBook(ItemStack stack){
        return stockBookType(stack)&&stack.isComponentsPatchEmpty()
            &&stack.get(DataComponents.WRITABLE_BOOK_CONTENT)==WritableBookContent.EMPTY;
    }
    private static boolean bookInventoryLive(ServerPlayer p,Inventory inventory,int index){
        return inventory!=null&&inventory.getClass()==Inventory.class&&inventory.player==p&&p.getInventory()==inventory
            &&index>=0&&index<9&&inventory.selected==index&&inventory.getContainerSize()==41
            &&p.containerMenu==p.inventoryMenu&&p.inventoryMenu.getClass()==InventoryMenu.class
            &&p.inventoryMenu.getCarried().isEmpty();
    }
    private static BookSlot bookSlot(ServerPlayer p){
        var inventory=p.getInventory();int index=inventory.selected;
        if(!bookInventoryLive(p,inventory,index))return null;
        var item=inventory.getItem(index);
        return emptyStockBook(item)&&p.getMainHandItem()==item?new BookSlot(inventory,index,item):null;
    }
    private static boolean heldBook(ServerPlayer p,BookSlot slot,ItemStack exact){
        return bookInventoryLive(p,slot.inventory(),slot.index())
            &&slot.inventory().getItem(slot.index())==exact&&p.getMainHandItem()==exact;
    }
    private static boolean writtenStockBook(ItemStack item,WritableBookContent exact){
        return stockBookType(item)&&item.getComponentsPatch().size()==1&&item.get(DataComponents.WRITABLE_BOOK_CONTENT)==exact;
    }
    /** Only a fully locked current private revision may be copied into an
     * explicitly selected player's own empty book. Copy-on-write by slot
     * replacement: NEVER edit the original ItemStack (aliases stay unchanged).
     * Program remains disabled even on the optional durable command overlay.
     * No write to the notebook or share table, no item granting/recovery.
     * Future host's eligibility and attachment callbacks must be synchronous,
     * read-only except retirement on refusal, nonreentrant, and may not open
     * storage/locks or schedule work while this lease is held. The attachment
     * callback must not change eligibility, which must stay independently
     * current through native slot replacement and response; enabling requires
     * real host proof of this contract. The successful response is emitted
     * while busy is still held; any observed presentation loss is sticky. */
    BookResult copySelectedToBook(CommandSourceStack src,int selected,BooleanSupplier stillCurrent){
        if(!PRIVATE_BOOK_ACTIVE||Thread.currentThread()!=lane||busy||bookUncertain
            ||!globalLive()||stillCurrent==null||!(authority instanceof PosixNotebookAuthority posix))return BookResult.REFUSED;
        var text=ObservationJournalState.privateSelectionText(selected);
        if(text.isEmpty())return BookResult.REFUSED;
        busy=true;
        final boolean[] attempted={false};
        boolean presentation=false;
        final ItemStack[] written={null};
        final WritableBookContent[] writtenContent={null};
        try{
            var actor=bound(src,"carnet copier-livre main "+text.get());
            if(actor==null||!bookCurrent(actor,stillCurrent))return BookResult.REFUSED;
            var slot=bookSlot(actor.player());
            if(slot==null)return BookResult.REFUSED;
            boolean copied=posix.withSettledPersonal(scope,actor.player().getUUID(),(witness,bits)->{
                if(witness==null||!scope.equals(witness.scope())||(seen!=null&&(witness.revision()<seen.revision()
                    ||(witness.revision()==seen.revision()&&!witness.equals(seen)))))throw new IOException("notebook authority refused");
                if(undo!=null&&!undo.after().equals(witness))undo=null;
                seen=witness;
                var page=ObservationJournalState.privateBookPage(bits,selected);
                if(page.isEmpty()||!bookCurrent(actor,stillCurrent)
                    ||!heldBook(actor.player(),slot,slot.original())||!emptyStockBook(slot.original()))return false;
                var replacement=new ItemStack(Items.WRITABLE_BOOK);
                if(!emptyStockBook(replacement)||replacement==slot.original())return false;
                var content=new WritableBookContent(List.of(Filterable.passThrough(page.get())));
                replacement.set(DataComponents.WRITABLE_BOOK_CONTENT,content);
                if(!writtenStockBook(replacement,content))return false;
                // Last callback before the effect. All remaining operations
                // are bounded native lane/slot checks and one slot replacement.
                if(!bookCurrent(actor,stillCurrent)
                    ||!heldBook(actor.player(),slot,slot.original())||!emptyStockBook(slot.original())||!baseLive(actor))return false;
                written[0]=replacement;writtenContent[0]=content;
                attempted[0]=true;
                slot.inventory().setItem(slot.index(),replacement);
                slot.inventory().setChanged();
                if(!baseLive(actor)||!heldBook(actor.player(),slot,replacement)||!writtenStockBook(replacement,content))
                    throw new IOException("book copy uncertain");
                return true;
            });
            if(!copied){if(attempted[0]){bookUncertain=true;return BookResult.UNCERTAIN;}return BookResult.REFUSED;}
            // No second native mutation or retry when current display authority
            // or exact written slot is lost after the write; effect may already be visible.
            presentation=true;
            if(!attempted[0]||written[0]==null||writtenContent[0]==null||!bookCurrent(actor,stillCurrent)
                ||!heldBook(actor.player(),slot,written[0])||!writtenStockBook(written[0],writtenContent[0])||!baseLive(actor)){
                bookUncertain=true;return BookResult.PRESENTATION_UNCERTAIN;
            }
            // No later overlay callback on success; reentry during final
            // checks or send cannot start another copy while busy is held.
            actor.player().sendSystemMessage(Component.literal("Sélection copiée dans votre livre éditable. Toute personne à qui vous le montrez pourra la lire ; oublis et retraits du carnet ne rappelleront pas cette copie."));
            if(!bookCurrent(actor,stillCurrent)||!heldBook(actor.player(),slot,written[0])
                ||!writtenStockBook(written[0],writtenContent[0])||!baseLive(actor)){
                bookUncertain=true;return BookResult.PRESENTATION_UNCERTAIN;
            }
            return BookResult.COPIED;
        }catch(IOException|RuntimeException|LinkageError refused){
            if(attempted[0])bookUncertain=true;
            blocked=true;undo=null;
            return presentation?BookResult.PRESENTATION_UNCERTAIN:BookResult.UNCERTAIN;
        }finally{busy=false;}
    }

    /** Called ONLY by the existing host after the exact challenge, fresh native
     * personal preview, session/audience and TTL were revalidated. The selected
     * reading is server evidence, never parsed from the signed client content.
     * This method checks the signed action again but cannot itself produce an
     * observation, so do not register it as a new independent command. */
    /** The optional command overlay supplies a fresh native challenge fence.
     * Evaluated after trusted storage callbacks and before any CAS. */
    Result keepValidated(CommandSourceStack src,String exactAction,Observation nativeReading,BooleanSupplier stillCurrent){
        if(exactAction==null||!KEEP.matcher(exactAction).matches()||nativeReading==null||stillCurrent==null)return refused();
        return mutate(src,exactAction,nativeReading,0,stillCurrent);
    }
    private static String editAction(String verb,Observation observation){
        if(observation==null)return null;
        return "carnet "+verb+" "+switch(observation){
            case FIRST_A -> "1 a";case FIRST_B -> "1 b";case SECOND_A -> "2 a";case SECOND_B -> "2 b";
        };
    }
    public Result erase(CommandSourceStack src,Observation observation){
        String action=editAction("effacer",observation);if(action==null)return refused();
        revokeOwnEdit(src,action);
        return mutate(src,action,observation,1,()->true);
    }
    /** Explicit temporary reversibility only. Historical effacer/forget remain
     * permanent and never acquire an undo receipt. Existing host passes exact
     * attachment/session/tick checks on all trusted owner callbacks. */
    ReversibleRemoval removeWithUndo(CommandSourceStack src,int mask,
            AuthoredPhaseTrialHost.Session session,BooleanSupplier stillCurrent){
        var selected=ObservationJournalState.privateSelectionText(mask);
        if(selected.isEmpty()||session==null||stillCurrent==null)return new ReversibleRemoval(refused(),Optional.empty());
        String action="carnet retirer "+selected.get();
        revokeOwnEdit(src,action);
        var request=new UndoRequest(session,mask);
        var result=mutate(src,action,null,3,stillCurrent,request);
        return new ReversibleRemoval(result,Optional.ofNullable(request.offer));
    }
    /** Private part only. Existing host must ALSO forget its own current and
     * quarantined phase shares before reporting combined deletion success. */
    public Result forget(CommandSourceStack src){revokeOwnEdit(src,"forget");return mutate(src,"forget",null,2,()->true);}

    /** A genuine signed own edit/permanent forget invalidates its current
     * receipt even if attachment, quota, eligibility or storage later refuses.
     * No ownership is inferred for an unrelated sender. Called before attach
     * by the existing host; doesn't read or modify durable data. */
    void revokeOwnEdit(CommandSourceStack src,String action){
        if(Thread.currentThread()!=lane)return;
        try{
            if(!globalLive()||src==null||action==null||src.getServer()!=server||src.getLevel()!=level
                ||(!action.equals("forget")&&!PRIVATE_EDIT.matcher(action).matches()&&!KEEP.matcher(action).matches()))return;
            var actor=src.getPlayer();if(actor==null||src.getEntity()!=actor)return;
            var msg=src.getSigningContext().getArgument(ARGUMENT);
            if(msg!=null&&msg.hasSignatureFrom(actor.getUUID())&&action.equals(msg.signedContent())){
                boolean own=undo!=null&&undo.actor().player()==actor;
                // Exact own revocation does not require eligibility and may
                // erase a stale receipt even if that actor can no longer read.
                // A different actor only suppresses an issuance in progress
                // when their own session identity is currently live.
                if(own||baseLive(new Bound(actor,actor.connection))){
                    bumpUndoEpoch();if(own)undo=null;
                }
            }
        }catch(RuntimeException|LinkageError refused){blocked=true;undo=null;}
    }
    /** Exact attachment departure, not UUID-only revocation. No callback. */
    void revokeUndo(ServerPlayer player,net.minecraft.server.network.ServerGamePacketListenerImpl listener,
            AuthoredPhaseTrialHost.Session session){
        if(Thread.currentThread()!=lane)return;
        try{
            boolean exact=undo!=null&&undo.actor().player()==player&&undo.actor().connection()==listener&&undo.session()==session;
            // An observed departure while a callback is in progress must not
            // let an offer under construction resurrect on later reattachment.
            if(exact){undo=null;bumpUndoEpoch();}else if(busy)bumpUndoEpoch();
        }catch(RuntimeException refused){blocked=true;undo=null;}
    }
    /** Re-check the actual newly issued offer immediately before its private
     * presentation. No new store read and no independent authority grant. */
    boolean offerStillCurrent(UndoOffer offer,ServerPlayer player,net.minecraft.server.network.ServerGamePacketListenerImpl listener,
            AuthoredPhaseTrialHost.Session session,long tick){
        if(Thread.currentThread()!=lane||undo==null||offer==null||!globalLive())return false;
        try{
            var candidate=undo;
            return candidate.token().equals(offer.token())&&candidate.actor().player()==player&&candidate.actor().connection()==listener
                &&candidate.session()==session&&candidate.issuedTick()==tick&&level.getGameTime()==tick&&baseLive(candidate.actor())
                &&undo==candidate&&level.getGameTime()==tick;
        }catch(RuntimeException|LinkageError refused){blocked=true;undo=null;return false;}
    }
    void expireUndo(){
        if(Thread.currentThread()!=lane||undo==null||!globalLive())return;
        try{long now=level.getGameTime();if(now<undo.issuedTick()||now-undo.issuedTick()>UNDO_TICKS)undo=null;}
        catch(RuntimeException|LinkageError refused){blocked=true;undo=null;}
    }

    /** One use, full post-erasure revision/digest, same personal bit mask,
     * exact live bound actor/attachment. Restore ONLY the exact selection proven
     * previously retained and erased by the confirmed mutation. No new native
     * observation, implicit restoration, phase/share or ledger effect. */
    Result undo(CommandSourceStack src,UUID token,AuthoredPhaseTrialHost.Session session,BooleanSupplier stillCurrent){
        if(Thread.currentThread()!=lane)return refused();
        final long entryEpoch=undoEpoch;final Undo ticket=undo;
        if(!globalLive())return blocked?new Result(Status.UNCERTAIN,Change.REFUSED):refused();
        if(busy||ticket==null||undo!=ticket||undoEpoch!=entryEpoch||token==null||session==null||stillCurrent==null)return refused();
        busy=true;
        try{
            if(!ticket.token().equals(token)||ticket.session()!=session||src==null||src.getServer()!=server||src.getLevel()!=level)return refused();
            var actor=src.getPlayer();String action="carnet annuler "+token;
            if(actor==null||actor!=ticket.actor().player()||src.getEntity()!=actor)return refused();
            var signed=src.getSigningContext().getArgument(ARGUMENT);
            if(signed==null||!signed.hasSignatureFrom(actor.getUUID())||!action.equals(signed.signedContent()))return refused();
            // The native source/signature getters may observe revocation via
            // a trusted callback. Never burn a retired local copy under a
            // later epoch, even if its old token/session still matches.
            if(undo!=ticket||undoEpoch!=entryEpoch)return refused();
            // Burn the exact accepted ticket before eligibility/storage/fence
            // callbacks, and before any possible CAS. Never retry this ticket.
            undo=null;
            bumpUndoEpoch();long consumedEpoch=undoEpoch;
            long tick=level.getGameTime();
            if(tick<=ticket.issuedTick()||tick-ticket.issuedTick()>UNDO_TICKS)return refused();
            var b=bound(src,action);
            if(b==null||b.player()!=ticket.actor().player()||b.connection()!=ticket.actor().connection()
                ||!stillCurrent.getAsBoolean()||!baseLive(b)||level.getGameTime()!=tick||undoEpoch!=consumedEpoch)return refused();
            var old=current();int personal=old.personal(actor.getUUID()).orElse(0);
            int bit=ticket.removedBits();
            if(!old.expected().equals(ticket.after())||personal!=ticket.afterBits()||(personal&bit)!=0)return refused();
            if(!live(b)||!stillCurrent.getAsBoolean()||!baseLive(b)||level.getGameTime()!=tick||undoEpoch!=consumedEpoch)return refused();
            var proposal=old.restoreSelection(actor.getUUID(),bit);
            if(proposal.change()!=Change.CHANGED||proposal.candidate().personal(actor.getUUID()).orElse(0)!=(personal|bit))return refused();
            // Same sole CAS/reconciliation as all other private mutations.
            return commit(b,old,proposal,()->undoEpoch==consumedEpoch&&level.getGameTime()==tick&&stillCurrent.getAsBoolean()&&undoEpoch==consumedEpoch).result();
        }catch(IOException|RuntimeException|LinkageError possibleCommit){return uncertain();}
        finally{busy=false;}
    }

    private Result mutate(CommandSourceStack src,String action,Observation observation,int kind,BooleanSupplier fence){
        return mutate(src,action,observation,kind,fence,null);
    }
    private Result mutate(CommandSourceStack src,String action,Observation observation,int kind,BooleanSupplier fence,UndoRequest request){
        if(Thread.currentThread()!=lane)return refused();
        final long entryEpoch=undoEpoch;
        if(!globalLive())return blocked?new Result(Status.UNCERTAIN,Change.REFUSED):refused();
        if(busy)return refused();
        busy=true;
        try{
            Bound b=bound(src,action);if(b==null)return refused();
            boolean issueAllowed=request!=null&&entryEpoch==undoEpoch;
            // Any authenticated eligible private edit attempt ends the prior
            // last-removal sequence. Another actor's commit never gets undone.
            undo=null;bumpUndoEpoch();long issueEpoch=undoEpoch;
            if(request!=null&&(!fence.getAsBoolean()||!baseLive(b)))return refused();
            var old=current();if(!live(b)||!fence.getAsBoolean()||!baseLive(b))return refused();
            UUID actor=b.player().getUUID();
            var proposal=switch(kind){
                case 0 ->old.keep(actor,observation);case 1 ->old.erase(actor,observation);case 2 ->old.forget(actor);
                case 3 ->old.eraseSelection(actor,Objects.requireNonNull(request).mask);
                default ->throw new IllegalArgumentException();
            };
            int before=0,after=0;UUID token=null;long issued=-1;
            if(request!=null&&proposal.change()==Change.CHANGED){
                if(kind!=3||request.mask<1||request.mask>15)return refused();
                before=old.personal(actor).orElse(0);after=proposal.candidate().personal(actor).orElse(0);
                if((before&request.mask)!=request.mask||(before&~request.mask)!=after)return uncertain();
                if(issueAllowed&&undoEpoch==issueEpoch){
                    issued=level.getGameTime();if(issued<0||!fence.getAsBoolean()||!baseLive(b))return refused();
                    token=UUID.randomUUID(); // generated before any CAS, never exposed before confirmation
                }
            }
            var committed=commit(b,old,proposal,fence);
            if(request!=null&&token!=null&&undoEpoch==issueEpoch&&committed.result().status()==Status.CONFIRMED
                &&committed.result().change()==Change.CHANGED&&committed.data()!=null&&level.getGameTime()==issued&&undoEpoch==issueEpoch){
                if(committed.data().personal(actor).orElse(0)!=after)return uncertain();
                undo=new Undo(b,request.session,token,request.mask,after,committed.data().expected(),issued);
                request.offer=new UndoOffer(token);
            }
            return committed.result();
        }catch(IOException|RuntimeException|LinkageError possibleCommit){return uncertain();}
        finally{busy=false;}
    }
    private static Committed outcome(Result result){return new Committed(result,null);}
    /** Existing reconciliation semantics shared by ordinary edit and undo.
     * Return the reopened exact committed snapshot only on confirmed change;
     * no candidate, stale witness or uncommitted state is displayed. */
    private Committed commit(Bound b,PersonalNotebookSavedData old,PersonalNotebookSavedData.Mutation proposal,BooleanSupplier fence)throws IOException{
        if(proposal.change()==Change.REFUSED)return outcome(refused());
        if(proposal.change()!=Change.CHANGED)
            return outcome(live(b)&&fence.getAsBoolean()&&baseLive(b)?new Result(Status.CONFIRMED,proposal.change()):refused());
        var next=proposal.candidate();Expected prior=old.expected(),wanted=next.expected();
        if(!next.isDirty()||!scope.equals(wanted.scope())||wanted.revision()!=prior.revision()+1)return outcome(uncertain());
        if(!live(b)||!fence.getAsBoolean()||!baseLive(b))return outcome(refused());
        boolean returned=false;
        try{authority.commit(prior,next);returned=true;}
        catch(IOException|RuntimeException|LinkageError possibleCommit){/* reconcile, do not retry */}
        Expected settled=authority.settled(scope);
        if(wanted.equals(settled)){
            var committed=load(wanted);
            return live(b)&&fence.getAsBoolean()&&baseLive(b)?new Committed(new Result(Status.CONFIRMED,Change.CHANGED),committed):outcome(refused());
        }
        if(!returned&&prior.equals(settled)){load(prior);return outcome(refused());}
        return outcome(uncertain());
    }
    /** A fail-closed owner is not reset in place. Owner must reconcile outside
     * this bridge and construct a fresh instance with independent authority. */
    public boolean blocked(){return blocked;}
}
