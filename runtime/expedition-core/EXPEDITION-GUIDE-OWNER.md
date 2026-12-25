# Guides personnels — propriétaire de cycle de vie (candidat source)

La préparation d'une expédition peut déjà s'appuyer sur trois guides volontaires : secours (#512), comparaison cartographique (#521) et campement signé (#519). Le propriétaire natif `ExpeditionGuideOwner` compose ces guides sans modifier les sources historiques ni les preuves du laboratoire. Il réduit l'intégration future à une sélection explicite, sur le thread du serveur, d'un ou plusieurs de ces guides (aucune sélection implicite).

| Choix du propriétaire | Entrées accessibles au joueur (si ultérieurement intégrées) |
| --- | --- |
| `SAFETY` | `/tlc-secours aide`, `plongee`, `terrain`, `urgence` |
| `HELD_MAPS` | `/tlc-cartes aide`, `comparer`, `preparer` |
| `CAMP` | `/tlc-camp aide`, `preparer court`, `preparer bivouac`, `preparer expose`, `halte`, `repartir`, `foyer`, `repere a`, `repere b`, `outil main`, `outil secondaire`, `meteo` |

L'exécution reste exclusivement celle des guides natifs signés : acteur et connexion exacts, serveur dédié authentifié à profil sécurisé, niveau exact, réponse individuelle, limitation de débit. Aucun inventaire tiers, carte partagée, géographie, progression, télémétrie, buff ou état du monde n'est manipulé par le propriétaire.

## Contrat d'intégration ultérieure

- Le futur hôte doit retenir une seule poignée par dispatcher actif. Il décide explicitement des guides, du niveau et du moment; aucun événement, constructeur de mod, script ou profil existant ne déclenche l'installation.
- Appeler `installSelected(level, dispatcher, Set.of(Guide.SAFETY, Guide.HELD_MAPS, Guide.CAMP))` seulement après disponibilité du dispatcher **actif**, sur le thread serveur. Le niveau et le dispatcher ne sont pas fournis par un joueur. Pour zéro guide, ne rien installer.
- Une collision de littéral sélectionné refuse l'ensemble avant construction/enregistrement. Les littéraux non choisis ne sont pas touchés. En cas d'échec partiel d'enregistrement, les enfants sont fermés; Brigadier peut garder un littéral inerte jusqu'au remplacement du dispatcher. Aucun effacement de nœud ni contournement de collision.
- Fermer explicitement la poignée, sur le thread serveur, avant tout rechargement/remplacement du dispatcher, remplacement du niveau, changement d'autorisation ou arrêt. `retainIfCurrent()` permet au propriétaire de retirer une portée devenue invalide; ce n'est pas un listener ni une surveillance automatique. Ne jamais réutiliser un ancien dispatcher ni une poignée fermée. En cas d'échec ou de retrait, une prochaine installation exige un dispatcher sain et neuf si un littéral subsiste.
- Le choix `CAMP` utilise exclusivement [SignedCampGuide](SIGNED-CAMP-GUIDE.md), qui réutilise la classification native du campement sans appeler le registre historique non signé. Une collision avec l'ancien littéral `tlc-camp` refuse l'ensemble avant enregistrement. L'ajout n'active aucun choix précédemment configuré. Le compagnon (#520) reste verrouillé et non incorporé : l'interaction dédiée doit être consommée par un hôte qualifié avant l'interaction Vanilla.
- Ce candidat est uniquement une nouvelle composition source. Il n'est pas ajouté à un profil, à un pack, à un registre d'événements, à une sauvegarde ou aux workflows. Il ne valide aucun critère de connexion, comportement joueur, collision/rechargement runtime ou signature réelle. Avant une activation éventuelle : qualification de l'hôte et de son cycle de vie, refus des collisions/échecs partiels/rechargements, authentification réelle et commandes signées, vérification des cas refusés. Les tests de jeu sont actuellement suspendus.

## Provenance

Sources enfants historiques lues au commit `d4412cfeb380a4f1718c758cb4c3162259756e4c` et inchangées :
- `ExpeditionSafetyGuide.java` SHA-256 `59e87c54b39c9cf982ed82cc41aa68af6141b486e45859dca5927dc2f14b1849`
- `HeldMapComparisonGuide.java` SHA-256 `f7909a17970adb9dd290b01ada1b9d089c6b953ace15d94f3bc3db10f59e2671`
- `CampPreparationGuide.java` SHA-256 `4787d809a7ad7d0eb4c4fb51651167671be4c1440edb95133ee559521dc14d60`

Revue statique des signatures et des gardes. Compilation minimale Java 21 des cinq sources (propriétaire, secours, cartographie, service campement historique et adaptateur signé) sur les JAR locaux exacts Minecraft 1.21.1 (SRG) et NeoForge 21.1.268 (serveur patché en tête du classpath), via le module `jdk.compiler`: exit 0, quinze classes produites, note de dépréciation du guide secours préexistant. Une première invocation avec le serveur non remappé a échoué faute de classes nommées; correction du classpath, sans modification des sources historiques. Aucun test ni lancement de jeu.

Évolution #521 : la version actuelle de `HeldMapComparisonGuide.java` SHA-256 `f743b0823a4d228d8ef8f68ee7891e4434d73a6c438779957b83cef8594ff05a` ajoute uniquement une préparation personnelle dans le même argument signé ; les pins ci-dessus restent les preuves historiques de la première composition. Aucun changement de sélection, de racine ni d’activation. Voir `EXPEDITION-MAP-PREPARATION.md`.

**Actualisation CAMP — 25 décembre :** le choix propriétaire inchangé utilise le guide signé source étendu [préparation matérielle des repères](CAMP-WAYMARK-MATERIAL-PREPARATION.md). Les actions A/B sont volontaires, privées, sans pose ou lecture de monde; aucune nouvelle racine, autorité ou activation. Les preuves et pins ci-dessus restent historiques, la nouvelle compilation ciblée du guide est documentée séparément ; le futur inventaire de classes doit couvrir cette révision exacte.

**Actualisation CAMP — lecture d'un outil tenu :** [préparation personnelle à partir des composants bruts](CAMP-HELD-TOOL-PREPARATION.md) sur choix signé explicite d'une seule main. Ni nom personnalisé, autre main, inventaire, composant détaillé, preuve de prêt, prédiction, mutation ou activation. Le guide CAMP ferme désormais irréversiblement son propre scope sur rupture globale observée ou exception native, sur son thread propriétaire capturé ; le futur hôte doit toujours fermer l'ensemble du propriétaire avant reload. Aucun changement de racine, sélection d'owner ou licence de pose. Les pins ci-dessus restent historiques; la nouvelle compilation ciblée est documentée séparément.

**Actualisation CAMP — indicateurs météo volontaires (#519/#516) :** `/tlc-camp meteo` utilise la même portée signée et le même quota sur le tick courant, sans autre sélection du propriétaire. Lecture des seuls drapeaux globaux de l'Overworld exact et, si déjà disponible, d'un indice de cache de colonne statique native à la hauteur des yeux. Jamais de pluie locale, abri, météo future, vent, sûreté ou présence à bord déduits. Aucun appel de chargement, de priming, de météo locale, de mutation, nouvel inventaire, message automatique, coordonnées ou autorité. Voir [le contrat du guide](SIGNED-CAMP-GUIDE.md#actualisation-519--516--météo-volontaire-source-uniquement). Les preuves/pins antérieurs restent historiques ; nouvelle compilation ciblée uniquement, aucune activation ni qualification de jeu.
