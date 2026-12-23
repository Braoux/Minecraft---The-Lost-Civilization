# #290 v0.2 — host-only rail prefab, no activation
Supersedes v0.1. No tick/load hooks, no datapack reset or hub dispatch. Only one explicit installer function for a verified new isolated copy and an independent external proof contract below. Don’t promote, run or publish as playable yet. Vanilla wagon, not a Create train, turnout or loader.

The external host admits only the pinned fresh synthetic lab world (identity and ownership, not a storage flag alone), exact pack/path, no external port, no players in any dimension, and already-loaded fixture/halo before writing the capability marker. Before calling the install function the host checks all entities with AABB intersecting the complete fixture/approach halo (including entities whose centers are outside while their bodies intersect) and absence of duplicate known tag/UUID in the admitted session. The in-function selectors below are secondary refusal only, not a substitute for this check. Consume the external attempt before calling. Any failure discards the copy; no retry on that world.

The final function marker means only the command list ran to its end. It never means installed, because Minecraft function commands can partially fail. Afterward the host confirms every expected block state in the diff (including exact rail states where settled, lever, signs and required clearances), exactly one new native cart UUID of the expected type in the start berth, no passengers, near-zero motion and no other overlapping entities. Compare pre/post AABB and boundary witnesses. Verify functional smoke (below); the host alone may arm playability after all checks. No launcher consumes either storage marker.

## Host-only reset contract (not implemented, no automatic reset)
Reset is not exposed to players in v0.2. A future host implementation must serialize check/disarm/reset/reread on its authoritative server thread, in exact world + fixture epoch, against the originally captured UUID. Read the full swept rail/berth volume; require all intersecting entities absent except that exact cart, and the authenticated consenting tester entirely on the separate safe pad and outside the swept volume. Require zero passengers of ANY entity, native type and one exact identity, allowable stopped position and near-zero velocity, all reset-critical rail/desk/support states exactly pinned, and exact lever shape/facing plus Boolean powered. Before repositioning, disarm and set lever off; reread exact lever and rail, then reposition only the exact cart and zero motion. Independently reread same UUID, position at berth, motion zero with practical tolerance at two successive ticks, lever off, no passengers, nothing outside permitted cells changed. Fail closed and keep station unavailable upon ambiguity or partial reset; no fallback by tag or sweeping kill. Host must refuse rather than infer exact AABB from selector center. Restore requires a new native witness, no UUID inference from labels.

## Player protocol, future only
1. Ouvrir le quai dédié depuis le hub.
2. Prendre le wagon prêt ou l’observer depuis l’allée et actionner Départ.
3. Vérifier l’arrêt au quai opposé; descendre puis se tenir hors de la voie.
4. Demander le reset depuis le pad sûr (action future) et revenir au hub.
4–6 min indicatives, OK/KO/non essayé. Aucun hub/raccord, contrôle authentifié ou reset joueur validé.

## Future closed smoke
Run exact no-player pinned fixture, off-port. Start stationary for ≥20 ticks without signal. Native signal triggers observed powered launch rail without moving the cart by command. Same UUID sampled at intermediate position and unpowered terminal, sustained near-zero velocity twice after fixed tick interval, then host-only reset and same UUID at initial berth, scoped witness outside unaffected. No simulation or current native result.

## Offline source
Standard datapack Minecraft 1.21.1 pack.mcmeta (pack_format 48) and only the function below. No hook or player command. Expand marker exactly in x=200..224 z=-3..3 y=70..72 with `execute unless block {x} {y} {z} minecraft:air run return 0` (525 guards). World-specific coordinates here are fictional flat-lab constants only.

### data/tlc_rail_lab/function/install.mcfunction
```text
execute unless dimension minecraft:overworld run return 0
execute unless data storage tlc_rail_lab:state {disposable_rail_v1:1b} run return 0
execute if data storage tlc_rail_lab:state {attempted:1b} run return 0
execute if entity @a run return 0
execute if entity @e[x=199,y=69,z=-4,dx=26,dy=5,dz=8] run return 0
execute if entity @e[tag=tlc_rail_lab_cart] run return 0
# @GENERATE_AIR_PREFLIGHT@
data modify storage tlc_rail_lab:state attempted set value 1b
fill 200 70 -3 224 70 3 minecraft:smooth_stone
fill 205 70 0 216 70 0 minecraft:redstone_block
fill 201 71 0 223 71 0 minecraft:rail[shape=east_west]
fill 205 71 0 216 71 0 minecraft:powered_rail[shape=east_west,powered=true]
fill 219 71 0 223 71 0 minecraft:powered_rail[shape=east_west,powered=false]
setblock 201 71 0 minecraft:powered_rail[shape=east_west,powered=false]
setblock 224 71 0 minecraft:smooth_stone
setblock 200 71 0 minecraft:stone
setblock 200 72 0 minecraft:lever[face=floor,facing=north,powered=false]
setblock 201 71 -2 minecraft:oak_sign[rotation=0]{front_text:{messages:['{"text":"Rail Vanilla"}','{"text":"Cart au quai"}','{"text":"Levier: départ"}','{"text":"Pas de train Create"}']}}
setblock 219 71 -2 minecraft:oak_sign[rotation=0]{front_text:{messages:['{"text":"Arrêt automatique"}','{"text":"Descendre du cart"}','{"text":"Retour à pied"}','{"text":"Allée latérale"}']}}
setblock 203 71 2 minecraft:oak_sign[rotation=0]{front_text:{messages:['{"text":"Reset ici"}','{"text":"Descendre d\'abord"}','{"text":"Retour au hub"}','{"text":"Suivre le panneau"}']}}
summon minecraft:minecart 201.5 71.06 0.5 {Tags:["tlc_rail_lab_cart"],CustomName:'{"text":"Cart du laboratoire"}'}
data modify storage tlc_rail_lab:state attempt_complete set value 1b
```

### pack.mcmeta
```json
{"pack":{"pack_format":48,"description":"Synthetic rail diagnostics only"}}
```

**Fabrication hors jeu :** le fichier d’installation contient maintenant les 525 gardes générés une fois, chaque position exacte unique ; aucun runtime ni intégration au hub.