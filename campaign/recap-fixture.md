# Carnet commun : banc de jeu fictif
Deux lectures facultatives, aucune modification de l'avancement. Ce banc ne
remplace ni le modèle #12 ni une scène de la campagne. Il montre seulement
comment revenir dans un monde et choisir de lire les **faits déjà partagés**.
Ne pas l'inclure dans un pack distribué ni y mettre des données narratives.

## Essai à blanc (non exécuté dans Minecraft)
Sur un monde Minecraft Java 1.21.1 jetable, installer
`campaign/recap-fixture/` dans `<monde>/datapacks/tlc-recap-fixture`, faire
`reload` depuis la console et contrôler `datapack list enabled`.
Le [format 48](https://www.minecraft.net/fr-fr/article/minecraft-java-edition-1-21)
et les dossiers `function` suivent la version 1.21.

1. Un joueur sans OP rejoint. Aucun message du carnet avant demande.
   `/trigger tlc_recap` affiche seulement l'entrée neutre ; `/trigger tlc_recap
   set 2` répond qu'aucun fait n'a été partagé.
2. Avec un joueur absent, la console simule **une publication indépendante** :
   `data modify storage tlc_recap_fixture:world facts set value {schema:1b,a:1b}`.
   Le banc ne publie rien lui-même et ne sait rien des futurs faits.
3. Le joueur revient : toujours pas de message sans demande ; la commande par
   défaut reste neutre, même après publication. Seule la demande explicite du
   détail affiche « Fait fictif A. », uniquement au demandeur.
4. Redémarrer proprement, répéter les lectures, puis faire demander le détail
   par les deux joueurs : même résultat, aucun changement de donnée de campagne.
   Vérifier aussi qu'un ordre `set 3` ne révèle rien et ne bloque pas la prochaine
   demande valide. Une demande explicite suivie d'une déconnexion avant le tick
   peut être traitée au retour ; ce cas vanilla doit être testé avant de brancher
   du vrai contenu. Aucune diffusion d'un détail sans demande n'est prévue.

Ce banc ne vérifie ni identité, ni parcours, ni commandes de publication, ni
persistance réelle sans cet essai. Les scores du banc servent uniquement à
acheminer une demande ; seul le fait de démonstration relève du stockage du
monde. Jeter ce monde après l'essai plutôt que modifier une sauvegarde réelle.

Contrôle statique : `python3 -B tests/test_recap_fixture.py`. Il vérifie la
fermeture du pack et ses commandes, pas leur exécution par Minecraft.
