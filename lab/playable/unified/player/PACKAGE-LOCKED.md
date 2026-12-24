# The Lost Civilization — laboratoire unifié, préqualification verrouillée

**Candidat de paquet, non jouable à ce stade. Ne pas lancer DEMARRER.bat
ou construire Docker manuellement tant que l'activation n'a pas été
validée.** Ce ZIP ne contient aucune capacité de lancement activée,
aucun JAR tiers, aucune identité joueur, aucun secret ni sauvegarde
personnelle. Il ne modifie aucun laboratoire existant.

## Contenu exact

- Une seule carte synthétique, export de serveur fermé qualifié seed/cold
  (run 51585870517, export schema 2) : **11 stations stockées**, 156 fichiers
  de monde, 9 marqueurs, 59 répertoires, 3 corps Sable, canonicalisation de
  6 pages suivie d'un troisième cold réel. Vérification/import strict
  répétés pendant l'assemblage. Il ne s'agit pas de 11 stations pilotables.
- Un seul fichier `TLC-Lab-Unifie.mrpack` (10 dépendances exactes,
  Minecraft 1.21.1 / NeoForge 21.1.268), SHA256
  f8f32961ace5525997aa931095831e7581b008888a5b0506b0ebd58de51df7cd.
  Son libellé d'origine « 10 stations » reste identique pour préserver
  l'empreinte native; l'archive de carte ici en stocke 11. Le menu du
  candidat client a été observé en vrai (51582181085), sans connexion
  à un serveur, sans joueur ni validation GPU.
- Source native et scripts Windows figés au commit exact
  `3354a9df7cb99f71752afe5b4fe55fac19081915` (#627), 59 fichiers
  source pinés depuis les blobs Git de ce commit; manifeste de pins SHA256
  `a07e96529123b91a6a7ad2535a5b5798cc3588dae250c8fa808ab0ec5fb8dc83`.
  La révision précédente du paquet, source `8cb0d1c`, reste historique :
  ZIP verrouillé SHA256
  `aa566937d3f0485d1b81b29ad6698256743b35eabfeef4e214ec510934a72b39`.
  Le reçu de l'export 11, son archive et l'empreinte profil restent
  exactement les mêmes. La fondation est révisée séparément, sans
  changement des sources natives figées au commit 3354a9d.
  Les anciennes
  références .mrpack.base64 sous source/ sont exclusivement des
  métadonnées d'audit nécessaires aux pins; ne jamais les importer.
  Aucun autre fichier .mrpack à utiliser.
- Dockerfile de base Temurin Linux amd64 exact SHA, installation Python
  et dépendances système sur snapshot Ubuntu signé exact. Le préfixe
  d'installation dpkg direct et collation C a réellement passé le run
  51591648339, avec WAITING/arrêt propre de l'ancien host; le présent
  assembleur réutilise ses octets exacts et la queue locale inchangée.
  L'image locale complète de ce lot reste à construire et à qualifier.
- Empreintes du contenu, manifeste source exact, reçu export conservé
  intégralement, verrou de release `release-lock.json` explicitement
  inactif. Le constructeur exige deux constructions indépendantes en
  octets identiques avant toute livraison du nouveau fichier.

## Ce qui reste à qualifier avant diffusion jouable

1. Vérifier la vraie construction exacte de l'image et le host actif
   **uniquement dans un répertoire/temporaire de build relu**; vérifier
   roster JAR 17 classes + TOML, asset pins, source d'origine, profil,
   réception effective du profil sécurisé (service authentique).
2. Refaire la preuve réelle WAITING/arrêt propre sans acteur pour ce
   code propriétaire actuel; la preuve réelle précédente 51591648339
   appartient au host antérieur et ne qualifie pas ce lot. Une JVM fraîche sans accès réseau au service
   officiel ne peut pas valider le profil sécurisé effectif. Pas de
   désactivation de l'authentification, clés fictives, proxy arbitraire,
   ni simulation assimilée à la preuve. Le NAT Docker standard n'est pas
   un filtrage des destinations : revue distincte nécessaire.
3. Le transport synthétique Linux Docker hosted a réellement passé
   le chemin loopback avec arrêt explicite (51589385824) puis expiration
   de bail indépendante (51590669825), avec logger json-file borné.
   Les tests PowerShell 5.1/7 hors ligne du code de ce lot sont passés
   (51591143976), sans Docker/Prism. Ces preuves ne remplacent pas la
   vérification réelle du transport Docker Desktop Linux / Windows :
   bind Java IPv4 loopback, relais seul publié loopback hôte, aucun autre
   pair, fermeture du relais avant arrêt JVM, aucune exposition LAN.
   Vérifier la vraie admission Prism authentifiée, whitelist exacte,
   Adventure, zéro OP, deux trajets Create/rail et rapports réels.
4. Seulement après revue, produire un nouveau paquet portant une nouvelle
   empreinte/reçu d'activation. Ne jamais présenter ce ZIP verrouillé
   comme le paquet livrable.

## Liste exacte des verrous à revoir (ne pas les modifier ici)

- `source/lab/playable/unified/native/player/smoke_build.py` :
  ARMED=False, APPROVED_EXPORT=None, APPROVED_IMAGE=None. Reçu export
  explicitement schema=2/stations=11, hash/commit/run exacts de proof.json;
  image/autorité exactes selon la topologie revue. Aucun environnement
  arbitraire ne peut les armer.
- Les deux Java UnifiedPlayerHost/UnifiedPlayerStations gardent
  ACTIVATION=false dans la source; seul le constructeur contrôlé peut
  remplacer ces deux littéraux dans son dossier privé de compilation,
  sans changer le source livré.
- prepare_image.py BUILD_ACTIVE=False, owner_entrypoint.py ENTRY_ACTIVE=False,
  local_owner.py LOCAL_ACTIVE=False. Révision appropriée uniquement dans
  copie de package relue; vérifier l'image locale et la provenance des
  dépendances avant lancement.
- Demarrer.ps1 et Arreter.ps1 LocalEnabled=false;
  Demarrer.ps1 ApprovedReleaseSha vide. Après validation, pin du
  release-lock final exact calculé *après* l'inventaire source (le
  lanceur top-level est hors de son manifeste pour éviter un cycle).
- bridge_waiting.py BRIDGE_ARMED=False, APPROVED_EGRESS_SCOPE=None.
  Activation séparée d'une preuve sans joueur uniquement; ne pas
  confondre avec la configuration du lanceur Windows.
- release-lock.json package_state=locked_prequalification,
  release_active=false, player_release=false. Un futur lock activé exige
  revue de toutes les preuves précédentes. Aucun automatisme ne doit
  transformer une candidature en release.

Le rapport homogène de session, construit après arrêt du vrai processus
propriétaire, est la future preuve à transmettre. Les tests hors ligne
et l'import du seed fermé ne sont pas un test de gameplay.
