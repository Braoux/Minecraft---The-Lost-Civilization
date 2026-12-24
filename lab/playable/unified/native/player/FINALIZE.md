# #546 — rapport automatique du propriétaire natif (candidat source)

Le futur superviseur appelle `finalize(report_root, out_root, session_id, world_id, profile_sha256)` après arrêt/attente du JVM qu'il possède. Les répertoires sont créés séparément par ce superviseur (racines Linux canoniques privées, pas une sauvegarde de joueur ni un chemin choisi dans Minecraft). Les deux UUID v4 et le pin de profil proviennent de son état de session, pas du journal. Un seul nom de fichier déterminé par la session est accepté : `session-<uuid>/events.ndjson`. Aucun parcours global ni reprise d'un journal d'une autre session. Un rapport concret est créé sous `tlc-session-<uuid>.json` sans écrasement ; le superviseur peut transférer précisément ce fichier à la destination locale Windows, sans téléversement automatique.

- Journal valide : agrégateur natif existant, preuves de serveur limitées à enter/return/reset Create/rail. Fin de journal ≠ sauvegarde propre. Le superviseur doit attester séparément le véritable arrêt et la conservation du monde avant de conclure à une sauvegarde réussie.
- Journal absent/invalide : rapport de périmètre `native_session_report_unavailable`, cause fixe, toutes les stations `not_tested`, aucune observation fabriquée et aucune donnée brute.
- Journal interrompu valide : preuves déjà présentes conservées, `complete=false`. Toute qualification joueur ou de release demeure refusée.

6 tests purement fichiers : normal, non-écrasement, absent, liaison incorrecte, lien symbolique, doublon JSON et interruption. Ce module n'a pas d'entrée exécutable autonome et n'est pas encore raccordé à un conteneur ou à Windows. Ne pas appeler tant qu'un processus peut encore écrire le journal. Aucune preuve de transport Windows ni de session joueur.
