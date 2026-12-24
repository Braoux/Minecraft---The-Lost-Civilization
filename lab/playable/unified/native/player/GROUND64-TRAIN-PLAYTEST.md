# Playtest ciblé TLC : voiture 64 RPM + train habitable (10–12 min)

**À lancer uniquement sur invitation après validation du paquet joueur privé.**
Aucun nouveau profil Prism, aucune commande administrateur, aucun reset,
aucun avion. Le laboratoire doit utiliser une carte commune neuve, distincte
des sauvegardes déjà jouées.

## Avant la session (équipe TLC, pas le joueur)

- Archive schema5 réelle : run 51605554455, SHA256
  `af993b2c8a2cd8c7a2d05ae11ec18f69757cf56d7140c55ab77765198df741b3`,
  preuve `317532bdbe473a2fd0d2762785aaee9c52d9968f4464ec03e9eb1dd894482ecd`.
  11 stocks/210 chunks, 27 points d'accès/retour, trois corps Sable,
  troisième cold réel, importeur strict. Ne pas réutiliser l'archive
  schema4 32 RPM ni le volume 0.1 déjà joué.
- Le serveur fermé peut atteindre **WAITING** sans acteur : cela n'est
  ni READY, ni connexion client, ni conduite. Exiger le host schema5
  revu, Mixin exact transformé, source/autorisation de chaque interaction
  et liaison propriétaire/whitelist, READY réel, transport local prêt et
  profil client exact. READY annonce initialement Create/wagon, pas la
  qualification de la voiture/train. Exiger également les deux bancs
  annoncés « consultables » et les contrôles effectivement autorisés.
- Les sources stock64 ont leurs verrous de conduite, menu, sortie, paquet
  de direction et paquet train séparés à false. Le correctif séparé
  de politique moteur lit seulement LIT réel et régime native32→64 avant
  desserrage du frein; intégrer/revoir et compiler avant le test. Ne pas
  confondre compilation, WAITING isolé et réussite avec acteur. Ce
  protocole ne modifie aucun verrou et n'autorise aucun bypass.
- F réel 51602322292 : 4,44 blocs/s en ligne droite contre 2,20 auparavant,
  4,96 au pic, deux sens de lacet et arrêt natif. Capacité moteur exactement
  égale à la charge (2048/2048) : **aucune marge**. Cela ne qualifie ni
  remorque, pente, charge supplémentaire, choc contre une clôture,
  passagers ni vitesse ressentie. Un seul opérateur, banc plat, un charbon,
  courtes manœuvres, freinage anticipé. Conduite et retour à pied réels
  restent à observer.

## Instructions à donner seulement lorsque le paquet est prêt

**1. Démarrage (1–2 min).** Lance le laboratoire indiqué, garde la même
instance Prism et attends l'adresse locale affichée par le lanceur. Ne
te connecte pas pendant WAITING. Au hub, « Sol individuel » et « Train
Create » doivent apparaître dans les bancs consultables. Mains vides :
place-toi sur la dalle du banc choisi et fais un clic droit au centre,
sans t'accroupir. Si elle refuse, note le message et ne force rien.

**2. Voiture (3 min).** Vérifie que le frein est serré. Prends **un seul
charbon** dans le coffre, fais un clic droit avec lui sur le moteur blanc
(surélevé d'un bloc dans la version 64), puis garde les mains vides.
Attends l'allumage et la rotation mécanique, monte sur le siège blanc par
clic droit; ne desserre pas encore le frein si le moteur ne tourne pas.
Le levier derrière le siège commande le frein; le volant devant le siège
commande la direction. Les deux petits composants de part et d'autre du
volant sont les comparateurs/liens, pas des boutons de conduite.

- Desserre le frein, garde le volant centré, observe l'accélération
  pendant 1–2 secondes (avance-t-elle bien dans le sens du nez ?).
  Resserre le frein dès le premier doute, et avant toute clôture.
- Si l'espace libre suffit, desserre à nouveau, clic droit sur le volant,
  déplace la souris doucement vers la gauche puis vers la droite. Vérifie
  séparément le volant, les roues avant et le changement réel de trajectoire.
  Ne donne pas de grand angle. Ramène **volontairement** le volant au centre
  avant de quitter son contrôle; le simple relâchement ne garantit pas
  l'angle zéro. Le véhicule doit alors aller droit dans son nouveau cap.
- Resserre le frein et attends l'arrêt complet (pas de glissement).
  Si le levier refuse, ne quitte pas le véhicule en marche : signale
  immédiatement le blocage, puis termine la session par l'arrêt du lanceur.
  Si l'arrêt est réel, descends normalement, rejoins à pied la dalle
  « Retour » indiquée dans le chat et clic droit au centre, mains vides.
  Pas de reset ni deuxième charbon. Ne cherche pas à faire le tour complet.

**3. Train habitable (4–5 min).** Depuis le hub choisis « Train Create »
(et non « Train équipage »). Monte à pied par l'ouverture latérale du
wagon à l'arrêt, gare A; reste **debout**, pas sur un siège.
Dans le wagon, ouvre le tonneau du planning, prends le planning déjà
préparé; donne-le par clic droit au conducteur blaze, sans poste de
commande manuel actif. Le train attend 20 s à A, roule vers B, attend
20 s, revient A et se termine après 10 s. Profite du trajet pour :

- Marcher quatre blocs dans le couloir vers l'autre extrémité et revenir,
  **pendant** le déplacement. Note si le sol t'emporte normalement, si
  tu glisses, saccades ou tombes.
- Pendant qu'il roule, ouvrir le tonneau des provisions et déplacer un
  objet vers l'inventaire puis le remettre; fermer le menu. Vérifie que
  rien n'est perdu/dupliqué. Aucun ajout de matériel ni sortie en marche.
- À A, planning terminé et train arrêté, clic droit mains vides sur le
  conducteur pour retirer le planning, le remettre dans son tonneau.
  Descendre à pied, rejoindre la dalle « Retour », clic droit mains vides.
  Si le planning refuse, ne pas forcer : noter « trajet non testé ».
  Si tu es à deux, il est possible de remplacer le planning par le
  pilotage manuel Create : un pilote aux commandes, l'autre marche et
  ouvre le tonneau pendant le mouvement, retour A à l'arrêt. Pas besoin
  de faire les deux aujourd'hui.

**4. Arrêt et envoi (1 min).** Quitte Minecraft après retour au hub,
utilise l'arrêt normal du lanceur (pas de fermeture forcée de Docker).
Envoie le fichier JSON exact que le lanceur affiche sous « Rapport ».
Le chemin prévu et déjà codé côté lanceur générique est
`rapports/tlc-session-<session>.json` dans le dossier du laboratoire;
côté propriétaire `/data/native-session-reports/tlc-session-<session>.json`.
Le transfert Windows de ce nouveau paquet stock64 doit être confirmé
avant la remise. Si le rapport est absent, dis-le simplement; ne cherche
pas des logs ou un monde à fournir. Aucun envoi automatique.

Réponds au petit bilan (oui/non/non essayé, et une phrase si utile) :

- Voiture : avance dans le bon sens ? roues tournent à gauche et à
  droite ? véhicule suit les deux virages ? recentrage stable ?
  vitesse trop lente / bonne / trop rapide ? freinage complet ?
- Train : trajet A–B–A ? marche libre en roulant ? tonneau accessible en
  mouvement ? objet remis sans perte/duplication ? glissement ou saccades ?
  seul avec planning / deux joueurs avec pilote ?
- Fluidité ressentie et incident éventuel, sans identifiant personnel.

## Réception du compte rendu (équipe TLC)

1. Lier le JSON au paquet exact schema5, session attendue et monde du
   propriétaire : fichier unique, régulier, ≤2 Mio, UTF-8/JSON strict,
   pas de clés dupliquées, UUID de session/monde cohérents, SHA profil
   exact, `release_ready=false`. Ne pas demander d'autres fichiers.
2. Journal natif agrégé : `schema=1`, `journal_kind=unified_native_player_host`
   si disponible, `scope=supplied_session_observations_not_release_qualification`.
   Vérifier `complete`/raison/ordre UTC et état terminal; arrêt
   propriétaire propre se vérifie séparément, pas par le seul rapport.
   `native_session_report_unavailable`, journal manquant/invalide,
   absence ou interruption restent une indisponibilité, pas une réussite.
3. Lire uniquement `ground` et `train` → `server_observation.checks.enter`
   et `return` (toutes tentatives, y compris blocked/fail; ne pas cacher
   un échec avec une reprise). Ce contrat journalise **les transferts,
   pas le pilotage, l'angle, la vitesse, le tonneau, le mouvement ferroviaire
   ni le ressenti**. La méthode native diagnostic de direction n'est pas
   actuellement alimentée dans ce journal. Ne pas fabriquer ni injecter
   ces mesures, ni interpréter `observed_pass` comme ticket validé.
4. Reporter séparément : preuves fermées (F/schema5/train), observations
   natives des entrées/retours et déclarations humaines du questionnaire.
   Direction visuelle sans rotation réelle des roues/trajectoire = non
   satisfaisant; vitesse appréciée uniquement par le joueur; freinage,
   marche/tonneau doivent réellement être essayés. Tout non essayé reste
   ouvert; toute fuite du volume, défaut de rapport ou risque de
   sauvegarde bloque la prochaine remise. Pas d'essai aérien tant que
   sa qualification et son paquet joueur ne sont pas joints.
