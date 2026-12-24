# #120 / #407 — collective airship decision after native tests

**Decision: park fast cruise and touchdown/docking; continue play-first.** No new geometry, automation, runtime or GitHub change in this decision lot. Keep historical fixtures and all evidence. Ground64 + train are the next play-session priorities, not conditional on airship completion.

## Real native evidence (Core, zero players)

| Slice | Actual result | Limit |
|---|---|---|
| Low-speed 687-cell craft, V6 51600752549 / 159488634599 | Stable native translation 17.306 blocks in 160 ticks, max reported speed2.489 blocks/s, up≥.983; original 48 blocks / 6 b/s target refused | Not full speed, no player evidence |
| V7 51601917967 / 159492525452 | Same 17.306 blocks, mean2.163 b/s, alignment1.000; actual native STOP tick956, up1, angular.009, horizontal speed.008, RPM/raw/scaled thrust0 | Ground contact refused; no touchdown/cold proof |
| V8 51603157985 / 159496672542; V10 51604980165 / 159502778284 | Controlled upright descent, then approx .323–.326 center offset with native downward sampled velocity; strict geometry contact never true | No touchdown; do not broaden geometric threshold. V9 compile failed before runtime |
| Twin bearings V1 51605432903 / 159504249198; V2 51606370772 / 159507385026; V3 51607442735 / 159511004278 | 737-cell craft, two real native rotor children (12 sails/13 cells each), separate owned native networks; at 128 RPM one active generator per side, zero-capacity driven-bearing cache entry, actual stress3072 and capacity2097152 each; thrust~647 each, forward14.515, instantaneous7.182 b/s | Tilt refusal before full eight-second speed gate. No stable fast flight or stop |
| Roof-trimmed 740-cell variant 51609163142 / 159516813411 | Native COM/force line corrected to arm .009/.008, thrust~649 each, instantaneous7.103 b/s, forward14.467, previous up .951; tilt refusal; own forced chunk released0 | Reducing force-line offset did not resolve high-speed instability. No qualified high-speed journey |

**Keep 6 blocks/s over eight seconds, level attitude, bounded altitude and native stop as OPEN.** Instantaneous speed is not sustained cruise. Native real 455-cell hot-air cavity, crew deck and four workplaces are meaningful geometry; walking, player pilot controls, co-op coordination, energy survival gameplay and landing are not yet qualified. Exact Sable provider does not expose a passive support-force/contact readout; destructive clearCollisions is not a valid additional observer. Native sticker attachment range1/16 cannot prove a dock from the observed gap; no claim of landing or safe automatic docking. No further trim, RPM, geometry or landing micro-variants until pilot feedback or new actionable native mechanism.

## Product path (not a current deliverable)

Use the already proven *687-cell slow craft* as the next optional airship candidate, not the fast twin bearing. Its actual engineering and stop proof supports a bounded learning slice without pretending touchdown. Gate any player package independently on authenticated client and native host, normal in-game controls, a physically separated disposable training zone, proven no unintended access, and a real emergency return/reset path. Keep expedition world and backups separate; no personal runner or live campaign world mutation. The actual prior server trace alone does not provide a playable artifact or qualify deck movement/roles.

Once an authenticated test station exists, keep default propulsion at the already qualified low-speed setting, fly a short visible level course, stop using the native clutches, then observe whether a player can safely leave via the independently verified stationary hub return. Do not instruct players to descend/land on unsupported proof or jump off an unverified moving body. Do not allow this test to block ground64/train: if air station not positively verified, mark not offered in that package, collect real ground/train feedback, and continue the first playable campaign separately.

## Concise player protocol (only after station's independent access/return gates)

1. Rejoindre la station « Dirigeable collectif — expérimentation lente ». Lire les deux commandes de propulsion et d’arrêt de la station ; faire les essais dans la zone fermée.
2. À l'arrêt, monter sur le pont. Repérer les quatre postes et vérifier que l'on peut se déplacer sans être obligé de s'asseoir. Ne pas essayer de marcher en dehors du pont.
3. Lancer la propulsion en mode lent, suivre le court parcours balisé, puis couper la propulsion avec la commande prévue. Ne pas essayer d'atterrir. Attendre l'arrêt effectif avant le retour, puis utiliser le retour au hub prévu.
4. Reporter trois points : pilotage intuitif ou non, sensation de vitesse trop lente ou acceptable, déplacement et travail à bord (facile/impossible/incident). Le rapport automatique peut corroborer les mesures techniques ; seuls les joueurs valident l'expérience et la coopération. S'il faut réinitialiser, utiliser uniquement l'action en jeu préalablement validée, jamais une commande admin ou une suppression de monde.

If authenticated access, emergency return or safe stationary exit is unproven, omit this optional station and do not send the protocol as an actionable play instruction. Landing remains HOLD.
