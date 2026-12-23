# #3 — Audit des licences et du contenu remis (23 décembre 2026)

**Contrôle documentaire et d’inventaire, non juridique, sans exécution Minecraft.** Huit ZIPs privés effectivement remis au commanditaire ; les descripteurs de `lab/playable/releases/` et les empreintes exactes ont été rapprochés. Lecture récursive ZIP/TAR, CRC des ZIPs et contrôle du contenu des `.mrpack`. Aucun JAR tiers, installateur Minecraft/NeoForge, bibliothèque JVM ou shader n’est empaqueté dans ces huit ZIPs. Les références officielles restent téléchargées par le lanceur. Cela ne qualifie ni rendu, ni physique, ni joueur.

| ZIP remis (préqualification) | SHA-256 | Entrées extérieures | Références, hôtes internes |
|---|---|---:|---|
| TLC-Playlab-0.1.1 | `eb65fad742929de252460e40756bca19cfdaf0b721a933eea5438265d484b439` | 30 | Core ; aucun JAR |
| TLC-Labo-Rail-0.1.0 | `479d584957209bbafdc1ea553df42c743d4ff915dd54d42d3cd10b314047b9b2` | 9 | Core ; archive interne 30 entrées, hôte TLC rail |
| TLC-Labo-Vol-Civil-0.1.0 | `f8d07fc7bc0516c388b4284da48e8161480f8bc8c889c60d3946546fac363f36` | 11 | Immersive Aircraft ; archive interne 23 entrées, hôtes TLC seed et joueur |
| tlc-naval294-player-test | `e45e44b3ccfb0f05a27148ea9749b69f4b67584551a12979a3a6eb1df0b0ef2c` | 9 | Core + Deep Seas + Sodium client ; archive interne 33 entrées, hôte TLC naval |
| tlc-playlab-ground-0.1.0 | `a03e347e0e730c34b127c2458a5c8be2cf9605b2a7381413ab97bd64db5c1fc5` | 12 | Core ; TAR monde 30 entrées sans JAR, hôte TLC joueur |
| tlc-playlab-train-create-0.1.0 | `6f0f78f0a7160c992e98361b16efbc4c98f0911f9d4970979a2d0eee5db33a7e` | 10 | Core ; TAR monde 29 entrées sans JAR |
| tlc-playlab-train-coop-0.1.0 | `9d8ebaa6c3044338161bf8821daa28c1ec6d5f5ffcb7655503ca50efad48ea77` | 10 | Core ; TAR monde 32 entrées sans JAR |
| tlc-playlab-submarine-0.1.0 | `9db9b9411a8499d6415da2dc23ce94b904fd654f73fe7d56c49cfd5df6fa3f48` | 13 | Core + Deep Seas + Sodium client ; TAR monde 30 entrées sans JAR, hôte TLC joueur |

Chaque `.mrpack` contient uniquement `modrinth.index.json`. Les fichiers référencés ne sont pas inclus ; la vérification d'intégrité des références est décrite dans [pack/README.md](../pack/README.md). Les éventuelles bibliothèques imbriquées des JARs officiels sont obtenues avec leur téléchargement amont, pas redistribuées par le ZIP TLC. Le profil de rendu Sodium seul et les profils expérimentaux antérieurs ne deviennent pas des dépendances du Core.

## Licences des références directes

Toutes les versions ci-dessous sont les variantes NeoForge 1.21.1 exactes des manifestes contrôlés. Les licences indiquées sont celles déclarées par les éditeurs ou les fichiers des binaires ; aucun droit supplémentaire de redistribution, modification ou publication commerciale n’est déduit.

| Référence (lien éditeur/version) | Licence déclarée / preuve | Distribution TLC |
|---|---|---|
| [Create 6.0.10](https://modrinth.com/version/UjX6dr61) | JAR officiel SHA256 `ef87fe5709f1ba1f5b8bb20a2925b5afb4669e178fd6d8bf10c167759eefe37a` ; fichier de licence interne distingue code MIT et assets All Rights Reserved. | Référence uniquement |
| [Sable 2.0.6](https://modrinth.com/version/fg9dTRz9) | JAR officiel SHA256 `9c199157843bf953a47dff625fc5bb41c01a90538d35ad18e6996bbcb8a617c2` ; métadonnées et LICENSE.md PolyForm Shield 1.0.0. | Référence uniquement |
| [Aeronautics Bundled 1.3.3](https://modrinth.com/version/demX2roU) | JAR officiel SHA256 `f430c52eedc1a20f7458c9f5b07cc212fe90869bd302c69c6dedf7b75a2a5c9f` ; fichier de licence interne distingue code MIT et assets All Rights Reserved ; bundle inclut Aeronautics, Offroad, Simulated. | Référence uniquement |
| [Create Deep Seas 3.4.8](https://modrinth.com/version/ZL3n46XL) | Page officielle de version : All Rights Reserved. | Référence uniquement (naval/sous-marin) |
| [Sodium 0.6.13](https://modrinth.com/version/Pb3OXVqC) | Page officielle de version : PolyForm Shield 1.0.0. | Référence client uniquement (naval/sous-marin) |
| [Immersive Aircraft 1.7.0+1.21.1](https://modrinth.com/version/xO17G766) | Page officielle de version : GPL-3.0-only. | Référence uniquement (profil civil indépendant) |

Les modules auxiliaires Flywheel 1.0.6/Ponder 1.0.82 (MIT déclaré), Companion 1.6.0 (MIT déclaré) et Veil 4.3.2 (LGPLv3 déclaré) sont identifiés dans les métadonnées des JARs amont Core ; inventaire non exhaustif de toutes les bibliothèques transitives. NeoForge 21.1.268 est téléchargé depuis son [Maven officiel](https://maven.neoforged.net/releases/net/neoforged/neoforge/21.1.268/) ; le [projet NeoForge](https://github.com/neoforged/NeoForge) déclare LGPL-2.1, Minecraft reste soumis à son [EULA](https://www.minecraft.net/eula). L’image Docker est référencée par digest par les lanceurs, jamais incluse. Aucune conclusion de licence globale « tout MIT ».

### Profil spatial distinct, candidat seulement au moment de ce relevé

Références : [Ad Astra 1.16.26](https://modrinth.com/version/9pnKHdCG) (Terrarium Licence), [Resourceful Lib 3.0.12](https://modrinth.com/version/x99nCLTm) (MIT), [Resourceful Config 3.0.11](https://modrinth.com/version/lSbyRD6v) (MIT), [Common Storage Lib 0.0.10](https://modrinth.com/version/SCkdlli6) (MIT). Déclarations des pages exactes ; `.mrpack` candidat à manifeste seul, profil séparé. Ne présumer ni redistribution, ni départ spatial, ni quatre acteurs. La décision de livraison reste conditionnée au ZIP propre et au smoke exact.

## Notice TLC : reste à résoudre avant nouvelle diffusion

Les six JARs hôtes internes effectivement inclus (rail, deux variantes air civil, naval, terrestre, sous-marin) sont des classes `fr/tlc/` générées pour les bancs et déclarent MIT dans leur `META-INF/neoforge.mods.toml`. Les JARs examinés ne contiennent pas de fichier LICENSE/NOTICE autonome ; le dépôt public ne présente pas de fichier LICENSE à sa racine à la date du relevé. **Une déclaration de métadonnée n'est pas le texte de licence ni une décision de droits sur tout le projet.** Il faut faire établir la notice et le périmètre des hôtes TLC par le titulaire des droits, joindre le texte exact aux prochaines versions, puis revérifier les ZIPs ; ne pas modifier silencieusement les huit ZIPs déjà remis. Le code de la campagne et les contenus d'auteur ne sont pas couverts par cette vérification.

## Iris / Complementary : variante refusée pour la base actuelle

[Profils graphiques](graphics-profiles.md) : les trois candidats officiels Iris [1.8.8](https://modrinth.com/version/oXIoDcGE), [1.8.12](https://modrinth.com/version/t3ruzodq) et [1.8.14-beta.1](https://modrinth.com/version/KduFYu4t) portent une dépendance requise Minecraft `[1.21,1.21.1)` dans leurs métadonnées relues, excluant 1.21.1. Décision documentaire de **ne pas adopter cette combinaison exacte** ; [Complementary Reimagined r5.6.1](https://modrinth.com/version/OfRF7dTR), licence personnalisée, reste non distribué et hors Core. Aucun contournement du vérificateur de dépendances, aucune mesure FPS ni preuve de rendu. Une nouvelle version compatible exigerait un ticket d'admission distinct.

### Réconciliation #3
- [x] Inventaire et politique de non-redistribution des références directes des huit ZIPs remis, licences et liens éditeurs contrôlés.
- [ ] Notice/licence des hôtes TLC effectivement embarqués : décision de périmètre et texte exact manquants ; ne pas cocher entièrement le critère historique des notices de distribution.
- [x] Écarter explicitement la combinaison Iris + Complementary examinée sur la base exacte actuelle.
- [ ] Rendu et compatibilité physique avant adoption : preuves natives partielles et essais clients/GPU restants ; aucune fermeture du ticket #3 par cet audit.
