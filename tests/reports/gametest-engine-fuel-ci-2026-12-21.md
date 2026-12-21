# GameTest Core — allumage du moteur, 21 décembre 2026

**Résultat réel : 3 tests requis sur 3.** [Run 50847740013](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/50847740013/job/156936318500), révision d’exécution `9d3a9f8f9a69b04c4965c0c57e1576e5d9705f65`, code et lock relus `a4e4919ebfbd2bf4b2181ae027e06e033dc7a716`. Hôte GitHub standard temporaire, Java 21, NeoForge 21.1.268, mode GameTest, boucle locale seule à l’exécution. Les trois artefacts Core sont vérifiés avant le placement dans le dossier du jeu. Dix IDs Core attendus sont observés via la liste active des mods.

| Test réel | Observation |
|---|---|
| Placement borné du harnais | Position du gabarit calculée à partir du bloc de contrôle. Test requis passé. |
| Moteur positif | Le moteur stationnaire reçoit du charbon par sa capacité de stockage ; au tick 20, état allumé. |
| Témoin négatif | Moteur équivalent sans charbon ; au même tick, état éteint. |

Cela prouve l’entrée de carburant acceptée et l’allumage d’un moteur fixe, pas un régime de roue, une force de traction ou un véhicule roulant. Aucun joueur, client, passager ni rendu n’a été testé. Le suivi de la transmission et de la course comparée reste ouvert dans [#38](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/38).
