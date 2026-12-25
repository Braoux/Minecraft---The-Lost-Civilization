# #505 / #521 — Deux coins de retour au foyer, exposition volontaire

**Candidat d'aménagement Vanilla 0.1.0, facultatif.** La boucle libre « retour à la base » inclut aussi le plaisir de garder un souvenir visible d'une sortie : un objet banal, une carte effectivement choisie ou un dessin personnel. Ces dessins ne créent ni table d'observation, carnet, album, archive de connaissances, nouvel objet, galerie de photos, progression, quête, indice, interaction serveur ou règle de propriété. Les systèmes #514, #521, #519, le potager et les sauvegardes demeurent inchangés. Ils ne sont jamais nécessaires pour jouer.

## Deux formes à construire librement

L'origine est une cellule du **volume libre choisi par le propriétaire** ; coordonnées relatives `(x,y,z)`, y vertical, face visible vers +z. Le sol porteur existant se trouve sous y=0 et n'est ni inclus ni modifié par le dessin. L'emprise inclut les cases destinées à l'exposition ou au passage laissées libres. Les blocs non écrits ne sont pas un ordre de creuser. Ajouter des meubles est une décision de joueur séparée ; les candidats n'en incluent aucun.

| Forme | Emprise x×y×z | Blocs effectivement dessinés | Options entièrement manuelles |
|---|---|---|---|
| Mur ouvert de retour | 5×3×2 | 6 bûches de sapin verticales, 9 planches de sapin ; **15 blocs** | 0 à 3 cadres Vanilla apportés par le joueur |
| Coin latéral de retour | 4×3×3 | 6 bûches de sapin verticales, 12 planches de sapin ; **18 blocs** | 0 à 2 cadres et éventuellement un contenant Vanilla apporté par le joueur |

Mur ouvert (vue de la face, y=2 en haut ; `L` bûche, `P` planche) :

```
LPPPL
LPPPL
LPPPL
```

Coin latéral (vue de dessus, identique sur les trois niveaux ; `.` espace entièrement non écrit) :

```
L P P L    z=0 : mur de fond
P . . .    z=1
P . . .    z=2 : entrée laissée libre côté +z
```

Le mur ouvert laisse toute la face avant libre ; le coin laisse trois cellules d'entrée à x=1–3, z=2. Le retour latéral délimite simplement un coin de la pièce et peut gêner une vue de biais selon l'aménagement. Il n'est ni une porte, ni un verrou, ni une protection contre les visiteurs, contre l'inspection des cartes ou contre le rendu côté client.

Dans le mur ouvert, supports envisagés aux cellules de mur `(1,1,0)`, `(2,1,0)`, `(3,1,0)`, face +z ; les cases à l'avant sont libres. Dans le coin, deux supports `(1,1,0)` et `(2,1,0)` et une place libre éventuelle `(3,0,1)` pour un coffre ou tonneau *appartenant au joueur* s'il peut effectivement y accéder et garder les accès dégagés. Ne pas placer le contenant si l'ouverture ou le passage gêne. Les cadres/item frames sont des entités Vanilla qui **ne sont pas présents** dans le template (aucune entité, block entity ou contenu donné). Aucune durée, position de clic réelle, capacité ou attache n'est qualifiée ; le joueur choisit et pose lui-même les cadres ou contenant Vanilla, ou renonce.

## Petite boucle d'usage, pas de nouveau système

1. De retour après une promenade, choisir de poursuivre sa vie libre, ou construire un coin avec les matériaux disponibles. Ce n'est pas une tâche à terminer.
2. Choisir un souvenir personnel **non sensible** : par exemple un matériau banal associé à sa sortie, ou sa propre carte dont on accepte le contenu visible par les autres. Aucun objet n'est créé ou pré-rempli. Posséder une carte ne prouve ni son contenu ni une autorisation de la montrer ; si le doute subsiste, la garder pour soi.
3. Choisir un emplacement d'une construction qu'on est autorisé à modifier, poser manuellement un cadre et y placer l'objet uniquement si l'on souhaite réellement l'exposer. On peut le retirer ou changer de place selon les possibilités Vanilla et les autorisations du monde. Rien n'est partagé automatiquement ; aucune observation n'est lue, extraite ou copiée, aucun historique de visiteurs ni de position conservé. Ne jamais déposer d'indice inaccessible, de carte à coordonnées secrètes, de document non autorisé ou de livre à dévoilement dans une vitrine.
4. Si l'objet est privé, le **garder hors de tout affichage ou stockage accessible aux tiers**. Le coin latéral n'est pas une permission : un coffre/tonneau Vanilla n'est pas un coffre sécurisé. N'utiliser des fonctions privées existantes (#521) qu'à la demande et une fois leurs autorisations qualifiées ; à défaut ne pas exposer. Le contenu personnel qui resterait en inventaire n'est pas rendu visible ou lu par ce dessin ; aucune garantie contre les administrateurs, la perte d'inventaire ou les tiers n'est revendiquée.

Exposer un objet dans un monde accessible à d'autres est un acte volontaire de visibilité physique ; ce n'est pas une publication dans le journal partagé et n'accorde aucun droit permanent sur un indice. Le dessin ne confère ni propriété ni droit d'accès ; la possibilité réelle pour un tiers de voir, prendre ou déplacer un objet reste à qualifier avec les règles du serveur. Aucune attribution automatique, audit de propriété ou contrôle d'accès ajouté. Si une permission native séparée n'est pas établie, utiliser seulement des souvenirs dont la visibilité publique et l'éventuel accès sont acceptables ; sinon s'abstenir. Aucune obligation d'avoir un coin commun ou d'y participer, absence et jeu solo préservés.

## Source et preuve disponible

Le compilateur matériel exact `tools/build-author-structure-pack.py` de main `749ad4f`, SHA 00f5e009838110ea39b99973e4a68790a39881f602edf4c87ddf0f69012f541e, n'accepte ici que les planches et bûches inertes. Deux structures distinctes, 15 et 18 cellules, aucune entité, bloc fonctionnel, eau, redstone, coffre, cadre, recette, commande. L'archive **privée et non installée** est uniquement une fabrication hors monde ; relecture indépendante du NBT gzip exact, tailles, palettes et positions égales au dessin. Ne jamais la déposer dans un profil ou l'utiliser pour écraser une base. Ne jamais transformer les cases libres en instructions d'effacement. La pose éventuelle par un propriétaire futur doit vérifier emprise, appuis, accès et absence de conflit dans un monde dédié et autorisé. Le choix, la facilité de construction/manipulation, la visibilité/coût client, la confidentialité réelle et le plaisir restent à évaluer une fois les essais autorisés. Aucune preuve photo, carte partagée, consentement multijoueur, persistance, jeu, installation ou mutation. #505 et #521 restent ouverts.

Pour ceux qui choisissent une carte commune, la [méthode d'annotation Vanilla](cartography-practice-vanilla.md) propose des repères ordinaires et manuels, sans moteur supplémentaire. Une copie de carte peut référencer les mêmes données : ni cadre, renommage ou clone ne constitue une protection privée. Ne rien exposer de sensible ou sans accord des détenteurs ; aucun nouveau marqueur n'est installé par le modèle.
