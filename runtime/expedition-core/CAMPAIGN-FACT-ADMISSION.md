# #56 — raccord propriétaire des faits historiques (source interne)

Incrément sur main `505ca42`. Le modèle #251 et le codec/dépôt CAS #256
existent, le catalogue #262 est chargé en lecture avec pin indépendant.
#259 et #268 sont des hôtes **synthétiques** qui appellent directement
`CampaignFacts.admitPositive` sous garde de leur banc. Aucun hôte de
campagne n'est actuellement relié à une vraie autorité d'observation.
Le carnet, ses offres et le partage de notes ne valent jamais preuve
de progression.

`CampaignFactAdmission` est une composition serveur interne (package
privé), sans listener, registre supplémentaire, endpoint, effet ou
dispatch. Le host de confiance doit installer deux autorités distinctes :
(1) l'autorisation indépendante qui authentifie et valide une tentative
native opaque, en choisissant le fait autorisé; (2) l'oracle natif en
lecture seule qui constate effectivement le fait, indépendant de
l'autorisation. Le host fournit séparément le catalogue d'auteur exact,
le scope UUID et l'identité opaque du monde vivant. Chaque autorité
atteste sa propre liaison; la comparaison inclut identité du monde par
référence, scope et digest complet du catalogue. Autorité et oracle ne
peuvent pas être la même instance. Cela ne remplace **pas** la sélection
de deux composants de confiance, ni une sandbox entre codes JVM : le
futur raccord natif doit prouver leur provenance et leurs vérifications.

Une seule méthode `admit(tentativeNative)` : pas de paramètre client de
fait, UUID de preuve, résultat, catalogue ou effet. La tentative est
opaque; seule l'autorité décide si elle est réellement admise et fournit
le permis exact. L'oracle reçoit ce permis comme sélection, jamais comme
preuve. Sa lecture doit être liée au même autorisation/fait/scope/monde
et être positivement observée, avec identifiant natif stable de preuve.
Inconnu, contradiction, indisponibilité, scope étranger, autorisation
révoquée ou lecture rejetée ne produisent aucune écriture de progression. Un fait
historique n'est pas un état volatile présent. Le futur host doit
réconcilier la preuve native indépendamment de toute note.

Après lecture positive : charger l'existant, restaurer le noyau avec
le catalogue/scope attendus, appliquer seulement son `admitPositive`.
Absence du dépôt initialisé n'autorise pas une initialisation implicite.
Le `load` existant peut créer le fichier auxiliaire de verrou stable
(le noyau de progression reste inchangé); préprovisionner ce verrou
par le propriétaire si le refus doit n'occasionner aucune écriture FS.
Doublon identique rejoué sans write, preuve réutilisée/refus/capacité
selon le noyau. Revérification des deux liaisons, de l'autorisation,
puis de nouveau des liaisons après ce dernier callback, avant publication. Un seul CAS append-only contre digest exact chargé;
pas de retry, de réparation, de purge ni de journal parallèle. Conflit
et indisponibilité sont distincts. Exception ambiguë de sauvegarde
(y compris LinkageError) ou relecture incohérente => UNCERTAIN,
avec reçu interne éphémère limité à l'entrée tentée et digest antérieur.
L'instance est alors irréversiblement bloquée : toute nouvelle admission
refuse avant callbacks/load/save, même une répétition de preuve.
Aucun reset, retry ou second append. Seul un rapprochement indépendant
en lecture du **même** dépôt par le propriétaire peut justifier une
nouvelle instance vérifiée (pas d'autre write ni de déclenchement).
Si le processus est perdu, le ledger existant reste la source de
vérité; ne pas reconstruire une preuve absente ou considérer un simple
REPLAY comme preuve de durabilité de l'écriture incertaine. APPLIED
seulement après relecture du store déjà prévue dans son contrat.

Limite : propriétaire/autorités/revocations/observations sérialisés
sur la même lane propriétaire, callbacks scope/current/authorize/observe
en lecture seule, sans mutation ni réentrance; le verrou OS du store
ne protège pas une autorité externe qui changerait hors lane. Le futur
raccord Minecraft doit assurer cette sérialisation, vérifier réelle
authentification/provenance de la tentative, son oracle indépendant
et son identité stable, lier indépendamment chaque lignée de monde
réelle à un UUID de scope et emplacement propriétaire POSIX distincts
(aucun clonage ne réutilise le scope d'un autre monde), établir
initialisation explicite, et traiter l'I/O sans
bloquer abusivement le thread jeu. Aucune connexion au host actuel,
aucune activation, aucune observation fabriquée, écriture de monde,
commande, effet, demande, règlement ou réarmement. Aucun contenu de
scénario exposé. Aucun log; les cinq records internes ont une
représentation textuelle expurgée (seul le statut générique de Decision
peut apparaître, jamais identifiant de fait/témoin/autorisation, UUID,
digest ou identité du monde). Compilation Java minimale uniquement; aucun test,
dépôt exécuté ou résultat fonctionnel/natif revendiqué.

Incrément complémentaire : [intentions et règlements d’événement](CAMPAIGN-EVENT-INTENT-OWNER.md) réutilisent désormais cette instance exacte, son store et le verrou commun d’incertitude, y compris si une erreur fatale survient pendant une écriture. Aucun effet n'est autorisé par cette source, aucun registre ouvert ou exécuté. Les hôtes de confiance et preuves natives restent nécessaires avant activation.

**Initialisation propriétaire distincte :** [contrat source d'initialisation explicite](CAMPAIGN-INITIALIZATION-OWNER.md). Le propriétaire de faits dispose d'une opération séparée, refusée par défaut, liée au store exact et à une réservation durable unique de lignée vierge, hors restauration, établie indépendamment avant l'appel. La garde locale est consommée irrévocablement avant le premier CAS et refuse toute seconde tentative d'initialisation; aucun couplage atomique au registre externe n'est promis. Le fournisseur et son cycle externe restent HOLD. L'admission ordinaire continue de refuser un store absent sans initialisation automatique. Aucun hôte de confiance, stockage, fait, effet, bootstrap réel ni activation n'est ajouté par ce candidat.
