# Roadmap

- v0.1.0 : constitution, exigences, architecture et inventaire matériel.
- v0.2.0 : laboratoire Create/Sable/Aeronautics/Deep Seas.
- v0.3.0 : qualification graphique sur les deux PC.
- v0.4.0 : monde vivant et génération.
- v0.5.0 : progression collective, serveur persistant, sauvegardes.
- v0.6.0 : premier chapitre jouable.
- v0.7.0 : six chapitres, 50 quêtes.
- v0.8.0 : alpha à quatre joueurs.
- v0.9.0 : qualification finale.
- v1.0.0 : lancement du monde officiel.

Aucune version opérationnelle publiée. Chaque jalon exige des preuves de validation.

## Pilotage global du backlog — 22 décembre 2026

Les tickets ouverts portent un préfixe `[P0-01]`, etc. : P0 = fondation ou porte critique ; P1 = cœur produit et R&D appliquée ; P2 = enrichissement/qualification après fondations ; P3 = long terme conditionnel. Le rang à deux chiffres départage les travaux dans une priorité. **Commencer par le plus haut rang exécutable**, en respectant les dépendances, et réévaluer les rangs après chaque incrément ou nouveau risque. Ne pas traiter les axes longs comme des blocs monolithiques.

| Rang | Ticket | Action / condition |
|---|---|---|
| P0-01 | #123 Terraformation et réseaux | Atlas, terrain, temps de voyage, réseau et reconstruction. Tranches #142/#147/#151/#153/#158 closes à leur périmètre ; #158 reprise à froid close ; #167 compilateur et #170 export réel clos, #171 coût invariant au découpage et #176 audit de composition clos ; #179 emprises refusées, #181 reconnaissance sans corridor strict ; #185 décision réévaluée : escale naturelle témoin sans travaux ; #210 recalcul v2 sur export observé, #215 ADR de chaîne auteur retenue (pas de preset promu), #219 contrat de revue de lisière additive, #222 preuve réelle sur petite paire fictive et clone, #226 témoins de sommets hydro sur archive ; #199 outil d'étalonnage déclaratif (aucune durée réelle mesurée), #200 visualisation auteur hors jeu, #204 tuilage de l'export privé contrôlé ; #130/#139 ont établi la variabilité native, conserver carte observée et archivée. |
| P0-02 | #32 QA autonome | Preuves ciblées pour #123 et les tranches jouables ; tests transversaux, aucune validation inventée. |
| P0-03 | #75 Première aventure | Candidat privé figé, essai humain à l'aveugle quand disponible ; aucune attente bloquante ni modification du candidat. |
| P1-01 | R&D game design (socle #124 clos) | Enrichissement transversal dans les lots actifs, #177 deux fiches révisées/évaluées, v9 corridor-inspectable ; #201 carte révisable, hypothèse documentée ; #220 plan d'équipage révisable, évalué en papier ; ne pas retarder une tâche P0. |
| P1-02 | #56 Campagne extensible | Contrats génériques et canon privé ; #173/#187 modèles et raccord inactif clos, #184 banc matériel natif clos et #191 contenu privé à valider ; #156 préimplantation close, #162 pose privée et lecture à froid prouvées au périmètre local mais garde de promotion refusée ; #191 lot de contenu privé exporté ; #198 maquette indépendante installée/rejouée/relue nativement, sans joueur ni intégration à la carte ; #205 proposition d’auteur gelée pour prototype privé, #206 fournisseur local vérifié nativement hors joueur et non activé ; #209 préflight de deux positions alternatives, #211 accès locaux nativement vérifiés sans joueur ; #213 démonstration temporaire de contraste matériel sur copie, #216 candidat privé de laboratoire persistant, #225 restauration indépendante réussie au périmètre local, garde globale non passée ; #227 raccord hôte volontaire ; prototypes conservés. |
| P1-03 | Carte commune et liaisons (#118 clos au périmètre géométrique) | Réutiliser preuves géométriques sur copie, orienter les nouvelles implantations par #123, aucune conduite/durée qualifiée. |
| P1-04 | #38 Propulsion réelle | Diagnostic et témoin ; accélérer la sous-preuve si elle bloque un lot de #123/#120. |
| P1-05 | #120 Expéditions à quatre | Quatre fonctions actives, première traversée physique, incident et progression ; exercice #190 natif partiel prouvé, sans crédit de trajet ni joueur. |
| P2-01 | #3 Socle et licences | Qualification générale ; toute obligation de licence d'un artefact livré est une porte bloquante à traiter immédiatement. |
| P2-02 | #4 Laboratoire global | Préuves ciblées d'abord ; endurance, quatre joueurs et graphisme selon disponibilité. |
| P2-03 | #121 Archétypes narratifs | Contrat puis prototype, après les fondations nécessaires ; ne pas modifier le candidat #75. |
| P2-04 | #122 Director local | Contrat, simulation et intégration après les fondations de monde/session/campagne ; LLM externe = P3 conditionnel. |

**Tranches P0 terminées le 22 décembre :** #118 géométrie, #130 A/B natif, #133 réseau directionnel, #136 devis, #137 comptabilité des contributions, #139 A/A natif, #142 pose conditionnelle native, #147 sauvegarde/réouverture, #151 index multi-chantiers, #153 transfert/retour natif, #158 classification native de cinq coupes sauvegardées. #167 profils directionnels et #170 deux liaisons observées sur archive close au périmètre lecture seule. Le #123 reste ouvert. #142 : première pose conditionnelle sur une réserve réelle dans un GameTest isolé, cinq tests requis réussis. #147 : registre SavedData écrit puis relu dans un nouveau processus, copie corrompue refusée sans changement de la source. #151 index multi-chantiers hors jeu. #153 transfert/retour de deux conteneurs natifs réussis. #158 cinq coupes préparées et sauvegardées proprement, dix processus réels, journal et registre inchangés après lecture ; aucune preuve de crash ou transaction durable. #167 compile les couches observées et un tracé proposé en coûts directionnels ; #170 mesure des alternatives sur 504 colonnes réelles, sélection et repli contrefactuel. #171 v2 coûts invariants au découpage (sommes, pas seuils), #176 audit d'union/halo logique, #179 observations réelles latérales (quatre refus de relief), #181 cherche une meilleure emprise sans pose. Avant toute activation de production : transferts physiques authentifiés, transaction, raccordement des données d'auteur et preuves séparées. Les plans et reçus synthétiques ne sont pas un système de chantier jouable.

**Règles de reprise :** consulter les annotations les plus récentes des issues et les preuves, choisir une unité de travail vérifiable, traiter d'abord un prérequis indispensable si nécessaire. Si un test humain, une décision ou une capacité bloque une tâche, consigner le blocage, puis continuer le prochain travail éligible. Préserver les versions figées, les sauvegardes et la séparation public/privé ; ne jamais publier coordonnées ou scénario. Ne pas ajouter de dépenses, permissions, service externe, mod non qualifié ni modification irréversible sans validation appropriée. Les nouveaux tickets doivent recevoir un préfixe et une note de dépendances/acceptation. Les annotations récentes prévalent sur l'ordre historique ci-dessous ; elles ne changent pas les états de validation.

## Principes conservés de la première aventure

1. **Ouverture terrestre, 30 à 45 minutes visées.** Partir d’une partie Vanilla+ libre. Concevoir puis mettre en jeu une petite boucle : observation facultative, expédition courte, décision ou manipulation à deux, résultat observable, partage de la découverte à un joueur absent. Le contenu canonique et les indices restent dans la conception confidentielle ; le dépôt public ne reçoit que des mécanismes et des bancs fictifs. Prouver la boucle de bout en bout sur le candidat #75 sans le modifier ; le chantier indépendant de géographie #123 peut avancer sur une copie de développement sans attendre l’essai humain.
2. **Étendre la campagne par parcours, pas par liste de mods.** Ajouter une mécanique lorsqu’elle rend une scène meilleure et qu’un test ciblé peut lever le risque concret. Garder [le laboratoire](tests/next-local-session.md), la qualification graphique et le [chantier QA #32](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/32) en soutien : ils ne bloquent pas l’écriture ou un prototype qui ne dépend pas d’eux. Les résultats passés et leurs limites restent dans [le journal](docs/project-progress.md).
3. **Premier départ vers l’espace.** Un [trajet piloté à quatre postes actifs](docs/design/first-crewed-spaceflight.md), obligatoire pour cette étape de campagne, jamais pour la survie ordinaire. Le vol doit donner de vraies décisions à chacun et rester récupérable en cas de déconnexion. Les options de mods restent documentaires jusqu’à ce qu’un prototype de gameplay en ait besoin.
