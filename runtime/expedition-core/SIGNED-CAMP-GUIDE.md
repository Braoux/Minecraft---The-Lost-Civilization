# Campement — saisie volontaire signée (#519), candidat source

Le guide de campement existant sait préparer une sortie mais ses littéraux ne vérifient pas de message signé. `SignedCampGuide` fournit un point d'entrée natif optionnel et refermable **sur le même littéral** `tlc-camp`: une alternative et non un deuxième guide actif. Pour les trois actions historiques de préparation, il réutilise sans modification `CampPreparationGuide.readOwn`, ses catégories `Kit`, son instantané `Snapshot` et ses types `Plan`, sans nouvelle classification. Les deux actions de repère lisent exclusivement les types exacts selon le contrat dédié ; les deux actions d'outil lisent uniquement l'objet tenu dans la main choisie, selon leur contrat distinct.

Entrées exactes (à saisir volontairement, sans clic automatique) :
- `/tlc-camp aide`
- `/tlc-camp preparer court`
- `/tlc-camp preparer bivouac`
- `/tlc-camp preparer expose`
- `/tlc-camp halte`, `repartir`, `foyer`
- `/tlc-camp repere a`, `/tlc-camp repere b` (préparation matérielle de références contemporaines uniquement)
- `/tlc-camp outil main`, `/tlc-camp outil secondaire` (lecture brute de l'outil tenu dans la seule main choisie)

Le niveau, le serveur, le dispatcher, le joueur et sa connexion vivante doivent être les objets natifs exacts. Un `MessageArgument` doit avoir une signature de l'acteur, et son contenu signé doit correspondre exactement à l'une des onze actions. Les commandes sans signature, les chaînes libres, cibles externes, profils non sécurisés et joueurs factices sont refusés avant toute lecture. Une demande par acteur et par tick du niveau ; cap 256 ; retour au joueur seulement, après nouvelle vérification de la liaison. L'expiration de cette demande n'est pas persistée.

Dans la version historique, aucun nouvel accès à l'inventaire dans cet adaptateur : la préparation seule appelait le service existant, qui lit les objets directement portés (inventaire principal et main secondaire), ni coffre ni contenu imbriqué. Les actions aide, halte, repartir et foyer ne lisent aucun stock. Les résultats restent indicatifs et ne représentent ni disponibilité du groupe, ni chaleur, ni abri, ni durée de protection. Aucun objet, état, potion, compagnon ou bloc n'est modifié. Aucun message collectif, sauvegarde, déclencheur, progression ou récompense.

## Intégration future

Un hôte de confiance peut créer `new SignedCampGuide(level)`, puis explicitement appeler `register(dispatcher)`, sur le thread du serveur dédié authentifié à profil sécurisé. Retenir la poignée et appeler `close()` avant tout rechargement, remplacement du niveau/dispatcher, changement de portée ou arrêt. Ne jamais réutiliser un dispatcher retiré. Toute collision, y compris avec l'ancien `CampPreparationGuide.register`, refuse l'enregistrement. Si celui-ci échoue partiellement, le guide est fermé définitivement; les nœuds éventuellement conservés par Brigadier restent inertes jusqu'au remplacement du dispatcher.

Aucun appelant ni profil n'est modifié dans ce candidat. Le propriétaire [ExpeditionGuideOwner](EXPEDITION-GUIDE-OWNER.md) expose maintenant un choix explicite `CAMP`, avec prévol de toutes les racines demandées et fermeture du groupe en cas d'échec. Les choix `SAFETY` et `HELD_MAPS` gardent leur comportement et n'activent pas automatiquement le campement. Aucun listener ni activation automatique. L'authentification de l'argument signé est une propriété du code, pas une preuve native de geste direct, de réception réelle ou de comportements avec commandes imbriquées; elle devra être qualifiée avant activation. La pause des tests est respectée.

## Provenance et preuve limitée

`CampPreparationGuide.java` relu au commit `d4412cfeb380a4f1718c758cb4c3162259756e4c`: SHA-256 `4787d809a7ad7d0eb4c4fb51667671be4c1440edb95133ee559521dc14d60`, inchangé.

Compilation minimale Java 21 des deux sources sur les JAR locaux exacts Minecraft 1.21.1 (SRG) et NeoForge 21.1.268 (serveur patché en tête du classpath), via le module `jdk.compiler`: exit 0, huit classes produites. Aucun test, lancement de serveur ou de jeu, modification de sauvegarde ou déploiement.

**Actualisation du candidat :** [préparation des références contemporaines A/B](CAMP-WAYMARK-MATERIAL-PREPARATION.md), lecture directe des seuls types d’objets propres à l’acteur, deux observations concordantes, même commande/portée/owner. Ne pas traiter les unités comme coût définitif, autorité de poser, direction ou sécurité. Le pin et compile historique ci-dessus restent à leur ancienne révision, nouvelle compile ciblée documentée séparément. Aucun jeu ou transfert.

**Actualisation — consultation volontaire de l’outil tenu :** [préparation personnelle par composants bruts](CAMP-HELD-TOOL-PREPARATION.md), deux actions signées exactes sans scan de l'autre main ou inventaire, même tick de demande jusqu'à l'envoi privé, aucun nouveau modèle de durabilité, pas d'inférence de propriété, de durée d'usage, de prêt, ni de mutation. Sur ce candidat, le guide ferme son scope irréversiblement sur invalidation globale observée ou erreur native sur sa lane propriétaire ; le propriétaire doit toujours le fermer explicitement avant reload. Les anciennes preuves/pins de compilation restent historiques, compile ciblée nouvelle décrite séparément. Aucun jeu ou transfert.
