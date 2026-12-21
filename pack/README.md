# Profils de qualification (sans shaders)

Exécutez `python3 pack/build.py` depuis la racine, ou récupérez les deux fichiers `.mrpack` dans l’artefact CI **tlc-lab-mrpacks**. Installez-les comme profils indépendants dans un lanceur compatible Modrinth. Étapes : LAB-01 (sans mod, voir [le guide serveur](../server/README.md)), LAB-02 (profil `tlc-lab-create.mrpack`), puis LAB-03 (profil `tlc-lab-core.mrpack`). N’ajoutez pas Iris, Sodium, shader ni Deep Seas pendant ces tests.

## Même archive côté serveur

Vérifiez que le moteur Docker local est au moins en version 28.0.0 et utilisez un terminal sans variables de laboratoire héritées, conformément au [guide serveur](../server/README.md). Acceptez les conditions Minecraft vous-même avant de démarrer. Dans `server/`, configurez `.env` comme dans le guide serveur et copiez le même fichier que celui donné au client sous `lab-pack.mrpack`. Utilisez un nom de projet distinct pour chaque monde jetable (`tlc-create` ou `tlc-core`) et lancez un seul profil à la fois sur le même port.

```sh
docker compose -p tlc-core -f compose.yaml -f compose.pack.yaml config --quiet
docker compose -p tlc-core -f compose.yaml -f compose.pack.yaml up -d
docker compose -p tlc-core -f compose.yaml -f compose.pack.yaml logs -f minecraft
docker compose -p tlc-core -f compose.yaml -f compose.pack.yaml stop
```

L’image [itzg](https://github.com/itzg/docker-minecraft-server/blob/2026.12.0/scripts/start-deployModrinth) reçoit exactement l’archive du profil via un montage lecture seule ; les deux côtés consomment les mêmes trois références (une dans le profil Create). Ne commitez ni JAR, ni monde, ni archive générée.

## Ce qui a été vérifié

Les trois JAR officiels ont été téléchargés et comparés aux deux empreintes et à la taille publiées par Modrinth, sans les exécuter. Les métadonnées des JAR et JAR imbriqués confirment les exigences compatibles de Minecraft 1.21.1 et NeoForge 21.1.268 : Create 6.0.10 embarque Flywheel 1.0.6 et Ponder 1.0.82 ; Sable 2.0.6 inclut notamment Companion 1.6.0 et Veil 4.3.2 ; le paquet Aeronautics 1.3.3 inclut Aeronautics, Offroad et Simulated 1.3.3. Ce sont des vérifications de fichiers et de métadonnées, pas une preuve de démarrage, d’import dans un lanceur graphique, de compatibilité physique multijoueur ni de performance.

## Dépannage : « incompatibilité NeoForge » avec un client Core

Ce symptôme a été observé lorsque le serveur `tlc-core` chargeait encore le manifeste **Create seul** alors que le client utilisait **Core**. Ne changez pas de version de NeoForge avant d’avoir comparé les packs.

1. Assurez-vous que le client sélectionne `tlc-lab-core.mrpack` et que `server/lab-pack.mrpack` est une copie de **ce même fichier**, pas du profil Create. Sous PowerShell, comparez les SHA-256 avec `Get-FileHash` pour les deux fichiers : les sorties doivent être identiques.
2. En cas d’écart, dans `server/`, arrêtez le projet `tlc-core`, copiez l’archive Core en tant que `lab-pack.mrpack`, puis exécutez les commandes ci-dessous. Ne supprimez pas le volume. Ne laissez pas tourner un autre laboratoire sur le port 25565.

```powershell
docker compose -p tlc-core -f compose.yaml -f compose.pack.yaml stop
# Copiez ici l’archive tlc-lab-core.mrpack sous le nom lab-pack.mrpack.
docker compose -p tlc-core -f compose.yaml -f compose.pack.yaml up -d --force-recreate
docker compose -p tlc-core -f compose.yaml -f compose.pack.yaml logs -f minecraft
```

3. Attendez `Done` et vérifiez que le journal d’amorçage charge Create, Sable et Aeronautics avant de rejoindre `127.0.0.1:25565`. Si l’erreur persiste alors que les empreintes concordent, conservez la première erreur du serveur et celle du client, sans poster pseudonymes ni chemins personnels.

Le 21 décembre, la correction du manifeste et la recréation du conteneur ont rétabli la connexion. La conduite et la persistance des véhicules restent non testées.
