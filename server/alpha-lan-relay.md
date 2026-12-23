# Alpha — prototype de relais LAN éphémère, non activé

Parent [#351](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/351), incrément [#353](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/353). La première alpha privée conserve le serveur Docker sur 127.0.0.1:25578. Le candidat de relais évite de recréer le conteneur ou de modifier son volume pour un premier essai local à plusieurs.

**Aucun point d'entrée de lancement ni listener dans ce module.** Une Snapshot construite par un test n'est pas une preuve indépendante de l'état réel du PC. Ne pas importer ce module pour exposer le jeu sans l'adaptateur et les portes ci-dessous.

## Choix candidat

- Frontend TCP éphémère, explicitement démarré par l'opérateur, sur une adresse IPv4 RFC1918 précise de l'interface physique active et port 25579 uniquement ; aucun IPv6, wildcard, interface VPN/WSL/Docker virtuelle, guest, profil public ou routage partagé/ambigu. Backend fixe 127.0.0.1:25578.
- 1 à 3 pairs admissibles, IPv4 exactes du sous-réseau contrôlé, excluant IP hôte, passerelle, adresses réseau/broadcast. Une IP n'est pas une identité : DHCP et usurpation locale demeurent possibles. Online-mode, whitelist exacte et zéro OP restent les contrôles d'identité ; le relais n'expose jamais RCON, ni d'autre port.
- Le serveur voit les clients relayés depuis loopback : ne pas considérer ses journaux IP ou bannissements IP comme preuve d'identité ou contrôle de pair. Les limites réseau sont appliquées dans le relais. Pare-feu Windows laissé actif, aucune règle modifiée automatiquement, aucun NAT/UPnP, nouveau tunnel ou service externe.

## Ce que le prototype teste

- Contrat strict des adresses, réseaux, profil, interface/route/firewall/loopback et identité de contexte ; invalidation irrévocable en cas de divergence ou preuve périmée (5 s, temps monotone).
- Admissions : IP pair exacte, 8 connexions globales et 3 par pair, délai de 0,1 s entre admissions d'un même pair, fermeture/refus avant backend si IP non admise. Nouvelle vérification avant et après connexion au backend fixe, avant tout transfert. Une course avec un acteur externe reste possible ; aucune garantie atomique entre Docker et le socket.
- Transfert bidirectionnel sur sockets connectées, tampons bornés 64 Kio par direction, demi-fermeture après vidage, délai d'inactivité 120 s et limite de 12 h, arrêt sur invalidation avec attente de sélection d'au plus 250 ms hors opération externe. Limites non assimilées à mesurer les performances du jeu.
- 20 tests locaux, dont sockets appariées natives sans listener LAN, gros transfert avec contre-pression, flux dans les deux sens et arrêt. Revue indépendante GO de la révision exacte. Aucune connexion Minecraft, Windows hôte, Docker ou réseau LAN constatée.

## Portes qui précèdent tout lancement

1. Démarrage fermé et première connexion locale réels de la même alpha (#346). Le lanceur contrôlé doit constater le conteneur exact, image et volume, release, garde Java, mode authentifié, liste blanche, zéro OP et absence de port RCON publié. Un changement de roster a son action distincte #352 sur copie, non distribuée.
2. Adaptateur Windows indépendant : observer adresse/prefixe/passerelle, index d'interface, profil, interface physique active et routes, refus de VPN/ICS/réseaux ambigus et pare-feu effectif actif. Preuve locale monotone fraîche, ni cache ni valeur saisie comme preuve ; aucun changement de pare-feu automatique. Si blocage ou popup, refuser une ouverture large et conserver loopback. Réseau opérateur privé explicitement choisi.
3. Listener AF_INET, exact host:25579, SO_EXCLUSIVEADDRUSE sous Windows, aucun SO_REUSEADDR ; confirmer le socket lié, refuser si la configuration change. Pool fixe et file de sockets en attente bornée **avant** de lancer un traitement (au plus 8 simultanés), refuser pair non autorisé avant travail externe, limiter temps de re-vérification et timeout de connexion. Ne laisser aucun travailleur bloqué indéfiniment.
4. Superviseur indépendant : revalider périodiquement identité du conteneur, port, liste d'accès et profil/réseau réels ; produire Snapshot fraîche ; toute erreur, délai ou changement ferme le listener et les sessions, sans relance automatique. Tester changement d'IP/roster/arrêt de serveur et refus d'un pair non autorisé. L'identité et attribution Java restent authentifiées.
5. Validation réseau réelle sur PC autorisés : jeu local puis deux clients authentifiés, refus d'accès non autorisé, retour loopback après fermeture du relais, sauvegarde et reprise identique. Pour un hébergement durable ou distant, réévaluer séparément le binding LAN Docker ou une infrastructure privée ; aucune exposition publique n'est présumée autorisée.

Sources techniques : [Docker port publishing](https://docs.docker.com/engine/network/port-publishing/), [Docker Desktop networking](https://docs.docker.com/desktop/features/networking/), [pare-feu Windows](https://learn.microsoft.com/windows/security/operating-system-security/network-security/windows-firewall/configure-with-command-line).
