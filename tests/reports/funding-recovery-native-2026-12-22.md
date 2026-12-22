# #158 — Cinq états persistants de reprise (22 décembre 2026)

**Résultat vérifié :** [run 51131332875](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51131332875), job 157902542131, success. Source exacte `fb66ac5db60a72360bbf0d6bdc7d393db377a8ef` (#165, deux CI de compilation vertes) ; armement unique #166, commit push `04abe906afe49ea68cefa5df8e6672053de58728`. Revue indépendante source et wrapper, correction du refus de table de butin avant lecture.

Minecraft 1.21.1 / NeoForge 21.1.268. Cinq mondes plats neufs distincts, deux processus dédiés par monde (stage puis observe), réseau isolé loopback et PID, environnement nettoyé, sans joueur ni compte. Deux tonneaux réels avec slots dédiés, état initial 5/0, un dépôt proposé de 1. Journal SavedData séparé du registre et plan/faits attendus reconstruits à partir du cas choisi indépendamment du fichier.

| Coupe fabriquée et sauvegardée proprement | Stock source/destination | Registre | Lecture à froid |
|---|---:|---|---|
| Avant | 5/0 | base | BEFORE_NO_RECEIPT_REVIEW |
| Partielle (source seulement) | 4/0 | base | PARTIAL_PHYSICAL_QUARANTINE |
| Complète avant reçu | 4/1 | base | AFTER_NO_RECEIPT_RECONCILE |
| Complète avec reçu | 4/1 | candidat | AFTER_WITH_RECEIPT_MATCH |
| Reçu sans mouvement | 5/0 | candidat | BEFORE_WITH_RECEIPT_QUARANTINE |

Dix marqueurs exacts, dix sorties propres, contrôles d'isolation réussis et les dix fichiers (un journal et un registre dans chacun des cinq mondes) retrouvés octet pour octet après le processus observateur. SHA-256 journal commun `61dc3f8e745cc6d1d8c66b04b84f9481d2ae285f870b0f83486270255a266e7e` ; registre base `cfe158bcf2e2ab4ad1134f9d29f1f2c06d8f615181a672bb8dcb1999091992b0`, candidat `b1eb2b43db1ca162f3acd38ff33cb700f706b184bab77e74395186eb3d38ff1a`. JAR `1f5dc0b4bd6b092427531c24f6b574750842c8b6c68890d7419c84d58248fc06`, manifeste classes/ressources `d6239ca88f77cf63d7ad014cbfde709707454a90c65880d25628f8e643da2c06`.

**Périmètre strict :** la comparaison porte sur les deux fichiers et sur les stocks/témoins relus en cours de processus, pas sur l'identité globale des régions après arrêt. Les coupes sont fabriquées explicitement et sauvegardées proprement : aucune panne forcée/crash ni atomicité, aucune restitution native en interruption (la logique de retour est testée hors jeu), aucune causalité/identité authentifiée de conteneur, aucun transfert joueur et aucun reçu/compensation/rejeu automatique autorisé. Les cas étrangers et l'anti-rollback exigent une ancre indépendante de production. Les UUID de fixture désignent les positions synthétiques, pas une identité Minecraft infalsifiable. Ne pas activer de système joueur sur cette seule preuve. #158 achevé au périmètre du modèle et du banc ; #123 conserve les portes de production.
