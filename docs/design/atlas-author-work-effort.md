# #123 — L'effort d'un chantier facultatif comparé au détour naturel

Un raccord de relief, un petit pont, un rail ou un relais ne doit pas devenir une obligation de campagne ni demander des heures de collecte sans bénéfice pour les joueurs. Le [devis matériel](atlas-author-masonry-nomenclature.md), les [vagues de ravitaillement](atlas-author-relay-waves.md), le [budget de distance](atlas-inverse-travel-budget.md) et les [temps de trajet réellement constatés](atlas-trip-timing.md) existent déjà et restent séparés. Ce calcul compare une option « ne rien construire » à une option d'ouvrage **pour le même service librement choisi** (par exemple effectuer régulièrement le même aller-retour), avant d'envisager de préparer les ressources. Aucun trajet réel ni site n'est fourni. Le choix possible demeure de ne rien construire, même avec un budget favorable.

## Hypothèses, et non mesures

L'unité est la **personne-minute d'effort total** : deux personnes mobilisées dix minutes correspondent à vingt personnes-minutes, pas à une attente de vingt minutes. Le propriétaire du scénario doit définir des activités non chevauchantes pour chaque personne, conserver le même besoin et le même service entre options et ne pas compter automatiquement le temps d'un joueur absent. Des temps simultanés de personnes distinctes s'additionnent, mais ne permettent pas de déduire une durée d'expédition ou un calendrier. Les intervalles entiers min/max sont des hypothèses plausibles déclarées, ni probabilités ni estimations dérivées de distances ou de vitesse. Tout terme inconnu doit rester null ; zéro n'est admissible que comme hypothèse explicitement nulle.

- Coût initial ponctuel = préparation + acheminement + construction, y compris les efforts des joueurs qui choisissent réellement de participer.
- Aller et retour indépendants pour chaque option. Entretien éventuel par aller-retour compté séparément, sans imposer de panne ou tâche automatique. Arrêts, charge, conditions et niveau de service doivent être comparables ; si non, ne pas utiliser l'outil.
- Horizon fictif de 1 à 1 000 allers-retours identiques par service. Hypothèse que les mêmes bornes s'appliquent à chacun, sans déduire indépendance statistique ni disponibilité réelle. Pas de valeur temps, récompense, recette, paiement, usure ou stock inventé.
- Économie par aller-retour = effort de l'option naturelle moins (effort de l'option ouvrage + entretien). Les extrêmes de différence sont calculés prudemment (min moins max / max moins min). Au bout de N allers-retours, soustraire l'investissement ponctuel.
- Seuil optimiste de compensation : plus petit entier N positif où le meilleur gain déclaré compense le plus faible effort initial. Seuil garanti **au sens du modèle déclaré seulement** : plus petit entier N positif où le plus faible gain compense le plus fort effort initial. Un seuil null signifie qu'il n'est pas atteignable sous les bornes considérées, pas que l'ouvrage n'a aucune utilité réelle. Une égalité n'est pas une économie positive. Le seuil peut dépasser l'horizon demandé. « Possible » n'est pas une preuve d'existence en présence de corrélations entre hypothèses.

## Exemple public strictement fictif

| Effort (personnes-minutes) | Hypothèse |
| --- | ---: |
| Aller / retour naturel (chacun) | 14–18 |
| Aller / retour ouvrage (chacun) | 8–10 |
| Préparation / acheminement / construction | 15–20 / 10–15 / 20–25 |
| Entretien par aller-retour | 1–2 |
| Horizon de choix | 8 |

L'effort naturel répété est [28,36], l'option ouvrage [17,22], l'économie possible par aller-retour [6,19] et l'investissement initial [45,60]. Après 8 cycles, gain net compris entre −12 et +107 : incertitude, **ni ordre de construire ni rejet**. Seuil favorable hypothétique dès 3 cycles, compensation pour toutes les valeurs déclarées à 10 cycles. Si les joueurs préfèrent explorer naturellement, garder leurs objets ou si les conditions réelles diffèrent, le possible bénéfice logistique ne supplante pas leurs choix. Cette arithmétique représente la main-d'œuvre abstraite et non une durée réelle du jeu.

Reproduction depuis le dépôt, sans monde ni fichier créé :

```sh
python3 -B tools/atlas-author-work-effort.py <<'JSON'
{"schema":"tlc-author-work-effort-v1","kind":"hypothesis-only","comparison":"same-purpose-no-work-vs-optional-work","roundtrips":8,"no_work":{"outbound":[14,18],"return":[14,18]},"optional_work":{"outbound":[8,10],"return":[8,10]},"one_time":{"prepare":[15,20],"transport":[10,15],"build":[20,25]},"upkeep_per_roundtrip":[1,2]}
JSON
```

Entrée bornée et schéma exact sans ID joueur, coordonnée, carte, contenu canonique ni autre voie d'accès. Sortie agrégée, inconnus explicitement signalés, refus neutre des comparaisons malformées. Aucun appel de mod, runtime, économie, oracle de disponibilité, transfert, devis autorisé, plan de travail ni dépendance sur la campagne. Les données d'un vrai groupe restent sous sa garde. Les tests ordinaires Python du workflow atlas n'évaluent que l'arithmétique et les refus synthétiques ; aucune validation de #123 c11 entière, coût réel, utilité vécue ou qualification physique. L'alpha, les sauvegardes et la pause d'essais sont intacts.
