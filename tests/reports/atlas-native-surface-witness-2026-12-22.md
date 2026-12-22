# Témoins de sommet hydrographique sur archive synthétique arrêtée — #226

Lecture seule du monde fictif #222 étendu et fermé, sans générer de chunk. Toutes les faces communes entre FULL ont été échantillonnées une fois (est/sud), plafond 128 chunks FULL. Les bordures vers non-FULL/absent sont comptées, **pas** assimilées à un échantillon ni à du sec.

| Mesure | Observé |
|---|---:|
| Chunks FULL | 51 |
| Faces communes FULL/FULL | 85 |
| Paires de sommets aux faces communes | 1 360 |
| Paire des deux sommets classés sans eau | 38 |
| Paire des deux sommets avec eau explicite | 386 |
| Paire mixte classée | 11 |
| Paires avec au moins un inconnu | 925 |
| Faces non échantillonnées vers un record non-FULL / absent | 34 / 0 |

13 056 colonnes uniques FULL ont chacune un sommet non-air observé : 3 418 sommets blocs d'eau, zéro sommet explicitement waterlogged, 950 sommets classés sans eau par liste fermée, 8 688 sommets non classés. L'inconnu a priorité sur une autre catégorie de paire ; aucun bloc non classé ne devient du sec par défaut. Les sommets incluent végétation, glace ou autres couvertures et ne décrivent pas la présence d'eau sous-jacente. Les paires peuvent réutiliser une colonne au coin. 1 114 écarts absolus de sommet nuls parmi 1 360 paires, max 18 blocs, somme 324 : ne pas les confondre avec une pente de chaussée ou un profil navigable.

Source d'arbre intacte avant/après, agrégat reproduit en lecture seule. Quatre tests de témoin dont orientation, sommet réel, inconnu et faces incomplètes ; quatre tests du lecteur précédent, revue indépendante. Le script ne sort que l'agrégat, pas de positions ou empreinte source. Aucun nouveau lancement ni carte, écoulement, pression, profondeur, drainage, bassin ou stabilité de l'eau prouvés. Le relevé permet de choisir **une vérification native humide ciblée** ultérieure sans recherche de seed favorable. Pas de garantie pour une carte officielle ni travaux.
