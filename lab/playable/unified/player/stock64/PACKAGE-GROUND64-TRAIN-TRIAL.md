# TLC — essai privé train habitable et sol 64 RPM

Ce paquet est une **préqualification utilisateur expérimentale**, pas une version de campagne ou une preuve de conduite.

1. Décompresser dans un dossier neuf. Ne jamais remplacer une ancienne installation. L'environnement utilise un volume Docker séparé.
2. Lancer DEMARRER.bat, saisir les 1–4 pseudos Minecraft Java autorisés. Attendre la confirmation de connexion locale. Ne pas fermer la fenêtre.
3. Dans l'instance Prism correspondant au profil joint, serveur local `127.0.0.1:25579`. Aucun accès distant/LAN. Pas de commandes administrateur.
4. Sur le hub, mains vides et clic droit au centre de la dalle ciblée du train ou du sol. Les autres bancs stockés ne font pas partie de cet essai.

**Train (5 min à deux)** : entrer au banc train Create, un conducteur et un passager à pied. Le conducteur utilise la commande native, le passager essaie de marcher et ouvrir le tonneau pendant le déplacement. Le conducteur arrête à une station; tous deux descendent naturellement, reviennent par la dalle de retour. Pour essai solo, utiliser le programme natif stocké sur le conducteur plutôt que tenter de marcher en gardant la commande manuelle. Ranger le programme terminé dans son tonneau; ne pas abandonner le train en mouvement.

**Sol (5 min, un joueur)** : arriver avec inventaire entièrement vide. Un charbon du stock est fourni au joueur, pas de menu de coffre. Sélectionner une case vide pour s'asseoir si nécessaire, allumer le moteur avec le charbon, mains vides pour la conduite. Attendre la montée du moteur; libérer les freins uniquement depuis le siège lorsque la transmission réelle est prête. Essayer de conduire tout droit puis un virage; remettre les freins. La protection de test remet les freins après 20 secondes de libération, perte du siège/opérateur ou limite de zone; ce n'est pas une preuve de bonne distance de freinage. Une fois immobile, essayer la descente native et le retour. Si blocage, arrêter plutôt que forcer une action.

Terminer via ARRETER.bat. Attendre le rapport `rapports/tlc-session-<UUID>.json` et envoyer uniquement ce fichier. Le JSON enregistre les résultats natifs d'entrée/retour des bancs réellement visités (et éventuellement les bancs Create/wagon de base), l'état de fin et des identifiants de session/monde synthétiques. Il **ne mesure ni la vitesse, ni la trajectoire, ni la direction, ni le freinage, ni la marche à bord, ni les interactions du train** ; ces comportements restent à déclarer par le joueur.

Deux questions :
- **Train** : as-tu pu marcher et ouvrir le tonneau pendant que quelqu'un d'autre conduisait ?
- **Sol** : direction fonctionnelle, vitesse suffisante, freinage et descente possibles ?

Ne jamais envoyer les logs privés. Si lancement/arrêt refuse sans rapport, envoyer une capture du message d'erreur, conserver la nouvelle carte, ne pas effacer de volume ni modifier une sauvegarde précédente.
