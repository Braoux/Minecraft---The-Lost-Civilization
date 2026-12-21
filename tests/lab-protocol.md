# Protocole laboratoire v0.2.0

Ce fichier décrit les critères ; les résultats datés sont dans la [matrice](../docs/compatibility-matrix.md). Pour un premier passage, suivre [la prochaine salve](next-local-session.md). Monde jetable et même archive côté client et serveur. Relever versions, empreintes, matériel, RAM, logs et captures.

| ID | Étape | Critère |
|---|---|---|
| LAB-01 | NeoForge seul | démarrage et connexion |
| LAB-02 | Create | chaîne mécanique et train |
| LAB-03 | Sable/Aeronautics | véhicule mobile, deux joueurs, interactions |
| LAB-04 | Deep Seas | plongée, navigation, remontée, cabine |
| LAB-05 | Persistance | reconnexion et redémarrage sans perte |
| LAB-06 | Sodium | absence de régression fonctionnelle |
| LAB-07 | Iris/Complementary | eau et structures mobiles sans défaut bloquant |
| LAB-08 | Charge | quatre joueurs, plusieurs machines et véhicules |
| LAB-09 | Sauvegarde | [outil hors ligne](../server/world-backup.md), puis restauration d’un vrai monde sur copie |
| LAB-10 | Endurance | quatre heures sans crash ni corruption |

Pour chaque étape : arrêter en cas d'erreur, conserver logs, revenir au dernier ensemble stable. Mesurer FPS moyens, 1% low, MSPT p95, TPS, RAM et VRAM sur scène identique. Aucun résultat présumé.
