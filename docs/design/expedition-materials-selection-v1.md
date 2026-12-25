# #346 / #123 / #521 — sélection publique générique pour future mise à jour additive

**Inventaire d'auteur fermé, pas une instruction d'installation.** La [trousse facultative de recettes](expedition-recipe-kit.md) et la [bibliothèque de structures](expedition-structure-library.md) ont été réellement fabriquées séparément. La première donne cinq candidats de recettes pour les joueurs ; la seconde contient neuf références **d'auteur** à sélectionner selon le terrain et le besoin, pas à distribuer ou poser en bloc. L'utilisateur garde toutes les constructions et la vie libre. Aucun de ces candidats n'a été ajouté à l'alpha privée Core 0.3.5.

Le [manifeste de sélection](expedition-materials-selection-v1.json) décrit 14 ressources génériques (cinq recettes, neuf NBT), les deux constructeurs publics exacts et les empreintes **des ressources génériques**, pas d'archive ou de chemin confidentiel. Le contrôle a lu uniquement les deux sorties d'auteur exactes, et quatre ensembles génériques historiques connus ; hors métadonnées pack, l'intersection entre les deux nouveaux ensembles est vide. Les douze ressources chevauchant les quatre ensembles historiques comparés sont **toutes byte-identiques**. Les deux haltes supplémentaires correspondent aux plans publics exacts ; aucune équivalence à un ancien ZIP qui n'a pas été comparé n'est présumée.

| Matériel ancien connu | Chevauchement avec nouvelles ressources | Traitement |
| --- | ---: | --- |
| Composite générique v2 | 7/7 identiques | Alternative : ne pas empiler |
| Aire latérale | 1/1 identique | Ne pas empiler |
| Carnet d'intervention séparé | 1/1 identique | Ne pas empiler |
| Trois repères séparés | 3/3 identiques | Ne pas empiler |

Ce résultat ne prouve ni collision avec d'autres recettes de mods, ni ordre de chargement, ni compatibilité avec répertoire de sauvegarde, stockage de joueurs, progression, recettes déjà apprises ou registre effectivement installé. Il ne justifie **aucune suppression**. Si un ancien pack est présent lorsque la vraie mise à jour est autorisée, vérifier d'abord sa version et ses octets, les références/recettes réellement utilisées et la sauvegarde fermée ; choisir un seul ensemble autorisé, ne pas effacer de ressources inconnues. À défaut préserver l'état précédent et replanifier. Le choix de poser une structure doit être indépendamment autorisé, avec emprise, conflit, support, accès/retour et protection des biens existants vérifiés.

**Ordre de reprise proposé :** 1) identifier la lignée et le contenu installé réel, 2) confronter le manifeste au pack et aux autres mods exacts, 3) vérifier la trousse seule sur une copie isolée après reprise des essais, 4) choisir les éventuels plans d'auteur séparément et vérifier leurs préconditions, 5) sauvegarde et retour contrôlés avant publication volontaire sur le monde. Les contenus narratifs et matériels privés restent hors sélection et hors dépôt public. L'ouverture locale, la connexion, la sécurité réseau et l'expérience joueur ne sont pas un effet de l'assemblage.

Aucun nouvel essai, installation, world I/O, déploiement, recette jouée, placement ou modification d'alpha. Le manifeste est un état réel de comparaison de ressources d'auteur, pas une release candidate qualifiée.
