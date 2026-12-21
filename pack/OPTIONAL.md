# Expériences séparées : sous-marin et rendu

Les deux profils dérivent du même Core. Aucun JAR n'est redistribué. Depuis la racine : `python3 pack/build_optional.py`. Les archives sont générées dans `dist/`. Elles ne modifient pas les profils LAB-01 à LAB-03. Ce sont des candidats de test, pas une validation jouable. Terminer LAB-03 (deux joueurs, déplacements et interactions à bord) avant cette suite.

| Test | Client / serveur | Attendu |
|---|---|---|
| LAB-04 | Deep Seas / même archive Deep Seas, projet Docker distinct `tlc-deep-seas`, monde jetable | Deux joueurs entrent dans la cabine, passent une frontière de chunk, plongent, remontent, amarrent ; caméra et air restent cohérents. Déconnexion/reconnexion d’un passager puis arrêt/redémarrage : bateau et inventaire présents, pas d’erreur bloquante. Sans Sodium, Iris, shader. |
| LAB-06 | Profil Sodium côté client / serveur Core inchangé | Même scène et réglages avec puis sans Sodium : temps de rendu si mesurable, fluidité à 1080p, construction, visibilité et interactions sur véhicule, aucune erreur de rendu bloquante. Mesurer sur la GTX 1660 Ti ; noter pilote, distance et RAM. |
| LAB-07 | En attente | Ne pas mettre Iris ni Complementary dans les profils publiés pour le moment. |

Comparez les fichiers et versions chargés ; l'empreinte de l'archive peut être comparée avec `Get-FileHash` (PowerShell) ou `sha256sum`. Ne pas réutiliser un monde Deep Seas dans Core ; conserver logs et revenir au profil précédent si échec. Aucun accès réseau supplémentaire à ouvrir. Deuxième joueur uniquement via une méthode privée autorisée et documentée séparément ; le laboratoire local reste en boucle locale. Ne démarrez rien avant acceptation personnelle de la licence par l’opérateur.

## Preuves documentaires

- [Deep Seas 3.2.0](https://modrinth.com/version/HedLh8ql) : NeoForge, Minecraft 1.21.1. Le JAR demande Create ≥ 0.5, Ponder ≥ 1.0, Sable ≥ 2.0.3, Aero ≥ 1.3.2 et Simulated ≥ 1.3.0, et contient Companion 1.6.0, Fusion 1.2.12 et Lithostitched 1.4.8. Ces contraintes déclarées s’alignent sur le Core. La version plus récente [3.4.8](https://modrinth.com/version/ZL3n46XL), ainsi que les JAR inspectés pour 3.4.3 à 3.4.5, imposent Sodium côté client ; pas de mélange entre nos expériences. Le projet se qualifie de bêta : aucun monde durable.
- [Sodium 0.6.13](https://modrinth.com/version/Pb3OXVqC) : son JAR demande Minecraft 1.21.1 et NeoForge ≥ 21.1.82. Il est client uniquement dans le profil et ne doit pas être ajouté au serveur.
- [Iris 1.8.12](https://modrinth.com/version/t3ruzodq) annonce 1.21.1 mais le JAR annonce `[1.21,1.21.1)` pour Minecraft (borne haute exclusive), constat également fait sur les alternatives 1.8.0, 1.8.1, 1.8.6 à 1.8.8 et 1.8.14-beta.1. Ce conflit documentaire ne prouve pas l’échec du lancement ; aucun JAR repaqueté ni contournement proposé. [Complementary Reimagined r5.10.1](https://modrinth.com/version/fokAwHpM) est vérifié comme ZIP mais reste hors profil. [Aeronautics 1.3.3](https://modrinth.com/version/demX2roU) désactive volontairement le rendu de l’air chaud quand Iris shaders est actif.
- Les tailles, SHA-1 et SHA-512 Modrinth de Deep Seas et Sodium ont été comparés aux octets reçus ; inspection sans exécution. La CI génère et compare les deux archives sans lancer Docker, Minecraft, JAR ni shaders.
