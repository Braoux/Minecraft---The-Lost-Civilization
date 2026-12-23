# TLC — essai vol civil indépendant (alternative, pas Core)

Statut : **candidat compile-only**, pas de mod ajouté au Core/campagne, pas de remplacement d'Aeronautics. Deux appareils civils stock préassemblés : biplan une place, dirigeable deux places. Ce n'est pas le véhicule coopératif constructible de la campagne ni le premier vol spatial à quatre. Aucun pilotage, départ, atterrissage, mouvement, performance GPU, Windows ou multijoueur qualifié.

## Exact artifact reference and source

Immersive Aircraft 1.7.0+1.21.1 exact [Modrinth xO17G766](https://modrinth.com/mod/immersive-aircraft/version/xO17G766), NeoForge release, client/server required. 2,543,237 bytes, SHA1 5cf33cd634a88ec5728668bf13421645f11fbbe4, SHA512 a5dbd47dc22aaaeb7bc0151af98ae8b1c53b41e6fb14ada56586dc721142e51f95a681dff146f2f93df011e63ef74e6cc475be20124713ff2c4134cd2ce66294, SHA256 27c8e60eb1b86eeb12ab916af0d057a08cb64df5cc4a38616a370b42c00a311d. Actual official JAR read in memory and all three pins confirmed. Internal Minecraft [1.21.1,), NeoForge [1,), license GPL-3.0-only; optional controller integrations only, nested MathParser dependency included in JAR. Reference-only Modrinth index; no redistribution or upstream source copied. Exact author tag `1.7.0+1.21.1` [commit 7690eb7](https://github.com/Luke100000/ImmersiveAircraft/tree/7690eb782e8ca3d652a628c8ef74018722f64b0e). Entities.java and Items.java register exactly the two selected IDs `immersive_aircraft:biplane` and `immersive_aircraft:airship`. Exact stock InventoryVehicleEntity public Container interface, getInventoryDescription/getSlots("boiler"), SlotDescription.index/type, stock fuel slot mayPlace, default acceptVanillaFuel=true. Actual data passenger counts 1/2. Source uses only civilian stock entities, accepts only the stock boiler slot for 32 coal per entity, verifies all other slots empty. No optional equipment, extra aircraft, creative inventory, custom piloting or other capabilities introduced. The upstream mod's wider features are not globally removed by this patch; no such claim. Separate lab Adventure rules and no operator access; real player access not activated.

## Structure / FR player signs

Near-origin dry flat runway 96x11, airship pad 17x15, hub and unobstructed links. 1617 exact exterior floor cells, clear flight lanes, four French signs, safe hub spawn and no reset button. Exact stock placements initial only (not motion), registry IDs and class, actual Container.canPlaceItem before insertion, no collisions, fuel 64 total across two entities, actual one/two seats/no passenger. No direct physics, no fake player or control packets. After 40 settling ticks, 21 real contiguous parked/onGround samples require position/drift/fuel/readback within bounded pad, floor and signs stable. Host saves real UUIDs in exclusive fsynced journal after clean save and IO wait; cold mode reopens exact same UUIDs independently, no spawn or reinstall, same bounded stopped readback and separate receipt. Failure stops clone; no real player endpoint. If airship cannot naturally sit stable or if stock fuel slot rejects, HOLD rather than moving or inventing a setting.

Proposed player instructions after gates only: normal right-click mount, sneak+right-click from outside to view boiler/inventory, no setup construction. Official exact tag KeyBindings uses left/right, forward/backward inherited client controls; Space/LShift separate vertical/throttle defaults and R dismount. For French AZERTY, actual client control options must be read/validated; signs intentionally avoid promising fixed WASD. Biplan pilot uses pitch and throttle, airship uses vertical and directional controls; actual takeoff/landing and dismount only at rest must be tested. No player release yet.

## Compile only

`python3 -B tests/civilair-player-host/test_civilair_host.py`: 12 pure source/profile checks, geometry/negatives; no simulation.
`compile_only.py`: exact reviewed rail helper SHA 679c163fc6586efa371f28ecb9de6d7ee1afac08e2c51081bf7099ff22c2f116, official NeoForge installer exact pin, JVM compile source only (reflection on public mod API at future native run); no mod download/runtime. Exact class set and metadata only, temporary project JAR not released. Workflow PR hosted read-only, no persisted token. Java compile pending.

## Future exact seed+cold one-shot runner and ZIP

Review source/compile first. Separate free disposable hosted runner, immutable parent and sole arm workflow exact push owner/branch/actor/deadline/attempt, read-only/no persisted credentials. Prefetch official NeoForge installer and only pinned Immersive Aircraft (one required mod) from reference, verify SHA1/SHA512/SHA256/size, exact artifacts, static javap public API / stock registry/data evidence; no Core or other mods. Then closed network+PID namespace, loopback only, no published port, empty whitelist/ops, no real/fake actors, no secret, fixed log/time/tree caps and owned child cleanup. Actual properties:
```
level-name=tlc-civilair-fallback
level-seed=407170
level-type=minecraft:flat
generate-structures=false
server-ip=127.0.0.1
server-port=0
enable-query=false
enable-rcon=false
enable-status=false
enable-jmx-monitoring=false
online-mode=true
white-list=true
enforce-whitelist=true
max-players=1
gamemode=adventure
difficulty=peaceful
spawn-monsters=false
spawn-animals=false
spawn-npcs=false
```
Fresh root basename tlc-civilair-fallback-<32 hex nonce>, real cwd and child world, no level.dat/old files initially; root VM properties -Dtlc.playerlab.civilair.armed=true, .mode=SEED, .nonce and .root. Exact root .civilair-seed-seal ASCII lines TLC_CIVILAIR_SEED_ARM_V1 and nonce (final LF). Host consumes exclusive attempt before 40 radius2 forceTicks=false tickets; 200-tick bounded readiness, no missing tick tolerance. Exact marker ordering:
- TLC_CIVILAIR_HOST_ARMED mode=SEED tickets=40 players=0
- TLC_CIVILAIR_SEED_INSTALL floors=1617 signs=4 civilian_entities=2 fuel_per_entity=32
- TLC_CIVILAIR_SEED_PASS same_uuid=2 idle_samples=21 actors=0 fuel=64 gameplay=0
Require actual exit0 + exact ordered stop/save and no actor. Snapshot stopped source with strict observed allowlist, no links or player/secret/log/config, exclude exact root session.lock without opening/altering source; do not assume unknown mod files safe. Proof journal nonce+canonical distinct UUIDs. Separate cold root with same nonce, copied exact indexed world (no session.lock), copied attempt/proof, no seed seal, .civilair-cold-seal ASCII TLC_CIVILAIR_COLD_V1 + nonce + plane UUID + airship UUID each on lines and final LF, JVM .mode=COLD. Actual cold markers:
- TLC_CIVILAIR_HOST_ARMED mode=COLD tickets=40 players=0
- TLC_CIVILAIR_COLD_IDENTITIES same=2
- TLC_CIVILAIR_COLD_PASS same_uuid=2 idle_samples=21 actors=0 fuel=64 gameplay=0
Require clean cold stop, same IDs/fuel, source file index unchanged.
Only then reviewed archive gate (exact allowlist, CRC, size/hash/path uniqueness, no credentials or user/campaign records), client `.mrpack` ZIP reference JSON only, host JAR plus world, same-path Docker smoke and actual Windows/authenticated player mode based on existing #318 isolated launcher pattern. User trial requires actual player entry/no operator, stock controls/FPS estimates only after real tests. Safe reset later authenticated at hub only after both aircraft parked and unoccupied; clean stop and new immutable seed generation retaining old volume. No active reset here. No alternate source activation, no player port, no GitHub write/runtime in this candidate.

## Road fallback R&D only

[Ultimate Car Mod pdJf8Ces](https://modrinth.com/mod/ultimate-car-mod/version/pdJf8Ces) NeoForge1.21.1-1.0.46 beta (latest matching), exact official JAR 2,687,652B SHA1 67dea2fc55c71b25caf934e38b51c68e8f7a5516, SHA512 8cdf98c82f58c0175c28016c7e43ce1af388be784c4ddab8b9d74982bf79e476261737aef65527469b23d860cf7c411435a0d1505df9b5937a4c2dc3053dcf50, SHA256 31fd3e6e3cfeeb21dd0b6cd94d2625893b3873dbc81b5460f98023b6611cade8. Actual artifact verifies MC[1.21,1.21.1], NeoForge>=21.0.57-beta, client+server, optional JEI/Jade/TOP only, ARR (references only, no redistribute). Stock registry lang `entity.car.car`, workshop/parts, actual artifact constant pool shows TileEntityCarWorkshop.spawnCar/createCar and separate entity fuel/battery/parts, official [workshop docs](https://modrepo.de/minecraft/car/wiki/car_crafting) plus [operation](https://dev.modrepo.de/minecraft/car/wiki/vehicle_operation) describe workshop-built car starts with fuel+keys, R start and canister. Exact gas-station fluid tag car:bio_diesel. A generic bare entity summon is not proven fully configured. Hold road candidate until exact workshop API/parts/keys and actual native test, no mixing into this air profile. Aircraft alternative simpler first.
