# Banc natif SavedData d'équipage (#120) — hors profil joueur

Reproduction locale Linux en environnement jetable, avec une installation Core exacte déjà présente. Ce banc ne doit jamais être installé sur un serveur joueur ou un runner personnel : il écrit et altère **uniquement** un monde de fixture inédit dans sa propre racine temporaire. Pas d'armement par défaut, pas de workflow public déclenchant Minecraft, aucun port publié ni compte joueur.

## Prérequis et exécution

- Linux, Python 3.12+ avec os.unshare, Java/Javac 21, user namespace et network namespace isolés utilisables par un utilisateur non-root sans droits sur le réseau de l'hôte.
- Runtime local Minecraft 1.21.1 / NeoForge 21.1.268 avec les trois mods Core épinglés. Le manifeste inputs.json exige les 105 chemins, longueurs et SHA-256 exacts des seuls dossiers libraries/mods ; il ne lit ni ne copie le monde, les logs, les paramètres, les comptes ou données joueur de l'installation source.
- L'opérateur accepte l'EULA pour le banc jetable. Le runner n'installe rien et ne télécharge aucun artefact. Exécuter uniquement après revue de la source :

```bash
python3 -B tests/crew-checkpoint-native/run_local.py \
  --runtime /chemin/local/installation-core-exacte \
  --java-home /chemin/local/java21 \
  --accept-eula
```

Le runner entre dans un nouveau user/network namespace via os.unshare dans le même processus, vérifie les deux identités distinctes avant de mapper uniquement l'UID/GID de l'utilisateur courant, puis vérifie uniquement l'interface lo et aucune route externe. Il met **uniquement le lo de ce namespace** en service. Pas de fallback sur une exécution normale si indisponible. Le processus Java utilise un environnement minimal, un home et un tmp distincts ; TCP Minecraft doit être lié exactement au loopback. Aucun autre listener TCP admis. Des sockets UDP éphémères de la JVM ont été observés sur hôte ordinaire, dont un wildcard : les premiers essais ont été refusés par la garde, même avec des marqueurs de données positifs. Dans un namespace réellement privé ne disposant que de lo, ces sockets ne peuvent pas recevoir de trafic externe ; le runner indique leur nombre et ne les présente pas comme absentes. Aucune modification du pare-feu, de la machine ou de la box.

## Scénario natif

1. Compilation Java 21 des quatre sources exactes, jar de test contenant uniquement les classes internes et métadonnées. NeoForge serveur patché avant SRG dans le classpath (les JAR vanilla/slim non patchés induisent une ABI incorrecte). Aucun JAR tiers distribué.
2. Vrai serveur NeoForge/Core avec monde plat, seed fictive, whitelist et OP vides, authentification configurée, port local sans RCON/query. Écriture explicite d'un SavedData contenant quatre contributions **synthétiques** régénérées indépendamment et digest attendu ; sauvegarde Minecraft, relecture NBT bornée, zéro joueur, arrêt ordinaire.
3. Second vrai démarrage du même monde jetable : stockage existing-only, digest exact, phase suspendue et autorité vide, refus de démarrer avant nouvelle présence supposée et quatre postes, replays rejetés ; pas de vrai acteur ni crédit d'arrivée. Refus du digest différent même quand l'objet est en cache. Fichier non dirty et octets identiques après arrêt.
4. Copie autonome du monde de fixture fermé, verrou racine omis. Modifie un octet du checkpoint dans un NBT gzip encore lisible (aucun fichier joueur) ; troisième serveur refuse l'objet via le parseur et le stockage existing-only. Le fichier altéré reste inchangé et l'original aussi ; aucun auto-reset.
5. Les rapports publics se limitent aux marqueurs agrégés, retour du processus et preuves de source intacte. Tout log est local/privé, limité, nettoyé après succès ; en cas de refus, la racine synthétique est conservée pour diagnostic et le processus est arrêté. Aucun artefact monde ni donnée de joueur n'est publié.

## Frontière

Le format SavedData est immuable et l'adaptateur attend un digest et une identité de monde/session/véhicule issus **indépendamment** de la sauvegarde autorisée de l'hôte. Le futur hôte doit vérifier les limites NBT réelles avant lecture via DimensionDataStorage, protéger la révision, intégrer sélection du checkpoint, CAS/arrêt et stockage du monde, et gérer l'état terminal et la reprise avec de vrais acteurs. Aucun coût, transport joueur, déverrouillage, déplacement physique, reprise de campagne ou restauration d'une sauvegarde jouée n'est prouvé par cette fixture synthétique. Voir [contrat des rôles](../../runtime/expedition-core/CREW-VOYAGE-CHECKPOINT.md).

## Preuve locale exécutée le 24 décembre 2026

Le banc exact a réussi après résolution de deux causes d'infrastructure : ordre du classpath patché et absence du binaire java dans un ancien wrapper de compilation ; puis garde réseau stricte refusant deux sockets UDP éphémères sur hôte ordinaire. Le correctif final réalise l'isolation des deux namespaces dans le même processus, sans paramètre de parent falsifiable ; revue indépendante GO. Trois démarrages réels sous Java 21 / NeoForge 21.1.268 / Core exact, avec un seul listener TCP loopback et deux sockets UDP confinés au namespace sans interface externe, zéro joueur, arrêt ordinaire après chaque étape :

    TLC_CREW_NATIVE_NETWORK_ISOLATED only_loopback=1 external_routes=0
    TLC_CREW_NATIVE_LOCAL_WRITE_PASS listener=loopback isolated_network=1 udp_inside_namespace=2 clean_stop=1 players=0
    TLC_CREW_NATIVE_LOCAL_READ_PASS listener=loopback isolated_network=1 udp_inside_namespace=2 clean_stop=1 players=0
    TLC_CREW_NATIVE_LOCAL_CORRUPT_PASS listener=loopback isolated_network=1 udp_inside_namespace=2 clean_stop=1 players=0
    TLC_CREW_NATIVE_STORAGE_PASS processes=3 recovered=1 corrupt_refused=1 checkpoint_unchanged=1 source_unchanged=1 synthetic_model=1 player_proof=0

Le readback et le refus sont de vrais résultats SavedData de Minecraft. Les contributions et présences du modèle sont synthétiques, aucune preuve d'authentification effective côté joueur, de reprise de la campagne ou de vol. Le runner élimine son monde temporaire après succès ; pas de données de jeu réelles ni d'artefact de ce monde publié.

## Adaptation source au contrat de préparation TEAM (#120)

Le banc historique a été adapté exclusivement en source : son helper de réclamation synthétique émet maintenant quatre confirmations **synthétiques** au tick choisi 100, et appelle `beginOrResume(fence,100)` ; le refus à la restauration utilise aussi ce contrat à deux arguments. Le digest/codec du checkpoint reste inchangé (ni les votes, ni l'horloge transitoire ne sont sérialisés). Les anciens résultats ci-dessus concernent les sources historiquement exécutées, pas cette révision. Aucun pin d'artefact, runner, workflow, garde de réseau ou activation n'est modifié ; aucune nouvelle exécution native pendant la pause. La vraie autorité d'horloge, de présence et de consentement ne peut pas être dérivée du tick synthétique 100 ou du test de stockage.

Une adaptation source ultérieure au contrat d'interverrou opérationnel TEAM ajoute une attestation **synthétique** initiale des systèmes au même tick 100 avant les quatre confirmations synthétiques. Aucun motif réel ni contrôle physique n'est lu par ce banc de stockage. Le code historique exécuté est distinct : ne pas assimiler ses anciens résultats à cette révision. Aucun changement de runner, de workflow ou d'armement, aucun essai natif.

La révision suivante adapte également chaque contribution/clôture du banc historique aux signatures avec `tickNatif` explicite (100 synthétique), et renouvelle l'attestation synthétique après le changement de fence de début/reprise. Les anciens résultats native restent attachés à leur source passée ; l'adaptation n'exécute ni n'arme le banc, et n'est pas une preuve de fraîcheur native réelle.

L'attestation synthétique est renouvelée aussi après le dernier vote avant le début/reprise, puisqu'un vote accepté change le fence. Aucun nouveau résultat natif ni armement.
