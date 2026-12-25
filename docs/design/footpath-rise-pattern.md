# #123 — raccord piéton de relief : monter deux blocs sans marche entière

Le [passage plat court](route-repair-patterns.md) propose un choix de matériaux mais ne traite pas la pente ni les appuis. Ce dessin générique distinct apporte une référence constructive pour une voie piétonne qui doit relier deux niveaux à deux blocs de différence, **uniquement si une vraie reconnaissance montre que ce raccord est utile et peut être réalisé sans dommage**. Une alternative naturelle, un escalier librement conçu, le report ou le détour restent préférables lorsqu'ils présentent moins d'emprise ou de coût. Aucune construction prescrite par une quête.

## Forme relative

L'emprise est de 5 × 11 blocs au sol, dans une hauteur maximale de trois blocs remplis. Les deux bandes latérales de pierre sont des repères visuels ; l'allée centrale de trois blocs est entièrement séparée du choix de matériau. Le niveau du sol conceptuel est y0 ; la surface de marche de chaque rangée dans le dessin, en demi-blocs, vaut :

| z relatif | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Surface (demi-blocs depuis y0) | 2 | 3 | 3 | 4 | 4 | 5 | 5 | 6 | 6 | 6 | 6 |

La hauteur passe donc de 1 à 3 blocs, par quatre transitions géométriques de 0,5 bloc. Les états intermédiaires sont les dalles basses sèches exactes soutenues par un remplissage inerte ; aux autres rangées, la surface est constituée de blocs entiers. La configuration inclut un remblai **théorique** partout sous le passage depuis y0, pas une fondation validée. Les accès restent ouverts aux deux extrémités. Aucun bloc d'air imposé, retrait de terrain, rail, eau, entité, commande, garde-corps physique, éclairage, mécanisme ou données de bloc. La bordure ne protège pas de la chute. Un passage géométriquement à demi-bloc ne qualifie ni marche réelle, ni accessibilité, ni pente maximale, ni roulement, ni collision, ni véhicule ni gain de temps.

```
hauteur de surface relative (profil longitudinal)
3.0                       ┌────────
2.5                 ┌─────┘
2.0           ┌─────┘
1.5     ┌─────┘
1.0 ────┘
    z0                        z10
```

Le [plan de référence](footpath-rise-relative-plan.json) contient exactement 135 cellules et cinq états Vanilla, dont :

| Matériau fini placé | Quantité |
| --- | ---: |
| Briques de pierre (repères et remplissage latéral) | 46 |
| Pierre (remplissage central) | 48 |
| Andésite polie (surface entière) | 21 |
| Dalles basses de briques de pierre | 8 |
| Dalles basses d'andésite polie | 12 |

Il ne s'agit pas d'une recette de fabrication, d'un prix ou d'une demande de financement. Une implantation réelle doit réévaluer chaque placement y compris les cellules déjà présentes, le besoin matériel, les conflits, les appuis et les autorisations.

## Usage et limites avant toute implantation

- Vérifier les deux raccords, l'espace vertical et latéral, les risques de chute et le retour. Le haut et le bas du dessin ne correspondent à aucun terrain réel. Si le propriétaire ne dispose pas d'une observation exacte du sol support, retenir l'observation ou le détour sans construction.
- Ce remblai continu n'est **pas** un pont ou ouvrage hydraulique. Refuser une zone où il obstruerait un cours d'eau, un drainage, un passage ou une construction. Rien ne justifie de créer une excavation ou de combler un cours d'eau pour atteindre la forme.
- L'usage visé est uniquement piéton dans un futur contexte qualifié. Les véhicules, rails et charges nécessitent leurs propres dimensions, appuis et essais ; aucune valeur n'en est déduite. La version libre d'un joueur peut être différente.
- Ne pas installer le plan sur une sauvegarde jouée. Préserver l'atlas d'auteur et l'alpha Core 0.3.5 ; conserver une éventuelle archive de fabrication hors jeu, non implantée. La source publique générique n'est pas une carte ni un emplacement canonique.

**Preuve :** dessin de référence relatif, aucun monde, trajet, pose, appui, test Minecraft ou qualification de circulation.

Une archive privée d'auteur a été fabriquée une seule fois à partir du plan exact (959 octets, un NBT, pack format 48). Relecture indépendante du NBT et des positions/états, sans pose. Le [schéma illustré](footpath-rise-schematic.svg) représente la coupe et l'allée, relu visuellement hors jeu ; ce n'est pas une capture, un résultat de marche ou une donnée géographique.
