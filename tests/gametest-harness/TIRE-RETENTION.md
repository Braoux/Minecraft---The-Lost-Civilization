# Banc de rétention des pneus (expérimental)

`-PtlcTireProbe=true` compile la dalle et l’oracle opt-in, absents du build par défaut. La vérification ABI distincte lit uniquement les binaires Core épinglés et en vérifie les empreintes ; aucun JAR tiers n’est embarqué ou publié. Aucun jeu lancé dans cette PR.

`originalTiresSurviveAssembly` place le motif de sept blocs sur une dalle synthétique, monte sans joueur quatre pneus `offroad:tire` portant le composant officiel `TIRE`, copie l’état de chaque ItemStack, assemble avec Sable et contrôle au tick 10 le même UUID/plot, les quatre montures relocalisées, leurs orientations et les mêmes piles/composants. Il exige un moteur relocalisé et éteint. Les méthodes externes sont publiques et leurs signatures sont contrôlées par l’ABI du Core ; le GameTest échoue si ID, composant, type exact ou méthode diffèrent.

Le test de conservation de pneus attend un vrai GameTest autorisé dans un monde **jetable** comme décrit dans [CORE-STAGING.md](CORE-STAGING.md), sans exécuter un autre monde de jeu réutilisable. Ne pas déduire une simulation ou une découverte correcte du seul build. Ici : pas de charbon, RPM, direction, déplacement, joueur ni passager. Consulter [la suite traction](ASSEMBLED-RIG-PROTOCOL.md).
