# Premier vol spatial à quatre : conception de jeu

Réf. [#56](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/56). Exigence de produit, non implémentée. Aucun emplacement, événement de campagne ou élément canonique dans cette note.

## Quatre personnes, quatre décisions

Le premier vaisseau pilotable doit effectuer un trajet joué, de l’embarquement à la mise en orbite puis au retour ou à l’amarrage. Pas de menu de destination tenant lieu de vol. Quatre joueurs distincts physiquement embarqués et actifs sont nécessaires. Jusqu’à trois, le vaisseau reste au sol ou en exercice ; le reste de Minecraft et de la campagne accessible ne dépend pas de cet équipage. Permuter les rôles entre deux vols, pas cumuler deux postes de contrôle.

| Poste | Décisions de jeu | Dépendance aux autres |
|---|---|---|
| Pilotage | Orienter le vaisseau, suivre une trajectoire affichée et aligner la cabine à l’arrivée. | Le plan vient de la navigation ; le régime de déplacement disponible dépend des systèmes. |
| Navigation | Lire la carte du jeu, choisir entre plusieurs fenêtres et adapter le plan à la réserve disponible. | Les mesures du pilote et les limites annoncées par les systèmes changent les options. |
| Systèmes | Répartir l’énergie entre propulseurs, refroidissement et instruments, et isoler une panne du simulateur. | Prioriser selon le plan, les demandes de manœuvre et les marges de sécurité de l’équipage. |
| Opérations de bord | Stabiliser cargaison et cabine, vérifier les points de contrôle de l’équipage, préparer les attaches en approche et décider d’une mise en sécurité. | Une cabine non prête bloque la phase ; les attaches exigent l’alignement du pilote et la puissance fournie par les systèmes. |

Exemple de jeu, sans contenu de campagne : le pilote doit tenir une fenêtre d’alignement ; la navigation décide s’il est plus prudent de retenter ; les systèmes arbitrent entre refroidissement et puissance ; les opérations reprennent une attache qui vient de décrocher. Les fenêtres sont lisibles et répétables ; pas besoin de quatre clics à la même seconde. Donner à chaque poste un entraînement au sol et des retours visuels et textuels.

## Règles à vérifier

- Serveur seul juge des postes et de la progression. Identité reliée à un siège sur ce vaisseau, dans la même session, commandes propres au poste, pas de double affectation, de second clic ouvrant deux transitions ni de validation rejouée après changement de rôle. Les étapes requièrent des actions et un état de jeu, pas quatre clics sur « prêt ».
- Séquence générique : préparation → départ → transit piloté → approche → arrivée sûre. Sans quatre postes actifs, aucun départ ni avancement normal. Une déconnexion en vol suspend la progression et déclenche une tenue ou un retour sûr ; reconnexion explicite au dernier point sûr, sans perte, duplication ni deuxième vaisseau. Une réservation arrivée ne déplace ni passager non concerné ni autre joueur.
- Automatiser d’abord le contrat sur quatre identités factices : 3/4, rôle doublé, commande répétée, départ à quatre, perte d’un poste, reprise, abandon et retour idempotent. Aucun de ces tests ne prouve le vol. Plus tard : quatre clients compatibles, cabine qui reste à bord, vraie interaction de chaque poste, chargement de dimension, reprise après déconnexion et absence de perte d’inventaire. Aucun test matériel à réclamer pour écrire l’ouverture de campagne.

## Pistes documentaires, aucune adoption

- [Kerbal Space Program](https://kerbalspaceprogram.com/) inspire la préparation, les manœuvres et le retour ; [Artemis](https://store.steampowered.com/app/247350/Artemis_Spaceship_Bridge_Simulator/) inspire les informations et responsabilités différentes selon le poste. Réutiliser les principes, pas les personnages, contenus ni systèmes réels.
- **[Create Cosmonautics 26.12.310](https://modrinth.com/mod/create-cosmonatics/version/ra9FEsE4)** : premier candidat si la campagne arrive à une étape qui exige un vaisseau construit et piloté. L’éditeur publie une version NeoForge 1.21.1 client/serveur et [décrit orbite et intégration Create Aeronautics/Sable](https://www.curseforge.com/minecraft/mc-mods/create-cosmonautics). Les dépendances exactes, contraintes avec Core, performances et quatre joueurs ne sont pas qualifiés. Version verrouillée à l’étude ; ne pas réactiver une version antérieure ni intégrer de scripts chargés de l’extérieur.
- **[Lunar Transit](https://www.curseforge.com/minecraft/mc-mods/ad-astra-lunar-transit) + Ad Astra + AeroPortals** : l’auteur annonce le transfert de constructions Sable et de voyageurs embarqués. Solution de repli pour une transition de dimension, pas une preuve de pilotage sur tout le trajet. [Détails et alternatives](../qa/space-feasibility.md).
- Aucun mod repéré ne démontre à lui seul ces quatre postes contraignants. Conserver un contrat d’équipage TLC indépendant du fournisseur. Prototyper les postes avec une cabine et des données fictives, sans dépendance spatiale, lorsqu’ils atteignent le chemin critique. Ne pas retarder la première boucle jouable terrestre pour qualifier une suite orbitale.
