#415 — banc sous-marin préassemblé, source de qualification

**Statut : candidat compile-only.** Aucun lancement Minecraft ni résultat de plongée, pression/air, flottabilité, conduite, accès au quai ou reset joueur. Aucun changement de la campagne, Core, bateau ou avion. Profil Deep Seas 3.4.8 distinct, Sodium client seulement. Le JAR du mod interne est compilé dans un répertoire temporaire, non distribué; pas de JAR tiers fourni.

## Vérification hors jeu

`python3 -B tests/submarine-player-host/test_submarine415_station_host.py` : concordance de la géométrie exacte #420 (203 blocs), bassin (4117 cellules statiques, 17383 cellules d'eau, 32 échelles waterlog), quatre panneaux FR, gardes et négatifs (13 tests). Ce n'est pas une simulation physique.

`compile_only.py` : adaptateur dédié du helper rail exact existant, vérifie les sources/fixture, installe uniquement NeoForge exact pour javac Java21, compile sans mods ni jeu, relecture du JAR interne (classe principale + trois records + métadonnées). Workflow PR hébergé en lecture seule, checkout sans identifiants persistés, pas de workflow natif/armement. La CI de compilation reste à exécuter. Ne pas modifier le Gradle partagé.

## Futur test natif — ne pas armer aujourd'hui

Nécessite une revue distincte de l'armement immuable et du runner, et les artefacts exacts du profil Minecraft1.21.1 / NeoForge21.1.268 / Create6.0.10 / Sable2.0.6 / Aeronautics Bundled1.3.3 / Deep Seas3.4.8 (ZL3n46XL SHA256 fbba14e1fd94420903f6515820378fd76eba935edef6914f36faa42db84816ef), sans Sodium serveur et sans autre composant non prévu. Exécution éphémère gratuite GitHub hébergée, préfetch borné puis namespace réseau/PID fermé, aucun port publié, aucun compte/joueur, aucune donnée ou sauvegarde existante, aucun accès secret, logs agrégés et cleanup.

Serveur dédié ordinaire, monde neuf plat seed 4152026, creative, structures désactivées, propriétés exactes :
```
level-name=tlc-sub415-station
level-seed=4152026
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
gamemode=creative
```
`ops.json`, `whitelist.json` exclusivement `[]`. Aucun vrai joueur/faux utilisateur. Runner doit aussi verrouiller la liste exacte des JARs et sommes sources, le monde initial sans level.dat/region/etc, et vérifier que le processus démarre dans la racine fraîche absolue canonique nommée `tlc-sub415-station-<nonce 32 hex minuscules>`. Propriétés JVM séparées `-Dtlc.playerlab.sub415.armed=true`, `-Dtlc.playerlab.sub415.nonce=<nonce>`, `-Dtlc.playerlab.sub415.root=<racine>`. Fichier armement en racine `.tlc-sub415-source-seal` (ASCII 2 lignes, dernier LF) :
```
TLC_SUB415_STATION_SOURCE_ONLY_V1:852b45ec5bf46066167bfcef14d19f5f426c5c3dd3c25d1a3d95b3ffee6a9fba
<nonce>
```
Host vérifie root/nonce/cwd/child world, authentification, versions exactes principales, exclusions Sodium/atlas/campagne/other harness, seed/flat/port0/ops/whitelist, zéro acteur. Consomme tentative par création exclusive + fsync AVANT les 16 tickets région radius2 forceTicks=false; délai borné 200 ticks, vérifie getChunkNow et isPositionTicking, continuité stricte. Retire tickets à l'arrêt ou refus. Ne jamais réutiliser un clone échoué, pas de réparation/contournement automatique.

Procédure probante limitée : préflight air/BE, bassin/sec et hull sans moteurs; 40 ticks puis lecture zéro réel de pompe/cog/shaft/thrust/ballast et cible neutralité numérique, ensuite quatre moteurs ajoutés et RPM réel positif tout en contrôlant sorties à zéro. Si cible par défaut non zéro ou capacité sèche inconnue, HOLD, aucune écriture du target. Assembly Sable publique exacte 203 cellules, 1624 coins transformés et inversés, unique UUID, source air. Remplissage borné au même tick après lecture réelle, sans injecter position/vitesse; 21 ticks contigus de lecture UUID/états enveloppe/arrêts et extérieur sec. On n'en déduit pas contact/flottabilité/pression/air/profondeur réelle ni quai sûr. Si échec, stop propre du clone, preuve limitée conservée, aucun reset.

Marqueurs attendus exacts et ordonnés (zéro entrée joueur, exit0 + arrêt propre/réécriture monde doivent être contrôlés dans future enveloppe, aucun log brut publié) :
```
TLC_SUB415_HOST_ARMED tickets=16 players=0
TLC_SUB415_DRY_NO_MOTOR_PASS static=4117 hull=199 signs=4 pumps=2 tanks=2 target_zero=1
TLC_SUB415_DRY_MOTOR_STOP_PASS hull=203 motors=4 pump_rpm_zero=1 prop_thrust_zero=1
TLC_SUB415_ASSEMBLY_PASS cells=203 corners=1624 same_uuid=1
TLC_SUB415_WET_INSTALL_PASS water=17383 wet_ladders=32
TLC_SUB415_STATION_SETUP_ONLY_PASS samples=21 same_uuid=1 corners=1624 players=0 dive=0 player_ready=0 reset=0
```
Niveau de preuve maximum : setup natif borné uniquement; pas de preuve de gameplay. Test descente/maintien/remontée, UI et air/pression, retour au quai et essai réel multi distincts. Reset absent (air vérifié au point hub). Reset en futur joueur nécessite reçu authentifié, tous au quai/sec sans occupant, arrêt/sauvegarde, ancien volume préservé et nouvelle génération indépendante vérifiée; aucune réinitialisation active ou suppression de monde ici.
