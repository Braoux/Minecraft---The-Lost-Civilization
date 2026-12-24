# TLC — Laboratoire unifié 0.1.0 | Préqualification

**Une instance Prism Launcher, un seul serveur local et une seule sauvegarde.**
Cette archive ne constitue pas une version finale : les objets des dix stations ci-dessous ont été semés et contrôlés sur le serveur natif fermé (run GitHub 51569626177, démarrage puis relecture à froid). Le chemin de lancement local, la navigation et la connexion de joueurs restent à qualifier. Les essais sont manuels ; un succès déclaré ne certifie pas un système complet.

## Démarrage (Windows)

1. Décompresser la totalité de l'archive dans un dossier vide ; ouvrir Docker Desktop (conteneurs Linux). Java 21 est fourni dans l'image Docker. Prévoir une connexion Internet, de l'espace disque et une mémoire suffisante : serveur jusqu'à 4 Gio, client Prism séparé (6–8 Gio si la RAM le permet).
2. Dans Prism Launcher : Ajouter une instance → Importer → sélectionner **TLC-Lab-Unifie.mrpack**. Ne pas réutiliser/remplacer les mods des anciennes instances. Cette nouvelle instance unique sert aux dix stations. Minecraft 1.21.1 / NeoForge 21.1.268. Utiliser un vrai compte Java.
3. Double-cliquer sur **DEMARRER.bat**, lire et accepter explicitement l'EULA, saisir son pseudo Minecraft (défaut : braucks). Le premier démarrage télécharge les versions épinglées, compile le générateur et crée une nouvelle carte dans un volume Docker dédié. Il peut prendre plusieurs minutes. Les autres laboratoires et la campagne ne sont pas modifiés.
4. Attendre le message de disponibilité et la confirmation de whitelist. Lancer l'instance Prism, répondre aux écrans de sécurité/paramétrage des mods si présents. Se connecter en multijoueur à **localhost:25565**.
5. Le serveur est volontairement accessible uniquement depuis ce PC. Jusqu'à quatre comptes autorisés par liste blanche ; une session réseau avec d'autres machines demande un changement explicite de configuration. Le mode créatif facilite les tests. Aucun OP n'est créé automatiquement. Pour des commandes admin, utiliser la console serveur locale, ou y taper par exemple `op braucks` si vous le souhaitez.

Si un ancien serveur occupe le port 25565, arrêter cet ancien serveur depuis son propre lanceur avant de reprendre. Le lancement ne supprime pas les anciens conteneurs ni les anciens volumes.

## Menu et stations

À l'entrée, le menu de chat propose les stations installées. Pour le rouvrir : `/trigger tlc_menu`. Cliquez sur une destination, ou tapez `/trigger tlc_station set N`. Pour retourner au hub, cliquez sur Retour ou utilisez `/trigger tlc_station set 100`. Quittez votre véhicule avant tout déplacement, y compris les véhicules moddés. Le transport des véhicules n'est pas implémenté par le menu. Restez sur les plateformes ; la carte est plate et plusieurs stations sont en hauteur.

| N | Station | Essai proposé |
|---|---|---|
| 1 | Atelier Create | Observer puis actionner la transmission, arrêt/marche et rotation. |
| 2 | Wagon Vanilla | Monter dans le wagon, actionner le rail alimenté, observer le trajet. |
| 3 | Sol individuel | Prendre en main le véhicule déjà assemblé, direction, accélération/frein. |
| 5 | Train Create | Tester les commandes natives, les deux sièges et le déplacement entre gares. |
| 6 | Train équipage | Tester les 4 sièges, commandes et stock de fret. |
| 7 | Bateau | Tester les trois sièges et le moteur, après consultation des panneaux du quai. |
| 9 | Vol civil | Biplan et dirigeable, carburant et commandes natives. |
| 10 | Espace | Fusée et rampe Ad Astra : lancement, arrivée et exploration spatiale à essayer. Ce n'est pas encore une base orbitale jouable certifiée. |
| 12 | Découverte | Objets de découverte et repères : fixture neutre, aucun système de quête validé. |
| 13 | Foyer/animaux | Refuge, inventaires, apprivoisement du chien/chat, cuisine et couchage. |

**Non installés dans le monde unifié** : sol collectif, sous-marin, ingénierie/logistique dédiée, météo dédiée, rôles, maître du jeu, station de persistance, audio/radio, environnement. Ils sont réservés et inaccessibles via le menu. Deep Seas est dans le profil mais pas de sous-marin préparé dans cette carte. La sauvegarde du monde fonctionne indépendamment du futur banc dédié à la persistance.

Les stations sont des objets natifs préparés, pas des scénarios finis. Le mode créatif et les règles globales (pas d'apparition naturelle des mobs, pas de propagation du feu) sont propres au laboratoire. Les véhicules ne se réinitialisent pas automatiquement.

## Rapport à la fin

Après chaque essai, cliquez sur Réussi / Échec / Bloqué dans le chat, ou utilisez :
- `/trigger tlc_result set 1` : réussi
- `/trigger tlc_result set 2` : échec
- `/trigger tlc_result set 3` : bloqué

Les compteurs agrègent les visites et les résultats déclarés pour la dernière station choisie. Plusieurs observations sont possibles. Pas de journal de conduite détaillé ni de validation automatique.

Pour une **fin propre**, tapez `stop` dans la fenêtre serveur ou ouvrez **ARRETER.bat**. Laissez le lanceur terminer : il copie alors le rapport JSON dans `rapports/session-AAAAMMJJ-HHMMSS.json`. Envoyez ce fichier avec vos remarques et captures au projet. Ne fermez pas Docker brutalement : un crash peut empêcher la collecte finale. La carte est conservée pour la prochaine session. Les scores de session sont remis à zéro au prochain démarrage ; les blocs, inventaires, joueurs et véhicules persistent.

## Versions et limites

- JAR tiers non redistribués : téléchargements depuis les sources épinglées, hashes vérifiés ; le .mrpack n'inclut que l'index.
- Source amont : ee496cf31c266628099691e324d90650a2ab28f4. Preuve native 51569626177. Dernier smoke client 51570742112 arrêté pour taille excessive du journal, pas de validation du client en jeu.
- Le serveur de génération n'accepte aucun joueur et n'a aucun accès réseau. Son mod de preuve n'est jamais installé dans le serveur de jeu.
- Le lancement local et la lecture du rapport en jeu doivent encore être confirmés sur Windows/Prism. Si cela échoue, conserver le message de la console, les logs client Prism et le rapport éventuel ; ne pas effacer le volume.
