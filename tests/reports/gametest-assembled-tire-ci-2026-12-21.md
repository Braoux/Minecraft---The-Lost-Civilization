# GameTest Core — rétention des pneus après assemblage, 21 décembre 2026

**Résultat : 2 tests requis sur 2 et job GitHub vert.** [Journal du job 156958766343](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/50854203565/job/156958766343), révision d’exécution `e1eef75a726c8b3d6d2440f5eb571bba0c35591d`, code et lock relus `b222418ba95190eea28b9ae8f7ed463eea43a346`. Hôte GitHub standard jetable, Minecraft 1.21.1 / NeoForge 21.1.268. Trois JAR Core vérifiés ; dépendances hors ligne vérifiées avant le lancement.

Le test de placement du harnais et `originalTiresSurviveAssembly` ont réussi. L’oracle moteur est resté non alimenté. Après assemblage sans joueur, le test retrouve les quatre pneus d’origine (piles et composants de pneu) dans les quatre montures relocalisées du même sous-niveau Sable. Il vérifie aussi le bloc moteur orienté est et éteint.

```text
All 2 required tests passed :)
TLC_TIRE_RETENTION tick=10 uuid=87df1785-d24d-45f3-92db-17fecddf1229 original_tires=4
TLC_GAMETEST_REAL_RESULT=PASS count=2 namespace=tlc_gametest probe=tire-retention
```

**Non testé :** aucun charbon, régime dynamique, traction, déplacement X/Z, rendu, joueur ni passager dans ce run. [#38](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/38) reste ouvert pour le [protocole de traction comparée](../gametest-harness/ASSEMBLED-RIG-PROTOCOL.md).
