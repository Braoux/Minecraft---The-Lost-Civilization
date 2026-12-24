# Les pionniers — prototype serveur (non exécuté)
Sur un **monde jetable sauvegardé**, l’opérateur copie le dossier `campaign/datapack` entier dans `<monde>/datapacks/tlc-pionniers`, puis exécute `reload` depuis la console serveur et vérifie `datapack list enabled`. Garder l’authentification Java et la whitelist actives. Aucun OP nécessaire pour les joueurs :
- `/trigger tlcp_refuge` inscrit le foyer volontairement (pas de détection de bâtiment).
- `/trigger tlcp_fouille set 1` confirme la fouille ; `/trigger tlcp_fouille set 2` retire l’accord avant la découverte.
- `/trigger tlcp_journal` lit le carnet partagé, y compris au retour d’absence. Aucune diffusion publique ni attribution de récompense.

Les commandes sont traitées par tick côté serveur ; les retraits précèdent les votes d’un même tick. Deux détenteurs de score distincts ouvrent l’indice. Les scores enregistrent les pseudonymes Minecraft, **pas** des UUID : réserver ce prototype à des comptes authentifiés, sans changement de pseudo lors du test. Le pack n’affecte ni recettes ni inventaires. La réinstallation ne réinitialise pas les scores ; pour annuler complètement, restaurer le monde jetable sauvegardé.

Test manuel groupé (pas encore effectué) : A inscrit le foyer, vote, reconnecte et vote encore sans révéler l’indice ; A retire son accord, B vote seul sans révélation, A revote et ouvre l’indice. C revient, lit le même indice sans vote ; redémarrer puis relire. Aucun test sur monde définitif.

Sources Mojang : [format 48 et changements de chemins dans 1.21](https://feedback.minecraft.net/hc/en-us/articles/27547857163917-Minecraft-Java-Edition-1-21-Tricky-Trials), [correctif 1.21.1](https://www.minecraft.net/en-us/article/minecraft-java-edition-1-21-1). L’intégration réelle et la persistance restent à vérifier.

## Contrôles hors jeu

Depuis la racine : `node campaign/pionniers.mjs` et `node campaign/check-datapack.mjs`. Le contrôle vérifie les tags, les références internes, le format et une liste fermée de commandes et de contextes. Trois cas négatifs simulés sont attendus : référence manquante, tentative d’accorder OP et diffusion du carnet à tous. Ce contrôle n’utilise pas le parseur de commandes de Minecraft.
