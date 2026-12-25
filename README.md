# Minecraft — The Lost Civilization

**Une aventure coopérative Vanilla+ qui commence comme Minecraft et vous emmène progressivement bien au-delà.**

Construisez votre maison, cultivez vos terres, développez un atelier. Partez ensuite à la découverte d'un monde dont vous ignorez encore l'histoire. L'ingénierie, les expéditions et les découvertes scientifiques deviennent les instruments d'une aventure collective, sans jamais supprimer la liberté de construire ou d'explorer à votre rythme.

## La vision

- Un monde de survie partagé, construit librement, que l'on enrichit au fil des découvertes et des extensions.
- Une campagne originale et non linéaire : comprendre le monde par l'observation, l'exploration, les expériences et la confrontation d'hypothèses, sans guide omniscient.
- Des voyages qui donnent du sens aux machines : relief, distances, profondeur, altitude et autonomie. Véhicules terrestres, trains, aéronefs, navires et exploration spatiale.
- Une véritable coopération : les premiers grands voyages collectifs nécessitent quatre postes aux responsabilités complémentaires, pas simplement quatre sièges. Les joueurs gardent la liberté de vivre et construire ensemble ou seuls entre les expéditions.
- Un foyer, des activités quotidiennes, des cartes et des souvenirs qui rendent le retour aussi important que le départ. Reprise volontaire après une absence, sans obligation ni révélation imposée.
- Une présentation soignée et adaptable à des PC modestes (objectif GTX 1660 Ti), sans shader obligatoire.

Le scénario, les lieux cachés et les solutions ne sont pas publiés. [Constitution](docs/constitution.md) · [Cahier des charges](docs/requirements.md).

## À quel stade est le projet ?

**En développement actif — état au 25 décembre 2026, 18h50 Paris. Pas de version publique jouable de campagne.** Une alpha privée Core 0.3.5 et son pack client séparé ont été remis au commanditaire. La cible est une première partie durable le lundi 28 décembre ; c'est un objectif, pas une ouverture confirmée.

| Axe | Ce qui existe / ce qui reste à faire |
| --- | --- |
| **Première alpha privée** | Le paquet de départ de la lignée Core 0.3.5 est préparé et remis. Identité de lignée, sauvegarde et restauration sur copies isolées vérifiées ; le lancement réel sur le poste, la connexion authentifiée, la sauvegarde de la partie et la boucle de jeu sont encore à qualifier. [#346](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/346) · [contrat et portes d'acceptation](docs/alpha-private-handoff.md) |
| **Coopération** | Accès local et distant prévu avec compte Minecraft Java individuel, liste blanche et un seul tunnel de jeu gratuit, installé par l'hôte seulement. Aucun tunnel actif ni accès distant réel confirmé. [#351](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/351) · [sécurité d'accès](docs/alpha-playit-access.md) |
| **Socle technique** | Minecraft 1.21.1 / Java 21 / NeoForge 21.1.268. Create 6.0.10, Sable 2.0.6 et Aeronautics Bundled 1.3.3 épinglés dans le Core ; démarrage et connexion locale démontrés en laboratoire, mécanisme Create utilisé en jeu. [Manifeste](pack/core.index.json) |
| **Laboratoire et véhicules** | Une version a déjà été essayée par le commanditaire ; les retours sur direction, vitesse, navigation et locomotion sont consignés. Le candidat unifié plus récent de onze stations possède des preuves serveur fermé ; un client graphique de développement a séparément atteint le menu sans authentification. Ce ne sont pas des preuves d'une nouvelle release joueur validée. Conduite, marche à bord, plongée, vol, équipe de quatre et reset en vraie session restent des critères séparés. [#546](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/546) · [catalogue](lab/playable/CATALOG.md) · [socle unifié](lab/playable/unified/README.md) |
| **Campagne et territoire** | Première interaction vérifiée côté serveur sur une copie de développement ; version de départ préservée. Des modèles, structures et contrats d'auteur privés ont été fabriqués et revus ; aucun contenu nouveau n'a été activé dans la sauvegarde livrée. [#75](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/75) · [#56](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/56) · [#123](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/123) |
| **Fonctionnalités et progression** | Bibliothèques inactives séparées : core 27 sources, carnet 13 sources alternatives. Contrats de progression, préparation, partage volontaire et aide de terrain en développement ; source compilée ne signifie pas mod installé ou usage réel. [Inventaire](runtime/expedition-core/INACTIVE-LIBRARY-BUILD.md) · [#120](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/120) · [#521](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/521) |
| **Espace et rendu** | Candidats techniques étudiés et preuves natives ponctuelles sur serveurs isolés. Le voyage piloté à quatre, l'habitat mobile et les performances réelles des profils graphiques restent à démontrer. [#339](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/339) · [#558](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/558) · [#361](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/361) |

**Priorité actuelle :** développer le contenu et les fonctionnalités utiles à la campagne, préparer des évolutions additives et préserver l'alpha privée. Les qualifications techniques et essais joueurs sont suspendus sur décision du 24 décembre à 22h01. Les CI ordinaires de compilation et contrôle documentaire restent distinctes de la qualification de jeu. Aucun nouveau test Minecraft ni changement de sauvegarde n'est revendiqué depuis cette directive.

Dernières évolutions : [#823](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/823) instrumentation candidate des quatre postes, [#824](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/824) deux stems d’ambiance musicale originale de 32 secondes fabriqués hors jeu, [#825](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/825) environnement auteur et couches relatives du relief, [#826](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/826) examen volontaire des métadonnées déclarées d’une carte ou boussole tenue, [#827](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/827) [pictogrammes d’équipage](docs/design/crew-role-symbols-preview.png), [#828](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/828) [lot facultatif](docs/design/optional-expedition-materials-bundle.md) de six structures génériques (781 cellules) et une recette, [#829](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/829) deux supports d’observation indépendants fabriqués en privé, [#830](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/830) préparation reproductible du lot facultatif à partir des sources versionnées. [#832](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/832) [pastille sonore volontaire](docs/design/hearth-audio-pair.md) (paire de packs d’auteur), [#833](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/833) [correctif v2 des carnets](docs/design/notebook-flat-codec-v2.md) après défaut statique de compatibilité découvert ; anciennes recettes affectées HOLD, six structures préservées à l’octet. [#835](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/835) retrait de note personnelle avec annulation volontaire temporaire (trois CI ordinaires vertes), [#836](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/836) [préparation facultative](docs/design/optional-author-staging.md) et maintien de référence sonore en cas de futur retrait de recette. Sources et actifs d’auteur, aucun ajout installé. Les CI ordinaires des sources #823 et #826 sont vertes ; aucune qualification en jeu. [Géographie relative](docs/design/atlas-logical-author-contract.md), [plan de reprise](docs/design/campaign-integration-roadmap.md), [instrumentation des quatre postes](docs/design/crew-instrumentation-integration.md), [34 concepts R&D non adoptés](docs/design/rd/README.md).

**Suivi de l’ouverture :** [#346](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/346) conserve 3 critères cochés sur 5 (ce n’est pas un pourcentage d’achèvement du jeu) ; 48 issues sont ouvertes au relevé de 18h51 (13 P0, 27 P1, 8 P2 selon les titres). Les deux critères restants exigent installation, démarrage, sauvegarde/relecture, preuve de parcours réel et release candidate protégée avant distribution ; aucun nouveau contenu facultatif ne les remplace. L’ensemble de la campagne, les véhicules avancés et les shaders ne sont pas des prérequis à la première partie privée.

## Jouer

La version complète ne peut pas encore être téléchargée publiquement. Les joueurs invités recevront le pack client exact de l'hôte lorsque la partie sera réellement ouverte. Le paquet de campagne est distinct du laboratoire ; ne pas utiliser une ancienne archive de lab comme monde officiel, mélanger les profils ou remplacer une sauvegarde existante.

- [Fiche des joueurs](docs/alpha-player-card-fr.md) : à transmettre uniquement à l'ouverture confirmée.
- [Préparation et évolution du client](docs/alpha-client-update-plan.md) : une nouvelle version ne doit pas écraser l'instance actuelle.
- [Guide du laboratoire](lab/playable/README.md) : références de développement et anciennes étapes de remise ; pas une invitation à relancer des essais pendant la pause.

## Contribuer et suivre l'avancement

GitHub est la source de vérité publique du projet. Les tickets portent les critères d'acceptation ; les PR et leur CI attestent d'un changement donné, pas d'une fonctionnalité jouée. Les rapports séparent conception, source compilée, comportement serveur réel sans joueur et véritable expérience en jeu.

- [Roadmap](ROADMAP.md) · [Plan de reprise de la campagne](docs/design/campaign-integration-roadmap.md) · [Tickets](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues) · [PR](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pulls)
- [Journal de développement](docs/project-progress.md) · [Reprendre le projet](docs/maintainer-resume.md) · [Changelog](CHANGELOG.md)
- [Historique détaillé de cette page, conservé dans Git](https://github.com/Braoux/Minecraft---The-Lost-Civilization/blob/4174f082ee5a1eaa02874bdf320fb4e9e77d6e1e/README.md) : anciennes étapes et preuves natives, sans suppression.
- [Architecture](docs/architecture.md) · [Assurance qualité](docs/qa-automation.md) · [Rapports techniques](tests/reports) · [R&D Game Design](docs/design/rd/README.md)
- [Profil spatial expérimental séparé](pack/space.index.json) · [Contrat de publication sans spoilers](docs/narrative-publication.md)

Les mods et ressources tiers ne sont pas redistribués dans ce dépôt. Les versions, licences et compatibilités sont examinées avant distribution. Ne jamais déposer de monde, carte, identifiants, secrets ou matériel narratif privé dans un ticket, une PR, un log ou un artefact public.

**Confidentialité narrative :** ce dépôt ne contient pas la bible narrative privée. Les exemples et fixtures publics sont synthétiques. Le but est que les joueurs découvrent l'histoire en jouant.
