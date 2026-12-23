# Laboratoire hors véhicules — météo et visibilité (candidat 0.1)
 
Ce banc est une vraie fonctionnalité de laboratoire : il modifie l'état Vanilla de l'Overworld grâce à des interactions de joueurs authentifiés avec des blocs de couleur. Il n'est ni une image ni une scène de narration. Il ne met en œuvre ni la météo régionale #516, ni des climats procéduraux, ni le brouillard dynamique, ni un shader, ni la prévision météorologique. Ces futures mécaniques doivent avoir leurs propres bancs. Aucun monde de campagne n'entre dans ce banc.

## Parcours prêt à tester une fois qualifié
Le serveur fictif est superflat, en aventure forcée (aucune construction), difficulté paisible, sans apparition naturelle de mobs ni propagation du feu. La base est une salle à toit opaque, trois murs, côté sud ouvert, sept panneaux en blocs de laine. Le côté ouvert conduit sans escalier à un terrain de comparaison et trois cibles contrastées. Aucun portail, piège, eau, véhicule, commande admin, téléportation ou ressource à collecter. Le parcours de retour est le même plan de sol.

Clic droit main principale, sous l'abri, à portée normale :
- Blanc : temps dégagé.
- Bleu : pluie Vanilla.
- Violet : orage Vanilla (tous les joueurs doivent être sous l'abri).
- Jaune : journée.
- Noir : nuit.
- Rouge : réinitialisation locale du banc à ciel clair et midi.
- Vert : lecture de l'état réel après stabilisation (6 secondes, 120 ticks serveur). Le vert ne modifie aucun état.

1. Blanc/jaune, comparez la lecture du panneau vert et les cibles au sud. Sortez jusqu'aux cibles, revenez librement.
2. Bleu, attendez stabilisation. Observez la différence entre le toit et la zone exposée. Un binôme peut rester sous abri et l'autre s'avancer.
3. Revenez tous sous l'abri, violet : observez et écoutez la pluie et le tonnerre depuis la salle. Sortir pendant ce test annule la demande d'orage au prochain tick et ramène la météo vers le clair; cette protection n'est pas une garantie d'invulnérabilité ni d'absence immédiate d'éclair. Aucun test de foudre sur joueur.
4. Noir : comparez les mêmes cibles de nuit. Jaune pour retrouver le jour. Le jour/nuit est indépendant de la sélection météo.
5. Rouge, puis vert après stabilisation, confirmez retour au jour et ciel clair. Le changement de météo est partagé par tous les joueurs du banc; une personne ne peut pas tester la pluie tandis qu'une autre teste un ciel clair dans ce même monde. Une limitation d'une seconde entre commandes évite les collisions triviales, pas un protocole de vote.

Les textures, le ciel, le son réel, la distance de visibilité, la lisibilité et les performances GPU se jugent sur des clients Prism réels, pas dans les logs serveur. Capture facultative comparative des mêmes points de vue; aucune assertion de FPS. Le jeu doit rester contrôlable sans shader. Mobile/Windows, LAN ou autres joueurs ne sont pas déclarés validés.

## Portée et sécurité
Source hardblock ACTIVATION=false. Qualification dans une nouvelle racine et un nouveau monde distincts du jeu/alpha/vehicules, nonce exclusif, profile exact. Pas de publication ni de lancement en l'état. Un futur launcher doit créer un répertoire neuf (et préserver une éventuelle sauvegarde antérieure), imposer les propriétés ci-dessous et prouver le même chemin fermé d'abord. Pas de réutilisation d'ancienne campagne ou de mutation d'un monde existant, dossier hôte sans lien, copie séparée, aucune donnée joueur réutilisée.
- Minecraft 1.21.1 / NeoForge 21.1.268. Propriétés de serveur: seed 5162026; niveau FLAT standard vanilla avec deux couches de terre (sol grass y=-61), niveau fictif tlc-weather-lab-<nonce 32 hex>; générateur de plaines. Racine exacte cwd. Le constructeur vérifie toute la zone d'air et le sol avant écriture, zéro entité/BE, chunks déjà présents, aucune charge forcée. Préflight terrain complet avant toute écriture, marqueur d’essai exclusif fsync avant pose; échec partiel refuse toute reprise aveugle. Marqueurs d’essai et de réussite liés au mode et nonce, racine déjà absolue/canonique, lecture native stable sans alias/lien. Le guard de compte de liens Linux refuse les plateformes non prises en charge (processus Linux Docker attendu); la propriété exclusive et l’identité complète du monde restent à attester par le futur hôte. Timeout hébergeur et arrêt propre restent obligatoires.
- Mode smoke: boucle locale 127.0.0.1:0, whitelist/secure-profile/online-mode actifs, whitelist vide, aucun OP, aucun RCON/query/status/JMX. Mode joueur: port de travail 25586 à confirmer, localhost seul, whitelist réelle 1–4 comptes Java, jamais d'OP. Aucune exposition LAN implicite.
- Le serveur ne change pas la météo d'une dimension autre que son Overworld de laboratoire. Puisque vanilla applique pluie/temps au monde entier, il ne convient pas à une zone régionale dans une partie normale. Jour et météo autonomes gelés volontairement pour les comparaisons. Une reprise redémarre délibérément au clair/midi, sans modifier la construction. Le panneau rouge ne réinitialise pas le fichier monde, inventaire ni entités.
- Acteur serveur réel, FakePlayer exclu, identité et listener acceptant exacts, vérification continue authentification/secure profile/whitelist, aucun OP, Adventure, vivant, non-spectateur, même niveau ; clic réel, bloc exact, main principale, AABB abri, distance bornée. Aucun acteur de test ne peut faire passer le oracle de joueur. Aucune commande client ni événement artificiel.
- Les contrôles utilisent ServerLevel.setWeatherParameters et setDayTime réels, pas une couche d'affichage. Lecture des booléens vanilla pluie/orage, interpolation (>0.95 active, <0.05 inactive), heure, canSeeSky et isRainingAt sous abri et au dehors. Les mesures de luminosité bloc ne prouvent pas le rendu des shaders; mesure client séparée.

## Critères et étapes
A. Compilation avec les dépendances NeoForge exactes et tests de géométrie; actuellement source-only.
B. Un lancement hébergé isolé, sans réseau après précharge, aucune authentification joueur et aucun port publié : six transitions RESET, RAIN, STORM, NIGHT, CLEAR, RESET, une lecture réelle après 120 ticks chacune. Ordre exact des six marqueurs, source/fixture intactes, zéro acteurs et tickets forcés; le smoke demande son propre arrêt propre après le dernier RESET vérifié. État de toit/murs/blocs exact et périmètre hôte relus en continu; divergence demande ciel clair et arrêt propre de cette instance isolée. L’arrêt/save/exit et absence de processus résiduel doivent être vérifiés indépendamment par l’hôte. Ce smoke n'est pas un test de clic ni de rendu.
C. Ensuite seulement qualifier sur le chemin du futur launcher : même état, vraie fermeture, réouverture au clair/midi; publier le candidat isolé sans secrets, logs bruts, jars tiers, ni données d'une sauvegarde joueur. Vérifier la négociation du mod serveur/Prism ; si le client requiert le JAR interne, il doit être exactement épinglé, aucune fonction active côté client. 
D. Deux vrais clients à terme : un contrôle, un observateur, refus d'orage si l'autre est dehors, arrêt du mode orage si un acteur s'éloigne, lecture verte cohérente, retour. Vérifier refus d'une interaction hors rayon/hors dimension/hors compte autorisé, puis reconnecter. Conduite réelle du test, graphismes et qualité humaine restent conditionnels. 
E. Météo régionale #516 et autres systèmes ne sont pas couverts par ce banc vanilla. Il fournit une base réutilisable de contrôle, lecture native, mesure perceptuelle, et reset sûr pour d'autres fonctionnalités hors véhicules.
