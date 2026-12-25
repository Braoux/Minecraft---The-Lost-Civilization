# Budget de distance inverse — hypothèses d'auteur v1

**HYPOTHÈSE, aucune mesure, aucun site, aucun trajet réel, aucun dimensionnement adopté du monde.** L'outil ne reçoit aucune géographie, graine, coordonnées, relief, route, coût d'exposition, véhicule, joueur, identifiant de lignée ou temps mesuré. Les deux exemples sont fictifs, chiffres choisis pour illustrer l'effet de l'incertitude et du budget, jamais extraits d'une vitesse historique ni d'un essai Minecraft. Le résultat ne signifie pas un trajet, une durée probable, une capacité réelle ou une autorisation de construction.

## Pourquoi ce n'est pas la matrice #199

La [matrice de durée d'une excursion (#199)](atlas-trip-timing.md) agrège des intervalles observés et comparables, séparés par niveau de preuve, sans convertir relief ou distance en durée. Ce calcul inverse est distinct : partir d'un budget temporel auteur et d'un intervalle de vitesse explicitement hypothétique, puis calculer une enveloppe numérique de distance. Ne jamais injecter ces sorties comme échantillons #199 ni réutiliser un résultat #199 d'un autre contexte comme vitesse. Le statut de [#123](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/123) ne change pas ; aucun site, échelle mondiale, rôle ou topologie n'est associé à ces chiffres.

## Contrat et calcul

Chaque sens indépendant (aller/retour) fournit une vitesse minimale et maximale en milli-blocs par seconde de simulation (2500 = 2,5 blocs/s), et trois délais supplémentaires min/max : arrêts, virage/manœuvre et ravitaillement. Ne pas compter deux fois une pause dans plusieurs catégories ; le temps réellement en mouvement est le seul quotient distance/vitesse. La halte à destination est séparée et comptée une seule fois dans le budget aller-retour. Toutes les durées sont des secondes **du même chronomètre hypothétique** que les vitesses. Aucun écart simulation / temps mural / réseau n'est modélisé ; on ne promet donc pas des minutes humaines réelles. Des temps non mesurés dans les interfaces réelles doivent rester inconnus.

Notons v0 ≤ v1, h0/h1 la somme des minima/maxima des trois délais d'un sens, [t0,t1] la bande de durée souhaitée et d la longueur hypothétique du trajet réel de ce sens (pas distance euclidienne). Sous l'hypothèse simplificatrice de paramètres positifs et indépendants continus, l'intervalle de temps est [d/v1+h0, d/v0+h1].

- **Possible (intersection)** : il existe une combinaison hypothétique dans la bande. Conditions d/v1+h0 ≤ t1 et d/v0+h1 ≥ t0. En blocs entiers, dmin = max(0,ceil((t0−h1)v0)), dmax = floor((t1−h0)v1).
- **Robuste conditionnel** : toutes les combinaisons de la boîte d'hypothèses sont dans la bande. Conditions d/v1+h0 ≥ t0 et d/v0+h1 ≤ t1. dmin = max(0,ceil((t0−h0)v1)), dmax = floor((t1−h1)v0). Intervalle vide si incompatible. Ce calcul ne donne aucune probabilité ni garantie hors des bornes d'entrée. Les garanties restent purement arithmétiques.

Les longueurs possibles/robustes de chaque sens sont foncièrement distinctes. Elles sont ensuite couplées par la borne de durée aller + halte + retour ≤ horizon. Le mode possible emploie, pour chaque distance, le **minimum atteignable dans la bande** max(t0,d/v1+h0), et la halte minimale ; cela évite de compter un trajet plus rapide qui échouerait au seuil inférieur. Le mode robuste emploie d/v0+h1 et la halte maximale. Les projections conjointes sont calculées en laissant l'autre sens à sa distance admissible minimale, parce que les temps pertinents croissent monotonement. **Ce ne sont pas un rectangle de paires simultanément garanties.** Les deux maxima peuvent dépasser l'horizon ensemble ; choisir une paire et recontrôler l'inégalité avec les deux distances. Le modèle ne choisit aucun itinéraire ni distance effective, pas même si un intervalle existe. Une longueur nulle éventuellement admissible n'est pas une route.

Bornes de calcul : 8 scénarios, entrée 16 KiB, vitesses 0,001 à 100 unités de simulation/s, durées 0 à 14 400 s et horizon positif ≤14 400 s ; distances bornées à 100 000 blocs comme limite administrative du calcul, pas portée physique. Arithmétique Fraction exacte, découpe entier ceil/floor, rapport de secondes rationnel. Aucun import de données natives, pas de régression/test/génération/hôte. Le calcul a été effectué sur l'[exemple d'hypothèses](../../examples/atlas-inverse-travel-budget.json) et le [résultat exact](../../examples/atlas-inverse-travel-budget-result.json) est conservé. Commande depuis la racine du dépôt :

```sh
python3 -B tools/atlas-inverse-travel-budget.py < examples/atlas-inverse-travel-budget.json
```

## Résultat fictif, exploitable pour décider d'un budget et non d'une carte

| Hypothèse indépendante | Aller | Retour | Halte | Horizon |
|---|---|---|---|---|
| Forme piétonne arbitraire | 2,5–3,5 b/s ; 6–12 min ; arrêts/manœuvre/ravitaillement 60–180 s | 1,8–2,8 b/s ; 7–15 min ; délais 60–180 s | 2–4 min | 28 min |
| Autre moyen très incertain, sans type de véhicule revendiqué | 4–7 b/s ; 6–10 min ; délais 90–240 s | 2,5–5 b/s ; 7–11 min ; délais 90–300 s | 2–4 min | 24 min |

Dans la première hypothèse, enveloppes robustes séparées 1050–1350 et 1008–1296 blocs. Avec horizon commun, projections robustes réduites 1050–1300 et 1008–1188 : prendre simultanément 1300 et 1188 donnerait un pire temps hypothétique de 1780 s, supérieur à 1680. Le couple des minima 1050 et 1008 a un pire temps hypothétique de 1580 s. En possible (intersection), les projections sont 450–2310 et 432–2352, mais leur double maximum nécessite au moins 1740 s dans les bandes et ne tient pas non plus dans l'horizon. Cela rend la nécessité de composer les deux sens concrète. On peut adopter pour discussion un objectif de temps avant de choisir une longueur, mais aucune de ces distances n'est choisie pour un lieu.

Dans la seconde hypothèse, projections possibles 480–3570 et 300–2850, pourtant **aucune longueur robuste** pour l'un ou l'autre sens avec ces bandes et incertitudes. Le gain supposé de vitesse n'autorise donc pas de déduire une plus grande carte ni un meilleur voyage. Il faut ajuster la bande temporelle ou réduire l'incertitude avec une observation réellement comparable, et recalculer avant toute proposition d'échelle. Ce n'est pas un diagnostic du fonctionnement des véhicules.

## Usage ultérieur

Le propriétaire peut fixer des budgets d'expérience (aller, exploration, retour, horizon), puis considérer uniquement des distances observées sur des itinéraires authentiquement admissibles, et des bornes de vitesse/arrêts de même protocole, medium, charge, environnement et party size. Il faudra déterminer comment construire ces bornes à partir de véritables observations ; le présent outil ne l'effectue pas. Si elles manquent, garder le placement et l'échelle HOLD. Toujours conserver trajet aller et retour distincts, no-work, et ne jamais sacrifier liberté de jeu, retour ou protection pour atteindre une durée.

Provenance : distinction entre le contrat public #199 et les objectifs de conception #123. Les deux exemples sont des hypothèses synthétiques indépendantes. Les résultats ne doivent pas être associés à un atlas réel, une région, un véhicule ou un essai d'utilisation. Aucun Minecraft ; aucun test ou vitesse observée revendiquée.
