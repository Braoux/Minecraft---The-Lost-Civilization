package fr.tlc.expedition.core;

import java.io.IOException;
import java.util.Objects;
import java.util.OptionalInt;
import java.util.UUID;
import java.util.function.Predicate;
import java.util.function.BooleanSupplier;
import java.util.regex.Pattern;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.neoforge.common.util.FakePlayer;
import fr.tlc.expedition.core.ObservationJournalState.Change;
import fr.tlc.expedition.core.ObservationJournalState.Observation;
import fr.tlc.expedition.core.PersonalNotebookSavedData.Expected;
import fr.tlc.expedition.core.PersonalNotebookSavedData.Scope;

/** Inactive owner-side command bridge. Not a command registration, storage
 * implementation, or new journal. A trusted host supplies the exact world and
 * the independent durable authority. No uncommitted candidate is displayed. */
public final class PersonalNotebookOwner {
    private static final String ARGUMENT="tlc_consent_action";
    private static final Pattern KEEP=Pattern.compile("garder [a-f0-9-]{36}");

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
    private final Scope scope;
    private final Authority authority;
    private final Predicate<ServerPlayer> eligibleAtSite;
    // A witness fence, not a second store of private observations.
    private Expected seen;
    private boolean blocked,busy;

    /** Trusted owner chooses a stable scoped catalogue/trial and exact live
     * ServerLevel. No auto-provisioning or selection by a client. */
    public PersonalNotebookOwner(ServerLevel level,Scope scope,Authority authority,Predicate<ServerPlayer> eligibleAtSite){
        this.level=Objects.requireNonNull(level);this.server=level.getServer();
        this.scope=Objects.requireNonNull(scope);this.authority=Objects.requireNonNull(authority);
        this.eligibleAtSite=Objects.requireNonNull(eligibleAtSite);
        if(!server.isSameThread()||!server.isDedicatedServer()||!server.usesAuthentication()
            ||!server.enforceSecureProfile()||server.getLevel(level.dimension())!=level)
            throw new IllegalStateException("private notebook owner scope refused");
    }
    /** Exact scope of the owner injected into a trusted command host. */
    boolean ownsHost(ServerLevel exactLevel,UUID trial){
        return server.isSameThread()&&exactLevel==level&&scope.trial().equals(trial)&&
            server.getLevel(level.dimension())==level&&!blocked;
    }
    private boolean baseLive(Bound b){
        if(b==null||blocked||!server.isSameThread()||!server.isDedicatedServer()||!server.usesAuthentication()
            ||!server.enforceSecureProfile()||server.getLevel(level.dimension())!=level)return false;
        ServerPlayer p=b.player();
        return p!=null&&b.connection()!=null&&!(p instanceof FakePlayer)&&!p.isRemoved()&&p.isAlive()
            &&p.serverLevel()==level&&p.connection==b.connection()&&b.connection().player==p
            &&b.connection().isAcceptingMessages()&&p.getGameProfile()!=null
            &&p.getUUID().equals(p.getGameProfile().getId())
            &&server.getPlayerList().getPlayer(p.getUUID())==p;
    }
    // A trusted eligibility callback may itself invalidate an attachment.
    private boolean live(Bound b){return baseLive(b)&&eligibleAtSite.test(b.player())&&baseLive(b);}
    private Bound bound(CommandSourceStack src,String required){
        if(src==null||!server.isSameThread()||src.getServer()!=server||src.getLevel()!=level)return null;
        var p=src.getPlayer();if(p==null)return null;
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
        seen=witness;return data;
    }
    private PersonalNotebookSavedData current()throws IOException{return load(authority.settled(scope));}
    private static Result refused(){return new Result(Status.REFUSED,Change.REFUSED);}
    private Result uncertain(){blocked=true;return new Result(Status.UNCERTAIN,Change.REFUSED);}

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
        if(!server.isSameThread())return new Read(Status.REFUSED,0);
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
            blocked=true;return new Read(Status.UNCERTAIN,0);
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
    public Result erase(CommandSourceStack src,Observation observation){
        if(observation==null)return refused();
        String action=switch(observation){
            case FIRST_A -> "carnet effacer 1 a";case FIRST_B -> "carnet effacer 1 b";
            case SECOND_A -> "carnet effacer 2 a";case SECOND_B -> "carnet effacer 2 b";
        };
        return mutate(src,action,observation,1,()->true);
    }
    /** Private part only. Existing host must ALSO forget its own current and
     * quarantined phase shares before reporting combined deletion success. */
    public Result forget(CommandSourceStack src){return mutate(src,"forget",null,2,()->true);}

    private Result mutate(CommandSourceStack src,String action,Observation observation,int kind,BooleanSupplier fence){
        if(!server.isSameThread())return refused();
        if(blocked)return new Result(Status.UNCERTAIN,Change.REFUSED);
        if(busy)return refused();
        busy=true;
        try{
            Bound b=bound(src,action);if(b==null)return refused();
            var old=current();if(!live(b)||!fence.getAsBoolean()||!baseLive(b))return refused();
            UUID actor=b.player().getUUID();
            var proposal=switch(kind){
                case 0 ->old.keep(actor,observation);case 1 ->old.erase(actor,observation);case 2 ->old.forget(actor);
                default ->throw new IllegalArgumentException();
            };
            if(proposal.change()==Change.REFUSED)return refused();
            if(proposal.change()!=Change.CHANGED)
                return live(b)&&fence.getAsBoolean()&&baseLive(b)?new Result(Status.CONFIRMED,proposal.change()):refused();
            var next=proposal.candidate();Expected prior=old.expected(), wanted=next.expected();
            if(!next.isDirty()||!scope.equals(wanted.scope())||wanted.revision()!=prior.revision()+1
                )return uncertain();
            if(!live(b)||!fence.getAsBoolean()||!baseLive(b))return refused();
            boolean returned=false;
            try{authority.commit(prior,next);returned=true;}
            catch(IOException|RuntimeException|LinkageError possibleCommit){/* reconcile, do not retry */}
            Expected settled=authority.settled(scope);
            if(wanted.equals(settled)){
                load(wanted);
                // No client acknowledgement to a replaced connection.
                return live(b)&&fence.getAsBoolean()&&baseLive(b)?new Result(Status.CONFIRMED,Change.CHANGED):refused();
            }
            if(!returned&&prior.equals(settled)){
                load(prior);return refused(); // proven stable old state, no change
            }
            // Success claimed but old witness; or unrelated/conflicting newer
            // witness; or missing settlement: no claim, refuse further use.
            return uncertain();
        }catch(IOException|RuntimeException|LinkageError possibleCommit){return uncertain();}
        finally{busy=false;}
    }
    /** A fail-closed owner is not reset in place. Owner must reconcile outside
     * this bridge and construct a fresh instance with independent authority. */
    public boolean blocked(){return blocked;}
}
