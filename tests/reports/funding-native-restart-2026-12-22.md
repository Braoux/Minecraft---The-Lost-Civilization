# Reconstruction — preuve native #147, 22 décembre 2026

**PASS**, [run 51125720228](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51125720228), job 157882856942, conclusion success. Workflow #154 (commit d'armement `7a4ba4601c8f31979fc084c260ec5f5c1b0c6b5e`), source fusionnée et relue `ada48bde86f6281d06cdc39a9dfd8d0a6fed4ffd` (#150 head 93f927fe). CI corrigée et verte 51125008591/51125008195/51125008179 après première compilation 51124345902 échouée pour un import absent. Hôte GitHub standard jetable, Minecraft Java 1.21.1 / NeoForge 21.1.268, profile stockage opt-in seul, source/classes/JAR vérifiés, trois processus dédiés normaux dans des namespaces loopback séparés. Pas de client/joueur. Le fichier est une fixture de reçus inventés, pas un registre d'inventaires réels.

| Processus distinct | Oracle réellement validé |
|---|---|
| write, monde fictif neuf | `MAX_MODEL_OK,WRITE_OK`, registre 256 dépôts + 255 retours, un reste identifié ; le cas 256+256 et l'omission cohérente au même numéro sont testés **en mémoire** ; SavedData explicitement créé sur clé absente, flush et relecture bornée du fichier NBT après écriture. |
| read, nouveau démarrage sur le même monde fermé proprement | `READ_OK`, ledger entier, scope, révision, plan et témoin indépendamment reconstruit concordent ; état non sale ; aucun fournisseur implicite de création, empreinte du fichier inchangée avant/après et après arrêt. |
| corrupt, troisième démarrage sur une copie distincte | `CORRUPT_REFUSED`, fichier de fixture remplacé par quatre octets connus à l'arrêt, lecture native refusée sans recréer de registre ; octets corrompus inchangés après arrêt et original sain intact. |

Le wrapper a exigé exactement les marqueurs en ordre, code de sortie zéro, isolation avant startup et comparaison des fichiers. Les logs réels attestent `Funding native write confirmed: MAX_MODEL_OK,WRITE_OK`, `Funding native read confirmed: READ_OK`, `Funding native corrupt confirmed: CORRUPT_REFUSED` et le verdict final. Taille du fichier sain : **4 370 octets**. Les compteurs de modèle bornés et la lecture à 4 MiB concernent cette fixture connue ; pas une politique générale pour des données arbitraires.

Empreintes SHA-256 journalisées :
- JAR opt-in construit et vérifié : `725f8dac2841fb4d6d126d1a56835e0d695cda0d7c7fb52aca4b5a583950feba`
- Manifeste des classes/ressources vérifié : `ca9b04145344ee15eeb1150bd3e1db780ce784552a172cfe190f0c614fadb429`
- Fichier sain après écriture et relecture : `8d41df7d2a93d2b85d282920968c129aca03dc66d18eb2fe670189942c2cc849`

**Périmètre clos :** preuve de sauvegarde/réouverture native d'un registre synthétique avec témoin complet indépendant, refus de corruption sur copie. Pas de fichier joueur, reçus authentifiés, transfert physique, transaction de construction, CAS concurrent, fsync/power-loss, restauration d'un état ancien cohérent, politique globale de récupération ou droit d'édition. Une ancienne copie et une attente ancienne pourraient toujours coïncider : aucune garantie anti-rollback production. Le #151 a donné un index logique multi-chantiers hors jeu ; #153 prépare un transfert borné entre deux conteneurs. Leur liaison transactionnelle et récupération seront une étape de développement distincte, non activée sur un monde joué.
