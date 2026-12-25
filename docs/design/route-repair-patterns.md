# #123 — deux références de réparation de passage, à construire librement

Deux vrais plans relatifs Vanilla, de même géométrie, pour préparer le **choix de matériaux** d’un passage court. Il ne s’agit pas d’un tracé calculé sur l’atlas, d’un pont posé, d’une route validée pour un véhicule ou d’un ouvrage automatiquement généré. Les joueurs conservent le contrôle du chantier, peuvent choisir un détour naturel, reporter, construire autrement ou abandonner. Aucun emplacement n’est réservé par ce document.

| Modèle de référence | Emprise relative | Quantités effectivement posées | Choix réel proposé |
|---|---|---|---|
| Passage bois | 5 × 2 × 7, 45 cellules | 35 planches de sapin + 10 bûches de sapin | Utiliser le stock de bois disponible, privilégier un aspect bois |
| Passage pierre | même emprise, 45 cellules | 35 blocs de pierre (cobblestone) + 10 briques de pierre (stone bricks) | Utiliser le stock minéral et un aspect pierre |

Chaque surface comporte 35 blocs et deux bords latéraux de cinq blocs chacun. Un intérieur de trois blocs de large est prévu, extrémités ouvertes sur cinq blocs. Les bordures d’un bloc sont des repères visuels, **pas** des garde-corps vérifiés ou une barrière empêchant une chute. Ces plans n’incluent ni appuis, fondations, terrassement, raccord en pente, rails, signalisation, éclairage, vérification de franchissement, longueur de portée admissible, ni résistance mécanique. Une même géométrie ne prouve pas une vitesse, une capacité de charge, un gain de temps, un confort ou une supériorité fonctionnelle. Les quantités sont des pièces finies placées, pas le coût brut en ressources, le prix d’un remboursement ou un devis réel sur terrain.

## Décision de chantier

1. Partir d’un besoin réel (un trajet utile et un retour qui restent possibles) puis examiner l’existant : une voie naturelle ou un détour peut suffire. Ne pas construire pour cocher une quête.
2. Si un chantier est pertinent, choisir le dessin ou une autre forme, inspecter un site autorisé, ses appuis, les dégagements, protections, côtes et emprises occupées. Ne pas inventer une fondation ni écraser un bâtiment, une route existante ou un chunk de joueur. Ces coûts génériques ne remplacent jamais le [plan conditionnel exact sur observations](atlas-construction-plan.md) ; l'état final déjà présent coûte zéro dans le système de devis, le retrait ne crée pas de crédit.
3. Le groupe décide de ses propres matériaux. Lorsqu’un plan réel sera validé, le [tableau des matériaux](../../runtime/expedition-core/WORK-FUNDING-BOARD.md) et l’aperçu volontaire de préparation restent séparés de l'autorité de placer. Aucune contribution ni pose depuis les modèles ; sauvegarde, emprise et consentement doivent être contrôlés. Le choix économique peut changer selon les réserves existantes ; aucune variante n’est obligatoire.

La [source générique](route-repair-relative-plans.json) a réellement été compilée avec le [générateur d’actifs matériels](author-structure-pack.md) : deux NBT, 90 cellules, 3 membres dans un ZIP de préparation de 1 118 octets conservé privé, aucune structure déployée. Revue indépendante statique GO : quantités, géométrie commune, ouvertures et limites de conception cohérentes. Aucun test de circulation, fondation, protection, véhicule, joueur ou temps de trajet nouveau, conformément à la pause du 24/12. Candidats non implantés ; l’alpha Core 0.3.5 demeure inchangée.

Pour un véritable besoin de changement de niveau **piéton** distinct du passage plat, le [raccord de deux blocs](footpath-rise-pattern.md) apporte une référence de remblai inerte et de demi-marches, avec [coupe illustrée](footpath-rise-schematic.svg). Il est facultatif, sans déduction de capacité, circulation, appui réel, drainage ni véhicule. Ne jamais le substituer aux observations, protéger l'ouvrage existant et refuser toute atteinte à l'eau, au terrain joué ou au retour.

Lorsqu'un espace sous une traversée doit rester non écrit, le [modèle de petite traversée piétonne](short-open-crossing-pattern.md) apporte une troisième référence de forme, [illustrée en coupe](short-open-crossing-schematic.svg). Culées théoriques aux extrémités, tablier, repères latéraux et cellules centrales non écrites. Aucune circulation réelle, résistance, protection, capacité hydraulique ou implantation. Préférer le détour lorsque le site et le retour ne sont pas établis.
