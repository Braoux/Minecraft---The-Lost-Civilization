# #123 / #519 / #346 — bibliothèque unifiée de neuf structures génériques d'auteur

Complément **strictement auteur**, séparé de la [trousse facultative de cinq recettes](expedition-recipe-kit.md). L'objectif est de réunir des références d'aménagement déjà conçues dans un lot cohérent, en conservant exactement leurs ressources, pour qu'un futur propriétaire puisse en sélectionner une selon le terrain et le besoin, au lieu de multiplier les transferts de petits fichiers. Aucune structure n'est automatiquement posée, générée, révélée, distribuée ou débloquée. Les joueurs gardent le droit de construire autrement ou de ne rien construire.

| Sources publiques exactes | Structures | Placements de dessin |
| --- | ---: | ---: |
| [Atelier ouvert d'expédition](expedition-hall-relative-plan.json) | 1 | 327 |
| [Raccord montant](footpath-rise-relative-plan.json) | 1 | 135 |
| [Traversée courte](short-open-crossing-relative-plan.json) | 1 | 185 |
| [Deux choix de passage](route-repair-relative-plans.json) | 2 | 90 |
| [Chemins de jardin](home-garden-relative-plan.json) | 1 | 44 |
| [Aire latérale de préparation](lateral-preparation-bay-relative-plan.json) | 1 | 115 |
| [Deux modèles de halte](camp-shelters-relative-plans.json) | 2 | 99 |
| **Total des références indépendantes** | **9** | **995** |

Ce total décrit des alternatives de dessins, pas 995 cellules à poser ensemble, un coût, une emprise de chantier réelle ou un linéaire de route. Une halte légère et une halte collective sont deux alternatives. Le raccord composé #856 reste séparé afin de ne pas dupliquer automatiquement ses deux références ; le candidat d'habitat spatial est réservé à un contexte distinct. Aucun contexte ou actif narratif privé n'entre dans ce lot.

Le [constructeur borné](../../tools/build-expedition-structure-library.py) n'accepte ni argument, ni ZIP tiers, ni chemin de monde. Il lit seulement les sept sources publiques et le compilateur de structures historique épinglés par SHA-256, puis réunit les neuf NBT attendus sans réencodage, avec des métadonnées uniques de format 48. Contrôle du nombre de ressources et de placements, namespaces/chemins, bornes et CRC ; stockage dans un dossier temporaire privé neuf. Les sources et les anciennes archives ne sont pas modifiées.

**Ne pas empiler** avec le composite d'auteur antérieur ou les packs de structures séparés ayant les mêmes IDs. Il ne s'agit pas d'une installation, ni du pack de jeu, ni d'une migration de sauvegarde. La qualification ultérieure doit vérifier le monde et le format réellement chargés, l'emprise et la conservation des constructions, les appuis, dégagements, accès, retour, conflits, réversibilité et autorité, sur une copie d'abord. Aucune cellule non écrite ne peut être présumée libre ou vide. Ni terrain, ni joueur, ni durée ou stock ne sont observés par l'outil.

La pause des essais Minecraft reste en vigueur. Aucune activation, géographie imposée, autorisation de pose ou modification de l'alpha privée.

**Fabrication auteur effectivement réalisée :** une archive de 6 329 octets, dix membres uniques et neuf NBT, tous relus au format exact (DataVersion 3955). Les 995 coordonnées et états correspondent exactement aux sept dessins, aucune entité, donnée de bloc ou cellule d'air écrite. Six NBT du composite générique v2 historique et celui de l'aire latérale sont byte-identiques aux sept ressources déjà conservées ; les deux haltes sont relues à partir de leur plan exact. Copie durable d'auteur conservée hors dépôt. Aucun chargement de registre, pose, terrain, accès réel ou essai de jeu.
