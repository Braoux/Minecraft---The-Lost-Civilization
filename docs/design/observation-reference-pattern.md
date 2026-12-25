# #514 / #505 — Repère libre pour refaire une observation

**Candidat d'aménagement Vanilla 0.1.0, source-only, facultatif et non canonique.** La comparaison #514 existante confronte deux phases effectivement partagées au moyen du carnet autorisé ; le banc neutre de huit blocs porte déjà les postes et le consentement. Les matériaux d'auteur ont aussi leurs plateaux privés. Ce plan n'est ni un troisième poste, ni une nouvelle table, instrument, dispositif de variation, déclencheur, fixture de laboratoire, autre journal ou énigme. Il sert à une action plutôt banale de méthode : garder le même point de référence quand on revient voir un objet choisi soi-même.

## Geste matériel

Construire un petit repère en L sur un sol stable et libre **dans un espace où l'on est autorisé à construire**, de préférence à sa propre base à côté d'un objet banal de son choix. Les vestiges, zones d'accès incertain ou lieux narratifs ne sont jamais des supports de cette construction. Pas besoin de construire si l'on souhaite simplement observer, ni de modifier l'objet observé. Un joueur qui refuse ou n'a pas de matériel peut continuer la partie.

| Emprise relative | Blocs effectivement dessinés | Total |
|---|---|---:|
| 5 × 1 × 5, ouverte | 6 blocs de pierre brute (cobblestone), 3 d'andésite polie | 9 |

Vue de dessus (x vers la droite, z vers le bas) :

```
A p p p A
p . . . .
p . . . .
p . . . .
A . . . .
```

`A` : andésite polie, coude et deux extrémités visuelles. `p` : pierre brute. `.` : cases **non écrites**, sans affirmation sur leur état réel. Les centres des extrémités sont à quatre unités du centre du coude sur chaque axe, il y a cinq blocs sur chaque branche et le coude est commun. L'objet, le terrain, la lumière, les positions de joueur et le volume libre extérieur ne sont pas inclus ou modifiés. C'est un repère géométrique visible, **pas** une mesure calibrée, un instrument qui lit le monde ou une assertion de distance effective du regard. Il faut vérifier que le repère lui-même n'a pas été modifié, et conserver les voies de circulation choisies.

## Trois gestes, sans page à lire ni commande

1. **Former deux idées.** À la base, choisissez un objet ordinaire et accessible. Par exemple, un petit empilement de blocs qui paraît décalé dans un alignement. Les deux hypothèses peuvent être « j'ai changé mon point de vue » ou « la disposition a réellement changé ». Elles sont des idées humaines, pas des faits écrits dans le scénario. Rien n'est préconstruit, donné ou validé.
2. **Revenir d'une autre manière.** Près du coude visible, choisir volontairement un endroit où l'on peut revenir sans gêner le passage ; observer l'objet si la visibilité réelle le permet, puis changer seulement de position vers une extrémité choisie et observer à nouveau. Revenir au premier endroit pour comparer. Tenir compte autant que possible de hauteur, orientation du regard, lumière et position de l'objet : le repère facilite leur comparaison, ne les impose ni ne les authentifie. On peut faire une seule observation et repartir.
3. **Réexaminer plutôt que conclure.** Si l'apparence change selon l'endroit et revient ensuite, l'effet de perspective est une hypothèse intéressante ; si elle diffère au retour au même endroit, un changement matériel **ou** un autre facteur reste possible. Si une observation est impossible ou si le repère a été déplacé, conclure « indéterminé » ou recommencer plus tard. Ni le motif, ni la réponse ne constitue une solution, une preuve de cause, une découverte ou un déblocage. Les personnes peuvent comparer oralement leurs observations si elles choisissent de le faire, sans publier quoi que ce soit. Aucun stockage, donnée de joueur, mesure d'inventaire, coordonnée secrète, score, partenaire obligatoire ni geste sur des ruines.

Les trois marqueurs sont seulement des matériaux contrastés : pas de clic, d'autorité, de coordonnées absolues, d'inspection à distance ou de lecture de phase. Ne les raccorder à aucun callback d'observation du banc historique, ni associer leurs positions aux postes A/B du fournisseur. Si un joueur veut ensuite utiliser les mécanismes déjà prévus #514/#521, il doit le faire explicitement et selon les conditions propres à ces mécanismes lorsqu'ils seront qualifiés ; aucun résultat issu de ce repère n'est une phase qualifiée. Photographie, capteurs, synchronisation ou comparaison de mesures absolues ne sont pas livrés ici.

## Source et fabrication

Le plan générique emploie exclusivement deux états exacts de maçonnerie inerte autorisés par le compilateur de matériaux existant. Le fichier relatif `observation-reference-relative-plan.json` n'inclut ni entité, block entity, bloc fonctionnel, eau, redstone, objet, étiquette, matériel offert, signe d'auteur, contenu d'intrigue, fonction, recette ou événement. Emplacement non choisi. La fabrication du ZIP privé structure-only de 9 blocs et sa relecture NBT hors monde sont documentées dans `fabrication-manifest.json`. Le code public exact est épinglé à `cd356d5883725517169976947c43b17fcc0627e2` et à son SHA. N'installer ni ne poser le fichier sur une sauvegarde ; la géométrie écrite ne protège pas les cases non écrites. Aucune modification du banc neutre, comparateur, code, sauvegarde ou mécanisme d'auteur. La construction/manipulation réelle, la répétabilité, l'accessibilité et le plaisir restent à observer si le mandant relance les essais, sans prétendre au résultat causal. #514 reste ouvert.

## Fiche libre avant/après, sans nouveau moteur

Si vous voulez garder une trace de vos idées, recopiez deux petites pages dans votre propre livre et plume Vanilla, ou retenez-les simplement mentalement.

- **Avant :** « Question : … / Idée A, j'attends : … / Idée B, j'attends : … / Ce que je garde pareil : … ». Les deux prédictions doivent différer si cette observation peut départager les idées.
- **Après :** « J'ai réellement vu : … / Ce qui a changé : … / Ce qui manque : … / Autre explication possible : … / Prochaine observation : … ». Ne remplacez pas ce que vous voyez par le résultat attendu ; un contre-exemple et un résultat indéterminé sont aussi des résultats recevables.

Par exemple, utilisez un repère de comparaison générique ci-dessus pour revenir observer un objet banal de votre atelier, sans modifier l'objet ni un vestige. Deux joueurs peuvent former leurs idées avant d'écouter l'autre, observer depuis un point comparable à des sessions distinctes, puis partager oralement une prédiction et un constat s'ils le souhaitent. Aucun partenaire, livre, dévoilement ou répétition obligatoire. Ce qu'un autre a déjà lu ou entendu ne peut pas être effacé de sa mémoire.

Ce format éditable n'atteste ni l'auteur, ni la chronologie, ni l'immutabilité, ni la causalité. Minecraft Vanilla conserve ses règles ordinaires : un livre accessible à autrui n'est pas un stockage privé protégé par TLC ; éviter d'y inscrire des informations sensibles. TLC ne crée, ne lit, ne collecte, ne transmet ni ne vérifie aucun texte ou objet écrit ici. Le [carnet optionnel et sa comparaison](../../runtime/expedition-core/ARCHAEOLOGY-COMPARISON.md) restent distincts : seulement des lectures volontairement partagées avec le public courant, sur choix explicite, si ces routes sont un jour qualifiées. Aucune conversion d'une hypothèse ou d'un écrit libre en lecture, fait, solution canonique, progression ou preuve matérielle. Aucun nouveau code ou test, aucune activation ; l'ergonomie réelle et la qualification restent ouvertes.
