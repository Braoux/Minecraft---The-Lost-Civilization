# Reprendre le développement

État vérifié le 22 décembre 2026. **Ne pas utiliser ce document comme un état plus récent que les commits et exécutions GitHub.** Les changements se font par branche et PR ; les rapports et tickets expliquent la preuve, pas un souvenir de chat.

## Ordre de reprise

1. Lire [la roadmap](../ROADMAP.md), [le journal de reprise](project-progress.md) et les [tickets ouverts](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues). Comparer la tête de la branche, les PR en vol et les dernières exécutions avant de démarrer ou de déclarer un doublon.
2. Choisir le plus petit travail à fort effet de levier : une incertitude qui bloque plusieurs tâches, une régression réelle, une preuve actuellement manquante ou la consolidation d’un outil répété. Ouvrir ou mettre à jour le ticket existant, créer une branche dédiée, définir le contrôle positif et le contrôle négatif avant implementation. Quand deux travaux sont indépendants, séparer leurs branches et demander une revue qui n’a pas écrit le changement.
3. Vérifier la révision exacte. Distinguer packages, CI hors jeu, monde réel sans client, vrais clients et matériel. Ne pas traiter une simulation ou une archive valide comme une mesure de jeu, ni un pipeline global rouge comme preuve que le jeu lui-même a échoué.
4. Mettre à jour le journal, le ticket et le jalon avec lien vers résultat, erreur, décision ou reste à faire. Fusionner seulement si le périmètre et les critères sont atteints et que le diff de la révision relue ne présente pas une autre surprise. Ne pas écraser l’historique ; conserver la révision précédente et le retour arrière.
5. Enchaîner sur un autre travail utile. Si un axe est bloqué, ne pas bloquer les autres. Ne jamais prétendre qu’il y a un travail en arrière-plan si aucun acteur, workflow ou reprise programmée ne peut travailler. Si une seule action humaine est indispensable, préciser la condition et la regrouper avec les autres essais humains utiles.

## Ordre de priorité actuel

| Priorité | Axe | Preuve suivante ou décision technique |
|---|---|---|
| P0-01 | [Monde et reconstruction #123](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/123) | Priorité géographie : #142 première pose conditionnelle sur réserve réelle ; #130/#139 natifs clos, candidat densité non adopté ; #133/#136/#137 contrats hors jeu clos. Préserver la carte observée et archivée. |
| P0-02 | [QA #32](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/32) | Exécuter un test ciblé s’il lève un blocage du prochain parcours jouable. Les quatre pneus restent après assemblage ; cette preuve ne vaut pas déplacement. Pas de relance d’un test inchangé pour le rendre vert. |
| P0-03 / P1-02 | [Ouverture #75](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/75) / [campagne #56](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/56) | Candidat #75 figé et distinct ; ne pas attendre un test humain pour faire avancer les autres scènes/capacités privées. Le dépôt ne reçoit que des mécanismes et données factices. |
| P1-04 (si blocage concret) | [Traction #38](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/38) | Preuve ciblée si elle débloque la prochaine expédition ; pas de relance d'un échec inchangé. |
| Selon le parcours | [Premier vol à quatre](design/first-crewed-spaceflight.md), [laboratoire #4](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/4) et [licences #3](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/3) | Traiter vol, passagers, extensions et rendu au moment où le parcours l’exige, hors sauvegarde des joueurs. Pas de qualification exhaustive avant l’ouverture. |

## Derniers constats vérifiés

- Monde Core jetable : démarrage, pose et assemblage sans joueur dans [50843142595](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/50843142595), persistance du même UUID après redémarrage dans [50844539005](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/50844539005), et réouverture depuis archive dans un nouveau dossier dans [50845478800](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/50845478800). Aucun joueur, ni charge à quatre, ni persistance d’un inventaire joueur revendiqués.
- GameTests réels : [placement borné](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/50846182683), [moteur et témoin](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/50847740013), [RPM stationnaires](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/50850280783). Le dernier jeu rapporte 5 tests réussis, **job GitHub échoué après les tests** : le texte brut de RPM n’a pas été extrait. Le parseur corrigé a seulement été vérifié hors jeu à cette date. Ni traction, ni direction, ni passager.
- Profils séparés Core, Deep Seas, Sodium et Cuisine : artefacts expérimentaux, pas de déploiement, aucun nouveau profil par défaut ni modification d’une sauvegarde réelle. Les cibles GPU et multijoueur restent distinctes.
- Atlas : [A/B natif](../tests/reports/atlas-corridor-ab-2026-12-22.md) et [A/A natif](../tests/reports/atlas-corridor-aa-2026-12-22.md), 56 320 colonnes observées dans quatre mondes fictifs. L'A/A non identique implique de conserver les sauvegardes générées/observées et de ne pas attribuer automatiquement le différentiel au candidat de densité ; aucune preuve de route/hydrologie. Plan réseau, devis et ledger génériques testés hors jeu (voir journal). #142 cible une action native séparée, aucune transaction durable annoncée.
- Narration : architecture et outillage publics neutres ; [frontière de publication](narrative-publication.md) impérative. Le dépôt ne contient pas la direction choisie, les vraies conditions d’événements, les solutions ou les coordonnées. Les contrôles publics n’utilisent que des fixtures inventées.

## Limites d’exploitation

Budget nul sans autorisation, pas de nouveau service ni nouvelle permission par défaut, pas de serveur public, pas de sauvegarde personnelle utilisée, pas de dépôt public pour le canon, pas de redistribution de JAR ou assets tiers. Les lancements réels se limitent à des hôtes temporaires, une révision vérifiée et une licence autorisée pour le projet ; aucune autorisation générale pour une autre licence, aucun exécuteur auto-hébergé ouvert aux forks. Les validations de vrai client, de joueurs humains et de GTX 1660 Ti sont à regrouper seulement quand le protocole est mûr.
