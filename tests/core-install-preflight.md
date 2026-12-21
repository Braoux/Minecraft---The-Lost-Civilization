# Installation Core sans démarrer le jeu

Le test CI lance uniquement `mc-image-helper install-modrinth-modpack`, le même sous-programme utilisé par [l’image itzg épinglée](https://github.com/itzg/docker-minecraft-server/blob/2026.12.0/scripts/start-deployModrinth), à la place du point d’entrée serveur. Il télécharge les dépendances dans un dossier temporaire, depuis l’archive Core construite sur le commit testé. [La procédure officielle NeoForge](https://docs.neoforged.net/user/docs/server/) sépare l’installation et le démarrage soumis à l’EULA.

Le test compare les trois JAR installés avec les tailles et empreintes de l’index et cherche les arguments de lancement de NeoForge 21.1.268. Il refuse un monde présent, un fichier de configuration serveur inattendu ou une EULA à vrai. Aucun port n’est publié, aucun compte ni secret utilisé et aucun jeu de données ni binaire n’est conservé comme artefact. Le conteneur télécharge les dépendances via le réseau du runner.

Même si ce test passe, il ne prouve ni le démarrage de Minecraft, ni le chargement effectif des mods, ni leur comportement en jeu, ni les performances du client. L’opérateur doit accepter l’EULA personnellement avant tout démarrage sur son environnement.
