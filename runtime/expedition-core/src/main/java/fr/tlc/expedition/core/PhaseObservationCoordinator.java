package fr.tlc.expedition.core;

import java.util.*;
import static fr.tlc.expedition.core.TrialClock.*;
import static fr.tlc.expedition.core.SharedPhaseNotes.*;

/** Host-owned capture and consent coordination. Pure reference model, not client authority. */
public final class PhaseObservationCoordinator {
    public enum Status { QUALIFIED, UNQUALIFIED, REFUSED }
    public record Capture(Status status,Optional<Offer> offer) {
        public Capture {
            Objects.requireNonNull(status); Objects.requireNonNull(offer);
            if((status==Status.QUALIFIED)!=offer.isPresent())throw new IllegalArgumentException("capture");
        }
    }

    private static final class Connection {
        final Object identity;
        long ordinal=-1;
        Connection(Object identity){this.identity=identity;}
    }

    private final UUID trial;
    private final TrialClock clock;
    private final SharedPhaseNotes notes;
    private final Map<UUID,Connection> connections=new HashMap<>();
    private Frame latest;

    /** One instance per host-owned fresh trial, ordered calls on the owning server thread. */
    public PhaseObservationCoordinator(UUID trial,int quietTicks){
        this.trial=Objects.requireNonNull(trial);clock=new TrialClock(trial,quietTicks);notes=new SharedPhaseNotes(trial);
    }

    /** The host advances once per server tick, using UNKNOWN if its measurement is unavailable.
     * Clock invalidates on gaps/conflicting repeated samples. It never gives its paired frame to a reader.
     */
    public void advance(Frame frame){
        Objects.requireNonNull(frame,"frame");
        if(latest!=null&&frame.tick()<=latest.tick()&&!frame.equals(latest))
            notes.invalidatePendingFrom(frame.tick());
        clock.advance(frame);
        if(latest==null||frame.tick()>latest.tick())latest=frame;
    }

    public Change connect(UUID actor,Object connection){
        var result=notes.connect(actor,connection);
        if(result==Change.CHANGED)connections.put(actor,new Connection(connection));
        return result;
    }

    private Connection active(UUID actor,Object connection){
        var c=connections.get(actor);
        return c!=null&&connection!=null&&c.identity==connection?c:null;
    }

    public Change disconnect(UUID actor,Object connection){
        var result=notes.disconnect(actor,connection);
        if(result==Change.CHANGED)connections.remove(actor);
        return result;
    }

    private static Capture refused(){return new Capture(Status.REFUSED,Optional.empty());}
    private boolean current(long tick){return latest!=null&&latest.tick()==tick;}

    /** Call only after a real host-authorized local observation attempt. measured is host-read, never
     * request data. Invalid actor/connection/post/tick is refused without affecting an offer.
     * A current authentic observation that is unknown or not phase-qualified invalidates that actor's offer.
     */
    public Capture capture(UUID actor,Object connection,Post post,Value measured,long tick){
        return capture(actor,connection,post,measured,tick,null);
    }
    public Capture captureScoped(UUID actor,Object connection,Post post,Value measured,long tick,AudienceStamp stamp){
        return stamp==null||!trial.equals(stamp.trial())?refused():capture(actor,connection,post,measured,tick,stamp);
    }
    private Capture capture(UUID actor,Object connection,Post post,Value measured,long tick,AudienceStamp stamp){
        var c=active(actor,connection);
        if(c==null||post==null||measured==null||!current(tick)||c.ordinal==Long.MAX_VALUE)return refused();
        long ordinal=++c.ordinal;
        var token=clock.witness(latest,post,measured);
        if(token.isEmpty()){
            var change=notes.unknown(actor,connection,tick,ordinal);
            return change==Change.REFUSED?refused():new Capture(Status.UNQUALIFIED,Optional.empty());
        }
        var offer=notes.offer(actor,connection,token.get(),post,measured,tick,ordinal,stamp);
        return offer.isPresent()?new Capture(Status.QUALIFIED,offer):refused();
    }

    /** Host now must be a later authoritative tick; the original capture tick must have closed.
     * This prevents a same-tick contradiction from being published before it is detected. */
    public Change confirm(UUID actor,Object connection,Offer offer,long now){
        if(!current(now)||offer==null||now<=offer.capturedAt())return Change.REFUSED;
        return notes.confirm(actor,connection,offer,now);
    }

    private boolean stillQualified(Offer offer,long now){
        if(!current(now)||offer==null)return false;
        var token=clock.witness(latest,offer.post(),offer.value());
        return token.isPresent()&&token.get().phase()==offer.phase();
    }
    public Optional<OwnPreview> previewScoped(UUID actor,Object connection,Offer offer,AudienceStamp stamp,long now){
        return stillQualified(offer,now)?notes.preview(actor,connection,offer,stamp,now):Optional.empty();
    }
    public boolean markPresentedScoped(UUID actor,Object connection,Offer offer,OwnPreview preview,AudienceStamp stamp,long now){
        return stillQualified(offer,now)&&notes.markPresented(actor,connection,offer,preview,stamp,now);
    }
    public Change confirmScoped(UUID actor,Object connection,Offer offer,AudienceStamp stamp,long now){
        return stillQualified(offer,now)?notes.confirmScoped(actor,connection,offer,stamp,now):Change.REFUSED;
    }
    public void reconcileAudience(UUID actor,Object connection,AudienceStamp stamp,long now){
        notes.reconcileAudience(actor,connection,stamp,now);
    }
    public Optional<List<View>> sharedScoped(UUID actor,Object connection,AudienceStamp stamp){
        return notes.sharedScoped(actor,connection,stamp);
    }

    public Change withdraw(UUID actor,Object connection,long phase,Post post){
        return notes.withdraw(actor,connection,phase,post);
    }
    public Change forget(UUID actor,Object connection){return notes.forget(actor,connection);}
    public Optional<List<View>> shared(UUID actor,Object connection){return notes.shared(actor,connection);}
}

