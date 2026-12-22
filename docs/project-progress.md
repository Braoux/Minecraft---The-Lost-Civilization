# Journal de reprise

## 2026-12-21 — Début de la première ouverture

- Priorité produit actée dans [#71](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/71) : une ouverture jouable avant la qualification générale des mods. Le premier vol est conçu pour quatre joueurs actifs ; aucun vol adopté ni validé.
- [#73](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/73) clos : déroulé et plan de conception prêts, hors dépôt public. [#74](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/74) clos : première interaction exécutée sur Minecraft Java 1.21.1 sans mod, avec répétition après redémarrage. Vérification serveur, pas une partie avec joueurs.
- [#75](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/75) en cours : premier parcours en survie empaqueté avec Vanilla seul. L’interaction a été rejouée sur une copie de l’archive ; l’essai court à l’aveugle reste à faire, séparément de la durée cible et de l’essai à deux.
- [#77](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/77) et [#78](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/78) clos : début de la deuxième expédition intégré à la sauvegarde d’essai privée 0.1.2. Les deux scènes et leur liaison ont été contrôlées dans Minecraft Java 1.21.1 après extraction ; aucun vrai client, joueur ni rythme validé.
- [#79](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/79) et [#81](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/81) clos : conception de la conclusion et intégration dans la copie privée 0.1.3, rouverte sans outillage d’auteur. L’interaction précédente a été rejouée et réinitialisée ; la 0.1.2 reste intacte pour #75.
- [#82](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/82) et [#83](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/83) clos : conception et preuve du premier mécanisme coopératif.
- [#85](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/85) clos : deux postes accessibles et actionnables sans outillage d’auteur, fonctionnement rejoué après réouverture de la copie privée 0.1.4. Essais côté serveur uniquement ; le test de perception et de coopération reste à faire. La 0.1.2 préparée pour #75 reste distincte.
- [#87](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/87) et [#88](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/88) clos : terrain naturel retenu après comparaison et premier trajet contrôlé côté serveur.
- [#89](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/89) et [#91](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/91) clos : les deux premières scènes sont réunies dans la version privée 0.2.1, rouverte avec Vanilla seul. Le terrain a été régénéré puis les scènes réinstallées ; ce n’est pas une migration de sauvegarde existante. Essai humain à l’aveugle, rythme et coopération non validés (#75).
- [#93](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/93) clos : scène coopérative intégrée au même terrain dans la copie privée 0.2.2, signaux et remise au repos observés en serveur et après réouverture Vanilla. Les éléments antérieurs sont conservés. L’accès géométrique est contrôlé, la lisibilité et la coopération avec joueurs ne sont pas validées.
- [#95](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/95) clos : repères non textuels et facultatifs, trajet et états conservés après réouverture Vanilla. La copie privée 0.2.3 est figée comme candidat à l’essai #75 ; les prochains ajouts se font séparément. Lisibilité, rythme et coopération restent à observer avec des joueurs.
- [#97](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/97) et [#98](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/98) clos : conception de la première décision collective et prototype 0.2.4 de développement privé, distinct de 0.2.3. Deux accès naturels contrôlés en serveur ; flottement statique confirmé, aucun trajet piloté ni essai joueur.
- [#100](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/100) : deux observations complémentaires et facultatives dans la copie privée 0.2.5. Deux démarrages Vanilla 1.21.1, dont une réouverture depuis l’archive, ont vérifié les états attendus, un témoin négatif et les trajets existants (174 colonnes terrestres et 40 aquatiques). Aucun joueur connecté ; lisibilité, déduction, coopération et conduite restent non évaluées. La 0.2.3 reste figée pour #75. Suite : [#101](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/101), transmission facultative à un joueur absent.
- [#101](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/101) : contrat de carnet facultatif relu séparément ; 7 tests synthétiques passés (absence de partage, ordre variable, répétitions concurrentes, réouverture et isolation par monde, données invalides). Réutiliser le lecteur #72 ; aucune technologie de stockage imposée au jeu et aucune preuve Minecraft ou multijoueur à ce stade. Essai réel du banc fictif : [#103](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/103).
- [#103](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/103) : banc fictif sur deux démarrages Vanilla 1.21.1, 7 contrôles d’état et 10 demandes de publication à la console. L’absence de preuve et de demande n’ajoute rien ; l’ajout hors ordre persiste sans doublon et un schéma futur est refusé. Reproduction manuelle : `python3 -B tools/recap-publication-smoke.py --server-jar /chemin/serveur-1.21.1.jar --eula-accepted` avec Java 21 et acceptation explicite. Monde jetable, boucle locale, aucun joueur, aucun changement de pack. L’acte volontaire et la lecture en jeu ne sont pas validés. Suite privée : [#105](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/105).
- [#105](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/105) : retour d’expédition prototype 0.2.6. Choix Vanilla sans script ni verrou : les joueurs décident quoi partager, et le monde part sans observation écrite. Trois démarrages côté serveur, dépôt factice persistant après redémarrage puis retiré, 330 contrôles d’état à la construction et sur l’archive rouverte. Aucun joueur n’a rédigé, lu ni parcouru le prototype. La copie d’essai #75 reste en 0.2.3 ; suite : [#107](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/107).
- [#107](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/107) clos : expérience facultative intégrée à la copie privée 0.2.7. Deux démarrages Vanilla 1.21.1, dont un depuis l’archive, ont vérifié 11 états de la manipulation (cas partiel, ordre inverse, répétition et repos) et 198 contrôles de terrain et de mécanismes antérieurs par passage. Aucun client ni verdict joueur. Le banc initial reste une preuve distincte. L’essai #75 reste figé en 0.2.3 ; suite : [#110](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/110).
- [#72](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/72) intégré : carnet facultatif sur données fictives, contrôles hors jeu seulement. Le [résultat sans mesures exploitables du test de traction](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/38) est conservé sans relance : cette preuve n’est pas nécessaire à l’ouverture.

## 2026-12-21 — Reprise : traction, dimensions et extensions

- **Tests réels sur runner éphémère.** Rétention : [2/2 tests requis, quatre pneus conservés après assemblage](../tests/reports/gametest-assembled-tire-ci-2026-12-21.md). Persistance : [deux démarrages, deux sentinelles relues sans réécriture](qa/orbit-headless-evidence.md). Ni déplacement sous motorisation, ni trajet joueur, ni rendu validés par ces deux essais.
- **Hors jeu.** [Prototype de compatibilité des extensions](extension-compatibility-prototype.md) fusionné après CI ; valide uniquement des manifestes fictifs. Aucune sauvegarde lue ou migrée.
- **Prochaines preuves du laboratoire (en soutien de la campagne).** Pour [#38](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/38) : comparer le déplacement horizontal d’un rig alimenté à celui d’un témoin sans carburant. Pour [#56](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/56), garder les bancs publics non canoniques et séparer accès serveur, trajet et conservation des sauvegardes. Aucun nouveau test sur une machine de joueur n’est requis à ce point.

## 2026-12-21 — Reprise du laboratoire v0.2.0

- Socle adopté : [constitution v0.1.0 (#1)](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/1) et [cahier des charges (#5)](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/5), 45 exigences. Le statut historique en tête des documents n’est pas à lui seul un indicateur de fusion.
- [Qualification des versions et licences (#3)](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/3) et [laboratoire (#4)](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/4) ouverts. Le [laboratoire (#6)](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/6) est une PR de travail. Lire les résultats au dernier commit de la PR, pas seulement la description d’origine.
- Cible candidate : Minecraft Java 1.21.1, NeoForge et Java 21. Ordre : serveur de base, Create, Sable/Aeronautics sans shaders ; ensuite seulement Deep Seas, optimisation puis shaders. Pas de deuxième moteur physique dans le socle. Aucun monde définitif, accès public, achat ou service hébergé.

## Ce qui constitue une preuve

| Porte | Ce qui peut la franchir | Ce que cela ne prouve pas |
|---|---|---|
| Artefacts | Versions publiées exactes + dépendances et licences, empreintes vérifiées | Compatibilité à l’exécution |
| Préflight | Configuration Compose valide, serveur limité à l’interface locale, whitelist, versions exactes, EULA inactive au repos | Démarrage Minecraft |
| Démarrage | Monde jetable, après acceptation de l’EULA par l’opérateur ; versions et logs conservés | Connexion authentifiée ni jeu à plusieurs |
| Premier jeu | Client importable et authentifié ; reconnexion et persistance ; deux joueurs à bord d’un véhicule, pas juste deux connexions | Stabilité quatre joueurs ni performances |
| Qualité du groupe | Charge et endurance selon le protocole ; scène 1080p identique avec et sans shader sur les PC concernés | Qualité de toutes les scènes ou du monde définitif |

Le journal ne marque aucune porte franchie sur la seule foi d’une notice, d’un build ou d’un démarrage à blanc. Le premier test utilisateur pertinent doit arriver avec un commit précis, la commande, le résultat attendu et un retour simple, sans publier de pseudonymes ni de logs sensibles. Les tests de performance sur le matériel de Sara restent distincts des vérifications de serveur et ne sont pas un préalable aux contrôles sans jeu.

### Point de contrôle de la reprise

- [CI du préflight LAB-00](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/50814919094) verte au commit `cd203ea426b830112421d51b9aa4cbb0e29c4ec4` de la PR #6. C’est une validation du rendu de configuration, pas un serveur NeoForge lancé. Le journal de CI fait foi sur les sous-étapes testées.
- La distribution de test privilégie une archive `.mrpack` sans dépendances intégrées (noms, URL de l’éditeur, empreintes, côtés client/serveur). Packwiz reste une option de maintenance si le volume justifie une seconde couche. Ne pas introduire deux formats sources.
- Pas de demande de test graphique à ce stade. Préparer d’abord la configuration et le pack vérifiables ; ensuite, demander un premier démarrage local sur monde jetable, après l’acceptation personnelle de la licence, et garder la connexion en jeu comme résultat distinct.

### Rendu 1080p : protocole à préparer avant le test matériel

- Comparer d’abord sans shader, puis avec un seul shader léger. Même version du pack, même fenêtre 1920 × 1080, même distance de rendu/simulation et même itinéraire. Noter CPU, GPU, mémoire allouée et version du pilote sans publier de données privées.
- Dans une copie du monde de laboratoire, chauffer les chunks et les shaders au premier passage. Mesurer ensuite trois passages d’une minute sur le même trajet : rive, intérieur du foyer, puis structure en mouvement. Noter les moyennes et les 1 % bas par passage si des temps d’image ont été capturés ; un compteur instantané ne remplace pas ces mesures. Consigner séparément les artefacts visuels (eau, surfaces, cockpit ou ballon).
- Prioriser le PC minimal avant toute optimisation esthétique. Si le profil léger échoue, conserver le profil sans shaders et isoler la cause avant de changer plusieurs réglages. L’absence de différence de recettes et d’accès entre profils reste un critère séparé (REQ-029).

### Assemblage du pack de laboratoire

- [PR #9](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/9) empilée sur #6 : deux variantes sans shaders, Create seul et Create/Sable/Aeronautics. Les trois JAR officiels ont été contrôlés par taille, empreintes et métadonnées déclarées, mais aucun n’a été exécuté.
- [CI du pack](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/50815421726) verte pour `5e158fb08a9a97fb11ef02236dc6d50d5a94f61e` : compare les archives produites deux fois, valide le montage local en lecture seule et publie les `.mrpack` de test. Ce test n’importe pas le pack dans un vrai client.
- [Run du guide durci](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/50815375864) : préflight LAB-00 vert sur `2a1f9ed42c799aef81c1bb23cd60259c876993e9`. Docker Engine 28+ requis avant démarrage sur boucle locale. Archive du profil Core non exigée pour LAB-01 : démarrage NeoForge sans mod et connexion en local d’abord, puis ajout des couches une par une.

## 2026-12-21 — LAB-01 : première connexion locale

**Résultat rapporté par l’opérateur : serveur prêt (Done) et connexion locale réussie.** Référence mise à disposition pour le test : `2a1f9ed42c799aef81c1bb23cd60259c876993e9` (LAB-01, NeoForge seul). Aucun log ni inventaire matériel collecté. La preuve porte sur le démarrage et la connexion rapportés, pas sur la persistance, la charge ou la compatibilité des mods.

### LAB-02 — Create seul

1. Arrêter le serveur LAB-01 sans supprimer son volume. Récupérer le [code exact de LAB-02](https://github.com/Braoux/Minecraft---The-Lost-Civilization/tree/5e158fb08a9a97fb11ef02236dc6d50d5a94f61e) et l’[artefact CI](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/50815421726/artifacts/17443567124). Extraire le ZIP extérieur, pas le fichier `.mrpack`. Importer `tlc-lab-create.mrpack` comme instance client séparée, sans modifier le profil de LAB-01.
2. En gardant la configuration locale du premier test, copier **la même archive** dans le nouveau répertoire `server/` sous `lab-pack.mrpack`, et réutiliser le `.env` local sans le publier. Employer le projet Compose `tlc-create` (volume séparé) et l’override `compose.pack.yaml`. Le serveur reste joignable exclusivement à `127.0.0.1:25565` sur l’hôte.
3. Vérifier démarrage, connexion du profil Create et fonctionnement d’un mécanisme simple : une roue à eau entraîne un arbre. Si possible, arrêter proprement, relancer et constater que le mécanisme est toujours présent. Relever séparément mécanique, persistance et train à deux (non demandé pour le premier essai). En cas d’échec, noter la première erreur et ne pas ajouter Sable, Aeronautics ou shaders.

### Résultats opérateur et incident de manifeste

- LAB-01 validé : Minecraft 1.21.1 / NeoForge 21.1.268, démarrage Docker et connexion locale Prism. Le rapport serveur garde la trace de l’incident Maven HTTP 502 et de l’installateur officiel local en lecture seule.
- LAB-02 validé : pack Create côté client et serveur, connexion réussie et rotation mécanique avec roue à eau, arbres et engrenages. Aucun test de train ou de reprise du monde rapporté.
- LAB-03 partiel : versions 6.0.10 / 2.0.6 / 1.3.3, démarrage et connexion du client moddé, pièces disponibles et véhicule terrestre initial construit. Assemblage physique, moteur, conduite, passager, changement de chunks et persistance restent non testés.
- Incident résolu : le serveur Core montait le manifeste Create seul, d’où une erreur attribuée à NeoForge. Copie du fichier Core sous le nom attendu, recréation du conteneur Core et reconnexion réussie. Ne pas supprimer le volume pour ce diagnostic.
- Regrouper les essais humains : assembler et déplacer un véhicule sur monde jetable, embarquer un deuxième joueur si accessible sans ouverture publique, passer une frontière de chunks, reconnecter et redémarrer. Préparer séparément les profils graphiques et la qualification sous-marine ; ne pas réclamer un nouveau test avant que les prérequis soient prêts.
### État de reprise après qualification hors jeu

- Fusionné : laboratoire et packs (#6/#9), retours et matrice (#8), parité (#16), outil de restauration hors ligne (#13), modèle du carnet (#12), [protocole groupé et graphismes (#17)](../tests/next-local-session.md), qualification sur documentation du premier mod de cuisine (#18). #3 et #4 restent ouverts ; #7, #10 et #11 sont clos pour leur périmètre exact.
- Toujours expérimentaux, hors du pack par défaut : Deep Seas et Sodium (#14), datapack Pionniers (#15). Aucun JAR tiers redistribué. Le passage à deux joueurs, la restauration de la copie en jeu et le rendu sur GTX 1660 Ti sont des vérifications séparées.

## Reprise autonome

Pour reprendre à une autre session, commencer par [le guide du mainteneur](maintainer-resume.md), relire les dernières preuves du dépôt, puis choisir une action bornée et vérifiable. Le public et le privé restent séparés : ne pas verser de contenu narratif dans ce journal.
