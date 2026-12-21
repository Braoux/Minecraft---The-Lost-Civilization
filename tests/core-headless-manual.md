# Exécution Core sur un hôte CI, à la demande du propriétaire

**Non exécuté.** Ce brouillon est un démarrage serveur seul, sans ouverture de port ni compte Minecraft. La tâche Actions n’a qu’un déclenchement manuel. Le propriétaire doit lire [l’EULA Minecraft](https://www.minecraft.net/eula), vérifier qu’il peut l’accepter pour ce serveur éphémère, puis cocher lui-même la case lors d’un nouveau lancement sur la révision relue. Par défaut, elle est décochée, et une relance d’un ancien run est refusée. Ne pas déclencher via une automatisation. Si le propriétaire n’accepte pas, rester sur le contrôle des artefacts tiers.

Le dossier de jeu est neuf et temporaire. Aucun volume de monde existant, port hôte, compte, secret, journal brut ni artefact de jeu n’est utilisé ou publié. L’accès sortant du conteneur sert aux téléchargements nécessaires à cette exécution autorisée. Le rapport distingue le signal `Done`, la configuration réseau/accès effectivement lue et la présence des trois fichiers verrouillés. **La présence des JAR ne prouve pas l’initialisation d’un comportement de mod.**

## Suite distincte, non automatisée dans ce brouillon

Le [ticket du rig #24](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/24) et sa [révision de référence #26](https://github.com/Braoux/Minecraft---The-Lost-Civilization/tree/b72958872f0962bed37e4423e67e3b8627013d50) donnent la structure à relire avant tout test en console. Dans un autre hôte CI autorisé et sur un monde jetable, charger la zone et exécuter chaque étape séparément :

1. Dans un monde plat jetable, charger une seule zone de test à coordonnées fixes, sans occupants ni structure, puis exécuter `tlc_lab03:spawn` à ces coordonnées. Vérifier au minimum un moyeu dans le monde, sans remplacer de structure.
2. Appeler seulement ensuite `tlc_lab03:assemble`, au même point, pour le cuboïde confirmé. Utiliser `sable info` pour rechercher indépendamment un seul sous-niveau Sable. Le succès de la commande seul ne suffit pas.
3. Isoler la preuve de mouvement : observer une variation de position après une activation physique motorisée, sans téléportation et sans supposer qu’une rotation de roue fait avancer l’engin.
4. Si nécessaire après un arrêt propre et une relance autorisée, vérifier la persistance dans **ce même monde jetable**. Ne jamais utiliser un monde personnel pour le premier essai.

Pour ces étapes ultérieures seulement, utiliser une console interne au conteneur, ou RCON interne avec secret aléatoire immédiatement masqué et sans port publié. Ne pas poster les journaux bruts. Un essai serveur sans joueur ne valide ni conduite, ni passager, ni rendu, ni performance sur la GTX 1660 Ti.
