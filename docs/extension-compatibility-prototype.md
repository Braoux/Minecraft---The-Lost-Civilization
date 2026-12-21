# Plan de compatibilité d'extensions synthétiques

`python3 tools/extension-compatibility.py < manifests.json` valide deux manifestes
génériques. Le JSON contient `schema: 1`, un `save` (ID unique autorisé
`save-fixture-v1`, version entière), `from` et `to`. Une version est un entier
positif borné ; les intervalles sont inclusifs `{min,max}`. Un manifeste possède
`id` (release-*), `core`, `save_range` et `extensions`. Chaque extension a
`id` (ext-*), `version`, `core_range`, `save_range`, `keys` (key-*)
et `requires` (extension → intervalle de versions). Une collection vide est `[]`,
une liste de dépendances vide est `{}`.

Une extension tardive est acceptable seulement si toutes les dépendances et bornes
sont compatibles, les versions ne diminuent pas et chaque clé existante conserve
son propriétaire. Le retrait d'une extension, le déplacement d'une clé ou une
dépendance cyclique sont refusés. Une clé nouvelle est permise si unique.
Les contrôles portent sur le format courant et ne transforment aucune donnée.

Le rapport n'est pas une migration Minecraft : aucun monde lu ou modifié, aucun
registre réel, aucun lancement. Avant toute future expérimentation séparément
autorisée : réaliser et vérifier une sauvegarde, travailler sur une copie jetable,
et conserver une procédure de retour à la sauvegarde. Aucun contenu de campagne
ne doit être publié ici.

Tests : `python3 -B tests/test_extension_compatibility.py`.
