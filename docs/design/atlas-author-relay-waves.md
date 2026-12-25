# #123 — Budget de ravitaillement par vagues à un relais (hypothèses d'auteur v1)

Une infrastructure entre deux régions peut être utile sans être un raccourci magique : il faut organiser l'acheminement des matériaux, changer éventuellement de moyen de transport et prévoir le retour. Le [réseau déclaré/versionné](atlas-network-plan.md), les [temps de trajet réellement observés](atlas-trip-timing.md), le [budget auteur de distance](atlas-inverse-travel-budget.md) et les [devis conditionnels de chantier](atlas-construction-plan.md) traitent de problèmes différents. Le [comparateur de résultat matériel](../../runtime/expedition-core/MATERIAL-TRANSPORT-OBSERVATION.md) ne planifie pas les trajets.

Ce petit calculateur remplit une étape **strictement hypothétique** : avant de choisir un véritable relais, comparer le nombre minimal de jambes chargées de deux portions abstraites en fonction de la taille des lots, des capacités déclarées de transport et d'un tampon intermédiaire. Aucun graphe, route, site, coordonnée, distance, altitude, véhicule, moteur, débit, prix, durée ou capacité matérielle réellement mesurée n'est reçu. Aucun transfert, état d'inventaire ou registre n'est créé. Il ne faut jamais injecter sa sortie comme observation du réseau, reçu de dépôt ou permission.

## Quantités de départ exactes, mais chantier non autorisé

Exemple public : la [nomenclature de la composition de référence](../../examples/atlas-masonry-rise-bay-composition-nomenclature.json) (SHA-256 `64d7db83f4ab4c8a2eee01263b7e600f191d5bbb785d81e4944ee85d53a6dc2f`) décrit les 250 pièces finies d'un dessin relatif. Elle ne décrit ni terrain ni chantier validés. Pour **illustrer** le calcul, choisir une taille maximale hypothétique de 16 pièces par lot, sans déduire une pile Minecraft ou un volume/poids de marchandise.

| Pièce finie | Quantité du dessin | Lots hypothétiques, au plus 16 |
|---|---:|---:|
| Pierre | 48 | 3 |
| Briques de pierre | 78 | 5 |
| Andésite polie | 72 | 5 |
| Dalles basses de briques de pierre | 40 | 3 |
| Dalles basses d'andésite polie | 12 | 1 |
| Total | 250 | 17 |

Chaque lot homogène garde ses unités exactes, y compris les restes, et reste indivisible d'une portion à l'autre. On attribue fictivement la même unité de capacité à un lot, quel que soit son type ou sa quantité. Cela ne représente ni conteneur, ni objet de jeu, ni masse, ni sécurité. Aucun objet n'est fabriqué, disponible, réservé, consommé ou déposé par le calcul.

## Comptage par vague

Hypothèse particulière : dans une vague de k lots, effectuer les trajets chargés sur la première portion pour déposer **tous** ses k lots au relais, puis tous les trajets chargés de la seconde portion pour évacuer ces mêmes k lots avant la vague suivante. Le tampon est vidé entre vagues ; pas de transfert direct, simultanéité, reconditionnement, transfert fractionnaire d'un lot, stockage initial ou perte.

Si les capacités déclarées sont A et C lots par trajet sur chaque portion et B lots au relais :

- k est entier positif, borné par le nombre de lots restants et B ;
- jambes chargées dans la vague : ceil(k/A) sur la première portion, ceil(k/C) sur la seconde ;
- avec N lots, le minimum indépendant des vagues est borné en dessous par ceil(N/A) + ceil(N/C). Ce total ne somme ni distances ni temps.
- programmation dynamique exacte sur 0…N : chaque choix k ajoute ses deux comptages et le meilleur résultat du reste. Minimiser d'abord la somme des jambes chargées, puis le nombre de vagues ; à égalité, prendre le premier k maximal. Cela est optimal **uniquement** dans cette politique déclarative. Les lots sont affectés aux vagues dans l'ordre stable des types, sans identité de participant.

Le pic de tampon exigé par ce modèle séquentiel est la plus grande vague, pas une capacité réelle d'entreposage. Une politique de flux continu, des trajets regroupant des actions, une autre logistique, un autre découpage ou un autre trajet peuvent conduire à d'autres résultats. Ce calcul ne les refuse pas dans le monde.

## Exemple calculé sur quatre hypothèses

Même 17 lots, deux capacités hypothétiques A=6 et C=4 sauf dans l'exemple inconnu.

| Tampon hypothétique B | Vagues retenues | Jambes chargées A / C | Total chargé | Retours conventionnels* | Total chargé + retours* |
|---|---|---:|---:|---:|---:|
| 10 | 10 + 7 | 4 / 5 | 9 | 9 | 18 |
| 12 | 12 + 5 | 3 / 5 | 8 | 8 | 16 |
| 0 | Aucune vague possible sous cette politique | — | — | — | — |
| 12 ; capacité de la première portion inconnue | HOLD capacité inconnue | — | — | — | — |

* Pour cet exemple seulement, **prévoir un retour distinct après chaque trajet chargé**, sur sa propre portion, même pour le dernier ; retour déchargé de ces lots. Cela compte un besoin conventionnel et non une durée, une route admissible, une symétrie de vitesse/distance ou un retour garanti. Le nombre réel de retours à prévoir restera à décider et observer selon le moyen de transport et l'équipe.

Dans les deux premières lignes, le dépôt complet de 17 lots avant toute évacuation est impossible dans la politique déclarée (B<17) ; les vagues réduisent l'exigence de tampon. Avec B10, atteindre le plancher 8 nécessiterait 3 jambes A et 5 jambes C. Deux vagues totaliseraient au plus 10+6=16 lots sous cette contrainte A ; trois vagues devraient chacune comporter au plus 6 lots et au moins 5 pour totaliser 17, donc chacune exigerait 2 jambes C (6 au total). Plus de trois vagues exige plus de 3 jambes A. Le plancher 8 est donc inaccessible dans cette politique à B10. B12 rend 12+5 possible arithmétiquement, avec 3+5 jambes. Ce résultat aide à discuter la politique de lots et de relais, **pas** à exiger un tampon supérieur, bâtir un dépôt ou choisir une voie. Une capacité inconnue n'est jamais réputée nulle ni moyenne ; une capacité nulle ne signifie pas absence universelle de solution.

## Reproduire et décider plus tard

Le [calculateur d'auteur](../../tools/atlas-author-relay-waves.py) ne lit qu'une nomenclature publique fixe et épinglée, et les [hypothèses déclaratives](../../examples/atlas-author-relay-waves-hypotheses.json) sur stdin. Le [résultat exact](../../examples/atlas-author-relay-waves-result.json) est conservé sans stock/capacité réelle ni effet. Bornes : 16 Kio par entrée, 1..8 scénarios, 1..64 pièces par lot hypothétique, 0..128 ou null pour chaque capacité, N≤250, au plus 250×128 transitions DP.

```sh
python3 -B -I tools/atlas-author-relay-waves.py < examples/atlas-author-relay-waves-hypotheses.json
```

Ne pas exposer une future nomenclature réelle privée ; cette première tranche exige justement le seul document public exact. Un besoin réel de ravitaillement s'établirait avec site, accès et retours, disponibilité, lots admissibles, autorisations, règles de charge/transport, niveaux, protections, timings réellement comparables et consentements indépendants. L'aire de [préparation latérale](lateral-preparation-bay-pattern.md) ne prouve pas qu'un seul lot peut être entreposé ou transporté. Les joueurs restent libres de choisir autre itinéraire, autre forme de chantier, autre organisation ou aucun chantier. Aucun nouveau lieu, progression ou absence forcée.

**Preuve :** calcul d'auteur réalisé hors jeu à partir du dessin public exact, hypothèses explicitement non observées, relecture statique indépendante des quantités, des vagues et des bornes d'optimalité. Aucun test Minecraft, monde, allocation réelle, déplacement, durée, coût, stockage, transfert, qualification de réseau ou chantier.
