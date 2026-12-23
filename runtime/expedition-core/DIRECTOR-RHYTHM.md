# Director : modèle de rythme inerte (#122 / #283)

Une instance éphémère reçoit d'un futur hôte de confiance des instantanés synthétiques et bornés. Cette tranche ne démarre rien, ne déclenche aucun effet, ne reçoit aucun identifiant de joueur et ne remplace ni les faits de campagne (`CampaignFacts`) ni les préférences privées (`NarrativeProfile`). Un événement écrit prioritaire suspend la suggestion; le modèle ne sait ni autoriser ni exécuter cet événement.

Seule l'expédition admissible (zone ouverte explicite, contexte certain, repli, pas d'événement écrit prioritaire) peut proposer. Survie libre, absence, pause, reprise explicite, protection et incertitude ne produisent rien. Le retour après coupure exige deux échantillons admissibles suivants et un retour au calme. Un nouveau relevé du même tick invalide le candidat et réinitialise la récupération; il n'accélère pas le rythme. Le lissage entier et les seuils entrée/sortie distincts régulent quatre phases. Pic et récupération restent silencieux. Le pic ne déclenche aucune action.

Au plus un candidat pour la révision courante, issu d'un catalogue de 32 éléments au plus. Seules les entrées qualifiées et compatibles avec le repli sont éligibles. La nouveauté privilégie les moins utilisées, départagées par graine et contexte reproductibles. Chaque acceptation imputée au budget de **propositions** impose un délai global, un délai par entrée et un plafond de répétition. Un candidat est opaque et limité à son instance; la révision et le relevé doivent toujours correspondre à l'instant de l'acceptation. Une divergence à révision égale ou supérieure annule l’offre et met cette révision en quarantaine; seul un relevé valide de révision strictement supérieure peut réamorcer la récupération. Une révision antérieure est refusée sans toucher à l’offre courante. Le futur hôte doit fournir un relevé réellement frais et sérialiser son renouvellement avec l'acceptation; un appelant qui ment sur son instantané n'est pas détectable par ce modèle. Après redémarrage, ne pas recréer une instance en production pour récupérer un budget: persistance/migration hors périmètre.

Les seuils sont des constantes de fixture, pas des mesures d'émotion ou de TPS. Il n'existe ni exécution native, ni LLM, ni scan, ni intégration automatique, ni mécanique, ni contenu de campagne. Un futur port d'effets devra revalider les prérequis, autorisations, budget réel, contexte, emplacement et résultat de manière indépendante, et être qualifié séparément.

Contrôle Java 21 hors jeu (depuis ce dossier) :
```bash
tmp=$(mktemp -d)
javac --release 21 -d "$tmp" src/main/java/fr/tlc/expedition/core/DirectorRhythm.java model-tests/DirectorRhythmTest.java
java -cp "$tmp" fr.tlc.expedition.core.DirectorRhythmTest
```

Vérification locale Java 21 exacte : 135 assertions passent. Revue indépendante initiale et nouvelle revue après correction P1 de proposition périmée. Un appel null est une erreur de contrat hôte, pas une observation incertaine ; le futur adaptateur ne doit jamais utiliser l'ancienne frame comme substitut : l'absence de donnée doit produire une vraie observation incertaine. Aucun effet réel ni activation.
