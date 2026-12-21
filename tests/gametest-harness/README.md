# TLC GameTest Harness (interne)

Module distinct, absent des packs, ne démarrant rien lors de la compilation. Java 21, NeoForge 21.1.268, Gradle 9.2.1, ModDevGradle 2.0.150. Aucun réseau ni mutation de jeu depuis le mod en dehors d’un GameTest explicitement exécuté.

- `gradle -p tests/gametest-harness --no-daemon clean jar` compile et produit le JAR, sans accepter l’EULA ni lancer Minecraft. La tâche de ressources génère la structure originale 3×1×1 à partir d’un script Python sans dépendance (pierre, air, air).
- Le scénario `boundedPlacement` exige la dalle témoin et deux positions libres, place une planche uniquement au milieu, puis vérifie la dalle et l’air adjacent. Il ne valide ni le datapack véhicule, ni la physique, ni la coopération.
- Pour une **future** campagne de tests distincte, l’opérateur autorisé peut utiliser la configuration `runGameTestServer` dans un espace jetable après lecture et acceptation personnelles des conditions. Il faudra vérifier dans les logs l’identifiant du test, le nombre exact de tests et le résultat (un code zéro avec zéro test ne suffit pas). Ne pas installer le JAR dans le monde du groupe.

Sources : [Game Tests NeoForge 1.21.1](https://docs.neoforged.net/docs/1.21.1/misc/gametest/), [MDK officiel](https://github.com/NeoForgeMDKs/MDK-1.21.1-ModDevGradle), [Gradle SHA-256](https://gradle.org/release-checksums/). Aucun runtime GameTest exécuté dans cette PR.
