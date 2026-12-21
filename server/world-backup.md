# LAB-09 — Sauvegarde hors ligne d’un monde

Cet outil Python 3.11+ travaille uniquement sur les fichiers d’un **répertoire local** de monde, hors jeu. Arrêtez le jeu ou le serveur dont est issue la copie, puis utilisez un dossier de données exporté sur un disque local que d’autres processus ne modifient pas. Le script ne met pas Minecraft en pause, ne lit pas un volume Docker et ne garantit pas un instantané sur une source active. Aucun réseau ni compte n’est nécessaire.

Depuis la racine du dépôt (mêmes commandes dans PowerShell et sous Linux) :

```text
python server/world_backup.py backup ./monde-exporte ./monde-2026-12-21.zip
python server/world_backup.py verify ./monde-2026-12-21.zip
python server/world_backup.py restore ./monde-2026-12-21.zip ./monde-restaure
```

Le dossier parent des deux sorties doit exister, le fichier et le dossier de destination ne doivent pas exister. L’archive doit être hors de la source. Vérification du chemin et des octets de chaque fichier (SHA-256 ; contrôle d’intégrité, pas une signature). L’archive est relue après création ; la restauration vérifie tout avant la création du dossier et n’écrase jamais un fichier. Ne réutilisez pas une sortie partielle signalée après erreur. L’outil refuse liens, chemins non portables et collisions. Répertoires vides, propriétaires, permissions et dates ne font pas partie de cette preuve ; limite 50 000 fichiers et 8 Gio non compressés.

Le monde peut contenir des données personnelles (identifiants de joueurs, progression), même sans inclure les données de compte : conservez les ZIP hors Git et ne les partagez pas sans autorisation. Gardez les versions du jeu, du chargeur et du profil de mods avec le projet, séparément.

Premier contrôle automatisé : création, vérification et restauration de fichiers factices ; entrées malformées, archives corrompues, liens et écrasements refusés. **LAB-09 complet reste à faire** avec une copie d’un vrai monde, dans un nouveau volume d’essai, et une connexion réouverte aux mêmes versions pour vérifier inventaires, structures et progression. N’importez jamais la copie dans le volume d’origine.
