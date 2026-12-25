# #520 / #123 / #120 — atelier ouvert de préparatifs et de retour

**Une proposition de construction Vanilla+, pas une base imposée.** Le foyer construit par les joueurs reste le leur. Cet atelier de menuiserie et de logistique peut servir de référence visuelle ou de point de départ facultatif à reproduire à la main. Il est distinct des abris de bivouac, du potager, du coin d’exposition et du pupitre de rôle. Il ne contient aucun lieu ou indice de campagne.

## Design

Une halle ouverte, à toit sombre rythmé par des poutres de sapin et un socle de pierre. L’emprise relative totale est de **13 × 11**, neuf blocs de hauteur maximum (y0–8). Le plancher de 11 × 9 a une bordure en briques de pierre et une allée traversante claire de trois blocs (x5–7, z1–9, y au-dessus du sol), avec **deux accès ouverts opposés**. Six poteaux se trouvent le long des côtés, les trois traverses restent à y5, et les plans de travail des quatre baies sont sur les côtés, à y1. Les blocs du toit sont des planches inertes ; l'effet visuel, l'appui terrain, la météo réelle et l'accessibilité du corps restent à vérifier une fois l'implantation autorisée.

Plan schématique (vue au niveau du plancher, hors toiture) :

```
P+..:::..+P
|bbb:::bbb|
|...:::...|
|...:::...|
P...:::...P
|...:::...|
|...:::...|
|bbb:::bbb|
P+..:::..+P
```

- P : poteaux latéraux de pierre et bois. b : trois dalles hautes par baie. + : signal de bordure. : : allée centrale.
- Les cases libres ne sont ni à creuser, ni à effacer ; le plan ne prescrit aucune écriture d’air ou de déplacement de bloc appartenant à autrui.
- Les établis fonctionnels, fours, contenants, table de cartographie, cadres et autres objets ne sont pas inclus ; le joueur place manuellement ce dont il a besoin dans sa propre construction, en gardant passages et accès dégagés. Ne rien préremplir, attribuer ou retirer. Aucun coffre Vanilla n'est une protection privée.

## Quatre usages complémentaires mais facultatifs

| Baie | Usage ordinaire au départ | Au retour |
| --- | --- | --- |
| Orientation | Préparer ses cartes et repères manuels, envisager une alternative | Relire uniquement les observations que chacun souhaite partager |
| Matériaux | Choisir le bois, la pierre et le matériel d'un éventuel ouvrage | Trier ses propres ressources ou déposer une contribution explicitement convenue |
| Équipement | Préparer son équipement, outils et composants utiles | Réparer ou ranger les objets dont on est propriétaire |
| Vie quotidienne | Préparer ses provisions avec les recettes Vanilla disponibles | Manger, discuter ou poursuivre sa construction sans obligation |

Ces quatre usages ne sont **pas** les quatre postes d’un véhicule, ni des rôles exclusifs, ni une source de crédit de progression. Une personne peut se servir d’une seule baie ou organiser autrement sa maison ; quatre personnes peuvent choisir de se répartir les tâches, sans présumer une capacité ou coopération mesurée. Le plan du bâtiment ne qualifie ni accès aux contenants, ni cheminement simultané, ni stockage de matériel, ni protection contre intempéries ou grief. Les opérations du foyer sont volontaires. Les garde-fous du carnet, de la propriété, du financement et des observations restent indépendants.

## Fabrication

Le plan générique associé `expedition-hall-relative-plan.json` est une palette Vanilla inerte de 327 cellules : 42 briques de pierre, 42 planches de chêne, 21 pierres lisses, 63 bûches de sapin écorcées (axes exacts), 48 planches de sapin, 99 planches de chêne noir, 12 dalles hautes de pierre lisse. Ce sont des comptes de blocs **placés dans le plan**, et non un devis de fabrication complet (recettes, outils, pertes, matériaux au sol et fonctionnels exclus).

Réutiliser exclusivement le compilateur de structures d’auteur existant, sans élargir sa palette. Aucun mécanisme actif, entité, block entity, coffre, recette, datatag de progression, commande ou emplacement réel. Une seule structure relative ; un joueur peut reproduire des éléments du dessin ou l'ignorer. Garder l'archive de fabrication privée et non installée. Les éventuels droits de pose, l'emprise, le sol porteur, la circulation, la convivialité et la sauvegarde demeurent des portes distinctes. Aucun lancement, test Minecraft ni modification d'alpha pendant la pause.

Le 25/12, le compilateur historique exact a fabriqué **une archive privée de 1 533 octets** à partir de cette source. La relecture indépendante du NBT confirme 327 cellules exactement égales au plan, neuf états de palette, DataVersion 3955, pack format 48, aucune entité ou donnée de bloc. Le fichier contient deux membres, aucune fonction. Ce résultat porte uniquement sur la fabrication et la conservation, pas sur un abri effectivement installé ou utilisable.

### Vue d’auteur du dessin

[Schéma axonométrique et plan de circulation](expedition-hall-schematic.svg) : deux vues du même modèle (complet et coupe sans toiture/poutres), plan et quantités. Le dessin est construit à partir des 327 cellules du JSON relatif public, relu visuellement hors jeu. Les couleurs sont conventionnelles et ne simulent ni les textures Minecraft ni des performances graphiques. Ce support explique la construction sans révéler un site ou une scène et n'est pas une capture de jeu.
