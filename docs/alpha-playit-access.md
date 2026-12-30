# Alpha — coopératif local et distant, accès par tunnel Playit

Décision du commanditaire 24 décembre : Sara joue depuis le domicile, les amis à distance ; ils ne doivent pas installer de VPN. Le commanditaire a expressément accepté l'exposition publique du **seul endpoint Minecraft Java** via Playit, protégée par la liste blanche authentifiée. Aucune autre exposition, paiement ou ouverture de routeur approuvée. Cette décision ne s'étend ni aux laboratoires, ni à RCON, ni à l'administration du PC, ni aux autres ports. Le premier lancement de l'alpha locale reste un prérequis.

## Comparaison

| Option | Installation chez les amis | Coût / contrainte | Décision |
|---|---|---|---|
| Playit (preset Minecraft Java) | Aucune, hormis le client du jeu | Gratuit, sans carte, adresse conservée entre sessions, centre sélectionné automatiquement ; endpoint public | Retenu |
| Tailscale Serve | Client et compte individuel | Personnel gratuit jusqu'à 6 utilisateurs ; réseau privé et accès par politique | Alternative plus isolée, non retenue pour la première session |
| Ngrok TCP | Aucune | Offre gratuite nécessite un moyen de paiement vérifié ; adresse TCP attribuée | Non retenu |
| Port box directement | Aucune | Publication publique de l'IP de domicile ; NAT/CGNAT et pare-feu, risque supérieur | Refusé |

Sources officielles : [Playit tarifs](https://playit.gg/pricing), [agent Windows](https://playit.gg/download/windows), [Tailscale offre personnelle](https://tailscale.com/docs/account/manage-plans/free-plans-discounts), [Serve](https://tailscale.com/docs/reference/tailscale-cli/serve), [Ngrok TCP](https://ngrok.com/docs/gateway/endpoints/tcp).

## Architecture et garde d'activation

Alpha 0.3.5 reste sur son volume existant et écoute uniquement `127.0.0.1:25578`. Séparer explicitement le laboratoire sur 25579. Agent Playit installé sur le PC hôte seul, un tunnel preset Minecraft Java vers exactement `127.0.0.1:25578`. Pas d'autre tunnel, PROXY protocol, port RCON, custom TCP/UDP, accès à l'hôte ou port-forward sur la box ; aucune option payante ni publication de l'adresse/jeton dans le dépôt. Les clients utilisent l'adresse Playit privée à communiquer aux joueurs, mais le port lui-même est publiquement joignable. L'adresse difficile à deviner n'est pas un contrôle d'accès. Authentification Minecraft, whitelist exacte, profil sécurisé, zéro OP, port Docker loopback et RCON non publié ; ne jamais désactiver ces protections pour résoudre un problème de connexion. Surveiller latence, scans et stabilité ; couper le tunnel hors session. Aucun service de contrôle distant.

## Mise en route par étapes — uniquement après reprise autorisée

La pause décidée le 24/12 s'applique à toutes les étapes ci-dessous, y compris installation/association de l'agent, démarrage, création du tunnel et connexions. Le clone peut être vérifié et préparé hors jeu comme indiqué dans le [guide de distribution](../delivery/README.md) ; cela n'ouvre aucun accès.

1. Démarrer l'alpha locale livrée : `Jouer-TLC.cmd` à la racine du clone public préparé, ou `Lancer-alpha.cmd` uniquement dans l'ancien paquet hôte 0.3.5 exact déjà extrait. Vérifier les noms exacts Minecraft Java et première connexion autorisée depuis Prism. Réexaminer conteneur, port/whitelist, authentification, profil sécurisé, zéro OP sans modifier les sauvegardes. Refuser si ces gardes ne sont pas effectives.
2. Après ces vérifications locales, installer l'agent officiel Windows et réclamer/associer l'agent au compte gratuit du propriétaire. Ne partager aucun lien de réclamation/jeton. Ne créer aucun tunnel tant que les gardes locales ne sont pas effectivement satisfaites.
3. Dans Playit, sélectionner Minecraft Java gratuit, régler IP locale `127.0.0.1`, port `25578`. Un seul endpoint. Ne pas confondre adresse publique allouée et port local. Vérifier la configuration dans le tableau de bord sans publier d'adresse/secret.
4. Le propriétaire transmet lui-même l'adresse seulement aux joueurs autorisés, qui suivent la [fiche joueur](alpha-player-card-fr.md) et importent le pack client exact public depuis son lien versionné. Tester une connexion externe légitime et un refus d'un joueur non-whitelisté sans simuler l'authentification. Un deuxième joueur réel et un retour/reconnect après arrêt/sauvegarde restent nécessaires. Le port du tunnel ne doit pas servir de preuve IP d'identité ; la whitelist fournit l'autorité de jeu.
5. Arrêter/désactiver le tunnel/agent en fin de session et vérifier accès distant indisponible. Arrêter le serveur via le lanceur, sauvegarder et reprendre le même volume. Si la connexion n'est pas stable, revenir à loopback sans effacer/réinstaller/ouvrir plus largement.

**État** : décision d'architecture validée, installations/compte/tunnel et accès extérieur non observés ; #351 reste ouvert. Aucune donnée narrative, adresse ou compte réel dans le dépôt.
