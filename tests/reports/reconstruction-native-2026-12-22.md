# Reconstruction — preuve native #142, 22 décembre 2026

**PASS**, [run 51121776208](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51121776208), job 157869006065, toutes les étapes réussies. Source `c5a3f5847a3e53f5422eb1e60942feb9f12510ff` de #144 (relecture exacte, CI compile-only 51121179644 verte) ; workflow #146 armé par push propriétaire sur main `cef02e2843344941193735695b5c3b720624fa5e`. Hôte GitHub standard jetable, Minecraft Java 1.21.1 / NeoForge 21.1.268, harnais optionnel seulement, aucun client/joueur. Le contrôle avant exécution a vérifié le JAR : SHA-256 `8d5e69091565571f68cac124c70fb3e18dcd9e87e3429759538d5636e8d670b4`.

Sentinelles réellement émises après les assertions de chaque GameTest (distinctes et uniques), verdict GameTest global cinq tests requis réussis, arrêt réussi :

- `refuses-foundation-and-witness` : un désaccord sur la fondation puis sur le témoin est refusé avec les états du bloc, de la réserve et du témoin relus.
- `draws-one-and-rejects-replay` : pose effective d'une cellule et retrait d'une unité de pierre simple du slot réservé du vrai tonneau (2 → 1), seconde tentative refusée sans changement supplémentaire ; slot indépendant intact.
- `rejects-invalid-stock` : tonneau vide, mauvais item et item personnalisé refusés, pas de pose ni débit ; le dernier item valide est réellement retiré après une pose vérifiée.
- `refuses-late-target` : l'édition divergente de la cible reste en place, pas de débit de la réserve.

Le cinquième test requis est le témoin de placement du harnais par défaut, établi par la composition du JAR et le total (pas une sentinelle par nom pour ce test). Le run rapporte explicitement `TLC_RECONSTRUCTION_NETNS_LOOPBACK_ONLY`, `All 5 required tests passed` et `TLC_RECONSTRUCTION_REAL_RESULT=PASS count=4 plus baseline=1; no players or persistent world`.

**Périmètre :** vrai bloc et inventaire d'un vrai block entity dans un banc sans acteur, même tick, ressource initialisée par le harnais. Aucune contribution ou restitution physique de joueur, permission du propriétaire, comptabilité de plusieurs matériaux, crash, compensation, transaction durable, pose multiblocs, réouverture, véhicule, temps de voyage ou plaisir n'est prouvé. L'action privée n'expose aucune commande et reste exclue du harnais par défaut et du modpack. Le test ayant réussi, le prochain lot #147 doit encodage/lecture NBT et persistance native distincte ; adapter ensuite du devis/receipts à un travail réellement autorisé, sans modifier une sauvegarde jouée.
