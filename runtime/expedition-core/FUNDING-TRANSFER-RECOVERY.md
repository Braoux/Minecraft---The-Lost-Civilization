# Reconstruction — classification de reprise d'un transfert (#158)

Modèle pur pour un transfert proposé entre **deux inventaires dédiés distincts**, un slot dans chacun, matériau simple avec état des composants ancré, capacité bornée. Aucun accès aux inventaires, placement, sauvegarde, mutation implicite, confirmation de reçu ou autorisation. L'intention est construite explicitement depuis un registre monde immuable **attendu indépendamment** et une observation physique complète de confiance, avec plan/session/scope/dimension/révision, receipt hypothétique frais, identité des deux conteneurs/slots, noms de ressources, comptes et digest des témoins des autres cellules/slots. La destination/recipient réel et les rôles physiques sont à vérifier par l'hôte. Le modèle dérive un candidat logique et un après hypothétiques, ne l'applique pas.

Le journal/la coordination extérieure devra conserver l'intention et son ancre **avant** une mutation. La comparaison ci-dessous n'infère jamais une cause à partir de comptes seuls ; l'hôte doit attester lecture valide, scope, identité, intégrité des témoins et registre. Une observation manquante n'est pas assimilée à du vide. Un autre ledger même cohérent est un conflit conservateur ; on ne suppose pas des travaux concurrents réconciliés. Même si les états exacts concordent, cela ne prouve pas qu'un joueur donné les a produits.

| Registre observé | État des deux slots / témoins | Classification — jamais d'action automatique |
|---|---|---|
| Base attendue | Avant exact | Avant sans reçu : examiner l'intention, aucun rejeu aveugle |
| Base attendue | Après exact | Après sans reçu : réconciliation nécessaire, ne pas fabriquer le reçu |
| Candidat attendu | Après exact | Concordance de témoins seulement |
| Candidat attendu | Avant exact | Reçu sans concordance physique : quarantaine |
| Base ou candidat | Un seul des deux slots après | Mutation partielle : quarantaine, aucune compensation arbitraire |
| Base ou candidat | Autre état exact | Divergence physique : quarantaine |
| Autre registre | quelconque | Conflit de registre : quarantaine |
| Scope, identité ou témoins différents | quelconque | Conflit scope/témoin, pas de qualification |
| Observation indisponible | quelconque | Inconnu : quarantaine |

Le choix départ/retour est explicitement typé. Un retour exige le témoin d'intention de dépôt original de confiance (à persister et attester indépendamment), le même dépôt logique dans le registre courant, le retournement des **deux slots dédiés exacts** et les composants de l'item identiques au dépôt original. Refuser une substitution de composants ou un changement de conteneur, même quand la destination est vide. Le rôle d'inventaire et le bénéficiaire réel restent à attester par l'hôte ; ce prototype n'autorise pas de remboursement autonome. Les identifiants réutilisés, un matériel/composant incompatible, un stock insuffisant ou une capacité dépassée refusent de construire une nouvelle intention. La classe ne possède ni chemin d'exécution ni commande d'application ; le candidat calculé est une projection comparative.

47 assertions Java hors jeu incluent matrice des états, transfert et retour proposés, conflits de témoin/scope/registre, partialité, absence et borne. Le prochain lot doit **persister l'intention/journal et son ancre indépendante** avant écriture, effectuer une vraie preuve de sauvegarde/réouverture et interruptions dans un monde de test : elle n'est pas déduite de ce tableau. Une transaction disque/inventaire, authenticité/autorité, concurrence et anti-rollback/crash nécessitent des mécanismes supplémentaires; aucun appel client direct et aucune activation joueur.

## Représentation canonique d’une intention (#123)

[Codec d’intention privé V1](FUNDING-TRANSFER-INTENT-CODEC.md), candidat source : l’avant/après physique, le reçu hypothétique, les registres base/candidat et le dépôt d’origine pour un retour sont liés à un encodage borné et à une ancre indépendante. La reconstitution passe seulement par les factories existantes ; une ancienne ancre encore cohérente ne prouve ni fraîcheur ni autorité. Aucune écriture de registre, de stock, d’intention persistée ou de reçu effectuée ; la réservation durable extérieure, le vrai escrow, l’anti-rollback, la persistance et la réconciliation physique demeurent distincts. Aucune intégration à la bibliothèque inactive sélectionnée ni nouvelle qualification. #158 historique conserve strictement son périmètre, #123 reste ouvert.

[Préparation persistante candidate](FUNDING-PREPARED-INTENT-STORE.md) uniquement source, au-dessus du codec et des factories existantes : journal externe de réservation durable indépendante obligatoire, répertoire/lock exacts, création exclusive du fichier d'intention bornée, scellement et double relecture, quarantaine sur incertitude. Inspection sans réparation, transfert, réarmement ni preuve de reçu. Le propriétaire réel et la qualification POSIX/anti-rollback, le vrai état des slots/escrow et l'activation restent HOLD. Aucun nouveau test exécuté.

[Comparateur source de résultat matériel observé](MATERIAL-TRANSPORT-OBSERVATION.md) : périmètre indépendant et non transactionnel, conservation d'un type d'objet exact parmi des slots source/destination/protégés, lectures avant/après et témoin d'opération externe obligatoires. Il ne crée ni intention, reçu, registre de fonds, transfert ou progression, et ne remplace jamais le classificateur de reprise précédent. Une concordance arithmétique seule ne prouve aucune causalité ou authenticité. Aucun usage réel ni qualification.
