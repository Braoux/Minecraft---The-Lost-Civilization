# Vie quotidienne : décision de qualification

**Statut :** qualification d’artefact, aucune activation et aucun démarrage. Aucun changement de manifeste, monde, génération, profil, serveur ou licence Minecraft. Réfs #3 et #4.

## Premier candidat : Farmer’s Delight 1.3.4

[Publication officielle NeoForge 1.21.1](https://modrinth.com/version/XTVZDOol) ; projet Modrinth `R2OftAxM`. Fichier `FarmersDelight-1.21.1-1.3.4.jar` de 3 160 490 octets. On conserve seulement le lien vers l’artefact éditeur et les empreintes, sans redistribuer le JAR, de copie d’asset ou de monde :

- SHA-1 : `27675ddfcb8cc37e6ea1ab6c15051c7949d94657`
- SHA-512 : `1f6f8796469f747cff36f477b4f589a3d69613882399f9ee7f86db36c7bca9aa4828731f43db15dc6c7f5a4c1bbe3d4092a232e8cef010b09cec0581848fda90`

Octets et taille comparés à [l’API du distributeur](https://api.modrinth.com/v2/version/XTVZDOol). Le manifeste NeoForge du JAR indique licence MIT, Minecraft `[1.21.1]`, NeoForge `[21.1.219,)`, côtés client et serveur. CraftTweaker `[14.0.6,)` est facultatif, sans dépendance requise hors Minecraft/NeoForge. Aucun JAR imbriqué n’a été trouvé. Ce contrat de dépendances correspond à NeoForge 21.1.268 déclarativement ; il ne valide ni le lancement ni des interactions avec le reste du pack.

Cette version **modifie par défaut le contenu généré** : neuf biome modifiers NeoForge (sept cultures sauvages, deux colonies de champignons), fichiers de structures de compost de villages et entrées d’injection de butin. La présence de ressources de village ne prouve pas à elle seule chaque placement ; la couverture exacte de ces mécanismes doit être vérifiée si on veut les neutraliser. L’[auteur indique que la génération des cultures est pilotable par datapack](https://github.com/vectorwing/FarmersDelight/issues/889), et la [note de version](https://modrinth.com/version/XTVZDOol) mentionne `generateFDChestLoot` pour le butin de coffres, non un interrupteur général de génération. Désactiver les neuf modificateurs ne suffit donc pas à promettre un monde identique. Ne pas charger le mod dans une sauvegarde à conserver et ne pas annoncer un profil « sans génération » non démontré.

## Scénario à reprendre plus tard

1. Créer une instance dédiée disposant du candidat et un monde jetable ; ne modifier ni profil Core ni sauvegarde existante. Aucune option de rendu, mod de mobilier ou physique additionnelle.
2. Avec un joueur non-opérateur, semer et récolter une culture, utiliser la planche et la marmite, partager un repas. Contrôler que rien ne dépend de Create, d’une quête ni d’un autre joueur.
3. Vérifier à deux que blocs, inventaires et utilisation sont cohérents, y compris après reconnexion et redémarrage. Pour tester une politique « sans génération supplémentaire », comparer zones neuves et villages à graine et version identiques, puis contrôler explicitement coffres et ressources ; consigner les différences.
4. Si l’essai passe et si les changements de génération sont acceptés ou effectivement neutralisés, intégrer séparément après inspection des logs et décision sur l’obtention des premières semences. Ne pas retirer ensuite le mod d’un monde à conserver.

## Modules reportés

| Candidat | Motif |
|---|---|
| [Supplementaries 4.1.8](https://modrinth.com/version/MpRgZvM7) | Moonlight Lib est obligatoire ; garder pour un essai décoration/mécanismes distinct après le socle. Licence spécifique Supplementaries : lien éditeur uniquement. |
| [Handcrafted 4.0.3](https://modrinth.com/version/JfqnpP2Z) | Resourceful Lib est obligatoire ; choisir plus tard si le mobilier vanilla et la décoration du pack ne suffisent pas. Licence Terrarium : lien éditeur uniquement. |
| [Doggy Talents Next](https://modrinth.com/version/q5rkuGXe) | Ce fichier NeoForge 1.21.1 (version du mod 1.19.3) ne déclare pas de dépendance externe obligatoire sur Modrinth ; il attend toutefois un test multijoueur dédié de comportement et persistance. Le parcours de base garde loups et chats vanilla. Licence LGPL-3.0-only selon le projet. |

Aucun de ces modules n’est nécessaire au premier parcours paisible. Cette note n’est pas une certification de compatibilité des add-ons reportés.
