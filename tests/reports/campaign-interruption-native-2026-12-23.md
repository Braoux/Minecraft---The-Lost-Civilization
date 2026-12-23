# #268 — Interruption du processus et réconciliation native (23 décembre 2026)

**Résultat vérifié : succès, périmètre synthétique local sans joueur.** [Exécution 51280696398](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51280696398), job 158407367280, source exacte 550bb0349f7625392e63a86a97ebba34a869cfe2, commit one-shot 9280664484e7c6dbdbba4399f5e657c18d08fe75. Six empreintes de sources vérifiées ; compilation Java 21 puis six démarrages du serveur Core sur GitHub-hosted isolé réseau/PID, sans compte utilisateur ni sauvegarde privée. Le wrapper à usage unique reste hors main.

| Coupure de JVM (exit 77, point de flush volontaire) | Observation du clone à froid | Réconciliation vérifiée |
| --- | --- | --- |
| Aucun effet | Bloc initial | PENDING supprimé, aucun effet ni crédit, nouvel essai explicite autorisé |
| Effet observé | Bloc attendu | PENDING résolu, aucun effet supplémentaire, un reçu de succès |
| État ambigu | Bloc incompatible | PENDING conservé ; zéro effet, zéro crédit |

Marqueurs vérifiés : HALT_NONE/HALT_EFFECT/HALT_AMBIGUOUS, PASS_NONE pending=0 effects=0 grant=0 new_explicit=1 ; PASS_EFFECT pending=0 effects=0 grant=1 ; PASS_AMBIGUOUS pending=1 effects=0 grant=0 ; COMPLETE abrupt_halts=3 cold_clones=3 source_unchanged=3. Les sources fermées demeurent inchangées ; les clones sont distincts et les états de monde, témoins et reçus sont contrôlés.

**Limites :** coupure volontaire du processus après synchronisation, pas panne électrique, crash arbitraire au milieu d'un flush ni transaction atomique monde/fichier. Une preuve locale de l'état attendu n'établit pas l'origine générale d'une modification concurrente. Aucun joueur, session authentifiée, protection réelle, récompense de campagne, trajet, performance ou activation de l'hôte. Ces essais ne qualifient pas #75, #244 ni #264. Ne pas réarmer automatiquement le wrapper.

La revue indépendante de la logique et du wrapper exact n'a relevé aucun P1 pour ce banc précis. La qualification concerne le Core déjà épinglé, pas les mods alpha nouveaux ; même UID et namespaces réseau/PID ne constituent pas une isolation générale de fichiers.
