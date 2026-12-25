# #120/#407 — Carnet d'intervention et de retour facultatif (candidat natif de contenu)

Le [guide commun et les quatre fiches](CREW-VOYAGE-ROLE-PANEL.md) aident à préparer le trajet. Le [lot structurel de rechange](../../docs/design/crew-airship-repair-preparation-fr.md) permet une préparation matérielle conditionnelle. Il manque un support **que les joueurs peuvent eux-mêmes remplir**, permettant de confronter un symptôme, le retour effectivement constaté, les pièces réellement prises, l'intervention faite et le résultat d'une inspection. Ni un relevé de RPM, ni une case occupée, ni une déclaration de joueur ne prouvent seuls une panne, un débit, une réparation ou la sûreté du retour.

## Un objet de coopération distinct

`CrewAirshipBriefing.maintenanceLogTemplate()` construit **un nouveau livre et plume Vanilla** (`Items.WRITABLE_BOOK`, pile de taille 1), avec `WRITABLE_BOOK_CONTENT` composé de sept pages littérales éditables et un nom générique visible, « Carnet d'intervention facultatif ». Il ne préremplit aucune donnée de jeu ou résultat, ne signe pas à la place du joueur, ne sélectionne aucun lecteur et ne lit pas le contenu d'un livre rempli. Il ne distribue pas l'objet et ne touche aucun inventaire, tonneau, monde, mécanisme ou profil. Aucun événement, listener, stockage, registre, recette, route de commande ou branche de crédit n'est ajouté. Un appel futur du propriétaire devrait être explicitement autorisé et traité comme une fabrication d'objet candidate, distincte de toute délivrance ou permission d'accès.

Ce livre **ne remplace ou ne modifie aucun des six objets historiques** : guide commun, quatre fiches et carnet collectif restent générés par leurs méthodes et leur stock existants, sans nouvelle case, réservation, dose, distribution ou changement à `CrewAirshipBriefingStock`. Aucun stock documentaire, cargo ou réparation n'est réaffecté. On peut tout aussi bien utiliser ces rubriques librement dans un livre et plume rédigé par les joueurs; aucune étape du scénario ne doit dépendre de l'utilisation du carnet.

| Page | Usage facultatif | Distinction à conserver |
|---|---|---|
| Introduction | Choisir le partage et noter « inconnu » si besoin. | Pas de noms, coordonnées, secrets, données collectées ou partage automatique. |
| 1 — Signal | Symptôme réellement vu, hypothèse, inconnu, décision. | Une hypothèse n'est pas un diagnostic natif. |
| 2 — Retour | Pilote et navigation décrivent le choix et l'état du retour réellement constaté. | En l'absence de sûreté vérifiée, pas de descente ou réparation; ni arrêt ni lien observé ne suffit. |
| 3 — Diagnostic | Le mécanicien note l'élément et l'état observés avant intervention, la pièce suspectée et la configuration inconnue. | Pas de devinette de fréquence, ni assertion de panne/compatibilité. |
| 4 — Stock | Opérations distingue pièce effectivement retirée, quantités constatées avant/après, retour ou inconnu. | Le formulaire n'est pas un débit, une autorisation, un inventaire automatique ou une preuve de consommation. |
| 5 — Intervention | Machines/opérations notent ce qui a réellement été fait, les références vérifiées ou inconnues, le reste à faire. | Pas de réparation déjà accomplie ni de réglage imposé. |
| 6 — Relecture | Le groupe note le contrôle réellement effectué et son résultat ou l'inconnu, sa décision et un éventuel résumé pour un absent. | Pas de validation technique, autorisation de repartir, attribution de rôle, contribution, crédit ou complétion d'épisode. |

Le carnet peut être ignoré, conservé par le joueur ou partagé volontairement comme tout objet Vanilla lorsque cette possibilité existe. Le projet ne doit pas l'inspecter, importer ses textes dans le carnet narratif, produire un rapport à partir de ces textes, enregistrer les auteurs ou en déduire une observation. Une divulgation lue par autrui ne peut pas être effacée à distance. Le vrai propriétaire d'un éventuel stock ou geste de délivrance doit rester distinct et qualifié; ne pas mélanger cet objet aux six livres historiques ni au lot de réparation.

## Preuve disponible et limites

Ref source de départ `CrewAirshipBriefing.java` SHA-256 `cd66ee18528bb807668a9f032d40c5604740b57e9fdb6722f494d6f3f3d4ed59`. Aucun appel existant ni méthode du stock historique modifié. Relecture source des sept littéraux : 121 à 161 unités UTF-16, au plus 10 lignes source par page, bornes internes ≤8 pages/≤220 unités/≤10 lignes. Ce n'est pas une preuve de rendu ou d'espace suffisant dans l'interface du joueur. Compilation isolée Java 21 des deux unités (`CrewAirshipBriefing`, `CrewVoyageRoles` exact `518358ea3197d9854522a928436baaf260292c7f7c7c27de1d1296b569ef68c5`) contre l'ABI locale Minecraft 1.21.1 / NeoForge 21.1.268 : sortie 0, 13 classes. Aucun appel de fabrique, création réelle d'objet, test, monde, inventaire, client/serveur ou activation exécuté.

Le dépôt de stock, la réparation mécanique avec matière effectivement consommée, les références de configuration, le retour réellement sûr, la présence réelle des quatre postes, la vérification indépendante des effets et l'intégration/lecture du nouvel objet restent séparés et non qualifiés. Un carnet rempli ne règle aucun de ces HOLD. Les pins historiques et la pause d'essais sont préservés.
