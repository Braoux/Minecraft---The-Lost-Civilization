# Audit des écarts ambiants de copies fermées — #233

Rétrospective sur les preuves privées #211 (lecture sans travaux), #213 (contraste matériel temporaire restauré), #216 (candidat persistant de laboratoire), #225 (restauration et lecture du candidat), toutes issues de la même source pristine exactement épinglée. Les vies de copie ne sont pas un contrôle A/A apparié. Jamais de démarrage supplémentaire pour cet audit, aucun acte d'auteur, source et copies inchangées.

| Comparaison à l'origine | Écarts d'état de bloc hors ajouts voulus |
|---|---:|
| #211 | 0 |
| #213 | 210 |
| #216 | 191 |
| #225 | 191 |

Les huit changements et trois entités d'auteur du candidat persistant ne font pas partie des écarts ambiants. La comparaison porte sur les ensembles de transitions exactes (cellule, état antérieur, état résultant), pas seulement les totaux. #213 et #216 partagent 155 transitions exactes et possèdent respectivement 55 et 36 transitions propres ; toutes ces différences sont des états naturels du même type d'une espèce ordinaire, pas une preuve d'innocuité. Les 191 transitions de #216 et #225 coïncident exactement, conformément à la relecture incrémentale après restauration : zéro mutation supplémentaire de blocs/BE/chunks, sept autres chemins différents.

Le contrôle sémantique relève quatre entités de bloc existantes avec les mêmes chemins de champs d'ordonnancement interne, mais des valeurs différentes entre #211/#213/#216 ; #216 et #225 coïncident. Les ajouts voulus et d'autres fichiers non-région sont séparés. Pas d'artéfact d'ordre des listes considéré comme divergence. La seule répétition d'un champ ou type de bloc ne suffit pas à en déterminer la cause, l'impact ou une exception admissible.

Conséquence : la garde de préservation globale de #162/#216 reste **refusée**, aucune whitelist, soustraction ou promotion, ni modification du monde d'origine. Ne pas répéter les expériences déjà bornées pour obtenir un succès. Le candidat labo restaurable #216/#225 reste distinct du monde de référence. Une future promotion exige un test de préservation indépendant répondant à une question nouvelle et une décision explicite au périmètre des écarts constatés ; aucun de ces agrégats ne valide un monde officiel, un client ou l'expérience. Aucun lieu, identifiant, chemin d'entité spécifique, empreinte ou donnée d'auteur publié.
