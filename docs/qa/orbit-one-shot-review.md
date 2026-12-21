# One-shot orbital : dossier de revue inerte

Ce dossier ne contient aucun fichier dans `.github/workflows/` et n’engage aucune exécution ni acceptation de licence. Refs #56 et #65. Les deux fichiers qui seraient **copiés sans changement** après revue indépendante sont :

| Destination QA | Source à relire | SHA-256 |
|---|---|---|
| `.github/workflows/qa-once-generated.yml` | [Gabarit inerte](orbit-one-shot-workflow.yml.txt) | `f09c0a9e96a4497b942c9eded1a14b1d44e32d4fc5f5c1915d1ac115e5bd4ee6` |
| `qa-once-runtime.sh` | [Runtime inerte](../../tests/boot-orbit-headless-once.sh) | `8ac7f56e5a2842eb4b8f6ae5273703c90836418323938162c65844b6102f0b17` |

Branche QA prévue : `qa/orbit-runtime-6bc82262c0d81871c10bef98250442c2`. Parent qualifié unique : `38cb85e5411061af124a878bdf67112a7d814a2d`. Le gabarit n’accepte qu’un nouveau push non forcé du compte propriétaire, sur la branche déjà existante à ce parent, avant `2026-12-21T18:15:00Z`, runner GitHub-hébergé et tentative 1. Il contrôle ensuite le SHA de l’événement, le parent unique, les deux seuls fichiers ajoutés, l’absence de modifications et le digest du runtime. Aucun secret persistant ni jeton de checkout conservé. Si la fenêtre expire, refaire une revue exacte plutôt que déplacer la borne silencieusement.

Budget maximal de tâche : 33 minutes, dont deux attentes de 440 s, jusqu’à 39 lectures/commandes RCON à 12 s chacune, jusqu’à 40 s de pauses de chargement, et deux arrêts de 35 s. Cet ensemble représente 1 458 s dans les bornes nominales et laisse 522 s aux opérations de runner, image, vérifications et nettoyages. Les opérations Docker externes peuvent toujours se bloquer : le timeout global en fait un échec, pas une preuve de réussite.

Contrôle statique : le [manifest Mojang](https://piston-meta.mojang.com/mc/game/version_manifest_v2.json) a permis de lire le JAR serveur officiel 1.21.1 sans l’exécuter. Son type End contient `min_y: 0` : les deux couches de ce fixture occupent donc Y=0 (bedrock), Y=1 (smooth stone) selon le schéma plat. Sa langue serveur contient le format exact `Storage %s has the following contents: %s`. La réponse finale RCON exacte reste à observer ; les contrôles précédents du Core utilisaient déjà cette famille de messages. [La documentation itzg 2026.12.0](https://github.com/itzg/docker-minecraft-server/blob/2026.12.0/docs/configuration/server-properties.md#whitelist-players) confirme que `ENABLE_WHITELIST=true` mappe à `white-list=true`, également contrôlé après chaque démarrage.

Aucun scénario, aucun site, compte, monde réel ni ouverture de port. Résultat attendu seulement : chargement orbital, isolement des sentinelles et persistance après redémarrage. Pas de preuve de transfert de joueur ou de véhicule.
