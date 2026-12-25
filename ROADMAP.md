# Roadmap — The Lost Civilization

**Ordre de travail actif au 25 décembre 2026, 16h49 Paris.** La décision du 24/12 à 22h01 prévaut : **pause des essais techniques, développement de la campagne et des fonctionnalités produit.** Ne lancer aucune nouvelle qualification de mod, essai de serveur ou client, banc QA, enquête exclusivement destinée aux tests, demande de session joueur ou première connexion/réseau avant nouvelle instruction du commanditaire. Les CI ordinaires hors jeu applicables aux sources/documents modifiés restent distinctes. Ne jamais fermer un critère d'expérience sur une preuve de compilation.

## Notre objectif de livraison

Cible : première partie privée durable le **lundi 28 décembre 2026**. C'est un objectif, pas une date d'ouverture confirmée. L'alpha privée Core 0.3.5 et le pack client séparé sont remis ; il faut conserver leur lignée, les données et le monde joué lorsque les mises à jour seront possibles. Le développement du modpack complet se poursuivra sur cette même lignée. Ne pas attendre tous les véhicules, shaders ou arcs suivants pour envisager la première session, mais aucune ouverture ou promotion non qualifiée.

| Porte | État actuel | Condition qui restera à vérifier après la pause |
| --- | --- | --- |
| [#346 — alpha durable](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/346) | 3 des 5 critères d'acceptation cochés. Archive remise, lignée documentée, point de vie libre prévu. | Installation réelle, connexion, sauvegarde/restauration de la partie, reprise et preuve d'usage. |
| [#75 — ouverture](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/75) | Candidat figé ; preuve première interaction #74 côté serveur distinct. Source d'auteur exacte encore non associée au bundle accessible. | Parcours réel facultatif, interaction/retour, essai humain à l'aveugle. Ne jamais reconstruire la source absente. |
| [#351 — accès coopératif](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/351) | Sara locale, amis distants ; un tunnel Playit Minecraft Java gratuit approuvé, aucun tunnel ni accès distant constatés. | Démarrage local et auth/whitelist, garde port unique et authentification externe. [Contrat](docs/alpha-playit-access.md), [#356](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/356) repli local. |

Pour le détail, [portes A–E de livraison](docs/alpha-private-handoff.md) ; [fiche joueurs](docs/alpha-player-card-fr.md) uniquement après ouverture confirmée.

## Chantiers par priorité réellement exécutable pendant la pause

Les annotations récentes de tickets et les dépendances prévalent. Les actions qui exigent un essai sont bloquées **sur leur propre périmètre**, pas sur l'ensemble du projet. Les réalisations de source et auteur restent candidates, non activées.

| Rang / tickets | Prochaine unité utile et nature de la preuve |
| --- | --- |
| P0-LIVRAISON — #346 / #75 / #351 | Préparation de release et mises à jour additives, préserver archive et manifeste exacts. [Évolution client](docs/alpha-client-update-plan.md) · [comparaison de révision additive](server/compare-alpha-base-revision.md) · [vie libre et reprise](docs/design/alpha-free-survival-stop-plan.md). Outils candidats, aucun lancement hôte, tunnel ou sauvegarde actuelle manipulée. |
| P0-CAMPAGNE — #56 / #354 / #373 / #390 | [Montage éditorial minimal](docs/design/first-session-continuity-author-v01.md) ; enrichir les futurs arcs et contenus privés cohérents sans mettre toutes les scènes dans le premier soir. [Sources retrouvées et lacunes distinctes](docs/design/campaign-source-recovery-status.md) · [composition auteur v0.1.3](docs/design/campaign-continuity-composition-author-v01.md) · [outils de structures](docs/design/author-structure-pack.md). [Aperçu additif](docs/design/campaign-catalog-extension-preview.md) et deuxième arc auteur indépendant. Sept options indépendantes, aucune implantation réelle ni canon déclaré par la fabrication. |
| P0-PRODUIT — #123 / #120 / #521 | Géographie, construction utile et choix d'expédition, coopération, carnet/cartographie. [Lignée et migration](docs/design/common-map-lineage-inventory.md) · [atlas/pipelines](docs/design/atlas-pipeline-evidence.md) · [atlas logique d’auteur](docs/design/atlas-logical-author-contract.md) · [détour hypothétique](docs/design/atlas-declared-detour-preview.md) · [fenêtres d’observation](docs/design/atlas-surface-observation-windows.md) · [travaux et matières](runtime/expedition-core/WORK-FUNDING-BOARD.md) · [préparation multi-chantiers](docs/design/atlas-work-group-preview.md) · [préparation personnelle d’une contribution](runtime/expedition-core/WORK-CONTRIBUTION-PREPARATION.md) · [pupitre des rôles](runtime/expedition-core/CREW-VOYAGE-ROLE-PANEL.md) · [carnet](runtime/expedition-core/EXPEDITION-NOTEBOOK.md) · [cartographie Vanilla](docs/design/cartography-practice-vanilla.md) · [lecture de barils](runtime/expedition-core/NATIVE-MATERIAL-BARREL-OBSERVATION.md) · [bibliothèques inactives](runtime/expedition-core/INACTIVE-LIBRARY-BUILD.md). Sources core27 et carnet13 séparées ; véritables droits, transfert, présence, déplacement et lecture/jouabilité restent non qualifiés. |
| P0-PRODUIT véhicule — #407 / #289 / #290 | Respecter les priorités déclarées par le commanditaire après sa session : premier dirigeable collectif habitable, meilleure direction et propulsion terrestre, marche sur train en mouvement ; conception fonctionnelle seulement tant que pause. Les preuves natives historiques ne valent pas conduite humaine. [Ordre produit du 24/12](docs/product-priority-2026-12-24.md) · [quai neuf élargi et accès conditionnel](docs/design/airship-no-jump-quay-candidate.md) · [observation d’amarrage candidate](runtime/expedition-core/CREW-SABLE-DOCKING-OBSERVATION.md) · [lecture au quai](runtime/expedition-core/CREW-DOCK-CONSTRAINT-PRESENTATION.md). |
| P1-PRODUIT — #505 / #514 / #519 / #520 / #517 / #512 | Archéologie active, foyer, vie quotidienne, bivouacs et entraide, préparation locale du centre de contrôle. Concevoir de vrais usages, réutiliser les mécanismes existants ; aucune récompense artificielle ou collecte automatique. [Guide signé](runtime/expedition-core/SIGNED-CAMP-GUIDE.md) · [campements](docs/design/camp-shelter-patterns.md) · [briefing](runtime/expedition-core/LOCAL-DEPARTURE-BRIEFING.md) · [guide sécurité](runtime/expedition-core/EXPEDITION-SAFETY-GUIDE.md). |
| R&D de soutien — #124 / #305 | Enrichir [catalogue](docs/design/rd/INDEX.md) cumulatif : 32 concepts au 25/12, sources, risques, critères réfutables et niveau de preuve. Aucun concept automatiquement adopté. Les décisions guident un lot de produit, pas une recherche sans fin. |

**En attente d'essais :** #32, #38, #282, #546, #284, #406, #318 et les qualifications des véhicules, mods, graphiques et réseau sont conservées ; les essais dédiés sont suspendus. Le laboratoire doit rester une seule instance Prism, un seul serveur et une seule sauvegarde avec rapport de session commun, sans que son avancement ne retarde les autres fonctionnalités. [Couverture lab](lab/playable/qualification/BACKLOG.md) et [socle unifié](lab/playable/unified/README.md).

## Trajectoire de produit à long terme (pas un calendrier contractuel)

| Jalon | Résultat requis, indépendamment de l'ordre des expérimentations |
| --- | --- |
| Socle v0.1 / laboratoire v0.2 | Versions exactes, environnement reproductible, contrôles et première expérience de mécaniques. |
| Présentation et monde v0.3–v0.4 | Rendu adaptable au matériel cible, monde crédible, terrain, routes et structures compatibles avec les sauvegardes. |
| Coopération et persistance v0.5 | Serveur et données stables, progression collective, retenue des faits/consentements, réversibilité et mises à jour additives. |
| Première campagne v0.6 | Chapitre initial pouvant être vécu librement par les joueurs, découverte, choix et retour ; pas de recette qui bloque la survie ordinaire. |
| Campagne étendue v0.7 | Arcs cohérents et extensibles, progression scientifique et géographique, nouveaux usages, voyage piloté vers l'espace obligatoire pour cette étape, pas la vie libre. |
| Alpha à quatre v0.8 / qualification v0.9 | Quatre fonctions réellement complémentaires, activité collective et récupération en cas d'absence, compatibilité, sécurité, sauvegardes et accessibilité éprouvées en conditions de jeu. |
| v1.0 | Monde officiel, campagne initiale complète et expérience réellement validée, extensions ultérieures compatibles. |

Les anciens numéros détaillés de jalons et estimations restent documentés à leur révision historique ; aucune version n'est déclarée sortie par ce tableau. [Changelog](CHANGELOG.md) · [architecture](docs/architecture.md) · [assurance qualité](docs/qa-automation.md).

## Discipline de pilotage et historique

- Les critères précis sont dans les [tickets GitHub](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues) ; 48 issues ouvertes lors du relevé du 25 décembre à 15h36. Une PR fusionnée ne clôt pas une issue dont l'acceptation reste incomplète. Traiter le travail réalisable de plus haute priorité, ouvrir une branche et lier le ticket, revoir les dépendances et préserver les preuves.
- Ne pas réarmer une ancienne directive de validation avant d'avoir reçu la reprise des essais. [Journal précis](docs/project-progress.md) et [reprise](docs/maintainer-resume.md) assurent la continuité d'une instance à une autre.
- Préserver l'alpha Core 0.3.5, ne pas substituer une carte d'autre lignée, conserver les constructions, inventaires et progression. L'absence de source historique reste un HOLD propre, pas une permission de reconstruire. Toute modification réelle est additive, sur copie, après autorité et garanties de sauvegarde.
- Ne jamais publier les données privées de campagne, sites/seeds/coordonnées, identifiants, secrets ou fichiers de sauvegardes. Aucun secret privé dans les comptes rendus publics.
- Aucune dépense, élargissement de permission ou action irréversible sans autorisation. Les quatre joueurs actifs sont obligatoires pour les premiers grands voyages collectifs, jamais pour la survie libre.
- **Historique daté complet conservé :** [roadmap antérieure à cette consolidation, ref Git exact 5d4fbd7](https://github.com/Braoux/Minecraft---The-Lost-Civilization/blob/5d4fbd7335740759e46f5b9a5ddbcdccf7c8cea1/ROADMAP.md). Les anciennes priorités, jalons, artefacts et preuves y restent consultables ; elles ne sont pas des instructions actives. Les preuves ne disparaissent pas en simplifiant le document de pilotage.
