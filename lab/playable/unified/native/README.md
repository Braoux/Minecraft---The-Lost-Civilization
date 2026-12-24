# #546 — first native common-world candidate (closed, not a player host)

This increment composes the exact audited Core mods and three historical
fixture functions into **one new synthetic Overworld**, with the generated
19-pad hub and the existing Create and Vanilla rail coordinates. It does NOT
import previous worlds. The old hubs, tick functions, player teleport and
reset commands are deliberately excluded from the five-file closed datapack.
All pads remain grey; no player access/qualification or pack release.

The disabled-by-default Java host owns the only installation attempt.
It checks flat world identity, dedicated closed loopback profile, exact Core,
zero actors, absence of previous blocks/entities, storage/fixture state, and
bounded native region tickets (28 chunks). It verifies all 3,721 hub floor
cells and 19 signs, the original native Create kinetic/score oracle and the
rail 1,914-cell halo / 204-block oracle. The rail install is called once.
The two banks are in the same server, level and save.

Seed: require actual active transmission while rail is parked; native lever
stop/resume while the same cart stays parked; rebuild only the Create volume
with hub and station sentinels and same rail cart; drive the exact Vanilla
minecart via native redstone lever, observe actual completed entity ticks,
midpoint, >=15 blocks and 21 stable ticks while Create remains active. Require
refusal with a foreign body, then isolated administrative reposition of the
same cart; 45 more parked ticks with Create active. No fake player, no movement
via teleport, no replacement cart. The reset is a closed native witness, not a
player-accessible reset. Save and stop. Cold: open a byte-exact copy, require
the same UUID and both mechanisms/hub at 40 and 80 ticks; stop and confirm
the original is unchanged. No raw UUIDs or game logs published.

Offline tests check build inputs, exclusions, source activation pins and
fail-closed parser. Native proof only via a **fresh** exact owned branch with
the specified one-shot wrapper and hosted runner, explicit source hashes,
deadline, no extra changed source and no credentials in the game namespace.
The prior rail and camp helper source is reused at its exact hash; the runner
never invokes the earlier bank's entrypoint. No artifact release from this
proof. A successful result qualifies only the two banks on an isolated
server, not interaction, safety of player routes or all-mod compatibility.

## 24 décembre — preuve Core réussie
[Run 51537757583](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51537757583)
(socle 0e3e81a26f865bcda892a827d1f240d25f4e5964) : **seed/cold natif
réussi**, rail 18,521 blocs (21 ticks stables), Create actif pendant trajet,
arrêt/reprise/les deux resets, refus du corps étranger, même UUID, hub intact,
37 fichiers, origine inchangée, 0 joueur/client/routes/release.
Le test d'union est le prochain incrément, pas une promotion joueur.

union_profile.py tire les neuf JAR serveur des références exactes auditées.
Sodium est exclu uniquement du serveur (déclaré unsupported) et examiné
séparément, jamais effacé d'un ancien profil. Métadonnées de dépendances
Sodium et JAR imbriqués bornées ; candidat client sans Sodium reste
expérimental et non autorisé si une dépendance client le requiert. Le
profil natif union exige en plus les versions Deep Seas + High Seas,
Immersive Aircraft, Ad Astra + trois bibliothèques et onze dimensions
Ad Astra chargées. Le même test Create/rail doit réussir avec l'union.
Aucun test serveur ne prouve un client graphique compatible.

## 24 décembre — union serveur réussie et obstacle client identifié
[Run 51538599269](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51538599269)
sur le socle 4c195e92bfb39cfe3fec294e352c7604416302e1 : union neuf JAR,
dix IDs/version de mods vérifiés, onze dimensions Ad Astra, 19 IDs déclarés
dans le metadata top-level/imbriqué. Même proof seed/cold Create + wagon,
18,521 blocs, resets, même UUID, 82 fichiers, origine inchangée. Aucun acteur,
client, route activée ou release. L'ancienne version Sodium 0.6.13 ne peut
pas être simplement supprimée côté client : dépendance required de
create_submarine, côté CLIENT, range * ; Sable incompatible avec
(,0.8.12-alpha.2+mc1.21.1), Veil optional avec [0.8.12-alpha.2+mc1.21.1,).
Décision : rechercher et qualifier un remplacement exact, sans toucher
les anciens profils.

TransitSafety : correction du retour rail vers 206/71/2 (quai réel),
contrats de sept volumes, protection par AABB entière, morceaux de sol
sturdy exacts, chunks + marge déjà tickants, collision native et corps
étrangers même si leur origine est hors de la case. Les retours restent
possibles lorsque seule la station est désactivée. Le contrat transfer
est une méthode non enregistrée, hors du harnais fermé : il exige un
ServerPlayer authentifié en adventure, non-admin, sans passager ni main
occupée, vérifie le corps réel avant et après. Aucun accès joueur activé.
Prochain run : sept corps natifs de taille joueur et refus négatifs réels,
cold sans mutations, aucune simulation d'un clic ni d'un trajet joueur.

[Run 51539278723](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51539278723)
refused transit phase 6 after both bank oracles passed. The bounded diagnostic
[51540034610](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51540034610)
identified point HUB / expected OK / actual FLOOR: coordinate 0/71/0
was exactly over the central grey camp pad. Fix landing to 0/71/5,
outside all pad and sign cells, retain full strict floor/body guard.
No runtime elevation, substitution of floor witness, or safety relaxation.
Fresh seed/cold proof required.

## Incrément stock commun (candidat, non qualifié)

Le prochain exécutable fermé exige la seule union serveur (neuf JAR, dix identifiants). Le host ajoute deux fixtures de stock dans les réserves existantes : vol civil x=4096, piste et quai 1 617 blocs, biplan et dirigeable, 32 charbons chacun ; espace x=-768, plateforme 15×15, pad 3×3, fusée tier 1 et 3 000 mB de carburant. Le contrôleur commun charge 72 chunks, atteste trois UUID privés, relit les états et les compteurs de ticks natifs sur deux échantillons, puis sur deux échantillons à froid sans réensemencer. La preuve attendue inclut Create et rail, mais ne couvre ni pilotage, ni lancement, ni route joueur, ni publication. Les preuves historiques à deux stations restent attachées à leurs SHA et runs exacts. La compilation nécessite les JAR exacts vérifiés.

Première tentative [51540959177](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51540959177) refusée à la compilation : Common Storage encapsule les trois sous-modules data/lookup/resources. Reprise de l'extraction exacte déjà éprouvée par tests/adastra-stock/compile_only.py, réservée au classpath de compilation, sans modifier ou dupliquer les JAR runtime. Nouveau run obligatoire.

**Stock commun qualifié :** [51541410935](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51541410935) vert sur SHA e29ab642… ; quatre stations dans la même sauvegarde, 72 chunks, 100 fichiers source inchangée, trois identités stationnaires et leurs carburants, ticks natifs et reprise à froid, Create/rail et transit toujours verts. Aucun pilotage, route joueur, vol, voyage ou release.

**Candidat foyer/découverte :** réutilise la recette camp exact SHA256 b1291f8… (307 blocs, 4 conteneurs, loup/chat non apprivoisés) en (-768,-1024), et les huit blocs neutres en (-1792,1024). Aucun changement du spawn commun. Une seule pose, deux UUID animaux scellés séparément, reprise à froid et deux échantillons de ticks réels. 82 chunks cibles, six stations attendues; aucune interaction, quête, consentement, apprivoisement, cuisson ou route joueur prouvés avant test spécifique.

[51542261546](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51542261546) a compilé les 12 classes mais refusé seed à stocks_install avant pose foyer/découverte. Incrément diagnostic : codes bornés pour le gate stock, détails API Ad Astra et sous-étape aviation, phase camp ; aucune garde supprimée, aucun contenu privé émis. Ne pas déclarer six stations prouvées.

[51542784971](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51542784971) diagnostic : `space_seed/rocket_count`, pas de preuve du nombre exact avant correction. Les blocs étaient tickables mais la visibilité des entités n'était pas attestée. Nouveau garde requiert `ServerLevel.areEntitiesLoaded` et `isPositionEntityTicking` sur les 82 chunks pendant trois échantillons consécutifs avant toute mutation (API 1.21.1 : https://mappings.dev/1.21.1/net/minecraft/server/level/ServerLevel.html). Le contrôle immédiat exact et les mêmes UUID/fuel restent inchangés ; si refus, marker borné du nombre visible/lookup/états natifs.

**Six stations prouvées :** [51543708740](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51543708740) vert, 82 chunks blocs + entités, 113 fichiers source inchangée, foyer et découverte relus, 2 mêmes UUID animaux et progression native des ticks. Aucun joueur, trajet ni interaction.

**Train Create candidat :** reprise du code Train290Seed (stationnaire, rail 128 blocs, deux gares natives, 21 blocs de wagon, deux sièges et contrôles dans les deux sens) à (768,1024). Un seul propriétaire commun des tickets, spawn et arrêt. Assemblage natif unique, contrôle à froid du même train et position, support des trois dépendances imbriquées Create exactes de compilation uniquement. 98 chunks, 7 stations attendues; aucun pilotage ni preuve coopérative. Ne pas promouvoir sans nouveau run. L'environnement local s'est déconnecté : vérification CI requise.

**Train Create vérifié :** [51545049311](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51545049311) vert au SHA 5884d839… (13 classes), assemblage unique natif, 128 rails, 2 gares, 21 blocs, 2 sièges et 2 commandes, 21 échantillons stationnaires, même identité et position au cold. Sept stations, 98 chunks et 122 fichiers source inchangés après clone froid. Aucune conduite, coop, route ou release. Ce résultat résout l'incrément train stationnaire seulement ; équipage #120 séparé.

**Train équipage candidat (8e station, non qualifié) :** réutilisation de la fixture historique TrainCrew120Seed et du contrôleur de train déjà éprouvé, avec deux instances disjointes à (768,1024) et (1792,1024). Le second débute uniquement après les 21 échantillons stables du premier. Vérifier les deux identités exactes, graphes distincts, 128 rails par zone, 3 gares/25 blocs/4 sièges/2 commandes/2 barils montés pour l'équipage ; dépôt 2 charbons, cargo 3 lingots et emplacements vides conservés. Une seule autorité pour les 114 chunks, les captures de reçus et leur copie froide ; mêmes deux UUID, aucune mutation de la source. Aucun probe de consommation/transport, joueur, route ou pilotage collectif. Le registre de preuves reste à sept stations jusqu'à une preuve native réussie.

**Train équipage vérifié :** [51549347445](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51549347445) vert au SHA 46b3ab7c… ; 8 stations, 114 chunks blocs/entités, 132 fichiers source inchangés après clone froid. Deux trains et graphes distincts, mêmes UUID et positions, quatre sièges et deux contrôles, 25 blocs, 128 rails, trois gares, deux stockages embarqués et contenu préservé. 21 échantillons stationnaires. Pas de pilotage collectif ni de consommation/transport vérifiés, aucun joueur ni route active. Ne pas promouvoir en jouable.

## Candidat terrestre commun (#289, #546)

Le châssis terrestre de 53 blocs déjà qualifié en banc indépendant est construit
**dans le monde commun**, au centre de la réserve x=768, z=0, à la hauteur
native historique. La recette et le témoin GroundPlan/GroundWitness sont relus
à leurs SHA256 exacts et remappés de package à la compilation seulement.
Pneus, moteur vide, fréquences et quatre freins restent natifs ; huit charbons
sont accessibles dans le coffre du banc. Aucun monde ou UUID antérieur copié.

Le propriétaire unique SableLedger exige le conteneur vide avant première
mutation. Il contrôle l'égalité de l'ensemble des UUID, la cardinalité et le
BitSet natif, une seule nouvelle allocation et la préservation des anciennes
allocations. Le reçu privé UUID/slot est copié avec la sauvegarde fermée ;
le cold relit le conteneur sans réassemblage. Les 146 chunks incluent le
périmètre sol. Les deux vérifications seed et cold exigent le même corps,
les 53 composants, quatre freins, le coffre et les oracles des huit autres
stations. Le parseur refuse des marqueurs absents ou des allocations en trop.
Il s'agit d'un candidat de stock fermé, non d'une preuve de traction,
de commande, de reset ou d'interaction joueur. Les futurs corps naval
et sous-marin devront être ajoutés au registre par une mutation séquentielle,
avec fréquences indépendantes, volumes séparés et témoin des corps déjà présents.

Client [51550553946](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51550553946) :
mêmes dix JAR et index, thread de rendu atteint, 141679 octets privés,
360 s / exit124, aucun titre. Le diagnostic natif identifie une signature
de bibliothèque partagée manquante (famille inconnue) dans un contexte
render/ERROR ; aucun lien causal ni identifiant de bibliothèque démontré.
Le client et la release restent bloqués, sans conclure à un conflit des mods.


**Sol commun prouvé** [51562140167](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51562140167)
sur 6b6bb1b6… : 20 classes compilées, 146 chunks, neuf stations, même corps et
slot Sable, 53 composants, quatre freins, huit charbons, 141 fichiers source
inchangés; aucun acteur, accès, conduite ou archive.

## Candidat naval commun

Le bassin et les 58 cellules du bateau #294 reprennent le RLE exact
fd590779… (18060 garde, 2319 solides, 6003 eau), translatés au centre
(768,-53,-1024). Installation après le sol, deux identités et deux slots
distincts dans le registre commun, preuve du sol avant et après assemblage.
Le bateau doit s'enfoncer par sa physique native, conserver 81 échantillons
de pose bornée puis 20 échantillons stockés, 3 sièges, un moteur désactivé
avec 8 charbons, quai et trois panneaux. Le cold relit les deux reçus,
sans aucune mutation supplémentaire. 162 chunks ; neuf précédentes preuves
restent obligatoires. Candidat, pas de test pilotage, transit ni publication.

[51563287940](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51563287940)
a compilé les 23 classes, atteint 162 chunks, assemblage et anciennes preuves
Create/rail, puis refus `naval_seed / settle`. Aucun seed/cold accepté.
La garde est maintenant découpée sans changement de seuil (identité,
état coque, BE étranger, carburant, contrôles, nombre, position, fenêtre,
layout et profondeur). Seules des mesures relatives bornées, en mm,
du dernier échantillon lu, le nombre de ticks et de samples sont émises
sur refus ; aucun UUID, chemin, coordonnée absolue ni log brut.

### Naval guard disambiguation
Run 51565893045 failed with the last completed pose tick 154, 35 stable samples,
dx 315 mm, dz 4 mm, drop 2877 mm, height 1014 mm, steady horizontal 0 mm and
vertical 22 mm. These reported values are within the existing pose tolerances,
so the last gate may be stale rather than an actual settle-window violation.
Next run distinguishes host tick budget, scope, foreign entity count and fixed
family, and tick state, without removing entities or relaxing any guard.

Run 51567548663 again refused with measured stable pose (tick 138, 19 samples,
0/22 mm deviations) and zero foreign entities. The host still had a stale
naval stage while checking the wagon, so the next run separates actual cart
identity and tick observation, including its bounded tick-gap marker.
No guard or physical tolerance is relaxed.

Run 51568245399 identified the actual failure: parked cart phase 6, tick count
257 -> 257, Post count 254 -> 254, no same-game-tick event. This is not a naval
pose fault. The revised closed-host oracle requires contiguous actual ticks
through rail motion/reset; while fully parked only, an exact zero/zero missing
tick may be observed (maximum 8 total, 2 consecutive) without counting it as
a witness. Geometry, identity and parked checks still apply every server tick.
After all stocks are ready, require 45 real witnessed cart ticks, log gap count
and refuse larger/mismatched gaps. No manual entity ticks and no player proof.

Run 51568855105 still refused in cart_tick phase 6 after the bounded-gap
experiment. The closed host was crossing the native empty-world idle
threshold (hypothesis to verify); 1.21.1 ServerLevel exposes resetEmptyTime().
Restore the strict contiguous tick oracle, including all 45 parked actual
ticks, and reset the native idle timer once per bounded QA server tick after
the full guard. No fake player, forced chunks, direct entity tick, modification
of player server or world, or weaker gap acceptance. The next run must prove
native entity work actually continues.

**Positive runtime evidence:** 51569626177 passed seed + cold, 162 chunk
witnesses, 149 unchanged source files, ten native stations. The real cart
completed 45 strict final tick samples with zero gaps. The two Sable bodies
are distinct: boat has 58 hull blocks, 3 seats, 8 coal, disabled engine,
20 idle samples, preserved after cold. No player or routes. This supports
the empty-world timer explanation and validates the bounded QA remedy, not
a claim of live player control or release qualification.

## Reconciliation of 11 native stocks, strict export HOLD

The exact #594 source lineage was tested at parent
`53376ee030b6f5989594b28e81dc52267cbfeeff`, trigger
`675e3dca54249861480ec77124671f43220eeb6e`:
[run 51580297145](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51580297145)
passed 11 stations, 178 held chunks, 157 unchanged source files, distinct
three Sable bodies and 21 samples of the common submarine stock. No players,
client, routes, piloting, diving or release. The common submarine fixture is
203 cells, dry hull 199, 4,117 static blocks, four boards, 1,624 corners,
17,383 water cells, 32 wet ladders, four motors with downstream zero.
This source reconciliation on main 28d1994 retains that exact host Java,
submarine adapter and 11-marker parser; runner adds an explicit export HOLD.
It is an **integration candidate**, not a new successful native run after
integration. The historical ten-station evidence.json is preserved, rather
than relabelling that old run as 11.

**No eleven-station export is permitted here.** The immutable earlier ten
export authority remains source
`9d8e43c13b22e82c4435610461a871bf26875a7b`, trigger
`53f2a39c2eaf58eb5ed83d705bb3c448935fa19e`, exact
`ci/546-unified-seed-export-state-retry-once-20261224`
workflow. Do not retarget that trigger or pretend its original tree has
changed. The current native runner rejects TLC_UNIFIED_CORE_EXPORT=yes
before prefetch, with `TLC_UNIFIED_EXPORT_REFUSED gate=eleven_export_hold`.
The historical ten-station exporter and its strict archive tests are
untouched, including all three exact disarmed CommandStorage NBT checks,
bounded/traversal/no stale-page checks, exact pack, no actor scope.

A separately reviewed eleven-station export adapter must require the exact
new `.sub415-stock` marker (UUID and slot, same bytes on seed/cold), nine
markers, eleven distinct nonzero fixture identities and **three distinct**
Sable slots and occupied region records (old exact countR==2). It must
verify the real third body storage family/pages and ownership; no speculative
expansion of Sable region/file patterns or data allowlist. Existing exact
data allowlist includes create_submarine_breaches.dat and
plant_physics_registry.dat; their presence alone does not establish a new
world export. Review actual new inventory delta and exact native formats,
preserve traversal/path/identity/no-stale/data guards, deliberately version
eleven-station archive/proof schema and downstream launcher/receipt checks.
Keep the old ten schema, proof, and source references intact.
