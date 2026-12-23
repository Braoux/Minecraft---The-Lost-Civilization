# Première alpha privée — contrat de livraison et d'évolution

État du 23 décembre 2026. Parent : [#346](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/346). Le candidat Core 0.3.5 est distinct du laboratoire et du candidat d'essai #75 (préservé). Cette note ne contient ni le paquet privé, ni donnée du monde, ni contenu de campagne.

## Ce qui a été réellement livré

- Paquet de développement privé de départ, avec manifeste de client, lanceurs démarrage/arrêt/sauvegarde, archive de monde et manifeste de contrôle. Minecraft 1.21.1 / NeoForge 21.1.268, Create 6.0.10, Sable 2.0.6 et Aeronautics Bundled 1.3.3. Aucun JAR tiers redistribué.
- Continuité de lignée contrôlée : 1 469 chunks d'origine présents ; générateur, graine et spawn identiques, sans publication de leurs valeurs. Deux démarrages réels sur copie isolée sans joueur, sauvegarde et arrêt observés ; projection de 49 chunks inchangée. Le contrôle externe final d'arrêt a refusé : **pas de qualification globale du runtime**.
- 58 fichiers source relus octet par octet après normalisation de noms d'archive ; archive de départ sans données de joueurs. Contrôle du ZIP et 25 vérifications hors exécution du lanceur. Revue indépendante, correction de la course au premier démarrage (verrou local, création exclusive de monde et de marqueur).
- Distribution privée effectuée ; pack client seul remis pour préparer les autres PC. Aucun téléchargement public ni nouvelle release de production ; aucun essai Windows, joueur authentifié, coopération ou partie complète encore constaté.
- Restauration du TAR et contrôle des emplacements futurs : [#359](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/359) / [#357](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/357) vérifiés hors jeu sur Linux/Windows. Relais et adaptateur LAN candidats [#353](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/353) / [#356](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/356), aucun listener actif. La prochaine scène [#362](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/362) a été implantée et relue à froid sur un clone distinct, pas sur l'alpha livrée ; [#354](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/354) reste la porte d'intégration additive réelle. Le mécanisme différé #370 a été démontré sur clones distincts (attente, conflit, pose bornée et conservation à froid). Le reçu de sauvegarde locale fermée #372 est une brique inactive avec preuves hors jeu et adaptateur privé candidat ; il ne remplace pas la qualification réelle du PC. #375 compare des propriétés NBT de deux copies fermées ; #376 prépare la chaîne de restauration indépendante, démontrée hors jeu sur une copie de l'archive initiale transformée en TAR synthétique avec un témoin opaque : 59 fichiers et préflight des 3 index, sans autorité de pose. La vraie sauvegarde/restauration du PC reste à vérifier.

## Portes d'acceptation restantes (ordre)

| Porte | Critère positif | Refus / suite |
| --- | --- | --- |
| A. Installation | Démarrage Docker fermé sur le poste, exactitude du Core, comptes autorisés, garde de processus et arrêt propre, puis ouverture loopback sur le **même volume** | Si échec, conserver le volume ; noter l'étape et la cause. Ne pas réimporter le monde ni désactiver les gardes. |
| B. Client | Client Prism avec manifeste exact, connexion authentifiée, survie accessible, reconnexion après arrêt et sauvegarde | Si échec, tenir séparés parité de pack, auth, réseau, lancement et rendu. |
| C. Sauvegarde | Serveur arrêté ; archive, empreinte et relecture valides, restauration dans une cible vide distincte, démarrage fermé restauré et contrôle des états joueur/monde | Ne jamais restaurer par-dessus la source. Une restauration de copie réussie n'autorise pas de remplacement de la partie. |
| D. Coopération | Deux clients autorisés distincts, mêmes versions, connexion simultanée et progression/constructions persistantes après redémarrage | Loopback reste le défaut. Pas de publication Internet, changement de pare-feu, tunnel ou nouveau service automatique. LAN privé distinct à qualifier avant ouverture. |
| E. Expérience | Parcours libre sans indication narrative, découverte et retour possibles, rattrapage d'un absent ; essai humain à l'aveugle | Aucun test de serveur seul ne vaut appréciation du rythme ou de la coopération. Voir #75. |

Regrouper B à E quand les préconditions sont satisfaites et que les joueurs sont disponibles ; permettre le développement parallèle sans exiger une longue session manuelle pour la conception. Les véhicules avancés, le rendu shader et les arcs suivants ne bloquent pas A–C.

## Mises à jour pendant la partie

1. Avant chaque mise à jour, saisir l'identité de version et de lignée attendues, leurs dépendances de pack et la cible précise ; inventaire du dossier de monde à l'arrêt, sauvegarde vérifiée et source intacte. Aucune présomption de compatibilité entre mondes de lignées différentes.
2. Préparer sur une **copie distincte**. Installer les nouveaux éléments de façon additive, sans remplacer de chunks explorés, données de joueur ou constructions ; vérifier qu'une cible est libre et autorisée avant toute implantation. En cas de conflit, abandonner la promotion et adapter le contenu.
3. Démarrer la copie fermée avec le manifeste vérifié, relire les états attendus après arrêt propre, tester les contrôles négatifs (mauvaise lignée, sauvegarde incomplète, conflit de terrain et version non attendue). Faire une répétition de restauration séparée.
4. Promouvoir uniquement si la source est restée à la révision sauvegardée et que les contrôles passent. Dès la reprise de jeu, une copie ancienne n'est plus une sauvegarde à écraser : garder la version précédente et l'archive, sans inverser automatiquement des changements de joueur.
5. Les migrations de schéma, changements de dimensions, mises à jour de mods et changements géographiques doivent chacun avoir un protocole propre. Aucun rechargement à chaud présumé, aucun réemploi du ZIP d'installation sur un volume existant, aucun transvasement de région d'un autre atlas.

Les protections d'archive génériques (#345) et le prototype d'identité de copie ne sont pas à eux seuls une migration Minecraft qualifiée. Une preuve locale hors jeu peut réduire les risques sans faire passer C ou la promotion de contenu. Aucun changement de réseau ni d'infrastructure de joueur n'a été exécuté.
