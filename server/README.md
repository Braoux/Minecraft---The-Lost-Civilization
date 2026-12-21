# Laboratoire — Minecraft 1.21.1 et NeoForge

Premier jalon LAB-01, sans aucun mod ni shader. N’utilisez pas le monde définitif. Le [rapport LAB-01](../tests/reports/lab-01-2026-12-21.md) consigne un démarrage et une connexion locale réussis. Aucun accès public.

1. Utiliser Docker Engine **28.0.0 minimum** et Compose v2, avec le moteur Docker local. Vérifier la version serveur avec `docker version --format '{{.Server.Version}}'` (Docker Desktop inclus). [Avant 28.0.0, Docker indique qu’un autre hôte du même réseau local peut joindre certains ports publiés sur localhost](https://docs.docker.com/engine/network/port-publishing/). Ne pas démarrer sur une version plus ancienne. Dans `server/`, copier `.env.example` vers `.env` et compléter `WHITELIST` avec vos pseudos Minecraft Java séparés par des virgules.
2. Utiliser un terminal sans variables `EULA`, `WHITELIST` ou `MEMORY` héritées (les variables du terminal priment sur `.env`). En laissant `EULA=FALSE` dans `.env`, exécuter `docker compose config --quiet`. Cette vérification ne démarre rien.
3. Lire et accepter personnellement https://www.minecraft.net/eula avant de passer `EULA` à `TRUE`. Ne pas démarrer sinon. Une fois prêt, lancer `docker compose up -d` puis `docker compose logs -f minecraft`; relever la version et la ligne de disponibilité `Done`.
4. Dans un profil client indépendant avec Java 21, utiliser Minecraft Java 1.21.1 et NeoForge 21.1.268, sans mod ni shader. Depuis la machine hôte, se connecter à `127.0.0.1:25565` avec un compte présent dans la liste. Le port est limité à la boucle locale : n’ouvrez pas le port pour ce test.
5. Arrêter avec `docker compose stop`; la commande ne supprime pas le monde. Ne pas utiliser `down -v` sauf destruction volontaire du laboratoire. Pour un monde de test distinct, choisir explicitement un autre nom de projet avec `docker compose -p <nom> …` sur chaque commande, sans démarrer simultanément deux instances sur le même port.

## Références et limites

- Image [itzg/minecraft-server](https://hub.docker.com/r/itzg/minecraft-server/tags) : `2026.12.0-java21`, index OCI `sha256:b3f2444c7103216e6786d4bc4803881263e56a6820e2177db903fd2d7425a456` (Linux amd64 et arm64). Contenu de l’index vérifié par SHA-256 et relu via le digest depuis le registre Docker.
- [Installateur NeoForge 21.1.268](https://maven.neoforged.net/releases/net/neoforged/neoforge/21.1.268/) : JAR vérifié contre la somme SHA-256 publiée (`6e9da1f350ab34b303ebdec2d446389bd176632d84b61f7ba52eb5a80086c8ff`), et `install_profile.json` associe bien Minecraft 1.21.1. Cette vérification n’exécute pas le JAR.
- Ces épingles ne verrouillent pas encore toutes les dépendances téléchargées à l’installation. Le cloud utilisé pour cette vérification n’a ni Docker ni Podman. Pas de validation du modpack, de la persistance ou de la charge dans ce rapport. Voir [le protocole](../tests/lab-protocol.md).
