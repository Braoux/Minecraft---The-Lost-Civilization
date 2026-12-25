# #120 / #407 — matériel de vie à bord : guides et carnet collectifs

**Matériel source-only.** CrewAirshipBriefing crée les composants natifs de six livres Vanilla 1.21.1 en mémoire, sans poser, donner, monter ou activer quoi que ce soit. Aucun mod/événement/menu ajouté. Le modèle CrewVoyageRoles et le pupitre de rôles restent inchangés. Un livre n'est ni un poste attribué, ni une permission, ni une mesure ou un déclencheur de progression.

## L'expérience dans la cabine

Le livret commun « Vie à bord » présente la coordination à quai, le départ, les annonces courtes, les moments calmes, l'attente, le retour et la reprise avec un ami absent. Chacun prend volontairement sa fiche : pilotage, machines, navigation ou opérations. Les fiches donnent des repères concrets dans la cabine et des décisions qui servent aux trois autres. Elles ne demandent ni commandes administrateur, ni coordonnées, ni lecture de secrets.

Le carnet collectif facultatif est un **vrai livre éditable Vanilla**, préformaté avec quatre pages : objectif, préparation, observations/décisions, retour et résumé pour un absent. C'est l'équipage qui écrit manuellement ce qu'il souhaite partager. Pas de lecture, extraction, transmission, signature automatique, évaluation ou validation par le moteur de campagne. Ne pas inscrire d'informations privées dans ce carnet commun. Il ne remplace ni le carnet personnel de #521 ni le rapport technique du laboratoire.

## Lien avec la géométrie stock7 (non modifiée)

La coque 698 cellules historique possède les deux leviers avant, les commandes de chauffe au plafond, la table de cartographie avant, le pupitre vide, le tonneau et l'établi arrière. Les guides n'inventent donc pas de quatre consoles, radio, jauges, capteurs, stock de carburant, cartes remplies ou actionneurs de mission.

La variante future peut rendre disponible un petit stock documentaire propre, à l'embarquement ou dans le tonneau déjà prévu **si** le propriétaire exact confirme son identité, son accès et son inventaire vide/dédié dans une nouvelle lignée. Proposition de six slots : 0 guide commun, 1 pilotage, 2 machines, 3 navigation, 4 opérations, 5 carnet collectif éditable. Le factory produit exclusivement ces livres unitaires (candidats, aucune attribution), retourne des copies et ne dispose d'aucune API d'inventaire ou de monde. Ne jamais remplir le stock7 historique, écraser un équipement existant, régénérer des livres à chaque clic, créer automatiquement une carte ou octroyer des ressources de survie.

Les livres restent **portatifs** par défaut. Ne pas utiliser automatiquement le pupitre/lectern, même s'il est vide : tourner une page ou poser un livre modifie son état/redstone, et le pupitre est dans la zone des commandes de propulsion. Aucun dégagement, interaction sûre ni isolation redstone à cet endroit n'est établi. Un éventuel pupitre de lecture physique devra être séparément lu et autorisé ; à défaut le stock documentaire au quai suffit. Aucune cellule, recette, sauvegarde ou preuve historique changée.

Le livret rappelle l'absence de qualification de l'autonomie de survie des moteurs créatifs et de chauffe abstraite de la coque historique. Il ne prescrit pas un envol ou une descente non sécurisés. Une éventuelle commande de secours doit rester indépendante des postes ; le guide ne présume pas qu’elle existe. Les choix réels de route et les relevés restent liés à des observables futurs, pas à une validation par livre.

## Vérification limitée

Source native utilisant WrittenBookContent, WritableBookContent et DataComponents Vanilla (titres/auteur/pages littérales déjà résolues, aucun sélecteur, lien, commande, texte auteur secret ni données joueur). Les livres écrits et le carnet éditable sont de vrais types d'objets Minecraft, pas une simulation de GUI. Compilation Java21.0.13.1 contre ABI Core 1.21.1/NeoForge et l'enum Role existante réussie. Aucun objet créé dans un jeu, aucune lecture de livre/client, aucune pose, aucun test de comportement, serveur ou qualification de présence/vol.

Incrément complémentaire : [plan propriétaire de stock documentaire](CREW-AIRSHIP-BRIEFING-STOCK.md), un tonneau Vanilla exact doit être désigné indépendamment, déjà chargé, vide et sans loot à générer ; le plan ne conserve aucun ItemStack mutable et fournit des candidats indépendants. Aucun remplissage ni installation n'est exécuté, aucune absence d'occupation passée ou autorité de poser ne se déduit de la lecture courante. Le stock historique n'est pas une cible.
