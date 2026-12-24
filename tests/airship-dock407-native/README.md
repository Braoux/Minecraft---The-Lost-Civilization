# #407 — dirigeable habitable, quai vertical prédéfini

Variante isolée dérivée de V7 (source SHA256 31de6de8177daa6c0bc67193b526b51520a52cbbd8824f98c2821ca6de068c6b) et de la fixture 687 cellules inchangée (SHA256 127bf13f533179e39631dc0d0176e6d3c33c7412f451eb8cca34654a52982182). Ajout strict de cinq cellules de toit (socle, connecteur orienté haut, levier), 692 au total. V7 historique inchangé. Quai et mât **fixes** placés avant assemblage et avant la première observation de pose. Source d'essai hors pack joueur, Core exact et namespace réseau isolé #688/#690.

Reproduire sur Linux/Python 3.12+/Java 21 et l'installation Core locale exacte, sans téléchargement :

```bash
python3 -B tests/airship-dock407-native/run_local.py \
  --runtime /chemin/local/installation-core-exacte \
  --java-home /chemin/local/java21 \
  --accept-eula
```

Le runner réutilise la garde source-only épinglée, les 105 fichiers runtime vérifiés et l'isolement réseau nouveau namespace lo-only, sans route externe et aucun fallback. Ne pas exécuter sur un serveur joueur. Java est recompilé contre NeoForge patché et les neuf sous-JAR en compile-only (aucun tiers redistribué). Port test TCP local uniquement, joueurs/OP/whitelist vides, RCON/query désactivés ; aucun monde de campagne. Un chunk terrain vanilla détenu est relâché et le fichier Forced vide contrôlé après l'arrêt.

## V1 réelle, 24 décembre 18h48 Paris — refus conservé

Coque 692, stock config 20° / 0,5 bloc / 1000, réelle ascension (LIFT t576, capacité455, gaz182, rempli181,45, lift272,17, up1,000, moteurs désengagés). Garde conservative de dégagement du quai refuse à la phase de vol stationnaire avant l'activation des deux connecteurs (distance des extrémités 0,8420, aucune paire ni handle). Chunk proprement relâché ; pas de claim d'amarrage ni de vol stationnaire complet. Source V1 conservée par commit 1360fe54f09ed84a45dd95106144b651c0f50090. Aucun acteur ou sauvegarde joueur.

## V2 réelle, 24 décembre 18h50 Paris — réussite verticale

Correction **géométrique** : quai statique surélevé d'un bloc, même seuil strict de dégagement relatif à la cellule d'extension (0,03 bloc), conservation des critères de portance, pose et phases ; diagnostic d'écart signé. Revue indépendante GO après correction de la propriété EXTENDED exacte du roof, contrainte et impulsion réellement observées durant les 40 mêmes ticks sous-flottants, enveloppe conservatrice 8 coins hors mât/quai/sol, ordre strict des marqueurs. Aucun appel de liaison directe ni injection de force, pas de nouveau mod. Java21 compile 4 classes et exécution réelle terminée exit 0 :

    TLC_AIRDOCK_QUAY_PREBUILT fixed=1 powered=0 height_variant=2
    TLC_AIRDOCK_CONFIG_STOCK angle=20 distance=0.5 strength=1000
    TLC_AIRDOCK_HULL_ASSEMBLED cells=692 original=687 roof_delta=5 actors=0
    TLC_AIRDOCK_SINGLE_POWER_PASS pair=0
    TLC_AIRDOCK_RELEASE_PASS handle_invalid=1 reciprocal=0
    TLC_AIRDOCK_VERTICAL_PROOF_PASS loaded_hold=1 safe_release=1 hover_after=1 cells=692 actors=0 pilot=0 touchdown=0 speed_requirement_open=6.0
    TLC_CREWAIR_FORCED_RELEASED remaining=0
    TLC_CREWAIR_PASS mode=seed
    TLC_AIRDOCK_LOADED_METRICS fill_ratio=0.9256 lift_ratio=0.9256 drift=0.000008 impulse=3.475694
    TLC_AIRDOCK_LOCAL_CLEAN_STOP loopback=1 isolated_network=1 persisted_forced_empty=1 udp_inside_namespace=2 actors=0
    TLC_AIRDOCK_LOCAL_PROOF_PASS source_unchanged=1 vertical_approach=1 player_proof=0 touchdown=0

Le parseur exige notamment l'ascension et 100 ticks de hover **quai non activé avant**, un lock natif réciproque et non virtuel à un écart ≤ 0,5 bloc puis le maintien de 40 ticks consécutifs à remplissage et lift×pression/masse ≤ 0,97, avec une mesure positive d'impulsion native dans cette même fenêtre. La charge verticale est issue de la variation du gaz stock ; la coque est dégagée du sol, du mât et du corps fixe du quai. Les deux extensions natives sont seules autorisées en contact. La flottabilité mesurée revient dans la fenêtre avant coupure redstone, le handle est invalidé et le hover indépendant après rétraction est observé. Les minimums mesurés sont 0,9256 du remplissage neutre et 0,9256 du ratio lift×pression/masse, dérive maximale 0,000008 bloc durant hold et impulsion native 3,475694 (unité provider, ne pas convertir en newtons sans qualification).

**Périmètre :** ascension verticale, capture, tenue sous portance et relâchement à re-équilibrage sur vraie coque de taille habitable. Cela ne démontre ni l'atterrissage, ni le trajet horizontal à destination, ni la vitesse cible 6 blocs/s, ni le froid amarré, la locomotion/passagers ou le pilotage humain. Le contrôle utilise des leviers et molettes natives dans un banc sans acteur, pas une interface de jeu. Aucun pack utilisateur/alpha n'est modifié. Prochain pas : sauvegarde à quai et relock natif après froid, puis route et vraies commandes d'équipage.
