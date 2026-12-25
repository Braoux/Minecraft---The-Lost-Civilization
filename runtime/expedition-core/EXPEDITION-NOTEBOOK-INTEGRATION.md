# #521 — raccord de commandes durable, overlay inactif

Le host optionnel AuthoredTrialConsentCommands accepte maintenant un
PersonalNotebookOwner explicitement injecté par le serveur propriétaire.
Le scope doit correspondre au niveau et à l'identifiant d'essai exacts.
Les deux constructeurs historiques restent compatibles : sans carnet
par défaut, ou journal éphémère avec boolean true. L'overlay n'active
aucun constructeur durable et aucun nouveau listener, mod, chemin,
stockage ou monde. Le témoin historique src/minecraft (fdad0da4…)
n'est pas modifié ; le build futur sélectionne l'overlay à sa place.

La commande signée, le quota, l'attachment exact, les défis, l'audience
et l'aperçu natif sont conservés. Le propriétaire vérifie encore le
scope, identité et signature. Le raccord de garder réévalue le défi,
la présence, le délai et l'audience auprès du host avant CAS et avant
l'accusé; seule la lecture observée côté serveur lui est transmise.
Les données confidentielles restent une réponse système individuelle
après une lecture confirmée ; pas d'affichage automatique, partage ou
publication de l'historique.

Le mode durable ne consulte jamais le carnet éphémère, même sur refus
ou incertitude : ni affichage vide implicite ni fausse confirmation.
Les réponses ne sont délivrées qu'à l'attachment encore exact.
Un oubli retire d'abord les partages propres via le host existant puis
les notes privées durables. Si le retrait des partages est refusé, la
suppression privée n'est pas tentée. Si seule la première partie est
confirmée, la réponse annonce cette partie et précise que la seconde
n'est pas confirmée; aucun oubli complet annoncé. Le partage d'audience
reste volontaire, distinct et non persistant.

Le store propriétaire concret POSIX reste séparé (#721). Ce lot ne
provisionne rien, n'ouvre aucune racine et n'effectue aucune écriture.
Une qualification séparée du déploiement, des sauvegardes/restaurations,
de la rétention, des performances et des interactions authentifiées est
requise avant activation. Aucune modification du monde alpha ni des pins
des preuves historiques, aucun test de jeu.

Après chaque appel de l'autorité qui pourrait invalider une offre, la
garde de garde privée revérifie également la vraie clé native via
`host.presentOwn`, même lecture déjà réellement présentée au même
joueur, même audience, puis contrôle de nouveau le scope et le tick.
Ce n'est pas une nouvelle observation, publication ou message. Un
retrait natif peut invalider la clé même si le prompt de l'interface
existe toujours. Le nouveau chemin Owner exige cette garde ; aucune
variante de garde privée sans fence n'est conservée.

## Rapprochement volontaire d’une phase partagée (#521)

[Incrément source optionnel](NOTEBOOK-SELECTED-PHASE-COMPARISON.md) dans l’overlay carnet uniquement : l’acteur choisit explicitement une phase dans la projection actuelle, et le propriétaire privé confirme ses catégories retenues sous la même signature et une revalidation de la ligne exacte avant/après lecture. Aucun affichage de valeur, mais des déductions possibles sont annoncées ; aucun partage automatique, donnée de tiers, effet ou chronologie. Révocation/refus est distinct de carnet vide. Raccord réel, stockage et expérience joueur non qualifiés ; aucun nouvel essai.
