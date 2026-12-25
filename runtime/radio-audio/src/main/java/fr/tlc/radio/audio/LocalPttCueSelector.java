package fr.tlc.radio.audio;

import java.util.Objects;
import java.util.Optional;

/** Inactive local sender feedback selector only, not a radio authority,
 * microphone, player/receiver observation, sound player or transport. The host
 * independently admits real PTT edges and must serialize playback/mute/revoke.
 */
public final class LocalPttCueSelector implements AutoCloseable {
    public enum Transition { OPEN_ADMITTED, CLOSE_ADMITTED }
    public enum Cue {
        OPEN("tlc_radio_cues:contact_open"), CLOSE("tlc_radio_cues:contact_close");
        private final String resourceId;
        Cue(String resourceId){this.resourceId=resourceId;}
        public String resourceId(){return resourceId;}
    }
    /** Local candidate only; never network, reception, player or authority data. */
    public record Selection(Cue cue,int volumePercent){
        public Selection{
            Objects.requireNonNull(cue);
            if(volumePercent<1||volumePercent>100)throw new IllegalArgumentException("local cue volume");
        }
    }

    // Host-created local sentinel by reference, NOT a player/connection,
    // frequency, native object, endpoint or other identity. No per-actor map.
    private Object ownerEpoch;
    private long nextOrdinal;
    private boolean open,openingTaken,retired;
    private boolean muted=true; // explicit local opt-in/configuration required
    private int volumePercent;
    private Cue pending;

    /** Exactly one selector per current local feedback epoch. The owner must
     * retire the prior one on scope loss/replacement; not an authority proof. */
    public LocalPttCueSelector(Object ownerEpoch){this.ownerEpoch=Objects.requireNonNull(ownerEpoch);}
    private boolean current(Object expectedEpoch){return !retired&&ownerEpoch==expectedEpoch;}
    private boolean currentEdge(Object expectedEpoch,long expectedOrdinal){
        return current(expectedEpoch)&&nextOrdinal>0&&expectedOrdinal==nextOrdinal-1;
    }
    private boolean audible(){return !muted&&volumePercent>0;}
    private void purge(){pending=null;openingTaken=false;}
    private void retire(){
        retired=true;purge();open=false;muted=true;volumePercent=0;nextOrdinal=0;ownerEpoch=null;
    }

    /** Independent cue preference (not voice volume or permission). Mute/zero
     * drops pending feedback and any closing cue for the interrupted contact.
     * Unmuting cannot restore an old opening or generate an immediate cue. */
    public synchronized boolean configure(Object expectedEpoch,boolean mute,int volumePercent){
        if(!current(expectedEpoch))return false;
        if(volumePercent<0||volumePercent>100){retire();return false;}
        muted=mute;this.volumePercent=volumePercent;
        if(!audible())purge();
        return true;
    }

    /** Caller assigns a local ordinal starting at zero, only to the owner's
     * actually admitted local PTT edges. It is not a packet/voice/reset counter.
     * Old ordinals cannot alter state; a gap, invalid edge, or exhausted
     * ordinal retires this selector silently, with no synthetic close.
     * true means local model edge accepted, NOT actual PTT/link admission. */
    public synchronized boolean transition(Object expectedEpoch,long ordinal,Transition edge){
        if(!current(expectedEpoch))return false;
        if(ordinal>=0&&ordinal<nextOrdinal)return false;
        if(ordinal<0||ordinal!=nextOrdinal||nextOrdinal==Long.MAX_VALUE||edge==null
                ||(edge==Transition.OPEN_ADMITTED)==open){retire();return false;}
        nextOrdinal++;
        if(edge==Transition.OPEN_ADMITTED){
            // A new contact supersedes an unplayed tail, not a second queued cue.
            purge();open=true;
            if(audible())pending=Cue.OPEN;
        }else{
            // Do not play a delayed opening after release, and do not invent a
            // closing cue for an opening that was never taken or was suppressed.
            boolean feedback=openingTaken&&audible();
            purge();open=false;
            if(feedback)pending=Cue.CLOSE;
        }
        return true;
    }

    /** One-shot selection for immediate local rendering by the authorized
     * owner. No queue, delayed fallback or sound invocation. Selection of
     * OPEN is not proof it was actually played. If the owner drops/cancels it,
     * suppressContactFeedback must also be called for its current contact.
     * Exact current local edge ordinal avoids draining a newer contact from
     * an old rendering callback; it is not itself a release permission.
     * The owner must revalidate actual permission/current preference and
     * voice priority before playing at most once, and discard stale outputs. */
    public synchronized Optional<Selection> take(Object expectedEpoch,long expectedOrdinal){
        if(!currentEdge(expectedEpoch,expectedOrdinal)||!audible()||pending==null)return Optional.empty();
        Cue selected=pending;pending=null;
        if(selected==Cue.OPEN)openingTaken=true;
        return Optional.of(new Selection(selected,volumePercent));
    }

    /** Explicit owner decision to drop feedback rather than mask useful
     * communication or retain a cancelled cue. Not a voice detector,
     * receiver observation, PTT close or permission change. Never delays voice. */
    public synchronized boolean suppressContactFeedback(Object expectedEpoch,long expectedOrdinal){
        if(!currentEdge(expectedEpoch,expectedOrdinal))return false;
        purge();return true;
    }

    /** Revocation/abandon/owner replacement: no end sound, no resurrection.
     * Returned selections or already playing resources are outside our control;
     * the actual local renderer must discard/cancel them independently. */
    @Override public synchronized void close(){retire();}
}
