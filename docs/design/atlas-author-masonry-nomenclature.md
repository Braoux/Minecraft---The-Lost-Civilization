# #123 — nomenclature de préparation d'un petit ouvrage (dessin uniquement)

Le devis de terrain exact prévu par [atlas-construction-plan.md](atlas-construction-plan.md), les alternatives de même emprise et le tableau de financement restent distincts. Avant de disposer d'un site observé, la conception peut néanmoins chiffrer les pièces finies d'un dessin relatif, notamment ce qui s'ajoute sous la surface lorsque le relief ou le franchissement change. Cet outil d'auteur ne finance, ne transfère, ne place ni ne consomme rien.

## Deux références exactes et non interchangeables

Les deux dessins publics [raccord en pente](footpath-rise-relative-plan.json) et [petite traversée](short-open-crossing-relative-plan.json) ont été relus et leurs nomenclatures calculées. Les dimensions sont uniquement relatives au dessin (x : largeur, y : hauteur, z : longueur), non des coordonnées de monde.

| Indicateur | Raccord de niveau | Traversée haute |
|---|---:|---:|
| Emprise de dessin (largeur × hauteur × longueur) | 5 × 3 × 11 | 5 × 5 × 13 |
| Montée de surface centrale | 2 blocs, 4 demi-transitions | 0 bloc (tablier constant à +4 du datum du dessin) |
| Cellules écrites dans le modèle | 135 | 185 |
| Cellules sans écriture (dans la boîte déclarée) | 30 | 140 |
| Cellules sous le bloc haut de chaque colonne | 80 | 120 |
| Blocs hauts des colonnes centrales | 33 | 39 |
| Blocs hauts des colonnes latérales | 22 | 26 |
| Briques de pierre | 46 | 84 |
| Pierre | 48 | 36 |
| Andésite polie | 21 | 39 |
| Dalles basses de briques de pierre | 8 | 26 |
| Dalles basses d'andésite polie | 12 | 0 |

Il s'agit de comptages de cellules occupées par une pièce finie, pas du volume mécanique ni des ressources brutes. Une dalle basse compte pour une pièce finie, mais représente une demi-hauteur dans le profil. Le partage « sous le bloc haut / haut central / haut latéral » est une partition géométrique exclusive ; une cellule sous le bloc haut n'est pas forcément un appui réel, et une cellule haute n'est pas nécessairement marchable.

Les sections longitudinales illustrent le lien longueur/section/relief/ouvrage, plutôt qu'un forfait par bloc parcouru :

- raccord : 5, 10, 10, 10, 10, 15, 15, 15, 15, 15, 15 cellules par section ; couches verticales 55, 50, 30. Le volume dessiné en dessous du passage augmente avec la hauteur de l'allée ;
- traversée : 22, 22, 22, 9, 7, 7, 7, 7, 7, 9, 22, 22, 22 ; couches verticales 30, 30, 34, 65, 26. Les sections d'extrémité concentrent les pièces basses ; au centre, le tablier ne remplit pas le vide théorique sous lui.

Le dessin du raccord remblaie son emprise théorique ; le dessin de traversée en laisse une partie non écrite. Une cellule non écrite n'est jamais réputée vide ou libre dans le monde. Il serait incohérent de choisir le remblai sur son seul nombre de pièces si l'écoulement, un espace libre, un passage ou une construction doivent être préservés. Ni la portée, ni la solidité, ni la circulation réelle des personnes ou des véhicules, ni les conditions hydrauliques ne sont validées par ces références.

## Disponibilité : un exemple déclaratif, pas un stock lu

Même hypothèse de pièces finies disponibles pour les deux calculs, considérés séparément : 64 pierres, 64 briques de pierre, 32 andésites polies, 16 dalles de briques de pierre, 8 dalles d'andésite polie. L'hypothèse ne décrit aucun inventaire, utilisateur ou conteneur. Le raccord manquerait de 4 dalles d'andésite ; la traversée de 20 briques, 7 andésites et 10 dalles de briques. Sans hypothèse déclarée, disponibilité inconnue. Ce ne sont ni deux achats, ni deux chantiers simultanés, ni une proposition de remplacer un ouvrage par l'autre.

Un auteur peut maintenant comparer les sections et modifier sa propre géométrie, puis recalculer la nomenclature. Si le besoin réel change, choisir un autre passage, une variante libre, une infrastructure utile au bac à sable indépendamment de la campagne, ou renoncer au chantier. Aucun crédit de retrait, recette de craft, prix, rendement, durée ou vitesse de construction n'est estimé. La durée réelle devra être étalonnée séparément avec des observations de tâches et de conditions pertinentes (préparation, matière réellement disponible, transport, construction, accès, reprise), jamais déduite des seules pièces.

## Reproduire le calcul

Exécuter hors jeu le script `tools/atlas-author-masonry-nomenclature.py`, colocataire du compilateur d'auteur exact `tools/build-author-structure-pack.py`, sans appeler ce dernier pour fabriquer une structure. Le script réutilise uniquement ses validateurs de forme/état épinglés et refuse toute autre palette que les cinq états inertes explicitement nécessaires ici (dalles basses sèches seulement). Une seule structure de taille au plus 32³ et au plus 4 096 cellules, positions uniques, source exacte SHA-256 indépendante obligatoire ; aucun monde lu ou ouvert, aucune sortie de fichier créée par l'outil. Les reports relatifs (section JSON par z, couche par y, hauteurs en demi-blocs, null pour colonne non écrite) ne contiennent ni nom de scène, ni clé de structure, ni position absolue.

Exemple depuis la racine du dépôt, sur un plan public exact ; la valeur SHA ci-dessous atteste ce fichier public de référence et non une observation de terrain.

```sh
STOCK='{"minecraft:stone":64,"minecraft:stone_bricks":64,"minecraft:polished_andesite":32,"minecraft:stone_brick_slab":16,"minecraft:polished_andesite_slab":8}'
python3 -B -I tools/atlas-author-masonry-nomenclature.py \
  --source-sha256 43b8df1566ccdcfb514d1c872d885ae29c2cfe593ad0b1b6ec083b80bdb6b26b \
  --stock-json "$STOCK" < docs/design/footpath-rise-relative-plan.json
python3 -B -I tools/atlas-author-masonry-nomenclature.py \
  --source-sha256 eee7802896424f67ebf8e8bb11a467ce47fd4706c40ac3bb234e3b201efe8dc0 \
  --stock-json "$STOCK" < docs/design/short-open-crossing-relative-plan.json
```

[Rapport raccord](../../examples/atlas-masonry-rise-nomenclature.json) · [Rapport traversée](../../examples/atlas-masonry-crossing-nomenclature.json).

**Preuve :** calcul d'auteur hors jeu sur deux dessins génériques précis, avec nomenclatures déterministes et relecture statique indépendante. Aucune mesure de durée, de terrain, de coût en ressources brutes ou de chantier exécuté ; aucun test ou monde Minecraft. Le critère de coût proportionné en situation réelle reste ouvert.
