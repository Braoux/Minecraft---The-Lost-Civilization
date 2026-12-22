# Contrats d'auteur et d'observation — preuve limitée

Ce lot ne contient pas la campagne, ses données ou une sauvegarde. Il est lié aux chantiers #123, #118, #32, #56 et #124.

| Livrable | Contrôle effectué | Ne prouve pas |
|---|---|---|
| `runtime/atlas` 0.1.1 | Sources du runtime générique réellement compilé ; banc de new-world natif privé | Carte officielle, bloc individuel hors échantillon, migration, rendu |
| `tools/atlas-corridor-contract.py` | 10 tests synthétiques du grade, des bornes d'influence, de l'immuabilité et des réserves hydrologiques | Géométrie du véhicule, autorisation, coût, construction native |
| `tools/expedition-observation-contract.py` | 21 tests synthétiques des observations inconnues, périmées, volontaires, divergentes et du partage révocable | Jeu réel, authentification, stockage, conditions secrètes ou causalité |

Les références et profils des fixtures sont génériques et sans contenu canonique. Les données privées restent séparées. La comparaison d'une collection de lectures est une opération facultative et ne déclenche pas la progression.

## Exécuter

```sh
python3 -B -m unittest discover -s tests -p 'test_atlas_corridor_contract.py'
python3 -B -m unittest discover -s tests -p 'test_expedition_observation_contract.py'
```

Le build du runtime est indiqué dans son README. Ne pas redistribuer les dépendances tierces ou les archives d'auteur. Ne jamais utiliser un essai d'auteur en substitution à une instance déjà jouée. Les critères de vraie traversée, de durée, de client authentique, de coopération et de performances restent distincts.
