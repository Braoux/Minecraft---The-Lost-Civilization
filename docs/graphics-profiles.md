# Profils graphiques : qualification et limites

Tous les profils sont des réglages locaux, sans capacités exclusives, sans dépendance de jeu côté serveur. Les trois profils définitifs restent à construire. Aucun résultat de performance n’est attribué à la GTX 1660 Ti.

| Profil envisagé | Situation |
|---|---|
| Référence | Core sans shader ; retour arrière et mesure de référence |
| Fluide | Sodium 0.6.13 seul côté client (expérience [#14](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/14)). Même serveur Core, sans mod de rendu |
| Immersion | Iris + Complementary Reimagined, **HOLD sur les artefacts examinés**, non qualifié à ce stade. Ne pas l’inclure dans le pack de base |

Les binaires Iris officiels [1.8.8](https://modrinth.com/version/oXIoDcGE) et [1.8.12](https://modrinth.com/version/t3ruzodq) marqués 1.21.1 sur Modrinth ont été relus et leurs empreintes SHA-512 correspondent aux valeurs de la plateforme. Leur dépendance requise client sur Minecraft indique `[1.21,1.21.1)`, qui exclut 1.21.1 selon les [conventions de versions NeoForge](https://docs.neoforged.net/docs/gettingstarted/versioning/). Cela constitue une incohérence d’artefact, pas une preuve d’échec en jeu. Ne pas modifier le JAR, désactiver son contrôle de dépendances ou changer toute la base pour obtenir un shader. Confirmer le candidat avec les métadonnées effectives et un test isolé avant toute recommandation.

[Complementary Reimagined r5.6.1 (OfRF7dTR)](https://modrinth.com/version/OfRF7dTR) annonce Minecraft 1.21.1 et Iris. Archive officielle inspectée sans exécution : 500 696 octets, SHA-1 `7fa0a31aa9375ad63e4b13cb1de8d4a9702dd74e` et SHA-512 `01426ce261df8a4fa99366efe30e98656bac43ac8a71db1265edb0b49c5e4abb9ada09d6877a6c1d728244fde202f57118339d3a0503a1cbc8af88325c8d4f5a` conformes à l’API officielle. Licence personnalisée : référence à la distribution de l’auteur, pas de copie dans le dépôt. Rendu de l’eau, transparence, pièces mobiles et habitacle à mesurer après résolution d’Iris ; aucune validation in-game par déduction des métadonnées.

Voir [la salve de tests](../tests/next-local-session.md).


## Étude multi-environnements #361 (23 décembre)

[Étude R&D terrain, vol, surface marine, plongée et espace](design/graphics-multi-environment-rd.md). Trois profils candidats, intégrité des dépendances distincte du rendu GPU et des capacités physiques. Aucun changement de Core ni shader imposé, pas de FPS mesuré.

Gate 16h07 : la dernière version auteur [Iris 1.8.14-beta.1](https://modrinth.com/mod/iris/version/KduFYu4t) étiquetée NeoForge 1.21.1 présente elle aussi la borne excluante. [Sodium 0.6.13](https://modrinth.com/mod/sodium/version/Pb3OXVqC) revérifié statiquement sans nouveau choix. Protocole initial : Core sans shader, 1080p, 8 chunks, plafond 60 FPS ; comparer dans une instance séparée le profil Sodium existant seulement après connexion de référence (repli : Core seul). Aucun rendu, FPS, installation ou changement de sauvegarde sur le vrai PC.
