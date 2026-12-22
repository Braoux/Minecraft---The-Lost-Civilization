# Small native additive seam on an exact archive — #222

**Synthetic QA world only**, untouched by players or campaign. Normal native overworld generation with the three pinned Core artifacts, no density candidate #130, no author contour, no official terrain. Two adjacent single-chunk windows outside spawn. The aim was to prove a bounded method and measure actual preservation locally, not to infer global parity.

## Stage and independent extension

| Item | Stage | Extension |
|---|---:|---:|
| Requests / PASS markers / exit | 1 / 1 / 0 | 1 / 1 / 0 |
| Time to requested FULL (ms) | 1260 | 1504 |
| Time from request through sample/flush (ms) | 1346 | 1570 |
| Whole host process (ms) | 29937 | 20937 |
| Closed-world observed file bytes | 6,361,909 | 6,550,325 |

Java 21 on the installed official Minecraft 1.21.1 / NeoForge 21.1.268, exact synthetic probe JAR (recompiled byte-identical), only reviewed pinned Core mods. The single radius-zero target request per process is not a bound on generated protochunk records. Hosts were disposable with loopback/port 0, authenticated-only, empty access and operators, no player join markers; stripped environment, EULA flag authorized for the project, no global egress guarantee. JVM maximum 3 GiB; heap guard during waits, **peak RAM not measured**. These times include distinct boundaries and cannot be extrapolated to a continent or interpreted as travel duration.

Cold stage inspection found the base FULL, adjacent record present but not FULL. An independent re-read confirmed it. The exact stopped source was archived to ZIP (1,222,791 bytes observed), extracted to a new directory, all file hashes/sizes equal and inodes disjoint before launch. The extension used that exact copy, not a seed regeneration. Source verified unchanged again after extension. Do not retry if the stage already generated the adjacent chunk FULL.

## Observed preservation, not global equivalence

- Retained FULL chunk: 98,304 block cells and 1,536 biome quart cells compared semantically, zero differences. Local block-entity list and structure tags equal. Does not prove every structure/resource in the region or map.
- Adjacent requested chunk: FULL after extension. 23 additional *other* chunk records appeared (the requested neighbor already existed), no other newly FULL records, no removed records or prior FULL demoted. Twelve paths outside the Overworld region differ; two separate entity files are among the changes (not added to the 12); no claim of byte-equality of the extended copy.
- Sixteen paired runtime border samples: max neighboring delta one block (floor and surface), no sample showing surface water and no differing sampled biome. This is a tiny observed boundary, not a hydrological network, resource/structure parity, terrain continuity at all scales, or a traversable route.
- Independent reviewer re-read stopped worlds and reproduced the aggregate, no second game launch. The public bounded NBT parser also reproduced the complete comparison from the same closed synthetic fixture. The exact runtime border output was read after shutdown but its CSV was not independently pinned at the first launch. Re-reading both stored CSVs reproduced the aggregate. Before further use, the published runner was hardened to pin the stage CSV alongside the world and recheck both, with a mutation-refusal test. That correction was verified on the existing closed artifacts, not by relaunching the historical experiment. Four reader test methods pass; no game in the CI.

Decision: local retained-chunk result is encouraging and reproducible, **not an authorization or global promotion**. Store exact stage/extension archives and manifests privately; no canonical map, player save, seed-only reconstruction, third native reopen, client rendering or travel. The next dossier should add an independently observed wet boundary, resource/structure witnesses and measured generation limits before larger windows. #219 declared-context review remains distinct. No use of private author data or expansion of a played world.
