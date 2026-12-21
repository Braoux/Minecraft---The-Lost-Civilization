# Changelog

## Non publié — laboratoire v0.2.0

- Serveur Docker local : Minecraft 1.21.1 / NeoForge 21.1.268. LAB-01 : démarrage et connexion Prism confirmés par l’opérateur. [#6](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/6)
- Packs Create et Core reproductibles. LAB-02 : transmission mécanique confirmée. LAB-03 : démarrage, connexion et première construction seulement. Dépannage ajouté pour un serveur Core ayant chargé le manifeste Create. [#9](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/9)
- Outil hors ligne : archive vérifiable et restauration dans un nouveau dossier, neuf tests par OS (Windows et Ubuntu). Pas de sauvegarde d’un volume Docker réel démontrée. [#13](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/13)
- Prototype hors jeu du carnet des Pionniers : onze assertions ; pas de validation Minecraft. [#12](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/12)
- Profils d’essai Deep Seas et Sodium et prototype datapack ne font pas partie du pack par défaut. Aucun monde officiel publié, aucune performance graphique certifiée.
- [Contrôle de parité du pack (#16)](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/16) : refuse deux archives différentes et deux copies identiques d’un mauvais profil. Cinq tests par OS (Windows et Ubuntu) ; génération ZIP canonique sur les deux plateformes. Ne valide pas la liste de mods chargés dans un client déjà installé.
