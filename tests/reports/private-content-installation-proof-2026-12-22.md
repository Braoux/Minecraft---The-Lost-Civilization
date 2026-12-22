# Maquette d'auteur privée indépendante — preuve d'installation #198

Le lot #191 compile des composants neutres à partir de contenu privé ; #198 prépare une maquette locale non canonique. Le dépôt ne contient ni le contenu, ni le pack, ni les coordonnées, ni les commandes de pose du banc. Le résultat suivant est un rapport agrégé de l'environnement cloud isolé, **pas** un essai d'expérience, une migration du monde de campagne ou une livraison.

| Contrôle | Résultat observé |
|---|---|
| Reproductibilité | Deux ZIP d'auteur de mêmes octets, v0.1 préservée, v0.2 créée exclusivement. Cinq tests statiques. |
| Hôte | Minecraft 1.21.1 / NeoForge 21.1.268 et trois artefacts Core exactement épinglés ; monde plat neuf jetable, démarrages isolés, loopback, liste d'accès vide, aucun client. |
| Obstacle tardif | Entrée documentée revient 0 ; 900/900 prédicats dont obstacle injecté et halo dans la fenêtre contrôlée, aucune mutation prévue n'est observée. |
| Pose | Retour 1, **900/900 prédicats** vérifiés indépendamment, 146 écritures prévues. Dix contenus sérialisés et métadonnées/témoins vérifiés par décodage de la sauvegarde, sans affichage. |
| Rejeu | Retour 0 ; 900/900 prédicats et dix contenus inchangés. |
| Réouverture | Deuxième processus après arrêt propre, sans appeler l'entrée de pose ; 900/900 prédicats et dix contenus relus. Deux sorties propres. |

Tentatives précédentes : un problème de copie avant lancement, un présupposé erroné d'altitude en monde plat entraînant un refus, et une comparaison trop stricte de représentation brute du texte sérialisé. L'essai final vérifie indépendamment le contenu textuel logique exact et les métadonnées, ainsi que les états déclarés ; il ne se contente pas du retour de fonction. Les journaux bruts transitoires n'ont pas été conservés pour éviter divulgation ; le script, l'archive et le rapport agrégé sont conservés en privé. Revue indépendante du code et de cohérence des résultats, sans relancer le serveur.

Limites : contrôles locaux bornés, pas de garantie de l'état hors fenêtre, pas de test client, rendu, occlusion, geste humain, synchronisation, temps ou qualité narrative. Aucun partage/recap automatisé ni récompense ne sont activés. Aucun candidat de campagne, sauvegarde jouée ni #75 n'est utilisé ou promu. Ne pas traiter les fonctions internes de datapack comme une frontière d'autorité. Le prochain lot doit relier le contenu à une expérience volontaire et vérifier la compréhension humaine indépendamment de la preuve serveur.
