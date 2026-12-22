# Noyau Java d'observations volontaires — sans jeu ni canon

API indépendante de Minecraft, utilisable par un futur adaptateur de l'expédition. Elle ne contient aucune graine, coordonnée, nom de scène, événement, pattern narratif, état de sauvegarde ou données joueur.

- `ObservationJournalState` : historique de quatre valeurs d'exemple (deux postes, deux états), privé par défaut, partage de snapshot sur confirmation, retrait et oubli, bornes et idempotence. L'agrégat ne contient pas l'identité des acteurs et ne déduit ni ordre, ni causalité, ni progression.
- `RecentObservation` : cache temporaire lié à l'identité de la connexion, invalidation sur tentative inconnue admissible, déconnexion ou expiration. L'appelant doit avoir vérifié l'authentification, la proximité, la visibilité et le geste volontaire.
- `TrialClock` : horloge de phase optionnelle ne qualifiant que plusieurs échantillons consécutifs connus et stables. Un résultat inconnu, saut ou désordre de tick introduit une lacune ; aucun chargement de chunk, aucune lecture de l'autre poste communiquée au joueur. Un jeton consécutif numérote une phase qualifiée, pas toutes les transitions physiques ; une transition connue trop brève peut rester non qualifiée. Une seule frame serveur autoritative par tick doit précéder les témoins. Le jeton opaque n'est pas une récompense ni une décision narrative. L'adaptateur doit certifier la paire d'états actuelle, ne pas forcer de chunks, borner la session volontaire.

Les modèles d'historique et de phase sont distincts : une note sans phase ne prouve pas une observation simultanée. Ces classes et les tests purement Java n'activent aucun comportement de jeu ; la persistance de données réelles, l'événement Minecraft authentique et la coopération humaine restent à qualifier. Les tests utilisent uniquement des identités et valeurs inventées.

```sh
mkdir -p /tmp/tlc-expedition-tests
javac -d /tmp/tlc-expedition-tests runtime/expedition-core/src/main/java/fr/tlc/expedition/core/*.java runtime/expedition-core/model-tests/*.java
java -cp /tmp/tlc-expedition-tests ObservationJournalTest
java -cp /tmp/tlc-expedition-tests TrialClockTest
```

## Faits narratifs conditionnels (#251)

[CampaignFacts](CAMPAIGN-FACTS.md) est le premier noyau pur des événements conditionnels : proposition explicite, témoin positif/effet vérifié, attente incertaine, no-effect prouvé, occurrence et réarmement, journal borné, rejeu strict, identité complète de catalogue et migration additive. Aucun partage d'observation privé ne devient progression. 597 checks Java21 locaux, aucun handler, sauvegarde disque, client ou activation. Les preuves Minecraft et persistance sont des tranches distinctes.
