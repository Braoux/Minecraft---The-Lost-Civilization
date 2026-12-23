# Tableau de qualification du laboratoire — 23 décembre 2026

**Huit paquets préqualifiés remis, zéro essai humain nouveau.** Ce tableau ne change ni les statuts du catalogue ni les critères d'adoption. Il permet de choisir les essais à faire sur un banc préconstruit, ou d'identifier le banc qui manque. Ne tester aucun monde de campagne. [Données et liens](qualification-matrix.json).

## Un seul écran de travail (aucune activation automatique)

Sélecteur local : ouvrir le dossier du ZIP exact, comparer le SHA-256, choisir « Pack Prism » et « Copier adresse », puis démarrer/arrêter à la demande. Le sélecteur 0.1.1 connaît sept profils historique ; sous-marin à sélectionner via sa propre commande jusqu'à version du sélecteur incluant huit profils. Windows, Docker Desktop Linux Engine 28+, Python 3, Java 21 et Prism. Un labo à la fois sur un PC modeste. Adresse de chacun : **127.0.0.1**. Importer le pack indiqué, jamais fusionner les profils. Les pseudos sont demandés localement, pas de mot de passe ni accès admin. Lire le guide exact ; attendre la confirmation du lanceur. Aucun test utilisateur n'est enregistré automatiquement.

| Banc | Port | Action à essayer dans l'ordre | Remise à zéro / retour |
|---|---:|---|---|
| Create 0.1.1 | 25576 | Dalle or → observer roue et transmission → levier arrêt/reprise → deux dalles. | Dalle rouge reset / dorée hub ; arrêt conserve volume. |
| Wagonnet Vanilla | 25577 | Hub → levier → vrai trajet → arrêt complet → descendre. | Reset en place depuis pad puis retour hub ; refus occupé/hors pad à observer. |
| Bateau | 25578 | Quai → moteur initialement éteint → commandes natives séparées → petit aller/virage/arrêt → retour. | Tous à pied au quai et moteur éteint ; panneau demande arrêt, puis Start nouvelle copie. |
| Sol | 25579 | Frein serré → charbon → direction et avance courte → arrêt → retour au quai. | Double clic accroupi authentifié, tous au quai immobiles ; arrêt puis relance nouvelle copie. V2 auto-reset non livrée. |
| Train Create | 25580 | Train stationné → commandes natives → deuxième gare → arrêt → autre poste pour retour. | Stop/Start, nouvelle copie. Pas de reset en jeu. |
| Vol civil | 25581 | Biplan/dirigeable stock → Options > Contrôles → vol prudent → atterrissage dans le banc. | Stop/Start, nouvelle copie. Ne pas quitter en altitude. |
| Sous-marin | 25583 | Bassin → vérifier commandes et interverrouillages séparément → essai prudent de retour si maîtrisable. | Stop/Start, nouvelle copie. Ne pas provoquer une panne, ni poursuivre si retour impossible. |
| Équipage train | 25584 | Solo : conducteur B/C, ingénieur charbon, navigateur gare, fret un lingot déposé à l'arrêt, retour A. | Stop/Start, nouvelle copie. Quatre gestes solo ne valident pas quatre personnes. |

**Le sol, le bateau, le sous-marin, les deux trains et le vol sont des préqualifications : les mouvements et commandes authentifiés restent à constater.** Les tests serveur exacts sont référencés par station dans la matrice JSON. Ne pas assimiler 21 observations stationnaires à une navigation, 17 383 eaux stockées à une plongée, un stock de carburant à un trajet ou un client connecté à un équipage. Sur le train Create, le charbon est un bonus natif et non une condition absolue de mouvement.

Après chaque essai : enregistrer version exacte/empreinte (pas de données d'identité), station, nombre de vrais clients, lancement/connexion/interaction/retour/reset chacun OK/KO/non essayé, observation courte et étape en échec. Aucun fichier .env, identifiant, adresse de pair, mot de passe, contenu de conversation ou sauvegarde personnelle. Un refus est un résultat, pas un échec de l'utilisateur. En cas de KO, arrêter proprement, ne rien supprimer, conserver le monde et traiter le défaut séparément. Pas de test de collision destructif.

## Couverture des tickets encore ouverts

- #4/#32 : socle et mécanique Create déjà éprouvés. Tous les bancs permettent de commencer les gestes locaux ; authentification client Windows, coactivité réelle, passage de chunks, passagers, sauvegarde jouée conservée et endurance restent à qualifier. Les resets des bancs à nouvelles générations **ne sont pas** une preuve de reprise d'une partie jouée. Préparer au besoin un banc endurance et une reprise dédiée. Rendu / GTX 1660 Ti : observer les deux profils Core et naval séparément, sans imposer de shaders. Aucun benchmark FPS mesuré aujourd'hui.
- #284 : Create 0.1.1 est le correctif Windows à réessayer et non la version initiale refusée. Rotation/arrêt/reprise et smoke exact déjà prouvés côté serveur. Les deux dalles, le geste et la cible <2 min restent humains.
- #318/#289/#290/#294/#415 : commencer maintenant dans les bancs exacts. La station rail propose le vrai reset et hub ; les autres limites de reset et les tests non couverts sont précis dans le JSON. Piste variée, pannes, aiguillages et trajet sous-marin intégral non qualifiés ; compléter les fixtures plutôt que demander au joueur de construire.
- #120 : train d'équipage fournit quatre gestes réels à essayer successivement. Un vrai test à quatre exige quatre clients authentifiés sur réseau autorisé, quatre fonctions actives et retour ; pas un protocole actuellement disponible sur plusieurs PC. Les postes des autres familles et l'espace ont encore leurs bancs à construire.
- #351/#356 : **pas de LAN testable par joueur actuellement**. Prototype hôte/relai verrouillé ; aucune écoute ni règle réseau activée. Créer d'abord un profil laboratoire séparé avec observation Windows/Docker en lecture seule, test du délai 2,5 s et fermeture en cas de drift, puis deux clients authentifiés seulement après validation et autorisation réseau appropriées. Ne pas détourner le port alpha ni utiliser une sauvegarde de campagne. Retour loopback sans réinitialiser ce nouveau banc. Pas de port ouvert pour ce rapport.
- #32 progression : manque un banc autonome générique sans spoilers pour tester état partagé, absence puis retour, copie restaurée et aucun verrou de recettes. Automatisation + vrais participants distincts. #282 : les profils restent séparés ; le sélecteur n'est pas un hub en jeu. Espace, pannes/variantes et certains resets doivent encore être rendus accessibles depuis de vraies stations.

Les nouvelles preuves humaines doivent rester distinctes du smoke serveur et du résultat des tests d'intégrité du présent tableau.
