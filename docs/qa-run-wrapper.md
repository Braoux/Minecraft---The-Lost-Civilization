# Générer un contrôle de lancement ponctuel, sans rien lancer

Le [validateur de plan](qa-run-plan.md) reste l’unique source des contraintes génériques. Ce générateur consomme exclusivement son JSON inerte et ajoute une liaison entre la suite sélectionnée et le nom de branche `qa/<suite>-<nonce>`. Le nonce doit être inédit et choisi hors du générateur. Le générateur ne peut pas vérifier l’inédité dans GitHub : ce contrôle appartient à l’opérateur.

```sh
python3 -B tools/qa-run-plan.py < demande.json |
  python3 -B tools/qa-run-wrapper.py > enveloppe-a-relire.json
```

La sortie est du JSON, pas un workflow installé. Son texte YAML est un **contrôle seul**, pas un lanceur. Si un opérateur choisit de matérialiser le contrôle sur une branche dédiée, il exige un seul push fast-forward depuis le commit exact de base, un événement du propriétaire du dépôt, un hôte GitHub Linux et une date limite UTC non dépassée. Le checkout vise le SHA de l’événement, sans identifiants persistants. Le commit doit avoir uniquement deux ajouts : le contrôle généré et `qa-once-runtime.sh` (fichier régulier, empreinte SHA-256 exacte, jamais exécuté). Une relance, un fork, une suppression ou création brute de branche, un push forcé, un autre dépôt ou une autre branche ne passent pas. Pas de `workflow_call` sur référence mutable, de planification, de déclenchement PR de runtime ou de permission d’écriture.

La matérialisation, la revue du commit final et le déclenchement du contrôle ne font pas partie de cette commande. Un lancement réel nécessite une décision distincte dans le cadre du projet, un candidat relu, et la vérification que l’autorisation et les conditions du jeu couvrent ce run précis. L’enveloppe ne prouve aucune acceptation EULA, ne change pas les conditions futures et n’offre pas d’étape pour exécuter le jeu.
