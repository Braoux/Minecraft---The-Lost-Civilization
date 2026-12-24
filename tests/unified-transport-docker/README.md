# TLC #546 — Qualification du transport Docker Linux (fixture synthétique, proposition)

**Révision diagnostic bridge étagée source seulement**, relue contre main
`e1208d90fc97d8711c953958c5f8ab5bbd59b5a3` et le relais exact inchangé
SHA-256 `97482b04da29aa5a12e95d3442d32dfef851f950c6081943911c4770d5502564`.

### Résultats réels et délimitation du blocage

[Run 51584076928 / job 159433003917](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51584076928/job/159433003917)
a vérifié le wrapper, les pins et les six tests offline, puis refusé
`image_python_echo` avant écho/transport. Le probe Python en réseau none
et la création du bridge/conteneur avaient passé leurs portes.
[Run 51585506100 / job 159437766792](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51585506100/job/159437766792)
a refusé le probe diagnostic avec montage, après validation de l'image;
le probe sans montage de la première tentative avait réussi.
La version suivante élimine les montages hôte, transmet les deux sources
publiques exactes via bootstrap SHA en mémoire, et conserve les tmpfs
bornés et tous les verrous.

[Run 51587057663 / job 159442964327](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51587057663/job/159442964327)
a validé l'image exacte, le probe Python en mémoire/network-none
`python_inline_loopback_verified`, puis créé le bridge à 12:41:01.172Z
et le conteneur à 12:41:01.186Z. Démarrage refusé à 12:41:01.212Z,
**26 ms après création**, `echo_start_cli1_procnostart_exec_or_runtime_hint`.
Le processus n'a jamais démarré, donc ce n'est pas une preuve d'erreur
dans le code de l'écho, d'accès joueur ou de passage réseau. Le classement
générique OCI/runtime précédent ne permet pas de trancher bridge,
publication, driver de logs ou autre configuration runtime. **Cause
racine exacte inconnue; ne pas relancer identiquement.**

### Épreuve étagée, une seule nouvelle exécution future

Un probe network-none sans publication et l'image/bootstraps vérifiés
restent le préalable déjà démontré. Chaque phase suivante crée son
propre bridge/conteneur, mêmes image, sources et arguments de sécurité,
uid, limites CPU/mémoire/PID, tmpfs exclusivement, read-only, cap-drop,
no-new-privileges, aucun healthcheck, aucun montage hôte. Les tests purs
comparent les vecteurs argv : seuls les paramètres de logs ou publication
prévus diffèrent. On s'arrête au **premier échec** avec phase/étape fixe,
nettoyage contrôlé avant le résultat positif.

1. `bridge_default` : bridge dédié exact, aucun port publié, driver de
   logs par défaut du daemon (json-file ou local seulement; le nom fixe
   est imprimé). Le vrai namespace et le listener loopback 25565 sont
   contrôlés avec les fonctions exactes du relais chargées sans l'activer;
   un vrai écho synthétique par 127.0.0.1 à l'intérieur du conteneur est
   vérifié. Aucun relais sur eth0. Refus de chemins hôte vers 25565/25566
   et absence de publication, un seul pair, contrôle à nouveau après test.
2. `bridge_local` : même preuve, aucun port publié, mais driver local et
   options bornées exactes actuellement utilisées pour le chemin joueur.
   Si le driver default est déjà local, cette étape isole ses options
   explicites, pas un changement de famille. Si le premier passe et le
   second échoue, l'écart de logging/configuration est isolé.
3. `published_explicit` : uniquement après succès propre des phases
   précédentes, mêmes options local et publication exclusive
   127.0.0.1:25565:25566/tcp. Preuve transport originale (source gateway,
   roundtrip local, chemins refusés, 8 connexions, neuvième refusée,
   arrêt explicite).
4. `published_expiry` : même preuve puis expiration réelle du bail.
   Rapport global positif seulement après les quatre phases nettoyées.

Si le bridge non publié du premier stade refuse avant démarrage, le
runtime hébergé n'a pas établi ce bridge avec les options exactes et
aucune publication n'est alors tentée. Si les deux bridges non publiés
passent mais la publication échoue avant démarrage, le delta exact est la
publication loopback. Aucune conclusion de compatibilité Windows/joueur
dans ces cas. Ne pas assouplir les protections, utiliser un port
public/wildcard ni chercher un autre daemon par contournement.

Les diagnostics sont des indices bornés sur les erreurs OCI create,
shim/runc init, endpoint/veth, iptables/nftables, cgroup/sysctl, montage,
permission, log driver, port, exec ou syntaxe; un indice ne constitue
pas à lui seul une cause confirmée. Code CLI séparé de l'état réel du
processus (StartedAt/ExitCode/OOM). Les étapes de topology sont nommées
sans valeur brute (réseau/pairs/conteneur/sécurité/logging/tmpfs/
publication/endpoint/IPv4). Les flux stdout/stderr restent limités à
64 Kio chacun et leur contenu n'est jamais publié.

### Armement distinct

Le workflow `.github/workflows/unified-transport-docker-offline.yml`
exécute uniquement les tests purs. **Aucun workflow runtime ni dispatch manuel
permanent n'est livré.** Les exemples/branches antérieurs sont historiques,
ne jamais les réarmer ni relancer leurs jobs. Le nouveau wrapper
`tests/unified-transport-docker/unified-transport-docker-bridge-staged-once.yml.example`
reste inerte. Après intégration et revue du lot, une opération distincte
réserve la branche fixe et jamais utilisée
`ci/unified-transport-docker-bridge-staged-once-20261224` sur le parent exact relu.
Le commit d'armement doit être le seul child immédiat du parent et ajouter
**uniquement** `.github/workflows/unified-transport-docker-bridge-staged-once.yml`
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
- Quatre passages séquentiels étagés, chacun nouveau bridge local IPv4, ICC=false,
  gateway_mode_ipv4=nat, masquerade=true, bind host default 127.0.0.1,
  label unique, exactement un conteneur/endpoint contrôlé, aucun IPv6 ni
  interface hôte de confiance. Les deux premiers n'ont aucune publication;
  dans les deux suivants, port publié exclusivement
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

Les douze tests offline de ce lot couvrent contrat/pins, vrai Git local,
inspect sans montage, identité de nettoyage et portée du listener,
classifications bornées séparant code CLI et processus, vrai bootstrap
Python local avec source publique synthétique/argv et refus de digest
modifié, compilation des sources et invocation du relais exact avec une
fausse adresse (refus avant bind), répertoire config privé et capture de
flux bornée/délai en vrai subprocess. Le test supplémentaire compare les
argv exacts des trois modes (seuls deltas autorisés), refuse les mappings
indus et vérifie le probe bridge localement sur un namespace faux (refus
avant socket). Aucun Docker local. Le vrai script refuse hors contexte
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
