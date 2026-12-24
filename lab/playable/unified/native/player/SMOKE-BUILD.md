# #546 — closed player-host WAITING candidate

These helpers are source-only. There is intentionally no executable launch
entry point, no active JAR, no image pull, no GitHub workflow, and no
player admission. The native source locks remain false; the smoke runner
also has `ARMED=False`, no reviewed seed export receipt and no reviewed
local Docker image ID. Do not set these from environment variables.

## Evidence

- Exact six Java source files + server-only TOML pinned. Independent
  **inert** Java 21 compile against the local cached Minecraft/NeoForge/Core
  distribution yielded exactly 17 classes. The local JRE lacks ct.sym for
  `--release 21`; this local compile used `-source 21 -target 21`, not the
  hosted exact nine-mod build. Exact hosted compile remains unexecuted.
- The build helper uses the same reviewed NeoForge installer pin and
  immutable asset acquisition/in-memory library receipt as the closed
  runner, verifies all nine official union mod SHA1/SHA512, rechecks the
  runtime library inventory, uses the exact server/universal/SRG plus
  installed args classpath, and requires the complete 17 class roster +
  one TOML in a deterministic ZIP. Only the two literal native locks can
  be replaced in temporary private source when separately authorized.
- No local/hosted Minecraft run, Docker image/container, profile login,
  whitelist lookup/update, network or client was executed here.

## Recommended next integration (disabled until reviewed)

1. Review the independently verified export proof, schema1 ten or explicit
   schema2 eleven. Bind exact actual export `source_commit`, `source_run`,
   archive/proof SHA and coverage. The native V2 seal carries actual approved
   receipt source/run/schema/proof, never a substituted historical seed
   reference. Update `APPROVED_EXPORT` only from such reviewed evidence.
   Schema2 is source candidate until an actual eleven export is available.
   Both archive and complete member inventory are verified before any host
   start; schema2 additionally re-proves native roster in private staging,
   publishes no-overwrite, and checks canonical receipt when indicated.
   No `extractall`, imported player data, or session.lock.
2. A fresh exact owned runner/wrapper should use the existing reviewed
   closed runner's `c.prefetch` and `union_profile.prefetch` once,
   then pass its **same-run** installed path, mods, exact profile and
   in-memory library inventory into `compile_candidate`. It must not
   accept an arbitrary caller-supplied runtime manifest as provenance.
   Pin this helper, the six Java sources+TOML, existing native runner and
   import dependency closure at the reviewed source commit. First build
   locked; only a separate reviewed one-shot may permit temporary active
   compile in a new disposable private build root. Never distribute it.
3. Independently review/pin a local Java 21 Docker image ID (sha256, no
   pull). If this environment has no Docker or no approved image, HOLD.
   Keep the image and root owned by this smoke; no personal runner,
   no Docker socket mount, no host network, no published port.
4. `prepare_waiting` takes the exact approved archive/receipt and exact
   candidate client .mrpack SHA; source host provenance is checked. It
   constructs a freshly allocated private world root with server-only
   host and nine verified mods, empty ops/whitelist, private report root,
   reviewed seed lineage and actual archived rail identity. The expected
   names argument must be supplied by the actual owner for the eventual
   game, **not fabricated account names**. The smoke never adds those
   names to the whitelist or connects; it must not print them.
5. The separately reviewed `run_waiting` starts only the exact created
   container, network none, Java loopback bind, read-only container root,
   no port publish, no Linux caps, no privileged mode, UID/GID of the
   non-root owner, bounded world/log/time and only a private writable
   root. Actual raw online-mode, enforce-secure-profile and the Java
   host's **effective** secure profile gate remain mandatory. If auth
   service unavailability prevents that effective gate in the isolated
   environment, the honest outcome is **REFUSED / no WAITING**; do not
   add fake auth state, weaken security or open network as a workaround.
6. Only a genuine exact native WAITING marker can trigger a single
   fixed console `stop\n`. Require ordered server stopping and all
   dimensions saved, code 0, no READY/REFUSED or player login, empty
   ops/whitelist/report root, intact exact runtime mods/libraries, and
   no player files. One zero-actor WAITING marker and clean stop do not
   prove READY, player routes, handshake, gameplay, network topology for
   players or release. A separate legitimate authenticated player test
   and reviewed topology are required for those.
   
Run pure tests from the repository root:

    python3 -B lab/playable/unified/native/player/test_smoke_build.py

The synthetic fixtures used to exercise archive/parser/commands are not
Minecraft world evidence. No raw private logs, username, UUID, path or
credentials are emitted in the smoke result.

## Seed receipt revision (source candidate)
Schema2 extraction requires a separately approved exact proof SHA256,
source_commit, source_run, schema=2, stations=11. It validates the full
semantic three-body roster in a private staging tree and publishes only by
atomic no-replace. Schema1 remains distinct; reviewed empty native entity/POI
files are accepted, not arbitrary zero-byte members. Both schema paths use
the actual proof receipt source/run in the V2 host seal, plus exact proof
SHA256; no substitution of historical origin. This does not resolve effective
secure-profile service egress requirements, arm the host, or qualify WAITING.
