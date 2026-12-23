# Revue de raccord de drainage déclaré

Le contrôle assemble deux diagrammes d'auteur validés par [le vérificateur de drainage](atlas-drainage-review.md), sans modifier les documents d'origine. Il couvre une lisière entière alignée à l'est ou au sud. Une liaison explicite relie une sortie d'extension à la tuile adjacente exacte, jamais à une destination choisie automatiquement. Les deux diagrammes doivent référencer la même révision, le même monde, la même dimension et le même niveau de mer. Leurs empreintes et couches de relief restent distinctes et liées au rapport.

Une ouverture qui donne sur la lisière devenue intérieure mais n'a pas de raccord produit `held-unpaired-seam`. Ce refus conservateur intervient **avant** l'analyse du graphe composé : un dossier incomplet peut également contenir un cycle transfrontalier non diagnostiqué. Il ne faut donc pas interpréter ce statut comme une absence de cycle. Quand toutes ces ouvertures sont réglées, le vérificateur existant contrôle de nouveau le graphe complet. Une sortie extérieure inconnue ou d'extension garde tout son amont en attente.

Le JSON d'entrée contient `version: 1`, `axis: east|south`, `retained` et `addition` (chacun avec son `diagram` et l'`expected_evidence` issu du vérificateur), et `joins` (liste de `from_side: retained|addition` et `slot`, indice local commençant à zéro le long de la lisière). Le rapport ne révèle que des agrégats et une empreinte, sans autorité de déploiement.

```bash
python3 -B tools/atlas-drainage-seam-review.py < diagrammes.json
python3 -B tests/test_atlas_drainage_seam_review.py
```

Hors jeu : aucune preuve de débit, profondeur, parité avec le terrain généré, praticabilité ou temps de trajet. Les tests sont synthétiques. Ne pas publier des sorties dérivées de données privées sans revue d'audience.
