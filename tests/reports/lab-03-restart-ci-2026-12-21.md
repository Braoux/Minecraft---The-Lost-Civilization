# LAB-03 — retour du même véhicule après un arrêt propre

[Run réel 50844539005](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/50844539005) ; révision `09fa8768b7e714910e757e128bb9d67f1b8714fe`. Deux conteneurs distincts, mêmes versions et même répertoire jetable, aucun port publié ni joueur connecté. La chaîne vérifie l’assemblage initial et sa position, exige un `save-all flush` et un arrêt propre, puis fait rouvrir le même monde au second conteneur. Le second contrôle impose la zone chargée, la source libérée, une seule structure Sable et la concordance avec l’UUID d’origine.

**Résultat :** persistance sur redémarrage propre du même monde. Ni copie d’archive, ni crash brutal, ni déplacement, ni passager, ni rendu validés par cet essai. [Rapport JSON](lab-03-restart-ci-2026-12-21.json). LAB-03 agrégé reste partiel ; #4 reste ouvert.
