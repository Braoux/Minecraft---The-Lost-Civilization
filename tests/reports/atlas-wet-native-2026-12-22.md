# #232 — Témoin natif d’une frontière humide existante

**Périmètre :** une réouverture réelle, locale, du Core Minecraft 1.21.1 / NeoForge 21.1.268 / Create 6.0.10 / Sable 2.0.6 / Aeronautics Bundled 1.3.3, sur une copie de la fixture fermée #222/#226. Aucun monde de campagne, aucun joueur, aucun port public, aucune pose ni demande de chunk par le harnais. Le serveur vanilla peut charger/enregistrer ses chunks au démarrage/à l’arrêt ; l’interface écoute uniquement sur loopback, ce qui ne certifie pas l’absence de toute communication sortante. Ni jeu ni déplacement.

## Méthode préétablie et exécution

- Sélection déterministe de la première face FULL/FULL selon l’ordre canonique des enregistrements et les directions cardinales retenues. Sur cette face, première paire eau explicite et première paire avec contrôle inconnu : 4 colonnes, 2 eau, 2 inconnu, 0 sec identifié. Aucun choix selon le résultat natif. Sélecteur et source fermée épinglés, plan Java confidentiel, deux lectures de sélection hors jeu concordantes.
- Clone complet avant ouverture : contenu de chaque fichier identique, inodes distincts, racine neuve, auteur séparé. Code relu indépendamment : deux références LevelChunk obtenues uniquement par getChunkNow ; bornes −64/320 vérifiées, lecture directe de chaque colonne du haut jusqu’au premier bloc non-air et lecture de son FluidState ; vérification d’eau consécutive plafonnée à 12 blocs. Aucun ticket ou chargement à la demande ; après 100 ticks sans les deux chunks chargés, arrêt NOT_LOADED sans relance. Plan exact 4 colonnes, deux paires sur face contiguë. Sources compilées Java 21 sur classes exactes du serveur installé ; trois classes et descripteur épinglés avant empaquetage. Les 3 JAR Core vérifiés avant/après ; une seule tentative réservée, 3 GiB max JVM, timeout 150 s.
- Résultat natif réel : code de sortie **0**, un seul marqueur MATCH et une seule ligne COUNTS (4 colonnes, 2 eau, 2 inconnues, 0 sec, 0 waterlogged, 0 écart de sommet/fluide/segment, 2 plafonds). Aucun REFUSED, FAILED, DIFFERED, NOT_LOADED ni marqueur d’arrivée joueur. Temps hôte jusqu’à l’arrêt : **19 616 ms**, pas un benchmark de génération ni de voyage.

## Relecture des fichiers après fermeture

| Mesure | Résultat |
|---|---:|
| Chunks FULL conservés | 51 |
| États de blocs comparés | 5 013 504 |
| Quartiles de biomes comparés | 78 336 |
| États de blocs et quartiles de biomes différents | 0 / 0 |
| Chunks avec listes d’entités de bloc et tags de structures différents | 0 / 0 |
| Enregistrements ajoutés / retirés / devenus FULL / FULL perdus | 0 / 0 / 0 / 0 |
| Fichiers hors régions overworld modifiés | 6 |

Source originale réépinglée identique avant, après copie, puis après exécution et comparaison. Les fichiers hors régions ne sont pas déclarés identiques ou inoffensifs ; aucune normalisation ni revendication de parité globale. Le code de lecture, plan, commande, journal brut et agrégat sont conservés hors dépôt dans une preuve privée vérifiée ; aucun détail géographique, sauvegarde, seed ni JAR publié.

## Décision

Le test est réussi **au périmètre des quatre colonnes existantes**. Deux séquences d’au moins douze blocs d’eau en tête ont été lues, mais douze est le plafond, pas une profondeur totale ; inconnu ne signifie pas sec. Pas d’écoulement, pression, bathymétrie complète, bassin versant, continuité d'un réseau entier, stabilité universelle ou validation joueur. #229 reste la cohérence du dessin d’auteur, #235 un dossier de fabrication ; la promotion du monde officiel demeure exclue. Ne pas répéter ce test pour extrapoler : la prochaine preuve est une petite fenêtre d’auteur confrontée au moteur natif, budget et couches distinctement contrôlés.
