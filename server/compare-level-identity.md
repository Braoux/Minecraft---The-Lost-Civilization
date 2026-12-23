# Cohérence indépendante de génération d'une copie fermée (#375)

Un reçu #372 n'est pas une preuve d'origine. Le comparateur lit **seulement** deux fichiers `level.dat` distincts de copies fermées, après que l'appelant a vérifié la fermeture et la restauration. Il ne consulte pas Docker, ne lit aucun autre fichier du monde, ne contrôle pas un verrou de session et n'écrit rien.

`python server/compare_level_identity.py <level.dat de référence> <level.dat de copie>`

- Lecture bornée à 4 Mio compressés et décompressés, GZIP à membre unique, NBT typé, profondeur et nombre d'éléments limités, doublons et encodages ambigus refusés. Sous-ensemble UTF-8 volontairement conservateur : un encodage non pris en charge = HOLD, pas de déduction.
- Fichiers réguliers à un lien, aucune traversal de lien/reparse ; chemin/objet et bytes relus. POSIX : traversée de descripteurs sans lien. Windows : code exact #372 épinglé, puis lecture native #359, sans fallback pathname pour le monde. Le même objet présenté deux fois est refusé.
- Compare DataVersion et le composé WorldGenSettings exact (seed et dimensions/générateur inclus). Largeur des tags et ordre des listes conservés, ordre des champs de composé non sémantique. Le spawn et angle constituent une observation séparée : leur modification légitime entraîne HOLD pour la migration actuelle, ne démontre pas une autre lignée. Temps de jeu et autres paramètres mutables non comparés.
- Seules égalités booléennes et statut sont émis, jamais données, graine, coordonnées, chemins réels ou empreinte sensible. Un MATCH est un témoin de cohérence, ne vérifie ni origine, ni reproductibilité de génération, ni fermeture (précondition), ni données joueur/constructions ni autorité de migration.
- Huit tests Linux sur données inventées (types, champs, GZIP, lien, remplacement, alias et appel natif simulé). Une comparaison privée supplémentaire entre extraction exacte de l'archive initiale et copie de développement froide indépendante retournait cinq observations égales, aucun joueur ni nouvelle mutation. Le pipeline local complet #376 reste distinct. La qualification Windows CI n'est pas une qualification du PC joueur.
