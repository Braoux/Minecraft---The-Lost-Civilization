# Lab Cuisine — option de test séparée

`python3 pack/build_peaceful_lab.py` produit `dist/tlc-lab-peaceful-food.mrpack` : Core + [Farmer’s Delight 1.3.4 pour NeoForge 1.21.1](https://modrinth.com/version/XTVZDOol), épinglé des deux côtés. Aucun JAR, mod de rendu, shader, override de génération ni changement du profil Core. L’archive seule n’a pas été testée en jeu. Voir la [qualification de l’artefact](../docs/peaceful-qualification.md).

**Monde jetable neuf et dédié uniquement.** Ne pas ouvrir un monde existant, un volume Core ni une sauvegarde à conserver. Utiliser une instance cliente et un projet/volume serveur dédiés (par exemple `tlc-lab-cuisine`), garder les sauvegardes originales intactes et vérifier l’identifiant du volume avant tout lancement futur. Les cultures sauvages et certains contenus peuvent se générer dans les **nouveaux chunks** et le mod peut modifier le contenu rencontré dans les villages/coffres. Ne pas traiter des zones déjà générées comme un contrôle fiable ni réutiliser le monde après retrait du mod. Ce profil ne certifie pas une génération inchangée.

## Acceptation future, non exécutée

1. Vérifier le même manifeste client et serveur, sans changer l’instance Core ni ouvrir de monde conservé.
2. En joueur non-opérateur, récolter du riz sur la fixture, installer une marmite sur une source de chaleur et obtenir exactement un `farmersdelight:cooked_rice` à partir d’un riz de la catégorie `c:crops/rice` (prévoir le récipient demandé en jeu). La recette est déclarée dans le JAR : ce test doit vérifier l’usage réel et l’inventaire sans commande, Create ni quête.
3. Vérifier constat des deux joueurs, reconnexion puis redémarrage : résultat et inventaire cohérents dans le seul monde jetable. Consigner séparément les changements en chunks neufs et tout effet sur les villages/coffres, en notant la graine et les versions.

Ne pas publier ce profil comme prêt à jouer ni modifier le profil par défaut sans revue des résultats.
