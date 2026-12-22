package fr.tlc.expedition.core;

import java.util.HashMap;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;
import java.util.UUID;

/** Server-owned monotonic high-water mark, bounded and never evicted during a trial.
 * The actual roster authority must still retire and revise an audience whenever its membership changes.
 */
public final class AudienceRevisionFence {
    public static final int MAX_AUDIENCES = 512;
    private final UUID trial;
    private final Map<UUID,Long> revisions=new HashMap<>();
    public AudienceRevisionFence(UUID trial){this.trial=Objects.requireNonNull(trial);}
    public Optional<SharedPhaseNotes.AudienceStamp> observe(SharedPhaseNotes.AudienceStamp stamp){
        if(stamp==null||!trial.equals(stamp.trial()))return Optional.empty();
        Long old=revisions.get(stamp.audience());
        if(old!=null&&stamp.revision()<old)return Optional.empty();
        if(old==null&&revisions.size()>=MAX_AUDIENCES)return Optional.empty();
        revisions.put(stamp.audience(),stamp.revision());
        return Optional.of(stamp);
    }
}
