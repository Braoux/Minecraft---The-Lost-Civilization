# #123 — Aire latérale de préparation à côté d'un chemin

Les [passages plats](route-repair-patterns.md), [raccord de dénivelé](footpath-rise-pattern.md) et [petite traversée](short-open-crossing-pattern.md) traitent de la continuité d'un chemin. Ce quatrième type de référence répond à une autre intention : ménager à côté du passage un espace où les joueurs pourraient faire une halte ou préparer des matériaux sans occuper la bande de chemin nominale. Cette intention est utile aussi pour une base, un atelier ou une activité hors campagne, dans l'esprit des [chantiers libres entre sessions](atlas-asynchronous-infrastructure.md).

**Aucun emplacement n'est proposé.** La forme peut être modifiée ou refusée librement, selon le besoin réel ; le détour, l'usage de l'existant ou l'absence de travaux restent des choix à part entière. Aucun stock n'est déposé ou présumé, aucun atelier, coffre, transport, permission ou financement n'est installé par le dessin.

## Forme relative

Boîte de 9 × 2 × 11 blocs (x largeur, y hauteur, z longueur). Le passage et la baie sont dessinés au même niveau de sol y0, avec surface à +1 bloc dans le datum du dessin :

- couloir central droit, 3 cellules sur 11 sections, avec extrémités ouvertes ;
- baie latérale 3 × 5 centraux (15 cellules) ; liaison nominale de 3 cellules de même niveau ;
- repères latéraux en dalles basses sèches : ils ne constituent pas une barrière empêchant de tomber ou de franchir autrement. Retour nominal de la baie par la même liaison, pas de sortie indépendante démontrée ;
- espaces extérieurs non écrits. Aucun retrait, air imposé, eau, entité, donnée de bloc, commande, rail, coffre ou dispositif actif.

![Plan relatif de l'aire latérale de préparation](lateral-preparation-bay-schematic.svg)

Le [plan de référence générique](lateral-preparation-bay-relative-plan.json) contient exactement 115 positions, trois états Vanilla :

| Pièce finie dans le dessin | Quantité |
|---|---:|
| Andésite polie (33 couloir, 15 baie, 3 liaison) | 51 |
| Briques de pierre (32 cellules de sol sous les repères) | 32 |
| Dalles basses sèches de briques de pierre (repères) | 32 |
| **Total** | **115** |

83 cellules de sol et 32 dalles ; 83 cellules de la boîte déclarée ne sont pas écrites. Dans ces cellules, l'état réel reste inconnu. La [nomenclature calculée par section et hauteur](../../examples/atlas-masonry-lateral-bay-nomenclature.json) réemploie le [calculateur de dessins génériques](atlas-author-masonry-nomenclature.md), sans hypothèse de stock : disponibilité inconnue. Ce comptage ne constitue ni une recette brute, ni un devis de site, ni un coût ou temps d'exécution.

## Conditions avant d’envisager un chantier réel

- Vérifier le besoin, un accès aller-retour réellement praticable et des raccords de même niveau ou leur mise en relation explicitement étudiée. Le couloir théorique doit rester libre et utilisable pour l'usage choisi, avec dégagement vertical et latéral observé sur le couloir, la liaison et la baie. Aucun stockage ou matériau transporté ne doit être considéré comme admissible si les conditions réelles d'emprise, de sécurité ou de retour manquent. Il n'y a pas d'espace à vider pour correspondre au dessin.
- Observer chaque support de sol, les protections et l'écoulement, les ouvrages voisins et tous les accès présents. Pas de modification d'une maison, base, voie, eau ni terrain joué en raison de ce plan. Les dalles basses ne qualifient ni protection, ni contention d'entité, ni comportement hydraulique.
- Le passage n'est pas une zone de chargement qualifiée pour animaux, véhicules, trains, corps Sable ou marchandises. Aucune charge admissible, manœuvre ou capacité de dépôt/stockage n'est déduite des dimensions. Une vraie fonction logistique suppose des modalités de transport et une organisation adaptées et librement consenties.
- Les [devis conditionnels de site](atlas-construction-plan.md) doivent rester distincts de cette nomenclature. Il faudrait une observation indépendante de l'emprise et de chaque avant/après, les droits réels et une vérification d'intégrité avant d'autoriser une construction. Aucun emplacement n'est réservé par ce document.

**Preuve exacte :** une seule fabrication hors jeu avec le compilateur de structures inertes existant ; archive NBT de préparation conservée privée, 920 octets, deux membres, un NBT DataVersion 3955, pack format 48. Relecture indépendante des 115 positions et trois états, sans entités ou données de bloc. Le schéma représente les cellules déclarées, pas une capture de jeu. Aucun test, emplacement, lecture de monde, implantation, usage, appui, capacité, temps ou circulation réelle.
