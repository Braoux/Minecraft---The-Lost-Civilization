# #284 — Qualification directe du laboratoire Core (23 décembre 2026)

[Run 51294354301](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51294354301), job 158453256445 failure, source exacte `aa1e9e47e8b4e61abf149ef3ab1559fa96356c91`, wrapper `cebdcd221d0b505591ab6c3de125282d8dbafc3f`. Les 16 empreintes source sont confirmées. Exécution du vrai serveur Core sur monde jetable sans joueur, sans RCON ni port public et sans Docker. Runner isolé et exact datapack public, aucun contenu de campagne.

**Résultats natifs positifs vérifiés avant le refus :**
- Installation invoquée et `TLC_284_NATIVE_LAYOUT layout=36 signs=6 fresh_scores=2` : 36 contrôles de disposition et six panneaux physiques, scores frais.
- `RPM phase=1 active=1 flow=-1 wheel=-8.000 upstream=-8.000 clutch=-8.000 downstream=-8.000 end=-8.000 fresh_scores=6` : rotation native de la chaîne de transmission, scores indépendamment comparés.
- `RESET_WITNESS hub_preserved=1 station_restored=1 pad_travel=0` : témoin sélectionné du hub préservé et celui de la station restauré ; pas une preuve de l'intégralité des zones.
- `RPM phase=2 active=1` avec mêmes valeurs : la transmission active à nouveau après reset, sur cet échantillon.

**Refus :** `TLC_284_NATIVE_INCONCLUSIVE phase=3`, sortie JVM 0 mais oracle global incomplet, donc CI rouge ; commande d'arrêt par embrayage non attestée. Phase 3 ne donne pas les valeurs détaillées de signal/rotation ayant refusé : **ne pas attribuer automatiquement le problème au mod, au câblage ou à la commande.** Reprise, arrêt, deuxième reset final et lecture froide non atteints. Aucun joueur, trajet pad, embarquement ou sensation testés.

Ce résultat atteste un vrai fonctionnement partiel et un reset sélectionné sur le datapack exact public hors Docker. Il complète le démarrage positif Docker v5, mais ne corrige pas à lui seul la preuve UI/contrôle de la station. #284 reste ouvert. Ne pas réarmer cette branche. Diagnostiquer les valeurs réelles de levier, embrayage et vitesses à phase 3, puis revoir uniquement une correction causale et conserver les preuves positives obtenues. Ne pas inviter un utilisateur sur une version non démontrée.

## Diagnostic natif du levier — succès complet côté serveur

[Run 51295920918](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51295920918), job 158458495534 success, source `9d29018383c703b42ca0f4a6df75ebe3bebfeb7a`, wrapper `f66f804b7b06fff60b8fc0eb2a041ffcf55acbd2`. Les 16 empreintes exactes sont confirmées. Le bloc levier est actionné par la méthode native publique Minecraft 1.21.1 `LeverBlock.pull` (null acteur admissible par l'appel vanilla d'explosion) qui notifie également son support. Aucun acteur ni commande directe à l'embrayage ; critères d'arrêt identiques.

- Layout 36 et 6 panneaux, scores témoins frais. Régime initial -8 RPM de la roue à la sortie, débit -1.
- Reset sélectionné : hub témoin préservé, cellule station restaurée ; régime actif à nouveau.
- Bascule phase 3 : levier 0→1, signal voisin 0→1, support 15, embrayage powered=1, roue/amont -8 RPM et sortie/arbres/cogs 0 RPM. Trois lectures positives sur fenêtre de stabilisation, scores frais.
- Phase 4 : levier 1→0, signal 1→0, support 0, embrayage powered=0 et sortie -8 RPM. Phase 5 : reprise après reset. `TLC_284_NATIVE_PASS_STAGE layout=36 signs=6 fresh_scores=1 active_stop_resume_reset=1 pad_travel=0`.
- Nouvelle copie à froid distincte : `TLC_284_NATIVE_PASS_CLONE layout=36 signs=6 fresh_scores=1 active=1 pad_travel=0`, `TLC_284_NATIVE_COMPLETE source_unchanged=1 cold_clone=1 players=0 pad_travel=0`. Copie froide relue, témoin scoreboard écrit intentionnellement, source originale comparée inchangée.

**Conclusion : mécanisme de référence Create et réinitialisation sélectionnée validés nativement sans joueur**, incluant arrêt et reprise par la vraie méthode du levier. La différence de notification entre le changement d'état par commande et la méthode native est corroborée, pas une preuve d'interaction client. Le contrôle par RCON doit utiliser un stimulus mécanique équivalent et vérifier réellement le résultat (sans affaiblir les critères), ou déléguer physiquement le signal par un mécanisme validé. La preuve ne qualifie pas Docker seul, authentification, pad, gestes joueur, session 2 min, ni confort/graphisme. #284 reste ouvert jusqu'à livraison d'un banc testable.
