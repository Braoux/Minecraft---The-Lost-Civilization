# Expédition d'essai du dirigeable — quatre postes, pas quatre sièges (#120, #407)

**Candidat de game design, 24/12.** Banc générique et factice, sans canon ni lieu de campagne. Cette fiche ne qualifie ni l'accès joueur, ni la marche en vol, ni le retour à quai. Les quatre points de travail de la coque 698 existent géométriquement, leurs contenus et l'autorité d'équipage ne sont pas actifs. Le banc de propulsion renforcée reste indépendant ; aucun stock distribué, aucune sauvegarde ou recette modifiée ici.

## Une expédition qui a une raison d'être

Les quatre personnes doivent partir ensemble pour reconnaître deux balises d'essai, consigner leur relevé et rapporter l'équipement. Le parcours offre deux voies lisibles : une traversée directe ouverte mais plus exigeante en énergie/altitude, et un détour plus long avec marge de sécurité. Ni la voie ni le ravitaillement ne sont imposés par une quête. Le groupe décide d'après les instruments disponibles, le relief réellement testé et ses réserves ; le pilote peut changer de plan. La traversée alterne lecture/préparation, départ, croisière calme (conversation et vie de bord), décision d'itinéraire, observation, retour sûr. Un incident réversible lors d'un **second** essai (circuit de renfort coupé, pas de casse ni perte du monde) vérifie que l'équipage peut revenir en régime réduit. Pas d'incident surprise pendant le premier vrai test.

Le premier voyage crédité exige quatre acteurs authentifiés présents sur **le même corps**, chacun ayant produit une contribution causale, avec retour et état sûr réellement observés. Moins de quatre : conduite libre ou diagnostic de chaque fonction sans crédit, jamais fausse qualification de la campagne. Pas d'exigence de siège : la marche relative et les interactions sont la première preuve. Le repli est libre, un équipier peut reprendre son poste à une escale, aucun verrou d'inventaire ou de recettes. Après absence, reprise explicite et checkpoint du monde, pas de réattribution automatique. Les quatre contributions et l'arrivée doivent passer par le modèle existant `CrewVoyageRoles` ; le simple clic, le livre lu ou le siège ne constituent pas une contribution.

## Répartition physique et décisions réelles

| Poste | Point réel de la coque stock (repères locaux de fixture, non coordonnées de campagne) | Décision utile | Preuve native attendue |
|---|---|---|---|
| Pilote | deux leviers en cabine, gauche/droite | maintenir le cap, virer par impulsions, couper la propulsion avant la zone d'arrêt | interaction attribuée et changement natif des embrayages, trajet observé, translation/lacet et immobilisation du **même** corps ; la coupure de sécurité ne dépend pas d'un rôle |
| Ingénieur | deux commandes de chauffe au plafond et atelier arrière | monter/ajuster l’altitude sans dépasser les limites observées, décider de la réserve et du renfort après avis de la vigie | changement observé du signal, gaz/portance, RPM et charge ; une chaîne au charbon remplace le moteur créatif avant toute qualification d'autonomie en survie ; transfert et consommation d'inventaire réels |
| Navigation | table de cartographie avant | comparer les deux voies, proposer un cap/repli, confirmer balises effectivement franchies et corriger le plan avec l'équipage | sélection d'un trajet **visible** au moyen d'une interface de bord à qualifier, puis observation du passage correspondant ; pas de coordonnées secrètes révélées ni validation par choix de menu seul |
| Opérations | pupitre avant et tonneau arrière | préparer/contrôler le matériel, produire le relevé lorsque la vigie annonce la bonne zone et ramener la charge utile | équipement réellement présent puis mouvement de stock/relevé lié au point d'observation, retour du matériel ; un clic de validation ou un compteur cosmétique ne compte pas |

Le plan original possède une table de cartographie, un pupitre vide, un tonneau et un établi ; pas quatre pupitres. Ne pas prétendre que le pupitre lit déjà un instrument ou que le coffre est approvisionné. Les commandes de chauffe et les deux leviers moteurs sont natifs. Le renfort symétrique, s'il est prouvé, doit être coupé avant manœuvre ; son levier séparé est une possibilité de coopération entre pilote et ingénieur, jamais un verrou empêchant la mise en sécurité. La navigation/l'observation et le matériel d'expédition devront être associés à des états natifs réellement observables ; ne pas inventer de jauge, de télémétrie ou de consommation.

## Carte d'essai en français (contenu candidat pour le pupitre)

> **À bord — essai collectif**  
> Choisissez vos postes. Après qualification de l’accès et récupération, marchez à bord à tour de rôle. Préparez le matériel et comparez la route. Vous pouvez interrompre l'essai à tout moment. En diagnostic solo, essayez les postes séparément.

> **Pilotage**  
> Mode intérieur seul : deux moteurs pour avancer, un levier par courtes impulsions pour tourner (diagnostic 698, non qualifié avec renfort). Coupez les deux et laissez ralentir, attendez l'arrêt. En cas de doute, coupez d'abord le renfort. Ne descendez jamais d'un appareil non sécurisé.

> **Machines**  
> Contrôlez les deux chauffages et l'état du mouvement. Convenez d'une altitude et d'une réserve. Le moteur créatif du banc ne consomme pas de charbon : ce n'est pas un test de survie.

> **Navigation**  
> Regardez les repères et le relief. Choisissez la voie praticable, annoncez les changements de cap et le point de retour. Comparez vos observations avec les autres postes.

> **Opérations**  
> Vérifiez le matériel du tonneau et le relevé de la balise. Convenez de ce qu'il faut rapporter. Une fois revenu en sécurité, comparez le contenu du stock. Rien à construire pour cet essai.

Le pupitre reste vide sur la lignée actuelle ; ces textes seront intégrés seulement dans une nouvelle variante vérifiée. Le manuel peut être lu avant départ ; le protocole n'exige pas de lire en vol, saisir des commandes administrateur, recopier des coordonnées ou produire des ressources. Le futur bouton de retour au hub ne doit jamais téléporter un équipier hors d'un véhicule actif.

## Ordre de qualification et critères de sortie

1. **Corps stock** : préserver exact 698/29 points/4 corps et identité de la sauvegarde commune. Qualifier présence réelle et marche à deux en déplacement lent avant de tenter quatre. Aucun déplacement de joueur artificiel. Arrêt et récupération sûre vérifiés ; pas de sortie en vol ou prétendu atterrissage par simple immobilisation.
2. **Propulsion de survie et domaine de vol** : candidat 4 hélices distinct puis chaîne moteur charbon/rapport de transmission ; réelle capacité SU, absence de surcharge, consommation et arrêt/reprise. Les données de la voie directe/détour se déduiront de ces mesures, pas de valeurs imaginaires.
3. **Station factice** : deux parcours clairement présentés, zone d'arrêt/sortie prouvée avant tout accès joueur ; choix navigation borné par observables, inventaire de matériel et relevé réellement vérifiables, garde de session/révocation. Pas de script de progression avant ces preuves.
4. **Diagnostic individuel** : chacun peut tester chaque fonction sans crédit, équipement restaurable sur une copie de laboratoire, compte rendu avec NT distinct de la mesure. Ne pas infliger une panne artificielle. Cas négatifs : lecture du guide seule, trois acteurs, même personne quatre postes, trajet sans stock, mauvais véhicule, déconnexion.
5. **Session réelle à quatre** : chacun agit, chacun peut expliquer sa décision ; retour et sauvegarde, rapport agrégé sans identité/position. Réussite d'équipe seulement après preuves d'arrivée et des quatre contributions. Un deuxième essai contrôlé avec renfort coupé vérifie coopération, repli et reprise. Le plaisir/charge mentale sont évalués par les joueurs, pas par le serveur.

Le scénario ne retarde pas l'alpha Core 0.3.5. Il se construit sur un banc synthétique et sera adapté au canon en privé seulement après qualification. Aucun réglage de sécurité, moteur de campagne ou autorisation réseau changé.

## Le contrat de famille au-delà du banc d'essai

Le [catalogue générique des voyageurs collectifs](crew-family-catalogue.md) explicite les six familles, décisions, incidents conditionnels et replis, les mécaniques effectivement réalisées en source ou lors des preuves historiques, et leurs compléments. Une véritable application d'auteur privée au premier collectif aérien (six moments, quatre contributions sur un même appareil, alternative et retour) a été conçue et revue indépendamment, distincte du présent banc factice ; aucun emplacement, canon ni preuve de vol, d'accès, d'arrivée, de crédit ou de joueur n’est communiqué. Cette application relève exclusivement du critère de conception, pas d'une qualification/installation.
