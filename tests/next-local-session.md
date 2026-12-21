# Prochaine session locale — par étapes, monde jetable

Objectif : grouper les manipulations sans les faire toutes si un blocage apparaît. Les packs Compose restent locaux. Pour une deuxième connexion, n’ouvrir aucun port public : faire le test à deux seulement quand l’accès privé a été préparé et approuvé. Les portes ci-dessous sont indépendantes ; noter « non testé » si elles ne sont pas exécutées.

| Étape | Environnement et geste | Preuve minimale |
|---|---|---|
| LAB-03A | Core sans shader ; reprendre le véhicule initial, installer la propulsion, assembler puis piloter | Véhicule assemblé, déplace/revient à un repère ; noter l’action en échec, s’il y en a une |
| LAB-03B / LAB-05 | Sur le Core, embarquer un deuxième joueur ; franchir une frontière de chunks, reconnecter un client, puis redémarrer proprement le serveur | Deux joueurs et le véhicule restent synchronisés ; siège, position et une pile témoin vérifiés avant/après |
| LAB-04 | Profil Deep Seas dédié, sans shader, autre monde ; ne jamais ouvrir le monde Core dans cette variante | Plongée, navigation et remontée ; consigner oxygène/coque et passage à deux séparément |
| LAB-06 | Même serveur Core, profil Sodium côté client seulement ; mesurer d’abord Core sans optimisation, puis Sodium, sur le PC GTX 1660 Ti | Versions, résolution, FPS moyens, 1 % bas si capturé, et anomalies visuelles ; trois passages comparables |
| LAB-07 | Attendre un candidat Iris cohérent et qualifier séparément Complementary | Si indisponible : non testé. Ne pas modifier le JAR, désactiver son contrôle de dépendances ni promettre des shaders |
| LAB-09 | Sur données d’un laboratoire arrêté, exporter, sauvegarder et restaurer dans un autre dossier ; rouvrir uniquement la copie le moment venu | L’outil vérifie ses fichiers ; en jeu : structure, inventaire et, seulement si le datapack est présent, journal |
| Les Pionniers | Monde jetable distinct, datapack expérimental uniquement si poussé et revu ; A vote puis retire, A et B confirment, C arrive plus tard et lit le carnet | C n’a rien à rejouer ; l’indice reste après redémarrage ; pas de modification des recettes |

Ne pas combiner Deep Seas, shaders, modifications de génération et datapack dans un même premier essai. Arrêter tôt et revenir au dernier profil fonctionnel si une étape échoue. Pour signaler un problème : étape, version ou commit, « OK »/« échec »/« non testé », première erreur utile sans chemins privés ni pseudonymes.
