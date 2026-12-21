# GameTest — placement borné en Minecraft, 21 décembre 2026

**Résultat réel : 1 test requis passé**, en Minecraft Java 1.21.1 / NeoForge 21.1.268. [Run 50846182683](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/50846182683), commit d’exécution `171b4181e135637f3217451048fc5249a80855ea`, module relu `a4219acf5d1c5338d3349be9da7c622ab5b6b90a`. Dépendances préparées avant lancement et présence confirmée hors ligne. Pendant le jeu, espace réseau séparé avec boucle locale seulement.

Dans la structure originale, le test localise le bloc de contrôle, en lit le décalage, puis vérifie la pierre témoin et les deux cases vides. Il pose une planche dans une seule case et confirme que l’autre reste intacte. La preuve vient du rapport GameTest (`All 1 required tests passed`) et du contrôle indépendant de l’exécuteur, pas du seul code retour shell.

Le [premier essai réel](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/50844627336) avait échoué au tick 0 en lisant le bloc de contrôle à l’origine du test. La [correction #45](https://github.com/Braoux/Minecraft---The-Lost-Civilization/pull/45) conserve les assertions et remplace l’hypothèse d’origine par l’offset du gabarit.

Ce test ne contient pas les mods Core ni les tests du moteur, ne vérifie ni locomotion, ni joueurs, ni graphique. La suite moteur alimenté/témoin est suivie dans [#38](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/38).
