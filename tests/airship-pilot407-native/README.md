# #407 — Commandes de cabine différentielles (banc fermé)

Banc jetable, distinct du précédent dirigeable 692 cellules et du pack joueur. Coque stock de 698 cellules, mêmes mods Core et contrôles natifs. Deux leviers de cabine, deux fréquences Create indépendantes, deux inverseurs et deux embrayages : les deux leviers en marche poussent dans l'axe ; un seul sélectionne la propulsion différentielle ; tous deux coupés arrêtent les hélices. Aucune injection d'effort, aucun acteur factice. La charge et les réglages créatifs demeurent ceux du banc, pas une preuve de consommation en survie.

## Reproduction

Sur Linux, Java 21 et copie d'une installation Core exacte (105 fichiers épinglés), sans sauvegarde joueur :

```sh
python -B tests/airship-pilot407-native/run_local.py --runtime /CHEMIN/CORE --java-home /CHEMIN/JDK21 --accept-eula
(cd tests/airship-pilot407-native && python -B -m unittest -v test_parser)
```

Lanceur : namespace réseau isolé, loopback seul, aucune route externe, liste blanche vide, authentification activée, serveur réel, source vérifiée intacte. Aucune modification du monde d'origine ; seul un monde plat jetable reçoit le témoin. En cas de refus, conserver le diagnostic local, ne pas publier les logs bruts. Le code de test n'est jamais livré comme mod joueur, ni activé dans le Core.

## Critères et limites

- Deux paires de fréquences stock vérifiées avant/après assemblage ; signal émetteur/récepteur, état redstone, torche et embrayage concordants ; source silencieuse au repos.
- Démarrage des comportements différés par le cycle natif save/load **avant** le premier tick du bloc neuf ; uniquement mode `Transmitter` conforme au bloc, jamais de signal injecté. Réglage des fréquences par l'API native après 40 ticks.
- Vol stationnaire 100 ticks, trajet symétrique 160 ticks (16–32 blocs, 2–4 blocs/s), deux virages distincts de sens opposé (au moins 10°), arrêt mesuré entre les manoeuvres et en fin d'essai, contrôles d'altitude, de roulis, de vitesse angulaire et de limites de la coque.
- Nettoyage des chunks appartenant au banc, arrêt et sauvegarde réels, zéro joueur.
- Ce banc ne valide ni une interaction de joueur, ni le confort de contrôle, le retour au quai, l'atterrissage, la cible de croisière 6 blocs/s, le carburant, la coopération ou la marche à bord. Le résultat distinct du banc à quai de 692 cellules n'est pas transférable automatiquement à la variante de 698 cellules.

## Résultat

**PASS, 24 décembre 19h19 Paris, Linux/Java 21**, exécution native isolée `TLC_AIRPILOT_LOCAL_PROOF_PASS` :

| Étape | Mesure réelle |
|---|---|
| Assemblage, veille, hover | 698 cellules, 2 commandes, 2 récepteurs à zéro, hover 100 ticks |
| Translation symétrique | 16,8842 blocs / 160 ticks, 2,1105 blocs/s, alignement 0,9999 |
| Arrêt après ligne droite | 40 ticks consécutifs dans les limites, 2 embrayages à l'arrêt |
| Propulseur gauche seul | virage −10,4095°, puis arrêt −30,0920° relatif |
| Propulseur droit seul | virage +10,2405°, puis arrêt +29,8787° relatif |
| Fin | arrêt propre, Forced vide, source exacte intacte, aucun acteur |

Échecs conservés dans le journal : installation différée de lien (deux essais), raw rotor à dt20 malgré RPM/force nuls (deux essais reproduits), puis accélération résiduelle pendant propagation redstone sur le virage unilatéral (un essai). Audit exact du comportement d'hélice : vitesse cinétique nulle ne signifie pas rotation résiduelle nulle ; traitement natif interpolé à 0,15 par tick. La correction distingue les deux grandeurs, borne la décroissance séparément pour chaque rotor (maximum deux ticks de propagation), exige zéro cinétique et force mesurée <0,05 dès dt20, puis rotor inactif et raw <0,05 à dt80 et durant les 40 ticks stables. Aucun relâchement des critères de vitesse du corps, roulis, altitude, durée ou stabilité. Les classes sources inspectées sont byte-identiques aux entrées des JAR exacts ; revue indépendante GO sur la distinction stop/rotor. Les cinq tests du parseur, distincts, sont purement synthétiques.

La variante est candidate au futur laboratoire, **pas** un mod joueur ni une preuve humaine : aucun acteur, aucune interaction client, pas de qualification du vol complet ni du confort de marche à bord. La forte inertie de lacet (≈30° finaux pour 10° à la coupure) nécessite une commande progressive et un protocole joueur. Le seuil 6 blocs/s reste ouvert. Le #407 n'est pas clos.
