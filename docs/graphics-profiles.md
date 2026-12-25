# Profils graphiques : qualification et limites

Tous les profils sont des réglages locaux, sans capacités exclusives, sans dépendance de jeu côté serveur. **Mise à jour de lecture 25/12 :** la référence de la première alpha reste Core 0.3.5 sans shader, sans changement de son manifest. Les versions historiques de rendu décrites plus bas ne sont pas un conseil d’installation sur les profils unifiés. Aucun résultat de performance n’est attribué à la GTX 1660 Ti.

| Profil envisagé | Situation |
|---|---|
| Référence | Core sans shader ; retour arrière et mesure de référence |
| Fluide | **HOLD adoption.** Sodium 0.6.13 de [#14](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/14) est historique et incompatible avec les métadonnées exactes Sable/Veil du profil unifié. Candidat distinct Sodium 0.8.12 uniquement, titre DEV observé avant pause, pas un profil joueur qualifié. |
| Immersion | Iris + Complementary Reimagined, **HOLD sur les artefacts examinés**, non qualifié à ce stade. Ne pas l’inclure dans le pack de base |

Les binaires Iris officiels [1.8.8](https://modrinth.com/version/oXIoDcGE) et [1.8.12](https://modrinth.com/version/t3ruzodq) marqués 1.21.1 sur Modrinth ont été relus et leurs empreintes SHA-512 correspondent aux valeurs de la plateforme. Leur dépendance requise client sur Minecraft indique `[1.21,1.21.1)`, qui exclut 1.21.1 selon les [conventions de versions NeoForge](https://docs.neoforged.net/docs/gettingstarted/versioning/). Cela constitue une incohérence d’artefact, pas une preuve d’échec en jeu. Ne pas modifier le JAR, désactiver son contrôle de dépendances ou changer toute la base pour obtenir un shader. Confirmer le candidat avec les métadonnées effectives et un test isolé avant toute recommandation.

[Complementary Reimagined r5.6.1 (OfRF7dTR)](https://modrinth.com/version/OfRF7dTR) annonce Minecraft 1.21.1 et Iris. Archive officielle inspectée sans exécution : 500 696 octets, SHA-1 `7fa0a31aa9375ad63e4b13cb1de8d4a9702dd74e` et SHA-512 `01426ce261df8a4fa99366efe30e98656bac43ac8a71db1265edb0b49c5e4abb9ada09d6877a6c1d728244fde202f57118339d3a0503a1cbc8af88325c8d4f5a` conformes à l’API officielle. Licence personnalisée : référence à la distribution de l’auteur, pas de copie dans le dépôt. Rendu de l’eau, transparence, pièces mobiles et habitacle à mesurer après résolution d’Iris ; aucune validation in-game par déduction des métadonnées.

Voir [les preuves unifiées](../lab/playable/unified/client/README.md) et leur portée. Les essais dédiés sont actuellement en pause.


## Étude multi-environnements #361 (23 décembre)

[Étude R&D terrain, vol, surface marine, plongée et espace](design/graphics-multi-environment-rd.md). Trois profils candidats, intégrité des dépendances distincte du rendu GPU et des capacités physiques. Aucun changement de Core ni shader imposé, pas de FPS mesuré.

Gate 16h07 : la dernière version auteur [Iris 1.8.14-beta.1](https://modrinth.com/mod/iris/version/KduFYu4t) étiquetée NeoForge 1.21.1 présente elle aussi la borne excluante. [Sodium 0.6.13](https://modrinth.com/mod/sodium/version/Pb3OXVqC) revérifié statiquement sans nouveau choix. Protocole initial : Core sans shader, 1080p, 8 chunks, plafond 60 FPS ; ne pas intégrer l’ancien profil Sodium à l’unifié ; le candidat 0.8.12 est distinct et reste non adopté (repli : Core seul). Aucun rendu, FPS, installation ou changement de sauvegarde sur le vrai PC.

## Réconciliation des preuves unifiées du 24/12 (25/12)

- Le [rapport natif unifié](../lab/playable/unified/native/README.md) constate que l'ancienne référence 0.6.13 entre dans la borne de conflit de Sable/Veil (Veil 4.3.2 exige, lorsqu’il est présent, Sodium dans l'intervalle `[0.8.12-alpha.2+mc1.21.1,)`). Les références historiques #14 et les packs de laboratoire qui le contiennent restent immuables et ne doivent pas être installés par-dessus le profil unifié actuel. Le profil unifié Deep Seas ne peut pas non plus supprimer Sodium : `create_submarine` le déclare requis côté client. Le Core alpha sans shader reste un repli distinct, pas un patch apporté au profil unifié. Ni dérogation au chargeur ni remplacement implicite.
- L'[index client exact](../lab/playable/unified/client/client_candidate.py) sélectionne la version stable NeoForge 1.21.1 [Sodium 0.8.12, S3DUMfBo](https://modrinth.com/mod/sodium/version/mc1.21.1-0.8.12-neoforge), distincte de l'ancien profil. Le [résultat réel historique 51582181085](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51582181085/job/159426704510) (job revérifié : success) a affiché les écrans Deep Seas et le titre pendant 40 trames en développement isolé sur GL logiciel ; sortie 0, dossier saves vide. Aucun vrai joueur, connexion serveur, Windows/Prism, GPU cible, shader, terrain ni pièce mobile en jeu n'est qualifié. Ce n'est pas une nouvelle exécution.
- Iris/Complementary demeurent HOLD, aucune version ni shader adopté du simple fait du titre DEV. Le réglage de la première alpha reste Vanilla/Core sans shaders, 1080p et un point de départ modeste de 8 chunks/plafond 60 FPS à ajuster localement, pas une promesse de FPS. Les profils graphiques joueur distincts seront préparés seulement après la reprise autorisée et sans toucher automatiquement à l'instance ou au monde déjà utilisé.

Aucun nouvel artefact téléchargé, profil modifié, essai ou mesure. #361 et les critères de compatibilité GPU restent ouverts.

La qualité visuelle de la première partie peut aussi venir des matériaux, proportions, contrastes et repères du monde plutôt que des shaders. Le [dessin générique d’atelier](design/expedition-hall-schematic.svg) illustre cette approche : une représentation d'auteur hors jeu, pas une capture ou une preuve de performance.
