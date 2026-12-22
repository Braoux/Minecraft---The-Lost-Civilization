package fr.tlc.expedition.core;

import java.util.ArrayList;
import java.util.Collection;
import java.util.Comparator;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Objects;
import java.util.Optional;
import java.util.UUID;
import java.util.regex.Pattern;
import fr.tlc.expedition.core.SharedPhaseNotes.AudienceStamp;

/** Server-thread, trial-lifetime authority. The caller must pass the complete authorized roster. */
public final class ExpeditionAudienceRoster {
    public static final int MAX_DISPLAYED = 8;
    private static final Pattern NAME = Pattern.compile("[A-Za-z0-9_]{3,16}");

    public record Member(UUID id, String profileName) {
        public Member {
            Objects.requireNonNull(id);
            if (profileName == null || !NAME.matcher(profileName).matches())
                throw new IllegalArgumentException("unrepresentable profile");
        }
    }

    private record State(AudienceStamp stamp, List<Member> members) {}
    private State state;
    private boolean exhausted;

    public ExpeditionAudienceRoster(UUID trial, UUID audience) {
        state = new State(new AudienceStamp(trial, audience, 0), List.of());
    }

    /**
     * Replace the whole authorized set; an improper proposal withdraws the old set rather
     * than silently consenting for a truncated, stale or ambiguously labelled audience.
     * An already-empty authority has no stamp available to either actors or projections.
     */
    public boolean replace(Collection<Member> proposal) {
        if (exhausted) return false;
        List<Member> next = normalize(proposal);
        boolean valid = next != null;
        if (!valid) next = List.of();
        if (next.equals(state.members())) return valid;
        var prior = state.stamp();
        if (prior.revision() == Long.MAX_VALUE) {
            exhausted = true;
            state = new State(prior, List.of());
            return false;
        }
        state = new State(new AudienceStamp(prior.trial(), prior.audience(), prior.revision()+1), next);
        return valid;
    }

    public Optional<AudienceStamp> current(Member actor) {
        var s = state;
        return actor != null && s.members().contains(actor) ? Optional.of(s.stamp()) : Optional.empty();
    }

    public Optional<List<Member>> recipients(Member actor, AudienceStamp expected) {
        var s = state;
        return s.stamp().equals(expected) && actor != null && s.members().contains(actor)
            ? Optional.of(s.members()) : Optional.empty();
    }

    private static List<Member> normalize(Collection<Member> proposal) {
        if (proposal == null || proposal.size() > MAX_DISPLAYED) return null;
        var ids = new HashSet<UUID>();
        var names = new HashSet<String>();
        var sorted = new ArrayList<Member>();
        for (var member : proposal) {
            if (member == null || sorted.size() == MAX_DISPLAYED || !ids.add(member.id())
                || !names.add(member.profileName().toLowerCase(Locale.ROOT))) return null;
            sorted.add(member);
        }
        sorted.sort(Comparator.comparing(Member::id));
        return List.copyOf(sorted);
    }
}
