# TLC — essai privé schéma 7 : train habitable et sol 64 RPM

**Préqualification expérimentale, pas une version de campagne ni une preuve de gameplay.** Le grand dirigeable est présent comme banc stocké au repos ; aucun accès ni pilotage de ce dirigeable n'est activé. La campagne et les anciennes cartes restent distinctes.

1. Décompresser dans un dossier neuf, ne pas remplacer une ancienne installation. Volume Docker dédié `tlc-unified-stock7-target-trial`. Démarrer Docker Desktop Linux local.
2. Lancer DEMARRER.bat ; saisir 1–4 pseudos Minecraft Java réellement autorisés. Attendre la confirmation. Si 25579 est déjà utilisé, arrêter proprement l'ancien laboratoire via **son propre** lanceur. Ne supprimer aucun volume.
3. Rejoindre dans l'unique profil Prism correspondant au fichier joint `TLC-Lab-Unifie.mrpack` : Minecraft 1.21.1 / NeoForge 21.1.268. Si ce profil est déjà installé, le réutiliser ; sinon importer le fichier dans une nouvelle instance. Adresse locale **127.0.0.1:25579**. Pas de LAN, Playit, accès externe ni admin. Le réseau privé Docker NAT n'est pas une liste blanche des destinations sortantes ; l'authentification Minecraft et les téléchargements officiels nécessitent Internet. La qualification Windows/Docker de ce nouveau paquet, y compris les options effectives du tmpfs, reste à effectuer.
4. Au hub, mains vides et clic droit au centre de la dalle ciblée train ou sol. Les autres bancs ne font pas partie de cet essai.

**Train (5 min à deux)** : entrer au banc train Create. Un conducteur utilise les commandes natives ; le passager essaie de marcher et ouvrir le tonneau pendant le déplacement. Le conducteur arrête à une station ; descendre naturellement, revenir par la dalle de retour. En solo, employer le programme natif stocké sur le conducteur plutôt que tenter de marcher en gardant la commande manuelle. Ranger le programme terminé ; ne pas abandonner le train en mouvement.

**Sol (5 min, un joueur)** : arriver avec inventaire entièrement vide. Un charbon existant est fourni du stock, pas de menu de coffre. Sélectionner une case vide si nécessaire pour s'asseoir ; allumer le moteur avec le charbon, mains vides pour la conduite. Attendre la transmission réelle ; libérer les freins uniquement depuis le siège lorsque la transmission est prête. Essayer de conduire tout droit puis un virage ; remettre les freins. La protection de test remet les freins après 20 secondes de libération, perte du siège/opérateur ou limite de zone ; ce n'est pas une preuve de bonne distance de freinage. Une fois immobile, essayer la descente native puis le retour. Si bloqué, arrêter au lieu de forcer.

Terminer via ARRETER.bat (le relais est fermé et revérifié avant l'arrêt normal ; si cette fermeture n'est pas confirmée, arrêt d'urgence non qualifié, carte conservée). Attendre le rapport `rapports/tlc-session-<UUID>.json` et envoyer uniquement ce fichier. Il enregistre les résultats natifs d'entrée/retour des bancs réellement visités (éventuellement Create/wagon), l'état de fin et des identifiants synthétiques. Il **ne mesure ni vitesse, trajectoire, direction, freinage, marche à bord ni interactions du train** ; ces comportements relèvent des retours humains.

- Train : as-tu pu marcher et ouvrir le tonneau pendant que quelqu'un d'autre conduisait ?
- Sol : direction fonctionnelle, vitesse suffisante, freinage et descente possibles ?

Ne jamais envoyer les logs privés. Si lancement/arrêt refuse sans rapport, envoyer une capture du message d'erreur, conserver la nouvelle carte, ne pas effacer de volume ni modifier une sauvegarde précédente.
