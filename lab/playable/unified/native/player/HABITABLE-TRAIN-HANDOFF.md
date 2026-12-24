# #290 / #546 — train habitable dans la même carte TLC

**Candidat de source verrouillé, pas un paquet joueur.** Le vrai train
Create habitable a passé le run 51596170759 job 159473314840 : seed, cold
même UUID, clone indépendant A→B→A par planning natif, source et cold
inchangés, zéro joueur. Ce résultat valide son déplacement natif, pas
la marche ou l'ouverture d'un inventaire par un joueur. Il ne valide
pas la carte commune modifiée ci-dessous.

## Intégration sans seconde instance

Réutiliser le banc Train Create #290 et le bouton 4 du hub. Même profil
Minecraft/NeoForge/Create, même .mrpack, même serveur local à un instant
donné. Construire une **nouvelle carte commune dans un volume distinct**;
ni écrasement du laboratoire déjà testé, ni migration de la campagne,
ni ouverture d'un ancien ZIP comme s'il contenait ce véhicule.

Le train habitable remplace uniquement le stock Train Create individuel
du prochain seed : mêmes 11 stations stockées, 19 pads, deux trains
natifs au total, neuf marqueurs, trois corps Sable. Le train équipage
#120 et les autres stations restent inchangés. Le plan réel 204 blocs,
11×5, couloir continu, quatre sièges facultatifs, deux tonneaux et
conducteurs de bloc, planning A→B→A, rails 384 blocs vient directement
de tests/train-habitable290 (PR #639). Les deux identités de train
resteront indépendantes et les graphes distincts.

Les stations sont espacées de 320 blocs. A est déplacée à X640,
Z1024, B X960; rectangle X608..991, Z1016..1031 entièrement dans
le secteur Train Create existant. Entrée X624 et retour X622,
Y-60, Z1029, hors du quai et de la contraption. Une bande distincte
de 48 chunks remplace les 16 précédents : total exact commun 210.
Le propriétaire joueur détient la même bande en tickets temporaires,
sans publication réseau ni changement de whitelist/profile. La chambre
de route couvre toute la voie, donc marcher à bord ne doit pas provoquer
de sortie de périmètre. Aucun transfert ne dépose un joueur dans un
véhicule, ni n'abandonne/démonte un véhicule en marche.

Les nouveaux marqueurs de seed/cold exigent le stock 204 blocs, deux
conducteurs et le planning réellement monté, plus les 27 points stock
strictement dégagés et les refus sur 3 vrais corps Sable et 3 vrais
véhicules existants. La vérification s'ajoute à la même exécution common
seed/cold, sans nouveau laboratoire. L'export est **HOLD** tant que les
vrais répertoires et pages de cette nouvelle carte, dont éventuel halo
Sable supplémentaire, ne sont pas qualifiés. Aucun ancien reçu ne peut être
renommé ou réutilisé. Le rayon native 2 chunks est dans la même paire
régionale; un halo de 8 chunks pourrait traverser X1024 et exige une
observation réelle, pas d'élargissement spéculatif.

## Parcours joueur ciblé (une future session, 2–5 min)

Précondition : nouveau reçu exact seed/cold+27 points, archive canonique
nouvelle, host et profil natifs revus, arrivée et retour réellement
disponibles. Lancer la même instance Prism; choisir le pad Train Create.
Ne tester qu'une seule version du serveur local.

1. Monter à pied depuis le quai A dans le wagon arrêté; deux joueurs
   entrent dans le banc avant qu'un siège soit occupé ou qu'un train
   démarre. Le premier prend les commandes Create comme auparavant;
   l'autre reste debout, non assis. Conduire à faible allure sur la voie,
   le passager marche quatre blocs vers l'autre bout du couloir puis
   revient, ouvre le tonneau pendant déplacement et déplace un objet
   aller-retour. Noter glissement, chute, jitter, refus d'interaction,
   latence, collisions et freinage. Revenir A en utilisant les
   commandes opposées, arrêt complet et descente à pied.
2. En solo, sortir du mode commande, récupérer le planning pré-écrit
   dans le tonneau et le donner au conducteur blaze (clic droit natif).
   Il laisse 20 s à A, roule vers B, tient 20 s à B, revient A et finit
   après 10 s. Pendant le mouvement, refaire le parcours libre et
   ouvrir le tonneau. Ne pas s'asseoir pour le test de marche.
3. À A, planning terminé, retirer le planning avec la main vide sur
   le blaze (interaction Create native) puis remettre le planning
   dans son tonneau; stationnement complet et aucun passager. Quitter
   à pied, rejoindre la sortie du banc, retour hub. Si échec, ne pas
   téléporter le train ni forcer une réinitialisation en déplacement.
   Le reset reste un clonage fermé/revu de la carte d'essai.

Compte rendu : rapports route TRAIN_ENTER/TRAIN_RETURN, source native
uniquement pour les entrées/sorties; trajet, marche libre, interaction
et ressenti constatés par de vrais joueurs, pas déduits des marqueurs.
Les deux tests ne doivent pas être marqués PASS tant qu'ils ne sont
pas exécutés. Si test de marche impossible malgré planning/acteur
passager, instrumenter seulement alors le repère local du train et
point de contact client (pas de déplacement forcé, pas de siège imposé).

## Verrous indépendants

Le common runner ordinaire est limité à la prochaine branche revue
ci/546-unified-habitable-train-seed-once-20261224 et au workflow enfant
.github/workflows/unified546-habitable-train-seed-once.yml. Aucun
nouveau workflow armé dans ce lot. Les deux exports historiques sont
refusés par la candidate. Le player build habitable refuse toute
archive jusqu'à HABITABLE_EXPORT exact; les routes en plus restent
HABITABLE_ROUTE_BOUND=false avec source/run sentinelles
UNQUALIFIED_HABITABLE. Le propriétaire refuse les propriétés route tant
que le véritable reçu n'est pas révisé; aucun faux joueur, pas de
route de véhicule en mouvement, aucune modification du profil sécurisé.

Tests source : 26 common/parser +17 stock-player PASS; compile Java21
ECJ avec dépendances natives exactes, 37 classes common, 34 classes
player sous ECJ; roster javac attendu 35, différence unique historique
StockReadback$1 synthétique générée par javac. Pas de nouveau serveur
ou de qualification joueur exécutée par ce lot.

Overlay joint basé sur e008e5e273ef63d93eabb8e7112c58371abb476a :
le correctif GroundPlan 16fb27c4 et ses tests restent intacts.
L'activation de source combine HABITABLE_EXPORT et CORRECTED_GROUND_EXPORT
égaux au même nouveau reçu, JOINT_SOURCE_REVIEWED=false jusqu'à revue.
Les trois fichiers communs run_closed.py, stock_build.py et
test_stock_player_access.py sont résolus explicitement. Les sources
GroundPlan et trace steering ne sont pas modifiées.
