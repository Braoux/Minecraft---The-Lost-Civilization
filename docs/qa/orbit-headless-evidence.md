# Banc orbital sans joueur : résultat vérifié

Le [job GitHub Actions 156960488540](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/50854701631/job/156960488540) du 21 décembre 2026 a terminé avec succès au commit QA `1046a68e4e4d056292a56d819cd56c60ba4030ca`, descendant direct de `38cb85e5411061af124a878bdf67112a7d814a2d`. Il s’agissait d’un envoi QA unique sur un runner Linux hébergé par GitHub et d’un monde neuf, sans ouverture de port hôte. Le [brouillon inerte #65](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/65) est la référence de conception, pas un déclencheur du test.

- Deux conteneurs distincts ont atteint `Done` avec le même monde jetable. Les trois fichiers Core ont correspondu à leurs empreintes verrouillées à chaque démarrage ; les métadonnées NeoForge 21.1.268 attendues étaient présentes.
- `execute in` a lu le plancher attendu dans la dimension du banc. Une sentinelle par dimension a ensuite été vérifiée : chacune était présente dans sa dimension et absente au même point de contrôle dans l’autre dimension.
- Après sauvegarde, arrêt propre et démarrage à froid du second conteneur, les deux sentinelles étaient encore à leur place **sans être réécrites**. Ce résultat porte sur ces points de contrôle, pas sur tous les blocs ou les mondes existants.

Aucun joueur, trajet et retour en jeu, vaisseau, transfert d’inventaire joueur, multijoueur, rendu ou performance n’a été testé. Aucun monde ni log brut publié. Aucun contenu de campagne chargé. Réf. #56.
