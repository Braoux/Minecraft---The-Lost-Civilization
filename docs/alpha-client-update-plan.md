# #346 / #351 — Préparer une évolution du client sans remplacer son instance

Candidat source de préparation de release, séparé du laboratoire. Quand les joueurs auront une partie ouverte et que la qualification sera autorisée, une mise à jour de contenu strictement serveur n'exige pas nécessairement un nouveau téléchargement client. À l'inverse, une modification de référence de mod ou de version Minecraft/NeoForge ne doit pas être installée par-dessus l'instance utilisée sans préparation et accord de version. On ne déduit jamais la compatibilité ou la migration d'une simple comparaison des noms ou empreintes.

## Comparer deux références exactes

`tools/compare-client-reference-packs.py` est une source Python 3 standard, en lecture seule. Le mainteneur désigne deux fichiers **.mrpack autonomes**, ancien et candidat, et fournit leurs SHA-256 attendus provenant des manifestes de remise indépendants. Les empreintes calculées sur les mêmes fichiers et copiées après coup ne constituent pas une ancre indépendante. Les fichiers d'instance Prism, archives hôte, ZIP de remise et sauvegardes joueur ne sont pas des entrées.

Exemple de commande future (valeurs de substitution, à ne pas exécuter aujourd'hui ni transmettre comme demande de test) :

```text
python tools/compare-client-reference-packs.py --previous "ancien.mrpack" --previous-sha256 <empreinte-ancienne-attendue> --candidate "candidat.mrpack" --candidate-sha256 <empreinte-candidate-attendue>
```

Le format V1 est volontairement borné : chaque .mrpack possède un seul membre STORED `modrinth.index.json` (sans override, compression, membre supplémentaire, commentaire, descripteur, chemin interne alternatif ou ZIP64). Les archives et métadonnées sont bornées (1 Mio / 256 Kio), les 256 références au plus sont des JAR Modrinth publics nommés dans `mods/`, avec taille, SHA-1 et SHA-512, applicabilité client/serveur explicite, lien CDN unique exact et références Minecraft/NeoForge. Refus des clés JSON dupliquées, chemins dupliqués/alias de casse et SHA-512 déclaré dupliqué, des noms réservés, des fichiers non réguliers (ouverture non bloquante lorsque l’OS la propose), des différences d'identité du fichier observées pendant la lecture, des champs inconnus et de l'ancre invalide. Les références de téléchargement ne sont ni ouvertes ni affichées. Aucune extraction, import, connexion au lanceur, lecture de compte, dossier d'instance, jeu ou sauvegarde.

La comparaison est une **aide au choix de release**, pas un contrôle de disponibilité ou des octets des JAR téléchargés. Sortie JSON agrégée, sans nom de fichier ou de mod, chemin, URL, version ou erreur brute, y compris les arguments invalides :

- `same_declared_reference_set` : les références déclarées et le runtime correspondent. Les octets de l'archive peuvent être différents (métadonnées ou ordre) ; ne pas en conclure que l'instance installée est identique, ni qu'une mise à jour serveur est compatible.
- `separate_client_candidate_required` : le runtime ou les références applicables côté client ont changé (y compris changement de hash, taille, URL ou applicabilité). Préparer séparément une **nouvelle instance Prism** exacte ; ne pas mettre à jour les mods individuellement ni écraser l'ancienne.
- `server_reference_change_review_required` : les références déclarées du client ne changent pas, mais celles du serveur ont changé. La compatibilité avec les clients existants reste à qualifier, aucun rechargement à chaud ni promotion déduits.
- `review_required` ou `reference_refused` : conserver les versions précédentes ; ne pas contourner en renommant les fichiers ou en assouplissant le format. Si une future release contient un override, une autre origine, un runtime différent ou un emballage non géré, la traiter dans une voie distincte et revoir le format exact.

Les compteurs sont des différences **par chemin de référence** et non des identités logiques de mods : un changement de nom peut produire un retrait et un ajout. Un changement de métadonnée de pack n'est pas une preuve de compatibilité. Les références facultatives ne décrivent pas les choix d'installation réels. L'outil ne vérifie pas les licences, téléchargement, métadonnées internes des JAR, dépendances transitives, ABI, shaders, configuration, monde, accès distant ou connexion authentifiée.

## Ordre de livraison après reprise des essais

1. Maintenir ancien client et serveur identifiables, archive et sauvegarde privées intactes. Comparer les références et retenir la voie appropriée avant toute préparation de release.
2. S'il faut un nouveau client, remettre le manifeste exact seulement, créer une **instance distincte** au lieu de changer la liste de mods de l'ancienne. Ne recopier ni comptes, ni tokens, ni monde, ni données sensibles. Les options visuelles locales restent au choix du joueur dans la nouvelle instance ; ne pas importer automatiquement un ancien dossier de configuration.
3. Vérifier séparément le candidat client/serveur, l'identité de version, compatibilité, authentification, jeu et reconnexion. La mise à jour serveur suit le contrat d'ajouts et de restauration de la lignée réelle, pas le résultat de ce comparateur. Pendant un changement de version, ne pas annoncer un accès joueur avant confirmation de l'hôte. Aucun transfert de fichiers vers les invités sans la remise approuvée.
4. Si refus, garder les versions et nouvelles sauvegardes du vrai monde. Revenir à un ancien client ne signifie jamais écraser la sauvegarde actuelle par une ancienne copie.

**Preuve actuelle :** source proposée, syntaxe Python analysée (AST) uniquement. Aucune invocation du comparateur, lecture de .mrpack, test, téléchargement, distribution, lancement de client ou serveur ni modification de l'alpha. Le futur essai sur fichiers de référence contrôlés et la qualification Windows/Linux/Prism restent à réaliser après la pause. La comparaison d'une seule couche de manifeste ne remplace ni `pack/check-parity.ps1` pour les profils de laboratoire verrouillés, ni la procédure [d'évolution de l'alpha](alpha-private-handoff.md). L'outil de préparation de release ne fait pas partie des builds ou contrôles de qualification des mods.
