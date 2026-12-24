# Reprise produit — 24 décembre 21h51 Paris (#407/#120)

- [Boost 724 #707](../tests/airship-boost407-native/README.md) : même coque, passage de 2,50 à 4,49 b/s (+79 %), arrêt natif, cible6 non atteinte. Quatre moteurs créatifs, pas une preuve de survie.
- [Banc fixe survie #709](../tests/airship-survival-prop407-native/README.md) : 2 réseaux, 256 RPM, 2048/1024 SU, coupures 56 ticks, reprise/épuisement de 2 vrais charbons. Source inactive, 4 tests hors jeu, CI51664522743 verte.
- [Coque 710 #710 fusionnée](../tests/airship-fuel-hull407-native/README.md) : Premier vol natif de propulsion au charbon sur coque habitable 710 : 2 charbons insérés par capability après assemblage Sable, accès ports géométrique source+plot, moteurs −32/engrenages +256, deux réseaux 2048 SU/1024 charge, 100 ticks hover puis 16,6499 blocs/160 ticks (2,4842 b/s dernière fenêtre, native fin 2,4696), up0,9848, altitude0,9489, arm0,084, arrêt stable40. Le débrayage n’arrête pas la combustion (1561→863→744 par moteur, inventaire0). Core105/Java21 exact, zéro acteur/net isolé/arrêt/save/Forced vide, source intacte. Chauffage survie, virage, atterrissage, joueur, autonomie et cible 6 b/s non qualifiés. Coques 698/724 intactes. Quatre classes Java, 4 tests purs et CI 51664870685 verte.
- [Scénario d’équipage factice](design/crew-airship-trial-fr.md) : quatre postes complémentaires, aucun canon/publication joueur. #708 présence verrouillée fusionnée (quatre CI vertes après séparation source set Sable), tracking Sable client non preuve indépendante de contact, jamais de crédit de rôle.

- [Audit exact énergie et chauffe](design/airship-survival-lift-audit.md) : le brûleur réglable ne consomme aucune ressource en fonctionnement, le moteur portable brûle jusqu’à épuisement même débrayé ; préparer la portance avant de charger le moteur. Vent vapeur Create + chaudière réellement alimentée = piste à qualifier sur banc fini avant intégration, pas un résultat natif.

## Prochains pas, dans l’ordre

1. Ne pas remplacer le stock698/schéma7 ni la preuve 724. Garde physique et carburant de la nouvelle coque validés indépendamment, mais pas de retour/atterrissage ni de vol joueur. La commande de secours doit rester disponible sans rôle.
2. Tirer parti de la propulsion au charbon : alimentation **après** préparation de la portance ou arrêt moteur réel (débrayer ne suspend pas la combustion), réserve de charbon à bord et accès de ravitaillement réel. Qualifier une chauffe réellement alimentée et un profil retour/arrêt sûr, sans étendre les tests répétitifs. Préparer l’essai court de marche, commandes et interactions à bord dès accès sécurisé.
3. Après preuve des moteurs simples : renfort à quatre moteurs n’est pas encore un succès survie. Réévaluer masse, trim, accès et architecture énergie avant de l’intégrer. Cible 6 b/s toujours ouverte ; ne pas multiplier les moteurs à l’aveugle.
4. Alpha lundi #346/#75/#351 indépendante : fichiers et préflight remis, première connexion hôte et coop distante encore à observer. Playit seul endpoint approuvé ; pas de nouveau déploiement ni d’assouplissement.

Aucun contenu privé/canon, sauvegarde jouée, compte, journal brut ou mod tiers livré.
