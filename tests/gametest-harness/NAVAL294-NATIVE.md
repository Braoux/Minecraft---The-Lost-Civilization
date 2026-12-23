# #294 — native naval assembly and settling diagnostic (candidate)

Opt-in `-PtlcNaval294Probe=true`, no runtime on PR. Uses exact public RLE fixture fd59077972baf33f92255672dd3344219712a158f7d8afe26d3a7842ee92433f (49 984 bytes) in a 37×14×45 explicit-air synthetic NBT pad. Fail closed if registry/properties, guard, stage or capture volume differ. No campaign or real player world. Only Minecraft 1.21.1 / NeoForge 21.1.268 / Java 21 and exact separate Deep Seas 3.2.0 plus pinned Core can qualify this probe. No change to Core.

1. Verify 18 060 empty cells, disjoint placement of 2 319 solids, 6 003 water sources and 58 hull blocks. Require exact states after 20 ticks.
2. Sable assembly of precisely these 58 cells, same UUID/plot/dimension thereafter, source empty; 3 mapped seats and exact engine. No driver, fuel, input or player. Surrounding fixture exact after the test.
3. Bounded same-pose telemetry and 81 consecutive settled samples; conservative surface-band descent. Marker SETTLED_POSE_DIAGNOSTIC_PASS **does not prove flotation**: full transformed hull corners, floor/wall clearance, actual water contact, motor clearance, negative grounded control and stable tilt remain separate.
4. Fuel/combustion, real helm/passage/stop/reverse/turn, passengers, authenticated cooperation, cold reload, reset and actual station remain separate, not implemented or validated here. No fake player, driver injection or teleport motion to claim success.

Only compile, fixture hash and opt-out are checked by PR CI. Native activation requires an independent exact reviewed one-shot on a closed ephemeral hosted runner; first resolve ground #289 setup failure before using a related runtime initialization path. Report individual failed stages without lowering acceptance bounds. No user trial or station promotion.

Offline generation twice identified identical NBT SHA256 `ac3f70263e1cacf738d5aeb368352e77d65718b741d1a28fa7e21af4cd4005f9`; same RLE hash and absence of both generated assets after opt-out. This does not execute Java or Minecraft.

Accesseur conteneur : le test terrestre #313 a réellement franchi la liaison publique exacte par descripteur Sable serveur. Cette sonde reprend le même accès public et gardes niveau/identité/fraîcheur, sans fallback ni recherche privée. Pas de preuve navale à partir de la seule réussite terrestre. Runtime propre et distinct requis.
