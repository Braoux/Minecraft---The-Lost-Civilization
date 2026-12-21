# LAB-09 — archive d’un monde Core ouvert dans un autre conteneur

[Run réel 50845478800](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/50845478800) ; révision `f574464efabbaaaeca407876a06f5a5f83f816c3`. Monde jetable neuf, assemblage Sable créé et identifiant observé avant arrêt propre. Sauvegarde, vérification puis restauration des **44 fichiers** dans une nouvelle destination. L’inventaire par empreinte couvre les fichiers du monde et du stockage Sable, et la source est contrôlée inchangée à la fin.

Le deuxième conteneur ne monte que la nouvelle racine. Après ouverture, les contrôles retrouvent le marqueur, la source vacante et exactement un sous-niveau Sable portant l’identifiant initial. Il s’agit d’une restauration depuis l’archive, et non d’un simple réamorçage du volume d’origine. Aucun joueur, aucun port publié ni monde personnel.

**Limites :** la copie d’un monde laboratoire et son châssis sont validés ; pas d’inventaire joueur, de reprise après crash brutal, de politique de sauvegardes périodiques ni de performances validés. [Rapport JSON](lab-09-archive-ci-2026-12-21.json).
