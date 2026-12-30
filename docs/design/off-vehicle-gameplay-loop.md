# #505 — première boucle hors véhicules

**Proposition P1 de conception, non adoptée et non exécutée.** Priorité après les laboratoires P0 (#282), sans modifier l'alpha privée (#346), le candidat #75 ni le canon. Cette note est entièrement fictive ; aucune localisation, solution ou donnée d'auteur.

La [matrice technique des neuf axes](off-vehicle-core-compatibility.md) complète ces spécifications sur le socle exact, avec dépendances, licences déclarées, côté client/serveur, niveaux de preuve et portes restantes. Elle ne modifie pas l'ordre de livraison ni ne constitue une qualification native.

## Réemploi et ordre de travail

| Axe | Acquis et niveau de preuve | Suite proposée |
|---|---|---|
| Exploration/mystères | #56 graphe synthétique ; #198 maquette posée et relue nativement, sans joueur ; #250 conception d'auteur ; #398 contre-épreuve choisie non adoptée. | P1-A : deux observations facultatives, témoins et retour libre. |
| Base et vie libre | Vanilla : craft, cartes, livres, tonneaux, agriculture ; #383 ingénierie par usage, conception. | P1-A : table de comparaison au lieu choisi, sans bâtiment/recette imposés ; ne pas modifier la maison réelle. |
| Recherche/science | #184 maquette de comparaison, cinq GameTests natifs ; #259 premier effet conditionnel ; #268 contrat/protocole de réconciliation après interruption (résultat natif à établir), pas transaction monde/joueur. | P1-A : expérience matérielle volontaire et vérifiable, hypothèses séparées des faits. |
| Asynchronisme et journal | #11 journal hors jeu ; #72 lecteur facultatif ; #101 transmission synthétique ; #103/#106 deux démarrages Vanilla et demandes console, persistance ; #201 carte révisable, fiche non adoptée. | P1-A : publication authentifiée, récapitulatif choisi et absence sans sanction. #142/#153 réserves/transferts de fixture en P1-B. |
| Coopération | #190 exercice matériel natif sans acteur ; #120 train collectif préqualifié serveur, quatre joueurs non testés ; #121/#277 archétypes purs et opt-out. | P1-A : observation à 1/2/4, tâches réparties ou séquentielles ; épisodes à quatre : #120. |
| Communications | #507 cahier audio dédié : proximité/radio et confidentialité ; non qualifié. | P1-B parallèle après P0 : profil opt-in, qualification distincte, fallback texte. Aucun doublon. |
| Environnement | #123 atlas et hydro déclaratifs/observations natives sur copies, pas de dynamique établie ; #361 rendu séparé. | P1-B R&D : commencer par jour/nuit/pluie et repli lisible ; qualifier avant adoption. |
| Monde vivant | #122 Director, #283 modèle pur sans effet ; #277 personnalité non imposée. | P2 : mode observation, interventions neutres, jamais mutation arbitraire du canon ou des constructions. |

Capitaliser dans #124, aucun doublon. 

## Premier incrément : une expédition, une table de retour

1. **Vie libre.** Proposition d'observation facultative par lecture volontaire. Préparation libre, aucune recette ni réserve imposée.
2. **Explorer à pied.** Deux points indépendants, chacun avec un dispositif et un témoin positif visible. Relevés séquentiels en solo ou répartis à plusieurs ; inconnu distinct d’absence. Retour libre, pas de marqueur secret.
3. **Revenir et partager.** À la base choisie, publier volontairement les relevés. Distinguer observation, conjecture, expérience. Retrait/révision et récapitulatif choisi ; aucun objet personnel absorbé ni fait privé révélé.
4. **Expérimenter.** Une petite machine Vanilla à levier/piston ou redstone de comparaison, deux états lisibles et contrôles positif/négatif (#184/#190). Choisir, prédire, observer l’effet réel ; aucune réponse canonique affichée, contradiction ouverte.
5. **Gain concret.** Une méthode apprise pour lire le témoin et reproduire un signal utile dans l'atelier. Aucun XP, récompense obligatoire, recette verrouillée, perte de matériel ou crédit de campagne. Retour libre.

L'incrément nouveau est le raccord **retour à la base → partage authentifié → expérience physique liée au relevé → reprise** ; ce n'est pas un nouveau banc de comparaison isolé.

### Contrat et tests

Réutiliser campaign/recap-fixture et tools/recap-publication-smoke.py (#72/#103), le contrat #101 et tests/science-observation-bench.py (#184). Registre serveur versionné, identifiant serveur, acteur authentifié, phase/calibration/témoin, partage explicite et idempotent. Aucun oracle QA utilisé comme réponse au joueur. Traitement des états ambigus par #268, sans réexécution aveugle ; publication et effet physique distincts, pas de promesse d'atomicité.

Sur clone de développement uniquement : vérifier les deux accès et retour, effet et témoins matériels, 1/2/4 variantes, partage/retrait et absence, rejeu, conflit, phase ou calibration divergente, observation inconnue, redémarrage et source inchangée. Aucun scan permanent/global. Console/GameTest = serveur seul ; actes et attribution exigent clients authentifiés. FR, indices texte/forme, aucun délai punitif.

Après P0, un seul sous-ticket d’intégration #505. Essais humains : pourquoi revenir, qu’a-t-on observé, quelle hypothèse vérifier ensuite, peut-on continuer seul ? Pas de solution soufflée. Autres systèmes après qualification propre.
