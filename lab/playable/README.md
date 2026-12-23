# Premier laboratoire jouable — Core et transmission Create

**Candidat en qualification, ne pas lancer les essais joueur avant publication d'une preuve positive.**

Ce répertoire fournit une instance séparée du jeu, jetable et sans spoilers : hub, transmission Create préassemblée (roue à eau, arbres, deux engrenages et embrayage), retour et remise en état par dalles. Les autres stations sont suivies dans le [catalogue](CATALOG.md), pas présentées comme prêtes.

## Utilisation prévue après qualification

Pré-requis : Docker Desktop/Engine local 28+, Python 3, Prism Launcher et Java 21. Le laboratoire ne publie qu'un port loopback lors de l'ouverture joueur (127.0.0.1:25576). Les données ne sont ni partagées avec le Core historique ni la campagne. Aucun JAR tiers redistribué. Ne pas lancer Compose directement : le contrôleur vérifie les protections et l'état mécanique avant toute ouverture.

Premier lancement, dans la version indiquée par la livraison : double-cliquer sur `lab/playable/Lancer-labo.cmd` sous Windows (le pseudo Java est demandé une seule fois). Ce raccourci appelle le contrôleur sans commandes utilisateur. `Arreter-labo.cmd` arrête le laboratoire et conserve ses données. Alternative en ligne de commande :

```powershell
python lab/playable/lab.py start --whitelist PseudoMinecraft
```

Le contrôleur crée le pack référence, configure une identité locale et un secret RCON dans un fichier ignoré, démarre un serveur fermé, installe la station, vérifie la transmission et le reset, arrête puis ouvre le même laboratoire si les preuves réussissent. En cas d'échec, il arrête le laboratoire et conserve le volume ; ne pas effacer les sauvegardes. Une fois le serveur autorisé, importer `dist/tlc-lab-core.mrpack` dans une instance Prism dédiée, Java 21, et se connecter au port indiqué.

Les lancements suivants ne redemandent pas le pseudo : `python lab/playable/lab.py start`. `status`, `reset` et `stop` ne recréent pas l'instance. Le mode `smoke --ci` est réservé au banc hébergé et à la branche de qualification exacte, jamais à un joueur.

### Station create-transmission-v1

Une fois **annoncée prête**, entrer par la dalle dorée du hub, observer la roue, actionner le levier pour arrêter puis rétablir la transmission (l'amont doit rester actif), reset par la dalle rouge puis retour par la dalle dorée. La géométrie, les mouvements, les commandes de joueur et la reproductibilité ne sont pas prouvés par la seule présence des fichiers.

Les opérations de laboratoire (téléportations, reset, permissions, datapack) sont dédiées à ce monde. Aucun accès du joueur avant réussite des garde-fous du contrôleur. Toute anomalie est à noter selon [le protocole](CATALOG.md), sans correction manuelle des blocs ou serveurs.
