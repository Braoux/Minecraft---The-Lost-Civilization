# TLC #546 — native stock transit geometry, candidate only

Baseline immutable main c8e77ff3d034e2f67202fc46cdd13c4f5c751420, eleven-station native seed+cold #602 (run 51580297145), independent of the newer partial 12-station weather branch and exporter lot. The submarine stock is now native closed-qualified in this baseline; no real dive or human route. No route, player host, authentication change, command, teleport, in-game menu, stock mutation, or runtime executed here. Existing eleven-stock native result remains unchanged.

## Reservation-derived endpoint map

Feet block, not vehicle center. Each hub pad uses the existing 19 labels and gray concrete floor. All coordinates derive from the actual common-world builders or their exact pinned fixture, not a proposed route table. Each candidate entry/return is within its authored reservation and has a 1-block halo in the existing closed host chunk ticket set (including the previously integrated #415 sixteen chunks).

| Bench | Hub pad (feet) | Entry (feet) | Return (feet) | Exact floor | Evidence/limits |
|---|---|---|---|---|---|
| Ground | 0,71,-20 | 786,-58,36 | 786,-58,49 | stone | Authored ground floor, outside current closed Sable body envelope x<=784, adjacent to sign; current seed writes floor, does not independently read back these endpoint cells at cold. |
| Train | 20,71,-20 | 772,-59,1029 | 774,-59,1029 | stone_bricks | Exact station A lower walkway z+5; platform native readback exists, no human dismount. |
| Crew train | -20,71,-10 | 1796,-59,1029 | 1798,-59,1029 | stone_bricks | Same lower walkway, avoids crew depots z+6 and raised platform; exact platform readback, not player role proof. |
| Naval | -10,71,-10 | 755,-51,-1027 | 755,-51,-1021 | spruce_planks | Exact RLE solid quay, away from three signs and hull source; native asset readback exists, real boat dismount still unknown. |
| Submarine | 0,71,-10 | 1792,-31,-1053 | 1794,-31,-1053 | stone_bricks | Translated #415 exact dry platform (local x0/2,z-29), outside basin and four signs. Stock has closed seed+cold proof, endpoint not yet checked natively. |
| Civil air | 10,71,-10 | 4096,71,-16 | 4098,71,-16 | stone_bricks | Exact existing HUB and adjacent landing square, no runway/airship collision assumed; actual landed/dismounted flight not qualified. |
| Space | 20,71,-10 | -773,65,4 | -772,65,4 | stone | Exact 15x15 platform away from launch pad and parked rocket. Ground-only: no orbit/other dimension return, actual launch or flight claim. |
| Discovery | -10,71,0 | -1792,-60,1024 | -1792,-60,1026 | dry grass | Explicit neutral eight-block fixture floor and air readback; no discoveries or consent proof. |
| Camp | 0,71,0 | -764,-60,-1017 | -764,-60,-1016 | dry grass | Exact two consecutive walk points in original generated fixture route, outside animal pens; no player/animal handling or actual UI. |

Common hub destination (0,71,5) existing smooth stone.

## Native witness contract

- Fixed point identities only; one-block horizontal by two-block vertical destination zone, actual full body finite and within it, exact feet level. Standing witness from native EntityType.PLAYER dimensions, not an actor.
- Exact physical checked block state from loaded section, plus projected state. An underwater Sable/Deep Seas projected AIR cannot qualify missing physical dry air. Exact full-block sturdy floor; all body cells exact air, no fluid/BE, world boundary and adjacent chunk/entity tickability checked.
- noCollision, native entity query with exact except actor only, and conservative world-space bounding boxes of all loaded Sable bodies. Exact occupied/loaded count required; uncertain native ABI or inventory yields refusal. This can cause a conservative refusal if a remote body's allocated slot exists but body is not loaded. A future player owner must establish safe local physical bounds and chunk-lifetime design without weakening fail-closed behavior; do not make route available solely because this closed witness passes.
- Exit precondition: real player on ground, not passenger, carrier, swimming, flying, sleeping, spectator or dead, in same level and connection roster. Check actual actor AABB and standing AABB at exit. A real Sable rider standing on moving hull is still refused by projected hull collision. This read-only helper does NOT authorize anything or assert vehicle motion stopped. Future owner requires authenticated identity, active/current fixture proof, actual safe dismount/stopped condition and independent postcondition, session/route report. Reject rather than move if unavailable.
- Static audit proves authored coordinates and source-defined chunk coverage, not an in-game endpoint witness. Integrated candidate performs two static-standing native readbacks for each of 27 points in seed (park ticks 24 and 45, second after original transit restores) and cold (tick 40 and final, after original seven checks). Every point must return OK for the complete native standing AABB and BODY for an oversized translated AABB, both samples. No geometry mutation for these negatives. Native actual three physical Sable projected boxes each yield OVERLAP (not unknown ABI); the actual existing biplane, airship and rocket bounding boxes each yield a foreign refusal on a narrow slice intersecting the body but excluding entity origin, twice. Any failure reports all 27 point outcomes, with distinct station/pad/entry/return, sample number, standing/oversize status SAFE or REFUSED, plus actual-native negative refusal family; parser prioritizes bounded matrix diagnostics. No partial matrix succeeds. Existing seven original transit floor/obstruction/foreign checks remain exact, original 11 station marker projection pinned. Never activate any route/label/trigger from this helper.

## Verification performed

- 12/12 portable fixture/transit tests (test_stock_transit.py), including all 18 endpoints, nine hub pads, exact authored reservation/mapping and chunk halos, no route activation calls and negative source guard checks. 26/26 closed tests, including exact normalized historical eleven marker hashes and refusal of missing/reordered/false positive point results (38/38 combined).
- Java 21 full closed host compilation succeeded on 17 source files against exact nine union mod pins + nested compile dependencies + cached 21.1.268/Minecraft; exact class roster 35. No Minecraft runtime.
- No native run; no player/authenticated transfer; no driving, flying, diving, orbit, boarding, dismount, or client proof.

Inert wrapper remains separate from .github/workflows until reviewed parent SHA/deadline and explicit seal chosen. No export candidate affected. A dry landing cell does not establish an entire player walking route, human dismount, or active route authority.
