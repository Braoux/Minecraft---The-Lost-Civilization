# #512 — contrôle d'équipement volontaire, source native inactive

Premier raccord produit, sans état de détresse autonome ni nouvelle jauge.
Le compagnon ExpeditionSafetyGuide permet à un futur propriétaire de
proposer un contrôle individuel signé. /tlc-secours aide est une entrée
statique, /tlc-secours plongee lit le casque porté, l'enchantement Respiration,
les effets Vanilla respiration aquatique, conduit et vision nocturne et le
compteur d'air Vanilla de l'acteur. Aucun calcul de durée/de profondeur,
aucun diagnostic d'oxygène des mods, cabine ou dimensions. /tlc-secours
terrain lit les bottes portées, chute amortie, chute lente et résistance
au feu ; /tlc-secours urgence inspecte seulement les deux objets tenus
(bouclier, composant nourriture, torche), pas l'inventaire entier ni celui
de l'équipier. Les observations sont ponctuelles, ne tiennent pas lieu
d'autorisation de départ ou de preuve de protection.

Le guide est libre, n'active rien et propose un retour anticipé et une
entraide volontaire. Il s'inscrit dans la boucle préparation/décision/repli
du guide équipage #120, et complète sans remplacer l'état d'oxygène natif
futur de #339/#558. Aucun contrôle du mouvement, dégâts, buffs, équipement
donné, soin, balise, position, mesure d'entourage ou secours automatique.
Aucun stockage, télémétrie, progression, contenu de campagne ni réseau
distinct. Il ne consulte pas les données d'un autre joueur. La commande
n'enregistre qu'une réponse système privée.

La classe ne s'enregistre nulle part par défaut. Un propriétaire dédié
pourra sélectionner le niveau et le dispatcher exacts, une seule fois
et sans écraser un littéral existant. Signature MessageArgument du vrai
ServerPlayer, online/secure natifs, non-FakePlayer, profil/listener
réciproques/PlayerList exacts avant et après lecture, refus si changement
de scope ou reconnexion. Quota éphémère au plus 256 acteurs, 1 demande
par tick/acteur, aucun compteur d'oxygène du projet ni historique.
Aucune activation en monde alpha. L'édition de la source ne constitue pas
un test de jeu ni une qualification de l'équipement/mods ou du secours
à deux/quatre joueurs. La protection de zones, oxygène matériel moddé,
incapacité, balises et extraction restent ouverts.

Après l'enregistrement explicite, le guide exige toujours le dispatcher
courant exact du serveur : un remplacement lors d'un reload rend
l'ancien guide inerte, y compris si le remplacement survient pendant
la lecture. Le propriétaire doit fermer l'ancien guide et relire le
scope avant tout nouvel enregistrement.
