# Candidat de journal natif commun (source hors jeu)

Le laboratoire unifié conserve son plan de 19 stations et son agrégateur JSON.
Le candidat Java `native/SessionJournal.java` est une bibliothèque sans accès
au monde, sans point d'entrée NeoForge et sans autorisation de gameplay. Elle
n'est pas incluse dans l'ancien hôte fermé. Le rapport manuel par scoreboard
du chemin de préqualification #589 reste une voie distincte; ses visites,
déclarations et compteurs ne deviennent pas des mesures natives.

## Contrat d'intégration futur

- Le lanceur contrôlé doit établir une racine canonique privée existante
  (Linux/POSIX 0700, propriétaire du processus, génération possédée et
  exclusive), deux UUIDv4 synthétiques distincts (session, lignée laboratoire)
  et le SHA-256 du profil commun exact. Ne jamais utiliser un UUID de joueur
  ou une clé du monde de jeu. Aucun argument issu du chat.
- Après armement et vérification de l'authentification, des limites réseau et
  des invariants du monde, le futur hôte appelle
  `SessionJournal.open(root, session, world, profileSha256)` sur le thread
  serveur. Le journal est créé exclusivement dans
  `session-<session>/events.ndjson`. Aucune réouverture, écriture concurrente,
  reprise du même fichier, suppression de l'ancien rapport ou identité
  personnelle. Les vérifications locales de fichier ne sont pas un substitut à
  l'isolation du propriétaire et à l'absence d'autre processus écrivain.
- La méthode `record(Event, Outcome)` accepte uniquement les actions
  d'entrée, retour et remise à zéro dans les stations Create et rail, ainsi
  que **l'entrée/retour uniquement** pour les neuf stations de stock
  `ground`, `train`, `crew120`, `naval`, `sub415`, `civilair`, `space`,
  `discovery` et `camp`. Pour `space`, il s'agit strictement de la station
  de **surface**, jamais d'un décollage ou d'un vol spatial. Les enums
  Java sont les noms de station en majuscules suivis de `_ENTER` ou
  `_RETURN`; aucun reset, pilotage, assemblage, conduite, propulsion,
  plongée, vol, transport de passagers ou progression n'est ajouté pour
  ces neuf stations. Les autres stations du plan demeurent hors
  vocabulaire natif. Aucune activation des routes par cette bibliothèque.
  L'issue bornée reste `PASS`, `FAIL`, `BLOCKED`. Le serveur doit émettre
  après une tentative réelle authentifiée et son contrôle natif (pas à
  la réception de commande, au déploiement d'une station ou par
  auto-évaluation du joueur). Les actions ratées et refusées sont
  conservées. Les déclarations de joueur restent séparées.
- Le serveur doit appeler `finish(SERVER_STOP)` au véritable callback de
  fermeture, ou `finish(ERROR)` sur un arrêt fautif connu. Une fin dans le
  journal n'établit ni sauvegarde propre ni sortie Java réussie. En cas de cap
  (4096 événements dont en-tête et fin) l'écrivain réserve sa dernière ligne
  pour `ERROR` puis refuse toute nouvelle observation. En cas de défaut de
  fichier, d'horloge, d'écriture ou de mauvais thread, il ne crée pas de
  faux résultat. L'intégrateur doit traiter la valeur booléenne et
  `isClosed()`, ne pas continuer à déclarer des tests mesurés après défaut.
- Le lanceur doit vérifier fin réelle du processus, sauvegarde attendue,
  identité de la génération et du journal, puis utiliser l'agrégateur dans
  une racine de publication possédée (une sortie exclusive par session) :
  `python3 -B lab/playable/unified/session_report.py --journal <journal> --out <session-report.json>`.
  Le finaliseur `native/player/finalize_session.py` (#604) conserve son
  même appel, ses contrôles de lignée/session/profil et sa publication
  exclusive, en partageant le vocabulaire compilé de l'agrégateur.
  Après arrêt anormal il peut analyser un préfixe valide sans le qualifier
  de complet. Ne transmettre que le JSON, jamais stdout, NDJSON brut,
  pseudo, coordonnées, IP, chat, logs ou secret.
- Le champ `journal_kind=unified_native_player_host` est une étiquette de
  source déclarée accompagnant un vocabulaire fermé, **pas** une attestation
  cryptographique. Le schéma reste 1, même kind, mêmes champs, même
  plan 19 lignes. L'extension est additive pour les journaux antérieurs,
  sans promotion implicite. Les rapports restent des observations fournies
  (`scope=supplied_session_observations_not_release_qualification`,
  `release_ready=false`). `complete` signifie présence du dernier marqueur,
  `observed_pass` une ou plusieurs vérifications observées, non l'intégralité
  d'une station. Un joueur ou programme pouvant modifier le fichier ne doit
  jamais être considéré comme un validateur indépendant.

## Test hors jeu

`python3 -B lab/playable/unified/test_session_report.py` conserve le contrat
historique de rapport. Avec Java 21 et le module jdk.compiler,
`python3 -B lab/playable/unified/test_session_report_native.py` compile et
exécute les tests de l'écrivain sur système de fichiers Linux, agrège ses
fichiers avec le vrai CLI, vérifie les limites, la fermeture, les liens de
fichier, le refus des données arbitraires et les 19 lignes du plan.
Les neuf nouvelles paires sont écrites sur fichiers réels et agrégées;
les deux empreintes canoniques des reçus historiques fixtures sont
comparées à celles du parent 8cb0d1c. Le finaliseur vérifie la même portée
avec sorties valides, interrompues, invalides et exclusives. Ce sont
des fixtures de format, pas des essais de route ou de joueur.

Aucun modèle Minecraft, serveur moddé, client Prism, acteur authentifié,
pilotage, remise à zéro native, sauvegarde ni remise du rapport Windows
n'est exécuté par ces tests. L'intégration et la qualification réelles
demeurent des étapes distinctes.
