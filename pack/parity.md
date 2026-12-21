# Contrôle avant démarrage (Windows)

Le nom `lab-pack.mrpack` ne dit pas si cette copie contient **Create** ou **Core**. Depuis la racine du dépôt, après avoir sélectionné le fichier à importer dans le lanceur et placé sa copie sous `server/lab-pack.mrpack` :

```powershell
.\pack\check-parity.ps1 -Profile Core -ClientArchive 'C:\Downloads\tlc-lab-core.mrpack'
```

Pour LAB-02, utilisez `-Profile Create` et le fichier Create. Pour LAB-03, utilisez `-Profile Core`. Si vous vérifiez une autre copie serveur, indiquez-la explicitement avec `-ServerArchive`. Les chemins contenant des espaces doivent être entre guillemets. Aucune installation Python, commande Docker, écriture ni connexion réseau n’est nécessaire pour ce contrôle sous Windows.

- **OK** (code 0) : les deux fichiers correspondent exactement au profil attendu de ce checkout. Importez **ce fichier** dans un profil client indépendant et utilisez **ce fichier serveur** avec le compose de ce projet.
- **REFUS** (code 2) : fichier absent, fichiers différents, ou fichiers identiques mais ne correspondant pas à la version et au profil attendus. Récupérez les archives exactes de ce checkout dans l’artefact CI ou régénérez-les avec `python pack/build.py` si Python est disponible. Ne compensez pas le refus en renommant une archive ou en changeant les versions du jeu.
- Si l’exécution des scripts est bloquée par la politique Windows, ne changez pas cette politique pour ce contrôle. Vérifiez manuellement avec `Get-FileHash -Algorithm SHA256 -LiteralPath <fichier>` : les deux empreintes doivent correspondre à celle du profil affichée dans [le script](./check-parity.ps1).
- Le contrôle ne lit ni le dossier de l’instance graphique, ni le volume Docker, ni le conteneur. Après avoir corrigé la copie, recréez le conteneur de laboratoire selon [le guide](./README.md#dépannage--incompatibilité-neoforge-avec-un-client-core) sans supprimer le volume. Ne démarrez pas tant que le contrôle échoue. L’acceptation personnelle de la licence Minecraft reste un préalable distinct.

Ce script compare également les deux copies à l’empreinte canonique du dépôt : **deux copies du même mauvais profil ne passent pas**. Si les archives du laboratoire sont volontairement republiées, mettez à jour les deux empreintes en même temps que le verrou de versions. La CI le vérifie en construisant les archives depuis le dépôt.
