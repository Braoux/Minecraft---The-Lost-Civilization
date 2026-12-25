# Aperçu privé d'une structure d'auteur — outil de conception

Candidat source de visualisation pour la direction artistique, indépendant du jeu. Avant de choisir un lieu ou de préparer une qualification, l'auteur peut obtenir un schéma de son volume relatif, comparer deux vues obliques et une vue de dessus, repérer un rythme visuel trop uniforme, des surfaces qui se confondent ou des cheminements difficiles à comprendre. Ce travail d'illustration n'est pas une validation des passages, du site ou de l'expérience Minecraft.

`tools/preview-author-structure.py` accepte exclusivement le JSON d'auteur relatif du [compilateur de structures](../../tools/build-author-structure-pack.py), via l'entrée standard avec son SHA-256 attendu indépendamment. Il utilise les validateurs du compilateur historique **épinglé par son empreinte exacte** ; ne compile aucun NBT, ne fabrique pas d'archive et n'exécute pas la source JSON. Si le compilateur change, l'outil refuse jusqu'à révision explicite. Tous les actifs du fichier sont bornés et validés, puis l'auteur choisit l'ordinal d'un seul modèle (1 à N, sans clé privée dans la sortie). Les valeurs et la géométrie restent privées.

Exemple futur de commande depuis un environnement auteur POSIX isolé et autorisé (pas une commande à transmettre à un joueur) :

```text
python3 -B tools/preview-author-structure.py --source-sha256 <empreinte-attendue> --asset 1 < source-privee.json
```

Le source JSON n'est jamais exécuté. Le seul module chargé est le code existant du compilateur après vérification de son empreinte complète, sans appel de `compile_pack` ni de `main`. Les contrôles de taille, clés et positions uniques, palette et propriétés exactes sont réutilisés ; l'outil n'ajoute pas une seconde autorité de placement.

Le fichier `preview.svg` est créé dans un **nouveau dossier privé /tmp**, mode propriétaire 0700, fichier 0600 créé exclusivement. Aucun remplacement, chemin de sortie arbitraire, fichier externe, font externe, script, texture, donnée de joueur ou monde. La sortie console contient seulement un reçu agrégé et le nom du dossier temporaire destiné à l'auteur. **L'image est sensible** : elle présente le volume et les matériaux d'un modèle privé, ne jamais la partager dans le dépôt public, un compte rendu ou une preuve de qualification. Les noms, clés, titres privés, indices et textes d'auteur ne sont pas inscrits dans le SVG. Ne pas publier de PNG dérivé d'un plan privé.

## Ce que représente le diagramme

- Deux vues obliques opposées de la géométrie relative déclarée, dessin simplifié de faces et ordre de dessin approximatif ; la transparence, les occultations, l'éclairage, l'orientation des textures et la perspective ne simulent pas le moteur.
- Vue de dessus : cellule la plus haute de chaque colonne représentée. Les éléments cachés sous une cellule ne sont pas visibles ici. Aucune mesure de dégagement, surface marchable ou circulation.
- Couleurs schématiques et déterministes, ombrage fixe ; hauteur relative des dalles simples hautes/basses représentée, mais aucun rendu des matériaux ou sémantique de collision.
- L'auteur peut comparer les formes et les intentions, noter une hypothèse artistique puis conserver ou proposer une révision, en préservant la source historique et la validation indépendante. Une image ne prouve ni contexte, visibilité réelle, sécurité, rôle narratif, propriété, ni installation.

**Preuve actuelle :** source et syntaxe AST seulement, aucune invocation de cet outil, aucun SVG réellement produit ici, aucun jeu ni structure compilée. Les schémas privés de travail antérieurs sont distincts et ne qualifient pas cette nouvelle source. Pas de test, construction du mod, copie de monde, publication, placement ou activation pendant la pause. La revue artistique doit rester explicitement séparée des futurs essais d'expérience réelle.
