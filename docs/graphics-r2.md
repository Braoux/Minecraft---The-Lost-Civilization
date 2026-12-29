# TLC — Graphismes R2 (candidats, 26 décembre 2026)

Objectif : des paysages crédibles et un monde vivant à explorer à pied, en train, en aéronef et par mer, tout en préservant les contraptions Create/Sable. Le serveur public et les sauvegardes ne sont pas modifiés. Les profils sont distincts et réversibles ; R1 est conservé.

## Matrice et versions

| Effet | Fluide | Immersion | Qualité | Panorama | Labo unifié (uniquement) |
| --- | --- | --- | --- | --- | --- |
| Sodium 0.8.12 + FerriteCore 7.0.3 | Oui | Oui | Oui | Oui | Oui |
| Particular 1.6.3, EMF 3.3.17, ETF 7.2.11, Fresh Animations 1.11.3 | — | Oui | Oui | Oui | Oui |
| LambDynamicLights 4.8.12, lumière tenue ou portée | — | Fast | Fancy | Fancy | Fast |
| Particle Rain 4.0.5 | — | Oui | Oui | Oui | — |
| Better Clouds 1.13.11 + YACL 3.8.2 | — | — | Oui | Oui | — |
| Distant Horizons 3.3.2 | — | — | — | Oui | — |

Quatre profils alpha, respectivement 5, 11, 13 et 14 fichiers. Le cinquième candidat est **LAB UNIQUEMENT**, 16 fichiers, dérivé des neuf JAR serveur exacts du laboratoire unifié (Deep Seas, High Seas embarqué, Ad Astra, Immersive Aircraft et bibliothèques compris). Pas de mélange avec l'alpha, ni d'ancien Sodium 0.6.13. Effets de pluie, nuages enrichis et LOD exclus de ce candidat pour ne pas imposer des effets terrestres aux dimensions spatiales ni aux volumes submergés.

Les nouveaux artefacts exacts sont verrouillés dans `pack/graphics-r2.lock.json` :

- [FerriteCore 7.0.3](https://modrinth.com/version/x7kQWVju) : optimisation mémoire, déployée côté client uniquement.
- [LambDynamicLights 4.8.12](https://modrinth.com/version/bOIG2u1l) : éclairage mobile, vérification de sensibilité à l'eau activée ; le JAR NeoForge contient son runtime, son API et bibliothèques embarquées. Pas de Fabric API à installer sur NeoForge.
- [Particle Rain 4.0.5](https://modrinth.com/version/fUkofi3G) : pluie, neige et poussière ; vérifier les éventuels doublons et surcoûts avec Particular.
- [Distant Horizons 3.3.2](https://modrinth.com/version/Ez3cx7Yd) : LOD client optionnel, radius 64 chunks, faible charge CPU ; `generatorPlan=DISABLED`, `chunkGeneratorMode=PRE_EXISTING_ONLY`, mises à jour automatiques désactivées. Les zones non reçues du serveur ne sont pas révélées ni générées. Les LOD sont un cache de terrain déjà chargé ; ils n'augmentent ni la distance de simulation, ni la visibilité des véhicules ou des joueurs. Le plafond de 64 chunks ne garantit pas leur disponibilité.

Les tailles, SHA-1 et SHA-512 des 14 fichiers Panorama et des 16 fichiers labo ont été comparés aux téléchargements officiels. Les archives ne contiennent que l'index Modrinth et des réglages clients minimaux. Pas de redistribution de binaires tiers. Toutes les nouvelles références sont côté client exclusivement dans les packs. La publication n'écrit que les noms d'archives attendus dans le dossier de sortie, sans lire ni modifier les fichiers d'une instance Prism, d'un serveur ou d'un monde. L'option historique explicite `--verify-artifacts` lit séparément les artefacts du dossier choisi pour en vérifier les tailles et empreintes ; ne pas lui fournir une sauvegarde ou un profil contenant d'autres données.

## Installation et retour arrière

1. Garder Core et les anciennes instances. Installer Python 3.11+ si nécessaire ; générer via `Graphismes-TLC.cmd` ou télécharger les archives générées. Importer une nouvelle instance dans Prism, Java 21.
2. RTX 4060 : Qualité, puis Panorama seulement si utile. GTX 1660 Ti : Immersion, repli Fluide. Démarrer à 1080p, distance 8 chunks, plafond 60 FPS ; objectifs, pas résultats mesurés. Ajuster sur chaque PC.
3. Vérifier Fresh Animations dans le menu des packs de ressources. En cas d'absence, l'activer dans ce menu, sans écraser la configuration d'une ancienne instance.
4. Si le menu, les matériaux, les véhicules ou la connexion contrôlée échouent, fermer l'instance et revenir à Core / profil précédent. Ne jamais changer le serveur pour un problème purement graphique.
5. Le labo est exclusivement un candidat expérimental à importer à part (génération `python -B pack/build_graphics_r2.py --include-unified-lab`), pas une livraison serveur ni une carte de campagne.

### Conserver les anciens fichiers de profil

R1 et R2 prévalident l'ensemble des sorties connues de leur lot (le laboratoire séparé uniquement si demandé) **avant toute écriture**. Une archive déjà présente est réutilisée uniquement si elle est ordinaire, non liée et identique octet pour octet ; même taille et nom ne suffisent pas. Une différence, une cible non ordinaire, un lien symbolique/reparse, un alias de dossier ou un parent absent/non ordinaire fait refuser le lot. La portée du dossier est comparée à son chemin canonique seulement après examen lexical des parents. Les préfixes ambigus, les chemins Windows relatifs à un lecteur, UNC/périphériques et composants réservés, flux alternatifs, points/espaces finals ou tildes d'alias sont refusés ; aucune conversion silencieuse vers un autre dossier. Seules les créations exclusives de nouveaux fichiers et, si nécessaire, du dernier dossier de sortie et du sous-dossier fixe `graphics-lab` sont permises. Aucun fichier existant n'est écrasé, renommé ou supprimé. `--check` reste sans création de dossier ni publication.

Si une ancienne archive diverge, **conserver le fichier** : après s'être assuré que `dist/` existe, choisir un dossier neuf au lieu de remplacer l'ancien :

```powershell
python -B pack/build_graphics_r2.py --out dist/essai-2
```

Le parent doit déjà exister. Dans le clone, seules les sorties sous `dist/` sont admises ; hors clone, choisir un dossier dédié qui n'est pas un parent du clone, un dossier de monde, de serveur ou d'instance Prism. Le constructeur ne reconnaît pas arbitrairement ces chemins externes comme des sauvegardes. Le dossier et ses parents doivent rester ordinaires, stables et sous le contrôle exclusif de l'opérateur. Les vérifications d'identité de chemins et la création exclusive protègent contre un conflit observé et un fichier existant ; elles ne constituent pas une défense contre le remplacement hostile concurrent d'un parent. Pas de transaction multifiche ou de garantie en cas de panne : si une erreur imprévue survient après une création, **conserver les fichiers éventuellement créés ou partiels**, inspecter ou choisir un autre dossier, ne pas effacer d'office. Les profils, versions de mods, index et octets générés restent inchangés. Aucun accès à Docker, jeu, compte ou état du serveur.


## Barrières et protocole

Iris 1.8.14-beta.1 annonce 1.21.1 mais la plage Minecraft interne [1.21,1.21.1) exclut cette version ; les candidats Iris 1.8.8/1.8.12 présentent la même incohérence. Veil/Sable 2.0.6 exige Sodium >= 0.8.12-alpha.2 s'il est présent. Aucun contournement du chargeur, aucun OptiFine/Oculus/Embeddium, ni autre moteur de rendu concurrent. Shaders externes = HOLD. [Preuves antérieures](graphics-profiles.md).

[SSRD 1.8.8](https://modrinth.com/version/Zdhm9p2k) est un candidat de R&D intéressant pour les objets Sable à distance, mais modifie les mécanismes de chargement côté serveur ; installation des deux côtés et qualification dans un serveur jetable nécessaires. Ne pas ajouter au serveur alpha ni distribuer son JAR. Ne pas présumer que Distant Horizons affiche les contraptions. Fog et culling supplémentaires reportés (risque eau/espace/objets mobiles) ; pack de textures 32x reporté (métadonnées de pack suspectes dans le téléchargement examiné).

| Scène (monde jetable ou session contrôlée autorisée) | Ce qui doit être vérifié |
| --- | --- |
| Forêt au soleil / coucher de soleil | feuillage, animaux immobiles et mobiles, transitions, pas de texture manquante |
| Nuit, torche ou lanterne en main | lumière mobile ; pas de scintillement ni de bloc invisible |
| Pluie, neige, bord de l'eau | pluie/eau, densité des particules, pas de doublon gênant |
| Train, automobile, bateau | roues, sièges, blocs mobiles, éclairage, vue conducteur/passager |
| Vol bas puis haut | silhouette du relief, transitions LOD et nuages, disparition des pièces, stabilité en mouvement |
| Plongée et remontée (labo) | surface, hublots, intérieur sec, profondeur, lumière et visibilité |
| Orbite / atmosphère (labo) | ciel, absence d'intempéries terrestres, transition, intérieur du vaisseau |

À chaque ligne : enregistrer profil, GPU, résolution, paramètres, FPS moyen, 1 % bas, pics de frametime, mémoire, erreurs et défauts visuels. Comparer à Core sur même parcours ; deux clients à paramètres distincts doivent pouvoir se connecter au même serveur de test. Objectif initial 60 FPS à 1080p sur les GPU cibles, à ajuster en fonction des mesures. Une preuve de menu sur GL logiciel n'est ni une preuve de compatibilité physique, ni un benchmark, ni une qualification de rendu en jeu. Le ticket #361 reste ouvert jusqu'à qualification effective.

`python -B -m unittest discover -s pack -p 'test_graphics*.py' -v` contrôle les verrous, parité, ségrégation, configuration LOD et archives. `python -B pack/build_graphics_r2.py --check --include-unified-lab --verify-artifacts <dossier>` permet de revérifier les fichiers officiels locaux (option répétable pour plusieurs dossiers). Aucune de ces vérifications hors exécution ne démontre à elle seule que NeoForge résout et lance les mixins.
