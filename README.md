# Minecraft — The Lost Civilization

**Une aventure coopérative Vanilla+ qui commence comme Minecraft et vous emmène progressivement bien au-delà.**

Construisez votre maison, cultivez vos terres, développez un atelier. Partez ensuite à la découverte d'un monde dont vous ignorez encore l'histoire. L'ingénierie, les expéditions et les découvertes scientifiques deviennent les instruments d'une aventure collective, sans jamais supprimer la liberté de construire ou d'explorer à votre rythme.

## Jouer sur la carte prédéfinie de TLC (Windows)

**La carte de départ Core 0.3.5 est incluse dans le dépôt.** Aucun fichier ZIP supplémentaire n'est nécessaire : chaque nouvelle installation récupère la même carte de référence, et non un monde aléatoire. La préparation et la vérification hors jeu sont possibles dès maintenant. Les étapes de démarrage et de connexion ci-dessous restent en attente de reprise des essais (directive du 24/12).

### Prérequis

Sur le PC hôte, installer :

- [Git](https://git-scm.com/downloads) (facultatif si téléchargement ZIP).
- Python **3.11+**.
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) avec un moteur local **28.0.0 minimum**, en mode conteneurs Linux.
- [Prism Launcher](https://prismlauncher.org/download/) et Java 21 (64 bits).
- Un compte Microsoft possédant **Minecraft Java Edition** (pas Bedrock), une connexion Internet pour les dépendances et suffisamment d'espace disque et de RAM.

### Premier lancement

**1. Récupérer le projet**

Dans PowerShell :

```powershell
git clone https://github.com/Braoux/Minecraft---The-Lost-Civilization.git
cd Minecraft---The-Lost-Civilization
```

Sans Git, cliquer sur **Code → Download ZIP** sur GitHub puis extraire entièrement le dossier.

**Hors jeu, même pendant la pause :** double-cliquer sur `Verifier-TLC.cmd` à la racine pour vérifier la carte publique, le pack client direct et, si elle existe, la préparation locale sans rien modifier. Une préparation absente n'est pas une erreur ; double-cliquer alors sur `Preparer-TLC.cmd` pour préparer exclusivement les fichiers de livraison dans le clone. Python 3.11+ est nécessaire, mais ni Docker ni Minecraft ni compte. Ces deux scripts n'acceptent pas d'archive alternative et ne démarrent rien ; ne pas utiliser `Jouer-TLC.cmd` pendant la pause des essais. En terminal (Windows/Linux), mêmes opérations : `python -B launch/play.py verify`, puis si nécessaire `python -B launch/play.py prepare`. En cas de refus, conserver le clone et ne supprimer aucun dossier ni volume.

**2. Démarrer le serveur (après reprise des essais)**

Ouvrir Docker Desktop et double-cliquer sur `Jouer-TLC.cmd` à la racine du dossier. Accepter personnellement l'EULA Minecraft puis renseigner le ou les pseudos Minecraft Java autorisés (1 à 4).

Le lanceur vérifie et installe automatiquement la carte de départ et le pack client. Le serveur tente un démarrage fermé et ne s'ouvre en local que si les contrôles réussissent. Attendre le message **« Alpha développement disponible »** ; en cas de refus, ne pas effacer de fichier ni de volume Docker.

**3. Démarrer le client Minecraft**

Dans Prism Launcher :

1. Ajouter son compte Microsoft.
2. Choisir **Ajouter une instance → Importer**.
3. Sélectionner le fichier `.tlc/alpha-0.3.5/tlc-alpha-core.mrpack` dans le dossier du projet.
4. Vérifier Java 21 et laisser Prism installer les dépendances. Ne pas modifier les versions des mods.
5. Lancer l'instance, ouvrir **Multijoueur → Ajouter un serveur** et saisir `127.0.0.1:25578` depuis le PC hôte.

### Option graphismes (nouveaux profils clients uniquement)

Le profil Core ci-dessus reste la référence et le seul pack serveur. Pour essayer les graphismes R2, double-cliquer sur `Graphismes-TLC.cmd` à la racine (Python 3.11+ ; ou `python -B pack/build_graphics_r2.py`). Importer dans **une nouvelle instance** Prism l'un des quatre fichiers générés dans `dist/` :

| Profil | Fichier à importer | Usage conseillé à tester |
| --- | --- | --- |
| Fluide | `tlc-alpha-0.3.5-graphics-r2-fluide.mrpack` | Sodium + FerriteCore, repli optimisé |
| Immersion | `tlc-alpha-0.3.5-graphics-r2-immersion.mrpack` | Nature, animaux, pluie, lumières portatives ; premier candidat GTX 1660 Ti |
| Qualité | `tlc-alpha-0.3.5-graphics-r2-qualite.mrpack` | Immersion + nuages enrichis et lumière mobile détaillée ; premier candidat RTX 4060 |
| Panorama | `tlc-alpha-0.3.5-graphics-r2-panorama.mrpack` | Qualité + relief lointain en cache ; expérimental |

Tous les ajouts sont uniquement clients et téléchargés auprès de leurs auteurs par Prism ; carte, pack serveur et ses trois mods sont inchangés. Aucun shader n'est imposé. Ne jamais importer côté Docker ni écraser Core. Ce sont des candidats installables ; effectuer une session de validation contrôlée avant adoption. Le laboratoire unifié (sous-marin/espace inclus) dispose d'un candidat séparé, uniquement avec `--include-unified-lab`, **incompatible avec le serveur alpha seul**. Voir [le guide R2 et le protocole de qualification](docs/graphics-r2.md). R1 reste reproductible via `python -B pack/build_graphics.py`. Si une archive de profil déjà présente diffère, les constructeurs refusent le lot sans écraser les anciens fichiers : conserver ces fichiers et choisir un nouveau dossier dédié (voir [conservation des profils](docs/graphics-r2.md#conserver-les-anciens-fichiers-de-profil)).

### Option avions (candidat, copie de la carte)

Pour faire apparaître un biplan ou un dirigeable, TLC dispose d'un candidat **Aircraft R1** : Core 0.3.5 + Immersive Aircraft 1.7.0, installé côté client **et** serveur. La campagne et son volume originaux restent inchangés. Après sauvegarde fermée, depuis le clone, `python -B server/prepare_aircraft.py --whitelist VotrePseudo` prépare une copie privée et son pack Prism ; aucun serveur n'est démarré automatiquement. [Mode d'emploi, commandes d'apparition et limites](docs/alpha-aircraft.md). Ce n'est pas une promotion qualifiée du serveur officiel.

**4. Arrêter, sauvegarder et reprendre**

| Action | Fichier à lancer |
| --- | --- |
| Vérifier le clone hors jeu | `Verifier-TLC.cmd` |
| Préparer les fichiers hors jeu, si absents | `Preparer-TLC.cmd` |
| Jouer ou reprendre la session (après reprise autorisée) | `Jouer-TLC.cmd` |
| Arrêter proprement le serveur | `Arreter-TLC.cmd` |
| Arrêter puis exporter une sauvegarde locale | `Sauvegarder-TLC.cmd` |
| Vérifier ensuite la dernière sauvegarde locale, hors jeu | `server/Verifier-sauvegarde.cmd` (dans le clone local) |

Ce tableau décrit la procédure de reprise ; ne pas relancer une session ou une sauvegarde de qualification pendant la pause des essais. La vérification de sauvegarde existante est indépendante : après un futur arrêt/sauvegarde autorisé, elle relit le dernier couple TAR/SHA-256 du dossier local, sans arrêter, redémarrer, restaurer ou toucher au volume. [Procédure et limites du vérificateur](server/alpha-backup-check.md). Un résultat `TLC_BACKUP_CHECK_PASS` est un contrôle d'intégrité et de format, pas une preuve de lignée, de fraîcheur par rapport à la session ni de restauration réelle. Un refus ne justifie aucune suppression.

Les prochains lancements réutilisent le même volume Docker. Les sauvegardes sont stockées dans `%LOCALAPPDATA%\TLC-Campaign-Alpha\backups`. Ne jamais supprimer le volume pour résoudre une erreur, ni remplacer une sauvegarde par une nouvelle carte de référence. Un nouveau clone sur le même PC ne crée pas une deuxième campagne : le lanceur utilise une seule lignée alpha locale.

### Mettre à jour le clone sans perdre la partie

Le clone contient la carte **de référence**, pas le monde joué du serveur. Garder l'ancien clone, l'instance Prism Core, le volume Docker et les sauvegardes. Une mise à jour des fichiers Git n'est jamais une migration de sauvegarde.

1. Dans l'ancien clone, `git status --short`. Si le clone est propre, `git pull --ff-only` peut mettre à jour uniquement les sources suivies. Si des modifications locales existent, garder le dossier tel quel et créer un **nouveau clone dans un dossier distinct** (ou extraire un ZIP neuf séparément) ; ne pas écraser, réinitialiser ou supprimer l'ancien.
2. Dans le clone actualisé : `Verifier-TLC.cmd` sous Windows (ou `python -B launch/play.py verify`). Si la référence est exacte mais la préparation absente, `Preparer-TLC.cmd` (ou `python -B launch/play.py prepare`) est une préparation hors jeu autorisée. Si la vérification refuse, conserver l'état : pas de suppression de `.tlc`, de réparation forcée ni de re-création du monde. Sur un nouveau clone non préparé, `stop`, `status` et `backup` refusent sans créer `.tlc` ni verrou ; utiliser séparément la préparation hors jeu autorisée, ou conserver l'ancien clone préparé. Aucune réinitialisation du volume.
3. Si le client change, préparer une nouvelle instance Prism ; conserver l'ancienne et ses paramètres. Les profils R2 sont facultatifs, côté client uniquement. Ne pas modifier le pack Docker ni empiler les mods.
4. Ne relancer ni migrer le serveur pendant la pause des essais. Plus tard, une évolution de l'alpha réelle exige arrêt propre, sauvegarde fermée vérifiée, copie indépendante, comparaison de version et acceptation distincte. Un retour à l'ancien client ne signifie jamais écraser le monde joué par une ancienne carte.

Le contrôle `verify` du clone lit uniquement les références publiques et la préparation locale : il ne contrôle pas Docker, un monde joué, les sauvegardes, les comptes ni la compatibilité en jeu. Le vérificateur TAR de la dernière sauvegarde n'est pas ce contrôle du clone et n'établit pas à lui seul une autorisation de migration. [Guide détaillé de distribution et de mise à jour](delivery/README.md).


### Et pour jouer avec un ami ?

Un joueur qui rejoint ton serveur n'a besoin que de Prism, Java 21, d'un compte Minecraft Java et du **pack client exact**. Il n'a pas besoin de Docker, de la carte ni du clone. [Télécharger directement le pack client Core 0.3.5 (.mrpack)](https://raw.githubusercontent.com/Braoux/Minecraft---The-Lost-Civilization/main/delivery/client/0.3.5/tlc-alpha-core.mrpack), puis l’importer dans une nouvelle instance Prism. Pour réextraire le même fichier depuis le clone, utiliser `python -B launch/play.py export-client --output-dir "$HOME\Downloads"` depuis le clone, avec un dossier existant hors clone (voir [export du pack client](delivery/README.md#exporter-uniquement-le-pack-des-invités-hors-jeu)). Aucun monde ni serveur n'est préparé. Voir [Rejoindre la partie d'un autre hôte](#rejoindre-la-partie-dun-autre-hôte-joueurs-invités). L'adresse `127.0.0.1:25578` n'est utilisable que depuis le PC hôte ; l'accès distant doit être configuré et validé séparément.

### État de cette livraison

- **Fourni dans le clone :** carte de départ originale (58 fichiers, empreintes vérifiées), Minecraft 1.21.1 / NeoForge 21.1.268, pack Create/Sable/Aeronautics et lanceurs. Aucun JAR tiers n'est livré ; les dépendances sont téléchargées à l'installation.
- **Non fourni :** sauvegarde personnelle, bible narrative privée, arcs non intégrés et laboratoire unifié.
- **Vérifié :** reconstitution de l'archive de référence dans un clone neuf, préparation et reprise hors jeu sous Windows et Linux, 12 tests unitaires et 9 contrôles CI verts pour la distribution ([PR #874](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/874), [CI](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51926320826)) ; diagnostic en lecture seule #879, 17/17 tests hors jeu par environnement Windows/Linux ; export du pack client seul #888, 20 tests locaux et [CI Windows/Linux](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/52576114577) vertes ; téléchargement direct de ce même pack #891, [CI d'égalité des octets](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/52581629684) verte sur les deux OS.
- **Reste à valider :** démarrage réel Docker/Windows, connexion Minecraft authentifiée, partie et sauvegarde/reprise en jeu. Cette version est un candidat alpha, pas une campagne complète ni une ouverture publique qualifiée. Les essais de jeu restent soumis à la reprise de qualification.

Pour préparer les fichiers sans lancer de serveur, double-cliquer sous Windows sur `Preparer-TLC.cmd`, ou exécuter sous Windows/Linux `python -B launch/play.py prepare` (ou `python3` selon le système). L'hébergement de la carte prédéfinie via le lanceur actuel est **Windows uniquement** ; le socle technique de développement peut être lancé séparément sous Linux.

[Guide de distribution](delivery/README.md) · [Suivi de la livraison #873](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/873) · [Qualification #346](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/346)

## La vision

- Un monde de survie partagé, construit librement, que l'on enrichit au fil des découvertes et des extensions.
- Une campagne originale et non linéaire : comprendre le monde par l'observation, l'exploration, les expériences et la confrontation d'hypothèses, sans guide omniscient.
- Des voyages qui donnent du sens aux machines : relief, distances, profondeur, altitude et autonomie. Véhicules terrestres, trains, aéronefs, navires et exploration spatiale.
- Une véritable coopération : les premiers grands voyages collectifs nécessitent quatre postes aux responsabilités complémentaires, pas simplement quatre sièges. Les joueurs gardent la liberté de vivre et construire ensemble ou seuls entre les expéditions.
- Un foyer, des activités quotidiennes, des cartes et des souvenirs qui rendent le retour aussi important que le départ. Reprise volontaire après une absence, sans obligation ni révélation imposée.
- Une présentation soignée et adaptable à des PC modestes (objectif GTX 1660 Ti), sans shader obligatoire.

Le scénario, les lieux cachés et les solutions ne sont pas publiés. [Constitution](docs/constitution.md) · [Cahier des charges](docs/requirements.md).

## À quel stade est le projet ?

**En développement actif — état au 30 décembre 2026 (01h42). Candidat alpha de départ Core 0.3.5 téléchargeable, pas encore qualifié en partie réelle.** La carte de départ et son lanceur sont inclus dans le dépôt depuis le 26/12 ; la bible narrative et les sauvegardes personnelles restent privées. Le jalon visé du lundi 28 décembre est passé sans ouverture qualifiée constatée. La prochaine première partie durable reste conditionnée aux preuves restantes, sans nouvelle date annoncée.

| Axe | Ce qui existe / ce qui reste à faire |
| --- | --- |
| **Première alpha / carte de départ** | Le paquet de départ exact Core 0.3.5, auparavant privé, est maintenant intégré au clone. Identité de lignée, sauvegarde et restauration sur copies isolées vérifiées ; le lancement réel sur le poste, la connexion authentifiée, la sauvegarde de la partie et la boucle de jeu sont encore à qualifier. [#346](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/346) · [contrat et portes d'acceptation](docs/alpha-private-handoff.md) |
| **Coopération** | Accès local et distant prévu avec compte Minecraft Java individuel, liste blanche et un seul tunnel de jeu gratuit, installé par l'hôte seulement. Aucun tunnel actif ni accès distant réel confirmé. [#351](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/351) · [sécurité d'accès](docs/alpha-playit-access.md) |
| **Socle technique** | Minecraft 1.21.1 / Java 21 / NeoForge 21.1.268. Create 6.0.10, Sable 2.0.6 et Aeronautics Bundled 1.3.3 épinglés dans le Core ; démarrage et connexion locale démontrés en laboratoire, mécanisme Create utilisé en jeu. [Manifeste](pack/core.index.json) |
| **Laboratoire et véhicules** | Une version a déjà été essayée par le commanditaire ; les retours sur direction, vitesse, navigation et locomotion sont consignés. Le candidat unifié plus récent de onze stations possède des preuves serveur fermé ; un client graphique de développement a séparément atteint le menu sans authentification. Ce ne sont pas des preuves d'une nouvelle release joueur validée. Conduite, marche à bord, plongée, vol, équipe de quatre et reset en vraie session restent des critères séparés. [#546](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/546) · [catalogue](lab/playable/CATALOG.md) · [socle unifié](lab/playable/unified/README.md) |
| **Campagne et territoire** | Première interaction vérifiée côté serveur sur une copie de développement ; version de départ préservée. Des modèles, structures et contrats d'auteur privés ont été fabriqués et revus ; aucun contenu nouveau n'a été activé dans la sauvegarde livrée. [#75](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/75) · [#56](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/56) · [#123](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/123) |
| **Fonctionnalités et progression** | Bibliothèques inactives séparées : core 27 sources, candidat carnet 14 sources (roster historique 13 distinct). Contrats de progression, préparation, partage volontaire et aide de terrain en développement ; source compilée ne signifie pas mod installé ou usage réel. [Inventaire](runtime/expedition-core/INACTIVE-LIBRARY-BUILD.md) · [#120](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/120) · [#521](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/521) |
| **Espace et rendu** | Quatre profils clients graphiques R2 candidats (Fluide, Immersion, Qualité, Panorama), plus profil de laboratoire séparé ; sans changement serveur ni shader. Contrôles de références et de menu synthétique historiques, pas de qualification GPU joueur. Le voyage piloté à quatre, l'habitat mobile et les performances réelles restent à démontrer. [#339](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/339) · [#558](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/558) · [#361](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/361) |

**Priorité actuelle :** développer le contenu et les fonctionnalités utiles à la campagne, préparer des évolutions additives et préserver les sauvegardes de l'alpha. Les qualifications techniques et essais joueurs sont suspendus sur décision du 24 décembre à 22h01. Les CI ordinaires de compilation et contrôle documentaire restent distinctes de la qualification de jeu. Aucun nouveau test Minecraft ni changement de sauvegarde n'est revendiqué depuis cette directive.

**Livraisons du 26 décembre :** [#874](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/874) fusionnée : carte de départ publique intégrée au clone, lanceurs à la racine, préparation vérifiée hors jeu sur Windows/Linux, 12 tests et 9 contrôles CI réussis. [#878](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/878) fusionnée : quatre profils graphiques R2 clients + candidat laboratoire isolé, références épinglées ; 24 tests R1/R2 et contrôles historiques décrits dans la PR. Lancement réel, sauvegarde/reprise, connexion et expérience graphique sur les PC restent à qualifier. Aucun shader, mise à niveau serveur ou migration de sauvegarde.

**Évolutions du 29 décembre :** [#879](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/879) diagnostic en lecture seule du clone et mise à jour non destructive, 17/17 tests hors jeu Windows/Linux ; [#880](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/880) sommaire de reprise du carnet filtré, 62 vérifications du modèle et CI ordinaires ; [#881](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/881) quatre fiches facultatives de répétition pour la relève d’équipage, 4 CI ordinaires, aucune attribution ou action ; [#882](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/882) comparaison auteur hypothétique entre ouvrage et trajet naturel, six tests dédiés et CI Atlas/R&D, pas une mesure de temps ou un bénéfice réel ; [#883](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/883) aide privée à la préparation d’un repère à partir de la carte et de la bannière tenues, geste manuel facultatif, quatre CI ordinaires et aucune lecture de données cartographiques ni pose. Ces nouveaux éléments de contenu et modèles restent des candidats non activés en jeu ; aucun changement de carte, de sauvegarde, de serveur ou de qualification joueur.

**Dernier point (30/12, 02h36) :** étude du candidat civil AeroIE, deux lots d’auteur privés relus, aucune activation ni nouvelle qualification. [Journal et reprise actuels](docs/progress-current.md). 49 tickets ouverts, alpha inchangée.

**Incrément précédent (01h42) :** [#927](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/927) : vérification en lecture seule du pack client direct dans le clone, refus d’absence/divergence/lien symbolique, CI Windows/Linux verte. [#926](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/926) : 41e concept R&D non adopté, compagnon au choix. Enquête intermédiaire privée relue et complément borné de l’index d’auteur (16 lots, 51 sorties, 105 références distinctes vérifiées), aucune implantation. [Journal](docs/project-progress.md).

**Incrément précédent (01h20) :** [#923](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/923) : matrice documentaire des neuf axes hors véhicules, socle exact, dix tickets, versions et niveaux de preuve ; seul deuxième critère documentaire #505 validé (2/5). [#924](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/924) : contrôle d’une référence physique distincte dans le système d’observation existant, source inactive ; 1 742 assertions pures, compilation ABI, cinq CI ordinaires après correction des pins et du roster. Nouvelle séquence avancée d’auteur privée, six moments et huit cas, revue indépendante sans implantation. [Journal](docs/project-progress.md).

**Incrément précédent (00h45) :** [#920](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/920) : les actions réservées à un clone préparé refusent sans créer d’état sur clone neuf ; le vérificateur de sauvegarde existant est distingué du contrôle du clone, deux CI ordinaires. [#921](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/921) : reçu terminal du modèle d’équipage distinct du checkpoint reprenable, v1 historique octet pour octet, 2 830 assertions pures, compilation ABI et quatre CI ; persistance terminale désactivée. Séquence d’auteur avancée et modèle documentaire littéral unique conservés en privé avec 25 sources épinglées ; aucun contenu implanté. [Journal](docs/project-progress.md).

**Incrément précédent (00h20) :** [#917](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/917) : publication R1/R2 non destructive et chemins ambigus refusés, 6 CI hors jeu vertes (alias Windows 8.3 et POSIX // effectivement exercés). [#918](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/918) : transcription volontaire du carnet dans un livre éditable tenu, sélection exacte et verrou propriétaire, 654 assertions pures, compilation ABI de 14 sources et 4 CI ordinaires ; route inactive, aucun livre créé en jeu. [#916](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/916) : 40e concept R&D non adopté, observation du jardin sans corvée. Support d’auteur privé de 64 placements inertes conservé et relu, aucun équipement actif ni pose. [Journal](docs/project-progress.md).

**Incrément précédent (29/12, 23h45) :** [#913](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/913) : variante source de six guides personnels, alternative non co-chargeable au core 27, notebook 14 séparé ; quatre contrôles statiques, deux CI ordinaires, aucun JAR ni activation. [#914](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/914) : préparation de trajet ferroviaire fini A/B, 1–4 trajets, escales explicites ; 106 assertions pures, compilation ABI séparée et quatre CI ordinaires, objet Schedule non créé, marche/usage réel HOLD. [#912](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/912) : 39e concept R&D non adopté, secours sans attente imposée. Support d’auteur privé de 39 cellules inertes conservé, 18 composants actifs proposés hors archive. [Journal](docs/project-progress.md).

**Incrément précédent (23h10) :** [#910](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/910) : préflight des cinq recettes publiques contre 1–8 archives de référence épinglées, collisions et doublons bornés, 21 tests synthétiques et CI ordinaire verte ; couverture externe inconnue, aucune installation. [#908](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/908) : album d'auteur privé de 1–8 PNG choisis, paire de packs déterministe non installable, cinq tests synthétiques locaux et CI verte ; capture/affichage/propriétaire réels HOLD. [#909](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/909) : contrat candidat du Director, trois situations fictives, aucune exécution. Ressource éditoriale privée de 40 entrées, aucune preuve/progression accordée. [Journal](docs/project-progress.md).

**Incrément précédent (22h40) :** [#906](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/906) fusionnée : raccord pur entre observation de 54 emplacements et intention de contribution personnelle, sur Frame complète et frontière extérieure réellement attestée attendues du propriétaire. Empreinte de 52 emplacements protégés, 112 assertions et quatre CI ordinaires vertes ; provenance/fraîcheur/autorité et transfert réel HOLD, aucune activation. [#905](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/905) : 38e concept R&D non adopté, habitat réaffectable ; #361 1/7 pour le seul livrable configurations + guide. Deux alternatives d'atlas distinctes comparées, lot d'auteur privé relu, aucune implantation ni canon ajouté. [Journal](docs/project-progress.md).

**Incrément précédent (22h15) :** [#903](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/903) fusionnée : composition source de deux lecteurs de matériaux existants, 54 emplacements typés, empreintes et revalidation de l'identité avant/après lecture. Aucun transfert, frontière extérieure inventée ni activation ; 90 assertions pures, quatre CI ordinaires vertes. Deux lots d'auteur privés relus : alternative macro-topologique indépendante A3 et une séquence volontaire, sans implantation ni canon ajouté. A2 et le lot B de #123 restent HOLD. [Journal](docs/project-progress.md).

**Incrément précédent (21h50) :** [#901](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/901) fusionnée : défaut opérationnel constaté par le futur propriétaire suspend le suivi TEAM, résolution complète plus vérification fraîche au même tick/fence requises pour reprise, contribution et clôture. Aucune panne, arrêt ou réparation physique implémentée ; source inactive, 2 715 assertions et quatre CI ordinaires vertes. [Contrat de télémétrie facultative](docs/design/remote-telemetry-contract.md) : comportement distant et repli sans centre documentés, aucun transport ou capteur livré. #505 critère documentaire 1 vérifié ; nouveau lot d'auteur privé relu sans implantation. [Journal](docs/project-progress.md).

**Incrément précédent (21h10) :** [#899](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/899) fusionnée : préparation de l'intention de contribution personnelle exacte ou de restitution d'un reçu propre encore dû, via le registre et codec existants ; aucune mutation ni transfert. 75 assertions pures, quatre CI ordinaires vertes, code inactif. [#244](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/244) 1/3 après vérification documentaire du protocole futur non exécuté. Nouvelle séquence d'auteur privée à quatre postes relue, aucune implantation. [Journal](docs/project-progress.md).

**Incrément précédent (20h40) :** [#897](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/897) fusionnée : retrait groupé facultatif des catégories privées du carnet, tout ou rien et annulation temporaire de la sélection exacte, sans modification des partages de phases. Source inactive, 72 assertions pures et quatre CI ordinaires vertes. Deux critères documentaires vérifiés séparément : [#383](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/383) 3/4, [#373](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/373) 2/4 ; implantation/expérience toujours HOLD. Nouvelle brique privée d'ingénierie facultative, conservée et relue sans mise en jeu. [Journal](docs/project-progress.md).

**Incrément précédent :** [#895](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/895) fusionnée : quatre confirmations individuelles fraîches et révocables des titulaires courants sont nécessaires avant la décision distincte de début/reprise du suivi collectif. Aucun départ automatique ni contrôle véhicule ; code inactif. Une nouvelle séquence d’auteur privée de continuité avec la survie libre est conservée et relue sans nouveau lieu, objet, canon, récompense ou contenu publié. Quatre CI ordinaires vertes, pas de test joueur. [Suivi](docs/project-progress.md).

Évolutions de contenu antérieures (25 décembre, 20h55 Paris) : [préparation des matériaux d’une halte](runtime/expedition-core/SIGNED-CAMP-GUIDE.md), [briefing local à plusieurs sujets](runtime/expedition-core/LOCAL-DEPARTURE-BRIEFING.md), [ravitaillement par vagues](docs/design/atlas-author-relay-waves.md), [aménagement intérieur de vie commune](docs/design/habitat-communal-interior-pattern.md), [continuité narrative](docs/design/campaign-continuity-composition-author-v01.md), [neuf structures d’auteur](docs/design/expedition-structure-library.md) et [sélection des 14 ressources génériques](docs/design/expedition-materials-selection-v1.md). #862–#870 fusionnées, treize CI ordinaires vertes ; #869 liste personnelle du ravitaillement librement choisie, non activée. [37 concepts R&D non adoptés](docs/design/rd/README.md). Ni source compilée ni fabrication d’auteur ne vaut installation. [Point de reprise et preuves](docs/progress-2026-12-25-2055.md), [journal historique](docs/project-progress.md).

**Suivi de l’ouverture :** [#346](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/346) conserve 3 critères cochés sur 5 (ce n’est pas un pourcentage d’achèvement du jeu) ; 49 issues sont ouvertes au relevé du 29/12 (14 P0, 27 P1, 8 P2 selon les titres), dont #873 toujours ouvert (3 critères sur 5). Les deux critères restants exigent démarrage réel, sauvegarde/relecture, preuve de parcours réel et qualification du candidat public de départ ; aucun nouveau contenu facultatif ne les remplace. L’ensemble de la campagne, les véhicules avancés et les shaders ne sont pas des prérequis à la première partie privée.

## Installation du socle de développement (sans carte prédéfinie)

Le parcours suivant est un mode **distinct** pour développer ou tester les mods Core dans un monde neuf, sans spoilers. Si votre objectif est de jouer sur la carte de TLC, utilisez le lanceur précédent, pas ces commandes Docker Compose.

Les instructions ci-dessous documentent la mise en route pour une nouvelle machine. Les essais de jeu et la qualification de l'alpha étant actuellement suspendus, attendre leur autorisation avant de lancer un serveur ou de tester la partie. Les étapes de récupération et de vérification hors jeu sont indépendantes.

### 1. Prérequis

Sur le PC qui héberge le socle de développement (Windows ou Linux) :

- [Git](https://git-scm.com/downloads), ou téléchargement du dépôt via **Code → Download ZIP** sur GitHub.
- Python 3 (3.11 ou plus récent recommandé) pour générer les packs.
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) sous Windows, ou Docker Engine sous Linux (moteur **28.0.0 minimum**, Compose v2). Démarrer Docker avant de poursuivre ; utiliser le moteur local et les conteneurs Linux.
- [Prism Launcher](https://prismlauncher.org/download/), Java 21 (64 bits) et un compte Microsoft disposant de Minecraft **Java Edition** pour le PC joueur. Bedrock Edition ne convient pas.
- Une connexion Internet au premier lancement pour récupérer les dépendances, ainsi que suffisamment d'espace disque et de RAM pour Minecraft et le serveur. Le serveur Core utilise 4 Go de RAM par défaut ; le poste de référence visé dispose de 16 Go de RAM au total (objectif matériel, pas minimum validé).

Un joueur invité qui ne souhaite que rejoindre un serveur n'a besoin ni de Git, ni de Python, ni de Docker : voir la section « Rejoindre la partie d'un autre hôte ».

### 2. Récupérer le projet

Ouvrir PowerShell sous Windows ou un terminal sous Linux :

```sh
git clone https://github.com/Braoux/Minecraft---The-Lost-Civilization.git
cd Minecraft---The-Lost-Civilization
```

Sans Git, télécharger le ZIP du dépôt, l'extraire entièrement dans un dossier local et ouvrir un terminal à sa racine (celle qui contient ce README, `pack/` et `server/`). Si GitHub demande un accès, celui-ci doit être accordé au compte personnel du lecteur.

Vérifier les outils sur le PC hôte :

```sh
git --version
python --version
docker version --format '{{.Server.Version}}'
docker compose version
```

Sous Linux, remplacer `python` par `python3` si nécessaire ; sous Windows, `py -3` est également possible. La commande Git est inutile si le projet a été récupéré par ZIP. Vérifier la version Java 21 dans Prism (une autre version de Java installée sur le système ne suffit pas à configurer le profil).

### 3. Préparer le profil Core (client et serveur)

À la racine du dépôt :

```sh
python pack/build.py --check
python pack/build.py
```

Le script fabrique deux manifestes Modrinth sans embarquer de JAR. Pour ce parcours, utiliser uniquement `dist/tlc-lab-core.mrpack` (et non `tlc-lab-create.mrpack`). Le profil épingle Minecraft 1.21.1, NeoForge 21.1.268, Create 6.0.10, Sable 2.0.6 et Aeronautics Bundled 1.3.3.

Dans Prism Launcher :

1. Ajouter son propre compte Microsoft/Minecraft.
2. Choisir **Ajouter une instance → Importer** et sélectionner `dist/tlc-lab-core.mrpack`.
3. Laisser Prism récupérer les dépendances, vérifier Java 21 dans les paramètres de l'instance et conserver le profil sans shaders. Ne pas installer les mods dans une ancienne instance et ne pas les mettre à jour individuellement.

À cette étape, le manifeste est préparé ; la présence des fichiers ne prouve pas que le jeu est qualifié. Une fois les essais autorisés, on peut lancer l'instance et créer un monde solo neuf pour découvrir les mods sans serveur Docker. On obtient le socle moddé, pas le contenu scénarisé ni les véhicules préassemblés du laboratoire.

### 4. Héberger le socle Core en local (une fois les essais autorisés)

Depuis la racine du dépôt, copier l'archive client exacte et le fichier de configuration :

**Windows (PowerShell)**

```powershell
Copy-Item dist/tlc-lab-core.mrpack server/lab-pack.mrpack
Copy-Item server/.env.example server/.env
.\pack\check-parity.ps1 -Profile Core -ClientArchive 'dist/tlc-lab-core.mrpack'
cd server
```

**Linux**

```sh
cp dist/tlc-lab-core.mrpack server/lab-pack.mrpack
cp server/.env.example server/.env
sha256sum dist/tlc-lab-core.mrpack server/lab-pack.mrpack
cd server
```

Ne pas continuer si le contrôle affiche un refus ou si les deux empreintes SHA-256 diffèrent. Sous Windows, suivre le [guide de parité](pack/parity.md) si PowerShell bloque le contrôle. Ces copies sont destinées à une installation neuve : ne pas écraser un `.env` ou un pack déjà utilisé.

Ouvrir `server/.env` dans un éditeur et remplacer les valeurs d'exemple :

```dotenv
EULA=FALSE
MEMORY=4G
WHITELIST=VotrePseudoMinecraft
```

Utiliser le ou les pseudos Minecraft Java exacts, séparés par des virgules. Ne pas commiter ce fichier. Dans un terminal sans variables `EULA`, `WHITELIST` ou `MEMORY` héritées, vérifier la configuration sans démarrer le serveur :

```sh
docker compose -p tlc-core -f compose.yaml -f compose.pack.yaml config --quiet
```

Lire et accepter personnellement les [conditions Minecraft](https://www.minecraft.net/eula) avant de passer `EULA` à `TRUE` dans `.env`. En cas de refus, ne pas démarrer. Une fois prêt :

```sh
docker compose -p tlc-core -f compose.yaml -f compose.pack.yaml up -d
docker compose -p tlc-core -f compose.yaml -f compose.pack.yaml logs -f minecraft
```

Le premier démarrage télécharge les dépendances et crée un monde de développement neuf. Attendre la ligne `Done` et vérifier que les trois mods Core sont bien chargés. `Ctrl+C` quitte le suivi des journaux, sans arrêter le conteneur lancé en arrière-plan.

### 5. Se connecter, arrêter et reprendre

Sur **le même PC que le serveur**, lancer l'instance Core dans Prism, ouvrir **Multijoueur → Ajouter un serveur**, renseigner `127.0.0.1:25565` et rejoindre avec le compte figurant dans la whitelist. Cette adresse est locale au PC hôte ; elle ne fonctionne pas depuis un autre ordinateur.

Le Core de développement ne doit pas être exposé à Internet ou au réseau local : conserver le port loopback, l'authentification Minecraft et la liste blanche. Le projet Compose est limité à quatre joueurs et utilise un volume Docker persistant distinct des paquets privés.

Pour arrêter proprement et conserver le monde, depuis `server/` :

```sh
docker compose -p tlc-core -f compose.yaml -f compose.pack.yaml stop
```

Pour reprendre, garder le même dossier, le même nom de projet et relancer la commande `up -d` de l'étape 4. Ne jamais utiliser `down -v`, supprimer le volume ou réinstaller le pack par-dessus un monde existant pour corriger une erreur. Faire une sauvegarde indépendante avant toute évolution ; voir le [guide de sauvegarde](server/world-backup.md).

### Rejoindre la partie d'un autre hôte (joueurs invités)

Un invité n'a pas à héberger son propre serveur. Le pack client exact de cette alpha est téléchargeable directement ; aucune carte, aucun clone, ni Git, Python ou Docker chez l’invité. La partie et l'accès distant doivent être confirmés par l'hôte.

1. Attendre que le propriétaire confirme l'ouverture et la version de la session ; pour Core 0.3.5, télécharger le **[pack client exact (.mrpack)](https://raw.githubusercontent.com/Braoux/Minecraft---The-Lost-Civilization/3bb37d2dfb929240f9217bab7ef8b37d373e633f/delivery/client/0.3.5/tlc-alpha-core.mrpack)**, pas le paquet hôte ni la sauvegarde. Ne pas utiliser cette procédure pour rejoindre pendant la pause des essais.
2. Installer Prism Launcher, configurer son compte Minecraft Java et Java 21, puis importer ce fichier `.mrpack` dans une nouvelle instance dédiée.
3. Communiquer son pseudo Java exact à l'hôte pour la whitelist (jamais ses identifiants). Lancer l'instance et rejoindre l'adresse que l'hôte communique via le menu Multijoueur.
4. Si l'on héberge soi-même l'alpha, utiliser `Jouer-TLC.cmd` à la racine du clone, ou l'ancien ZIP hôte exact en possession du propriétaire. **Ne pas utiliser les commandes du Core de développement pour la campagne**. Le serveur de l'alpha utilise son propre volume et le port local 25578. Les accès extérieurs éventuels sont gérés par l'hôte seul via la procédure Playit validée, après qualification locale ; les invités n'installent ni Playit ni VPN. Ne pas utiliser une ancienne archive de laboratoire comme monde officiel.

Voir la [fiche joueurs](docs/alpha-player-card-fr.md), le [contrat de remise hôte](docs/alpha-private-handoff.md), la [vérification de sauvegarde](server/alpha-backup-check.md), l'[accès local/distant](docs/alpha-playit-access.md) et le [plan des mises à jour client](docs/alpha-client-update-plan.md).

### Dépannage

| Problème | À vérifier |
| --- | --- |
| Docker inaccessible | Moteur local démarré, Docker 28+ et Compose v2 ; ne pas continuer si le contrôle échoue. |
| Le pack ne se génère pas | Se placer à la racine du dépôt, vérifier Python 3 et les messages de `pack/build.py --check`. |
| « Incompatibilité NeoForge » ou mods différents | Même archive Core côté client et serveur, Java 21, versions verrouillées ; voir le [guide de parité et dépannage](pack/README.md#dépannage--incompatibilité-neoforge-avec-un-client-core). |
| Serveur inaccessible ou pseudo refusé | Attendre `Done`, vérifier le bon port, l'adresse locale et le pseudo Java exact dans la whitelist, sans désactiver les protections. |
| Mise à jour ou lancement raté | Conserver le monde, les logs et l'ancienne instance ; masquer les informations personnelles avant de partager un diagnostic. |

Le [guide du serveur](server/README.md) et le [guide des packs](pack/README.md) documentent le socle. Le [laboratoire jouable historique](lab/playable/README.md) est une autre installation, avec ses propres versions et lanceurs ; sa documentation n'est pas une invitation à relancer les essais pendant la pause. Aucun de ces parcours ne promet un accès à la campagne ni une qualification de la version actuelle.

## Contribuer et suivre l'avancement

GitHub est la source de vérité publique du projet. Les tickets portent les critères d'acceptation ; les PR et leur CI attestent d'un changement donné, pas d'une fonctionnalité jouée. Les rapports séparent conception, source compilée, comportement serveur réel sans joueur et véritable expérience en jeu.

- [Roadmap](ROADMAP.md) · [Plan de reprise de la campagne](docs/design/campaign-integration-roadmap.md) · [Tickets](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues) · [PR](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pulls)
- [Suivi du développement (journal et reprise)](docs/progress-current.md) · [Changelog](CHANGELOG.md)
- [Historique détaillé de cette page, conservé dans Git](https://github.com/Braoux/Minecraft---The-Lost-Civilization/blob/4174f082ee5a1eaa02874bdf320fb4e9e77d6e1e/README.md) : anciennes étapes et preuves natives, sans suppression.
- [Architecture](docs/architecture.md) · [Assurance qualité](docs/qa-automation.md) · [Rapports techniques](tests/reports) · [R&D Game Design](docs/design/rd/README.md)
- [Profil spatial expérimental séparé](pack/space.index.json) · [Contrat de publication sans spoilers](docs/narrative-publication.md)

Les mods et ressources tiers ne sont pas redistribués dans ce dépôt. Les versions, licences et compatibilités sont examinées avant distribution. Seule l'archive initiale de référence Core 0.3.5 a été approuvée pour la diffusion publique le 26 décembre. Ne jamais déposer une sauvegarde réelle, des données de joueurs, identifiants, secrets ou matériel narratif privé dans un ticket, une PR, un log ou un artefact public.

**Confidentialité narrative :** ce dépôt ne contient pas la bible narrative privée. Les exemples et fixtures publics sont synthétiques. Le but est que les joueurs découvrent l'histoire en jouant.
