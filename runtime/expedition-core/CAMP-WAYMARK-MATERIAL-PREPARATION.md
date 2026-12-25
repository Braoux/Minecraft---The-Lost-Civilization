# #519 / #521 / #771 — Préparation personnelle de matériaux pour un repère contemporain

Cette carte de préparation complète le guide de bivouac #519 sans dupliquer sa classification générale des abris. Elle permet de consulter **une** référence décorative contemporaine, facultative et non canonique, afin de préparer éventuellement ses propres objets devant un choix de construction manuelle. Le même propriétaire `SignedCampGuide`, déjà sélectionnable explicitement via CAMP, reçoit seulement les actions signées `/tlc-camp repere a` et `/tlc-camp repere b`. Ni nouvelle route, ni nouvel owner, ni activation, ni lecture automatique d'inventaire au retour. Aucune géométrie/site/locution d'auteur n'est publiée par cet incrément ; aucun repère n'est installé ou placé.

## Références modernes de matériaux

| ID Vanilla exact | A, unités de référence | B, unités de référence |
| --- | ---: | ---: |
| `minecraft:polished_andesite` | 4 | 6 |
| `minecraft:stripped_spruce_log` | 4 | 3 |
| `minecraft:smooth_stone_slab` | 2 | 3 |
| `minecraft:spruce_planks` | 2 | — |
| Total | 12 | 12 |

La relecture source indépendante confirme que les dalles référencées sont toutes simples, sans dalle double. Ces quantités sont des **unités indicatives du type de matériau** pour une référence contemporaine et non un coût de recette, une estimation de chantier ni un contrôle des états de pose. Les variantes d'item, composants, conditions de récolte/fabrication, terrain et disponibilité d'un emplacement ne sont pas qualifiés. Aucun matériau n'est fourni, prélevé, réservé, transformé ou consommé.

## Lecture privée et garde-fous

- Pour la référence choisie seulement : identité native de chaque item Vanilla exact, aller/retour registre item et bloc, `BlockItem` et inverse `asItem`, ou refus si la correspondance est absente/étrangère. Aucun matériau substitué ou dérivé d'une recette.
- Exact serveur, niveau et dispatcher actuels, véritable acteur authentifié, profil sécurisé, connexion exacte, signataire de l'action et quota par tick déjà imposés par le guide. Les 36 emplacements principaux et la seule main secondaire de son propre `Inventory` sont parcourus uniquement après ce choix signé ; ni armure, ni menu, coffre, réserve commune, autre joueur, donnée de carte ou contenu d'un objet. Seuls type natif et quantité des 3/4 items sélectionnés sont comptés, avec limite de stack vérifiée et alias de stack refusable ; aucun contenu, nom, composant de personnalisation ou position affiché.
- Deux lectures concordantes des quantités, même objet inventaire et propriétaire exacts, revalidation de registre, acteur et liaison avant émission privée. Aucun résultat de quantité dans le code de retour de commande. Une lecture indisponible ne signifie pas stock vide. Le message distingue référence, objets portés et écart indicatif ; zéro écart ne prouve ni disponibilité de tous les éléments d'une construction ni aptitude de pose.
- Le repère n'indique aucune direction, destination, localisation, route ou protection. Aucune sécurité, navigation, découverte, succès d'expédition, permission de construire ou progression n'est attestée. Les joueurs restent libres de ne rien construire ou de choisir leurs propres matériaux et emplacement autorisé. Aucun partage d'inventaire ou suivi, aucun objet ni monde modifié.

Les anciens `CampPreparationGuide` (classification abris/couchage/repas) et `ExpeditionGuideOwner` restent inchangés. Cette lecture exacte est distincte du classement par catégories ; aucune nouvelle source à inscrire dans la bibliothèque core inactive. Une future qualification de l'archive exigera toujours le registre indépendant de classes/bytecode exact en vigueur.

## Preuves source, limites

Sources publiques exactes lues sur `be7933b` et identiques au main lu : base de `SignedCampGuide.java` SHA-256 `87dc0e659245e0c8a681371c4259d04967890ab894c9671c6bf939b4b2467d35`, `CampPreparationGuide.java` `4787d809a7ad7d0eb4c4fb51651167671be4c1440edb95133ee559521dc14d60`, `ExpeditionGuideOwner.java` `baa985afd3c242ddefa7f2d1e9114418613a73f4161f5e021b67cfad15257d7e`. Compilation minimale des deux sources guide signé et classification existante, Java 21, `-proc:none`, ABI Minecraft 1.21.1 SRG/NeoForge 21.1.268 patchée locale : sortie 0, neuf classes. Aucun appel de commande, exécution de jeu, lecture d'un inventaire réel, installation, test, Gradle ou modification d'alpha. La présentation, les identités réelles du jeu, le comportement des composants et l'usage des repères demandent encore qualification ; #519/#521 restent ouverts.
