# #558 / #339 / #120 — préparer l’habitat spatial, sans fausse autonomie

**Candidat de préparation, source uniquement.** Pas de station sélectionnée, stock approvisionné, oxygène ajouté, jeu lancé ni modification d’alpha. Le lot concerne le banc **fixe** Ad Astra stock indépendant, pas une cabine mobile ou un assemblage des deux suites spatiales.

## Un refuge fixe de référence, une préparation concrète

Le [banc #558](../../experiments/habitable-spacecraft/adastra-native/README.md) et le [résultat réel historique 51600505668](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51600505668), consignés dans le journal au commit source, constituent une première chaîne de survie **fixe** observable côté serveur : deux compartiments, oxygène natif booléen, eau et charbon effectivement consommés, énergie, isolation/réoxygénation du sas et reprise après arrêt sur fournitures restantes. Aucun joueur n'était présent.

Le [bordereau exact](space-habitat-preparation-material-bill.json) dénombre les blocs de cette référence factice, sans publier un placement, une position de campagne ou une recette. Décompte relatif : 13 × 6 × 7 = 546 cellules de l’enveloppe englobante, dont 2 intérieurs de 5 × 4 × 5 = 200 cellules; 346 cellules d'enveloppe/cloison moins 4 cellules de portes; quatre machines dans les intérieurs. **350 cellules réellement prévues par la source**, non un volume respirable mesuré ou une garantie de construction.

| Bloc natif de référence | Quantité structurelle |
|---|---:|
| `minecraft:stone` | 342 cellules |
| `ad_astra:steel_door` | 2 portes (4 cellules) |
| `ad_astra:oxygen_distributor` | 2 cellules |
| `ad_astra:coal_generator` | 2 cellules |

Ces IDs proviennent du registre de blocs exigé par la source native et son historique. Les JAR Ad Astra ne sont pas présents localement pour une nouvelle inspection des formes d'objet; ni liste de fabrication, ni disponibilité, ni coût recette ni acquisition joueur ne sont supposés. La configuration exacte des machines et connexions natives n’est pas incluse dans un simple lot structurel. Aucun inventaire n'est lu, réservé ou rempli.

### Fournitures historiques distinctes

Dans le seed original, chacune des deux machines de distribution a reçu directement, dans ses conteneurs natifs, deux stocks fluides séparés : référence 3 000 mB d’eau **et** 3 000 mB d’oxygène déjà stocké (constante source convertie par l’API native). Soit 6 000 mB de chaque fluide pour ce banc à deux salles, ainsi que 32 véritables charbons par générateur (64 au total); les machines avaient initialement zéro FE. Il s’agit du **préchargement historique du banc**, pas de ressources distribuées maintenant, d'un démarrage sans oxygène préalable ni d'une preuve de rechargement de joueur, récupération, production locale autonome ou durée de respiration.

L'expérience du sas combine arrêt de la distribution intérieure du second compartiment et ouverture d’une porte après vérification de l’autre; le résultat observé n’établit pas à lui seul que toute porte ouverte retire l’air, que toute porte fermée le rend respirable, ni une pression ou concentration de CO₂ mesurée. Ne pas transformer ce témoin sans acteur en instruction de franchissement réel.

## Carte FR de préparation pour quatre fonctions — choix futur seulement

Avant toute expédition, chacun peut choisir librement une fonction selon le contrat existant #120. Au refuge fixe, ces rôles servent d’aide à la discussion; ils n’attribuent aucun contrôle, n’exigent pas quatre joueurs pour la vie libre et n’ajoutent aucun registre.

- **Pilotage / retour** : convenir d'une interruption et d'un retour réellement possible. Une absence de preuve signifie attente, pas départ.
- **Machines** : vérifier séparément les réserves d’eau, d’oxygène déjà disponible, de combustible et l’énergie réellement constatée lorsque l'interface native et le remplissage joueur auront été qualifiés. Signaler une donnée indisponible.
- **Navigation / sécurité** : distinguer intérieur, extérieur et repli par des observations natives actuelles, pas en déduisant l’air d’un bloc visible. Ne pas retirer de casque ni traverser une zone dont la sûreté n’a pas été établie.
- **Opérations / réserves** : préparer le lot structurel et les fournitures séparément, vérifier avec le groupe la disponibilité effective du matériel personnel et des ressources de relève. Une liste ou une présence de pièce n'est pas une contribution validée.

Périodes de vie libre facultatives (atelier, stockage, repas, décoration) sans entretien quotidien imposé. Les moyens de recharger, réparer, protéger les absents et reprendre après une session réelle restent à établir; ne pas confondre leur objectif produit avec une mécanique déjà disponible. Ce document reste une fiche propriétaire et ne doit pas être proposé au joueur comme protocole de vol, de sas ou de retrait du casque tant que ses conditions d’accès et de retour ne sont pas qualifiées.

## L'habitat **mobile** reste HOLD

La coque Aeronauten [#662 / run 51603164373](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51603164373) a conservé l’identité logique, les 48 cellules et la cargaison lors d’un transfert backend natif et retour sur reprise froide, sans joueur. Elle possède un bloc compresseur d'oxygène et un bloc batterie, mais le banc n'a pas fourni d'oxygène, de volume respirable, de vie à bord ni de preuve de marche humaine. Le banc distinct [#670 / run 51606939050](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51606939050) a montré ascension et transfert orbital natifs, même UUID, sans pilote ni retour à froid de ce même véhicule. Aucun de ces résultats ne prouve l'environnement d'une cabine mobile ou quatre joueurs actifs.

Ad Astra lit l'oxygène natif à des positions du monde fixe; cette preuve ne se transporte pas automatiquement au référentiel d'un corps Sable transformé. Ne jamais fusionner profils, ajouter jauge simulée, supposer que le compresseur alimente une cabine, calculer une autonomie fictive, annoncer une habitable-ready status ou utiliser une simple transition dimensionnelle comme preuve de voyage habitable. [Astronautics reste HOLD](../../experiments/habitable-spacecraft/ASTRONAUTICS-HOLD.md) pour incompatibilités binaires existantes.

Pour une cabine mobile future : indépendamment établir la vraie source d'oxygène relative au corps en déplacement, la consommation personnelle/ambiante observable, énergie et ressources persistantes, isolation et récupération sûre, même logique de structure avec de vrais acteurs à bord et progression #120. C'est la porte nécessaire avant de construire ou distribuer son kit de survie. Le lot d'habitat fixe reste une option de préparation réutilisable en attendant, sans bloquer la campagne ni modifier l'alpha Core0.3.5.

**Périmètre de preuve** : sources publiques exactes épinglées au commit `749ad4f`, lecture statique et arithmétique relative seulement. Aucun test, simulation d'oxygène, exécution, activation, don, emplacement, mutation du monde ou preuve d'une nouvelle fonctionnalité. Aucun détail canonique.
