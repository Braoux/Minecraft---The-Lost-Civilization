# Prototype hors ligne : graphe narratif synthétique

Uniquement des références génériques du type `fact-a`, `site-b`, `event-c`.
Ne pas verser ici de vrais identifiants, conditions, lieux ou solutions.
Ce prototype ne lit ni ne modifie les sauvegardes et n'exécute pas le jeu.

Le validateur lit un JSON de 16 Kio maximum sur stdin. Le schéma v1 n'accepte
que `schema` et `nodes`. Pour chaque nœud : `id`, `kind`
(required, clue, optional ou cross_arc), `at` (rang chronologique entier),
`routes` (alternatives de conjonctions positives d'identifiants, `[[]]`
pour un point de départ), et `dual_route` (booléen, réservé à required).
Aucun prédicat personnalisable, opérateur négatif, script ou champ libre.

Un prérequis ne peut être postérieur à sa cible et l'ensemble des dépendances
doit être acyclique. Le calcul du plus petit point fixe part de l'ensemble vide,
avec une nouvelle photographie avant chaque itération. Les nœuds requis
doivent rester accessibles sans les nœuds optionnels et inter-arcs. Pour chaque
nœud déclaré à double voie, retirer tour à tour chaque indice doit encore
permettre de l'atteindre ; sans aucun indice, il ne doit pas être accessible.
Le calcul simultané de l’accessibilité des faits est une analyse statique :
ce n’est ni un moteur d’événements à l’exécution ni une validation de campagne.
Chaque simulation retire un seul indice ; aucune garantie ne couvre des pertes
simultanées, le timing réel ni le comportement du monde Minecraft.

`python3 tools/narrative-graph.py < graphe-synthétique.json`
valide ce format, code 0 ou 2. Les données de démonstration sont dans les tests :
`python3 -B tests/test_narrative_graph.py`.
