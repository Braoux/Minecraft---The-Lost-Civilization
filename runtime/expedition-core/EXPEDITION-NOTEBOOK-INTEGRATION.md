# #521 — raccord de commandes durable, overlay inactif

Le host optionnel AuthoredTrialConsentCommands accepte maintenant un
PersonalNotebookOwner explicitement injecté par le serveur propriétaire.
Le scope doit correspondre au niveau et à l'identifiant d'essai exacts.
Les deux constructeurs historiques restent compatibles : sans carnet
par défaut, ou journal éphémère avec boolean true. L'overlay n'active
aucun constructeur durable et aucun nouveau listener, mod, chemin,
stockage ou monde. Le témoin historique src/minecraft (fdad0da4…)
n'est pas modifié ; le build futur sélectionne l'overlay à sa place.

La commande signée, le quota, l'attachment exact, les défis, l'audience
et l'aperçu natif sont conservés. Le propriétaire vérifie encore le
scope, identité et signature. Le raccord de garder réévalue le défi,
la présence, le délai et l'audience auprès du host avant CAS et avant
l'accusé; seule la lecture observée côté serveur lui est transmise.
Les données confidentielles restent une réponse système individuelle
après une lecture confirmée ; pas d'affichage automatique, partage ou
publication de l'historique.

Le mode durable ne consulte jamais le carnet éphémère, même sur refus
ou incertitude : ni affichage vide implicite ni fausse confirmation.
Les réponses ne sont délivrées qu'à l'attachment encore exact.
Un oubli retire d'abord les partages propres via le host existant puis
les notes privées durables. Si le retrait des partages est refusé, la
suppression privée n'est pas tentée. Si seule la première partie est
confirmée, la réponse annonce cette partie et précise que la seconde
n'est pas confirmée; aucun oubli complet annoncé. Le partage d'audience
reste volontaire, distinct et non persistant.

Le store propriétaire concret POSIX reste séparé (#721). Ce lot ne
provisionne rien, n'ouvre aucune racine et n'effectue aucune écriture.
Une qualification séparée du déploiement, des sauvegardes/restaurations,
de la rétention, des performances et des interactions authentifiées est
requise avant activation. Aucune modification du monde alpha ni des pins
des preuves historiques, aucun test de jeu.

Après chaque appel de l'autorité qui pourrait invalider une offre, la
garde de garde privée revérifie également la vraie clé native via
`host.presentOwn`, même lecture déjà réellement présentée au même
joueur, même audience, puis contrôle de nouveau le scope et le tick.
Ce n'est pas une nouvelle observation, publication ou message. Un
retrait natif peut invalider la clé même si le prompt de l'interface
existe toujours. Le nouveau chemin Owner exige cette garde ; aucune
variante de garde privée sans fence n'est conservée.

## Rapprochement volontaire d’une phase partagée (#521)

[Incrément source optionnel](NOTEBOOK-SELECTED-PHASE-COMPARISON.md) dans l’overlay carnet uniquement : l’acteur choisit explicitement une phase dans la projection actuelle, et le propriétaire privé confirme ses catégories retenues sous la même signature et une revalidation de la ligne exacte avant/après lecture. Aucun affichage de valeur, mais des déductions possibles sont annoncées ; aucun partage automatique, donnée de tiers, effet ou chronologie. Révocation/refus est distinct de carnet vide. Raccord réel, stockage et expérience joueur non qualifiés ; aucun nouvel essai.

## Retrait personnel avec annulation temporaire explicite (#521)

**Candidat source de vraie modification du carnet durable, non activé.** Lorsqu'un joueur veut faire du tri dans ses lectures retenues, il peut maintenant choisir une opération réversible au lieu de supprimer définitivement une note. Le carnet reste un ensemble de catégories personnelles non datées, sans verdict ni phase reconstituée.

- `/tlc-notes carnet retirer 1 a` (ou `1 b`, `2 a`, `2 b`) retire réellement cette catégorie de lecture personnelle **si elle est présente et que la modification durable est confirmée**, et peut donner au même acteur un jeton temporaire pour annuler ce seul retrait. Le retrait n'est pas une simple mise en attente ou un masquage : la nouvelle révision du carnet ne contient plus le bit retiré. Aucun jeton en cas de note déjà absente, refus, non-modification, échec, incertitude ou portée d'affichage perdue.
- `/tlc-notes carnet annuler <jeton>` demande explicitement la restitution de **cette seule note précédemment retenue puis retirée**, dans le même carnet, uniquement si la suite des modifications et la même session restent confirmées. Un jeton accepté ne peut servir qu'une fois, expire au plus après 600 ticks natifs depuis le retrait et jamais de durée réelle garantie ; une demande rejetée avant identification/quotas n'est pas une restitution. Aucun retour automatique, ni nouvelle mesure, lecture de poste, résultat, preuve de présence, partage, crédit ou effet de scénario.
- `/tlc-notes carnet effacer 1 a` (ou les autres catégories) **reste la suppression définitive**, sans création d'un jeton. L'oubli global `forget` conserve exactement son contrat séparant le retrait des partages et les notes privées. Ces commandes révoquent immédiatement le jeton personnel existant dès leur demande signée authentifiée, même si ensuite l'attachement, le quota, l'éligibilité ou le stockage refuse ; le joueur n'a pas à valider une autre étape pour cette révocation. On ne transforme pas silencieusement une suppression définitive en rétention récupérable. Une nouvelle édition propre demandée (`garder`, `retirer`) termine également le précédent choix d'annulation. Le mode éphémère historique, sans témoin de révision durable, ne propose pas de retrait annulable et ne l'applique pas en repli ; son effacement historique reste disponible.

### Contrat de réversibilité, sans deuxième stockage

`PersonalNotebookOwner` possède un seul ticket transitoire au maximum pour **le dernier retrait confirmé de cet owner**. Il n'y a pas de map supplémentaire, fichier, écriture de journal d'annulation, migration ou modèle de notes. Le ticket contient uniquement les références exactes de l'acteur/listener/session du host, un nonce aléatoire, la catégorie retirée, le masque privé immédiatement après le retrait (4 bits), l'`Expected` indépendant exact après ce retrait (scope, révision, digest), le tick d'émission. Ni copie d'ancien carnet/état, texte, nom, position, phase, audience, timestamp de lecture, ni nouvelle observation. La catégorie doit être effectivement présente dans l'ancien instantané relu, et le masque du candidat doit être exactement cet ancien masque moins ce bit. La confirmation d'une mutation exige le même CAS propriétaire, le témoin indépendant réglé et la réouverture exacte des octets durables déjà requis par toutes les modifications. Le ticket n'est construit qu'après confirmation et réouverture de la mutation, et revalidé avant la présentation individuelle. La suppression reste effectrice si elle a été confirmée mais si le ticket ne peut être émis/présenté.

Lors de l'annulation, le host ne transmet pas une catégorie de lecture depuis le client : l'intention signée est uniquement le nonce exact. Le propriétaire vérifie le vrai acteur et listener, l'entité exacte du `CommandSourceStack`, la signature, la session de host retenue, l'éligibilité locale et le scope exact ; tick borné et même attachement/tick jusqu'à la présentation. Avant de consommer le jeton, le propriétaire revérifie l’identité exacte du ticket et la même époque transitoire après les getters de source/signature ; une révocation observée pendant leur contrôle ne permet pas de reprendre une copie locale du ticket sous une époque nouvelle. Le jeton exact est consommé **avant toute relecture d'autorité / éligibilité et avant le CAS** de restitution, et ne peut pas être réutilisé après un refus, même si le carnet revient à l'ancienne valeur. Sur l'instantané courant rouvert, l'`Expected` doit correspondre intégralement à celui émis après retrait et le masque privé doit être exactement le masque post-retrait retenu, bit retiré absent. La seule mutation réversible est `old.keep` de cette catégorie précédemment retenue, avec le résultat attendu exactement `masque courant | bit retiré`. C'est une restitution d'une entrée privée auparavant confirmée, jamais un nouvel oracle d'observation, aucun autre acteur, bit ou phase concerné. Le stockage, format version 1, `ObservationJournalState`, historique et contrat d'autorité restent inchangés. Le CAS produit une **nouvelle révision** de carnet, pas une restauration d'une ancienne sauvegarde ou un rewind de révision. La logique commune de CAS/réconciliation existante est réutilisée par retrait/annulation et les éditions historiques, pas de pipeline concurrent ou nouveau journal.

La moindre autre mutation privée autorisée par le même owner invalide le ticket courant, même si elle est sans effet : le témoin complet ne permet pas de restaurer un ancien état en traversant une modification d'un autre acteur. Une modification externe révèle un `Expected` différent lors de la relecture et ne peut pas être annulée par ce ticket. La révocation immédiate d'un jeton propre avant `effacer`/`forget` ne dépend pas de réussite de la suppression ni de nouvelle ouverture du carnet ; un acteur étranger non éligible ne révoque pas ainsi le jeton d'une autre personne. Une petite époque transitoire monotone interdit aussi de créer/restaurer un jeton en construction après observation d'une nouvelle séquence d'édition/départ au cours d'un callback synchrone. Le `busy` propriétaire refuse toute nouvelle mutation/réentrée, les retraits de ticket restent possibles. L'attachement exact de l'overlay est réexaminé lors du remplacement et du départ du joueur/listener, avant l'effacement des attachments à la fermeture ; l'expiration est examinée sur le cycle déjà existant, sans nouveau listener ni restauration programmée. Une invalidation globale observée sur la lane propriétaire capture une fermeture fail-closed et retire le ticket ; hors lane Java, refus sans nettoyage. Le propriétaire doit toujours fermer avant tout reload/remplacement non observé. Un redémarrage, une restauration, un départ, un listener ou session de remplacement, une nouvelle instance, une révision différente ou un jeton expiré ne peuvent redonner le droit d'annuler. Aucune persistance du nonce, aucun rapport, log, message de groupe ou transmission hors réponse système à l'acteur exact.

**Limite de transaction et d'autorité :** le carnet et la lignée durable exigent encore la vraie autorité indépendante du store propriétaire, la réconciliation exclusive et la preuve anti-restauration déjà prévues ; une simple lecture de SavedData ou un digest dans le même fichier n'est pas un témoin. Aucune preuve d'autorité continue entre deux checkpoints, ni transaction atomique nouvelle entre l'attachement et le store externe. Le fence exact est exigé avant de lancer un CAS et pour sa confirmation. Un départ/révocation survenu *pendant un CAS déjà lancé* ne peut pas annuler rétroactivement une écriture potentiellement engagée ; la réconciliation existante s'exécute, aucune confirmation n'est envoyée à une attache invalidée, aucun ticket n'est réémis ou rejoué. Une incertitude bloque le propriétaire et efface le ticket. Un ancien mode éphémère ou une erreur du mode durable ne permettent jamais un rétablissement en repli. Aucun effet de partage, observation native, présence à bord, résolution, état de mission ou progression n'est conféré. Le vrai host, ses callbacks, le store et les commandes signées doivent encore être qualifiés avant activation.

### Provenance et preuve limitée

Base main `540d4be`, `AuthoredTrialConsentCommands.java` overlay notebook exact SHA-256 `2a87d221f2cc0f8c0f2ad5bc9dddd4d4d67d3c63d314b08cc282423b9e67ad67`, `PersonalNotebookOwner.java` `13cd2fe8d9637fa5e8ff1f280c57c5de8ccef476e83151e862280543e1023c3a`, `PersonalNotebookSavedData.java` `270b0510c6cd0685a6da1efbb1abda9a4d628965de6e1187554086b40a1ab9d2` et `ObservationJournalState.java` `ce79bd13b6064be6c5e747437d83c4d04f80186cf3a37af02421d042957297e7` non modifiés. Seules les deux unités existantes de l'overlay changent, manifestes de sources et groupe fermé inchangés, ni autre `AuthoredTrialConsentCommands` historique compilé avec l'overlay, ni nouveau callback ou mod. La compilation minimale de la même clôture notebook 13 sources (11 dépendances historiques exactes + ces 2 versions), Java 21 sur ABI locale Minecraft 1.21.1 SRG/NeoForge 21.1.268 patchée : exit 0, 66 classes. Les anciens pins/classe rosters de preuve restent historiques ; futur roster exact/qualification réelle nécessaires avant sélection ou fabrication d'un autre artefact. Aucun appel de stockage, lecture réelle de carnet, mutation réelle, test, serveur, client, Gradle, installation, world/alpha ou donnée d'auteur. #521 reste ouvert ; les critères de restitution et de refus n'ont pas été exécutés en jeu.
