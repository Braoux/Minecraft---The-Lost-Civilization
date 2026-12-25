# #521 / #123 — trois repères facultatifs à fabriquer pour les expéditions

La [légende Vanilla envisagée](cartography-practice-vanilla.md) devient une petite famille concrète de recettes optionnelles. Les joueurs gardent le droit de fabriquer et nommer leurs propres bannières ou de partir sans aucun marqueur ; les recettes ordinaires ne sont pas remplacées. Les trois objets aident à convenir d'une légende avant de partir, puis à marquer des éléments effectivement choisis en jeu. Ils n'indiquent ni quête, indice, route vraie, point sûr, territoire réservé ni localisation d'autrui.

![Planche des trois bannières génériques (dessin auteur)](expedition-marker-preview.svg)

| Bannières de légende | Base et motif physique prévus | Nom et sens |
|---|---|---|
| Retour | Bleu, bande horizontale blanche | **Retour envisagé**, point proposé par les joueurs, non preuve de sûreté |
| Comparaison | Jaune, cercle noir | **À revoir**, observation incertaine, non conclusion |
| Alternative | Orange, diagonale noire | **Détour proposé**, idée d'itinéraire, pas accès ni trajet vérifiés |

Chaque recette sans forme occupe neuf cases de la table de fabrication : six laines de sa couleur, un bâton, un papier et un colorant contrastant. Un seul objet bannière Vanilla étiqueté est produit. Le papier et le colorant supplémentaires distinguent volontairement la recette des bannières habituelles ; aucun objet existant, livre rempli, carte ou bannière nommée n'est consommé. Aucune mécanique de récompense, recette accordée automatiquement, coût de progression ou interaction automatisée n'est créée. Les motifs physiques distincts améliorent la différenciation à distance sans ne dépendre que de la couleur ; sur **la carte**, il ne faut pas attendre la reproduction du motif de la bannière.

## Formats examinés

Minecraft Java 1.21.1 exact, données 48. Relecture indépendante des ressources Vanilla et codecs natifs : les trois IDs de motifs existent ; `banner_patterns` contient une liste de couches motif/couleur, le `custom_name` est une chaîne JSON conforme au `FLAT_CODEC`. Le code natif de bannière lit/applique ses composants de nom et motif. Le marqueur de carte se fonde sur la couleur **de base** et éventuellement le nom, pas le motif ; l'usage de la carte sur une bannière passe par les données de carte, avec limites de périmètre et de nombre. C'est une revue statique, non un rendu ou un usage en jeu qualifié. La [note officielle Java 18w10d](https://feedback.minecraft.net/hc/en-us/articles/360004167851-Minecraft-Java-Edition-Snapshot-18W10D) décrit historiquement le geste de carte et bannière nommée ; les [composants 1.21](https://feedback.minecraft.net/hc/en-us/articles/27547857163917-Minecraft-Java-Edition-1-21-Tricky-Trials) complètent le cadre.

Le [constructeur borné](../../tools/build-expedition-marker-pack.py) crée une archive de données format 48 depuis trois recettes génériques littérales, un namespace propre. Il n'accepte **aucun monde ou fichier source externe**, ne lit aucune carte, ne modifie aucun objet, n'installe rien et crée seulement une destination auteur temporaire neuve. Le produit a été réellement fabriqué : archive privée de 2 435 octets, quatre membres (métadonnées et trois recettes). Relecture indépendante exacte : quatre membres attendus, CRC relus, trois recettes distinctes, composants, noms et quantités exacts ; aucune exécution Minecraft. Le dessin SVG a été visualisé hors jeu et les libellés restent lisibles. GO conservation auteur uniquement.

## Usage et limites

- Une bannière doit être fabriquée et posée explicitement par un joueur qui est autorisé à le faire sur ce terrain. Il peut l'enlever, ignorer le repère ou ne pas l'annoter. Elle ne modifie aucune carte de son propre chef. Le geste Vanilla de carte + bannière peut ajouter/retirer un marqueur dans les données de la **même référence partagée**, et donc concerner plusieurs copies détenues par plusieurs joueurs. Il ne faut pas l'utiliser lorsque l'étendue du partage ou l'autorité est inconnue. Aucune garantie de confidentialité, permission ou révocation d'une lecture passée.
- Une bannière physique reste une annotation proposée qui peut devenir obsolète. Vérifier ce qui est réellement observable, ne jamais considérer la couleur ou le nom comme autorité de navigation ou de sécurité. Ni enrichissement automatique de lore, ni apparition de secret, ni changement de progression TLC.
- L'adoption future exige la vérification des collisions de recettes, chargement, fabrication, pose, nom/pattern, retrait, sauvegarde/lecture et comportement réel de la carte et du client exact. Ne pas installer par défaut ni sur une sauvegarde jouée sans décider, vérifier et préserver le monde. Compatibilité mod, partage de carte, rendu et expérience en jeu restent HOLD ; ressources et données de joueurs intouchées.
