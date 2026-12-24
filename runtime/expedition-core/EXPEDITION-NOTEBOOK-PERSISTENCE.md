# #521 — candidat de carnet privé durable (overlay inactif)

Le carnet facultatif #714 est actuellement éphémère. Le nouvel adaptateur
`src/notebook/.../PersonalNotebookSavedData.java` reprend
ObservationJournalState, sans aucun changement du témoin historique ou
du partage d'audience. Son fichier est identifié par le monde, la lignée,
l'empreinte du catalogue et un identifiant d'essai stable choisi par le
serveur, jamais par le joueur. Le format version 1 accepte au plus 256 UUID
uniques triés, avec seulement quatre bits de lecture privée par acteur.
Aucun défi, session, ancienne audience, partage, progression ou texte n'est
persisté. Un oubli supprime réellement la ligne dans le nouveau candidat ;
le retrait ciblé garde les autres bits. Une lecture singleton ne donne
aucune information sur les autres acteurs.

Comme le SavedData historique de financement/équipage, l'adaptateur attend
une autorité serveur distincte et un témoin indépendant (scope, révision,
SHA-256 canonique complet) ; un fichier absent/inattendu, corrompu,
restauré à une révision antérieure, cache dirty ou autre scope est refusé.
Une initialisation vide ne vaut pas une récupération : elle est permise
uniquement sur une nouvelle lignée explicitement provisionnée. Chaque
mutation produit un candidat immuable dirty de révision suivante, non une
preuve d'écriture. Aucun stockage n'est créé/ouvert par ce lot.

Avant raccord du host : utiliser le gestionnaire de sauvegarde propriétaire
pour CAS de révision + publication atomique du snapshot et témoin externe,
borne NBT compressé/décompressé au disque, ACL de serveur, sauvegardes et
restauration coordonnées. Au moindre refus, ne pas acquitter le changement
de carnet ; ne jamais recréer une version vide ou lire une ancienne
révision. Le host authentifié existant fournit uniquement le UUID de
l'acteur et la lecture revalidée, puis reçoit une confirmation de commit.
Le mécanisme de partage reste distinct (un forget doit retirer aussi
le partage de session selon le protocole actuel). Aucune garantie de
suppression des anciennes sauvegardes n'est fournie par le simple format ;
la politique de rétention propriétaire reste à spécifier avant activation.

Ce lot ne choisit pas le gestionnaire ni n'active le carnet durable.
Il ne constitue pas un test de jeu ni une garantie de stockage transactionnel.

Une mutation est également refusée sur un candidat dirty (y compris
l'initialisation) : provisionner et commit d'abord, puis réouvrir avec
le témoin indépendant. Aucune chaîne de candidats non committés n'est
autorisée. Les représentations textuelles Scope et Expected sont expurgées.
