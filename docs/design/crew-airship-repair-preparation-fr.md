# #120/#407 — réserve mécanique ou kit de retour au quai

**v0.1.1 : candidat source-only, non installé, non approvisionné, tonneau non sélectionné.** Aucun contrôle, crédit d'équipage, recette, distribution, fixture, incident supplémentaire ou test.

## Pourquoi

Le mécanicien et les opérations peuvent prendre une décision matérielle avant le trajet : sacrifier du volume à une réserve installée, ou préserver le véhicule et conserver des pièces au quai. Il ne faut en aucun cas transformer une panne en passage obligatoire. Le kit est facultatif, il ne change pas le guide des six livres (#729) ni l'état des stations existantes.

## Nomenclature bornée

Le banc historique 710 remplace la branche créative par un moteur blanc et six engrenages alternés, avec embrayage, hélice et support. Chaque commande utilise un levier, deux liens redstone (émetteur/récepteur) et une torche d'inversion. Les quantités ci-dessous se fondent exclusivement sur les **blocs structuraux nommés d’une branche** de la source native exacte et sur les IDs publiés. Elles ne constituent ni un kit d’installation complet, ni une recette, ni une preuve de compatibilité physique ou de disponibilité. La méthode native `tuneLinks` et sa sélection `frequencySecond` emploient des références d’objets de configuration distinctes : leur disponibilité réelle et leur autorité sont à vérifier séparément et restent HOLD. Les 14/28 pièces excluent ces références, les consommables et tout support additionnel non recensé. Aucun réglage, état NBT ni fréquence n’est fourni ; aucune consommation de ces objets n’est supposée.

| Bloc structurel recensé | Lot de rechange | Réserve symétrique potentielle (hors configuration) |
|---|---:|---:|
| `simulated:white_portable_engine` | 1 | 2 |
| `create:large_cogwheel` | 3 | 6 |
| `create:cogwheel` | 3 | 6 |
| `create:clutch` | 1 | 2 |
| `aeronautics:wooden_propeller` | 1 | 2 |
| `minecraft:spruce_planks` | 1 | 2 |
| `minecraft:lever` | 1 | 2 |
| `create:redstone_link` | 2 | 4 |
| `minecraft:redstone_torch` | 1 | 2 |
| Total | 14 | 28 |

La planche est le support du moteur, pas un kit de réparation intégrale de coque. Les éléments de sustentation, le quai et les dommages de structure restent hors périmètre. Deux charbons ordinaires (un par moteur) constituent une mise en route distincte constatée sur le banc historique : aucun calcul d'autonomie, pas de combustible infini. La consommation continue après la coupure de la poussée. Le chauffage à brûleur ajustable ne consomme pas de charbon : ce lot ne lui invente aucun mécanisme.

## Le choix des joueurs

- **Rechange à quai :** faire sélectionner explicitement par le propriétaire un tonneau dédié, neuf et relu (à ce jour aucun tonneau ne l’est), prévoir ses neuf cases 0–8 au lot structurel sans réserver ni remplir automatiquement. Le joueur vérifie la disponibilité de ces blocs et celle, séparée, des références de configuration. Il choisit la pièce défaillante et effectue lui-même le remplacement seulement après récupération réellement sûre et revue de la configuration exacte. La restauration éventuelle des fréquences, états, branche symétrique et charge nécessite plus que la présence de l'objet.
- **Réserve installée : HOLD.** Les deux branches existantes sont conservées. Pour étudier deux branches additionnelles symétriques, le budget structurel x2 est un ordre de grandeur matériel ; il exclut configuration des commandes, consommables et supports additionnels. Aucune implantation sur la coque n’est prescrite. Ni l'espace, ni la masse, ni la nouvelle topologie, ni la capacité/stress, ni la sécurité d'arrêt, ni une commutation en vol ne sont prouvés. Cette option ne doit être ni construite ni proposée en jeu avant preuve indépendante et choix réel de joueur. Pas de fonctionnement affirmé en mode un seul moteur : un écart de poussée peut changer le comportement.

Le pilotage conserve la mise en sécurité native et la navigation choisit un repli uniquement parmi des routes et retours indépendamment qualifiés ; aucun autre poste ne peut bloquer cette sécurité. Opérations et mécanicien comptent les pièces et en proposent l'utilisation. La prise de stock, le montage et la contribution de rôle sont des actions distinctes, jamais simulées ni créditées ici.

## Carte FR (future, après qualification seulement)

1. Au quai, choisissez le kit de rechange ou l'étude de réserve installée. Ne cumulez pas les budgets.
2. Comptez les blocs et vérifiez séparément les références des commandes. Gardez le stock hors du véhicule. Ne devinez pas une fréquence de liaison.
3. En cas d'incident, annoncez l'interruption. Utilisez uniquement la procédure de retour réellement vérifiée ; sans preuve de retour, ne partez pas.
4. Attendez l'état sûr constaté. Arrêter la poussée n'est ni atterrir ni amarrer. Ne descendez pas et ne réparez pas un appareil non sécurisé.
5. Au quai sûr, identifiez la pièce avec le mécanicien, choisissez et réparez manuellement seulement la configuration revue. Aucun redépart avant inspection adaptée.

## Périmètre et preuves

Source : commit `749ad4f`, SHA contenus dans le JSON compagnon ; banc `airship-fuel-hull407-native` et audit historique #407. La fixture équilibrée historique 687 (`experiments/crew-airship/balanced/crew-airship-balanced-fixture.json`) est chargée par son `FIXTURE_SHA` exact ; ses deux états `create:clutch` justifient le comptage des embrayages hérités, sans qualifier une interaction. La chaîne charbon et l'arrêt en air ont été observés historiquement sans aucun joueur ; aucun contact/quai sûr ni autonomie/retour, accès et vraie interaction joueur n'est nouvellement prouvé. Le stock, la disponibilité des références de configuration, la réparation, le choix collectif et la redondance restent des candidats de conception. Le propriétaire n’a pas sélectionné de tonneau. Pas de coordonnée, lieu de campagne, donnée privée, fixture de panne ni mutation.
