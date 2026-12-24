# TLC #546 — Adaptateur local de transport (candidat verrouillé par intégration)

Le chemin #589 expose actuellement le serveur Java sur toutes les interfaces
internes Docker. Le futur hôte natif impose au contraire un vrai bind IPv4 à
127.0.0.1. Publier directement ce port Docker ne peut pas atteindre la boucle
locale du conteneur. Ce candidat sépare les deux sockets :

```
Prism → Windows 127.0.0.1:25565
      → publication Docker 127.0.0.1:25565:25566/tcp
      → adresse IPv4 exacte de eth0 du seul conteneur du bridge :25566
      → relais TCP borné
      → Java 127.0.0.1:25565 (même conteneur)
```

Aucun port Java directement publié; aucun bind wildcard, IPv6 public,
réseau hôte, tunnel externe ou Docker socket. Aucun mot de passe, pseudo,
contenu TCP, IP de pair ou journal brut enregistré ou imprimé par le relais.
Le pare-feu/transport ne se substitue jamais à l'authentification Minecraft :
les mêmes propriétés `online-mode=true`, `enforce-secure-profile=true`,
`enforce-whitelist=true`, quatre joueurs au maximum, liste blanche exacte
et zéro OP restent exigées par l'hôte natif. Le relais TCP ne modifie aucun
octet ni le protocole et ne lit aucune identité.

## Contrat Docker à intégrer (non exécuté)

- Seulement Docker Desktop Linux / contexte Windows local npipe. Exiger Engine
  stable >=28.0.0. Les versions antérieures ont un défaut documenté où des
  machines du même segment L2 peuvent accéder aux ports publiés en localhost.
  Refs officielles : https://docs.docker.com/engine/network/port-publishing/
  et https://docs.docker.com/engine/network/drivers/bridge/.
- Le lanceur crée une nouvelle session synthétique aléatoire 32 hex caractères,
  un réseau bridge dédié et un conteneur appartenant à cette même session.
  Ne pas réutiliser un bridge préexistant ou arrêter/supprimer d'autres
  conteneurs. Exemple **illustratif** des options à transmettre au futur
  lanceur propriétaire (les variables sont établies par lui, pas par le joueur) :

  ```powershell
  docker network create --driver bridge --ipv4=true --ipv6=false `
    --opt com.docker.network.bridge.enable_icc=false `
    --opt com.docker.network.bridge.gateway_mode_ipv4=nat `
    --opt com.docker.network.bridge.host_binding_ipv4=127.0.0.1 `
    --opt com.docker.network.bridge.enable_ip_masquerade=true `
    --label "org.tlc.transport.session=$Session" "tlc-unified-net-$Session"
  # docker create : conserver l'image/l'entrée du futur lanceur natif et ses
  # arguments vérifiés, ajouter exactement ces options :
  # --network <id-du-bridge> --label org.tlc.transport.session=<session>
  # --publish 127.0.0.1:25565:25566/tcp
  # --user 10000:10000 --cap-drop ALL --security-opt no-new-privileges
  # --log-driver json-file --log-opt max-size=1m --log-opt max-file=1
  # --mount type=volume,source=<volume-natif-possédé>,target=/data
  ```

  Réseau non internal car l'authentification Java réelle nécessite notamment
  les services de session externes. Pas de `trusted_host_interfaces`, pas de
  nat-unprotected ni de routage direct autorisé intentionnellement. Ne jamais
  activer un runner ou daemon sur le réseau du joueur. Aucun changement de
  configuration du daemon n'est demandé.

- Avant l'ouverture du relais, le **futur lanceur natif** doit vérifier le
  profil exact, le monde, le serveur Java et l'état `TLC_NATIVE_PLAYER_READY`.
  La JVM reste `server-ip=127.0.0.1`, `server-port=25565`; envisager et
  qualifier explicitement `-Djava.net.preferIPv4Stack=true` pour garantir
  l'écoute IPv4 stricte, sans assouplissement si le noyau expose un socket
  différent. Le relais vérifie effectivement `/proc/net/tcp` et
  `/proc/net/tcp6` : un seul listener de port 25565, en IPv4 sur
  127.0.0.1, aucune autre adresse.
- Intégrer `relay.py` dans le manifeste source du lanceur natif à
  `lab/playable/unified/player/transport/relay.py` et
  `Transport.ps1` dans le paquet Windows avec son empreinte. Ne pas
  modifier les pins existants ou lancer l'ancien #589 avec ce candidat seul.
  Le lanceur transmet les identifiants Docker réels (64 hex chacun) et le
  SessionId 32 hex au contrôleur Windows. Le contrôleur épingle le contexte
  local, refuse environnement de contexte/host distant, vérifie réseau, label,
  un seul pair, endpoint/IP/gateway, capacités Linux, utilisateur non-root,
  montage unique volume /data, publication config/effective exacte, et
  écoute Windows effective exclusivement 127.0.0.1 (Get-NetTCPConnection).
  Il vérifie également le logging Docker par conteneur, exactement
  `json-file` avec `max-size=1m` et `max-file=1`, aucune option
  supplémentaire. Il n'affiche aucun inspect brut. Le port local ne doit pas déjà être occupé.
  Ce choix s'appuie sur le véritable bridge et passage loopback avec arrêt
  explicite du [run Linux synthétique 51589385824](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51589385824),
  pas sur une inférence depuis un test pur. L'expiration du bail a ensuite
  été réellement vérifiée sur runner frais, passage loopback et nettoyage
  détenu réussis ([run 51590669825](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51590669825)).
  Ce sont deux preuves synthétiques Linux Docker; Windows/Prism/Java
  authentifié restent distincts et non équivalents. Ne pas modifier le daemon pour remplacer
  une configuration non conforme, ne jamais collecter les logs bruts.
  Voir [options Docker json-file](https://docs.docker.com/engine/logging/drivers/json-file/).
- Le contrôleur ne lance le relais qu'après ces vérifications, par
  `docker exec -i` à UID 10000, et lui accorde des baux de 12 secondes
  renouvelés après chaque vérification (cycle de deux secondes plus appels
  Docker). Le relais contrôle aussi sa propre interface et route par défaut,
  vérifie l'écoute Java et lie exclusivement eth0 exact. Il accepte uniquement
  la source IPv4 correspondant au gateway contrôlé; toute source routée
  différente est refusée. Le code ne prétend pas garantir que Docker Desktop
  utilise réellement cette source : si le proxy se présente autrement, refuse
  les connexions et examiner la cause, jamais élargir le bind automatiquement.
  Si latence CLI, changement de réseau, second pair, contrôleur perdu/tué,
  EOF ou défaut de vérification, arrêter le relais, pas la sauvegarde.
- Limites : 8 sockets clientes simultanées maximum, backlog 8, tampon
  applicatif 64 Kio par lecture/envoi, connexion amont 2 s, inactivité 120 s,
  connexion 12 h max, arrêt des sockets en cours. Les contrôles périodiques
  sont conservateurs et peuvent refuser sous forte charge, sans fallback.
- `TLC_TRANSPORT_READY` signifie uniquement que les validations contrôlées
  ont abouti et que le relais écoute dans son namespace. Cela ne prouve
  ni passage effectif Docker Desktop, ni connexion Minecraft, ni absence
  d'une règle de routage externe indépendante du daemon.
- Arrêt normal : le lanceur crée le fichier marqueur exclusif
  `transport-stop-<sessionId>.signal` dans le répertoire du contrôleur,
  attend `TLC_TRANSPORT_STOPPED` et la sortie du contrôleur (le relais
  a fermé sockets et écoute). Puis exécute l'arrêt Java détenu et attend
  sa sauvegarde; seulement ensuite collecte le JSON natif. L'ancien fichier
  marqueur reste conservé, nouvelle session utilise un nouvel identifiant.
  Ne pas arrêter le daemon, effacer le volume ou supprimer un réseau non
  identifié. Après fin de conteneur, supprimer seulement le réseau détenu
  avec label de session vérifié et **zéro pair**.
  Sur panne : le watchdog ferme le relais et le propriétaire poursuit
  sa procédure d'arrêt propre contre le seul serveur possédé; rapport
  incomplet si nécessaire.

## Validation encore requise

Les tests présents exécutent réellement un relais TCP mais uniquement sur des
adresses de boucle locale Linux éphémères, avec octets synthétiques (pas
Minecraft). Les contrôles d'interface/route/listener sont testés par fixtures,
les baux par vrais pipes, les contrôles Windows par audit statique.
Aucune exposition réseau externe dans ces essais synthétiques. Les deux
preuves Linux Docker réelles ci-dessus sont distinctes des tests purs
présents dans ce fichier; aucune qualification équivalente Windows, Prism,
JVM authentifiée ou gameplay n'est établie.

Avant activation, qualification isolée : Docker Desktop de version admise,
source vue par relais strictement gateway, listener Windows réel sur loopback,
connexion TCP locale effective, refus depuis autre machine LAN et autre bridge,
refus après tentative de second pair et expiration de bail, aucun accès TCP
direct au port Java, déconnexion/arrêt propre puis preuve de sauvegarde
native et rapport, et vraie connexion Prism authentifiée avec mod serveur.
Tester un pseudo non whitelisté, pas de relâchement des contrôles. La
configuration inspectée ne permet pas à elle seule d'attester le pare-feu ou
d'autres proxys/règles du système. Si le test négatif n'est pas réalisable,
conserver qualification transport bloquée. Ne demander aucune permission
nouvelle ni exposer de port pour les tests préparatoires.
