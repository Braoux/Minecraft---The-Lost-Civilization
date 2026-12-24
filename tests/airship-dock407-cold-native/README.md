# #407 — sauvegarde du dirigeable amarré, reprise sur copie et nouveau départ

Variante distincte du [dirigeable V2 à 692 cellules](../airship-dock407-native/README.md) et de ses scripts propres, aucune modification du banc déjà qualifié ou du pack joueur. Le runner réutilise les octets source vérifiés du runner V2 (SHA256 c1ea598c0d123db954f668b5aa0d6f47f637f601dfd41bb82da9dd749cb5120c), le helper namespace #688, la fixture 687 inchangée, le delta de toit +5 et les 105 fichiers runtime exacts. Java 21 / NeoForge 21.1.268 / Core, Linux Python 3.12+ avec isolation user/net lo-only, EULA explicitement accordée pour ce banc.

```bash
python3 -B tests/airship-dock407-cold-native/run_local.py \
  --runtime /chemin/local/installation-core-exacte \
  --java-home /chemin/local/java21 \
  --accept-eula
```

1. Seed réel : même montée/hover, capture verticale, preuve sous portance réduite, puis rétablissement de la flottabilité. Arrêt volontaire **encore amarré**, handle natif valide et corps dégagé du sol. L'identité (UUID, slot) et position/bases orthonormées sont consignées dans un marqueur local canonique de ce banc seulement ; aucune donnée joueur.
2. Arrêt ordinaire, liste 0 joueur, Forced vide et empreintes de toute la sauvegarde fictive (fichiers réguliers sans liens, limites, verrou racine omis) conservées. Crée un nouveau dossier isolé, clone exact vérifié de la sauvegarde fermée, copie marqueur, aucune remise à zéro ou réensemencement.
3. Démarrage froid du clone : corps/slot natifs identiques, même position à 0,20 bloc et même base d'orientation à 0,08 près, connecteurs réciproques réellement réassociés par leur cycle natif et vrai FixedConstraintHandle valide non virtuel ; pas de création manuelle de liaison. Vérifie le maintien sûr et flottabilité 40 ticks, commandé uniquement par les mécanismes stock ; coupure du quai invalide le handle, hover réel après rétraction. Arrêt propre ; original, clone source et runtime d'entrée vérifiés inchangés. Pas de vrai joueur, aucune revendication de rétablissement automatique d'autorité d'équipage.
4. Si relock froid, sûreté, pose, release ou source intacte échouent, refuser et conserver la fixture pour inspection. Aucun fallback réseau, écrasement/auto-reset, ni sauvegarde de campagne utilisée.

## Résultat réel du 24 décembre 2026 à 18h58 Paris

Deux vrais processus successifs, même Core, source runtime vérifiée, sauvegarde native copiée dans une nouvelle racine, arrêt de chaque processus. Source Java exécutée SHA 931391212945df643a8e5b8c318a795b60855fec374b00693919d44fd306a427, runner exécuté SHA bf050fe8c198f2f1dae49804eafb2b690a065c8aacf0ae1634eb282ecae71dc7. Le diagnostic de refus phase 10/11 a ensuite été borné correctement (test de regex hors jeu, aucune condition de réussite ou d'exécution modifiée). Revue indépendante P1 pose corrigé par conservation des deux bases d'orientation et comparaison effective ; listener TCP revérifié après list. Résultat exit0 :

    TLC_AIRDOCK_COLD_SEED_PASS locked=1 body=1 safe_buoyancy=1 actors=0
    TLC_CREWAIR_FORCED_RELEASED remaining=0
    TLC_CREWAIR_PASS mode=seed
    TLC_AIRDOCK_COLD_LOCAL_STOP mode=seed isolated_network=1 persisted_forced_empty=1 actors=0
    TLC_AIRDOCK_COLD_SAVED_DRIFT 0.000004 basis_delta=0.000000
    TLC_AIRDOCK_COLD_HOLD_PASS ticks=40 same_body=1 handle_valid=1
    TLC_AIRDOCK_RELEASE_PASS handle_invalid=1 reciprocal=0
    TLC_AIRDOCK_COLD_PROOF_PASS same_body=1 relocked=1 safe_release=1 hover_after=1 cells=692 actors=0 pilot=0
    TLC_CREWAIR_FORCED_RELEASED remaining=0
    TLC_CREWAIR_PASS mode=cold
    TLC_AIRDOCK_COLD_LOCAL_STOP mode=cold isolated_network=1 persisted_forced_empty=1 actors=0
    TLC_AIRDOCK_COLD_LOCAL_PASS seed_copy_cold=1 original_unchanged=1 same_body=1 relock=1 release=1 actors=0

Le marqueur COLD_SAVED_DRIFT est extrait du vrai COLD_RELOCK_PASS. L'écart position monde est 0,000004 bloc et le delta de base mesuré 0,000000 (arrondi) entre sauvegarde et reprise. Ce n'est pas la même instance mémoire ni un handle sérialisé : le handle relock est recréé nativement. Données de fixture seules, aucun compte/client, aucun transport passagers, trajet horizontal jusqu'au quai, touchdown, vitesse6, autorité d'équipage réelle ni sauvegarde de campagne. Aucun monde/JAR tiers distribué.
