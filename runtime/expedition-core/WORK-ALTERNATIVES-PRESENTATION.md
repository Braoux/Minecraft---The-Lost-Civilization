# #123 — Raccorder le comparatif de variantes au tableau existant

Le compilateur privé et `WorkAlternativesCard` (#740) savent déjà comparer deux plans exacts dans un périmètre commun. La fiche passive seule ne décide pas qui peut les voir. Ce lot relie sa présentation à **la même autorité actuelle du tableau de chantier** (`WorkFundingBoardPresenter.Authority`), sans créer de nouvel hôte, registre ou permission.

- Le contrat existant reste fonctionnel (une seule méthode abstraite). `currentAlternatives` est une méthode par défaut qui refuse toute comparaison ; aucun propriétaire ancien ne commence à exposer de seconde variante.
- Une future implémentation qualifiée de cette même autorité peut retourner une projection atomique privée `Alternatives(primary, alternative, comparison)` **uniquement** après deux autorisations indépendantes pour l'acteur, la même station déjà installée/découverte et deux ouvrages de même usage ; elle doit contrôler l'origine, l'intégrité, la fraîcheur et le périmètre exact de la preuve compilateur. Les deux sélections viennent du registre courant ancré et réconcilié. Les callbacks doivent être synchrones, sans mutation ni réentrée. Ce record ne constitue ni une signature ni un laissez-passer.
- Le futur geste volontaire distinct de comparaison appelle `presentAlternatives(actor,listener,site)` au tableau. Le contexte est résolu par le propriétaire, pas par un identifiant de chantier soumis par le joueur. Pas de comparaison automatique lors d'une lecture ordinaire. Le présentateur exige le serveur dédié authentifié et sécurisé, thread exact, acteur réel vivant non spectateur, profil/connexion/liste joueur exacts, niveau actif, chunk disponible et distance <=6 blocs du centre du site. Le propriétaire du site garde la responsabilité d'attester le geste et la station réellement installée.
- Le choix primaire doit coïncider exactement avec `current` ; le rendu réutilise la fiche #740 inchangée pour vérifier les deux plans et preuves. Le présentateur reconsulte `current` puis `currentAlternatives` avant émission, exige l'égalité de chaque projection exacte et revérifie l'attachement ; une révocation, une divergence de registre/devis/périmètre ou une connexion remplacée refuse. Les variantes absentes, non autorisées ou périmées ne sont pas distinguées dans les messages d'échec. Pas de lecture dans les coffres ni d'agrégat de financement communiqué, aucun dépôt, pose, sélection enregistrée ou ordre de chantier.

Le verrou `ACTIVATION = false` du tableau reste strictement inchangé ; ni route, ni événement, ni configuration, ni instanciation dans un profil n'est introduit. Aucune qualification du véritable fournisseur d'autorité, du geste natif ou de la preuve privée n'est acquise ; il reste à les raccorder et qualifier en environnement autorisé, puis démontrer l'exécution réelle du chantier avant toute clôture #123.

## Preuves et provenance

Base source du présentateur SHA-256 `528a71d0da64ea88404ac41ca1488627db28039d40fd3c8fd6f9604d858fc8b1`. Autres sources inchangées lues sur main `67662a8fb475338b897e22c6e00e76c81476175a` :
- WorkAlternativesCard.java `c4ca4854e145ad82ca3b3dcb9ac1c17a7a4da74cd7fe8798f6af9f70ff4efdc1`
- WorkFootprintCard.java `862d88da492db49bb83e3c486ea640f55c846c9677b9c84f57b89d5a5d61f749`
- WorkFundingBoard.java `0a976c2779f0c11a4cca694d04ff5de7d4d2f3fd788531f3d2e0f61cabc5b544`
- WorkFundingLedger.java `abf9ef918cae68e9c17bedbfdeabb9d28b7e21cd353659064f95aad390e6e314`
- WorldFundingRegistry.java `13af575697bc9c84f35f833e2e99aa1edbb54c80eaae07389f65219628a46804`

Compilation minimale Java 21 des six sources contre JAR locaux exacts Minecraft 1.21.1 SRG et NeoForge 21.1.268 serveur patché, `-proc:none` : sortie 0, 23 classes produites, note de dépréciation du présentateur préexistant. Aucun test, démarrage de jeu, appel du présentateur, modification de profil, d'autorité ou de données. Le tableau reste verrouillé pendant la pause des essais.
