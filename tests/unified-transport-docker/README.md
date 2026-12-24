# TLC #546 — Qualification du transport Docker Linux (fixture synthétique, proposition)

**Révision diagnostic source seulement**, relue contre main
`bca68baea5de390a207e0e26694caaf28290975d` et le relais exact inchangé
SHA-256 `97482b04da29aa5a12e95d3442d32dfef851f950c6081943911c4770d5502564`.

### Résultat réel précédent, sans attribution excessive

[Run 51584076928 / job 159433003917](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51584076928/job/159433003917)
a vérifié le wrapper, les pins et les six tests offline, puis refusé
`stage=image_python_echo` à 12:22:43.977Z, 7,63 secondes après le début du
qualificateur (pull et probe inclus). Cette étape prouve que le pin OCI/config,
le probe Python en réseau none (imports, UID/GID), la création du bridge et
du conteneur ont passé leurs portes. Elle ne prouve pas l'ouverture d'un
relais ni le passage du transport. Le délai de 15 s d'attente de l'écho
n'a pas pu expirer. Le refus se situe dans le démarrage Docker, l'arrêt
immédiat du processus ou une sortie inattendue; les sorties d'erreur
étaient écartées sans classification. **Cause racine exacte encore inconnue.**

Une vulnérabilité reproductible de préparation a été corrigée : sous umask
077, mkdir(mode=0755) produit réellement 0700, ce qui peut empêcher
l'UID conteneur de traverser le bind mount. Le test local le démontre; on ne
connaît pas l'umask effectif du run précédent, donc ce n'est pas présenté
comme sa cause établie. Les modes privés sont maintenant imposés et vérifiés
(0711 parent, 0700 config, 0755 source, 0444 fichiers), y compris sous umask
restrictif. Le probe réseau none vérifie désormais le bind mount réel, les
octets et la compilation des deux sources, le bind loopback arbitré par le
noyau et la relecture du même driver de logs **avant toute création de bridge**.

Les diagnostics de démarrage et d'écho sont séparés : indices bornés sur
refus de port, réseau, montage/permission ou exec/runtime, logs driver,
absence de script ou permission Python, UID/socket/bind/listen/loop/deadline,
OOM/exit code, sortie inattendue et timeout réel. Un indice ne constitue pas
une cause confirmée. Les lectures stdout/stderr de diagnostic ont un plafond
effectif de 64 Kio par flux, un délai, arrêt du seul CLI et conservation de
l'étape principale avant nettoyage; aucune sortie brute n'est publiée.
L'image et le relais, les contraintes réseau, l'authentification future,
les ports, l'isolation, le nombre de connexions et le nettoyage ne sont pas
assouplis. Les étapes positives imprimées sont uniquement des marqueurs fixes.

### Armement distinct

Le workflow `.github/workflows/unified-transport-docker-offline.yml`
exécute uniquement les tests purs. **Aucun workflow runtime ni dispatch manuel
permanent n'est livré.** L'ancien exemple/ancienne branche sont historiques,
ne jamais les réarmer ni relancer leur job. Le nouveau wrapper
`tests/unified-transport-docker/unified-transport-docker-diagnostic-once.yml.example`
reste inerte. Après intégration et revue du lot, une opération distincte
réserve la branche fixe et jamais utilisée
`ci/unified-transport-docker-diagnostic-once-20261224` sur le parent exact relu.
Le commit d'armement doit être le seul child immédiat du parent et ajouter
**uniquement** `.github/workflows/unified-transport-docker-diagnostic-once.yml`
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
imports, montage exact, hash/compilation des deux fichiers, bind réellement
loopback et restitution du marqueur par le driver local; défaut refuse avant
création de bridge. Aucune modification du modpack ou image serveur du projet. Ce petit
runtime Python est une dépendance uniquement de la qualification synthétique,
non une dépendance des utilisateurs ou une nouvelle infrastructure.

## Modèle de preuve

- Docker doit être local, Linux amd64, Engine >=28.0.0; contexte/host
  arbitraire ignorés, socket Unix explicite, config Docker privée vierge et
  environnement réduit. Pas d'accès au Docker socket depuis les conteneurs,
  pas de montage du répertoire source ou d'un monde réel : deux fichiers
  exacts dans un temporaire read-only, tmpfs bornés /data et /tmp.
- Entrée de l'image forcée à `python3 -B` et healthcheck d'image désactivé.
  Utilisateur 10000:10000, read-only, cap-drop ALL, no-new-privileges,
  mémoire 256 Mio, 64 PID, 0,5 CPU; logs bornés; aucune variable utilisateur,
  aucun téléchargement de Minecraft, aucun réseau hôte et aucun secret.
- Deux passages séquentiels, chacun nouveau bridge local IPv4, ICC=false,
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
  aucun octet et les huit premières continuent à répondre. Arrêt contrôlé du
  relais pendant les connexions (passage 1) et expiration réelle du bail
  sans renouvellement (passage 2) : processus terminé au code attendu,
  sockets fermées, aucun écho par la publication restante. Arrêt propre de
  la fixture synthétique séparé et nettoyage uniquement IDs/labels détenus,
  bridge vide; jamais de prune, volume joueur ou modification de daemon.
- Les seules impressions sont des marqueurs fermés, étape d'échec
  générique, résultat synthétique et nettoyage. Adresse IP, pair,
  payload, stdout/stderr Docker et configuration inspectée ne sont pas
  transmis. Un échec conserve son étape; ne pas relancer en affaiblissant
  un contrôle.

## Niveaux de qualification

Les neuf tests offline de ce lot sont des contrôles de contrat et de pins
(push/parent/échéance, vrai Git local avec child unique et worktree propre,
inspect synthétique, identité de nettoyage, portée du listener et absence
d'activation automatique), des classifications de diagnostics, la reproduction
réelle du mode sous umask 077 et un vrai subprocess local vérifiant limites
de flux et délais sans Docker. Le vrai script refuse hors contexte
avant Docker. La réalisation proposée exige Docker local sur un runner
GitHub hébergé et ne peut pas être exécutée dans notre environnement courant.
Le succès terminal éventuel
`TLC_CLOSED_LINUX_TRANSPORT_PASS synthetic_echo=1 java_game=0 players=0 windows=0 auth=0 cleanup=1`
signifierait seulement passage transport réel sous **Linux Docker hébergé**,
pas validation Windows Docker Desktop, Minecraft, handshake/authentification,
véhicules, monde, sauvegarde native ou véritable expérience utilisateur.
Les contrôles négatifs Linux ne remplacent pas ceux LAN/Windows prévus.

Documentation primaire :
[Docker port publishing](https://docs.docker.com/engine/network/port-publishing/)
et [bridge driver](https://docs.docker.com/engine/network/drivers/bridge/).
