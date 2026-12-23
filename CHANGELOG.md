# Changelog

## Alpha privée de développement Core 0.3.5 — 23 décembre 2026

- Premier candidat privé de campagne livré au commanditaire ; paquet de départ contrôlé, même lignée de monde, lanceur fermé puis loopback sur le même volume si les gardes passent. Le monde existant ne doit jamais être réimporté.
- Deux démarrages réels et sauvegardes sur copie isolée, sans joueur ; contrôle externe d'arrêt refusé. Tests hors jeu du lanceur et relecture de l'archive réussis. Pas de qualification Windows/client, restauration du volume joueur ni partie coopérative.
- [Contrat de livraison et évolution](docs/alpha-private-handoff.md), [#346](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/346) encore ouvert. Pas de publication du paquet, du monde ou du scénario.

## Laboratoire indépendant Create 0.1.0 — préqualification, 23 décembre 2026

- Hub et transmission préconstruits, scripts Windows et serveur Docker dédié au laboratoire avec pack Core exact. [Installation](lab/playable/README.md), [release épinglée](lab/playable/releases/core-0.1.0-prequalification.json).
- Arrêt/reprise par vrai levier testé nativement, reset local et redémarrage vérifié ; smoke Docker positif. Aucun clic client, passage réel par dalle ni démarrage Windows constaté. Ni campagne, ni modèle officiel de monde, ni qualification des véhicules.
- [Catalogue](lab/playable/CATALOG.md) 18 stations, prototypes terrestres, ferroviaires et navals distincts ; zéro station pleinement prête selon le contrat strict.
- Reproduction du ZIP livré octet par octet en local et CI : [procédure](lab/playable/releases/REPRODUCE.md) (#302). Sept tests.
- Diagnostic ferroviaire Vanilla réellement exécuté : deux sens distincts, arrêt et reset mêmes UUID, refus de corps étranger ; [rapport](tests/reports/rail290-native-2026-12-23.md). Pas un trajet joueur, train Create ni station déjà disponible.

## Non publié — laboratoire v0.2.0

- Serveur Docker local : Minecraft 1.21.1 / NeoForge 21.1.268. LAB-01 : démarrage et connexion Prism confirmés par l’opérateur. [#6](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/6)
- Packs Create et Core reproductibles. LAB-02 : transmission mécanique confirmée. LAB-03 : démarrage, connexion et première construction seulement. Dépannage ajouté pour un serveur Core ayant chargé le manifeste Create. [#9](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/9)
- Outil hors ligne : archive vérifiable et restauration dans un nouveau dossier, neuf tests par OS (Windows et Ubuntu). Pas de sauvegarde d’un volume Docker réel démontrée. [#13](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/13)
- Prototype hors jeu du carnet des Pionniers : onze assertions ; pas de validation Minecraft. [#12](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/12)
- Profils d’essai Deep Seas et Sodium et prototype datapack ne font pas partie du pack par défaut. Aucun monde officiel publié, aucune performance graphique certifiée.
- [Contrôle de parité du pack (#16)](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/16) : refuse deux archives différentes et deux copies identiques d’un mauvais profil. Cinq tests par OS (Windows et Ubuntu) ; génération ZIP canonique sur les deux plateformes. Ne valide pas la liste de mods chargés dans un client déjà installé.
