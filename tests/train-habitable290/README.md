# #290 — train Create habitable, déplacement et interactions en mouvement

Priorité produit après le playtest du 24 décembre. Le ressenti du train Create
est validé qualitativement par Jonathan; la marche dans le véhicule en
mouvement ne l'est pas. Le stock précédent (21 blocs, 5×3, deux commandes et
deux sièges en axe) reste intact. Ce lot est une variante indépendante,
réversible, non activée; aucun changement aux trains actuels ou à la map
de campagne.

## Cause vérifiée dans les octets natifs, hypothèse à départager en jeu

Audit CFR (lecture locale des classes exactes, pas de réutilisation de leur
source dans ce mod). Create 6.0.10 SHA256
ef87fe5709f1ba1f5b8bb20a2925b5afb4669e178fd6d8bf10c167759eefe37a,
Sable 2.0.6 SHA256 9c199157843bf953a47dff625fc5bb41c01a90538d35ad18e6996bbcb8a617c2,
Aeronautics Bundled 1.3.3 SHA256
f430c52eedc1a20f7458c9f5b07cc212fe90869bd302c69c6dedf7b75a2a5c9f.

- ControlsUtil et ControlsHandler.tick utilisent les **mêmes** touches
  Minecraft de déplacement, saut et accroupissement pour le mode pilote,
  puis les relâchent dans les KeyMappings. Le pilote ne peut donc pas
  simultanément se déplacer librement à bord avec ces touches. Le
  CarriageContraptionEntity.control calcule une vitesse cible à partir des
  touches maintenues; Train.tickPassiveSlowdown ralentit quand le contrôle
  manuel cesse sans navigation active. Cela explique une limite certaine
  du pilotage solitaire, mais ne prouve pas la cause du ressenti si
  Jonathan était un passager non assis pendant qu'un autre pilotait.
- ContraptionCollider.collideEntities contient déjà la collision de surface
  et le transport par mouvement du point de contact pour un joueur local
  non monté. Les ServerPlayer sont délibérément traités autrement (boucle
  client + ClientMotionPacket). Le train n'exclut pas systématiquement
  les joueurs à pied. Le correctif Sable ContraptionColliderMixin réutilise
  normalement la trajectoire Create si le train est hors sublevel Sable.
  Pas de preuve qu'un correctif global de physique est nécessaire.
- Create a un mode natif de conduite automatique par planning, sans
  fausse identité. CarriageContraption capture les conducteurs de blocs
  valides adjacents aux deux commandes orientées face à eux; un
  create:blaze_burner est accepté si sa chaleur n'est pas NONE. Un
  conducteur bloc de chaque côté permet la navigation dans les deux sens.
  ScheduleRuntime/Navigation gèrent réellement les destinations, réservations
  et freinages; aucune injection de vitesse, aucun déplacement par commande.
  Le ConductorBlockInteractionBehavior accepte l'item Schedule tenu en main
  et l'applique par interaction native au blaze.
- MountedItemStorage.handleInteraction ouvre un vrai menu serveur et
  recalcule à chaque validation la position globale du conteneur depuis
  le repère local de la contraption (distance maximale native de 8 blocs,
  entité vivante). Cela permet d'essayer les tonneaux pendant le trajet
  sans inventer d'interface ou de téléportation. Le parcours du joueur
  reste à tester réellement.

SHA256 classes auditées (toutes extraites exclusivement des JAR ci-dessus):
ContraptionCollider 26e50f37935a6fcde16fb931a756cf8f6a967e767492c000e6a5b1ae06b2338f;
ControlsHandler 110aa0a40f588527ff6684c211cde55d010a7c7d052fb2fe9d1a15b17d93213a;
ControlsUtil 9e91ea435bc118c179c10b9ef008e78c7d24968397d09eb38bbcc45b3aec1681;
CarriageContraptionEntity 4e1fc66844c7a6a2367516f25bbae07bc8cfcd36cf6f8d0b0be51640758c526a;
CarriageContraption 1a590322f0ae5bc3ef389a9b8b68d61b48842e8076294b3fc5a848351bae4c57;
Train 1f6dfa3e736b32929f5ba475dedd878dba2ba53534d3d537386497eb9e243b97;
ScheduleRuntime aa0689f2ada7ac02169312feea075ea3936103c10298d3c6872d2752224a07d8;
Navigation e097bcdf29fe5fd5b4d512bad5fdd4f5bb6d1d337651db3ffe9ce4ec6a28555a;
ConductorBlockInteractionBehavior 56407702a226753d412f8e7fcf13ee9e87a43e18cc4df1bd0a0328b0227f1635;
BlazeBurner 8da5f3f20f1361738c995684ab86209ba4960662a59d7aedb89acb9d406f0d5c;
ScheduleItem bed37ae67969a2741e17a0e6680ea50ca43a86719aad173443097763e2c887a9;
Sable ContraptionColliderMixin 5d371a9efd281b65e6f0b26db5a48c59917e465ade67d24f318d5c46566a8f91;
MountedItemStorage 13429b0bebca1fcc51fb2ff3a20fefa392fbb2bedbc7d295e82fbc74680b7a17;
ContraptionInteractionPacket d5f94ce58f42a7167d30519b86105c238a42da061ed6c260c70d76d058473da4.

## Première solution intégrée au prototype (aucun correctif physique)

11×5, 204 blocs, deux bogies, toit et fenêtres, couloir central
continu de neuf blocs, trois blocs de hauteur libre, une entrée latérale
deux blocs de haut, deux commandes manuelles opposées, deux conducteurs
blaze smouldering, quatre sièges facultatifs, deux tonneaux natifs.
Planning pré-écrit dans un des tonneaux, combustible et nourriture dans
l'autre. Deux quais hors volume du train; voies de 384 blocs et gares
séparées par 320 blocs pour réellement avoir le temps de marcher et tester.
Planning fini A (20 s), B (20 s), A (10 s), sans boucle infinie.
Le joueur choisit entre le pilotage manuel Create intact et le trajet
automatique par interaction native avec le blaze. Aucun joueur obligé de
s'asseoir. Le conducteur automatique n'est pas une mécanique de campagne
imposée: ce premier banc cherche à isoler le problème soulevé au playtest.

Le candidat Java est une variante de Train290Seed du commit 3354a9d, pin
07364d0db68b1a2dbe815910a1cee79f9e967743db93b1f879c4193c92eb338d,
avec nouvelle identité de mod/monde/seed, source locks fermés par défaut.
Il assemble via la station native et le super-glue, vérifie à froid
l'identité unique du train et tous les 204 blocs en coordonnées locales
(translations exactes, pas seulement histogramme), quatre sièges, deux
conducteurs dans les deux sens et les deux inventaires montés avec
planning exact. Aucun monde existant modifié.

## Tests réels à obtenir, ordre court

1. **Serveur fermé**: assembler stock neuf, vérifier le vrai train, arrêter/
   sauvegarder, relire à froid la même identité et le planning prêt.
2. **Serveur fermé**: troisième clone isolé, preuve native de planning
   A→B→A sans joueur, vrai déplacement cumulé ≥600 blocs (pas de
   setPos, teleport, rider synthétique), même identité/géométrie,
   réservations natives, arrêt final/sauvegarde, source et cold inchangés.
   Ce test est prévu par le runner, pas encore exécuté. Aucun export/ZIP/
   livraison automatique. L'étiquette du reçu exclut la marche et
   l'interaction joueur.
3. **Vrai client**: un joueur applique le planning pré-écrit au blaze;
   reste debout, parcourt l'allée dans les deux sens pendant déplacement,
   ouvre le tonneau, extrait/rend un objet, reste à bord à B et au retour.
   Deuxième essai: un conducteur manuel et un passager debout répètent le
   parcours. Aucun teleport, aucune obligation de s'asseoir, aucune chute
   ou correction brutale; arrêt et reprise manuels natifs inchangés.
4. Si et seulement si l'essai 3 échoue en mode passager, diagnostiquer
   les collisions **client** par traces bornées: rotation/pose de
   CarriageContraptionEntity, point de contact, déplacement relatif
   du joueur, onGround, sublevel Sable présent/absent. Comparer Core seul
   et profil commun même Create. Ne pas injecter de déplacement ou
   désactiver l'autorité serveur/anti-cheat; corriger seulement la
   divergence mesurée, via addon client+serveur exact si nécessaire.

Tests exécutés ici: ECJ 3.38 Java21, source verrouillée et copies privées
activées compilées contre 81 entrées du classpath exact de l'installateur
NeoForge 21.1.268 + Create 6.0.10 et trois nested jars stock (5 classes).
Le test géométrique Java s'est exécuté, 204 cellules et refus d'obstruction
de l'allée, duplication et omission. 4 tests Python protocole/pins/locks
passés. Aucun vrai Minecraft, aucun test joueur, aucun nouveau commit.

## Diagnostic du premier run

Run 51595614541 job 159471451723 : protocole offline et géométrie 204
réussis, puis TREE_PATH; aucun démarrage Minecraft confirmé. L'ancien
inventaire générique des bibliothèques refusait le caractère dollar dans
les deux classes records Java légitimes TrainHabitablePlan$Point.class
et TrainHabitablePlan$Cell.class. Reproduction locale exacte sur les
cinq classes compilées par ECJ 21: TREE_PATH; inventaire générique des
102 fichiers de bibliothèques exactes inchangé et réussi. Le nouveau
contrôle spécialisé, utilisé uniquement pour le répertoire de sortie
du compilateur privé, admet exclusivement les cinq noms de classe
explicitement pinés, trois répertoires parents, fichiers réguliers sans
liens, taille bornée et en-tête classe Java 21. Toute autre classe,
répertoire, lien, en-tête erroné ou omission est refusé. Aucun
élargissement de la politique des chemins de bibliothèques/monde.
Le prochain run doit effectuer les véritables build/cold/cruise, pas
une répétition du refus déterministe.

## Exécution future revue

Le fichier inert train290-habitable-cruise-class-roster-once.yml.example à la racine
du lot est un candidat de run GitHub hosted, pas une activation. Appliquer
les trois fichiers modifiés à la source bc09c6addf2c638080a301c3cd447c8e746633df; réutilise train_world_gate.py
existant sans modification. Branche source
ci/290-habitable-train-cruise-class-roster-once-20261224; seul enfant
.github/workflows/train290-habitable-cruise-class-roster-once.yml, message
qa(#290): arm exact habitable train cruise class roster once. Remplacer les deux
@SOURCE_SHA@ par le parent exact, @DEADLINE_UTC@ UTC dans l'heure et
SEALED=no par yes uniquement après revue. Source runner reste ARMED=False;
copie temporaire active hashée. Aucun port, aucune whitelist, aucun acteur,
aucun upload. JNI / Java exact, assets vérifiés avant runtime, namespace
loopback-only et trois volumes privés, cap/temps de chaque preuve, source
initiale immuable. Ne jamais copier le clone cruise vers le seed joueur.
