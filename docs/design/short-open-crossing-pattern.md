# #123 — petite traversée piétonne, espace central non écrit

Les modèles de [passage plat](route-repair-patterns.md) et de [raccord en pente](footpath-rise-pattern.md) ne sont pas des ponts et ne conviennent pas en présence d'un vide ou d'un écoulement à préserver. Cette troisième référence propose une forme relative distincte : deux culées aux extrémités, un tablier piéton et un espace central que le fichier ne remplit pas. **Ni la nécessité de l'ouvrage ni un emplacement ne sont présumés.** Les joueurs peuvent préférer un autre chemin, une autre construction ou le retour.

## Forme prévue

5 blocs de large × 13 de long × 5 de haut dans le repère du dessin. Les appuis d'auteur sont uniquement modélisés aux rangées 0–2 et 10–12, de y0 à y2. Deux courtes amorces latérales d'une cellule haute prolongent ces formes à z3 et z9, x0 et x4, y2. Le tablier continu est à y3 : surface horizontale à +4 blocs du datum relatif ; le raccord aux deux rives situées à cette hauteur est **une condition future**, pas une observation réelle. L'allée utilisable dans le dessin a trois blocs centraux, et les côtés portent des dalles basses de repère à y4. Ce ne sont pas des garde-corps vérifiés.

La zone centrale x1–3, z3–9, y0–2 (63 cellules) **n'a aucune écriture** ; au milieu z4–8, les cinq colonnes sur ces trois niveaux restent également non écrites (75 cellules, dont une partie recoupe la première zone). Un fichier de structure sans bloc dans ces cellules ne prouve en rien qu'elles sont vides en réalité : ce ne sont ni des instructions de creuser, ni des garanties de débouché ou de passage d'eau. Les autres espaces non écrits restent aussi sous protection du futur propriétaire.

| Bloc fini placé | Quantité |
| --- | ---: |
| Briques de pierre (culées, amorces, bord de tablier) | 84 |
| Pierre (remplissage des seules culées) | 36 |
| Andésite polie (allée du tablier) | 39 |
| Dalles basses sèches de briques de pierre (repères) | 26 |
| **Total** | **185** |

La source [relative générique](short-open-crossing-relative-plan.json) ne contient que quatre états Vanilla inertes : aucun rail, commande, fluide, air imposé, entité ou donnée de bloc. Le dessin ne contient pas de géométrie ou mécanisme de Create, ne décrit pas une charge admissible, une fondation, une résistance, une capacité de navire ou un droit de déplacement.

## Avant toute utilisation

- Si un vrai site autorisé nécessite une traversée, observer indépendamment les rives, les niveaux, les fondations/supports, l'accès et les dégagements, l'évacuation et le retour. Les deux culées dessinées ne sont pas automatiquement constructibles. Ne pas réécrire les constructions, vider un volume pour correspondre au dessin, combler de l'eau, retirer de la végétation de joueur ou sacrifier un refuge.
- Exiger une vraie étude d'écoulement et d'emprise avant tout ouvrage près de l'eau ; ne pas assimiler un espace relatif non écrit à une capacité hydraulique. Les formes latérales peuvent présenter un danger ou obstruer le courant si le site réel diverge. Choisir un autre trajet si le contrôle ne suffit pas.
- La faible bordure ne garantit pas la protection. Le passage piéton, les accès, la sécurité, l'accessibilité et le retour ne sont pas établis. Pas de preuve pour animaux, véhicules, trains, profondeur ou charge.
- La préparation matérielle n'est pas un devis ni un objet remis au joueur, et le plan ne pose rien. Si un groupe choisit de construire, il garde ses matériaux et la décision sur l'ouvrage. Ne pas utiliser cette proposition comme indice narratif ou disposition d'un site canonique.

**Preuve :** dessin de référence autonome hors jeu. Aucune implantation, lecture de monde, mesure de trajet, appui réel, circulation, hydrologie ou test déduite.

Une archive privée d'auteur de 1 098 octets a été fabriquée une seule fois à partir du plan exact. La relecture indépendante du NBT (DataVersion 3955, pack format 48) confirme les 185 positions et quatre états du plan, aucune entité ou donnée de bloc. [Coupe illustrée](short-open-crossing-schematic.svg) relue visuellement hors jeu. Aucun test, emplacement, appui réel, traversée ni débit observé.
