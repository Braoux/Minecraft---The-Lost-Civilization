# Laboratoire spatial TLC — Ad Astra stock (préqualification 0.1.0)

**Banc indépendant, prêt pour un premier essai local.** Fusée civile d'exploration stock préassemblée, aire native (9 parties), réservoir plein dans le monde fourni, panneaux. Ce n'est pas le futur vaisseau coopératif à quatre postes ni une sauvegarde de campagne.

## Démarrer

1. Décompresser ce ZIP dans un nouveau dossier.
2. Docker Desktop doit être démarré, en mode Linux (Engine 28+). Python 3.10+ avec le lanceur `py` est requis.
3. Dans Prism Launcher, importer `tlc-ad-astra-stock.mrpack` comme **nouvelle instance séparée**. Minecraft 1.21.1 / NeoForge 21.1.268 / Java 21 ; quatre mods officiels exacts, téléchargés à l'installation, aucun JAR tiers fourni.
4. Double-cliquer sur `Start-SPACE.bat`. Au premier lancement uniquement, fournir 1 à 4 vrais pseudos Minecraft Java séparés par des virgules. Attendre la confirmation de démarrage (le premier téléchargement et l'installation peuvent prendre plusieurs minutes).
5. Lancer l'instance Prism et ajouter le serveur `127.0.0.1:25582`. Le serveur reste local, avec authentification, liste blanche et aucun OP. Ne pas ouvrir de port réseau externe.
6. Explorer le banc et utiliser les commandes stock du jeu et les panneaux. **Ne pas placer de redstone près de l'aire** : le mod peut déclencher le départ. Aucun départ, trajet, arrivée, équipement ou oxygène n'a encore été qualifié.

## Arrêter et recommencer

`Stop-SPACE.bat` envoie l'arrêt stock Minecraft. Chaque nouveau lancement crée un banc neuf depuis la sauvegarde vérifiée et conserve l'ancien volume, sans reprendre automatiquement la progression. Ce banc créatif est réinitialisable, jamais une sauvegarde de campagne. Ne pas supprimer les volumes Docker ni réutiliser cette sauvegarde avec la campagne.

## Ce qui a réellement été vérifié

Deux démarrages natifs fermés : même identité de véhicule et même carburant, zéro joueur, aucun départ. Un démarrage Docker stock fermé sur le même chemin du lanceur : aire 9 blocs, deux blocs-panneaux, même identité et plein après sauvegarde puis arrêt propre, zéro joueur/port publié, ressources temporaires nettoyées. Exécutions GitHub Actions 51428238260 et 51437292074. Mode Windows/Prism, connexion authentifiée, interaction pilote, vol spatial et quatre rôles actifs restent **à tester**. Aucun résultat de jeu ou de joueur n'est revendiqué.
