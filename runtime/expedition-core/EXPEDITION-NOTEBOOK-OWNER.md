# #521 — raccord propriétaire du carnet durable (source optionnelle)

PersonalNotebookOwner relie le host de commandes signé #714 à
PersonalNotebookSavedData #718 sans registre parallèle. Il n'enregistre
aucune commande et ne choisit aucun chemin/monde. Il n'est pas activé.
Il exige un serveur dédié authentifié, niveau et connexion exacts,
joueur natif non simulé, prédicat de présence propriétaire et signature
de la commande. Le scope stable est choisi par le propriétaire, non
par la commande. Le host conserve ses règles préexistantes de quotas,
défi, revalidation de l'aperçu natif, audience et retrait des partages.

Le futur host sélectionne cet adaptateur au lieu du carnet éphémère :
- `carnet perso` appelle read avec la source signée; affiche les bits
  uniquement si CONFIRMED.
- `garder` appelle keepValidated **après** la revalidation native existante
  et transmet la lecture obtenue côté serveur; pas de route indépendante.
- `carnet effacer` appelle erase; `forget` doit aussi retirer les propres
  partages via le host existant, et ne déclarer la suppression combinée
  que lorsque les deux opérations sont confirmées. Un refus partiel est
  annoncé comme tel. Aucun partage d'audience n'est persisté.

L'autorité (interface volontairement non implémentée) doit fournir un
témoin courant indépendant du fichier, un CAS sous verrou, publication
durable et rapprochement de toute transaction incertaine ; le contrat
`settled` exige absence de commit en attente et autorité durable. Un
simple SavedData, un fichier lu comme son propre témoin, un cache dirty
ou le CampaignSnapshotStore actuel (ledger append-only et autre scope)
ne satisfont pas ce contrat. Ne pas réutiliser ce dernier en affaiblissant
le retrait privé. L'adaptateur demande une réouverture fraîche strictement
liée au témoin, revérifie le témoin après relecture, maintient un fence
monotone de révision/digest et réconcilie le résultat indépendamment
du retour ou de l'exception de commit. Aucune nouvelle observation
n'est affichée comme gardée avant cette vérification ; aucun retry
aveugle. En cas d'incertitude il verrouille tout accès à cette instance.
Pas de fallback vide ou d'autorité déduite des octets restaurés.

Travail restant : implémenter l'autorité propriétaire selon le protocole
de backup/restore effectivement retenu, bornes du disque, permissions,
gestion des commits partiels et rétention des anciennes copies privées.
Puis intégrer source #714 avec garde de session/audience et
commissionner explicitement la version propriétaire. Aucun accès
au monde, écriture, test de jeu ou affirmation de persistance réelle
dans ce lot.

Le prédicat de présence peut invalider une connexion : identité de profil,
réciprocité joueur/listener et lien exact du PlayerList sont revérifiés
avant **et après** son appel.

Incrément suivant : [autorité POSIX concrète](EXPEDITION-NOTEBOOK-POSIX.md)
préparée pour des répertoires déjà provisionnés et une restauration séparée.
Ce candidat n'est pas branché à l'hôte et n'a jamais ouvert de stockage réel.
Les limites de crash et de suppression dans les sauvegardes demeurent ; ne pas
activer en se fondant sur la compilation ou une simple relecture statique.
