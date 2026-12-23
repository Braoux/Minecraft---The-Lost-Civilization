# Reproduire le premier laboratoire livré

Le descripteur épinglé `core-0.1.0-prequalification.json` identifie les **29 fichiers** du ZIP livré et sa 30e entrée LAB-RELEASE.json. Ne pas reconstruire depuis main : la source exacte est `47f1ccef41931ca5ce7697ba2ba58a13bafc2396`. Les trois fichiers de lancement racine et d'instructions sont versionnés à côté du descripteur.

Depuis un clone local de ce dépôt, dans un nouveau dossier de travail :

```bash
mkdir /tmp/tlc-010-source
git archive 47f1ccef41931ca5ce7697ba2ba58a13bafc2396 | tar -xf - -C /tmp/tlc-010-source
python3 tools/reproduce-playlab-010.py --source /tmp/tlc-010-source --out /tmp/tlc-playlab-create-0.1.0-prequalification.zip
```

Aucun besoin de réseau, Docker ou Minecraft dans l'outil ; chaque contenu doit correspondre au SHA-256 du descripteur et le ZIP au SHA-256 historique. Si la bibliothèque de compression produit des octets différents, l'outil refuse une livraison identique. `--check-content` vérifie les contenus et l'archive sans prétendre à l'identité binaire avec une autre version de zlib. `--verify-existing CHEMIN` vérifie le ZIP livré. Aucun fichier hors de la liste de livraison, aucun JAR ni secret inclus. Un contenu ou artefact modifié nécessite un nouveau descripteur, jamais une réécriture silencieuse.
