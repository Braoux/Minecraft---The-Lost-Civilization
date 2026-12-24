# Décision produit — 24 décembre 2026, 14h15 Paris

**22h23 — fabrication campagne :** [lot de transition d’auteur v0.1.2](design/campaign-transition-author-v01.md) ; nouvelle micro-expédition privée cohérente avec les sources d’auteur, une structure NBT de 12 blocs, deux observations liées et aide méthodologique préparées. Révision éditoriale séparée après critique ; aucun nouveau lieu canonique, pose ou essai. Les détails restent privés.


## Directive active — 24 décembre 22h01 : développement produit, pause des essais

Décision du commanditaire : suspendre les essais techniques au profit des autres priorités de développement. La priorité de livraison de lundi 28 décembre reste inchangée. Aucun nouveau banc/essai technique, serveur ou client, qualification de mod, ou investigation dédiée aux tests ne sera lancé jusqu'à nouvelle instruction. Les sources et preuves précédentes sont conservées ; les critères non remplis restent ouverts. La vérification statique minimale et les CI ordinaires du code/documentation publiés ne sont pas un nouveau chantier de qualification. Ne solliciter aucun test joueur pendant cette pause.

| Rang de travail exécutable | Tickets | Livrable concret avant reprise des essais |
|---|---|---|
| P0-LIVRAISON | #346 / #75 / #351 | Préserver alpha privée Core 0.3.5 ; poursuivre le contenu et la préparation d'extensions additives. Préflight et fichiers déjà remis, ne pas réitérer une demande de démarrage ou activer Playit. |
| P0-CAMPAGNE | #354 / #373 / #390 / #56 | Prolonger la première expédition et construire des lots d'auteur privés, cohérents avec le canon déjà établi ; ne pas modifier la sauvegarde livrée ni divulguer de contenu. Distinguer prêts à fabriquer et réellement implantés. |
| P0-PRODUIT | #123 / #120 / #521 | Géographie, reconstruction et coopération : vrais objectifs et choix d'expédition, suivi des matériaux, carnet et continuité après absence. Réutiliser les contrats existants, préparer interfaces/source non activées tant que la preuve réelle manque. |
| P1-PRODUIT | #505 / #514 / #519 / #520 / #517 / #512 | Archéologie active, foyer, bivouacs, centre de contrôle, entraide et vie libre : construire des incréments jouables, articulés avec les arcs et l'ingénierie sans RPG linéaire. |
| En pause technique | #407 / #289 / #290 / #546 / #282 / #32 / #38, autres qualifications | Préserver preuves natives et banc vapeur compilé/verrouillé ; aucun lancement, requalification, test humain ou statut vert artificiel. La conception fonctionnelle des véhicules reste autorisée. |

Le reste du backlog demeure ouvert. Cet ordre est un ordre de travail pendant la pause, non une suppression d'exigences. Les lieux, la carte, les textes d'auteur, énigmes et développements canoniques restent exclusivement privés. Les documents publics n'exposent que contrats, résultats agrégés et éléments factices. Le sous-sol matériel et le réseau de reconstruction s'enrichissent sans remplacement des chunks habités ni réinitialisation de la sauvegarde. Les précédentes directives restent historisées, mais ne déclenchent plus d'essais techniques.



**21h51 — résultat produit :** [preuve native au charbon sur coque 710](../tests/airship-fuel-hull407-native/README.md). Premier vol natif de propulsion au charbon sur coque habitable 710 : 2 charbons insérés par capability après assemblage Sable, accès ports géométrique source+plot, moteurs −32/engrenages +256, deux réseaux 2048 SU/1024 charge, 100 ticks hover puis 16,6499 blocs/160 ticks (2,4842 b/s dernière fenêtre, native fin 2,4696), up0,9848, altitude0,9489, arm0,084, arrêt stable40. Le débrayage n’arrête pas la combustion (1561→863→744 par moteur, inventaire0). Core105/Java21 exact, zéro acteur/net isolé/arrêt/save/Forced vide, source intacte. Chauffage survie, virage, atterrissage, joueur, autonomie et cible 6 b/s non qualifiés. Coques 698/724 intactes. Le [banc statique #709](../tests/airship-survival-prop407-native/README.md) reste distinct. [Point de reprise et prochaines preuves](progress-2026-12-24-2151-airship.md).


**14h15 — réorientation produit après session joueur.** [Véhicules collectifs habitables #120](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/120) devient P0. Grand aéronef/dirigeable habitable en premier (#407), braquage terrestre (#289) et locomotion à bord du train (#290) en parallèle. Le laboratoire unique #546/#282 redevient outil de validation, pas priorité absolue. Les acquis de carte/campagne sont préservés.

## Retours vérifiés dans #546

Le joueur a fait une session 0.1.0 (rapport 34 min 55 s, arrêt propre code0, 10 stocks installés, 9 visités, 10 visites, aucun verdict). Le hub/panneaux/trigger et auto-verdict restent des défauts; accès console pendant l'essai. Les observations et ressentis sont humains et déclaratifs, pas une certification automatique. Le joueur demande de réduire la priorité du laboratoire et choisit #120 collectifs habitables dans le QCM. Référence à [#546](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/546) et [#120](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/120).

- Terrestre #289 : mouvement en ligne droite, volant visuel mais pas de roues qui braquent, trop lent. Corriger le vrai signal puis tuner. Le code de politique et witness #624/#630 est verrouillé; aucun test de steering dynamique prouvé.
- Train #290 : excellent feeling Create, marche à bord en mouvement impossible rapportée (banc 5/6 sans distinction certaine). Positif feeling, négatif locomotion, pas preuve multijoueur. Réserver la priorité à circulation/interaction relative au véhicule sans téléporter artificiellement, garder le wagon Vanilla diagnostic.
- Bateau #294 : excellent, conserver comme étalon. Aérien #407 : biplan bon, dirigeable apprécié mais trop lent ; famille aérienne préférée, premier grand dirigeable habitable à instruire, versions individuelles conservées.
- Espace #339/#558 : autre destination atteinte déclarée avec fusée, pas de retour/habitat collectif prouvé. Vaisseau vivant, libre circulation, oxygène, énergie, maintenance, stock, malles et persistance/transition à qualifier.

## Ordre et acceptation

## Directive active — véhicules collectifs habitables (24 décembre, après session joueur)

| Rang | Ticket | Prochain résultat observable |
|---|---|---|
| P0-00 | #120 | premier voyage collectif sur plateforme/cabine marchable en mouvement, quatre fonctions interchangeables et préparation utile ; [premier scénario factice](design/crew-airship-trial-fr.md), présence/chaîne carburant/retour natif à qualifier |
| P0-01 | #407 | prototype grand dirigeable habitable : [renfort natif](../tests/airship-boost407-native/README.md) 4,49 b/s, +79 % sur même coque ; test joueur, marche, commandes/arrêt/retour sûrs et moteur survie ouverts ; préserver stock698 et biplan |
| P0-02 | #289 | diagnostic/correction du braquage réel, puis vitesse/accélération mesurées |
| P0-03 | #290 | train Create : marche à pied et interactions pendant mouvement sans casser feeling |
| P1-01 | #339 / #558 | vaisseau habitable, vie à bord/oxygène/énergie/conservation interdimensionnelle après fondation collective |
| P1 transversal | #546 / #282 / #32 | lab unique et QA au service des incréments, retour joueur ciblé, hub/rapport/reset, pas d'exhaustivité avant produit |

Le vrai bateau #294 sert de référence de sensations. Les versions individuelles restent. Les 10 stocks réellement joués dans ancienne archive ne qualifient pas les candidats 11/12. Ni la campagne ni ses lieux/secrets ne sont exposés. Clôturer seulement sur critères réels. Cette directive prévaut sur les rangs de la feuille de route historisés ci-dessous.


## État des chantiers laboratoire préservés (non absolus)

- #629 socle local port byte-identique de la preuve 51591648339, exact 11 secure WAITING/clean_stop sans acteur ni READY/journal; Windows offline PS5/7 et transport Linux synthétique explicit+expiry déjà prouvés. #630 ground variant verrouillée. Le paquet 11 verrouillé reste un checkpoint, pas une livraison joueur supplémentaire. Source 12 stocks weather, 27 landing witnesses et archive 11 conservés. Ne réarmer que tests concrets du prochain produit, pas des microtests génériques/boucles de qualification.
- Toute extension doit préserver les sauvegardes. Aucun secret/scénario, aucune dépense, pas de nouveaux droits, pas d'authentification contournée.

## 24 décembre 14h35 Paris — retour à la priorité produit

- P0 #120/#407 : #632 contrat produit et #634 géométrie native du premier dirigeable (649 blocs, pont 7×13, 51 cellules traversables, quatre stations non-assises) intégrés. #636 modèle des rôles volontaires/interchangeables intégré, quatre CI vertes ; aucune autorité jeu ni coopération de quatre personnes qualifiée. #640 est le premier prototype natif verrouillé. [Run 51595720352](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51595720352) : 16 empreintes, 11 tests hors jeu, Java21 (3 classes), serveur fermé acteur0 ; refus setup phase0, pas de vol. Diagnostic ciblé en cours.
- P0 #289 : [A 51594032757](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51594032757) a montré perte de signal aux comparateurs. [B 51594951529](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51594951529) démontre sur neuf relevés du nouveau châssis, après inversion des deux comparateurs, deux roues avant recevant -8/-8 puis +8/+8 ; zéro électrique au neutre mais cache physique et volant non recentrés. #637 source du B intégrée ; #633 remplacée, ticket ouvert. Pas de conduite joueur, de traction ou de vitesse mesurée. Nouvelle lignée produit et retour neutre avant réglage vitesse.
- P0 #290 : #639 prototype 204 blocs, wagon 11×5, allée 9×3, deux conducteurs et commandes Create natifs, deux stockages, sièges optionnels ; 4 tests hors jeu et oracle Java vert. [Run 51595614541](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51595614541) refus TREE_PATH avant expérience réelle ; correction stricte du répertoire classes à préparer. Déplacement/interaction joueur en mouvement à qualifier.
- P1 #339/#558 : #635 R&D Astronautics 0.6 beta, #638 prototype deux compartiments fixes compilé/5 contrôles statiques, intégré sans adoption ni activation du pack. Épreuve O2/CO2/persistance isolée à suivre ; séparation stricte avec déplacement du vaisseau, transfert et équipage.
- Lab P1, pas de nouvelle livraison ni demande utilisateur pour ces travaux. Le test utilisateur du 24 décembre reste séparé, ainsi que les sauvegardes, map et acquis narratifs. Aucun ticket produit déclaré terminé.

