# #407 — Commandes de cabine différentielles (banc fermé)

Banc jetable, distinct du précédent dirigeable 692 cellules et du pack joueur. Coque stock de 698 cellules, mêmes mods Core et contrôles natifs. Deux leviers de cabine, deux fréquences Create indépendantes, deux inverseurs et deux embrayages : les deux leviers en marche poussent dans l'axe ; un seul sélectionne la propulsion différentielle ; tous deux coupés arrêtent les hélices. Aucune injection d'effort, aucun acteur factice. La charge et les réglages créatifs demeurent ceux du banc, pas une preuve de consommation en survie.

## Reproduction

Sur Linux, Java 21 et copie d'une installation Core exacte (105 fichiers épinglés), sans sauvegarde joueur :

```sh
python -B tests/airship-pilot407-native/run_local.py --runtime /CHEMIN/CORE --java-home /CHEMIN/JDK21 --accept-eula
# Modes exclusifs : --precision (impulsions 12 ticks), --boarding (quai et depart), --ready (stock a l arret/cold).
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

## Mode expérimental de précision — 24 décembre 19h25 Paris

Même coque, contrôle et géométrie, sans refaire un trajet complet. Argument optionnel `--precision` : deux impulsions stock de 12 ticks (0,6 s nominal à 20 TPS), mesure du lacet à la coupure puis après arrêt complet ; aucune interaction joueur. Critères fixés avant essai à ±3–12° finaux et cutoff ±3°, mêmes limites géographiques, altitude, roulis et stabilité. Le mode normal de la PR #693 reste indépendant.

Premier essai : coupure gauche −0,4107°, RPM0 au tick20 mais raw−11,4353 et force effective +3,9175. À faible vitesse l'hélice encore en décélération produit effectivement de la poussée contrairement à la coupure en croisière. Correction exclusivement précision : force résiduelle bornée par raw mesuré et enveloppe stock individuelle ; cinétique déjà zéro à dt20, rotor inactif/raw/force <0,05 à dt80 et pendant les 40 ticks stables, mêmes critères physiques d'arrêt. Le mode normal conserve son seuil de force <0,05 dès dt20.

**PASS réel `TLC_AIRPILOT_LOCAL_PRECISION_PASS`**, Java21/Core exact, zéro joueur :

| Impulsion | À la coupure | À l'arrêt |
|---|---:|---:|
| gauche 12 ticks | −0,4107° | −8,7720° |
| droite 12 ticks | +0,3761° | +8,6767° |

Deux arrêts stables, source intacte, Forced vide, serveur sauvegardé/arrêt propre. Comparativement aux ~30° de la commande continue, une courte impulsion constitue une commande plus fine **dans ce banc**. Cela n'établit pas le confort d'usage, la tenue d'un cap au degré près, ni une borne de lacet maximal durant le coast. Il reste à concevoir une interface de bord accessible (le protocole automatisé actionne les leviers natifs, pas un vrai joueur), à tester la prise de poste et la sécurité d'un trajet joueur.

Durcissement parseur indépendant : décompte des familles de marqueurs, lignes intégrales, interdiction de mélanger les modes ou d'ajouter un refus, réanalyse du log final après arrêt propre. Dix tests parseur synthétiques, distincts des tests réels.

## Quai et accès à la cabine — option `--boarding` (24 décembre, 19h37 Paris)

Même coque de 698 cellules, mêmes liens, moteurs et postes ; aucune modification du profil joueur. L'accès arrière fixe comprend **11 cellules** distinctes du corps Sable (deux marches, plateforme, deux panneaux en français), avec un vide d'une case avant la rambarde arrière. Le plan est un **banc synthétique**, pas une localisation de campagne. La géométrie se vérifie dans le monde source puis sur le corps assemblé resté aligné au quai : formes collision Vanilla réelles, enveloppe debout de 0,6 × 1,8, segments à enveloppe conservatrice, saut géométrique nominal au-dessus de la case vide, descente dans la cabine, parcours du couloir, retour géométrique, accès par rayon d'outline ≤3,5 aux deux commandes de propulsion, deux commandes de chauffage et quatre postes d'activité. Aucun acteur ni test de mouvement humain créé. Ce chemin est un modèle géométrique, pas une preuve de saut, marche, interaction ou comportement client.

V1 latérale : la géométrie source et assemblée passait ; un contrôle de départ a refusé en phase de remplissage près de la nacelle. V2 : quai arrière centré, séparé du volume des nacelles. Le test vérifie l'écart de pose source/assemblée ≤0,005 sur huit coins de coque. Pour le départ, projection de **chaque voxel occupé entier**, plus conservatrice que les formes physiques clamped de Sable, comparée aux voxels du quai fixe à chaque tick (tolérance numérique ≤0,0001). Contrôles de base finie, identité, état des blocs, deux panneaux et propreté de l'arrêt. Ce contrôle par tick n'est pas une garantie de balayage inter-tick.

**PASS réel `TLC_AIRBOARD_LOCAL_PROOF_PASS`**, Java21/Core exact, zéro joueur : géométrie source et mapped, quatre commandes et quatre postes visibles, alignement maximal 0,000020 bloc (limite 0,005), envol vertical de 4,0132 blocs au second essai strict (4,0267 au premier), 544 contrôles de dégagement pour chaque réussite, hover 100 ticks, quai et panneaux intacts, Forced vide et source runtime intacte. Premier départ uniquement ; pas de retour horizontal, trajet à quatre, embarquement réellement joué, confort, changement de rôle ou altération de l'alpha. Le prochain incrément est une station préassemblée au repos prête à intégrer au laboratoire commun, puis un protocole joueur. Le mode normal et le mode précision sont distincts et ne peuvent pas être mélangés.

Quatorze tests parseurs synthétiques vérifient les trois modes, bornes, présence et ordre des preuves, rejet d'un échec ou de marqueurs étrangers/malformés et relecture post-arrêt. Les tests de parseur ne sont pas des tests de Minecraft. Revue indépendante sur la géométrie et les limites physiques.

## Stock préparé à l'arrêt et reprise froide — option `--ready`, 24 décembre 19h45 Paris

Deux véritables processus distincts Core exact / Java21, toujours isolés et sans acteur : seed **préassemblé au repos**, copie byte-à-byte du monde propre (exclusion du seul `session.lock` racine, pas d'écrasement ni d'import dans un autre monde), puis démarrage froid sans réensemencer ni écrire les 11 cellules du quai. Les deux moteurs créatifs du laboratoire sont configurés à 256, les deux boutons stock de chauffe préréglés à 91; les commandes de propulsion, chauffe, toit/amarrage restent OFF. Deux hélices réellement inactives (rotation/RPM/raw/force/airflow zéro), connecteur roof rétracté, gaz/portance nuls, 40 ticks stables, règles de monde assertées à froid sans réécriture, même configuration réelle en lecture. Les valeurs sont des réglages de banc, pas un design de consommation en survie. La quittance privée UUID/slot/knob est canonique, comparée aux deux traces et à la même identité native, jamais publiée. Aucune commande de jeu à administrer au joueur, mais aucun acteur ne s'est réellement embarqué.

**PASS `TLC_AIRREADY_LOCAL_PROOF_PASS`**, session 46092 : source et clone préservés, seed/cold exacts, même corps et slot, mêmes 698 cellules et 11 cellules du quai, deux panneaux, quatre contrôles et quatre postes d'activité, écart maximal d'alignement 0,000020 seed / 0,000029 cold, 40 ticks stables de chaque côté, arrêt propre et Forced vide. Source du monde fermée intacte après l'essai clone. Première tentative : seed et cold produisaient leurs marqueurs natifs mais le parseur n'admettait pas la phase `cold`, donc le wrapper refusait ; résultat inconclusif à cette étape. Correction parseur et durcissement des contrôles prêt-à-l'arrêt (leviers OFF, hélices inactives, règles froid sans réécriture, knob canonique confronté à quittance et traces). Vingt tests de parseur/inventaire synthétiques séparés, revue indépendante. Pas de nouveau profil joueur distribué et aucun changement de l'alpha. La prochaine intégration doit générer la station dans la **même sauvegarde** du laboratoire, enregistrer le corps supplémentaire via le registre Sable commun et préserver tous les autres stocks ; ne pas concaténer ces fichiers monde ni traiter ce banc comme un lab multijoueur qualifié.
