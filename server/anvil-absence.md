# Contrôle hors jeu d'une fenêtre additive (#357)

Sur une **copie locale restaurée et arrêtée** (pas le volume actif), lire les en-têtes de région Anvil et établir une absence dans les trois couches racine Overworld : terrain, entités, POI. Ne lit ni inventaire, ni joueur, ni contenu des chunks. Le fichier level.dat sert uniquement de témoin de dossier via métadonnées ; aucune preuve de lignée.

```text
python server/check_anvil_absence.py MONDE_COPIE < selection.json
```

Entrée privée JSON `{"chunks":[[0,0]],"halo":1}` (exemple fictif, 9 slots). Le programme refuse la présence du verrou de session, les objets non ordinaires/liens/reparse, timestamps ou locations orphelins, secteurs invalides/chevauchants, fichiers de région hors limites, sidecars choisis ; empreintes des fichiers/régions relues avant résultat, existence répertoire et métadonnées de portée stables. Sorties 0=absence contrôlée, 1=occupation, 2=HOLD/refus. Aucun emplacement n'est affiché par le programme, mais l'empreinte est liée à la sélection ; **ne jamais publier d'empreinte réelle**. Aucune écriture du monde, placement, import d'archive ou autorité de promotion.

7 tests locaux fictifs avec revue indépendante GO. Sur une copie privée extraite de l'alpha figée, la fenêtre candidate a été refusée à cause d'un fichier POI existant de taille zéro (en-tête absent) : aucune dérogation ni promotion. Étudier une autre fenêtre ou établir une preuve de sémantique native avant une éventuelle exception ciblée. Le résultat ne signifie pas que le parcours est jouable ni que la fenêtre ailleurs est absente. La lignée, sauvegarde de la source, contrôle des chunks donneurs, garde native et CAS immédiatement avant éventuelle promotion restent #354/#346.

Sous Windows, le contrôle d'identité des fichiers région utilise la garde Win32 mesurée et partagée avec #359 plutôt que de comparer deux sémantiques `st_ctime` de Python. La garde des dossiers et la relecture des empreintes restent inchangées.
