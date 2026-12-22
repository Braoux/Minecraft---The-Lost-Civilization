# ADR — Chaîne d’édition du monde de référence

**Statut :** décision de chaîne retenue au périmètre de la conception (#215), réversible. **Base :** #123 A/E/H, main `d62c58589bfb53680caa0b1c2dfd151e0ffa257a`. Ne sélectionne ni monde officiel, ni preset de densité, ni ouvrage.

## Décision

Prendre la **création native hybride** comme voie de référence à qualifier : un atlas d’auteur privé et versionné décrit les grandes formes et les contraintes ; un monde natif borné les matérialise sur une nouvelle copie ; les décisions locales se prennent sur les observations du monde réellement généré. L’archive native vérifiée, et non le preset ou la seed, devient la source de vérité des blocs à partir de sa promotion. Ne convertir aucune intention d’atlas en réalité de terrain, aucun tracé en droit de poser. **Le profil de densité expérimenté en #130 n’est pas adopté.** Garder la première expédition sans travaux comme témoin tant qu’un usage n’impose pas de petit correctif (#185).

| Option | Décision et compromis |
|---|---|
| Génération native hybride | Candidat. Conserve le monde effectivement créé par le moteur cible et permet de confronter contraintes d’auteur et écarts natifs. Coût : observations, contrôle des écarts et stockage d’archives ; aucune fidélité macro ou parité de génération présumée. |
| Carte importée / édition hors jeu | Repli réversible si le relief requis reste hors d’atteinte du natif borné. Plus de contrôle éditorial apparent, mais parité à démontrer : biomes, fluides, ressources, structures, métadonnées et frontières sur le runtime épinglé. Tester une petite importation isolée ; pas de transplantation de régions ni de mélange avec une sauvegarde habitée. |
| Seed sélectionnée + corrections locales | Bon témoin de survie et option d’une courte tranche si le naturel suffit. Ne garantit ni les formes/décisions régionales ni la reconstitution de la même carte ; aucun dossier de release ne se réduit à une seed. Corrections uniquement après besoin et témoin no-work. |

## Registre de fabrication : une vérité par étape

| Étape / responsable | Entrée → sortie versionnées ; vérité au périmètre |
|---|---|
| A. Auteur territoire | Brief privé → atlas macro privé (relief/bathymétrie, eau, biomes/climat, réservations, régions libres et interfaces d’extension, couches indépendantes avec provenance, unité et inconnus). L’atlas est la vérité **du projet**, non des voxels ni de la circulation. |
| B. Harnais natif / exploitation | Atlas révisé + recette épinglée (périmètre, ordre et limites, runtime/pack, paramètres) → monde de laboratoire jetable effectivement généré, journal de génération et archive intacte. Aucune hypothèse de reconstitution par recalcul. Toute promotion ultérieure se fait sur une copie de cet artefact exact. |
| C. Observation / QA | Archive épinglée → relevé d’observations indépendantes et carte d’écarts/aperçu privé, avec scope, états inconnus, résolutions et méthode de prélèvement. Le relevé date l’état constaté ; il ne remplace ni l’archive, ni un verdict de jeu. |
| D. Conception / relecteur indépendant | Observation + profil directionnel et besoin d’expédition → candidats aller/retour, audit de composition/emprise ; seulement si besoin démontré, plan conditionnel, devis et témoins exacts avant/après sur copie. Pas de pose sans nouvelle vérification indépendante des gardes et autorité séparée. Ne jamais confondre diagnostic de coûts, approbation et travaux exécutés. |
| E. Publication / mainteneur et validation joueurs | Archive exacte + manifeste des entrées/versions, preuves de relecture et restauration, écarts acceptés, sous-ensemble public sans spoilers → **candidat de référence** puis décision explicite de sortie. Une sauvegarde de jeu née de cette référence évolue séparément ; l’archive n’écrase jamais le joué. Les extensions sont additives, versionnées, par zones nouvelles, contrôlées aux coutures et répétées sur une copie, avec retour arrière testé. Aucun rafraîchissement destructif de chunks habités. |

Séparer dépôt public (outils, fixtures et résultats agrégés) et espace d’auteur (atlas, vues même délocalisées, exports, sauvegardes et accès restreints). Les empreintes liées au scope prouvent la cohérence des entrées, pas leur vérité ou leur autorisation. Un diff d’auteur doit être revu sur la bonne copie ; une archive restaurée doit être vérifiée avant sa reprise.

## Preuves et portes

- **Natif :** #130 a relevé 1 445 différences de hauteur hors support en A/B. #139, mêmes entrées en A/A, en a constaté 861 hors support, axe stable sur cette paire. Pas de cause établie, pas de soustraction A/A de A/B, pas de témoin d’eau. Les observations justifient de figer les octets du monde réel et de ne pas répéter le même essai, pas de refuser toute approche native.
- **Hors jeu :** #167/#171 calculent profils directionnels et coûts additifs v2 (mêmes catégories nommées, conventions de coût différentes de v1). #170/#210 sur 504 colonnes et six liaisons observent le même choix directionnel et des coûts v2 recomposables sur le découpage testé ; aucun gain physique. #204 donne une vue tuilée locale, pas une carte certifiée. #176/#181 montrent pourquoi un axe calculé ne suffit pas pour autoriser l’emprise ; le témoin sans travaux reste préférable.
- **Avant un échantillon de plusieurs régions :** confirmer la continuité terre/eau (bassins versants, exutoires, côtes et niveau/bathymétrie), contrôler volumes d’eau et zones inconnues en natif sur des points indépendants, préserver ressources et structures sans supposer parité hors échantillon ; comparer les témoins miroir et coutures. Refuser élargissement si couche ou raccord inconnu critique.
- **Avant l’échelle continentale :** procéder par fenêtres et quota : mesurer temps de génération/chargement, RAM, stockage par région et coût du back-up/restore, puis fixer plafond et marge. Ne pré-générer massivement ni financer sans décision et budget. Vérifier la reprise après interruption de fabrication sans écraser un artefact de référence.
- **Avant une carte officielle :** relecture d’archive et restauration indépendante, preuve de préservation des zones libres et habitées, retour/extension sur copie. Chronométrer aller, retour et halte sur un itinéraire sans travaux puis sur variantes utiles, en séparant géométrie, banc sans joueur et vrais essais (#199). Tester compréhension, trajet vécu, repli et retour avec joueurs ; ni distance, ni métrique atlas, ni AABB ne prouve une durée ou un passage en véhicule. Décider du bon écart entre régions sur ces preuves, pas sur grandeur affichée.

**Prochain incrément :** assembler un dossier de fabrication/relecture pour une petite paire de régions et une lisière additive, sans augmenter l’emprise de génération tant que les portes de budget, eau et temps de voyage n’ont pas leurs premiers témoins distincts. Aucune capacité activée par cet ADR.

