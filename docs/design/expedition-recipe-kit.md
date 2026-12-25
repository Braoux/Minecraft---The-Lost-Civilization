# #521 / #120 / #123 — trousse de recettes d'expédition facultative, lot auteur v1

Une option concrète de préparation libre : réunir sous une seule archive d'auteur les [repères physiques](expedition-marker-recipes.md), le [carnet de cartographie](cartography-practice-vanilla.md) et le [carnet d'intervention](crew-maintenance-notebook-recipe.md), sans installer d'outil supplémentaire ni réclamer une disponibilité de l'équipe. Ces cinq recettes ajoutent des modèles facultatifs d'objets Vanilla aux matériaux ordinaires. Leurs alternatives Vanilla restent disponibles. Aucun objet n'est créé ou offert par la fabrication d'auteur elle-même.

| Recette candidate | Objet prévu |
| --- | --- |
| Carnet de cartographie | Livre et plume éditable, annotations choisies |
| Carnet d'intervention | Livre et plume éditable, diagnostic déclaré et repli |
| Retour envisagé | Bannière bleue, bande horizontale blanche |
| À revoir | Bannière jaune, cercle noir |
| Détour proposé | Bannière orange, diagonale noire |

Le [constructeur de la trousse](../../tools/build-expedition-recipe-kit.py) lit uniquement quatre sources publiques explicitement épinglées à SHA-256 : deux sources de recettes de carnet, leur compilateur v2 et le constructeur distinct des trois bannières. Aucun ZIP tiers, entrée utilisateur, chemin de sauvegarde ou contenu narratif. Il assemble uniquement les cinq ressources attendues, en conservant exactement leurs octets propres (format 48, modèle de livre texte plat) et en refusant les ensembles d'ingrédients identiques dans **ce lot exact**. Un nouveau fichier de métadonnées décrit le lot. La sortie est créée dans un nouveau dossier temporaire privé ; aucune extraction ou installation. Toutes les versions et sources antérieures sont conservées.

Les candidats antérieurs et la trousse ont des mêmes IDs de recette : **ne jamais empiler** ces packs ensemble. La trousse est une alternative d'auteur compacte, pas une mise à jour appliquée ni une migration. Avant une éventuelle intégration, vérifier les collisions avec tous les autres packs/mods et les recettes de l'hôte réel, puis le chargement, l'usage, l'édition, la pose, l'annotation choisie et la relecture. L'auteur ne préjuge pas les permissions des joueurs, ni la propriété matérielle, ni la valeur de leurs observations. Une carte copiée peut partager une même référence ; retirer un repère ne révoque pas ce qu'un autre a déjà vu.

Le lot demeure non installé, sans recette réellement utilisée, générateur de quête, divulgation, position, profil de joueur, mesure d'expérience ou altération de l'alpha. La vie libre reste possible en ignorant les cinq recettes. La qualification native et le premier démarrage durable sont suspendus.

**Fabrication auteur effectivement réalisée :** une archive de 5 652 octets et six membres uniques, lue intégralement avec CRC corrects. Les cinq ressources de recette sont byte-identiques aux ressources conservées des trois archives d'auteur historiques (cartographie v2, intervention v2, repères). Les cinq multisets d'ingrédients internes sont distincts. La copie durable d'auteur est conservée hors dépôt ; aucun chargement de registre, fabrication de joueur ou découverte effective n'a été exécuté. Il reste impératif de vérifier le pack réellement assemblé avec les autres mods et le propriétaire du monde avant toute adoption.
