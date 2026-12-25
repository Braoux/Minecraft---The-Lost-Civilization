# #56 — rapprochement statique d'un bordereau de remise (candidat source)

Le [contrat propriétaire de publication](narrative-publication.md) demande une identité d'artefact, un inventaire et une audience/destination revus indépendamment. Le compilateur/compositeur d'auteur sait fabriquer ses propres octets dans une cible privée; le vérificateur de lots antérieurs #386 dépend d'un plan et d'un monde arrêté. Aucun des deux ne constitue le rapprochement générique d'une archive **déjà existante** avec un bordereau de remise exact.

`tools/verify-publication-handoff.py` est une première vérification **strictement non autorisante**, hors jeu. Elle ne fabrique pas le bordereau, ne décide pas ce qui est un spoiler, ne sélectionne aucun destinataire, ne transmet aucun fichier et ne touche aucun monde/stockage. Ne jamais donner au vérificateur une archive qu'il n'a pas le droit de lire, ni lui demander de découvrir des fichiers. Le propriétaire désigne un seul artefact autorisé, déjà isolé en staging local POSIX propriétaire et garde ce périmètre exclusif pendant la lecture. Le bordereau est transmis sur stdin, ses octets exacts et le SHA-256 attendu proviennent d'une revue indépendante; l'audience et l'empreinte du reçu de destination sont également fournies séparément depuis cette preuve extérieure.

## Contrat V1 fermé

Le JSON privé, UTF-8 strict, est un objet sans clé inconnue, doublon ou valeur flottante non finie, maximum 128 Kio :

| Champ | Valeur |
| --- | --- |
| `schema` | entier 1 |
| `kind` | `stored-zip-leaf-v1` |
| `audience` | un de `public-synthetic`, `client-common`, `server-controlled`, `author-private`; égalité stricte à l'attente indépendante |
| `destination_receipt_sha256` | SHA-256 lowercase exact du reçu privé de destination **déjà** revu; égalité stricte à l'attente indépendante |
| `artifact_path` | chemin absolu POSIX ASCII canonique exact du seul fichier ZIP que le propriétaire permet de lire; doit correspondre à l'argument explicite |
| `artifact_size` / `artifact_sha256` | taille entière (22 octets à 8 Mio) et empreinte SHA-256 exacte de **l'archive entière** |
| `members` | liste non vide, maximum 128, triée par chemin, objets exacts `path size sha256`; taille 0–2 Mio par membre, total borné, aucune clé supplémentaire |

Les noms de membres sont des chemins relatifs ASCII bornés (racines/alias, traversal, noms périphériques Windows, doublons, variantes de casse y compris préfixes, fichier/ancêtre et répertoires refusés). Les seules extensions de feuilles admises sont `.json`, `.mcmeta`, `.nbt`, `.txt`, `.md`. Aucun JAR, .mrpack, ZIP imbriqué, archive compressée de sauvegarde, executable, metadata ZIP ou dossier de monde n'est un périmètre V1. La vérification refuse les signatures ZIP explicites trouvées dans les feuilles. Cela **ne prouve pas** l'absence de contenu encodé ou d'une archive cachée dans une feuille : le contenu sémantique, NBT comprimé et données éventuellement synchronisées doivent être examinés indépendamment. Le ZIP historique d'un client contenant un .mrpack et les archives de monde/alpha restent hors périmètre; ne pas les transformer ou les « nettoyer » pour forcer un succès. Le compositeur d'auteur produit déjà des ZIP STORED de ces types de feuilles, mais leur acceptation technique future ne signifie jamais leur autorisation de remise.

Le contrôle s'arrête avant lecture si le reçu/arguments divergent. Les composants de chemin sensibles courants (monde, datapacks, playerdata, etc.) et certaines racines système sont explicitement refusés, sans inventaire ni tentative de déterminer un monde par exploration du disque. Cette exclusion n'établit pas à elle seule qu'un chemin autorisé est extérieur à tout monde possible; le staging distinct doit être garanti indépendamment par le propriétaire. Parcours des parents par descripteurs de répertoires sans suivi de lien, parent immédiat propriétaire et privé, fichier pré-vérifié régulier propriétaire, non partagé par lien physique, mode privé, ouverture lecture seule sans suivi et non-bloquante, identité/taille/métadonnées stables avant/après et révalidation de la chaîne. Aucun inventaire de répertoire, recherche de fichier, extraction, ouverture d'autre artefact, décompression de contenu imbriqué ou écriture. L'exclusion par le propriétaire est indispensable : ce mécanisme ne protège pas contre un adversaire de même UID, un montage hostile, une substitution coordonnée des preuves ou une remise ultérieure d'un autre fichier. Une lecture OS peut mettre à jour l'atime; aucune donnée n'est écrite par l'outil.

L'enveloppe ZIP32 est reconnue dans un sous-ensemble volontairement strict : STORED uniquement, EOCD à la fin sans commentaire ni archive multi-disque/Zip64, annuaire central exact, pas d'extra/commentaire de membre, ni chiffrement, ni data-descriptor, ni type spécial/symlink. Les en-têtes locaux/centraux, noms, flags, méthode, CRC, tailles et offsets concordent. Les enregistrements locaux sont strictement contigus de l'octet zéro jusqu'à l'annuaire central; aucun préfixe, trou, recouvrement, membre caché dans une région supplémentaire ou suffixe admis. Le fichier entier est épinglé, puis chaque feuille est comparée par taille/CRC/ SHA-256 à l'inventaire exact; aucun module, contenu, code, texte ou document n'est interprété.

## Utilisation future, uniquement sur le poste propriétaire prévu

```sh
python3 -B tools/verify-publication-handoff.py \
  --receipt-sha256 <empreinte-bordereau-exact-revu> \
  --audience <audience-attendue-independamment> \
  --destination-receipt-sha256 <empreinte-recu-destination-revu> \
  --artifact <chemin-absolu-artefact-local-exact> < bordereau-prive.json
```

Les valeurs restent dans le périmètre propriétaire; ne pas saisir cette commande dans une CI publique, un log partagé ou une trace contenant les arguments privés. Aucun identifiant, chemin, nom de membre, empreinte, destination ou exception brute n'est affiché par le programme, qu'il accepte ou refuse. Le résultat fixe positif signifie uniquement `archive_matches=true`. `publication_authorized=false`, `content_reviewed=false` et `installed=false` restent toujours faux. Refus fixe sans détail, code 2; concordance technique code 0. Un résultat n'est pas réutilisable pour une autre version, un autre artefact ou un autre destinataire. Une comparaison de digest de destination confirme seulement le reçu attendu, pas l'identité réelle, l'accès effectif ni la sécurité du canal.

L'autorité de remise appartient toujours au responsable de publication, avec revue réelle du contenu et de sa pleine portée client, contrôle du destinataire, protection des sauvegardes, règles de version et décision séparée. Ne jamais prendre une archive serveur pour une preuve de secret ni convertir cette vérification en permission ou déblocage de progression. Un inspecteur indépendant doit qualifier les cas négatifs du format (dont doublons/alias, en-têtes divergents, trous, suffixes, liens, archive spéciale, taille/hash, contexte/destination erronés) avant usage opérationnel. La pause des essais s'applique.

## Provenance et preuve limitée

Approches reprises en conception des compilers privés `compose-author-material-pack.py`, `build-expedition-notebook-pack.py` (ZIP STORED, pins, refus silencieux) et de `server/validate_prior_packs.py` (inventaire exact, séparation du contrôle et d'une autorisation); aucun de ces fichiers ni leur pin historique n'a changé, aucun code n'est chargé depuis l'archive. Revue statique du code nouveau et compilation **syntaxique Python** via `compile` sur ses octets, sans importer/exécuter le module. Zéro invocation du vérificateur, aucun ZIP/artefact fourni ou lu par lui, aucun test, store, lancement, distribution, activation, monde ou changement d'alpha. Le critère #56 réel reste ouvert.
