# #139 — Répétabilité native A/A : une paire non identique

[Run 51119947946](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51119947946), job 157862600422, succès, workflow #140 (commit `0436e56c7ff2e5bbab22e3ba45455272af333f73`). Deux mondes jetables neufs, **même preset control**, même code approuvé `90942df07f67525247bb26b97f471628ea1a2528`, même graine fictive et même plan d'échantillonnage, hôte GitHub standard isolé. Les quatre empreintes ressources, JAR atlas, JAR preuve et pack sont **identiques** à l'A/B #130. Aucune sauvegarde de joueur ni client.

Deux requêtes 55 chunks, deux PASS exacts de 14 080 colonnes (5,150741319 s et 5,683119099 s du harnais), 55 entrées de région persistées présentes par monde après arrêt. Les labels historiques `control` et `candidate` du comparateur signifient ici respectivement premier et second monde du **même preset** ; voir [JSON exact](atlas-corridor-aa-2026-12-22.json).

| Mesure | Différences A/A | Différences A/B #130 |
|---|---:|---:|
| Hauteurs du sol, total | 865 / 14 080 | 2 420 / 14 080 |
| Hauteurs du sol, hors bande | 861 / 10 397 | 1 445 / 10 397 |
| Hauteurs du sol, axe | 0 / 127 | 63 / 127 |
| Bloc ID hors bande Y=0 | 21 | 23 |
| Bloc ID hors bande Y=40 | 57 | 66 |
| Bloc ID hors bande Y=80 | 38 | 129 |
| Bloc ID hors bande Y=120 | 0 | 0 |

Biomes aux quatre Y fixes stables dans cette paire. 9 colonnes changent de biome interrogé à la hauteur du sol ; aucun témoin d'eau de surface dans l'un ou l'autre. Rugosité longitudinale identique pour ces deux mondes témoins (moyenne 0,936508, max 9). Les CSV n'ont pas la même empreinte (A : `0bf4dda5360db984c113ab313f444b8caa2e951cbbc3f8b2d7b9b449372f8dca`, B : `075eaddadf1c6c45bb6f6221f86795f88897c2c43846c6c9a7f1ff9e455632af`), et ni l'un ni l'autre n'est identique au CSV control du #130.

**Décision #123 :** la source et le preset seuls ne rendent pas cette génération native bit-à-bit reproductible dans les conditions d'échantillonnage ; l'A/A démontre une variabilité du banc même sans changement du poids 3D. Ne pas soustraire 861 de 1 445 : ce ne sont ni les mêmes paires, ni une attribution causale, ni une estimation statistique généralisable. L'axe est stable dans cette seule paire A/A mais ce n'est pas une garantie. Rester sur une carte de référence **générée, relevée, archivée** et des emprises conditionnelles inspectées avant travaux. Ne pas régénérer un monde joué par simple graine et plan, ni présumer la stabilité d'une zone voisine. L'extension de densité reste expérimentale et non adoptée. Une future étude de l'ordre exact des demandes de chunks / structures / population peut expliquer les écarts ; elle ne bloque pas la réalisation sur terrain observé (#136/#137/#142). Ne pas relancer le même test à la recherche d'un vert.

Pas de réouverture NBT complète, hydrologie, circulation, temps de voyage, multijoueur, carte officielle, ou preuve de plaisir. Les observations sont faites avant arrêt ; le contrôle des entrées Anvil confirme les enregistrements bornés, pas toute la sauvegarde.
