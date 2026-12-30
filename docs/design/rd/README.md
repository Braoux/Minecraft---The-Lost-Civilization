# R&D Game Design — bibliothèque publique (#124, #305)
 
42 concepts distincts, sources, risques, variantes, hypothèses, critères et liens. Ce catalogue est une **sélection non canonique** et n'indique pas quelles pistes seront utilisées dans la campagne. Les preuves et cartes privées ne sont pas incluses. Aucun concept n'est automatiquement adopté.

- Consulter : `python3 catalogue.py --ticket 123`, `python3 catalogue.py --tag equipage --full`, `python3 catalogue.py --query repli --full`.
- Régénérer l'index : `python3 catalogue.py > INDEX.md`. Tester : `python3 catalogue.py --test`.
- Nouvelle fiche : copier TEMPLATE.json, donner un ID unique, une source primaire, des variantes et un critère réfutable. Une preuve doit être déclarée dans PROOFS.json, avec sujet, niveau, résultat, limite et fichier. L'état de maturité dépend de la preuve, pas de l'enthousiasme. Une preuve synthétique ne constitue pas un playtest.
- Revue de reprise : un problème vivant, recherche bornée à 20 minutes, dédupliquer et lier, un apprentissage ciblé à la fois. Ne pas retarder une tâche P0 par une recherche ouverte. Préserver les révisions, documenter les défauts et arrêter les pistes sans utilité.

## Comparer sans fausse précision
Intérêt : une décision change un état lisible ; faisable maintenant : test court sans dépendance ; inclusion : liberté de retour et d'abstention ; confiance : niveau de preuve réellement exécuté. Sans playtest, originalité perçue, sentiment de distance, fun et durée restent inconnus.

## Atelier fictif : transporter un sac de farine
Composer relief-oriente + cargaison-choisie + corridor-inspectable + relance-absent. Choisir charge légère/repli ou charge longue/halte, consulter un segment fictif et le financer si le passage est libre ; un joueur absent reprend à l'étape courante. Une remise à zéro destructive, un coût imposé à chaque passage ou une aide révélant un secret rendent la composition inacceptable. Témoin : trajet égal dont le segment ne peut pas être amélioré. Vérifier choix motivé, collisions, retour libre et raison du choix plutôt que vitesse seule. Il ne s'agit pas d'une carte de campagne.

## Décision de prototype
Le banc `ESSAI.md` teste **corridor-inspectable** avec trois cellules inventées : coût, conflit et rejeu. Le résultat motive la poursuite d'un contrat local, pas une pose réelle. Les postes à effets distincts et les preuves concurrentes sont des pistes à comparer dans de futurs essais ciblés, sans validation humaine ni adoption affirmée.

### Mini-matrice appliquée

| Concept | Valeur immédiate | Risque à lever | Prochain prototype borné | Décision |
|---|---|---|---|---|
| Corridor inspectable (#123) | Sécurité de construction et choix de repli | Conflit tardif, rejeu, débit non autorisé | Banc synthétique coût/conflit/rejeu, déjà exécuté | Retenir comme contrat, jamais autoriser la pose seule |
| Poste causal (#120) | Inclusion et rôle réellement distinct | Poste décoratif, dépendance à quatre présents en permanence | Exercice de table fictif à quatre rôles; chacun doit changer un état observable, interruption et repli inclus | Sélectionner quand la géométrie du véhicule est connue |
| Preuves concurrentes (#56) | Déduction et comparaison active | Une lecture suffirait ou le groupe devinerait un code | Deux témoignages inventés, A seul, B seul, A+B ; une hypothèse alternative doit rester possible ; aucune progression | Sélectionner pour la prochaine boucle, prototype distinct du canon |

Ces choix ne sont ni des validations humaines ni des conditions en jeu. Limiter le prochain essai à une seule hypothèse réfutable ; ne pas retarder une tâche P0 si l'essai requiert une nouvelle dépendance.

## Archivage
Chaque modification de fiche augmente son numéro de version et est liée à un commit Git. Un résultat infirmé reste dans le dépôt (rapport de preuve négatif et raison de l'état « écartée » ou « à-retravailler »), jamais remplacé par un faux succès. Les révisions antérieures restent accessibles par l'historique Git ; seules les données non révélatrices sont autorisées. Relecture lors des reprises du mainteneur, avec index régénéré à chaque changement.

## Incrément #305 — transfert et coopération
Trois fiches nouvelles, [comparaison critique](TRANSFERT-COOPERATION.md). Aucune validation humaine ou adoption ; utiliser ces hypothèses comme plan de test quand les stations seront fiables.


## Incrément #383 — ingénierie par usage

Nouvelle fiche non adoptée sur le réemploi volontaire d'un ouvrage pour un besoin ordinaire préexistant. Les essais de laboratoire ne qualifient pas l'utilité humaine ; une construction inutile hors crédit de quête reste facultative ou est retirée du chemin critique. Source primaire Wube, transfert de méthode explicitement inféré, pas de contenu de campagne.


## Benchmark #646 — voyage habitable et quatre postes

[SpaceCraft (Oxilac), benchmark et plan d'expédition Aeronauten](SPACECRAFT-ET-EQUIPAGE.md) : comparaison sourcée, NO-GO adoption directe 26.2/Fabric, principes de logistique, navigation et habitat, trois incréments P1 sans détourner le P0. Les concepts poste-causal et marge-commune restent les références ; aucune nouvelle fonctionnalité déclarée qualifiée sur ce benchmark.

## Piste P0 #407 — quai et amarrage natif

[Amarrer par connecteur natif](AMARRAGE-NATIF.md) : analyse exacte des classes Simulated/Sable déjà installées, critères de contrainte physique et libération, alternative réversible au touchdown non qualifié. Aucun nouveau mod ni essai réel encore.

## Incrément 24/12 — reprise au choix et carnet (#521 / #56)

La fiche `recap-choisi` v4 est enrichie à partir du [journal de développement Mobius Digital](https://www.mobiusdigitalgames.com/news/planet-progress) : le classement d’informations influence leur interprétation. L’adaptation TLC ne crée pas de graphe révélateur : elle distingue reprise pratique, observations consenties et possibilité de nouvelle expédition. Une note physique volontairement copiée ne peut pas être retirée par le logiciel. Réutiliser carnet et partage existants ; aucune preuve humaine ajoutée et aucun essai lancé pendant la pause.

## Incrément 25/12 — préserver le contexte sans bloquer la réparation (#514 / #123)

La fiche `trace-avant-travaux` propose un petit exercice fictif de comparaison entre une note libre et un support vierge avant amélioration volontaire d'un ouvrage. Inspiré de l'approche archéologique présentée par [Jon Ingold à Cambridge](https://www.arch.cam.ac.uk/events/computational-and-digital-archaeology-laboratory-series/playing-archaeologist-turning), le transfert à Minecraft est une hypothèse : préserver ce qui peut être observé, distinguer fait/hypothèse et proposer un autre passage sans récompense de checklist. Utiliser le carnet et la comparaison d'observations existants; aucun nouveau mécanisme adopté, aucun essai lancé. Ne jamais publier les données d'auteur.

## Incrément 25/12 — maintenance choisie et sortie sûre (#120)

La fiche `repli-maintenance` distingue prévention installée, réparation avec ressources effectivement présentes et retrait vers un état sûr. Le [guide officiel de Space Engineers](https://www.spaceengineersgame.com/new-players/services-terminal-guide/) décrit la réparation par service, distincte de la construction manuelle décrite dans la [présentation du jeu](https://www.spaceengineersgame.com/features/). TLC ne reprend ni monnaie, NPC, interface ni casse arbitraire : l'adaptation porte sur la décision avant départ, les moyens physiques réels et une issue sans perte non consentie. Les quatre fonctions restent causales. Aucune adoption, mécanique qualifiée ou durée jouée ajoutée; essais suspendus.

## Incrément 25/12 — souvenir choisi au foyer (#505 / #521)

La fiche `souvenir-expose-choisi` explore un retour volontaire à la base et la décoration par un souvenir non narratif choisi par son propriétaire. [Nintendo](https://www.nintendo.com/jp/ichikara/acbaa/02_en.html) décrit un musée qui expose les contributions dans Animal Crossing: New Horizons; le transfert à TLC reste une hypothèse sans collecte exhaustive, récompense ni musée obligatoire. Un objet placé en jeu est visible à qui accède physiquement au lieu et son retrait ne révoque pas une lecture passée : ne jamais en faire un canal de secrets ou de partage logiciel. Support matériel facultatif, carnet/rattrapage consentis distincts, aucun essai ou adoption.

## Incrément 25/12 — cabine habitable comme halte mobile (#558 / #120 / #339)

La fiche `cabine-halte-mobile` distingue les périodes de travail causal des quatre fonctions et les intervalles réels propices à la préparation ou au repos. L'ancien [billet du studio Unknown Worlds](https://unknownworlds.com/en/news/cyclops-submarine-released) présente le véhicule comme espace de fabrication/réparation éloigné du foyer; ce transfert à TLC reste une hypothèse, sans reprendre le modèle historique d'oxygène ou le véhicule de cette œuvre. Une cabine décorée ne prouve aucune pression, circulation, sécurité, présence ou pilotage. Comparer à une halte au quai uniquement après les qualifications réelles; les activités sont optionnelles et jamais un crédit de poste. Aucun essai ou adoption.

## Incrément 25/12 — un repère à seconde lecture (#56 / #514)

La fiche `repere-a-seconde-lecture` transpose une hypothèse de narration motivée par la curiosité, présentée dans [la conférence de Kelsey Beachum au GDC](https://www.gdcvault.com/play/1027008), en dispositif original : un usage ordinaire vrai, une seconde observation indépendante, une prédiction vérifiable. L’exposition initiale est facultative ; un absent peut reconstruire la démarche sans révélation imposée. L’essai témoin distingue ressemblance, preuve matérielle et explication trop tôt. Aucun contenu de campagne, nouveau registre, adoption ni essai.

## Incrément 25/12 — fonction lisible avant le récit (#56)

La fiche `fonction-lisible` distingue une architecture construite à partir d'usages crédibles d'un décor mystérieux mais arbitraire. Inspiration générale : [Kate Craig et Steve Gaynor, GDC](https://www.gdcvault.com/play/1022112/Level-Design-in-a-Day), recherche et construction de lieux plausibles et rôle de l’environnement dans l’émotion. L’adaptation TLC est une hypothèse originale, sans emprunt d’intrigue, de lieux ou d’objets distinctifs. Le témoin futur oppose lisibilité fonctionnelle et esthétique seule ; l’interprétation du joueur n’est pas une preuve historique. Aucun contenu de campagne, adoption ni essai.

## Incrément 25/12 — prouver le résultat plutôt que recopier un plan (#56 / #123)

La fiche `solution-equivalente` transpose une liberté d'agencement décrite par [Wube, journal de développement Factorio](https://www.factorio.com/blog/post/fff-284), en hypothèse TLC originale : plusieurs moyens matériellement distincts peuvent satisfaire une contrainte réellement observée, sans accepter un résultat injecté, une duplication ou un témoin insuffisant. Les contraintes d'un voyage collectif ou d'un environnement réel restent distinctes. Alternative/repli permis, aucune nouvelle mécanique adoptée ni essai.

## Incrément 25/12 — cuisiner pour se retrouver, pas pour valider (#520/#519)

La fiche `repas-sans-obligation` propose de mettre à profit la cuisson simultanée décrite par [Mojang](https://www.minecraft.net/en-us/article/taking-inventory--campfire) pour laisser émerger une courte rencontre entre joueurs. Pas de buff collectif, récompense, horaire, attribution, protection ou obligation ; chacun continue librement. L’activité est une hypothèse sociale à confronter à la cuisson individuelle habituelle, pas une nouvelle mécanique ni une preuve humaine. Réutiliser la halte et la base construites librement.

## Incrément 25/12 — complexité causale sans précision artificielle (#120/#407)

La fiche `coordination-sans-chronometre` extrapole une recommandation archivée du [guide d’accessibilité Microsoft sur les limites de temps hors mécaniques essentielles](https://learn.microsoft.com/en-us/gaming/accessibility/xbox-accessibility-guidelines/116). Les quatre postes réellement actifs restent exigés pour le premier voyage collectif : on ne remplace ni geste causal ni équipier par une déclaration. En revanche, préparer et franchir un accès réellement qualifié ne devrait pas nécessiter un saut précis ou quatre clics à la même seconde. Attente/repli libre, redépart seulement sous observations et autorité adaptées. Voir [quai candidat](../airship-no-jump-quay-candidate.md), aucun accès ni readiness effectivement prouvé. Aucune adoption, conformité d’accessibilité ou essai revendiqué.

## Incrément 25/12 — l’instrumentation située (#120)

La fiche `instrumentation-situee` s'appuie sur le [moniteur de statut décrit dans la documentation officielle Barotrauma](https://www.barotraumagame.com/wiki/Status_Monitor), dont les informations d'eau proviennent d'un signal du détecteur raccordé (la page signale que les données peuvent être anciennes). L'adaptation TLC est une hypothèse : rendre utile la différence entre un instrument présent et une donnée inconnue, et faire communiquer les fonctions causales plutôt que donner un HUD omniscient. Les candidats de relevé des machines et de mouvement se limitent aux lectures natives exactes ; le contrôle, la présence, la navigation et la qualité vécue demeurent indépendants. Aucun statut ni mesure ne devient une preuve de progression ou une garantie de sécurité. Retenir la variante légère si la provenance n'aide pas la décision. Aucun nouveau test, instrument posé ou adoption.

## Incrément 25/12 — ambiance volontaire au foyer (#515)

La fiche `ambiance-a-la-demande` décline la [chanson pilotée par données et le composant de jukebox introduits par Mojang](https://feedback.minecraft.net/hc/en-us/articles/27547857163917-Minecraft-Java-Edition-1-21-Tricky-Trials) en choix de vie quotidienne : silence par défaut, écouter volontairement, interrompre et laisser les autres activités libres. [Paire de packs d’auteur](../hearth-audio-pair.md) fabriquée, non installée. Une trace de lecture ne prouve ni plaisir, consentement, qualité musicale ni lieu; l'hypothèse est non adoptée et aucun essai exécuté.

## Incrément 25/12 — densité choisie des supports facultatifs (#56)

La fiche `densite-de-supports-choisie` transpose le principe d'évocation présenté par [Daniel Greenberg (GDC 2014)](https://gdcvault.com/play/1020028) à un choix éditorial : un ou deux supports facultatifs si chacun apporte une observation ou un geste distinct, omission si redondance. Ce n'est pas une limite sur les preuves essentielles : toujours préserver leur accessibilité, leur indépendance et les solutions alternatives. Aucune intrigue ou exposition copiée, aucun contenu de campagne publié, aucun essai ou adoption. La qualité d'interprétation restera à confronter à un témoin en jeu.

## Incrément 25/12 — un état, plusieurs voies de perception (#515/#56/#120)

La fiche `signal-sans-modalite-unique` adapte la [recommandation Microsoft XAG 103](https://learn.microsoft.com/en-us/gaming/accessibility/xbox-accessibility-guidelines/103) au contexte de TLC : distinguer une ambiance facultative d'une information indispensable, préserver la même portée et ne jamais confondre deux présentations avec deux preuves. [Planche vectorielle d’auteur et limites](../signal-equivalence-cards.md) : quatre états neutres, forme et texte indépendants des couleurs, sans affirmation de sécurité ou de réception. Aucun canal non visuel ni comportement en jeu qualifié. Aucun concept adopté automatiquement.

## Incrément 25/12 — ravitaillement fractionné et chemin libéré (#123/#120)

La fiche `relais-sans-engorgement` s'appuie sur le [retour de conception de Wube, Factorio FFF #361](https://www.factorio.com/blog/post/fff-361) : limiter l'afflux en fonction de la capacité disponible évite un blocage du réseau. TLC adapte cette idée aux décisions de groupe, sans recopier l'automatisation. [Calcul auteur des vagues #863](../atlas-author-relay-waves.md) sur 250 pièces, 17 lots hypothétiques et deux politiques de tampon, sans capacité, route, stock, retour ou durée réelle établie. Ne pas imposer des rotations si une solution directe est plus plaisante et autorisée. Non adopté, aucun nouvel essai.

## Incrément 29/12 — habitat réaffectable (#558/#512/#520)

La fiche `habitat-refuge-reaffectable` s'appuie sur une [étude de concept NASA (2021)](https://ntrs.nasa.gov/citations/20210020788) qui explore une organisation compartimentée conservant certaines fonctions quand une partie devient indisponible. Le [guide officiel de Space Engineers](https://www.spaceengineersgame.com/new-players/grid-ai-guide/) donne un exemple de comportement de sas lié à son état de pressurisation et aux capacités disponibles. Le transfert proposé à TLC est distinct : à partir d'espaces déjà qualifiés, choisir de poursuivre une activité ailleurs, de la différer ou de quitter librement. L'hypothèse ne définit aucune procédure réelle, aucune pression fictive ni garantie de sécurité ; une pièce de repli n'est pas nécessairement indépendante. La maintenance et la cabine habitable sont des concepts complémentaires, pas des preuves. Ne rien imposer dans une base jouée. Aucun essai ou adoption.

## Incrément 29/12 — assistance sans attente imposée (#512/#517/#120)

La fiche `secours-sans-attente-imposee` transpose un choix social : les [notes historiques de Rare 2.0.14](https://www.seaofthieves.com/de/release-notes/2.0.14) décrivent une attente de secours volontairement contournable, et les [notes 2.6.0](https://www.seaofthieves.com/release-notes/2.6.0) un ajustement pour le jeu solo. Le [guide Microsoft XAG 116 archivé](https://learn.microsoft.com/en-gb/xbox/accessibility/xbox-accessibility-guidelines/116) concerne les limites de temps d'interface hors mécanique essentielle ; il n'interdit pas le danger du jeu. L'adaptation à TLC concerne uniquement le choix d'une aide et sa révocation sans nouvelle attente ni révélation automatique, distincts de l'état réel, du retour natif et de la réussite collective. Ne pas imposer de sauvetage ni modifier les règles de mort, ne pas ajouter de jauge et ne pas simuler un secours quand les moyens manquent. Aucune adoption, qualification ou interaction physique.

## Incrément 30/12 — jardin observé au passage (#513/#520/#521)

La fiche `jardin-par-visite` part des [notes historiques Java de Mojang sur les abeilles](https://www.minecraft.net/en-us/article/buzzy-bees-out-now-in-java) : pollen, cultures et abri dépendent de comportements visibles et de conditions de jeu. Réemployer le jardin générique facultatif et le carnet choisi ; observer un animal réellement présent sans attendre un résultat, noter aussi une non-observation, continuer librement. L’absence de l’animal observé ne prouve ni disparition ni migration ; la croissance aléatoire, la météo, le chargement et les interventions empêchent d’attribuer un rendement à cette visite. Aucun changement de règles, nouvel animal, jauge ou simulation hors ligne. Cette piste non adoptée ne qualifie ni Core moddé ni cycle saisonnier de #513. Aucun essai.

## Incrément 30/12 — compagnon choisi, pas passager imposé (#520/#519)

La fiche `compagnon-au-choix` réemploie le comportement ordinaire décrit par les [présentations officielles Mojang du loup](https://www.minecraft.net/en-us/article/wolf) et du [chat](https://www.minecraft.net/en-us/article/cat) : possibilité de rester assis ou de suivre un propriétaire, et armure de loup. L'adaptation concerne la décision libre de garder un compagnon au foyer ou l'emmener à pied quand cette interaction existe réellement ; le joueur peut ne pas avoir d'animal, aucune progression ni récompense ne dépend de sa présence. Assis ne garantit ni confinement, ni sécurité, ni persistance, ni transport en véhicule. Les qualifications acteur, propriétés, visibilité, mobilité, décharge et persistance restent séparées (#520/#519, audit #756). Aucun spawn, mutation, garde automatique, test ou adoption ajouté.

## Incrément 30/12 — observer sans inventer une migration (#513)

La fiche `tortue-au-passage` distingue continuité observée, rencontres disjointes et non-observation sur une sortie côtière ordinaire. [Mojang](https://www.minecraft.net/en-us/article/turtle) décrit historiquement une tortue évoluant entre eau/terre et la ponte sur sa plage d’origine après reproduction ; cela ne prouve ni migration spontanée ni comportement Core. L’observation est facultative, sans poursuite, manipulation, calendrier ni retour imposé. Témoin : même sortie sans activité. Aucun cycle, modèle, nouvel asset, effet ni qualification réelle ; concept non adopté, #513 reste ouvert.
