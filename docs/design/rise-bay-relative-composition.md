# #123 — Composition de tronçons d'auteur : interface entre deux dessins

Le [modèle de réseau déclaré/versionné](atlas-network-plan.md), son audit de composition et le [raccord au devis d'un tronçon observé](atlas-network-work-binding.md) restent les contrats de référence. Ils ont des entrées indépendantes de terrain, topologie, relief, protection et hydrologie : un dessin générique de blocs ne fournit **aucune** de ces observations. Le présent export traite une lacune d'auteur plus étroite, avant tout site : conserver deux ouvrages existants intacts en comparant leur interface relative, établir une composition déclarative de leurs positions et relever les besoins non renseignés sous eux. Il ne crée ni modèle de graphe parallèle, ni route déclarée praticable, ni nouvelle variante de chaque ouvrage.

## Choix étudié, pas choisi pour le monde

Les deux dessins publics exacts sont le [raccord de deux blocs](footpath-rise-relative-plan.json) et l'[aire de préparation latérale](lateral-preparation-bay-relative-plan.json). Le deuxième est placé conceptuellement à la suite du côté haut du premier, car cette situation pourrait être utile à une future liaison piétonne et une halte. Les trois colonnes centrales de chaque dessin sont les bandes nominales ; cette composition ne suppose aucune origine ou altitude du monde.

- Premier dessin : translation relative (0,0,0).
- Second dessin : translation relative (0,+2,+11), aucune rotation. Les tranches contiguës se trouvent à z10 et z11 du montage, **aucun bloc superposé**.
- Une juxtaposition sans translation verticale aurait placé les bandes centrales à +3 et +1 blocs de hauteur relative de dessus. L'écart de −2 blocs dans les trois paires centrales montre pourquoi une simple juxtaposition longitudinale ne suffit pas. Cette hypothèse naïve est comparée numériquement mais n'est pas exportée.
- La translation +2 donne les trois paires centrales à +3 et +3. Les deux côtés du second ont des dalles basses créant une différence nominale +0,5 de bloc ; elles restent des repères, jamais une protection. L'égalité des trois hauteurs centrales est une propriété géométrique des surfaces dessinées, pas une preuve de collision, stabilité, dégagement, occupation, passage humain ni continuité de route.

## Nomenclature et interfaces non résolues

| Indicateur du dessin | Quantité |
|---|---:|
| Positions conservées à l'identique (états originaux, positions translatées) | 135 + 115 = 250 |
| Boîte englobante relative (largeur × hauteur × longueur) | 9 × 4 × 22 |
| Cellules non écrites dans cette boîte | 542 |
| Positions dont le voisin directement inférieur n'est pas écrit | 138 |
| Cellules non écrites aux deux niveaux inférieurs sous le sol élevé de l'aire | 166 |
| Pierre | 48 |
| Briques de pierre | 78 |
| Andésite polie | 72 |
| Dalles basses sèches de briques de pierre | 40 |
| Dalles basses sèches d'andésite polie | 12 |

Les 138 positions sans voisin inférieur écrit comprennent les 55 bases du raccord et les 83 bases de l'aire. Pour l'aire élevée, les 166 cellules relatives sous la base représentent exactement deux niveaux non écrits ; **aucune** fondation ou remblai supplémentaire n'est dessiné. Non écrit ne signifie ni air ni absence de terrain, ni disponibilité, ni appui. Un tel montage peut être impropre à une construction réelle ; ne pas combler cet espace ou le décaisser par défaut.

Le [fichier composé](rise-bay-relative-composition.json) emploie le schéma historique 1 des structures relatives et conserve chaque état exact. La [nomenclature par sections](../../examples/atlas-masonry-rise-bay-composition-nomenclature.json) réemploie le [calculateur de dessins génériques](atlas-author-masonry-nomenclature.md), sans hypothèse de stock, prix ou durée. Le [rapport d'interface](../../examples/atlas-rise-bay-interface-readback.json) conserve les deux identités publiques, la translation fixée, la comparaison naïve et ajustée de cinq paires (deux bords, trois centrales), les nombres de cellules, et les refus explicites. Le rapport est un document de dessin, pas un format d'entrée du réseau observé, un journal de travaux, une autorisation, un devis du monde ni une preuve de passage.

## Décision de chantier future

Si un besoin réel de raccord entre ouvrages a été retenu librement, le propriétaire doit d'abord établir le relief et les deux raccords, les appuis, dégagements, protections, drainage, circulation des occupants, dimensions et retours, et choisir de préserver tous les usages existants. L'interface centrale de dessin peut aider à présenter une alternative, sans décider ni poser une structure. Si toute la base de l'aire n'est pas située sur un support pertinent, la géométrie seule oblige à garder son implantation en attente. Un autre dessin, un chemin naturel, le détour ou l'absence de chantier peuvent être préférés. Aucun effort, transport, ouvrage ou durée réelle ne se déduit de ce seul export.

**Preuve :** deux sources publiques exactes inchangées, composition relative JSON exportée hors jeu ; relecture indépendante de l'union des 250 cellules, de cinq paires d'interface et de la nomenclature. Aucun NBT fabriqué pour cette composition, aucun nouveau site, monde lu, fixation, test, placement, qualification de réseau, circulation ou coût. Le modèle déclaré/versionné et ses portes d'observation restent distincts : l'export ne ferme aucun critère de fonctionnement du réseau.
