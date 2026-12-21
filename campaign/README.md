# Les pionniers — prototype du journal commun

Proposition narrative : une fois le foyer bâti, les joueurs peuvent l’inscrire dans un carnet commun. Deux volontaires décident d’examiner le seuil ; la découverte est un indice vers le chapitre mécanique, pas une récompense matérielle. Un joueur absent lit le même carnet à son retour. Les recettes restent disponibles, que la fouille ait lieu ou non. Il s’agit d’un petit événement collectif, pas d’un verrou de campagne.

## Modèle

- Un état versionné par monde, non par personnage. L’inscription du refuge est rejouable sans effet supplémentaire.
- Une confirmation par joueur ; retrait libre avant le deuxième accord. Après publication, conserver l’indice dans le journal ; nouveaux votes et retraits n’altèrent rien.
- Le carnet reste lisible par les nouveaux venus sans répétition des actions. Le prototype sérialise et relit l’état, sans écrire dans une sauvegarde.
- Les noms sont des acteurs de simulation, **pas** une preuve d’identité. Une implémentation serveur doit recevoir l’identité authentifiée/UUID, valider la commande, sérialiser les mutations et écrire à un emplacement sauvegardé. Le journal est en lecture seule côté joueur.

## Vérification

Depuis la racine : `node campaign/pionniers.mjs`. Onze assertions couvrent ordre, unicité des votes, retrait, idempotence, recap partagé après export/import et absence d’action permettant de modifier les recettes. Il ne s’agit pas d’un datapack ni d’une validation en jeu.

À greffer plus tard sur un monde jetable : A inscrit le refuge, A vote puis retire sa voix, A et B confirment pendant que C est absent ; C revient et lit l’indice sans refaire la fouille ; redémarrer puis constater que l’indice est toujours là. Vérifier séparément qu’un joueur peut utiliser Create avant et après. Ne pas installer sur le monde définitif avant validation.

REQ-002, REQ-003, REQ-004, REQ-024 et REQ-028 : exigences couvertes par le modèle, non validées à l’exécution.
