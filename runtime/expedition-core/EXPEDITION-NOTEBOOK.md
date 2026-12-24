# Carnet d'expédition facultatif — incrément #521

Source proposée, dérivée du moteur existant sur main c0bd5046. Ce raccord
ne contient aucun canon, nouvelle progression, monde, ou mod. La commande
déjà présente `/tlc-notes view [page]` garde son périmètre : uniquement les
notes volontairement partagées avec le public exact actuel, jamais une
publication héritée à la suite d'un changement d'audience.

**Nouvelle interface (option propriétaire désactivée par défaut).**

- Lors d'une observation qualifiée, le joueur reçoit son aperçu et un défi
  personnel. `/tlc-notes garder <défi>` demande de garder la lecture pour soi,
  indépendamment de la confirmation explicite de partage existante.
- `/tlc-notes carnet` présente seulement les options, sans lire les notes.
  `/tlc-notes carnet perso` relit uniquement les quatre lectures possibles
  déjà gardées par le joueur, sans chronologie, causalité ou conclusion.
- `/tlc-notes carnet effacer 1 a` retire la lecture privée choisie (postes
  1/2, lectures a/b). Un partage d'audience reste distinct et se retire
  via la commande de retrait existante. `/tlc-notes forget` supprime les
  données privées et les partages propres si le host accepte la demande.
- Reconnexion au même essai : après requalification du joueur, il peut
  demander ses propres lectures, sans annonce automatique et sans
  récupérer les partages d'une audience antérieure. Le carnet de cet
  essai est en mémoire ; ni sauvegarde durable ni recap cross-trial.
  Cartes, photos et persistance restent ouverts.

Le propriétaire du host doit opter explicitement pour le constructeur
`AuthoredTrialConsentCommands(..., true)` ; le cycle de vie actuel garde
l'ancien constructeur (option false). Toutes les requêtes restent dans le
host dédié existant, serveur/niveau, identité native authentifiée et
connexion exacte, commande MessageArgument signée par le joueur, présence
et public exacts. Garder exige défi exact, tick ultérieur, durée de vie
1200 ticks, deuxième aperçu natif toujours valable et même audience.
L'état réutilise ObservationJournalState (max 256 acteurs, quatre bits
par acteur, un appel carnet par attachement actif et par tick (un départ efface cette borne)). Aucune nouvelle publication du
journal historique n'est appelée ; seul SharedPhaseNotes gère les shares.
L'entrée standard et les événements de progression restent inchangés.

**Validation à venir dans une session réelle, indépendante du monde alpha :**
sur un essai neutre #282 à 2–4 personnes, garder une lecture, vérifier
que l'autre ne la reçoit pas, reconnexion sans affichage imposé, ouvrir
explicitement le carnet personnel, tester le partage séparément et la
quarantaine de l'ancienne audience, retirer une lecture et oublier ses
propres données. Aucun test de joueur/multijoueur ni activation dans le
cadre de ce lot. Les tests de modèle et compilation ne prouvent pas
l'expérience humaine.
