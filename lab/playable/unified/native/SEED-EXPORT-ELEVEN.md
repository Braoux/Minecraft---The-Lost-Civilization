# Eleven-station closed seed export — conditional canonical schema 2, locked

Source integration base cd82fe49 (native eleven candidate #602); actual previous
11-station branch proof 53376ee / run 51580297145 (178 chunks, 157 unchanged
source files, three Sable bodies, zero players/routes/clients). This lot does
not rerun native Minecraft and does not change run_closed's export HOLD.
The ten V5 finite-region correction is an exact dependency (f5df9efe source
candidate); its 22 pairs and two-body contract remain schema 1. Its historical
source/trigger are not rewritten. In the 11 candidate 12 exact rectangles
produce 24 holding-region pairs (only 3,-3 / 3,-2 new); one active region per
ground/naval/submarine fixture. Unknown family/directory still refuses, path
diagnostic only fixed category and SHA-256, never raw name/content. No external
Sable records, orphan directories, stale slack, playerdata, private TOML,
other dimensions or generalized file extensions admitted.

Schema 2 requires nine exact seed/cold markers, 11 distinct nonzero fixture
UUIDs, three distinct Sable body UUIDs and slots. Exact Sable 2.0.6 jar
SHA256 9c199157843bf953a47dff625fc5bb41c01a90538d35ad18e6996bbcb8a617c2
was inspected without executing game: SubLevelOccupancySavedData writes
sub_level_occupancy long-array; SubLevelHoldingChunk writes pointers int-array;
SavedSubLevelPointer packs storageIndex high16 and subLevelIndex low16;
SubLevelSerializer saves uuid int[4] and plot compound; ServerLevelPlot writes
relative plot_x/z; SubLevelContainer getIndex x+(z<<logSideLength), exact
plot/container ServerLevelMixin constructs with default log side length 7.
Validate actual occupancy and three pointers to exact storage records, then
(UUID, slot) to each native marker. A spatial holding region is not the slot;
no assumption slot equals page index or world coordinates.

Schema 2 proof/manifest explicit stations 11, sable_bodies 3, marker_files 9,
exact source_commit/source_run from the later actual owned export run. These
are not replaced by historical seed proof. A bounded list of exact safe world
directories allows extracted semantic revalidation while personal-use
directories are not exported. The consumer requires a separately approved
proof SHA-256 and exact actual source/run/schema 2/stations 11, validates
archive members, markers, empty native entity/POI files only, exact roster
and scanner after private staging; no arbitrary extract(), no partial playable
world on failure, atomic rename only on success. No active host or launcher
pin populated. V2 native player seal binds actual approved export receipt
schema/commit/run/proof SHA-256 and original cart ID, not historical ee496cf.
Both native source locks, smoke ARMED=false, APPROVED_EXPORT=None remain.

Ten V5 tests and schema1 output retained, except projection test now explicitly
binds historical first 11 rectangles of the actual 12-rectangle common source.
Direct schema2 deliberately refuses residual Sable sectors. This conditional
lot handles only the already reviewed V6 zeroing algorithm on a *separate*
canonical donor, then a third exact native cold execution clone. Original
seed and first native cold remain unchanged. The original source scan permits
a private stale-page inventory only while still requiring exact live record
roster and all native guards; donor strict rescan re-proves UUID/slot/pointer
and occupancy before/after. Canonical copy changes only zeroed nonzero unused
sectors/allocated trailing slack with unchanged header, record offsets, size,
type, compressed payload, live SHA-256, native record count, and correct
after hash. It cannot change active data, infer markers, or suppress unknown
directories. Direct export still refuses stale pages. Consumer validates exact
canonical receipt page hashes/live signatures, zeroed count, and deterministic
bounded third cold marker hash; proof itself must be approved from actual
owned CI run, not synthetic tests. The future helper run_export_eleven.py is
source-locked ACTIVATION=False; run_closed's export gate remains HOLD. No
workflow added or armed. A real fresh 11 seed/cold/third cold result is required.

Actual ten V6 success is a separate verified source proof: source
60ce55a81fd236cc40adeb08499bbb2afe1ba7e8, run 51583246332,
inner seed SHA-256 bc6c023d418df86e911476981d5417023b473ad1b1640110162a2feeddf87eed.
Its 4 normalized pages and third cold were verified by the owner; read-only
check of that real canonical artifact confirmed exact occupancy DataVersion
3955, two occupied slots matching markers, 2 holding records and 2 storage
records, exact pointer-to-storage keys, UUID→slot match and group match. This
supports format assumptions only, not a third-body runtime proof. The actual
ten archive also imported successfully via the narrow old schema1 consumer
fix (zero-byte native entity/POI only), 148 files, eight markers, no world
lock or playerdata, and V2 seal actual source/run/proof. No player host was run.

The schema2 importer publishes its invocation-owned private staging with
atomic no-replace (Linux renameat2 RENAME_NOREPLACE or Windows rename);
an existing world, even empty, remains untouched.

Offline tests (no Minecraft):
    python3 -B lab/playable/unified/native/test_seed_export.py
    python3 -B lab/playable/unified/native/test_seed_export_eleven.py
    python3 -B lab/playable/unified/native/player/test_seed_import11.py
    python3 -B lab/playable/unified/native/player/test_player_host.py
    python3 -B lab/playable/unified/native/player/test_smoke_build.py

Additional conditional offline check:
    python3 -B lab/playable/unified/native/test_seed_export_eleven_canonical.py
