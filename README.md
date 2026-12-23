# Minecraft — The Lost Civilization

**Une aventure coopérative Vanilla+ qui commence comme Minecraft et vous emmène progressivement bien au-delà.**

Construisez votre maison, cultivez vos terres, développez un atelier. Partez ensuite à la découverte d'un monde dont vous ignorez encore l'histoire. L'ingénierie, les expéditions et les découvertes scientifiques deviennent les instruments d'une aventure collective, sans jamais supprimer la liberté de construire ou d'explorer à votre rythme.

> **État au 23 décembre 2026 : en développement actif.** Le laboratoire Core fonctionne et dispose d'une première station Create préqualifiée côté serveur, la première ouverture possède une version d'essai privée et la campagne complète existe en version d'auteur candidate. Une première alpha privée Core 0.3.5 a été livrée au commanditaire ; démarrage Windows et connexion joueur restent à vérifier. Le paquet client séparé a été remis pour la préparation coopérative ; une première micro-scène de la prochaine extension a été matérialisée sur clone isolé et vérifiée à froid, pas encore intégrée à l'alpha distribuée. Aucun modpack de production, monde officiel ni campagne intégralement jouable n'est encore publié.

## L'expérience visée

- **Survie libre :** vivre, construire, cultiver, décorer et développer ses propres projets, sans arbre de quêtes imposant un ordre unique.
- **Ingénierie :** construire des ateliers, réseaux de transport, machines et véhicules personnalisés, inspirés par les possibilités de Create, Sable et Aeronautics.
- **Un monde à parcourir :** géographie conçue, reliefs et bassins versants cohérents, grandes distances, chemins et infrastructures reconstructibles. Les lieux se découvrent en observant, en cartographiant et en explorant.
- **Une enquête collective :** relier des observations, comparer des hypothèses et résoudre des mystères systémiques ; la connaissance compte autant que l'équipement.
- **Des expéditions à quatre :** première découverte d'une famille de véhicules conçue autour d'un équipage de quatre postes réellement actifs, avant le déblocage de moyens individuels. Chaque joueur doit avoir une responsabilité et de vraies décisions.
- **Vers l'espace :** la campagne principale exige un véritable voyage spatial collectif. Il ne s'agit pas simplement d'une téléportation ou d'une recette de fusée.
- **Un monde persistant :** progression commune, rattrapage choisi pendant les absences, sauvegardes et futures campagnes additives sans écraser les constructions.

La campagne est conçue en français. La cible prioritaire est un groupe de quatre joueurs aux disponibilités différentes ; la survie ordinaire reste accessible indépendamment des expéditions collectives.

## État du développement

| Axe | État vérifié / reste à faire |
| --- | --- |
| Socle Minecraft | **Validé au laboratoire :** Minecraft 1.21.1, Java 21, NeoForge 21.1.268. Démarrage dédié et connexion locale démontrés. |
| Ingénierie & véhicules | Create 6.0.10, Sable 2.0.6 et Aeronautics Bundled 1.3.3 épinglés dans le Core. Mécanique Create éprouvée ; [wagonnet Vanilla en deux sens indépendants, puis station exacte (18,52 blocs), arrêt et reset natifs](tests/reports/rail290-native-2026-12-23.md) réussis sans joueur. Châssis terrestre : deux assemblages et moteur/moyeu 32 RPM constatés sans déplacement horizontal ; une seule roue motrice identifiée sur quatre, correction de transmission en cours ; traction non validée. Navire, train Create, conduite et équipages restent partiellement ou non qualifiés. |
| Monde & infrastructure | Atlas versionné, prototypes natifs de terrain, hydrographie, réseaux et reconstruction sur des mondes jetables. Une fenêtre prospective a été observée sur clone natif, avec deux chemins géométriques candidats et les variations ambiantes mesurées ([#394](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/394)). Une carte officielle, les temps de trajet en conditions de jeu et la génération complète restent à valider. [#123](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/123) |
| Campagne & narration | Ouverture privée figée pour essai ; déroulé de la campagne initiale et conclusion en version d'auteur candidate, revue indépendante terminée ; catalogue d'implantation en 13 lots vérifié ; deux tranches de structures NBT préparées hors ligne, dont un ensemble environnemental borné relu indépendamment. La prochaine expédition possède une reconnaissance native (60 chunks ciblés, trajet géométrique réversible) et une micro-scène matérielle native préservée après redémarrage, sur une copie de la lignée alpha ([#360](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/360) · [#362](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/362)). Installation additive différée démontrée sur des clones isolés ([#370](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/370)) ; nouvelle structure préqualifiée nativement et retrouvée intacte à froid ([#377](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/377)). Le raccord de première mise à jour sur copie est testé hors jeu ([#376](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/376) · [#381](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/381)) ; campagne suivante en conception (#373). Chargement de la première extension et d'un lot successif fictif préqualifiés sur copies isolées ([#381](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/381) · [#386](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/386)). Un segment futur a été matérialisé sur maquette sèche, relu indépendamment puis retrouvé intact sur une copie redémarrée ([#390](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/390)) ; aucun site réel, effet environnemental ni expérience humaine qualifiés. Aucun pack activé chez les joueurs. Aucun delta livré au monde joueur ; parcours réel, migration et expérience humaine restent à démontrer. Les scènes, énigmes et contenus restent confidentiels. [#56](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/56) · [#75](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/75) · [#270](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/270) |
| Espace | Voyage à quatre postes conçu ; profil expérimental distinct, cinq références exactes vérifiées et preuve serveur compilée. [Isolation Java inerte éprouvée](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51305869260) après correction ELF ; [smoke serveur dédié isolé réussi : cinq mods, six dimensions chargées, arrêt propre et sauvegarde relue, zéro joueur](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51315694860). [#264 clos](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/264) ; trajet spatial et équipage distincts [#339](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/339), non validés. |
| Graphismes | Profil léger sans shaders prévu par défaut ; objectif de beauté et d'accessibilité sur GTX 1660 Ti. Iris sur les artefacts examinés incompatible avec la version déclarée du Core ; aucun shader imposé, Sodium seul en option séparée non qualifiée en rendu. Direction artistique et rendu par environnement étudiés dans [#361](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/361) après les portes critiques de l'alpha. Rendu, FPS et compatibilité finale des shaders à mesurer. |
| Assurance qualité | GitHub Actions, vrais serveurs jetables, harnais GameTest et tests de persistance. Effet conditionnel et trois interruptions contrôlées avec reprise froide vérifiés sans réapplication. Identité réelle et expérience client multijoueur à qualifier. [#32](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/32) · [preuves](tests/reports/campaign-interruption-native-2026-12-23.md) |

Un test hors jeu, un succès côté serveur sans joueur et une partie réellement vécue sont trois niveaux de preuve distincts. Aucune case ne doit être considérée comme validée au-delà du périmètre de ses tests.

## Jouer ou contribuer

**Joueurs :** la version complète n'est pas encore distribuée. La première alpha privée de campagne a été remise pour essai local ; [suivre les portes de qualification et de mise à jour](docs/alpha-private-handoff.md) ([#346](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/346)). La diffusion publique n'est pas prévue à ce stade. Un laboratoire sans spoilers à stations préconfigurées est en cours de construction : [catalogue](lab/playable/CATALOG.md). **Premier essai Create 0.1.0 préqualifié côté serveur** : [installation Windows / Prism](lab/playable/README.md), [descripteur de release](lab/playable/releases/core-0.1.0-prequalification.json), [reproduction exacte du ZIP](lab/playable/releases/REPRODUCE.md), [preuve native](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51295920918) et [smoke Docker](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51298417105). Lancement Windows, passage réel sur les dalles et interactions joueur restent à vérifier. Projet du laboratoire ([#282](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/282)). Le laboratoire ne contient pas la campagne finale et ne doit pas servir de monde officiel. Le projet prévoit un pack reproductible et un serveur dédié ; les contenus, cartes et sauvegardes de campagne seront distribués par une voie contrôlée.

**Développement :**

- [Manifeste Core](pack/core.index.json) : versions et empreintes des dépendances de test.
- [Laboratoire Docker (PR #6)](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/6) et [protocole de test](tests/next-local-session.md) : utiliser uniquement un monde jetable. Les profils expérimentaux doivent rester séparés du Core.
- [Profil spatial expérimental](pack/space.index.json) et [étude technique](docs/design/space-mod-candidates-2026-12-22.md) : démarrage serveur qualifié au périmètre du banc isolé, pas extension de production.
- [Assurance qualité automatisée](docs/qa-automation.md) : niveaux de preuve, CI et garde-fous.
- [Architecture candidate](docs/architecture.md), [constitution](docs/constitution.md) et [cahier des charges](docs/requirements.md) : décisions, contraintes et objectifs.
- [Reprendre le développement](docs/maintainer-resume.md) : procédure, état des chantiers et liens vers les rapports.

Les JAR et ressources de mods tiers ne sont pas redistribués dans ce dépôt. Les versions et licences sont examinées séparément avant distribution.

## Suivre l'avancement

- [Roadmap](ROADMAP.md) : priorités, dépendances et jalons.
- [Tickets GitHub](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues) : travail restant et critères d'acceptation.
- [Pull requests](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pulls) : changements en cours et livrés.
- [Journal de développement](docs/project-progress.md) : preuves, décisions et blocages.
- [Notes de version](CHANGELOG.md) et [rapports techniques](tests/reports) : résultats et limites.

**Confidentialité narrative :** ce dépôt public ne contient ni vérité centrale, ni révélations, ni solutions, ni localisation des lieux cachés. Les fixtures et exemples publics sont synthétiques. Le but est que les joueurs découvrent l'histoire en jouant.
