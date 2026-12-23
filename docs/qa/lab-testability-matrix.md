# Testabilité des epics #121 #122 #361 #505 #507 — matrice de mise en laboratoire
Directive #282 : chaque attente humaine doit avoir une station démarrable, une action courte et un résultat observable. **PRÊT-ESSAI** désigne un banc réellement livré avec l'action possible à essayer, pas un succès utilisateur. **SOURCE** désigne fixture ou contrat existant sans station joueur; **MANQUANT** aucun chemin réel connu. Les actions ci-dessous sont des incréments de 1–3 minutes après démarrage ; installation initiale, redémarrage, mesure longue ou essai à quatre restent séparés. Pas d'admin, commandes à recopier, spoiler, capture de voix sans consentement ni intervention sur campagne.

## #121 — archétypes et tension (contrat #277 fermé, aucune preuve acteur)
| Critère original | Profil / fixture / disponibilité | Action courte et résultat humain attendu | Automatique / reste |
|---|---|---|---|
| Conception | SOURCE #277, grille synthétique seule | Aucun joueur nécessaire | Contrat et inventaire vérifiables; lot privé séparé non publié |
| MVP modèle | SOURCE #277 16 archétypes, 277 assertions | Aucun joueur nécessaire | Rejeu déterministe/égalités/neutralité/profil hybride; pas d'interprétation de personnalité réelle |
| MVP en jeu | MANQUANT, future station de choix physique Core, hors campagne | Choisir volontairement une action ordinaire, puis examiner une réaction personnelle et proposer une alternative collective | Attribuer au vrai acteur, pas à tout groupe; 2–3 occasions, interaction conditionnelle et dilemme optionnel à construire/qualifier |
| QA autonome | SOURCE #277; MANQUANT adaptateur/persistance | Deux joueurs choisissent différemment, l'un refuse puis revient; chacun voit uniquement son résultat privé | Événements idempotents, faux/duplicats/refus/absence, opt-out, sauvegarde/migration et confidentialité à prouver nativement |
| Intégration #120 | PRÊT-ESSAI train équipage 25584 pour sièges/postes seulement, manque profils | À quai, échanger de poste; choix de personnalité ne change pas | Liaison personnalité/role indépendante à implémenter; pas de crédit équipe ni LAN aujourd'hui |
| Qualité narrative | MANQUANT station de dilemme et au moins 4 acteurs simultanés | Choisir librement, discuter; retour neutre « choix naturel ou formulaire déguisé ? », sans dévoiler résultat | Qualité humaine distincte, absence non pénalisée; 1–3 min par scène, vraie session groupée ultérieure |
| Industrialisation | SOURCE plans #121/#56, MANQUANT raccord | Aucun essai humain avant MVP | Données versionnées et extension/rattrapage, copie #75 intacte |

## #122 — Director (contrat #283 fermé, aucun spawn ni effet)
| Critère original | Profil / disponibilité | Action courte et résultat humain attendu | Automatique / reste |
|---|---|---|---|
| A Conception | SOURCE #283 | Aucun joueur requis | Contrats zones/budget/prérequis et scénario synthétique non canonique |
| B Local | SOURCE #283, 135 assertions | Aucun joueur requis | Traces déterministes, inaction, caps, absence; aucun effet |
| C Premier réel | MANQUANT station Core isolée, pas de spawn dans l'alpha | Prendre chemin d'essai, observer une rencontre bornée puis accalmie; refuge sans nouvelle apparition | Comptage/position réels, témoin zone protégée/absence, budget, nettoyage, arrêt/reprise; accès et comportement encore à construire |
| D Campagne/véhicule | PRÊT-ESSAI train équipage 25584 pour stock et gestes; MANQUANT incident adaptatif | Observer un incident réparable, choisir une action, constater retour à l'état stable | Incident doit affecter système réel qualifié; pas d'injection de force, pas de canon, prérequis, mémoire, rollback, absence |
| E QA/performance | SOURCE #283, MANQUANT native comparée | Aucun joueur pour baseline; 1–3 min d'observation en groupe plus tard | TPS/mspt/mémoire/entités et désactivation, persistance, concurrence; pas de seuil FPS inventé |
| F IA facultative | MANQUANT, long terme non MVP | Aucun essai joueur ni service payant nécessaire | Faux fournisseur, timeout/injection/coût/repli local, shadow; activité indépendante sans frais |
| G Qualité vécue | MANQUANT vraie station + multi-PC/4 clients | Comparer deux mini passages à l'aveugle, indicateur calme/maîtrise/frustration | Humain seul juge du ressenti; logiciel ne valide pas plaisir; besoin de session complète ensuite |

## #361 — rendu multi-environnements
| Critère original | Profil / disponibilité | Action courte et résultat humain attendu | Automatique / reste |
|---|---|---|---|
| Scènes reproductibles | PRÊT-ESSAI Create 25576, train25580, sol25579, bateau25578, sub25583, civil25581, équipage25584. Voir référence JSON; forêt/montagne/ruines/pluie/orbite non livrées en scène contrôlée | Choisir une seule mini-route, constater visibilité depuis repère et poste | Vérification SHA profils/fixtures et statut; vraie scène météo/rapide/espace à produire sans modifier monde livré |
| Captures par profil/environnement | PRÊT-ESSAI mini-route; comparaison stricte encore non faite | Même point/condition et 2 images avant/après, noter réglage; F3 instantané facultatif | Métadonnées exactes, position relative/condition; ne comparer ni pack ni GPU différents comme même benchmark |
| Scintillement/géométrie/cockpit/ombres/saccades | PRÊT-ESSAI visuel sur bancs actuels; cockpit sec et vol rapide non prouvés | Regarder coque/eau/roues à l'arrêt puis mouvement seulement si réellement obtenu | NT sur conditions non réalisées; jamais déduire flottabilité ou FPS d'une capture |
| Multi/reload/dimension | MANQUANT multi-PC; PRÊT-ESSAI démarrage local distinct | Arrêter/relancer et constater même type de scène (clone neuf, pas persistance du joueur) | Reconnexion/rendu à froid distincts, transitions spatiales réelles et 4 acteurs à qualifier |
| Matrice/mesures/repli | SOURCE #369 #387 + présent tableau; profil Core shader-off | Noter GPU/résolution/options, une anomalie visible et repasser au profil approuvé séparé | Données réelles requises, pas de moyenne/1% low extrapolée, pas de benchmark if no capture |
| Config client/guide | SOURCE #387, Sodium option séparée; aucun shader compatible adopté | Importer le bon .mrpack, réglages actuels conservés; aucun bricolage Iris | Pins déjà vérifiés, Iris HOLD; profils gradués et réglages prêts seulement après qualification |
| Test Harness | SOURCE data fixture/validation de résultats; pas GPU natif | Aucun joueur pour tests de métadonnées | tests JSON, catalogue, provenance; vraie capture et mesure GPU distinctes |

## #505 — hors véhicules (audit #508 fermé)
| Critère original | Profil / disponibilité | Action courte et résultat humain attendu | Automatique / reste |
|---|---|---|---|
| Exploration/archéologie | SOURCE #184 observation GameTest, #279/#402 privés; MANQUANT station publique non spoiler | Regarder deux témoins indépendants, proposer une hypothèse et contre-test; choisir ignorer | Pose/collisions/états natifs prouvables, perception et interprétation humaines; aucun contenu d'auteur public |
| Base construite librement | PRÊT-ESSAI atelier Create 25576 uniquement mécanique, MANQUANT espace base autorisé | Choisir un usage libre de préparation/stockage; constater utilité sans construction imposée | Inventaires et retour durable, pas de mutation labo livré ni PNJ inventé |
| Recherche scientifique | SOURCE #184/#142/#153 et #508; MANQUANT boucle complète | Comparer observation, retour, partage puis expérience; constater état physique révisable | Traçabilité observation≠hypothèse≠preuve, mouvement réel et persistance, aucune récompense fictive |
| Activités asynchrones | MANQUANT banc de vie libre avec contributions et relecture | Déposer un objet facultatif, quitter puis revenir ou lire info nouvelle; aucun chapitre forcé | Transaction/idempotence/absence et persistance (#147/#158), pas de corvée ni blocage |
| Énigmes coop | SOURCE #190/#432 banc hors jeu natif partiel; train équipage gestes disponibles seulement | Deux postes coordonnés, observer l'effet réel et une alternative solo | Quatre vrais acteurs, attribution et garde distinctes, aucun fake player |
| Journal partagé | SOURCE #11/#101/#201 et #508; MANQUANT écran/hôte | Ajouter note facultative, distinguer conjecture, lire résumé sans spoiler | Cloison privé/public, absence/reconnexion/versionnage, permission et intégrité |
| Communications | Dépend #507, MANQUANT audio; ne pas doublonner | Essai audio #507 uniquement | Voir matrice #507 |
| Environnement systémique | PRÊT-ESSAI observer eau sub/bateau seulement, MANQUANT effet systémique qualifié | Choisir approche prudente et observer une variation réelle lorsqu'elle existe | Aucun courant/marée/pression simulé revendiqué, changements bornés/retour |
| Monde vivant | SOURCE #283, MANQUANT effet native Director | Rencontre non destructive, choisir continuer ou repartir | Consentement, état durable, aucun événement destructeur |
| Backlog | SOURCE #508 relié #124/#505 | Aucun joueur | Audit et priorités déjà livrés, actualiser preuves |
| Spécifications/matrice socle | SOURCE #508 et ce tableau | Aucun joueur | Compatibilité exacte, nouvelles dépendances non adoptées |
| Démo bout en bout | MANQUANT | Observation → retour → partage → expérience → résultat | Vrai état et persistance; modèle seul insuffisant |
| Intégration progressive | MANQUANT | Retour d'absence et libre activité, pas de jalon imposé | Preuves par sous-ticket, pas de promotion prématurée |
| Confidentialité | Exigence permanente | Aucun joueur à exposer | Aucun code/ressource/coordonnée/narration canonique dans public |

## #507 — audio de proximité et talkies (aucun mod imposé, aucune fonction audio livrée)
Station dédiée à construire après recherche/version/licence : « banc communications », deux passages proches/lointains, séparation de deux canaux, obstacles, retour de signal, réglage clair ; deux vrais clients consentants d'abord puis quatre. Les huit labos actuels ne permettent pas multi-PC et **ne contiennent pas le chat radio**. Ne pas demander à l'utilisateur de tester une fonctionnalité absente. Aucun réseau/port lancé ici, aucune émission RF, aucune voix enregistrée par défaut.
| Critère original | Profil | Action courte et résultat humain attendu | Automatique / reste |
|---|---|---|---|
| A1 micro/spatial/distance | MANQUANT | Deux vrais clients : parler près puis éloignement, silence hors portée | La réception audio réelle et distances observées; tests de routing sans voix réelle distincts |
| A2 naturel/occlusion | MANQUANT | Dire la même phrase à proximité puis derrière mur, comparer; ne pas promettre occlusion | Écoute humaine et coût; modèle mur seulement si retenu |
| A3 périphérique/volume/mute/PTT | MANQUANT | Couper micro, parler sans émission; activer puis vérifier volume et mute | État consentement, absence d'envoi; choix de périphériques client réels |
| B1 appareil/OnOff/fréquence | MANQUANT | Allumer, choisir canal affiché, éteindre | État serveur et persistance, pas d'objet décoratif |
| B2 même fréquence/hors portée | MANQUANT | Deux radios même fréquence hors proximité, autre fréquence silencieuse | Aucun flux vers destinataire non autorisé, preuve 2 puis 4 clients |
| B3 PTT distinct/semiduplex RX TX | MANQUANT | Parler simultanément à deux, observer contention et indicateurs | Règle d'arbitrage et pas d'écho |
| B4 portée/obstacles/dimensions/relais | MANQUANT | S'éloigner jusqu'à perte puis revenir, autre dimension seulement si qualifiée | Portée et transitions natives; aucun relais présumé |
| B5 variantes/batterie/brouillage | MANQUANT, extension | Optionnel comparer les usages, sans corvée | Tests bornes et repli seulement si adoptées |
| B6 signaux futurs | MANQUANT, extension hors canon | Signal fictif sur fréquence volontairement choisie, silence sur autres | Séparation voix/canon, aucune révélation publique |
| C1 filtre voix radio | MANQUANT | Écouter même phrase proximité puis radio et comparer intelligibilité | DSP synthétique sur fréquence/réponse/crête; vraie voix consentante distincte |
| C2 grésillement proportionné | MANQUANT | Forte/faible/nulle portée, bruit perceptible non assourdissant | Limites d'amplitude et silence, vraie perception séparée |
| C3 bip/squelch | MANQUANT | PTT pressé/relâché, vérifier début/fin sans doublon | Transitions RX/TX/réception et pas de bruit fantôme |
| C4 audio original/licence | MANQUANT assets qualifiés | Écouter contraste et volume sans fatigue | Provenance, droits, no clipping/range; préférence humaine |
| C5 pas de double lecture | MANQUANT | Deux joueurs proches utilisent radio; aucune double voix | Routing et écho mesurés |
| E1 2 puis 4 clients | MANQUANT multi-PC et audio | A/B près/loin; C autre fréquence, D éteint, C change canal | Vraie preuve d'écoute/routage, aucun substitut synthétique |
| E2 émission simultanée/portée/effets | MANQUANT | Court script PTT, contention, perte/retour, compare voix | Signaux synthétiques reproductibles, écoute réelle consentante |
| E3 déconnexion/redémarrage/dimension/mute | MANQUANT | Quitter/revenir, changer canal, radio/micro coupés | Garantie aucune fuite, permission, état/version, fallback texte |
| E4 latence/bande passante/performance | MANQUANT | Aucun long benchmark humain imposé, 1–3min d'écoute | Mesures réelles deux/quatre clients, baseline, lisibilité, rapport et profil |

## Incrément immédiatement prêt à essayer : #361 référence graphique des bancs existants
Le fichier `visual-lab-reference.json` propose sept mini-routes reproductibles par package exact et états visibles. C'est une fiche attachable au sélecteur/guide, pas un nouveau pack et pas une promesse de FPS. Le constructeur de reçu hors jeu refuse les métriques fictives et distingue shader/inconnu, FPS instantané, moyennes et 1% lows (ces deux derniers non acceptés dans ce mini reçu). Joueur : un seul banc si peu de temps, un screenshot de défaut éventuel, OK/KO/NT sur la ligne. Aucun nouveau mod, aucune intervention native ni modification de la carte.
