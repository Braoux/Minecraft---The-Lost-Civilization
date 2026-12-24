# Carnet d'expédition Vanilla, complément d'auteur #521 / #56

Le carnet physique accompagne l'interface d’observations privées existante, mais il n’en est pas une copie : c’est un livre Vanilla éditable que le joueur peut réellement écrire, transporter ou partager volontairement. Il sert à préparer un trajet, conserver ses propres observations et hypothèses et faire le bilan à la base. Il ne valide aucun fait narratif, n'enregistre aucun événement, n'informe pas automatiquement les absents et n'accorde aucune recette ou progression. Il est entièrement facultatif ; le livre et plume Vanilla ordinaire reste disponible.

## Lot de contenu et chaîne d'auteur

`tools/build-expedition-notebook-pack.py` transforme un manifest privé revu en **datapack recette-only** pour Minecraft Java 1.21.1 (`pack_format=48`). Une recette sans forme exige les trois matériaux habituels du livre et plume (livre + plume + poche d'encre) et 1 à 3 matériaux Vanilla supplémentaires de la liste étroite papier/ficelle/bâton. Elle rend uniquement un livre et plume, avec 1 à 8 pages courtes éditables. N'utilise jamais un livre et plume existant comme ingrédient : aucun carnet déjà rempli ne doit être écrasé par la recette. Deux recettes d'un même lot ne peuvent pas avoir le même multiensemble d'ingrédients. Le namespace distinct doit être réservé par le propriétaire avant installation ; le générateur ne peut pas garantir l'absence de conflit contre des packs externes non inventoriés.

Format d'entrée : JSON strict `{schema:1, namespace:"tlc_<nom>", recipes:[{key, label:null ou texte, lore:[texte], extra:[id Vanilla], pages:[texte]}]}`. Aucun chemin, commande, logique, tag, événement, advancement, donnée d'acteur, texte cliquable, livre écrit ou sortie d'item arbitraire. Le format résultat repose sur le codec ItemStack de la recette shapeless et le composant natif `minecraft:writable_book_content` (`pages` de `Filterable<String>`, champ `raw`), relus en source exact 1.21.1. La compilation de contenu hors jeu ne qualifie pas le chargement effectif, l'édition par un client ni le recipe book.

La source doit être **non révélatrice** : dès installation, un datapack peut être inspecté et son contenu de recette est communiqué aux clients ; les pages du ZIP sont en clair. Ne jamais intégrer de conditions cachées, noms de lieux sensibles, indices, solutions, auteur confidentiel, coordonnées, ou autre contenu réservé. Autorité distincte sur les octets exacts et le namespace requis.

```sh
python3 -B tools/build-expedition-notebook-pack.py --source-sha256 <empreinte_source_approuvée> < manifest-prive.json
```

Pas d'argument de destination : sortie seulement dans un répertoire temporaire privé neuf créé par l'outil sous `/tmp/tlc-notebook-candidate-*` (POSIX, 0700, fichier exclusif 0600, contrôle identité), fichier `candidate.zip`. La sortie indique compte, taille, statut inerte et basename opaque ; aucune page ou pin. Cette commande ne lit/écrit jamais une sauvegarde et ne peut pas activer un pack. Toute erreur laisse la nouvelle cible à isoler, sans réemploi. La promotion d'un lot sur une copie de sauvegarde arrêtée suit le protocole de mise à jour additive #354/#346, distinct du constructeur ; aucun jeu ni redémarrage demandé pendant la pause des essais.

## Résultat de fabrication privée — 24 décembre

Une recette et quatre pages éditables, dérivées des sources d'auteur privées existantes et sans fait canonique nouveau, ont été préparées. Candidat ZIP réel de 1 033 octets, deux entrées seules (meta + recette), CRC et contenu exact relus dans le coffre privé. Le contenu et ses empreintes ne sont pas publiés. Le code est syntaxiquement relu et revu indépendamment, et seul le produit de la fabrication privée est constaté : aucun pack installé, aucune vérification native ni recette utilisée par un joueur. Le carnet logiciel facultatif reste une brique distincte et désactivée par défaut. L'alpha actuelle n'a subi aucun changement. Prochain pas après levée de la pause : vérifier la recette et l'édition de pages sur copie séparée, puis intégrer le lot si le propriétaire de sauvegarde l'autorise en préservant le monde et les packs antérieurs.
