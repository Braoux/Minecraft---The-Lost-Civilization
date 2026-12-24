# R&D appliquée #407/#120 — amarrer un dirigeable, plutôt que forcer un atterrissage

**Décision candidate :** examiner d'abord un quai à connecteurs natifs. Le dirigeable lent stable et l'arrêt V7 sont préservés ; l'atterrissage vertical V10 et la vitesse cible restent des critères non satisfaits. Le quai est une alternative d'amarrage explicitement admise par #407, pas une preuve de contact sol ou un abaissement de seuil. Aucun nouveau mod, modèle de campagne ni emplacement imposé.

## Source primaire exacte

Inspection du JAR Simulated 1.3.3 inclus dans les artefacts Core 1.21.1 / NeoForge 21.1.268 / Create 6.0.10 / Sable 2.0.6 / Aeronautics Bundled 1.3.3. JAR imbriqué SHA-256 6a7d67e29029836ee366bd5d7d8a67e2581923975ad00e8fa478cad9dcb624c8 ; ressources natives docking_connector / paired_docking_connector, recette mechanical crafting, classe DockingConnectorBlockEntity, DockingConnectorPair, SimPhysics et interface Sable FixedConstraintHandle. [Source amont](https://github.com/Creators-of-Aeronautics/Simulated-Project) ; les constatations visent les octets installés, pas une branche mouvante ni une publicité.

- Le connecteur s'étend sous signal redstone ; isExtended exige extension=1 et alimentation réelle. Le point terminal du connecteur est à 1,5 bloc du centre, dans l'orientation FACING. La recherche native porte sur les couples de sous-niveaux distincts avec connecteur disponible/actif. Dégager l'espace des pieds et des blocs d'extension devant chaque appareil.
- Les limites de lien sont configurables dans SimPhysics : valeurs par défaut relevées 20 degrés (écart d'orientation) et 0,5 bloc (distance des extrémités), force max configurée 1000. Lire les valeurs effectives en jeu ; ne rien réécrire pour obtenir un succès. La paire native applique l'effort, crée/smooth une FixedConstraintConfiguration pour le corps mobile, puis état LOCKED.
- **Risque critique :** LOCKED, présence du bloc ou lien virtuel entre deux connecteurs statiques ne prouvent pas un amarrage physique. Exiger un corps Sable mobile exact face au quai statique, deux références réciproques, et un vrai FixedConstraintHandle valide (isValid), non virtuel sur la partie mobile. Lecture seulement d'état/handle/impulsions ; jamais appeler directement pairTo, setDock, addConstraint, setMotor, une téléportation ou une force pour fabriquer la preuve.
- Retrait d'alimentation : updateState/unDock retire l'assemblage de pair et la contrainte, efface les références, déconnecte réservoir et batterie. Inventaire, liquide et énergie existent dans les classes de connecteur mais **aucun transfert n'est qualifié**.

## Premier essai réfutable

1. Monde fictif, nouveau namespace réseau lo-only du banc #688, code opt-in exact, zéro joueur et un seul sous-niveau mobile. Petit assemblage civil à support simple et un connecteur mobile, quai fixe avec connecteur opposé, départ des deux appareils non alimentés ; centres espacés de trois blocs comme hypothèse géométrique initiale (deux extrémités à 1,5), espace libre. Vérifier la vraie position après assemblage, pas la seule position de prefab.
2. Alimenter un connecteur seul, observer absence de pair/contrainte. Alimenter les deux par deux leviers natifs, attendre extension et approche réelles avec les tolérances stock. Aucun mouvement artificiel ni liaison écrite dans NBT. Mesurer distance/angle aux extrémités, identité réciproque, état, handle natif valide et tenue sur plusieurs ticks.
3. Couper la propulsion (s'il y en a) et maintenir un état stable avec contrôle de l'enveloppe collision et de la pose. Couper un levier, constater désamarrage natif et invalidation de la contrainte, puis reprise volontaire ; aucune chute sur joueurs puisqu'il s'agit d'une fixture sans acteur.
4. Si cet essai minimal passe, préparer arrêt/redémarrage sur copie, même UUID, liaison effectivement recréée ou refus récupérable. Puis intégrer sur le **dirigeable lent** seulement après revue masse/centre d'effort et dégagement de la plateforme. Une grande plateforme habitée peut rester amarrée sans toucher le sol ; les trajectoires et l'accès en marche libre restent des tests joueurs à part.

## Valeur game design

L'approche devient un moment de coopération naturel : pilote aligne et immobilise, ingénieur maintient la portance et coupe la poussée au bon moment, vigie lit les repères et la distance, opérations actionne l'amarrage et vérifie le verrou avant échange de postes. Équipement de secours, quai libre, seconde tentative sans punition. Un futur transfert de fournitures ou d'énergie est une option à qualifier séparément, pas un prérequis artificiel.

**Niveau : analyse statique des artefacts exacts, prototype natif non exécuté.** Comparer le premier résultat au contrôle non alimenté, conserver les échecs et ne pas refaire les variantes rapides/touchdown sans nouveau mécanisme. Aucun claim de vol, amarrage, passager, marchabilité ou transfert effectif. Aucun blocage de l'alpha de lundi.
