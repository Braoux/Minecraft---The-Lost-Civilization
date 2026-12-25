# #520 / #505 — Potager libre de retour et de préparation

Une base vivante sert aussi aux petites sessions entre deux expéditions. Ce dessin public, générique et optionnel propose une circulation autour de quatre petites parcelles de culture, sans imposer une construction, un métier ni une histoire. Il ajoute un **usage agricole matériel** distinct du bivouac #519, du soin des compagnons et de la table d'observations #514. Un joueur peut construire une seule parcelle ou agrandir à son rythme ; les quatre parcelles ne correspondent pas à quatre rôles ou quatre personnes.

## Plan de construction libre

Emprise relative 9 × 9 × 1, ouverte vers le ciel. La couronne et deux allées perpendiculaires représentent les **44 blocs de pierre (cobblestone)** du plan, sur un niveau de sol choisi et autorisé. Les quatre parcelles de 3 × 3 représentent 36 cellules réservées aux cultures, et un emplacement central reste libre si le joueur souhaite installer lui-même de l'eau. Le plan ne place que les allées : aucun sol n'est détruit ou remplacé automatiquement, aucune terre, eau ou culture n'est créée et le centre n'est pas couvert. Les cases non écrites restent entièrement libres et ne sont pas un ordre de creuser.

```
#########
#...#...#
#...#...#
#...#...#
####o####
#...#...#
#...#...#
#...#...#
#########
```

- `#` : bloc de passage, matériaux propres ou récupération volontaire. Le plan fixe seulement la forme et laisse le choix de l'orientation. Aucun pavage d'une parcelle d'autrui.
- `.` : réserve de terrain cultivable, à transformer en terre labourée par le joueur selon son terrain et les mécaniques réelles du jeu.
- `o` : emplacement central laissé libre, éventuellement source d'eau apportée et aménagée volontairement à l'intérieur d'un terrain approprié. Aucune eau n'est fournie par le plan. Si l'eau risque de couler sur une construction, geler, devenir inaccessible ou simplement si le lieu ne convient pas, choisir ailleurs ou laisser cette option de côté.

**Usage simple :** sur un terrain plat et libre choisi par le propriétaire, conserver une hauteur de circulation et des accès depuis les quatre côtés (ne rien condamner par un mur ou une porte imposée). Les allées permettent d'approcher chaque petite parcelle et de travailler sans nécessairement passer sur les cultures. Les plantes, semences, houes, eau, outils, éclairage, clôtures et ressources sont apportés uniquement par les joueurs s'ils le souhaitent, jamais inclus ni distribués par le dessin. Utiliser par exemple blé, betteraves, pommes de terre ou carottes si les ressources et conditions réelles le permettent ; aucun rendement, délai, hydratation, protection météo, sécurité contre les créatures ou disponibilité des recettes n'est attesté.

Un joueur de retour peut récolter ses propres cultures si elles sont effectivement prêtes, préparer des aliments à sa base avec les mécaniques Vanilla existantes, puis repartir ou poursuivre ses projets. Le partage d'une récolte ou l'entretien de la parcelle d'un autre reste volontaire et autorisé par le propriétaire concerné. Sans maturité, on peut simplement partir ; personne n'a de tâche quotidienne, pénalité d'absence, obligation de replantation ni objectif de quête. Une personne qui rejoint tard peut utiliser un espace vacant autorisé ou créer son propre potager. Aucun score collectif, dette, transfert, réapprovisionnement, récolte automatique, surveillance de joueurs ni déblocage de campagne.

## Source et fabrication future

[Source relative](home-garden-relative-plan.json) au format exact schema 1 du compilateur matériel existant [#390](author-structure-pack.md) : un namespace propre, une structure, 44 cellules uniques explicites de `minecraft:cobblestone`, dimensions bornées, aucun bloc fonctionnel, eau, entité, block entity, recette, commande ni fonction. Le plan est un support de construction manuelle. Les cellules réservées sont des indications de conception, non des écritures de template. Une future compilation et intégration doivent revalider palette, empreinte indépendante, site, appuis, accès, conflits, propriété et compatibilité avec les packs installés ; ne jamais poser une structure brute sur une sauvegarde habitée.

Ce lot ne fabrique pas un bâtiment en monde, n'ajoute pas de mod, ne lance pas le compilateur de structures, ne dépose aucun ZIP dans un profil ni ne crée de mécanisme de campagne. Il fournit la source matérielle du plan avec le nombre exact de cellules dessiné et un usage Vanilla immédiatement compréhensible. Les mesures de facilité de construction, confort de circulation, irrigation et récolte, ainsi que l'expérience individuelle/collective restent à observer lors d'une future qualification autorisée. Aucun test, lancement de jeu, appel de placement ou modification de sauvegarde pendant la pause. #520 et #505 restent ouverts.

Contrat de source relu sur main `412ee91c43307406bc3829a278b4c1c60d7c2ea3`, compilateur inchangé SHA-256 `00f5e009838110ea39b99973e4a68790a39881f602edf4c87ddf0f69012f541e`. Le registre de palette existant inclut `cobblestone` sans propriété ; la forme schema 1 et les limites sont cohérentes à la lecture. Aucun appel de compilation ou de test n'a été exécuté.

## Fabrication hors monde — 25 décembre, 12h57

Le plan précédemment relu a été transformé par le compilateur d'auteur existant strictement épinglé, sans modifier la règle ou les blocs : archive candidate structure-only privée de 621 octets, deux membres, un NBT de 257 octets (1 706 octets décompressés), version de données 3955, taille 9 × 1 × 9. Relecture statique : les 44 positions exactes et l'unique état cobblestone concordent, aucune entité, aucune block entity, fonction ou recette. Manifeste de fabrication et procédure de reproduction conservés en privé. **L'archive n'est ni installée ni distribuée ; aucun bloc du monde, aucune culture, eau, récolte, commande, test de jeu ou qualification réelle.** Le plan manuel reste la voie libre, la source publique est inchangée. Aucun changement de la lignée alpha.
