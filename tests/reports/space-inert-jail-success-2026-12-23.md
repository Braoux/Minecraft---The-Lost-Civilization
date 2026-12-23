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
