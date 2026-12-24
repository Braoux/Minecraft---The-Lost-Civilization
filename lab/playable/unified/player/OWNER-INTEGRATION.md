# TLC #546 — one local native owner, Windows UX candidate

This source lot replaces the unsafe lifecycle of #589 latest head
2a5160b21918565bba2afe2f34a7127f72033cbc, preserving its familiar
DEMARRER.bat / ARRETER.bat and local Docker Desktop UX. Existing BAT
wrappers remain unchanged; candidate Demarrer.ps1 / Arreter.ps1 are
reviewed replacements, not a second launcher. No actual Docker, Java,
Windows, account lookup, source activation or GitHub write executed.
All new activation locks default false. Do not distribute this source
lot alone as a playable package.

## Single package contract (reviewed later)

- Include one verified schema1 ten-stock or schema2 eleven-stock export
  archive `seed.tar.gz`, the exact `proof.json` and the single exact
  pinned `TLC-Lab-Unifie.mrpack`. The chosen proof schema, actual source
  commit/run and receipt hash must use player_path's strict seed importer
  and V2 seal. No relabelling a newer source as an older origin. The
  current native host admits only the two actually reviewed native Create/
  rail routes; ten/eleven stocked stations are not ten/eleven playable
  routes. Do not copy #589's scoreboard trigger/creative datapack.
- The final source package pins its full exact dependency closure:
  smoke_build.py (including latest schema2 importer), six native host
  sources + metadata, source activation changes only after review,
  exact module imports, report finalizer #604 + session_report.py,
  relay and transport PS1 exact. Copy Transport.ps1 to package root and
  relay.py byte-identically at the path its reviewed watchdog actually
  references inside the image (currently
  /opt/tlc/source/lab/playable/unified/player/transport/relay.py; repo source
  is native/player/transport/relay.py). No alternate relay provider.
- Build locally from reviewed `Dockerfile.native` (example is deliberately
  unusable until actual immutable Java21 base digest/OS dependency
  approach reviewed). prepare_image.py reuses exact closed-runner asset
  prefetch and active-private host compile/receipt; no server or player
  boot during build. Third-party binaries are downloaded through existing
  official pins, not redistributed in the ZIP. Lock the exact source
  manifest and release receipt before build; reviewed first-launch controller verifies exact source inventory then
  builds locally and captures actual resulting image ID and label (not a
  guessed tag) into exclusive `owner-image.json` (release_lock_sha256,
  image_id). It reuses only the prior verified local receipt; no mutable
  image tag or silent rebuild. The package builder must produce the
  exact reviewed Dockerfile/source manifest and activation pins.
- release-lock.json (schema 1, exact approved detached SHA) binds
  seed_sha256, proof_sha256, profile_sha256, transport_sha256 and
  source_manifest_sha256 (of native-source-pins.sha256, exact source tree,
  Dockerfile.native, Transport.ps1). Controller
  requires this exact separately reviewed lock and image label. Avoid
  circular hashes: detached package/source manifest and lock are produced
  by packager before final launcher release. Actual package SHA verified
  separately. No current lock, build receipt, source activation or image
  is authorized by this source-only lot.
- Final review must explicitly accept standard Docker NAT egress on this
  local player topology (not destination restricted). Outbound authentic
  public-key service + genuine player session are required; no account
  credentials acquired by the launcher. Docker Desktop Engine >=28,
  local named pipe, no additional peers, no host network, ICC disabled,
  publish ONLY Windows 127.0.0.1:25565 -> container relay 25566. Native
  JVM listens only 127.0.0.1:25565 inside container. Relay watchdog uses
  reviewed exact interface/gateway/listener gate, no direct Java port.
  No public/LAN access in this candidate.
- Per-container logging is explicitly json-file, max-size=1m, max-file=1,
  with exact configuration inspection by owner and relay watchdog; no
  daemon changes, fallback or extra env/label log options. This choice
  follows the actual Linux synthetic transport bridge and published
  explicit-stop PASS in [run 51589385824](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51589385824).
  The existing private bounded native JVM log and report remain separate.
  Lease expiry was subsequently exercised in a fresh hosted run and passed
  with real loopback transport and owned cleanup ([run 51590669825](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51590669825)).
  Both proofs are synthetic Linux Docker only; the Windows/Prism path
  still requires its specific real qualification, including authenticated
  Minecraft and a real launcher stop.
  Controlled stop remains available even if logging metadata drifts;
  the launcher does not authorize or erase unrelated resources.

## Local flow

1. Open DEMARRER.bat. Ask actual authorized Minecraft Java names 1–4 now,
   no default username and no account lookup. EULA acceptance is the
   project's standing authorization, no repeated confirmation or other
   agreements. No usernames printed or transmitted to public CI.
2. Exact owned volume `tlc-unified-native-local` label binds the release
   lock. First launch imports the exact seed in private staging then
   renames to /data/play only if absent. Existing world is never re-seeded,
   replaced, or borrowed from another lab. A new release lock mismatch is
   HOLD for explicit save-compatible migration, not automatic new map.
   Prior #589 volume remains untouched. Persistent owner receipt binds
   world UUID, source/receipt and exact host/profile. Fresh session UUID
   per launch. An interrupted or unrecognized owner marker refuses
   automatic recovery; preserve data/diagnostics.
3. Container owner verifies immutable pack/runtime and raw secure
   properties (Adventure, zero OP, online/effective secure, enforced white
   list, max 4), clears only previous whitelist control file under
   exclusive session ownership before JVM startup. It starts exact JVM
   with native seal/actual schema lineage, no shell/console passthrough.
   Genuine native WAITING triggers only one controlled `whitelist add`
   per approved name. Genuine native READY after exact whitelist and
   actual file verification triggers fixed owner readiness. Failure,
   timeout, duplicate or reordered marker refuses. No readiness on
   merely starting Minecraft.
4. Windows supervisor starts the exact transport watchdog after owner
   readiness, checks fixed transport marker, and only then prints local
   Prism connection address. A one-route rail-degraded session may
   remain playable for Create according to native contract; it is not
   silently reported as two routes. Import the .mrpack once.
5. ARRETER.bat validates exact owned active container/context/labels and
   creates a session-specific stop request. Owner window first requests
   transport stop, waits for watchdog exit/independent lease expiration,
   then sends only TLC_OWNER_STOP to the owned JVM controller. No
   administrator commands or direct arbitrary console input. Owner waits
   for actual Java exit and ordered save evidence, invokes #604 report
   finalizer for exactly its session after writer stopped, and never
   overwrites prior report. On missing/invalid journal the finalizer's
   unavailable report is honest; clean stop evidence is separate.
6. Windows fetches only the known session report from stopped owned
   container, validates exact session/profile and release_ready=false,
   atomically moves into a new reports filename (no overwrite).
   Only after report copy remove exact owned stopped container and
   verified zero-peer network; never remove world volume. On unexpected
   failure, preserve lock/active state/container/volume for diagnostic;
   no automatic deletion. Closing supervisor unexpectedly may leave a
   recoverable report/container: transport lease expires, owner EOF
   requests stop; dedicated recovery must verify exact session, not
   rerun init or erase data.

## Validation

`python3 -B lab/playable/unified/player/test_local_owner.py` tests the
protocol and file guards using synthetic fixtures. Includes exact name
validation, native WAITING->READY order, actual whitelist file identity/
zero OP, duplicate/refused marker, only fixed stop, save ordering, raw
properties and locked invocation. PowerShell scripts are source reviewed
only until actual Windows execution; packaging and real Docker Desktop/
Prism handshake are still unqualified. No evidence of actual player
movement or report generated by real play.
