# Alpha — Vérifier et restaurer le TAR sur une copie locale

Parent [#346](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/346), incrément [#349](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/349).

Le lanceur de l'alpha privée exporte le monde arrêté dans un TAR Docker non compressé et un fichier d'empreinte `.tar.sha256`. Cet outil Python 3.11+ ne lance ni Docker ni Minecraft. Il ne valide pas la lignée, le contenu de jeu, les versions de mods ou le démarrage du monde restauré. Aucune promotion de copie.

1. Conserver le TAR et le fichier SHA-256 dans le même dossier local privé, sous contrôle exclusif de l'opérateur. Conserver séparément le manifeste de release/identité du monde et l'environnement de jeu correspondant. L'empreinte assure l'intégrité, **pas** l'authenticité ; si elle a été consignée séparément, la transmettre avec `--sha256`.
2. Depuis le dépôt et un terminal, vérifier sans extraction puis matérialiser dans un nouveau dossier dont le parent existe :

```text
python server/alpha_tar_restore.py chemin/alpha-exemple.tar
python server/alpha_tar_restore.py chemin/alpha-exemple.tar --restore-to chemin/restauration-essai
```

3. L'outil vérifie source et empreinte avant et après lecture, contrôle les noms, limites et types d'entrées, refuse les liens et archives ambigües, écrit exclusivement dans la nouvelle destination et relit les fichiers. Le verrou de session racine canonique est exclu de la copie ; une ancienne instance ne doit jamais être redémarrée avec ce verrou copié. Les données joueur et régions sont traitées comme fichiers opaques ; aucune extraction de coordonnées ou identités pour les rapports.
4. Si refus, n'utiliser **aucune sortie partielle**, conserver le TAR et la sauvegarde active intacts. Le format accepté est volontairement strict : TAR non compressé, préfixe `world/`, taille maximale 8 Gio, chemin portable, fins TAR complètes, métadonnées PAX locales limitées. Une variante Docker qui utilise des métadonnées non prises en charge doit être analysée sans élargir aveuglément les contrôles.
5. Le passage au jeu est une étape **distincte** : même lignée et versions attestées, import en volume Docker neuf isolé, démarrage fermé, vérification des états utiles, arrêt/relecture et décision de promotion. Jamais de remplacement du volume actif par cet outil. Voir [contrat des portes A–E](../docs/alpha-private-handoff.md).

Preuves initiales : 32 tests locaux sur fixtures factices, incluant la mutation pendant la copie, quatre types de chemins dangereux, PAX global/chaînes de métadonnées, collisions et refus d'écrasement. Une archive TAR GNU POSIX fabriquée **hors jeu** à partir de la sauvegarde initiale privée figée a restitué 58 fichiers, 31 210 736 octets, tous identiques à la source intacte. Aucune exportation Docker réelle, aucune lecture de données joueur réelles, aucun démarrage du monde restauré. Le paquet livré n'est pas modifié.


## Correction Windows #359

La CI du 23 décembre a constaté que `lstat` et `fstat` peuvent exposer des sémantiques d'horodatage distinctes sous Windows/CPython 3.12.10 : 118 cas sur 120 divergent seulement sur `st_ctime_ns`. Le diagnostic Win32 sur six fixtures confirme que le chemin expose la création et le handle le changement de métadonnée dans cinq cas ; les identités natives de deux handles sur le même objet concordent, deux fichiers de même contenu mais d'identité distincte sont distingués. [Preuve CI](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51344819823).

Le correctif garde les comparaisons de chemin dans la même API et lit les identités/temps de deux handles Win32 via FileIdInfo, BasicInfo, StandardInfo, ouverture locale partage lecture seule sans reparse, sans abandon général du contrôle de date de changement. SHA-256, relecture des données, refus écriture/renommage concurrent et exigence de cible neuve restent. Le contrôle #357 réutilise la même garde Windows. Le diagnostic synthétique `python -B tests/windows_alpha_stat_diagnostic.py` retourne des noms de champs et égalités uniquement, aucun chemin réel. La qualification de restauration de vrai monde Docker reste distincte.
