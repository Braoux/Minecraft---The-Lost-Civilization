# Reprendre le développement

État vérifié le 21 décembre 2026. **Ne pas utiliser ce document comme un état plus récent que les commits et exécutions GitHub.** Les changements se font par branche et PR ; les rapports et tickets expliquent la preuve, pas un souvenir de chat.

## Ordre de reprise

1. Lire [la roadmap](../ROADMAP.md), [le journal de reprise](project-progress.md) et les [tickets ouverts](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues). Comparer la tête de la branche, les PR en vol et les dernières exécutions avant de démarrer ou de déclarer un doublon.
2. Choisir le plus petit travail à fort effet de levier : une incertitude qui bloque plusieurs tâches, une régression réelle, une preuve actuellement manquante ou la consolidation d’un outil répété. Ouvrir ou mettre à jour le ticket existant, créer une branche dédiée, définir le contrôle positif et le contrôle négatif avant implementation. Quand deux travaux sont indépendants, séparer leurs branches et demander une revue qui n’a pas écrit le changement.
3. Vérifier la révision exacte. Distinguer packages, CI hors jeu, monde réel sans client, vrais clients et matériel. Ne pas traiter une simulation ou une archive valide comme une mesure de jeu, ni un pipeline global rouge comme preuve que le jeu lui-même a échoué.
4. Mettre à jour le journal, le ticket et le jalon avec lien vers résultat, erreur, décision ou reste à faire. Fusionner seulement si le périmètre et les critères sont atteints et que le diff de la révision relue ne présente pas une autre surprise. Ne pas écraser l’historique ; conserver la révision précédente et le retour arrière.
5. Enchaîner sur un autre travail utile. Si un axe est bloqué, ne pas bloquer les autres. Ne jamais prétendre qu’il y a un travail en arrière-plan si aucun acteur, workflow ou reprise programmée ne peut travailler. Si une seule action humaine est indispensable, préciser la condition et la regrouper avec les autres essais humains utiles.

## Ordre de priorité actuel

| Priorité | Axe | Preuve suivante ou décision technique |
|---|---|---|
| P0 | [Automatisation QA #32](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/32) | Rendre les essais autorisés reproductibles sur hôtes temporaires du dépôt, ne jamais confier de PR publique à un runner personnel, améliorer diagnostics et planification limitée. |
| P0 | [Traction #38](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/38) | Vérifier les pneus effectivement reconnus avant et après assemblage, puis mesurer la course X/Z contre un témoin non alimenté. API ABI vérifiées, dynamique réelle non validée. |
| P0 | [Narration, exploration et extensions #56](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/56) | Prototyper le contrôle hors jeu sur données strictement fictives ; définir migration et espace séparément. La bible et les données de campagne ne sont pas dans ce dépôt public. |
| P1 | [Laboratoire #4](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/4) et [licences #3](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/3) | Contrôles de passager/clients, charge et rendu, essais indépendants des profils optionnels. Aucun pack ou monde de production activé sans validation. |

## Derniers constats vérifiés

- Monde Core jetable : démarrage, pose et assemblage sans joueur dans [50843142595](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/50843142595), persistance du même UUID après redémarrage dans [50844539005](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/50844539005), et réouverture depuis archive dans un nouveau dossier dans [50845478800](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/50845478800). Aucun joueur, ni charge à quatre, ni persistance d’un inventaire joueur revendiqués.
- GameTests réels : [placement borné](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/50846182683), [moteur et témoin](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/50847740013), [RPM stationnaires](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/50850280783). Le dernier jeu rapporte 5 tests réussis, **job GitHub échoué après les tests** : le texte brut de RPM n’a pas été extrait. Le parseur corrigé a seulement été vérifié hors jeu à cette date. Ni traction, ni direction, ni passager.
- Profils séparés Core, Deep Seas, Sodium et Cuisine : artefacts expérimentaux, pas de déploiement, aucun nouveau profil par défaut ni modification d’une sauvegarde réelle. Les cibles GPU et multijoueur restent distinctes.
- Narration : architecture et outillage publics neutres ; [frontière de publication](narrative-publication.md) impérative. Le dépôt ne contient pas la direction choisie, les vraies conditions d’événements, les solutions ou les coordonnées. Les contrôles publics n’utilisent que des fixtures inventées.

## Limites d’exploitation

Budget nul sans autorisation, pas de nouveau service ni nouvelle permission par défaut, pas de serveur public, pas de sauvegarde personnelle utilisée, pas de dépôt public pour le canon, pas de redistribution de JAR ou assets tiers. Les lancements réels se limitent à des hôtes temporaires, une révision vérifiée et une licence autorisée pour le projet ; aucune autorisation générale pour une autre licence, aucun exécuteur auto-hébergé ouvert aux forks. Les validations de vrai client, de joueurs humains et de GTX 1660 Ti sont à regrouper seulement quand le protocole est mûr.
