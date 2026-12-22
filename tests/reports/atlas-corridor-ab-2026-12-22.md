# #130 — Banc natif synthétique A/B : résultat du 22 décembre 2026

**Exécution réussie ; candidat de densité non adopté.** [Run 51118416664](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51118416664), job 157857216257, conclusion success. Workflow #134, commit d'armement `9681aa6a6255b68e0ab86381884e23b7f66a4f29` ; source revue/compilée `90942df07f67525247bb26b97f471628ea1a2528` (#132). GitHub-hosted Ubuntu 24.04, deux mondes synthétiques neufs, Minecraft Java 1.21.1 / NeoForge 21.1.268 avec modules atlas et harnais uniquement, pas le Core entier. Garde d'autorité, checkout exact, préchargement, étape native et fin de job verts. Boucle réseau locale isolée, pas de joueurs ni de port public.

| Preuve | Control | Candidate |
|---|---:|---:|
| Chunks demandés puis 55 entrées de région sauvées présentes après arrêt | 55 | 55 |
| Colonnes distinctes lues | 14 080 | 14 080 |
| Temps du harnais après requête (pas temps global ni temps de jeu) | 5,971 s | 4,971 s |
| Axe : moyenne des écarts absolus entre voisins de hauteur du sol | 0,936508 | 0,857143 |
| Axe : p95 des mêmes écarts | 7 | 6 |
| Axe : max | 9 | 9 |
| Transversal : moyenne | 0,922666 | 0,942351 |

Mêmes coordonnées synthétiques et graine inventée dans les deux mondes ; un changement de routage de densité prévu. Changement observé sur 2 420 hauteurs du sol au total dont 1 445 hors support horizontal prévu (10 397 colonnes extérieures, écart absolu moyen 0,680677). À l'extérieur : 23 identifiants de blocs à Y=0, 66 à Y=40, 129 à Y=80, 0 à Y=120 diffèrent. Aucune différence parmi les quatre biomes à Y fixes ; 14 biomes de surface (échantillonnés à hauteur du sol) diffèrent au total. Surface : aucun témoin d'eau dans les deux mondes, donc **aucune preuve de conservation hydrologique**. Le rapport agrégé exact est dans [le JSON associé](atlas-corridor-ab-2026-12-22.json).

**Interprétation et décision.** L'atténuation ne suffit pas à obtenir une voie praticable (max inchangé et légère dégradation de rugosité transversale). Les écarts hors bande et en profondeur interdisent de retenir le candidat comme un outil à effet local prévisible. Ce seul A/B ne distingue pas un effet indirect de génération d'une variabilité A/A native ; un contrôle A/A indépendant, avec même preset sur deux nouveaux mondes, est nécessaire avant attribution causale. En attendant, ne pas promouvoir le preset à la carte officielle ni modifier une sauvegarde jouée. Poursuivre les plans conditionnels d'ouvrages sur des reliefs observés plutôt que supposer une géométrie à partir du poids de densité. L'exécution #130 est achevée au périmètre du banc, le problème technique reste au #123.

**Provenance exacte du run (SHA-256 enregistré dans le journal)**

- Ressources locales Minecraft générées par ModDev : `8e9cf6f4b6eafb1c6bf745a67a61dd1736f31865cad409e5b2bec918667dab5e`
- JAR atlas : `0b9512db83af78330d46c472f875b6ba3a28009e24c328bd27ea16858efdddfb`
- JAR harnais : `57e8921138622f547a55d3dca5e9e8b86e017f1493222ef5f35bdffb0b189d02`
- Pack synthétique : `cc5a37f72e3fcf12446abebb17c00bb044c998ba4b2024278cc51aa31322c27f`
- CSV control : `f2ef71958fe7300b03cd67c31c5f9e2a44695048031a29bde4ed0c703df2a9c6`
- CSV candidate : `bbcc89e23bef1ccd9186de34bab6afd7eaf5818eaf1758524baec64837af8bfe`

Les empreintes ne redistribuent aucun fichier tiers ou monde. Le contrôle Anvil vérifie l'existence de 55 enregistrements bornés par monde, non leur contenu NBT complet après réouverture ; les lectures natives de terrain ont été obtenues **avant** l'arrêt. Pas de preuve de substrat complet, circulation, performance client, temps d'expédition, carte canonique ni qualité de jeu. Aucun verdict technique inféré pour les zones non mesurées.
