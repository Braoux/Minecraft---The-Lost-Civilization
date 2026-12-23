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
