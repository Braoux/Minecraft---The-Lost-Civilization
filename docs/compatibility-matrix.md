# Matrice de qualification

Résultats au 21/12/2026. **Validé local** signifie testé par l’opérateur sur un seul poste ; ne vaut ni validation multijoueur ni validation des performances. **Partiel** n’autorise pas à considérer les critères restants comme acquis. Rapports : [journal](project-progress.md).

| Association | Statut | Observé | Reste à tester |
|---|---|---|---|
| Docker + Minecraft 1.21.1 / NeoForge 21.1.268 | LAB-01 validé local | Démarrage et connexion locale depuis Prism | Redémarrage, sauvegarde, restauration et charge |
| Create 6.0.10 (client et serveur) | LAB-02 validé local | Connexion et rotation roue à eau, arbres et engrenages | Rail et deux joueurs, persistance de la construction |
| Create + Sable 2.0.6 + Aeronautics Bundled 1.3.3 | LAB-03 partiel | Démarrage, connexion, composants disponibles, construction initiale d’un véhicule terrestre | Motorisation, assemblage physique, conduite, passager, chunks, reconnexion et persistance |
| Deep Seas + socle physique | Candidat, non testé | Aucun essai local | Dépendances exactes, démarrage, plongée, remontée, oxygène et latence à deux |
| Sodium + Iris + Sable | Candidat, non testé | Aucun essai local | D’abord Sodium seul, puis Iris ; rendu des structures mobiles |
| Complementary + Deep Seas | Candidat, non testé | Aucun essai local | Eau, cabine, transparence, profil léger sur GTX 1660 Ti |
| Distant Horizons + physique | Différé | Aucun essai local | Rendu distant, mémoire, stabilité |
| Progression collective | Candidat, non testé en jeu | Aucun essai local | Joueur absent puis revenant, campement non bloqué, aucun verrou de recettes |
| Terralith + structures | Différé | Aucun essai local | Génération et exploration sur copie |

L’accident de manifeste LAB-03 a été résolu : le serveur utilisait Create seul et le client Core. Même archive Core des deux côtés et recréation du conteneur ; aucun changement de version NeoForge nécessaire.
