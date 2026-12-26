# TLC Alpha 0.3.5 — Aircraft R1 (candidat additif)

Le biplan et le dirigeable essayés dans le laboratoire civil proviennent d'**Immersive Aircraft 1.7.0** (Minecraft 1.21.1 / NeoForge 21.1.268), et non de Create Aeronautics. Le [manifeste civil exact](../tests/civilair-player-release/modrinth.index.json) et le [témoin natif](../lab/playable/unified/native/AirStockStation.java) identifient les deux entités. Aircraft R1 ajoute ce seul JAR aux trois mods Core épinglés, sans retirer Create Aeronautics. Les quatre références sont requises côté serveur et client ; aucun JAR ni monde tiers n'est redistribué. Le [mod](https://modrinth.com/mod/immersive-aircraft/version/xO17G766) est téléchargé par Prism et Docker à partir de la référence vérifiée.

**État :** préparation hors jeu intégrée ; ce n'est pas une migration qualifiée du serveur joueur. Le laboratoire a déjà prouvé le placement des deux entités dans un autre monde, pas la compatibilité jouée de ce nouveau profil Core+Aircraft sur la campagne. Les graphismes R1 restent des profils Core distincts, pas des profils Aircraft. Les règles de [mise à jour additive](alpha-private-handoff.md#mises-à-jour-pendant-la-partie) restent en vigueur.

## Préparer sur sa propre carte

Sur Windows, utiliser Docker Desktop local (Linux Engine 28+), Python 3.11+, Prism et Java 21.

1. Quitter Minecraft et arrêter les accès distants de la session. Dans l'installation alpha utilisée jusque-là, lancer `Sauvegarder-alpha.cmd` (ZIP historique) ou `Sauvegarder-TLC.cmd` (clone préparé). Ces commandes arrêtent et sauvegardent la campagne. Attendre le succès ; ne jamais supprimer le volume. Ne pas rejouer sur la campagne originale pendant la comparaison des copies.
2. Dans le clone **à jour** du dépôt, ouvrir PowerShell. Préparer une **nouvelle copie** du dernier TAR vérifié, avec les pseudos Java autorisés (exemple Braucks) :

   ```powershell
   python -B server/prepare_aircraft.py --whitelist Braucks
   ```

   Confirmer que le TAR provient de la campagne arrêtée et vient d'être sauvegardé. Pour choisir explicitement un TAR et son fichier .tar.sha256 adjacent : ajouter `--archive "C:\chemin\alpha-....tar"`. Le script vérifie et restaure le TAR complet (données joueurs incluses, sauf verrou de session), relit les fichiers et génère le manifeste et une configuration Compose séparés dans `%LOCALAPPDATA%\TLC-Campaign-Aircraft-R1`. Il ne lance pas Docker. La préparation refuse un dossier cible existant, un TAR corrompu ou une sélection ambiguë. Un refus ne doit pas être contourné : conserver le dossier et le TAR pour diagnostic.

3. Dans Prism, importer **dans une nouvelle instance** le fichier `%LOCALAPPDATA%\TLC-Campaign-Aircraft-R1\tlc-alpha-0.3.5-aircraft-r1.mrpack`. Conserver l'ancienne instance. Le pack peut aussi être généré sans sauvegarde avec `python -B pack/build_aircraft.py` (fichier dans dist), pour examiner le manifeste ou un monde solo distinct.

## Démarrer l'essai local sur la copie (uniquement une fois autorisé)

L'EULA doit être acceptée personnellement. La copie a son propre dossier /data et un seul port de jeu local, **25580** ; ne pas réutiliser Playit, qui doit continuer à cibler uniquement le serveur original lorsqu'il est actif.

```powershell
$candidate = "$env:LOCALAPPDATA\TLC-Campaign-Aircraft-R1"
# Après avoir lu et accepté https://www.minecraft.net/eula :
$env:EULA = "TRUE"
docker compose -f "$candidate\compose.json" config --quiet
if ($LASTEXITCODE -eq 0) { docker compose -f "$candidate\compose.json" up -d }
Remove-Item Env:EULA
docker compose -f "$candidate\compose.json" logs -f minecraft
```

Attendre `Done` et vérifier qu'il n'y a pas d'erreur NeoForge. Ctrl+C quitte seulement le suivi des logs. Contrôler les quatre JAR et la configuration serveur :

```powershell
docker compose -f "$candidate\compose.json" exec minecraft ls /data/mods
docker compose -f "$candidate\compose.json" exec minecraft sh -c 'grep -E "^(online-mode|enforce-secure-profile|white-list|enforce-whitelist|allow-flight|level-name)=" /data/server.properties'
```

Attendu : les trois JAR Core et `immersive_aircraft-neoforge-1.7.0+1.21.1.jar` uniquement ; authentification, profil sécurisé, whitelist et vol autorisés, niveau world. La configuration suit le [support Modrinth local d'itzg](https://docker-minecraft-server.readthedocs.io/en/latest/types-and-platforms/mod-platforms/modrinth-modpacks/) et ses [propriétés](https://docker-minecraft-server.readthedocs.io/en/latest/configuration/server-properties/). Ne pas ouvrir de port supplémentaire. En cas d'écart, arrêter l'essai et conserver tous les fichiers.

Rejoindre **127.0.0.1:25580** depuis le nouveau profil Prism. Vérifier la progression, les constructions et l'inventaire d'avant sauvegarde. L'OP est une décision de l'hôte (uniquement sur la copie) :

```powershell
docker compose -f "$candidate\compose.json" exec minecraft rcon-cli op Braucks
```

Une fois en jeu, à l'air libre sur une zone dégagée, utiliser dans le chat :

```minecraft
/summon immersive_aircraft:biplane ~ ~1 ~
/summon immersive_aircraft:airship ~ ~1 ~
```

Les commandes correspondent aux identifiants du registre utilisés par le témoin natif ; ne pas les exécuter sur le Core original. Mettre du charbon dans le foyer du véhicule (accroupissement + interaction), monter avec un clic droit et consulter les contrôles du mod. Tester le décollage, le vol, l'atterrissage et la persistance du même appareil après arrêt/redémarrage. Le vol doit rester un essai local, sans changement de règles du serveur d'origine. Ne pas qualifier les commandes ou la compatibilité sur la seule présence du JAR.

## Arrêter et préserver

```powershell
docker compose -f "$candidate\compose.json" stop
```

Ne pas effacer le dossier de copie, ni utiliser la commande Docker prune. La sauvegarde source et le volume original restent distincts. Aucune commande ne promeut cette copie en production, ne transfère un tunnel ni ne remplace le lanceur 0.3.5. Après démarrage, vol, reprise et vérification de la progression, décider explicitement de la promotion en conservant la save d'origine et toutes les copies. Ne pas jouer durablement dans les deux mondes en parallèle (ils divergent).

## Vérifications hors jeu

```sh
python -B pack/build_aircraft.py --check
python -B -m unittest discover -s server -p test_aircraft.py -v
```

Le build est déterministe, les trois références Core restent identiques, la quatrième correspond au profil civil et au verrou historique. Tests : référence altérée, verrou altéré, parité, réseau/volume distincts, restauration/relecture d'une fixture, refus de réécriture ou d'une archive corrompue. Aucun lancement Minecraft, Docker, connexion, vol, ni validation d'une sauvegarde réelle par ces tests.
