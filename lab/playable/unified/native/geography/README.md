# #123 geography stock subreserve — source only, not a native qualification

The current 19-pad common plan has no separate geography ID. #123 belongs to
**Découvertes** and Train Create. This neutral fictional subreserve sits inside
the existing Discovery box, away from its exact eight-block discovery fixture
and all other stations. No hub, plan, owner, pack, route, export or campaign
change is made by this source lot.

## Exact source lineage and fixture

- Prior fictional relative plan `tests/geography-lab/GeographyPlan.java`,
  SHA256 `e161f74699e48fdc4fde6b2be4325752ee348463fde4d06e8c84c192483ec100`;
  exact bytes except the one package relocation to `fr.tlc.unified`.
- Relative 490 unique layout cells, 17 pedestrian centerline cells and 17
  Vanilla rail cells, two one-block rises (two total ascent), two endpoint
  levers and two independent reconstruction workstands. Four exact prior
  French signs make 494 authored cells. Two barrels receive one stone each,
  other slots empty. Positive target remains air; conflict target remains
  oak planks, neither action is executed. One empty Vanilla minecart is
  spawned on the unpowered departure berth.
- Prior standalone #123 source and reviewed v3 candidate had only compile/
  layout evidence. Reuse its exact local signs, stock predicates, rail geometry,
  conflict sentinel, cart identity/position/velocity and cold readback idea;
  **no claim of prior native driving or build action**. Remove the prior
  standalone spawn relocation and player interaction branch.
- Fixed synthetic anchor (-1904,-60,1104). Envelope x[-1915,-1893],
  y[-61,-55] including unchanged grass support, z[1101,1113]. Discovery
  bounds are x[-2048,-1537], y[-64,319], z[768,1279]. The existing discovery
  fixture envelope is x[-1802,-1782], z[1017,1034], disjoint. Four base chunks
  (-120,68),(-120,69),(-119,68),(-119,69). Exact common owner source at
  cd82fe49 has 178 prior base chunks; these four add to 182 for that lineage
  (weather has separate dimension/owner and must not be conflated).
- No direct player method, event registration, teleport, button handler,
  worldgen, block action outside fixed envelope, foreign entity adoption,
  spawn setting, forced chunk acquisition or mutation to existing saves.

## Future exact closed integration (not implemented here)

The reviewed common owner already enforces its active source pin, exact
disposable world/root/nonce/seal, selected closed datapack, rules, zero
actors, loopback and exact mods. The helper adds its own closed-world scope
guard (seed 5462026, Overworld, flat generator, auth configured, port 0,
empty roster/ops/actors, no forced chunks, no campaign mods); it has no
standalone entrypoint or event subscription.

1. Add only its four expected Overworld chunk positions to the owner-owned
   ticket set and wait for both block and entity readiness (native
   `getChunkNow` and `areEntitiesLoaded`). No private chunk tickets.
2. Instantiate only after the owner's fresh seed attempt and scope checks.
   Before any edit, verify all 1,794 envelope cells are air, all 299
   unchanged support cells are grass, no block entities/actors/foreign
   entities. Set quarantine before first write. Verify 494 exact cells,
   remaining air, block-entity roster, four signs, both full 27-slot
   inventories and positive/conflict targets, original common spawn,
   native cart identity and initial berth. No teleport or world spawn edit.
3. Save the returned nonzero cart UUID in a **new owner-exclusive** ASCII
   synthetic marker `.geography-stock`, canonical UUID + LF, distinct from
   every existing stock identity; never a player ID. Do not copy over
   previous marker or retry failed partial seed. This new marker/family is
   not yet admitted by the current ten-station export schema.
4. Following a bounded native settle, beginObservation and require exactly
   20 consecutive native parked-cart samples with game time and entity
   tickCount advancing by one, exact UUID and no passengers, finite
   position/motion, square speed <=.0025, at prior parked berth tolerance.
   Full layout/stock/spawn readback at observation start and end. Owner
   uses its existing verified idle-timer guard and actual server ticks;
   never fake ticks, force motion or reset a vehicle. A gap or refusal
   terminates the owned generation, not a retry or relaxed threshold.
5. Clean save/stop, exact world inventory and marker snapshot; clone to
   independent cold execution root. In cold mode read the exact same UUID
   through the owner marker, `cold(UUID)` binds it without editing. Wait
   chunk/entity readiness and repeat the same observation; no respawn,
   no reinstall, no reconstruction action. Verify original world inventory
   and markers unchanged; only then document native stock evidence.
6. Owner may emit one bounded aggregate, e.g.
   `TLC_UNIFIED_GEOGRAPHY mode=seed|cold cells=494 plan=490 signs=4
   rail=17 road=17 rise=2 reserves=2 stock=2 idle=20 same_uuid=1
   spawn_preserved=1 players=0 routes=0 work_actions=0 release=0`
   after all native gates; no raw UUID, coordinates or player data.
   New native evidence and independently reviewed export scope required
   before any archive inclusion or station-status change.

No route navigation, rail launch/travel/stop/return, authenticated
interaction, conflict refusal, construction debit/durability, long-distance
journey, real regional geography or confidential author-window evidence
is claimed. #123 and #238 remain open. No human test or runtime was run
for this source lot. Only Java21 compilation and offline source/layout
checks qualify here.
