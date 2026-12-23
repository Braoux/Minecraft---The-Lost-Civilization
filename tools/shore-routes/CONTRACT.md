# #397 — Contrôle local d’accès aux rives

Outil indépendant du compilateur atlas-observed-network. Il ne propose ni
liaison ni tracé global : il vérifie deux tracés déjà proposés dans un petit
rectangle relatif, sans source de monde ni coordonnées d’une campagne.

Entrée JSON bornée sur stdin : schema=1, grid (lignes z, colonnes x, 3 à 128
par axe ; cellule state/height), min_distance (entier strictement positif),
paths (exactement deux listes de [x,z], 512 points par liste au maximum). Les états sont dry-clear, wet,
blocked et unknown. Une cellule manquante rend la grille invalide ; une cellule bloquée ou
inconnue ne se traverse pas et n’est pas une rive candidate. Les inconnues
hors des tracés sont admises et comptabilisées. Aucun renseignement
hors grille n’est déduit. Une rive candidate est une cellule sèche libre
adjacente cardinalement à une cellule humide observée, avec dénivelé d’au
plus un bloc. Les déplacements terrestres sont cardinaux, secs, libres et
à dénivelé maximal d’un bloc.

Le plus court trajet à n’importe quelle rive candidate est calculé par
parcours inverse depuis toutes les rives. Le départ doit être sur un seul
bord (hors coins), distinct pour les deux routes ; les cibles doivent être
des rives distinctes, sans répétition ni cellule partagée. Les tracés disjoints peuvent être plus longs que ce minimum indépendant.
Un détour depuis un départ trop proche, ou le choix d’une rive plus lointaine,
ne change jamais la distance retenue pour le seuil. Une cellule inconnue
peut masquer un trajet plus court ; le graphe ne vaut que pour le réseau
des cellules sèches, libres et observées.

Exécuter `python3 tools/shore-routes/check_shore_routes.py < observations.json` (0 accepté,
2 refusé) et `python3 -B tools/shore-routes/test_check_shore_routes.py`. Le résultat contient
les agrégats locaux et, par tracé, la distance minimale sur le graphe
observé et la longueur réellement proposée. Ceci n’établit ni
absence d’autre rive, ni passage réel, collision, tenue du terrain,
navigation ou validation d’un monde. Données de test fictives seulement.
