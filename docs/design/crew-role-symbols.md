# #120 / #361 — symboles d'équipage, dessin Vanilla+

Quatre symboles de rôle originaux au format 32 × 32 pixels transparents ont été dessinés hors jeu. L'objectif est la reconnaissance rapide d'une **fonction** sans avoir à relire une longue page, lorsque le pupitre propriétaire et l'accès réel seront qualifiés. Les dessins sont des repères graphiques facultatifs : pilotage (poignées), machines (couplage denté), navigation (cadran et aiguille) et opérations (caisse sanglée). Ils ne sont ni l'interface d'un autre jeu ni une copie d'une texture Minecraft ou de mod.

![Planche des quatre symboles d’auteur](crew-role-symbols-preview.png)

Le [générateur d'auteur](../../tools/build-crew-symbol-assets.py) utilise uniquement des primitives pixel géométriques et valeurs de couleurs explicites, sans image source, police externe pour les textures, modèle tiers, ressource ou données de joueur. Les quatre PNG transparents ont été réellement fabriqués dans un dossier privé. La planche réunit les quatre originaux agrandis sans interpolation, sur un fond de lecture documentaire ; ce n'est pas une capture de Minecraft ni une mesure de lisibilité en jeu.

## Utilisation envisagée

- Conserver le nom textuel du poste, et privilégier la distinction des formes à une distinction uniquement chromatique. Ces symboles ne sont **jamais** indicateur d'occupation ou de disponibilité, « prêt », vert/rouge sécurité, preuve de présence, valeur d'instrument, cap ou permission.
- Le texte et les vrais contrôles existants demeurent indépendants. Aucun clic sur l'icône ne crée, ne transfère ou ne prouve un rôle. Les quatre contributions réelles, droits, présence libre et retour restent les portes distinctes du modèle de rôles.
- Ces propositions peuvent servir à un futur pupitre si l'interface réelle les justifie et les variantes de taille/contraste sont lisibles sur les écrans cibles ; conserver le texte seul si besoin. Aucun HUD omniscient, tracking de personnes, interface de vol ou routage d'événement.
- Aucune adoption de palette de jeu, licence de distribution ou pack de ressources activé ; les assets restent indépendants des shaders et des véritables performances GPU.

**Preuve :** production et inspection visuelle hors jeu des quatre variantes, pas de test, rendu Minecraft, lecture de données, installation, activation, distribution de pack ou modification de sauvegarde.
