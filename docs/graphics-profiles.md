> **R2 :** voir [les profils actuels](graphics-r2.md). Les profils et observations R1 ci-dessous sont historiques ; `Graphismes-TLC.cmd` génère désormais R2. Pour régénérer R1 : `python -B pack/build_graphics.py`.

# Profils graphiques : qualification et limites

## Profils graphiques candidats R1 — 26 décembre

**Intégration demandée le 26/12 :** trois nouveaux profils Prism clients sont générés par
`python -B pack/build_graphics.py` (Windows : `Graphismes-TLC.cmd`). Ils dérivent du Core 0.3.5 :
Minecraft 1.21.1 / NeoForge 21.1.268 / Create 6.0.10 / Sable 2.0.6 / Aeronautics 1.3.3.
Le profil de production et le serveur ne changent pas. Le manifeste Core a été comparé au
manifeste du véritable ZIP alpha public : archive réassemblée et pack vérifiés aux SHA-256 d'origine,
versions et trois entrées identiques octet pour octet au sens des objets JSON. Il s’agit d'une intégration de candidats
installables, pas d'une qualification GPU ou d'un remplacement du pack alpha.

| Ajout (version exacte) | Fluide | Immersion | Horizon | Fonction |
| --- | --- | --- | --- | --- |
| [Sodium 0.8.12](https://modrinth.com/version/S3DUMfBo) | Oui | Oui | Oui | Rendu, fluidité, transparences complexes |
| [Particular Reforged 1.6.3](https://modrinth.com/version/uxteaTuj) | — | Oui | Oui | Feuilles, lucioles, embruns, cascades, particules, respiration visible |
| [Entity Texture Features 7.2.11](https://modrinth.com/version/B3V6gc0V) | — | Oui | Oui | Support des textures d'entités |
| [Entity Model Features 3.3.17](https://modrinth.com/version/u8G9bycc) | — | Oui | Oui | Modèles/animations d'entités |
| [Fresh Animations 1.11.3](https://modrinth.com/version/Mhvuk1Hn) | — | Oui | Oui | Animations des créatures vanilla, ressource FreshLX |
| [YACL 3.8.2](https://modrinth.com/version/7TVdVtxF) | — | — | Oui | Interface de réglage requise par Better Clouds |
| [Better Clouds 1.13.11](https://modrinth.com/version/UvRCtZxT) | — | — | Oui | Nuages enrichis sans shader externe |

Toutes les références sont `client: required / server: unsupported` dans le candidat, y compris
YACL (bibliothèque distribuable côté client ou serveur mais utilisée ici uniquement côté client).
Les 10 fichiers du profil Horizon (3 Core + 6 mods clients + 1 pack de ressources) ont été téléchargés
temporairement depuis les URLs officielles puis comparés aux tailles, SHA-1 et SHA-512 Modrinth.
Pas de JAR ni ZIP tiers copié dans Git ; Fresh Animations est référencé, non redistribué ni modifié,
conformément à ses [conditions](https://modrinth.com/resourcepack/fresh-animations).
Les métadonnées internes du couple EMF/ETF imposent ETF >=7.2.0 ; Better Clouds exige YACL [3.5,4.0).
Le JAR Particular contient explicitement des mixins et classes de compatibilité Sable ; ce n’est
pas la preuve que ses embruns ou particules fonctionnent sur toutes les contraptions TLC.
Sodium 0.8.12 satisfait la borne Veil 4.3.2/Sable 2.0.6. Les plages déclarées examinées sont cohérentes avec les versions retenues ; une résolution complète par NeoForge
et les mixins pendant l’exécution restent à vérifier.
Aucune qualification de lancement de la pile complète n’est revendiquée.

## Installer et revenir en arrière

1. Garder l'instance TLC Core actuelle et la sauvegarde ; générer les archives via le script.
2. Dans Prism : **Ajouter une instance > Importer** le `dist/tlc-alpha-0.3.5-graphics-<profil>.mrpack`
   correspondant. Vérifier Java 21 et laisser télécharger les fichiers. Ne pas installer par-dessus Core.
3. Vérifier le menu puis, dans Immersion/Horizon, **Options > Packs de ressources**, que
   Fresh Animations est actif ; le candidat fournit déjà le réglage `resourcePacks` dans
   `client-overrides/options.txt` (si l'importateur ne l'applique pas, activer le pack dans ce menu).
4. Commencer à 1080p, 8 chunks et plafond 60 FPS (valeurs dans les archives). Le rendu/les FPS
   sont à confirmer pour les deux GPU. Ne pas augmenter la simulation du serveur ni ses distances
   pour compenser les graphismes. 1660 Ti : Fluide puis Immersion ; RTX 4060 : Immersion puis Horizon.
5. Pour rejoindre la même partie : utiliser l'adresse du serveur Core actuel **après** validation
   d’une connexion contrôlée ; les joueurs peuvent conserver des profils clients distincts.
   En cas de crash, écran invisible ou défaut de cockpit : fermer, revenir au profil précédent ou à
   Core, sans toucher ni au serveur ni à sa sauvegarde. Aucun ajout de contenu gameplay n'est prévu.
6. Mesurer sur le parcours visuel de référence du laboratoire : marche/forêt, nuit/pluie, véhicule
   tournant, train, vol basse/haute altitude, eau/habitacle sec. Vérifier la réapparition des pièces et
   des animaux en mouvement à la reconnexion. Comparer FPS moyens, 1 % bas et temps de trame
   sur les mêmes scènes ; l'espace et Deep Seas requerront leur propre qualification sur leurs packs.

**Non intégré R1 :** Iris/Complementary (borne Minecraft de l'artefact KduFYu4t relue et
toujours excluante), Distant Horizons (LOD / génération de zones non découvertes / interactions
véhicules non démontrées), autres moteurs de rendu ou lumières dynamiques non qualifiés.
Pas d’activation de shaders ni contournement des vérifications NeoForge. L'objectif est 60 FPS
à 1080p, non un résultat mesuré. Les captures comparatives, le premier démarrage client,
la connexion au serveur, la visibilité en vol/mer/espace et les performances restent ouverts.

`python -B -m unittest discover -s pack -p test_graphics.py -v` contrôle les profils, la parité
serveur, les dépendances, le contenu ZIP, les refus et déterminisme. 
`python -B pack/build_graphics.py --check --verify-artifacts <dossier-des-fichiers-officiels>`
contrôle aussi la taille et les deux empreintes des fichiers réellement téléchargés.
Le workflow Graphics client packs produit les trois archives de références, sans exécuter Minecraft.

---

## Historique des qualifications antérieures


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
