# #56 — Cycle propriétaire des intentions et règlements (source interne)

Suite de l'admission de faits historiques #731 V2, qui reste la seule
composition de référence de la lane propriétaire. `CampaignFacts`,
catalogue/codec et `CampaignSnapshotStore` inchangés. Les hôtes natifs
#259/#268 de banc synthétique ne valent pas une autorité de campagne.
Moteur sans nouveau ledger, dispatcher, listener, commande, client,
effet, mutation Minecraft ou activation.

## Contrat et autorité

`CampaignEventIntentOwner` est package privé. Il ne fonctionne qu'avec
la **même instance** de `CampaignFactAdmission` V2, le même store et le
même catalogue (identités d'objet), scope/cat SHA et identité opaque du
monde vivant. Les quatre méthodes compagnon ajoutées à V2 empruntent
sa lane non réentrante et son verrou irréversible d'incertitude; pas de
second registre, compteur, état de progression ni verrou parallèle.
Une construction du compagnon vérifie ce scope sous la même lane.
Une sauvegarde incertaine des faits interdit donc les intentions et
règlements; une sauvegarde incertaine des intentions/règlements interdit
les prochaines admissions de faits. Aucune réinitialisation de ce verrou.

Le host de confiance doit installer deux autorités distinctes et
indépendantes (pas la même instance) : autorité de l'action explicite
et oracle natif de l'effet. Chaque scope est attestation indépendante,
comparée au scope/cat/world attendus. La sélection de confiance doit
être prouvée par le futur raccord natif; des interfaces seules ne
constituent pas une preuve d'authenticité. Toutes les callbacks
scope/current/authorize/observe sont lecture seule, sans mutation ni
réentrance; révocation et changement de monde sérialisés sur la même
lane. Store dédié et UUID de scope unique par lignée de monde, aucun
scope cloné/recyclé. Pas de sécurité contre code tiers hostile dans
le même JVM, ni de transaction durable avec les blocs.

## Cycle borné

1. **Stage explicite** : le seul paramètre est la tentative native
   opaque (identité par référence). L'autorité authentifie l'acteur et
   sa demande et choisit occurrence, event et identifiant de requête
   idempotent interne/stable. Pas d'event, condition, effet ou UUID de
   requête fourni directement par un client ni par un carnet. L'owner
   construit `Requested` depuis ce permis exact, charge et restaure
   le ledger existant, utilise seulement `CampaignFacts.request`, puis
   revalide deux liaisons et autorisation avant un CAS append-only.
   Pas d'initialisation implicite; le `load` existant peut créer le
   verrou auxiliaire stable et doit être préprovisionné si exigence zéro
   écriture FS sur refus. Pas de retry ni de proposition sur éligibilité
   seule. Un stage durable retourne seulement STAGED_PENDING, **jamais
   permission, jeton de dispatch, effet appliqué ou crédit de scénario**.
   Le rejeu exact retrouve le statut antérieur dans le ledger (pending,
   effet réglé, absence d'effet réglée); conflit de clé refusé par noyau.
2. **Reconciliation explicite** : le host propriétaire peut examiner
   le snapshot existant avec le noyau (interne, aucune condition/clé
   exposée au client), puis demander le rapprochement d'une requête
   durable. L'autorité choisit son identifiant à partir d'une nouvelle
   tentative native opaque; aucun reroutage automatique à l'effet.
   L'owner retrouve dans le ledger la requête exacte, son état antérieur
   et la proposition pending exacte de `CampaignFacts.pending()`.
   Si déjà réglée : statut REPLAY du passé, pas de nouveau témoin,
   nouvelle progression ou nouvelle preuve de durabilité; pas d'oracle
   appelé et pas de CAS. Pour un pending, l'oracle indépendamment lit
   l'effet exact, rattache lecture au scope, autorisation et proposition
   réelle. L'absence d'effet exige preuve positive **d'aucun effet ni
   débit**; exception, timeout, résultat inaccessible ou inconnu
   ne valent pas absence. UNKNOWN reste pending sans écriture.
3. **Règlement** : uniquement lecture de la nouvelle enum oracle
   VERIFIED_EFFECT ou VERIFIED_NO_EFFECT_AND_NO_DEBIT (preuve réelle
   des deux), avec identifiant natif stable, exact et non nul.
   Aucun ancien oracle simplement étiqueté VERIFIED_NO_EFFECT n'est
   admis implicitement; le propriétaire traduit explicitement la
   nouvelle enum vers VERIFIED_EFFECT ou VERIFIED_NO_EFFECT du noyau
   par switch exhaustif, sans valeur par défaut (UNKNOWN reste pending),
   revalidation de l'autorité et du scope. `CampaignFacts.settle`
   vérifie la proposition, preuve unique et réserve d'entrée; seul
   le noyau peut ajouter les faits d'effet. CAS à digest exact préalable,
   relecture prévue par le store avant statut VERIFIED_*. Le no-effect
   laisse éventuellement une nouvelle tentative explicite avec
   nouvelle clé selon le noyau, jamais auto-retry ou réarmement.

Toute sauvegarde de fait, intention ou règlement entrée dans un état ambigu (IOException,
RuntimeException, LinkageError, relecture incohérente, ou erreur fatale
se propageant avant résultat connu) bloque la lane commune en
`finally` des deux adaptateurs; pas de catch fatal. Seuls Conflict
explicite (absence de commit) ou relecture exacte d'un commit connu
désactivent la garde de sauvegarde en cours; le verrou irréversible
n'est jamais réinitialisé. CAS Conflict explicite n'est pas UNCERTAIN. Reçu interne
éphémère de la seule entrée tentée + digest précédent, exclusivement
pour rapprochement indépendant du même store; pas d'écriture de
recovery. Toute future demande refuse avant callbacks/load/save;
nouvelle instance seulement après rapprochement indépendant, jamais
sur simple REPLAY. Aucun log; représentations textuelles des records
expurgées, seul statut générique Decision visible dans son toString,
sans révéler fact, event, effect, UUID, digest, monde ou preuve.

## Intégration encore nécessaire

Vraie autorité native/authentifiée, registre auteur approuvé indépendant,
oracle et identité stable du résultat, liaison propriétaire/mondiale
unique et sérialisation des callbacks à construire et qualifier.
Le host doit dissocier l'I/O de la boucle jeu sans violer la lane.
Pas de permission d'effectuer un effet, même en présence d'un
PENDING durable. Aucun test, store exécuté, serveur ou résultat de
qualification; compilation Java minimale uniquement.
