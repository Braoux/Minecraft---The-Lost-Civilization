# TLC #546 — Qualification du transport Docker Linux (fixture synthétique, proposition)

**Révision indépendante expiration de bail, source seulement**, relue contre main
`30af778e92601667dfa4a7d94a1e593e6fce2b25` et le relais exact inchangé
SHA-256 `97482b04da29aa5a12e95d3442d32dfef851f950c6081943911c4770d5502564`.

### Résultats réels acquis et limite

[V4 51588579554/job 159448004128](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51588579554/job/159448004128)
avait démontré le bridge sans publication avec driver daemon json-file,
puis isolé le refus de la configuration local+options avant processus.
[V5 51589385824/job 159450691411](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51589385824/job/159450691411)
a effectivement passé **bridge_bounded_json** à 12:55:34.182Z et
**published_explicit** à 12:55:35.493Z : image exacte, configuration
`--log-driver json-file --log-opt max-size=1m --log-opt max-file=1`,
bridge dédié, namespace/listener exacts, publication exclusive IPv4 loopback,
passage écho via la source gateway, chemins négatifs, capacité huit
connexions, neuvième refusée, arrêt explicite et nettoyage. Cette preuve
est réelle sous Linux Docker hébergé uniquement, non Minecraft/Windows.

La phase suivante `published_expiry` a commencé à 12:55:35.493817Z
et refusé `preflight` à 12:55:35.494594Z (0,777 ms), avant création
de son nouveau réseau. L'ancien préflight testait seulement l'absence de
listener noyau puis ouvrait un bind strict sans SO_REUSEADDR.
La phase précédente n'émettait son PASS qu'après arrêt/suppression du
conteneur détenu et suppression du bridge vide. Une nouvelle collision
de nom aléatoire serait très improbable. Le noyau peut néanmoins
conserver une connexion fermée en **TIME_WAIT**. Reproduction locale
réelle sur port éphémère loopback : aucun listener, état TCP 06 seul,
bind sans reuse refusé errno98/EADDRINUSE. C'est un mécanisme plausible,
pas une observation du noyau de l'ancien runner. Expiration du bail
**non qualifiée** dans V5.

### Qualification indépendante, sans répétition des étapes positives

Une nouvelle invocation future distincte sur runner frais exécute la
sonde réseau none puis **uniquement published_expiry**, avec l'image,
source, sécurité, logging JSON borné, bridge strict, source gateway, port
127.0.0.1:25565:25566/tcp, contrôles négatifs, huit connexions et
neuvième refusée, expiration réelle de bail et nettoyage identiques.
Aucun autre port ou fallback. Le nouveau préflight contrôle les sockets
noyau IPv4/IPv6 du port local : live LISTEN ou tout autre état actif
refuse immédiatement. Un conflit de bind sans état TIME_WAIT observé
refuse immédiatement. EADDRINUSE avec seulement TIME_WAIT peut attendre
au plus 65 s, en revalidant à chaque itération, sans réutilisation de
socket ni SO_REUSEADDR. Réussite du bind strict et absence de socket
actif revalidée, échéance vérifiée de nouveau avant création du bridge.
Les noms/IDs de ressources restent exclusifs, exact ownership. Aucun
autre conteneur/port n'est touché.

Le marqueur terminal distinct `TLC_CLOSED_LINUX_TRANSPORT_EXPIRY_PASS`
signifierait uniquement preuve indépendante de l'expiration sous Linux
Docker hébergé. Ne jamais présenter V5 comme PASS global ni cette
révision comme preuve avant son exécution réelle. La revue peut combiner
la preuve explicite V5 et la preuve d'expiration distincte si elle passe,
pas la qualification Windows/Prism/authentification/Minecraft.

La configuration JSON bornée est démontrée par V5 phase explicite;
elle est recommandée pour le candidat lanceur par conteneur détenu,
sans changement de daemon, avec un test Windows séparé. Ce lot ne
modifie pas le lanceur joueur.

### Armement distinct

Le workflow `.github/workflows/unified-transport-docker-offline.yml`
exécute uniquement les tests purs. **Aucun workflow runtime ni dispatch manuel
permanent n'est livré.** Les exemples/branches antérieurs sont historiques,
ne jamais les réarmer ni relancer leurs jobs. Le nouveau wrapper
`tests/unified-transport-docker/unified-transport-docker-expiry-once.yml.example`
reste inerte. Après intégration et revue du lot, une opération distincte
réserve la branche fixe et jamais utilisée
`ci/unified-transport-docker-expiry-once-20261224` sur le parent exact relu.
Le commit d'armement doit être le seul child immédiat du parent et ajouter
**uniquement** `.github/workflows/unified-transport-docker-expiry-once.yml`
comme fichier régulier 100644. Avant la création de ce child, substituer
**les deux** parents all-zero par le SHA du parent relu, une échéance UTC
future de moins de 2 h et `UNSEALED` par `SEALED`; aucune autre mutation
de source. Ne pas réutiliser cette branche ou relancer ce push.

Le wrapper vérifie événement push fast-forward (ni création brute, ni
suppression, ni force), dépôt/propriétaire/acteur/acteur déclencheur/sender
Braoux, ref fixe, avant/après, payload mono-commit, tentative 1,
GitHub-hosted Linux X64 non-root, échéance, puis checkout SHA exact,
parents Git et delta unique, worktree propre et pins SHA-256 des fichiers
exécutés. Le runner répète les portes avant Docker et avant chaque
nouvelle phase synthétique. Sans armement exact, refus avant Docker.
Aucune EULA Minecraft : aucun serveur Java, joueur ou client ne démarre.

## Image officielle Python existante, strictement épinglée (fixture uniquement)

Le Dockerfile de #589 `eclipse-temurin:21-jdk-noble` n'est pas épinglé
et installe Python par APT. L'image Minecraft épinglée déjà présente dans TLC
n'a pas un Python explicitement installé dans son Dockerfile Ubuntu; on ne
la suppose pas capable d'exécuter le relais. Ce lot de qualification sélectionne
uniquement une image publique officielle **existante**, sans créer de service,
sans build APT ou tag non épinglé :

```
docker.io/library/python:3.12-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2
```

[Image officielle Python](https://hub.docker.com/_/python).
Index OCI public relu, SHA-256 du corps identique au digest. Enfant Linux amd64
`sha256:139b4d7d7a59d354cc889099e972f4b3e1652b71ee03209024e74c76660d8ac7`,
corps vérifié; configuration
`sha256:979e616872f487315bfcbf0363702aec93e81d3caa74ffd134082fa0e0631c68`,
corps vérifié, Python 3.12.16, Cmd python3, aucun Entrypoint ni volume/port
déclaré. Le digest exact et l'ID config sont vérifiés après pull. Un probe
conteneur temporaire sans réseau ni port vérifie UID/GID et interface lo,
imports, hash/compilation des deux sources transmises en mémoire et bind
réellement loopback; défaut refuse avant création de bridge. Aucune modification du modpack ou image serveur du projet. Ce petit
runtime Python est une dépendance uniquement de la qualification synthétique,
non une dépendance des utilisateurs ou une nouvelle infrastructure.

## Modèle de preuve

- Docker doit être local, Linux amd64, Engine >=28.0.0; contexte/host
  arbitraire ignorés, socket Unix explicite, config Docker privée vierge et
  environnement réduit. Pas d'accès au Docker socket depuis les conteneurs,
  aucun montage hôte ni volume : deux sources publiques exactes en mémoire,
  seuls tmpfs bornés /data et /tmp.
- Entrée de l'image forcée à `python3 -B` et healthcheck d'image désactivé.
  Utilisateur 10000:10000, read-only, cap-drop ALL, no-new-privileges,
  mémoire 256 Mio, 64 PID, 0,5 CPU; logs bornés; aucune variable utilisateur,
  aucun téléchargement de Minecraft, aucun réseau hôte et aucun secret.
- Un passage expiration indépendant, nouveau bridge local IPv4, ICC=false,
  gateway_mode_ipv4=nat, masquerade=true, bind host default 127.0.0.1,
  label unique, exactement un conteneur/endpoint contrôlé, aucun IPv6 ni
  interface hôte de confiance. Port publié exclusivement
  `127.0.0.1:25565:25566/tcp`. Le 25565 du listener synthetic interne n'est jamais publié;
  aucun port d'image préexposé.
- La fixture écoute dans son conteneur sur 127.0.0.1:25565 avec octets
  synthétiques, sans Minecraft. Le vrai relais accepte uniquement l'IP
  exacte de eth0:25566, vérifie le listener noyau et ne transmet que
  la source gateway vérifiée. Le passage réel de l'écho via le port
  hôte loopback prouve que cette publication Linux est arrivée avec une
  source admise par le relais exact. L'inspect est revalidé avant les
  renouvellements, et tout listener noyau hôte éventuel est vérifié
  strictement IPv4 loopback; Docker peut aussi utiliser DNAT sans listener.
- Refus de chemins utilisables depuis les autres adresses IPv4 **locales
  au runner**, port 25565 directement au conteneur et connexion directe au
  relais avec source locale non-gateway. Ce dernier contrôle ne distingue pas
  une coupure par pare-feu d'une coupure par le filtre du relais; aucun test
  depuis une autre machine LAN ou public n'est effectué.
- Huit connexions simultanées réelles répondent; une neuvième ne renvoie
  aucun octet et les huit premières continuent à répondre. Expiration réelle
  du bail sans renouvellement : processus terminé au code attendu,
  sockets fermées, aucun écho par la publication restante. Arrêt propre de
  la fixture synthétique séparé et nettoyage uniquement IDs/labels détenus,
  bridge vide; jamais de prune, volume joueur ou modification de daemon.
- Les seules impressions sont des marqueurs fermés, étape d'échec
  générique, résultat synthétique et nettoyage. Adresse IP, pair,
  payload, stdout/stderr Docker et configuration inspectée ne sont pas
  transmis. Un échec conserve son étape; ne pas relancer en affaiblissant
  un contrôle.

## Niveaux de qualification

Les quatorze tests offline de ce lot couvrent contrat/pins, vrai Git local,
inspect sans montage, identité de nettoyage et portée du listener,
classifications bornées séparant code CLI et processus, vrai bootstrap
Python local avec source publique synthétique/argv et refus de digest
modifié, compilation des sources et invocation du relais exact avec une
fausse adresse (refus avant bind), répertoire config privé et capture de
flux bornée/délai en vrai subprocess. Les tests de ports utilisent des sockets réels sur port éphémère loopback
(TIME_WAIT, listener et port détenu sans écoute) sans port fixe ni réseau
externe. Les tests comparent les
argv exacts des modes bornés (seule différence de publication), refuse le
driver local, les options absentes/excessives ou susceptibles de transmettre
des variables, refuse les mappings indus et vérifie le probe bridge
localement sur un namespace faux (refus avant socket). Aucun Docker local. Le vrai script refuse hors contexte
avant Docker. La réalisation proposée exige Docker local sur un runner
GitHub hébergé et ne peut pas être exécutée dans notre environnement courant.
Le succès terminal éventuel
`TLC_CLOSED_LINUX_TRANSPORT_EXPIRY_PASS synthetic_echo=1 java_game=0 players=0 windows=0 auth=0 cleanup=1`
signifierait seulement passage transport réel sous **Linux Docker hébergé**,
pas validation Windows Docker Desktop, Minecraft, handshake/authentification,
véhicules, monde, sauvegarde native ou véritable expérience utilisateur.
Les contrôles négatifs Linux ne remplacent pas ceux LAN/Windows prévus.

Documentation primaire :
[Docker port publishing](https://docs.docker.com/engine/network/port-publishing/)
et [bridge driver](https://docs.docker.com/engine/network/drivers/bridge/).
