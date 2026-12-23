# Ground station native delivery candidate (compile-only locally)

Exact project base: 7968670f22dc173b0458819993111f1ad36a6c73.
Independent module; do not merge or modify existing campaign launcher.
Source folders prepare and cold are deliberately separate. Build:
- trusted Gradle 9.2.1 / Java21 / exact NeoForge 21.1.268: gradle --no-daemon clean jar -PtlcGroundBuild=prepare
- save its exact built JAR to new staging as tlc-ground-prepare.jar;
- same compile-only task with tlcGroundBuild=cold and save separately as tlc-ground-cold.jar.
Do not start a development runtime. Default configuration refuses. Local
ECJ compilation of both source sets against exact cached dedicated server
succeeded; hosted Gradle dependency resolution is not established by this.

The reviewed rail-player-host installer adapter can stage the exact
NeoForge installer output directly into RUNNER_TEMP/tlc-ground-delivery-input:
libraries directory with unix_args.txt, independently verified complete
libraries-pin.json name -> [bytes,sha256], three exact Core mods in mods/,
and the two compiled source JARs above with exact pins. File pins must be
trusted by the separately approved wrapper, not derived solely from unknown
input. Execute the runner only with an owner/repository/ref/commit/attempt/
expiry-sealed official hosted wrapper. Set TLC_GROUND_DELIVERY_ARMED=yes,
TLC_GROUND_PREPARE_SHA256, TLC_GROUND_COLD_SHA256,
TLC_GROUND_LIBRARIES_SHA256 to exact reviewed inputs. The runner itself
checks hosted identity/repo/attempt, but not owner/branch external seal;
that remains mandatory. No artifact URL, process, user account, existing
world, or credential is supplied by this module.

seed_archive.py builds a new private seed, requires native prepare success
and clean stop, retains native UUID inside private marker; copies only
regular stopped world files, with no lock or author markers; archive is
world-only and never contains mod files. Independently re-extracts archive
into a new cold install with exact Core + cold witness only. Same UUID, one
body, four brakes, no author mod/no players/clean stop required. Source seed
and cleaned archive copy remain unchanged. No general world backup use.
The resulting candidate-world.tar.gz stays HOLD unless cold-qualified.json
exists after actual success; both are private staging paths, not a public
release. Never return raw logs or UUID. Cold witness is NOT shipped. Final
player package must separately use Core only and extract the untouched
archive into a new station instance; player driving, steering, braking,
boarding/dismount/reconnect, safe reset and Windows launch remain distinct.

Seven offline synthetic archive tests pass. No Gradle online build, native
run or user-machine tests have executed. Do not retry a partial world; use
a new disposable run and keep failure stage for repair. No archive from
this source-only review is playable yet.

Review correction: both modes resolve the exact proven Sable container
MethodHandle signature and assert container-level identity. They share the
same fixed 53-cell plan and read-only component witness, checking expected
block properties (only redstone-link powered state is mutable), all stock
tires, exact frequency items, empty fuel slots, neutral steering and brake
signal. Cold requires one loaded and one occupied body, same UUID. The
world archive refuses unknown files by strict known Core world path families,
case aliases, player files, symlinks/hardlinks/reparse, and changed NeoForge
serverconfig readme pin. Exact Sable slot-header bounds and non-overlap in
both region and storage pages must show nonempty allocation before and
after cold launch; this is only file framing, not fabricated native NBT
proof. External Sable payload sidecars are deliberately unsupported; hold if
encountered. Eleven offline tests now pass. Clean-source inventory remains
separate. Explicit triggering wrapper still must bind exact parent/hash.
