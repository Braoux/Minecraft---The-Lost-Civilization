# #123 / #56 — outil auteur de garde relative avant implantation

Candidat source de préparation d'une proposition d'emprise, séparé du jeu et de l'installation. Il transforme une source de structure relative déjà revue et des parcours **explicitement choisis sur le plan par l'auteur** en un fichier privé de gardes relatives. Il ne prétend pas découvrir un site, un passage réel, des droits, de l'air ou un appui natif ; l'absence de réponse d'un futur fournisseur devra refuser toute mutation.

## Entrée et périmètre volontairement restreint

`tools/build-relative-author-guards.py` accepte par entrée standard un JSON V1 borné à 512 Kio dont l'empreinte SHA-256 attendue vient d'un manifeste auteur indépendant. Champs exacts :

- `schema`: entier 1.
- `structure_b64`, `structure_sha256`: octets exacts de la source relative du compilateur historique, base64 canonique et SHA-256.
- `asset`: ordinal 1-based du modèle choisi ; tous les modèles de la source sont d'abord validés.
- `extra_clearance`: colonnes de dégagement relatives facultatives sous forme `[x,z]`, explicitement choisies.
- `paths`: un à huit parcours locaux prévus au niveau de base, points `[x,z]` ordonnés et contigus en distance Manhattan, sans doublon ni chemin identique ou inversé déjà fourni. Le retour inversé est une intention géométrique seulement.

Aucun exemple réel, clé d'actif, titre, lieu, coordonnée absolue ou indice n'est publié. Le composant réutilise la validation du [prévisualiseur auteur](author-structure-preview.md), lui-même épinglé par son empreinte exacte et par celle du compilateur historique. Seuls ces octets de code de confiance sont chargés ; l'entrée JSON n'est jamais exécutée. Aucun appel de compilation NBT, génération d'image, lecture de monde ou téléchargement.

Le format V1 est **relatif, plat et conservateur** : colonnes occupées commençant au niveau 0, chaque position élevée possédant une position de structure juste dessous. Un surplomb volontaire ou une liaison multi-niveaux nécessite une autre proposition d'auteur explicite, pas une dérogation. Les colonnes de passage sont bornées dans l'emprise relative plus huit blocs de marge ; 1 024 colonnes au plus, 256 points de routes au total. Chacune implique trois cellules de dégagement relatives (niveaux 0,1,2) et un appui de circulation dessous. Une forme de passage prévue n'est pas une démonstration de collision, visibilité, mobilité ou sécurité.

## Sortie privée, sans mutation

Le plan généré dans un nouveau dossier POSIX propriétaire /tmp 0700, fichier 0600 unique, contient :

1. Les états et positions des écritures relatives **proposées, non exécutées**, garde de vacuité et autorisation réelles.
2. Les gardes de fondations sous la base déclarée, sans écriture.
3. Les cellules de dégagement à lire, sans écrire d'air.
4. Les appuis de circulation à lire, sans déplacement, ainsi que les parcours aller/retour prévus.
5. Les prérequis extérieurs obligatoires : variante/adoption et contexte, propriétaire/site, registre et états réellement observés, identité de lignée/révision, sauvegarde fermée vérifiée et restauration sur copie distincte, emprise et sécurité réelle, approche et retour observables, revue indépendante.

Les quatre ensembles de positions sont contrôlés deux à deux disjoints ; la garde relative refuse un chevauchement, une route discontinue, un modèle non pris en charge ou des données absentes. Aucune terre, entité, donnée de joueur, sauvegarde, carte ou archive n'est lue. Aucun droit, route réelle, registre d'état, collision, protection ou sûreté ne peut être déduit d'un résultat de ce préparateur. Une future installation doit encore refuser toute inconnue, tout conflit avec l'existant ou toute impossibilité de retour, sans terraformation ni effacement. Aucun jour de jeu ni crédit de progression n'est émis.

Le fichier produit est confidentiel : il contient la **géométrie privée** et les états de blocs. Ne pas le publier dans GitHub, le remettre au joueur ni l'inclure dans un rapport public. La sortie console se limite à un reçu agrégé et un nom de dossier temporaire privé.

Exemple de commande auteur future seulement, dans un environnement isolé et autorisé :

```text
python3 -B tools/build-relative-author-guards.py --envelope-sha256 <empreinte-independante> < enveloppe-auteur-privee.json
```

**Preuve actuelle :** source et syntaxe AST analysée, aucune invocation de l'outil, génération de garde ou lecture d'un fichier d'auteur par cet outil. La préparation relative privée précédemment effectuée pour un [lieu environnemental candidat](campaign-environmental-place-author-v01.md) est distincte et ne qualifie pas cette nouvelle source. Les essais négatifs, l'intégration et la qualification réelle restent à mener après reprise des essais. Aucun test Minecraft, copie de monde, placement, activation, distribution ou changement alpha.
