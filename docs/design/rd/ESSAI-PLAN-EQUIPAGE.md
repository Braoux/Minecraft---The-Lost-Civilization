# #220 — banc papier de plan révisable, évaluation synthétique

Proposition générique non adoptée, indépendante du canon. Quatre effets matériels ne garantissent pas quatre décisions utiles. Le dispositif expérimental donne quatre contraintes partageables (manœuvre, passage, réserve, charge), un plan commun révisable et une inspection facultative. Deux approches présentent un compromis entre réserve et possibilité de relevé ; le retour est préservé. Aucun indice, lieu ou mécanisme du scénario réel n'est utilisé.

Inspiration primaire : [FAQ officielle de Tick Tock: A Tale for Two](https://www.ticktockthegame.com/support), qui décrit des informations nécessaires à l'autre joueur et un échange libre, à deux ; [PULSAR: Lost Colony — Game Info](https://pulsarthegame.com/game-info/), description d'une coordination par postes. Les sources ne mesurent ni coopération à quatre ni plaisir dans Minecraft. Il ne s'agit pas de reproduire leurs énigmes ou interfaces.

## Exécution du banc fictif

`node docs/design/rd/crew_plan_rehearsal.js` — exécution sans Minecraft ni dépendance externe : 732 assertions réussies, 114 états distincts explorés, 4 104 transitions tentées dont 3 623 sans changement (refus, répétition ou inapplicabilité), 69 états non terminaux présentant un repli abstrait. Les jetons et largeurs sont fictifs, pas du carburant, des distances ni des gabarits.

- Table de 16 cas : option incertaine ou trop étroite refusée sans mutation ; route alternative/repli maintenus. Deux options non dominées **selon les deux objectifs déclarés** : réserve disponible et possibilité d'observation facultative. Réserve retour séparée et invariants testés.
- Retrait de toutes les actions d'un poste, répété pour chacun des quatre postes du parcours nominal, empêche cette réussite spécifique mais pas le repli dans le modèle ; ne démontre ni l'utilité de chaque information pour chaque option ni l'ergonomie. Une autre voie peut ne pas exiger une transformation de charge.
- La règle fictive de demande d'un crédit refusera toujours pratique, absent, doublon de joueur ou de poste, moins de quatre rôles requis, support non substitutif, conflit d'affectation, manque de preuve. Elle n'attribue rien : les booléens ne démontrent ni présence native, ni action, ni transport. Plus de quatre possibles avec rôle de soutien, non compté parmi les quatre.
- Retrait d'un poste : repli abstrait pour toute fonction restante, pas de déconnexion ou d'arrêt de véhicule implémenté. Aucun temps de pratique ou de trajet mesuré.

Test humain futur AB/BA sur cartes équivalentes, quatre contraintes différentes versus toutes partagées d'emblée (actions identiques) : noter si le plan change, qui apporte un élément causal, si le support et le retour sont compris, sans exiger d'enregistrer quoi que ce soit. Réviser si un meneur peut décider de tout, si les postes récitent une recette ou si une absence bloque le retour. Le support natif du banc #190 ne prouve pas cette coopération, ni l'embarquement et le déplacement. Aucun nouveau mod adopté.
