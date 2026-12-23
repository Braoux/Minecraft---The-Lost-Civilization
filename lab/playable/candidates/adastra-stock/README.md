# Ad Astra stock exploration station — candidate, NOT released

Source of truth: this is an independent optional lab for the existing user's spacecraft practice request. #264 native boot evidence concerns Aeronauten + Dimensional Sable, not Ad Astra. Do not mix the profiles, alter Core or use any campaign save. No undertaking to supply four-team gameplay in this stock station; the actual campaign requirement remains separate.

Artifacts: `ad-astra-stock-profile.json` contains official links, published SHA1/SHA512, actual downloaded-in-memory SHA256, exact registry mod IDs and versions. All four artifacts' metadata declare both sides, NeoForge 1.21.1. No binaries copied or retained. The standalone client .mrpack should include the standard modrinth.index.json with minecraft 1.21.1, neoforge 21.1.268, and each file's path/fileSize/hashes/env/downloads only (additional SHA256/source fields stay in provenance). The same four references are used by server. No shaders for first proof.

## Small practical station
Use a dedicated fresh synthetic flat Overworld with 15×15 stone pad support, no blocks 10 high above pad, and independent flat walkway south to a little hub. Native stock 3×3 unpowered dry pad with exact nine part states in `ad-astra-stock-station.json`; spawn one actual stock tier-1 entity, at (0.5,65.125,0.5) on that synthetic pad, no fake player, no automatic launch. Predefined placement mirrors native item height and stock pad part coordinates only; not a claimed player-use test.

`AdAstraStockStation.java` is a compile-only integration helper candidate: closed no players/no forced tickets; complete air/floor/signal checks before any writes; exact registry + 9 part states; exactly one actual stock Rocket, native Common Storage resource filter/capacity and dry-run/nonmutation followed by actual stock transfer, never launch/countdown/teleport. The explicit fuel stock is game-only Creative fixture preparation. No live controller/automatic loop on player runs. The source branch `terrarium-earth/Ad-Astra 1.21.1` uses redstone POWERED on pad to launch if fueled even without a passenger: NO redstone, button, signal or circuit in pad zone. The local player can use genuine mod interaction, no server instrumentation sending launch inputs.

## Next bounded native receipt
One ordinary dedicated hosted server (NOT far-origin GameTest), exact four artifacts + official NeoForge 21.1.268 installer/libraries; prefetch outside fresh restricted runtime, no network/players/secrets. Compile helper separately with exact JARs; use prior safe seed/COLD host architecture from rail or naval where applicable. Fresh disposable world only, exclusive seal and path-specific one-shot. Native seed at post-start after actual loaded area, actual tick samples t20/t40/t60: park pose, same exact UUID, no passenger, no launching/hasLaunched, native tank readback, 9 exact pad states all unpowered, no player/force ticket; maintain full floor clearance, hub signs/route verified. Native save/stop; independent readback/archive allowed only first-party synthetic seed. Cold start from distinct byte-identical clone: no seed or fill calls, same UUID, same parked state and fuel, no passengers, no launch flags or redstone, clean save+stop. Upstream source has different case in raw countdown NBT read/write; no false claim a raw timer survives, rely on actual inactive launch booleans. If any gate refuses stop and preserve failure; no retry unchanged.

Before user release: matching hosted same-path closed Docker smoke, exact references and first-party seed/host receipt; no published port in proof; then an unsealed package source remains blocked until concrete proof. Local actual player mode one dedicated volume and authenticated real names 1–4 whitelist, loopback-only new port 25582 (check conflict first), no OP, no persistent campaign. Use real stock GUI/keyboard, not a fictional crew overlay. Fresh restart/reset generates a new distinct volume, old save preserved, never deletes user data. Provide Prism import reference-only, Start/Stop scripts and FR sign instructions. No automatic launch or migration. Verify stock equipment/oxygen affordance before advertising an off-world expedition; present initial player session as isolated practice (not orbit/landing proof). 

## Qualification distinctions
- Ad Astra stock server boot: not yet performed.
- Native parked stock craft/fuel/pad: source proposal only, not compiled or native tested.
- Actual launch/flight/destination menu/landing/return: untested and intentionally not automated in this increment.
- Client rendering/controls and multiplayer: unverified.
- Flight with four active crew, custom Sable-built vehicle and cross-dimensional transfer: distinct #339/four-post campaign work, never fulfilled by this one-seat sandbox.

Sources (primary official):
- https://api.modrinth.com/v2/version/9pnKHdCG, x99nCLTm, lSbyRD6v, SCkdlli6
- https://github.com/terrarium-earth/Ad-Astra/blob/1.21.1/src/main/java/earth/terrarium/adastra/common/blocks/LaunchPadBlock.java
- https://github.com/terrarium-earth/Ad-Astra/blob/1.21.1/src/main/java/earth/terrarium/adastra/common/blocks/properties/LaunchPadPartProperty.java
- https://github.com/terrarium-earth/Ad-Astra/blob/1.21.1/src/main/java/earth/terrarium/adastra/common/items/vehicles/RocketItem.java
- https://github.com/terrarium-earth/Ad-Astra/blob/1.21.1/src/main/java/earth/terrarium/adastra/common/entities/vehicles/Rocket.java
- Exact published Common Storage Lib 0.0.10 class files: CommonStorage `insert(int,Resource,long,boolean):long`, `isResourceValid(int,Resource)`, `getLimit`, `getAmount`, `getResource`; nested resources `FluidResource.of(Fluid)` and `FluidAmounts.toPlatformAmount(long)`, read-only static source inspection.
