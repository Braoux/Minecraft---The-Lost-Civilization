# #346 / #123 / #521 — regroupement candidat des matériaux facultatifs

> **Correction de compatibilité 1.21.1 (25/12) — HOLD.** Les recettes historiques produites par le compilateur v1 contenant `custom_name` ou `lore` ont une incompatibilité statique de type codec : les composants textuels étaient encodés en objets JSON directs au lieu de chaînes JSON. Les archives, sources et empreintes antérieures restent des preuves de fabrication intactes, pas des candidats installables. Ne pas installer ni relancer leur chaîne pour une livraison. Voir [le correctif v2, les limites et la nouvelle reproduction](notebook-flat-codec-v2.md). Aucune migration ou activation autorisée.

Un petit regroupement d’auteur conserve les références de construction génériques et le carnet cartographique distinct. **Ce n'est pas une nouvelle alpha, un monde, un téléchargement joueur ni un pack à installer maintenant.** Il sert à préparer un ajout cohérent éventuel, plutôt que multiplier les livraisons séparées. Aucun matériau de scénario, carte réelle, lieu, coordonnée, source privée ou vérité narrative n'est inclus.

## Composition exacte

Les entrées viennent de la révision publique `8092332284b3faab126ae69407aef72603890783`, sans modifier les sources ou ZIP individuels déjà conservés. [Manifeste des entrées publiques](optional-expedition-materials-sources.json).

| Projet facultatif | Structures | Cellules | Intérêt |
|---|---:|---:|---|
| [Atelier d'expédition](expedition-hall-pattern.md) | 1 | 327 | Retour au foyer, choix de quatre usages indépendants |
| [Raccord piéton de relief](footpath-rise-pattern.md) | 1 | 135 | Petite différence de niveau, si justifiée |
| [Petite traversée ouverte](short-open-crossing-pattern.md) | 1 | 185 | Forme de référence distincte avec espace relatif non écrit |
| [Réparation de passage bois/pierre](route-repair-patterns.md) | 2 | 90 | Choix de matériaux pour une surface plate, sans engagement |
| [Potager](home-garden-pattern.md) | 1 | 44 | Vie quotidienne libre |
| [Carnet cartographique](expedition-photography-candidates.md#carnet-cartographique-physique--premier-incrément-sans-mod) | 0 | 0 | Une recette Vanilla candidate facultative |
| **Total** | **6** | **781** | **1 recette séparée aux six namespaces distincts** |

La composition a été fabriquée une seule fois à partir des octets exacts des six entrées, avec les [compilateurs épinglés](../../tools/compose-author-material-pack.py) déjà existants, sans élargir ni leur palette ni leur périmètre. L'archive privée de 5 978 octets contient huit membres : métadonnées pack format 48, six NBT DataVersion 3955 et une recette. Lecture indépendante statique : CRC et membres exacts, 781 positions et états égaux aux plans, aucune entité, donnée de bloc, air imposé, commande, déclencheur, événement ou donnée de monde ; la recette de carnet éditable correspond exactement à sa source et à son contrat. Les entrées restent inchangées.

## Conditions d'une future diffusion

- Le composite est une **archive de préparation** ; les structures ne se posent pas elles-mêmes. La recette pourrait être active seulement après adoption et installation séparées, aucune installation ici. Ne pas traiter une recette comme disponible dans l'alpha, ni attribuer ses objets aux joueurs. Les joueurs gardent le choix du carnet ordinaire ou de leur construction libre.
- Une future installation exige l'autorité du propriétaire réel, la sauvegarde fermée exacte, la vérification d'absence de namespace ou recette incompatible et des ressources existantes. La composition n'autorise aucun remplacement, implantation, écriture de terrain, ajout d'objet, coût de construction ou migration ; elle ne doit pas être copiée au-dessus des anciens packs ni utilisée pour effacer une lignée d'auteur. Si un namespace est déjà occupé même par un asset identique, la porte est à vérifier indépendamment, pas une permission de réinstaller.
- Les six sources de structure et la recette sont **optionnelles et génériques**. Choisir seulement les éléments qui servent un besoin local établi ; la simple fabrication d'un pack commun n'en fait pas des prérequis, du contenu de chapitre, un menu ni une distribution à tous les joueurs. Garder la première session Vanilla+ et le monde Core 0.3.5 remis.
- Les coordonnées, emprises, appuis, circulation, contenu de stock, protection, eau, usages matériels et vraies données joueur restent des observations séparées. Un modèle de remblai ou de franchissement ne prouve ni disponibilité, ni coût, ni passage réel.

**Preuve :** production et intégrité des matériaux d'auteur uniquement, revue indépendante GO conservation. Aucune installation, compilation du jeu, test, émission de recette réelle, pose, sauvegarde, connexion ou qualification. #346 reste ouvert à ses critères hôte et jeu. La pause essais est maintenue.

## Reproduction v1 historique — ne pas exécuter pour un nouveau candidat

Le manifeste public fixe l'ordre, les tailles et les SHA-256 des six **sources publiques exactes** ; il ne contient pas les octets base64 nécessaires à `compose-author-material-pack.py`. Le petit outil `tools/prepare-optional-expedition-materials.py` comble exclusivement ce manque : il lit les six chemins fixes du checkout public propre et le manifeste épinglé, refuse les variantes, liens et octets dérivés, confirme les SHA des trois compilateurs existants, puis produit sur stdout leur entrée canonique exacte (JSON compact, clés triées, une fin de ligne, 84 801 octets, SHA-256 `55fca2c06d83a9650c67436db78e3a6ca1ff402c07195fcbec59e4d79dba2fe0`). Aucun compilateur n'est exécuté par ce préparateur et il ne crée ni fichier ni archive ; il ne lit aucune source privée ou monde, ne normalise pas des fins de ligne différentes et ne complète pas une source manquante. Les six sources demeurent inchangées. Cet outil n'est pas générique : pas d'argument de source, de chemin, de manifestes alternatifs ou de révision approximative.

Depuis la racine d'un checkout de confiance sur Linux/WSL (POSIX, aucun autre processus ne modifie les fichiers durant la fabrication, octets Git exacts sans conversion CRLF), ce bloc documente uniquement la fabrication v1 conservée (HOLD). Ne pas l’exécuter pour une nouvelle livraison : utiliser le [chemin v2](notebook-flat-codec-v2.md) ;

```sh
set -o pipefail
input=$(python3 -I tools/prepare-optional-expedition-materials.py) &&
  printf '%s\n' "$input" | python3 -I tools/compose-author-material-pack.py \
      --source-sha256 55fca2c06d83a9650c67436db78e3a6ca1ff402c07195fcbec59e4d79dba2fe0
```

Le premier programme ne sort que l'entrée publique confirmée ; il refuse en cas de fichier, taille, hash, répertoire ou chemin inattendu, lien symbolique ou lien dur, ou digest global inattendu. La substitution de commande garde ce JSON ASCII compact en mémoire (sa seule fin de ligne retirée par le shell est exactement rétablie par `printf`). Le `&&` interdit même le lancement du compositeur tant que la préparation et la vérification de son empreinte n'ont pas réussi ; ne pas remplacer ce prévol par un pipe direct. Le deuxième contrôle à nouveau le digest de l'entrée avant compilation, ses compilateurs exacts et les membres bornés de l'archive, et garde sa propre destination fraîche privée en `/tmp`, pas dans le dépôt, le monde, les datapacks ou la sauvegarde. Aucun pipeline de déploiement, placement, copie de recette, changement de profil ou activation. Le code suppose un environnement de fabrication exclusivement contrôlé, pas une protection complète contre un remplacement hostile concurrent du checkout/interpréteur ; ne jamais utiliser une branche/dépendance non revue ou un répertoire partagé hostile. Toute différence d'octets reste un refus, même si les sources sont sémantiquement équivalentes. La fabrication historique #828 reste la seule exécution v1 sur ce lot ; le préparateur documenté a reçu une relecture statique, sans test natif. Le [nouveau regroupement corrigé v2](notebook-flat-codec-v2.md) a été réellement fabriqué une fois (6 005 octets, huit membres relus, six NBT byte-identiques), sans installation ni remplacement du témoin historique. La taille historique de l'archive est 5 978 octets avec six structures et une recette ; le résultat d'une future fabrication doit être vérifié indépendamment avant toute adoption. Le lot reste optionnel, non installé, et aucune diffusion ou droit de modifier une sauvegarde n'est conféré.
