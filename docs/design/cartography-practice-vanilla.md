# #521 / #123 — Un atlas de joueurs annoté, sans nouveau moteur

Un groupe peut commencer à tenir des cartes d'expédition même si les interfaces de carnet et de cartographie TLC ne sont pas activées. Cette proposition utilise uniquement des gestes ordinaires de Minecraft Java, librement effectués par les joueurs : carte, bannière, cadre et notes facultatives. Cela ne remplace ni les futures permissions de publication du carnet, ni les photos, ni un atlas d'auteur. Aucun objet, recette ou code n'est ajouté.

## Préparer une carte, puis l'annoter volontairement

La [note officielle Java 18w10d](https://feedback.minecraft.net/hc/en-us/articles/360004167851-Minecraft-Java-Edition-Snapshot-18W10D) décrit l'ajout d'un marqueur de carte en utilisant une carte sur une bannière et l'usage inverse pour le retirer ; une bannière nommée peut afficher son nom. Cette référence historique documente le geste Vanilla. Le comportement précis de notre Core 1.21.1 moddé n'a pas été nouvellement vérifié : l’essayer en jeu seulement lorsque les essais sont repris et que le propriétaire de la carte et du lieu le décide. Aucun nouveau test demandé ici.

1. Un joueur choisit sa carte et ses propres matériaux. Une carte vierge/une carte existante peuvent être préparées comme indiqué dans le [guide des instruments](../../runtime/expedition-core/EXPEDITION-MAP-PREPARATION.md). Ne jamais supposer que le nom de la carte indique un emplacement ou une donnée autorisée.
2. Sur un emplacement déjà visité qu'il est autorisé à modifier, le joueur peut déposer une bannière ordinaire, nommée si souhaité à l'aide de l'enclume. Ne pas modifier un vestige ou une construction d'autrui. Utiliser uniquement des mots non sensibles.
3. Sur Java, si la bannière est dans le périmètre de la carte choisie et la mécanique fonctionne, utiliser volontairement cette carte sur la bannière, puis vérifier **ce qui apparaît réellement**. Ne rien supposer si elle est hors carte, non lisible ou si l'action ne produit pas le résultat attendu. Le même geste peut retirer le marqueur ; la disparition d'un marqueur après retrait/destruction est une mécanique à vérifier dans ce profil, pas un rappel logiciel ni un effacement d'une copie lue.
4. Si l'exposition est réellement souhaitée, présenter la carte choisie dans un cadre dans son [coin de retour](home-return-display-patterns.md) ou en main au groupe. Une annotation n'est jamais un fait de campagne. Chacun peut garder son matériel pour lui, comparer oralement, revenir sur place ou ne rien faire.

## Une petite légende commune, sans marqueur omniscient

Le groupe peut décider que les couleurs sont facultatives et les mots suffisent (couleur seule non indispensable). Ces trois exemples sont des suggestions pour des emplacements ordinaires, à nommer et modifier manuellement par les joueurs.

| Exemple de mot | Signification proposée, strictement choisie par le joueur |
| --- | --- |
| Retour | Point déjà reconnu par les joueurs, pas une garantie automatique de sûreté ou un TP. |
| À revoir | Observation incertaine ; une hypothèse à vérifier, pas une destination obligatoire ou une preuve. |
| Détour | Une alternative envisagée à confronter à un trajet réel, pas une infrastructure générée ou une route validée. |

Le monde et la carte ne disent pas spontanément où se trouvent les énigmes, structures cachées ou ressources. Éviter les coordonnées, indices, explications de scénario, vérités et noms secrets dans tout marqueur visible. Préserver les voies naturelles et la liberté de ne pas suivre les annotations.

## Partage et retrait : une copie de carte n'est pas nécessairement privée

Mojang documente dans [Java 1.20.5](https://www.minecraft.net/en-us/article/minecraft-java-edition-1-20-5) que map_id référence un état partagé conservant contenu et marqueurs de carte. Il ne faut donc pas supposer qu'une copie, un nouveau nom d'objet ou un cadre crée une annotation indépendante. Plusieurs objets peuvent référencer **les mêmes données** ; une modification de celles-ci peut être visible à d'autres détenteurs. Le détail de la synchronisation, de la copie et des cartes verrouillées dans notre profil reste à qualifier. Une bannière nommée physiquement visible n'est pas protégée par TLC.

- Pour une carte véritablement commune, choisir avec les détenteurs connus ce qu'il est acceptable de montrer et modifier ; aucune permission TLC n'est attribuée par possession, copie, bannière ou affichage. Si l'étendue du partage est inconnue, éviter de marquer des informations personnelles, ou préférer un papier/livre personnel hors des lieux accessibles aux tiers. Aucune confidentialité absolue de l'inventaire Vanilla n'est promise.
- Une carte que l'on souhaite personnelle doit être créée séparément si l'on souhaite des données indépendantes, et non simplement clonée ou renommée ; même créée séparément, sa référence distincte doit être confirmée, sans garantie de confidentialité. Le [comparateur de cartes tenues](../../runtime/expedition-core/EXPEDITION-HELD-MAPS.md) pourra, si activé et autorisé, comparer uniquement leurs références opaques ; il ne certifie ni secret, ni droits, ni contenu ou synchronisation. Ne pas le traiter comme un contrôle d'accès.
- Retirer une exposition ou un marqueur ne révoque pas ce qu'un autre joueur a vu, entendu ou copié. Aucun texte, état cartographique, coordonnée réelle, position joueur ou historique n'est lu, collecté, transmis ou modifié par TLC dans cette proposition.

**Portée :** méthode de jeu Vanilla à réutiliser, sources documentaires historiques, aucun ajout logiciel, lecture native, nouvel essai, carte réelle, pose de bannière, partage automatique, photo, validation de confidentialité ou preuve d'usage multijoueur. La carte et l'alpha livrée restent inchangées. #521 reste ouvert.

## Transcription volontaire vers un livre tenu — HOLD

Une transcription directe vers un livre éditable tenu reste bloquée par deux conditions de conception réelles. Le propriétaire confirme sa révision par `settled/reopen`, mais `PosixNotebookAuthority` relâche le verrou entre ses appels avant une éventuelle mutation d'objet. `ItemStack.set` protège le patch de composants par copie au besoin, pas contre deux références du même ItemStack. Exiger une vraie lease de révision exclusive traversant la mutation native sur la lane du propriétaire, sans callback invalidant l'acteur, la révision ou la main, et preuve de garde unique du livre Vanilla à `WritableBookContent.EMPTY` exact, plus qualification de synchronisation/persistance. Aucun écrasement, copie de données narrative, nouveau registre, rollback implicite ou faux témoignage. En attendant, `carnet perso` pourrait permettre de relire ses propres catégories et de les écrire soi-même dans son livre Vanilla lorsque l'interface sera qualifiée ; partager ce livre reste un choix, non rétractable après lecture. La recette facultative v2 corrigée est une autre possibilité non installée. Aucune écriture de livre réalisée par TLC, aucun test natif.

## Incrément de produit ultérieur — légende de bannières à fabriquer

La légende suggérée ci-dessus a maintenant trois [recettes de bannières facultatives](expedition-marker-recipes.md) dans une archive d’auteur réellement fabriquée, utilisant les matériaux ordinaires et deux ajouts distinctifs. Les mots et les motifs physiques distinguent les intentions de retour, de seconde observation et d'alternative ; aucune référence à une carte ou à un lieu n'est ajoutée par la recette. Les règles de partage de la même MapId, d'abstention et d'autorité restent inchangées. Aucun pack installé, fabrication ou annotation joueur, affichage de carte, photo ni preuve de compatibilité en jeu.

## Photographie : préparation de l'image, pas de tableau placé

Le [convertisseur auteur privé](private-photo-variant-author.md) produit une texture et une variante de tableau à partir d'une seule image sélectionnée. Une illustration synthétique originale (non un vrai cliché) a été réellement convertie hors jeu, relue et visualisée ; aucun item, tag aléatoire ou recette de tableau. Le choix du tableau natif et la conservation de sa variante au retrait ne sont pas prouvés et restent HOLD. Les pixels restent visibles aux clients disposant du pack : le partage d'une photo exige un choix et une vérification d'audience, pas seulement la suppression des métadonnées. Aucun cliché joueur, capture automatique, affichage réel, monde ou test.


## Guide de préparation de l'annotation, candidat source

Le même guide signé d'instruments propose maintenant `/tlc-cartes annoter` quand une carte remplie et une bannière bleue, jaune ou orange exactes sont tenues dans les deux mains distinctes. [Contrat et limites](../../runtime/expedition-core/EXPEDITION-MAP-PREPARATION.md#préparer-volontairement-lannotation-dune-carte-avec-un-repère-521). La couleur suggère uniquement un mot facultatif de légende, pas le motif, le nom de l'objet ou l'icône réellement affichée. Les vérifications de droit et de partage et l'action Vanilla restent manuelles; aucune carte, bannière ou lieu ne change par ce guide. Cette nouvelle source n'est ni compilée dans la CI ordinaire du noyau pur, ni activée, ni qualifiée en jeu. La procédure manuelle ci-dessus reste libre, y compris d'autres couleurs ou aucune annotation.

**Incrément source ultérieur (30/12) :** [copie volontaire d'une sélection personnelle vers un livre vierge](../../runtime/expedition-core/EXPEDITION-NOTEBOOK-INTEGRATION.md#copier-volontairement-une-sélection-personnelle-dans-un-livre-éditable-521). Le candidat conserve la révision canonique sous le verrou POSIX existant pendant la tentative native et remplace seulement le slot exact par une pile nouvellement préparée (pas de mutation de la pile originelle à alias éventuels). Il reste verrouillé : l'owner réel, les callbacks, la possession/ABI réellement chargée, la cohérence du slot, la réception/sauvegarde et les cas d'incertitude n'ont pas été qualifiés. Aucun partage automatique ni révocation rétroactive du livre. Le HOLD d'usage et le geste manuel Vanilla restent inchangés.
