# #264 — preflight inerte Java 21 réussi

[Run 51305869260](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51305869260), job 158492263130, source `a4877abe293c1c26eacb57bc4e72322efa6600ff`, arm `b327c9a267fd92e57fc961bf923388df29d577ae`. Après diagnostic ELF précédent et correction ldd bornée au JDK épinglé, résultats observés :

```text
TLC_264_PREFLIGHT_INPUTS_INERT count=5
TLC_264_PROOF_PACKAGE_PASS classes=1
TLC_264_FIXTURE_COPY_PASS
TLC_264_IMMUTABLE_HASH_PASS
TLC_264_JAIL_STEP_java_version
TLC_264_JAVA_VERSION_PASS major=21
TLC_264_JAIL_PREFLIGHT_COMPLETE java=21 mods_executed=0 minecraft=0
```

Le parseur strict a exigé l'ordre complet de marqueurs, y compris toutes les cibles ELF et les gardes d'isolement/capacités/UID/FD/lecture seule. Validation de l'environnement inerte seulement, pas de mod opérationnel ni fichier de sauvegarde. Aucun serveur lancé. Le correctif est désormais prouvé au périmètre inerte hébergé ; un lancement réel dédié distinct nécessite ses propres vérifications, notamment démarrage des mods, dimensions exactes et arrêt. Ni espace joueur, ni voyage, ni cockpit, ni coopération qualifiés.

## Tentative dédiée moddé distincte
#316 transfère le correctif prouvé ; [run 51307118557](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51307118557), job 158496507601, source 87109e8bb4a44d8de818089a17ddf1f655fa5919, arm 6ab709cdc7425b6f12f421df1997783dc15dd7d3. 5 artefacts exacts, 30 entrées dépendances, 3 déclarations addon de dimensions statiques, package/copie/immutabilité, gardes jusqu'à `dedicated_exec` réussies. Refus `stage=dedicated categories=unclassified`, pas de preuve du démarrage effectif, des dimensions chargées ni de l'arrêt conforme. Le dernier marqueur précède exec JVM ; ne pas inférer l'origine exacte. Diagnostic ciblé des arguments, boot, loader, preuve de registre et code sortie enfant à préparer ; isolation inchangée. Aucun voyage ni client.

## Diagnostic réel et correction JNI bornée
[Run 51308562231](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51308562231) : exact 5 artefacts/30 dépendances, 3 déclarations addon, isolation et dedicated_exec ; constructeur de preuve réellement exécuté, child exit0, catégories jni/class_definition/proof_sequence, aucun événement serveur démarré. Ceci ne prouve pas une cause unique.

Analyse statique indépendante des fichiers officiels exacts : Sable Rapier Linux x86_64 charge un ELF de 1 887 608 octets extrait à partir d'une archive épinglée, supprime/recrée le fichier avant `System.load`. Les JAR FML4.0.45 et ModLauncher11.0.3 épinglés établissent le répertoire par défaut `.` puis résolution absolue normalisée, sous absence d'override. Hypothèse bornée : sous-répertoire natif de jeu est noexec, contrairement au tmpfs privé déjà exécutable. Candidat limité à un tmpfs privé 2 Mio / 4 inodes au chemin exact `.sable/natives` ancré et non renommable, reste du monde noexec et aucun montage host/port/privilege supplémentaire, hash exact ELF après arrêt et absence descendants ; le contrôle est postérieur et ne garantit pas les octets exécutés. FML préflight sur JARs actualisés avant mods ; invariants preuve/arrêt inchangés. 24 tests hors jeu, revue indépendante. Exécution réelle à refaire séparément après compile et revue, cause encore hypothèse.

Contrôle CI intermédiaire 51311763049 : pin FML Loader 4.0.45 exact passé, second pin refusé. L'analyse de l'installateur officiel NeoForge 21.1.268 épinglé (version.json, install_profile.json et unix_args.txt) établit que ModLauncher **11.0.5** et non 11.0.3 est matérialisé, exactement dans le classpath legacy unique, pas le module path. SHA-256 officiel 11.0.5 vérifié ; javap des deux JARs et vrai fichier d'arguments extrait de l'installateur confirment aucun override gameDir et même chaîne de résolution cwd→GAMEDIR absolu. Correctif du pin et de la position de référence, pas d'assouplissement de l'acceptation. Le contrôle doit à nouveau passer en CI sur l'installation réelle avant tout jeu.

## Démarrage réel observé, contrôle global encore refusé

[Run 51313391922](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51313391922), job 158518072573, source `169c634c7627e26e293c9ec1373599fbe40cda4b`, arm `dfa9e8494abe37f644f53380642349a68d788668`. CI de compilation #51312777181 passée avec les pins résolus. Sur le serveur réel, les cinq artefacts exacts, la séquence de preuve jusqu'au registre des dimensions et le contrôle Rapier après arrêt sont observés. Résultat interne : `TLC_264 PASS started=1 mods=5 static_dimensions=3 loaded_dimensions=6 players=0`. Cependant le superviseur externe refuse `verify_after_jail` (exit 2) ; absence de `TLC_264 COMPLETE`. **Qualification globale non acquise**, même si démarrage et registre ont réellement été observés. Aucune connexion client, trajectoire ni voyage spatial.

Hypothèse ciblée : Minecraft utilise `Files.createTempFile` sans attribut POSIX pour sauver level.dat (Java 21 : 0600) ; l'UID du serveur diffère du lecteur externe. Bytecode de sauvegarde 1.21.1 exact examiné ; le fichier précis qui a provoqué le refus reste inconnu. Ne pas ignorer les erreurs de lecture. Prochain essai séparé avec diagnostic granularisé et transfert de lecture limité aux sorties du monde synthétique après arrêt complet, sans modifier la politique du serveur actif.

## Validation complète du smoke serveur #264

[Run 51315694860](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51315694860), job 158525912301, parent source `cae1cb022f9a1a9f5c6591758f9e26f418b6c8c4`, arm `994282e8d89223403efb5f4cc2cab44717588b4f`. #336 : vérification bornée après arrêt complet ; 24+17 tests hors jeu passés et compilation CI verte. Résultat réel :

```text
TLC_264_PROOF_STEP dimension_registry
TLC_264_RAPIER_POSTCHECK_PASS
TLC_264_WORLD_HANDOFF_PASS entries=58 bytes=3937708 restricted_before=22
TLC_264 PASS started=1 mods=5 static_dimensions=3 loaded_dimensions=6 players=0
TLC_264 COMPLETE clean_exit=1 addon_static_dimensions=3
```

La relecture après arrêt et les gardes d'intégrité passent ; 22 entrées initialement restreintes rendent plausible la cause précédemment identifiée. Aucun redémarrage de cette sauvegarde, joueur, vol ou cockpit testé. Ticket #264 clos pour le seul smoke serveur expérimental ; #339 trajet et récupération distincts. Aucune modification du pack par défaut.
