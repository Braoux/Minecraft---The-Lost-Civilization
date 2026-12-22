# Prévisualisation tuilée d'un export observé (#204)

Le mode #200 refusait l'étendue latérale d'une exportation réelle antérieure de #170, bien que l'aire fût bornée. Le mode tuilé ne refait ni l'observation ni le calcul par tuile : il vérifie les couches et calcule les refus sur le document complet, puis découpe leur géométrie.

- Source privée de 504 colonnes et six traces candidates/à examiner ; aucun nouvel accès ou changement du monde. Source inchangée à l'octet.
- 4 tuiles, 3 024 positions de cellules exactes dans les six panneaux ; pas de remplissage de trous.
- Oracle indépendant de la génération SVG : compare toutes les positions de primitives attendues à celles du document XML produit. 504 arêtes géométriques uniques par classe, 498 segments entiers et 6 coutures (12 demi-segments et 12 marqueurs). Pas d'inférence de direction ou de nombre d'occurrences réelles.
- Deux exécutions CLI de sortie identique, mode 0600 ; mode normal refuse l'étendue sans fichier. 3 suites synthétiques du mode tuilé et 4 suites historiques passent localement ; revue indépendante.

Aucune carte, graine, coordonnée, vue ou sortie réelle n'est dans le dépôt. La reproduction de géométrie relative n'est pas une preuve d'accessibilité, de travaux, de conduite, de temps ni de qualité vécue. Les suites restent des contrôles hors jeu.
