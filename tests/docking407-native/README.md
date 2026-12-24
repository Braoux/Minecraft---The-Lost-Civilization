# #407 — preuve native minimale d'amarrage par connecteurs stock

Ce banc de test n'est ni un dirigeable livré ni le laboratoire joueur. Une coque Sable minimale de **13 blocs** repose sur un plancher, un connecteur fait face à un quai en monde statique. Les deux leviers ont des supports distincts. Aucune poussée, téléportation, injection d'état de paire, création de contrainte manuelle, faux joueur ou résultat de vol.

- Exécution locale Linux Python 3.12+ / Java 21, user+net namespace neuf (seulement loopback, aucune route externe), même source réseau épinglée et chargeur source-only de [#688](../crew-checkpoint-native/README.md). Le manifeste existant exact de 105 fichiers runtime Core, plus sous-JAR Simulated exact, est vérifié ; classes compilées sur NeoForge patché et JAR créés sans tierce dépendance embarquée. Aucun téléchargement, compte, port public ou ancien monde.
- Monde fictif neuf, authentification configurée, whitelist et OP vides, RCON/query/status désactivés ; quatre chunks terrain explicites Vanilla test-only, supprimés et fichier Forced vide vérifié après arrêt. Toutes les écritures concernent le monde de fixture unique, vérifié par nonce/root/seed.
- Stade négatif : quai seul alimenté, aucun pair ni contrainte. Stade positif : mobile également alimenté, deux extensions stock, deux références réciproques, deux connecteurs verrouillés, corps mobile distinct et handle fixe natif valide non virtuel ; mesure d'écart des extrémités, 40 ticks de maintien avec dérive maximale 0,15 bloc. Désamarrage en retirant l'alimentation du quai : références effacées et même handle invalidé, puis rétraction des deux extendeurs. Aucune copie directe des valeurs de sortie vers la simulation.
- Les limites de mesure sont conservées ; les réglages natifs n'ont pas été modifiés. Le corps est **supporté par le sol**, donc cette preuve ne démontre ni soutien d'un appareil flottant sous charge, ni tenue en vol, ni capture après approche dynamique, ni froid persistant, ni interaction joueur.

```bash
python3 -B tests/docking407-native/run_local.py \
  --runtime /chemin/local/installation-core-exacte \
  --java-home /chemin/local/java21 \
  --accept-eula
```

Le runner refuse si l'isolement namespace ne peut pas être établi. Les logs sont locaux et privés, la fixture est supprimée après succès ; en cas de refus, elle est conservée pour diagnostiquer et le processus est arrêté. Les identifiants/coordonnées du monde de campagne ne sont jamais utilisés.

## Résultat réellement exécuté le 24 décembre 2026 à 18h36 Paris

Java 21, Core exact, mod test compilé une classe, revue indépendante GO après correction du chargeur Python (exécution directe des octets source vérifiés, pas de réutilisation pyc). Exit 0 :

    TLC_DOCK407_ASSEMBLED cells=13 bodies=1 static_quay=1 actors=0
    TLC_DOCK407_SINGLE_POWER_PASS pair=0 constraint=0
    TLC_DOCK407_NATIVE_LOCK reciprocal=1 handle_valid=1 virtual=0
    TLC_DOCK407_NATIVE_RELEASE reciprocal=0 handle_invalid=1
    TLC_DOCK407_PASS body_same=1 native_lock=1 hold=1 release=1 actors=0 support_fixture=1 flight=0
    TLC_DOCK407_HOLD_METRIC max_drift=0.000000
    TLC_DOCK407_LOCAL_CLEAN_STOP loopback=1 isolated_network=1 persisted_forced_empty=1 udp_inside_namespace=2 actors=0
    TLC_DOCK407_LOCAL_PROOF_PASS source_unchanged=1 support_fixture=1 player_proof=0 flight=0

Les deux sockets UDP éphémères sont confinés au namespace sans interface ni route externe ; aucun autre listener TCP. Le handle natif valide puis invalidé est un résultat mécanique réel, pas une simple paire virtuelle. Aucun monde ou JAR tiers publié. Prochain pas : vraie coque habitable lente, approche et tenue de quai, puis froid séparé et essai authentifié.
