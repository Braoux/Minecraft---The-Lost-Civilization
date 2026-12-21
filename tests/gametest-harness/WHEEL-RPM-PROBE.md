# Banc RPM : moteur + moyeu adjacent (non exécuté)

Tranche suivante de #38, **isolée et optionnelle**. Le contrôle `gradle -p tests/gametest-harness --no-daemon clean jar -PtlcWheelProbe=true` compile le harnais et vérifie la présence de la classe. Sans ce paramètre, la classe ne fait pas partie du JAR ; aucun JAR tiers ne devient une dépendance de compilation. Pour une future session autorisée, préparer les mêmes JAR Core via [le staging exact](CORE-STAGING.md). Ne pas installer sur un monde du groupe ni démarrer depuis cette PR.

## Dispositif et verdict attendu

- Une pierre témoin reste en place. Dans deux cases d’air adjacentes : moteur portable blanc et moyeu Offroad, tous deux orientés vers l’est absolu. La sortie du moteur est à l’est ; le moyeu reçoit par sa face arrière ouest. On vérifie l’orientation et l’identité des blocs à chaque lecture.
- Deux tests sur scène neuve, l’un alimenté par un charbon inséré via la capacité officielle, l’autre sans charbon. Le même état est observé aux ticks 40 et 41 : combustion cohérente, vitesse finie, génération, vitesse réelle du moteur et vitesse du moyeu dans la même tolérance de 0,01 tr/min. On compare les magnitudes (32 avec charbon, 0 sans charbon), pas les signes. Quatre lignes `TLC_WHEEL_OBSERVATION` documentent les mesures après assertions.
- Pas de pneu, pas de Sable SubLevel, pas de charge, pas de traction. La réussite ne démontrerait que la **transmission cinétique** à un moyeu stationnaire. L’étape mouvement nécessite un châssis assemblé avec pneus, le même témoin sans charbon, et des positions horizontales mesurées avant/après la retombée.

## Sources et limites

Les entrées sélectionnées restent Create 6.0.10, Sable 2.0.6 et Aeronautics Bundled 1.3.3, dans le manifeste exact du laboratoire. Les classes observées sont vérifiées par leur nom complet au runtime ; seuls les accesseurs publics primitifs `getSpeed()` et `getGeneratedSpeed()` sont invoqués. Pas de champ privé, `setAccessible`, NBT injecté ni modification d’accessibilité. Contrat appuyé par les sources amont [moteur Simulated](https://github.com/Creators-of-Aeronautics/Simulated-Project/blob/main/simulated/common/src/main/java/dev/simulated_team/simulated/content/blocks/portable_engine/PortableEngineBlockEntity.java), [moyeu Offroad](https://github.com/Creators-of-Aeronautics/Simulated-Project/blob/main/offroad/common/src/main/java/dev/ryanhcode/offroad/content/blocks/wheel_mount/WheelMountBlockEntity.java) et [cinétique Create](https://github.com/Creators-of-Create/Create/blob/mc1.21.1/dev/src/main/java/com/simibubi/create/content/kinetics/base/KineticBlockEntity.java). Les pages amont sont des sources de conception, pas une preuve d’exécution des artefacts épinglés. Aucune mesure n’a été exécutée.

## Vérification hors ligne d’un relevé brut

Le [run 50850280783](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/50850280783) a rapporté cinq tests obligatoires réussis depuis Minecraft, puis le job est devenu rouge dans le formateur Python. Les quatre relevés signés n’ont pas été publiés ; le fichier de test synthétique ne les remplace pas. Ce correctif n’écrase rien et ne lance pas un autre jeu.

Pour une future collecte autorisée, appeler le fichier versionné sans recopier la regex dans un heredoc ou une substitution textuelle : `python3 -B tests/gametest-harness/verify_wheel_transcript.py <relevé-brut>`. Le script n’écrit aucun fichier et imprime le JSON seulement après contrôle de la preuve serveur, des identités Core, des deux témoins carburant et des quatre mesures uniques. Il conserve les trois valeurs signées sous forme textuelle, y compris `-0.000`. Exécuter `python3 -B tests/gametest-harness/test_wheel_transcript.py -v` pour les essais hors jeu uniquement.
