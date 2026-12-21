# Narration : ce qui peut être publié

Le [chantier #56](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/56) est distinct du contenu de la campagne. Cette page ne contient aucune donnée canonique.

| Public | Restreint, jamais dans les commits, PR, tickets, artefacts ni logs publics |
|---|---|
| Objectifs de jeu, formats, API, types de déclenchement, rapports agrégés | Bible, pistes écartées, chronologie diégétique complète, cartes et emplacements |
| Tests avec IDs et données inventés pour le test, codes d’erreur génériques | Prérequis concrets, solutions, correspondances d’indices, scripts et contenus réels avant leur révélation |
| Versions moteur et compatibilité de sauvegarde | Correspondance entre identifiants opaques et contenu de campagne, sauvegardes de développement |

Les artefacts publics restent des outils vides ou des exemples factices. Le module de campagne, une fois prêt, doit être distribué séparément, exclusivement vers le serveur contrôlé ; le client ne reçoit que ce dont une personne est censée avoir connaissance. Les ressources d’ambiance non révélatrices peuvent être communes. Ne jamais utiliser un fichier client, une variable d’environnement ou un nom opaque pour y cacher un secret lisible.

Le client, l’exploration et le terrain ne constituent pas une barrière contre une personne qui contrôle le serveur ou possède une copie de la sauvegarde. Sans contrôle de l’hébergement et des sauvegardes de production, on protège la découverte normale, pas contre une inspection administrateur. Ne pas demander de permissions supplémentaires ou d’hébergement avant le besoin. La meilleure séparation est un espace éditorial à accès restreint et, pour le déploiement, un module serveur publié seulement après contrôle de la destination.

## Exigences de tests et de publication

- Le graphe d’exécution utilise des IDs opaques, une version de schéma et un ensemble de faits partagés. Une préférence de présentation individuelle ne décide pas qui a le droit de continuer.
- Un retour après absence donne un carnet neutre par défaut ; l’affichage du détail et les rappels sensibles sont volontaires. Les indices indispensables ne dépendent pas d’une fenêtre fugace ni d’une présence complète du groupe.
- Chaque extension est additive et déclarée par manifeste : espace de noms, plan de migration, dépendances, sauvegarde et retour en arrière vérifiés sur une copie. Pas de génération surprise dans les chunks construits, ni de suppression d’une destination alors qu’un joueur ou une base s’y trouve.
- Tester statiquement les graphes sur des fixtures synthétiques. Les tests fonctionnels publics utilisent eux aussi des données inventées et des messages génériques. Les résultats d’un graphe réel ne sont exportables qu’agrégés, sans nom de nœud, emplacement, état secret ou chemin de déblocage.
- La relecture d’une publication est une validation d’audience. Ne pas promettre qu’un retrait sur la branche principale efface les anciennes révisions Git, forks ou copies.

L’[assurance qualité P0](qa-automation.md) distingue les contrats hors jeu, les GameTests réellement exécutés et les tests de l’expérience vécue à plusieurs.
