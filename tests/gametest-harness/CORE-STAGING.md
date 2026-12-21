# Préparer les mods du banc moteur (hors ligne)

Dans une **copie jetable** du dépôt, partir de trois JAR officiels déjà téléchargés via les liens de `pack/core.index.json`. Les fichiers restent sur le poste, hors dépôt et hors CI. Ne pas utiliser un profil client, monde ou répertoire de serveur existant.

Depuis la racine de cette copie :

```sh
python3 tests/gametest-harness/stage_core_mods.py --source /chemin/aux/jars-officiels --game-dir tests/gametest-harness/run
```

Le répertoire cible doit être **absent**. Le script contrôle le runtime, les trois noms, les deux côtés, la taille et les SHA-1/SHA-512 de chaque fichier avant toute copie. Seuls ces octets vont dans `run/mods`. Aucune configuration, sauvegarde, EULA, demande réseau ni exécution. Ne pas publier `run/`.

Le répertoire de jeu par défaut de [ModDevGradle](https://github.com/neoforged/ModDevGradle#runs) est `run/` sous le projet ; [NeoForge 1.21.1 documente `mods/`](https://docs.neoforged.net/docs/1.21.1/gettingstarted/). Cela motive l’emplacement, **sans prouver la découverte pour ce GameTest dev précis**. À la prochaine campagne autorisée, vérifier dans les logs l’environnement exact, les IDs et versions réellement chargés (y compris les modules imbriqués du Core), les deux noms des tests de `POWERED-PROBE.md`, puis les résultats. Ne pas déduire une réussite du seul staging et ne pas changer les dépendances ni utiliser un monde durable en cas d’échec.

Tests offline synthétiques :
`python3 -m unittest discover -s tests/gametest-harness -p test_stage_core_mods.py -v`.
