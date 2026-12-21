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
