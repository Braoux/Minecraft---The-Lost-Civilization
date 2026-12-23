# Laboratoire jouable — couverture et protocole

**État (23 décembre 2026) : première station Create en préqualification serveur, artefact de premier essai local livré au commanditaire.** Le [descripteur immuable](releases/core-0.1.0-prequalification.json) identifie le pack et le code éprouvés ; [mode d'emploi](README.md). Le retour par dalle, le clic réel et le lancement Windows restent à constater : statut `experimental`, aucune station `ready-for-test`. [#282](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/282) demande un environnement sans spoilers dans lequel un joueur se connecte, sélectionne une station et peut immédiatement essayer le système, sans construire ni configurer. [#284](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/284) construit le premier hub et la première station Create.

## Catalogue versionné

La [source machine-readable](stations.json) sépare exactement :
- **non disponible** (`not-available`) : le banc ou la mécanique requise manque ;
- **expérimental** (`experimental`) : preuves partielles sur la mécanique, pas encore de station prête ;
- **prêt pour essai** (`ready-for-test`) : fixture, version/commit de release, reset local, smoke positif sur placement / interaction / reset / retour liant explicitement station, profil, commit, chemins et SHA-256 de la fixture et de l'artefact, profil qualifié et protocole approuvé. Il ne reste que l'essai joueur ;
- **validé humainement** (`human-validated`) : essai réel de la même station, commit et SHA-256 exact de fixture / artefact, résultat constaté, nombre de joueurs, référence publique sans spoilers. Un poste à quatre exige quatre participants.

Les preuves historiques des mécaniques (`mechanic_evidence`) **ne sont jamais** une preuve de disponibilité de la station. Le catalogue v0.1.6 couvre 18 stations : 11 expérimentales, 7 indisponibles, zéro prête. Ces nombres se rapportent à cette révision seulement. La durée indicative des protocoles n'est pas une mesure de temps réel. Les protocoles de statut `draft` ne sont pas des consignes à faire exécuter au joueur.

**Qualification ferroviaire intermédiaire :** deux déplacements Vanilla natifs dans des voies miroir (aucun joueur), arrêt stable, remise en état des deux wagonnets à UUID inchangé et refus si un autre corps occupe la voie ([preuve](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51302172964)). Il ne s'agit pas de l'installateur de la station actuelle, d'un train Create ni d'un aller-retour continu. La station rail est expérimentale. Le [préfab exact installé sur serveur](../../tests/reports/rail290-station-native-2026-12-23.md) a ensuite réussi 18,521 blocs de trajet, arrêt, reset administratif même UUID et refus corps étranger. #318 doit encore intégrer hub et reset joueur ; pas de station prête ni de train Create.

Les trois profils restent distincts : Core épinglé, Deep Seas expérimental non activé, Space expérimental non activé. Les profils non qualifiés ne peuvent pas devenir prêts. Aucun monde de campagne, modèle d'archétype canonique ou contenu narratif réel dans le laboratoire.

## Comment ajouter ou promouvoir une station

1. Créer le ticket de mise en jeu et inscrire la station au catalogue. Choisir le profil exact, la mécanique, les preuves historiques et ses dépendances.
2. Préparer environnement, véhicule/mécanisme prêt, instructions en français, retour et reset d'une seule station. Ne pas obliger le joueur à utiliser des commandes admin, construire un véhicule, progresser ou choisir une recette.
3. Épingler une release et sa fixture. Faire passer les tests natifs reproductibles sur la **même station, profil, fixture et version de release**, et épingler leurs SHA-256 et conserver le rapport de smoke (placement, interaction, reset, retour). Un refus vaut échec, un test non lancé reste inconnu. Aucune intervention sur sauvegarde du joueur.
4. Promouvoir la station uniquement quand le profil est qualifié et les préconditions réellement satisfaites. L'action de retour n'est pas une preuve du mode de transport. Les téléportations éventuelles ne peuvent servir qu'au hub du laboratoire, jamais à valider un voyage.
5. Regrouper les essais humains seulement pour les stations prêtes. Chaque station a 3–8 étapes et un résultat observable. Enregistrer un résultat au même artefact ; tout changement pertinent retire la qualification jusqu'au retest. Le profil de campagne reste séparé.
6. Valider le catalogue (`python3 -B tools/validate-playable-lab.py`) et ses régressions (`python3 -B tests/test_playable_lab_catalog.py`). Le validateur refuse les lacunes de déclaration, il ne vérifie pas lui-même qu'un run est réussi : la revue doit ouvrir le rapport et contrôler l'état réel.

## Protocole groupé d'essais humains — à utiliser seulement quand le banc est prêt

Une fois connecté, choisir une station du hub. Avant de commencer, noter le numéro de release, le nombre de clients et la configuration utile (profil rendu / matériel si un problème apparaît). Un opérateur absent n'a pas à valider les postes collectifs ; une session diagnostic en solo ne vaut pas preuve à quatre.

Pour chaque station, suivre le protocole de la version du catalogue (environ cinq minutes indicatives, sans prolonger artificiellement) :
- le mécanisme était-il immédiatement disponible ?
- les contrôles étaient-ils lisibles sans aide technique ?
- le résultat attendu a-t-il été effectivement observé ?
- le retour et le reset permettent-ils de répéter sans modifier une autre station ?

Modèle de retour, sans donnée personnelle obligatoire :

```text
Release :
Station :
Nombre de joueurs :
Résultat : OK / KO / non essayé
Étape / comportement constaté :
Reset et retour : OK / KO / non essayé
Reproduction (si KO) :
Lien rapport / log assaini (facultatif) :
```

Pas de collecte de jetons, d'IP, de sauvegardes personnelles ou de contenu de discussion. En cas de KO, conserver le statut explicite et produire une nouvelle version ciblée ; ne pas demander au joueur de corriger les fichiers. Tester la campagne séparément (#75).
