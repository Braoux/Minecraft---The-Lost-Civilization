# #521 — autorité locale POSIX candidate (inactive)

Le store implémente concrètement le contrat de PersonalNotebookOwner,
avec le snapshot exact PersonalNotebookSavedData. Il requiert deux
répertoires absolus dédiés 0700, disjoints/non imbriqués (pas de symlinks,
identités vérifiées), appartenant à l'opérateur. Pré-provisionnés par une
procédure propriétaire distincte, aucun chemin/file n'est créé par le
constructeur :
- données : `notebook.nbt`, NBT Minecraft 1.21.1 non comprimé strict,
  canonique de PersonalNotebookSavedData.save (max 8192 octets, accounter
  65536 octets, profondeur 8; aucune donnée en plus ni fin de fichier parasite);
- autorité : `notebook.witness`, format ASCII canonique
  TLC_NOTEBOOK_WITNESS_1 suivi, une ligne par champ, monde, lignée, SHA
  catalogue, essai stable, révision, digest; et `notebook.lock` vide
  préexistant. Trois fichiers réguliers 0600, un seul lien physique.

Le propriétaire **doit** placer le répertoire d'autorité hors du domaine
de restauration des données, avec politique de sauvegarde indépendante,
pas seulement chemin distinct. Un rollback coordonné des deux racines
ne peut pas être détecté par le store seul ; une autorité de déploiement
plus forte est nécessaire si cet événement est possible. Le témoin n'est
jamais inféré du NBT restauré. L'essai et le catalogue ne viennent pas du
client. Aucun accès File/DimensionDataStorage au monde actif.

Les écrivains coopérants utilisent l'inode stable unique de verrouillage,
tryLock et sérialisation JVM avant ouverture de l'inode. Le CAS exige
prédécesseur exact et révision +1, snapshot dirty attendu, autorité et
données concordantes. Prépare deux candidats propriétaires uniques,
fsync et relecture exacte, revalide les anciens octets sous verrou,
remplace atomiquement les données puis fsync du répertoire, remplace
atomiquement le témoin puis fsync de son répertoire. Relecture native
fraîche stricte et témoin reconfirmé avant retour. Chaque settled/reopen
revalide également la cohérence des deux composants, force les deux
fichiers et racines, puis refait la lecture. Aucun acquittement depuis
une simple existence de fichier.

Il ne s'agit pas d'une transaction atomique entre les racines. Un crash
entre les deux mutations, une orpheline, un fichier manquant, un digest
ancien/mismatch ou un namespace inattendu provoquent un HOLD. Pas de
reset, reprise automatique, fallback, suppression des traces ou retry.
Les temporaires survivent à un échec ; pas d'acceptation d'autres
entrées dans les racines. Le propriétaire doit arbitrer une éventuelle
réparation hors de ce candidat, via une preuve indépendante. Un ancien
backup peut encore contenir les lectures effacées ; aucune garantie de
rétention/suppression des backups, aucune affirmation de confidentialité
vis-à-vis du même UID, ancêtres non fiables ou système de fichiers
réseau. Filesystems POSIX locaux avec atomic move/fsync réellement
supportés uniquement.

Aucune activation, création de racine, écriture de stockage, test runtime,
ou modification de monde dans ce lot. Ce store reste une source candidate
pour revue et qualification ultérieure. Le host conserve ses propres
contrôles et ne confirme pas une mutation avant settled/reopen confirmé.

**Exclusivité de restauration et verrou POSIX.** Une seule instance
propriétaire/classloader dans la JVM peut utiliser ces racines.
Les sauvegardes/restaurations doivent être hors ligne, service arrêté
et sous le verrou exclusif stable commun avant toute opération sur les
données ou l'autorité. Ne jamais ouvrir/lire/copier le fichier
`notebook.lock` lors d'une sauvegarde, d'un inventaire ou d'un contrôle
par un autre lecteur : POSIX peut libérer les verrous du processus lors
de la fermeture de tout descripteur du même inode. Les métadonnées
(stat sans ouverture du fichier) suffisent ; exclure ce fichier exact
de l'archive et préserver son inode, jamais le remplacer. La prise de
verrou prévue par le protocole est la seule ouverture autorisée et
est sérialisée par l'unique propriétaire/classloader. Toute restauration
du NBT doit conserver le témoin courant indépendant.
