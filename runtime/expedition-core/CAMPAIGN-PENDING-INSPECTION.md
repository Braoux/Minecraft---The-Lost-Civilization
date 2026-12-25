# #56 — Inspection interne d'une intention exacte avant rapprochement

Le propriétaire #735 permet déjà de préparer et de rapprocher une intention dans le registre unique, sans dispatcher d'effet. Son contrat précédent laissait le futur hôte lire le snapshot brut pour retrouver une intention. Cette capacité est trop large pour un simple diagnostic natif : elle contournerait les gardes de lecture du propriétaire, même sans droit d'écriture. Cette tranche offre une inspection explicite d'une requête **déjà existante**, sans inventaire des intentions ni exposition de l'ensemble des faits de scénario.

`CampaignEventIntentOwner.inspectPending(nativeAttempt)` :

- Entre sur la même lane du propriétaire de faits; scope du monde, catalogue, registre, thread et latch irréversible sont les mêmes. Une lane incertaine, occupée, réentrante ou différente refuse.
- Emploie l'autorité de rapprochement déjà définie, pas une autorité de nouvel événement ni une clé fournie par le client. Vérifie l'identité par référence de la tentative native, scope exact, autorisation courante et les deux liaisons (autorité et oracle). Ces interfaces de confiance restent à relier indépendamment au monde, en lecture seule et sans réentrée.
- Charge uniquement le checkpoint courant via le store existant et restaure le noyau. Aucun bootstrap ni fallback. Une requête inconnue refuse; une requête exacte déjà réglée retourne NOT_PENDING sans identifiant ni résultat de règlement. Un pending exact est récupéré par la même fonction que `reconcileOnce` et doit être unique. Nouvelle vérification du scope et de l'autorisation avant toute restitution de référence.
- Retourne uniquement au futur hôte interne soit un statut d'inspection, soit PENDING associé à la proposition exacte et au digest du checkpoint **observé**. Le résultat est redacted par défaut en représentation texte. Aucun type n'est une API joueur ou un ticket d'exécution; même si le digest est identique à une lecture ultérieure, il ne prouve ni permission de dispatch, ni absence d'effet/débit, ni sécurité à réessayer. Une observation périmée n'est pas réutilisable comme preuve. Aucun appel de l'oracle d'effet ni règle d'éligibilité déduite.
- L'inspection n'appelle jamais `save`. Le `load` existant peut créer le verrou auxiliaire stable en l'absence de préprovisionnement ; il faut le provisionner avant toute activation qui exige zéro écriture FS sur refus. La lane est quittée sans modifier le latch car aucun CAS n'a été tenté. Une lane bloquée ne pouvait pas être entrée ; aucune réouverture ou effacement du latch n'est possible ici.

Le futur rapprochement reste un appel séparé à `reconcile()` : il doit refaire les lectures, la vérification d'autorisation et le vrai oracle natif indépendant avant tout règlement. UNKNOWN demeure pending. Pas de nouvel effet, jeton, autorité, consommation, transition ni dispatcher, pas de réarmement/auto-retry ni nouvelle persistance, aucune ouverture d'accès public. Aucune activation, callback native ou utilisation de ce code n'est ajoutée. Les traces exactes de monde et de scénario restent confidentielles.

## Portes et preuve disponible

Source propriétaire de départ `076dc29db8409e00710cfa3608f9de489852d6ceac957038465fc5f640aafb88`; dépendances inchangées lues sur main `67662a8fb475338b897e22c6e00e76c81476175a` :
- CampaignFactAdmission.java `84afa1afc4ae70dedd8f4d3d86e571c589e0ce7265cc1a1330e0ef7a61927630`
- CampaignFacts.java `bfcdc98245fa8f72cc8554cb3651b1859e69e3a9d54b2a4b4f4a1a94c35e8883`
- CampaignSnapshotCodec.java `4b1526ed699c138fe4853326e656ca1218f59cbd927367debd59413c1c4a5251`
- CampaignSnapshotStore.java `490fadc524c15f71230bbec1ed285483888045ec34af97875b17d1b62fd35a9f`

Compilation minimale Java 21 standard des cinq sources, `-proc:none`: sortie 0, 49 classes. Première invocation incomplète faute du codec dans la liste de dépendances, corrigée sans changer de source historique. Aucun test, démarrage de jeu, appel d'inspection, store créé/ouvert ou monde modifié. Les futurs prérequis incluent le mécanisme de preuve propriétaire, le fournisseur de scope/autorité natif, la vérification indépendante des effets et débits, la persistance transactionnelle/réconciliation et la qualification d'interruption/reprise. #56 reste ouvert.
