# GameTest Core — transmission stationnaire vers un moyeu, 21 décembre 2026

[Job réel 156945168309](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/50850280783/job/156945168309), révision d’exécution `f8d6422aabc49bfbb47adc5520b4f6d6da8e46d6`, code et lock relus `c31f454ed7d3e0f828a7b9d355f98cdfcb071be9`. Hôte GitHub standard jetable, NeoForge 21.1.268, Minecraft 1.21.1 ; boucle locale seule à l’exécution.

- **Verdict du jeu :** le rapport Minecraft indique `All 5 required tests passed :)`. Le jeu exécute la scène de placement, les deux témoins d’allumage et les deux tests de transmission du moteur au moyeu du [code testé (#51)](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/51).
- **Ce que les assertions exigent :** aux ticks 40 et 41, environ 32 tr/min (tolérance 0,01) en valeur absolue au moteur et au moyeu pour le montage alimenté, contre environ zéro sans charbon. Le moyeu est fixe ; pas de pneu, déplacement ni passager dans cette preuve.
- **Verdict GitHub : échec après le jeu.** L’étape de post-traitement Python a échoué sur une chaîne d’expression régulière non terminée, après le verdict Minecraft. Les mesures signées/valeurs brutes n’ont pas été extraites. On conserve séparément la preuve d’assertions réussies et l’échec du rapport ; aucune mesure brute n’est inventée.

La traction réelle nécessite un sous-niveau assemblé avec pneus reconnus et une comparaison X/Z contre un témoin non alimenté, [protocole #52](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/52). Le test [#38](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/38) reste ouvert.
