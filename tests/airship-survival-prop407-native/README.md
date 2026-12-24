# Banc de propulsion de survie — #407 / #120

Ce banc est un **test Minecraft natif local effectivement exécuté le 24 décembre 2026**, sur le Core 1.21.1 / NeoForge 21.1.268 / Create 6.0.10 / Sable 2.0.6 / Aeronautics Bundled 1.3.3, source de base `71f36eb16463fffe1d6948478ecb16da27c6e55d`. Aucun joueur, aucun vol, aucune modification du corps stock, aucune publication. Les sources livrées restent inactives. La copie privée autorisée pour ce seul essai avait pour SHA256 Java `866ceba85d551993b5192aef2d4d795cc5a475ebcfefdec420cec261067215ff` (unique bascule ACTIVATION), runner `2027656fc4852d2a5435099aba74179742163a9e6a3988f1aa9eebac69ad3d02` (unique bascule RUN_APPROVED). Ces copies ne sont pas livrées et ne constituent pas une autorisation de relance. La compilation Java21 réelle a vérifié deux classes et neuf dépendances imbriquées ; 105 fichiers du runtime Core vérifiés avant/après.

## Résultat mesuré

Deux chaînes indépendantes, 22 blocs, six couples roue grande/petite. Une unité de charbon réel par moteur, insérée par l'API native d'inventaire. Pas de moteur créatif, RPM imposé, intervention fictive, force injectée ou configuration globale. Le moteur est ici orienté est ; la chaîne native donne +32 → −64 → +128 → −256 RPM et commande l'hélice par un embrayage indépendant.

- Par branche : capacité 2 048 SU, charge hélice 1 024 SU à 256 RPM, soit 50 % de réserve sous ce seul chargement.
- Fermeture A : hélice A inactive et immobile en 56 ticks, B maintient −256 RPM. Réouverture : deux hélices actives. Fermeture simultanée : arrêt en 56 ticks (~2,8 s nominales à 20 TPS).
- Débrayer supprime la charge de l'hélice mais **ne suspend pas la consommation de charbon**. Les deux moteurs brûlent encore à rythme identique avec B débrayé.
- Épuisement des deux unités de charbon constaté : vitesse, capacité, charge et activation nulles. Cela ne mesure pas l'autonomie d'un dirigeable complet.
- Monde jetable, réseau isolé boucle locale seule, aucun accès extérieur/acteur, whitelist et ops vides ; paramètres bruts online/secure vrais (pas de qualification d'identité effective sans réseau). Fin de test, aucun chunk forcé restant, sauvegarde/arrêt propre, source runtime inchangée. Aucun artefact tiers redistribué.

Le fichier `NATIVE-RESULT.txt` est le relevé borné exact des 14 marqueurs natifs, non les logs bruts. Le runner a en outre observé :
```
TLC_CREW_NATIVE_NETWORK_ISOLATED only_loopback=1 external_routes=0
TLC_AIRSURV_COMPILE_PASS classes=2 nested=9 active_candidate=1 runtime_started=0
TLC_AIRSURV_LOCAL_CLEAN_STOP loopback=1 isolated_network=1 persisted_forced_empty=1 actors=0
TLC_AIRSURV_LOCAL_PASS source_unchanged=1 runtime=1 actors=0 flight=0 release=0
```
Le runner est verrouillé et refuse un lancement sans revue explicite. Les tests hors ligne sont reproductibles depuis ce dossier par `python3 -B -m unittest -v test_proof.py`; ces tests vérifient le format et les gardes, ils ne reproduisent pas l'expérience native.

## Candidat d'intégration géométrique (non réalisé)

Conserver intact le corps stock 698 cellules. Pour chaque signe s=−1,+1, proposer moteur charbon facing north à (4s,2,4), grand engrenage (4s,2,3), petit (5s,3,3), grand (5s,3,2), petit (6s,4,2), grand (6s,4,1), petit (7s,5,1), axe Z, embrayage stock (7s,5,0), hélice (7s,5,−1). Ajouter support (4s,1,4). Seuls remplacements de cellules stock : planche (5s,3,2) et moteur créatif (7s,5,1). Le candidat 710 cellules est face-connected selon vérification géométrique indépendante, pas selon lecture native d'un corps assemblé. La rotation dépend du sens moteur : facing north, génération −32 puis sortie attendue +256 ; la propriété reversed=false de l'hélice est attendue pour conserver le sens d'écoulement précédent (déduction du code, non preuve de vol). Les grands engrenages ont des voisins proches, surtout autour du deuxième : aucun dégagement visuel ou accès mécanicien garanti.

Cette étape ne valide ni montage Sable, accès, collision, carburant chargé par joueur, contrôle pilote, portance, altitude, vitesse du dirigeable, économie carbone, persistance ou coopération. Une intégration candidate ultérieure doit vérifier les géométries, lire nativement stress/propulsion à froid, puis mesurer l'arrêt, le carburant et l'usage des postes. Aucun changement de coque ou de laboratoire livré.
