# #120 / #407 — carnet d’intervention, voie de fabrication facultative

Le [carnet d'intervention d'équipage](../../runtime/expedition-core/CREW-AIRSHIP-MAINTENANCE-LOG.md) a déjà une fabrique native candidate de livre et plume. La nouvelle source d'auteur offre une voie Vanilla distincte, sans donner de matériel automatiquement, sans commande administrateur, sans assigner de poste et sans dépendre de l'adaptateur natif. Elle contient **les sept mêmes pages littérales exactes et le même nom générique**, extraits de la version de fabrique #853. Le texte peut être édité en jeu lorsque la recette et l'objet sont réellement qualifiés.

| Recette shapeless facultative | Quantité |
| --- | ---: |
| Livre | 1 |
| Plume | 1 |
| Poche d'encre | 1 |
| Papier | 1 |
| Ficelle | 1 |
| Bâton | 1 |

La recette ordinaire du livre et plume n'est ni remplacée ni désactivée. Les trois fournitures supplémentaires distinguent ce modèle particulier de la recette Vanilla. La recette ne demande aucun livre déjà édité, carte ou stock de quai ; elle ne sélectionne aucun inventaire ni objet d'un autre joueur. Elle ne prouve pas la propriété des six fournitures : chacun emploie ses ressources ou celles autorisées. Un seul objet éditable Vanilla est produit par la recette candidate, pas une preuve d'intervention : constat, hypothèse, quantités et résultat restent des écrits volontaires des joueurs. Une équipe peut aussi écrire dans un livre ordinaire ou se passer entièrement du carnet.

## Fabrication hors jeu, non installée

Source [JSON publique générique](crew-maintenance-notebook-recipe-source.json), namespace `tlc_crew_maintenance`, clé `intervention`, ingrédients simples et sept pages strictement littérales. Compilateur existant [v2](../../tools/build-expedition-notebook-pack-v2.py) et [format de texte flat exact](notebook-flat-codec-v2.md) ; aucun changement de ces outils. La source et la fabrique Java sont deux formes candidates du même texte, pas des octets de représentation d'ItemStack natif identiques. Aucun code hôte, profil, recette existante ou sauvegarde n'est modifié.

Inventaire borné de non-collision : quatre sources exactes (six occurrences de recettes de carnet) et 32 archives candidates (sept occurrences), extras papier seul ou ficelle seule ; aucune combinaison papier + ficelle + bâton dans ce périmètre. Autres packs, mods, sources non retrouvées et recettes réellement installées non inventoriés. Ce résultat ne garantit rien hors du périmètre inspecté.

Avant toute adoption : vérifier les conflits d'ingrédients avec **tous** les packs et recettes natives exacts (clés et multiset), le format 48, le type et rendu réels du livre, la fabrication volontaire, l'édition, la sauvegarde et la relecture. Ne pas empiler ce pack sur un lot qui fournirait déjà la même recette. La consommation, l'affichage, la disponibilité, la place dans le livre et la non-collision en jeu ne sont pas prouvés par le fichier. Si une collision apparaît, garder le livre Vanilla et replanifier sans supprimer/écraser de recette d'un joueur.

Aucun nouvel essai Minecraft, aucune recette exécutée, distribution, activation, remplacement d'archive d'alpha, lecture de données ou mutation de monde.

**Résultat d’auteur effectivement fabriqué :** une archive v2 de 1 969 octets, deux membres (métadonnées et une recette de 1 600 octets), six ingrédients, un livre résultat. Relecture statique des CRC, format et encodage : nom et sept pages littérales exacts après décodage, aucun autre composant ni fichier. Copie durable d'auteur conservée hors dépôt, aucune activation. La fabrication n'est pas une exécution de recette ni une validation d'interface.
