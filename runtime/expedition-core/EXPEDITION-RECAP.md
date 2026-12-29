# #521 / #56 — reprise choisie sans présentation automatique

Le lecteur fictif #101/#72 reste préservé. Le modèle #173 fournit déjà
SharedPhaseNotes.View et ses trois états de comparaison ; ce nouveau
raccord de l'overlay optionnel #724 les utilise directement, sans autre
registre, événement, connaissance ni faits de campagne.

Après une absence, aucune notification n'est produite.
/tlc-notes reprise est une entrée neutre : après l'attachement
authentifié préexistant, elle ne consulte aucune projection, aucun compte,
phase ni valeur, et n'affiche aucun détail d'audience. Le joueur peut partir,
ouvrir son carnet privé existant, demander le sommaire léger, ou choisir
le détail explicite déjà présent. /tlc-notes reprise sommaire [page]
présente uniquement les états des comparaisons effectivement partagées
avec l'audience actuelle ; aucune valeur, identité, ancienne audience,
coordonnée, révélation ou résultat de campagne. Les phases locales
strictement ordonnées ne constituent pas une chronologie mondiale ou
l'ordre des découvertes ; une comparaison incomplète signifie inconnue,
pas absence, ambiguë ne constitue pas un verdict, deux postes dans la
même phase ne prouvent ni simultanéité ni causalité. Le texte distingue
ces faits d'observation des conjectures qu'il ne tente pas de déduire.
Le détail des valeurs demeure l'action séparée et volontaire view.

Le scope existant reste obligatoire : commandes MessageArgument signées
du joueur natif, host dédié, niveau/connexion/attachment exacts et
identité de profil, quota carnet 1 par acteur/tick, projection native
courante seulement. Audience revérifiée avant/après projection puis
avant présentation. Pages bornées à 8 lignes et max 512 clés du modèle ;
aucune progression ou publication, aucun score ou journal parallèle.
Une audience modifiée ne peut pas récupérer l'ancienne projection,
même après une absence ; le carnet privé durable reste une voie
distincte, uniquement à son propriétaire et sans ordre chronologique.
C'est une contrainte de confidentialité, pas un oubli à contourner.

Le changement se trouve uniquement dans src/notebook optionnel.
Il est disponible si le carnet du host est explicitement sélectionné,
pas dans la preuve historique src/minecraft (inchangée) ni dans le
monde alpha. Aucun nouveau listener, accès disque, test ou activation.
La chronologie globale de campagne, les hypothèses saisies par le
joueur, cartes et photos restent distinctes et non implémentées ici.
Une future session humaine pourra vérifier absence/reconnexion,
choix sans révélation, lecture sommaire, lecture détaillée séparée et
changement d'audience, sans divulguer le canon.


## Filtrer volontairement sa reprise (#521, candidat source du 29 décembre)

Un absent n'a pas nécessairement envie de parcourir toutes les pages. Le même sommaire peut maintenant ne montrer que les **états** qu'il souhaite retrouver, par exemple les comparaisons à discuter ou celles où il manque une lecture partagée :

- `/tlc-notes reprise sommaire incompletes` : phases locales avec au moins un poste sans lecture partagée ; inconnu, non absent.
- `/tlc-notes reprise sommaire ambigues` : phases avec lectures partagées divergentes ; conclusion ouverte.
- `/tlc-notes reprise sommaire documentees` : phases où deux postes sont documentés, sans simultanéité ni causalité prouvée.
- La commande historique `/tlc-notes reprise sommaire [page]` garde tous les états. Pour chaque filtre, `[page]` peut suivre le mot choisi ; « Suite » conserve exactement ce filtre. Les pages sont calculées **après** filtrage, huit lignes au plus. Une page/filtre vide ne prouve rien sur le monde, ni même sur les autres catégories. Aucun compteur global, valeur, texte, identité, ancienne audience, coordonnée, indice automatique, résultat d'expérience, chronologie de campagne ou verdict n'est produit. Le détail `view` reste distinct et volontaire.

La commande neutre de départ ne consulte toujours aucune donnée. La lecture signée et bornée conserve le host, scope, session, listener, audience et quota de l'overlay historique. Le helper pur `RecapSummaryProjection` reçoit uniquement la projection autorisée `SharedPhaseNotes.View` et copie les couples (phase locale, état), jamais les sets de valeurs. Il vérifie la borne historique 512 et l'ordre strict, refuse une page invalide, et ne crée ni registre ni état durable. Avant d'afficher, l'overlay relit sur la même lane et le même tick l'intégralité de la projection **phase/état** actuelle ; une variation de ces lignes (y compris changement de filtre/page induit par rétractation) refuse la présentation. Une valeur changée laissant exactement les mêmes phases/états n'altère par définition aucun texte du sommaire. L'égalité de deux lectures ne prouve ni atomicité hors lane, ni lecture de valeur, ni absence de transitoires. Aucun nouveau callback de persistance, partage, cache, source d'auteur ou monde.

Source : main exact `798c7c876a3310d40c0577404279c0df6182cbda`. Le fichier historique de même nom dans `src/minecraft` et `SharedPhaseNotes.java` ne sont pas modifiés ; seule la source overlay notebook, un helper pur sélectionné dans cette bibliothèque inactive et le contrat de test hors jeu sont ajoutés/ajustés. Les tests de modèle synthétique vérifient choix, filtrage avant pagination, bornes, ordre, refus, immutabilité et distinction d'une variation d'état/d'une simple variation de valeur. **CI ordinaire hors jeu à constater sur la tête publiée**, aucune qualification de branche native, activation du carnet, ouverture de store, observation, partie, montage du canon ou modification d'alpha. La vraie lisibilité/absence/reconnexion, les cartes annotées, les photos et le partage continuent de relever de #521.

## Navigation dans le carnet sans ressaisie des commandes (#521)

Le menu neutre de reprise devient un petit tableau de navigation : le joueur choisit entre ses notes privées, un filtre du sommaire sans valeurs et le détail partagé. Sur chaque page du sommaire, il peut revenir en arrière ou avancer avec le filtre courant, revenir au menu neutre, ou choisir directement le rapprochement de son carnet avec une phase effectivement affichée. Cela évite de recopier des identifiants de phase longs et des commandes répétitives. Les phases apparaissent déjà dans le sommaire autorisé ; aucun identifiant supplémentaire, coordonnée, valeur, fait, déduction ou compte n'est fourni par cette navigation. Le détail partagé et le rapprochement sont explicitement signalés comme susceptibles de révéler des valeurs/déductions.

Chaque lien utilise uniquement `ClickEvent.Action.SUGGEST_COMMAND` : il prépare un texte modifiable dans la saisie de chat, ne l'exécute pas. Le joueur doit encore choisir de l'envoyer. Le texte de la commande reste aussi visible pour une saisie manuelle. Aucune suggestion destructive, mutation, nonce, identité ou autre données personnelles dans les liens ; pas de RUN_COMMAND, OPEN_URL ou nouveau canal. Le menu neutre ne lit toujours aucune projection ni donnée. Le helper pur produit les arguments du sommaire uniquement pour le filtre connu et une page dans la borne historique, ou ceux du rapprochement uniquement pour une ligne de la page autorisée déjà rendue. Retour/précédent/suivant ne révèlent pas un nouveau total et gardent le filtre. Les boutons/commandes restent des propositions de lecture : même un vieux message ne confère pas d'accès à un ancien public. Chaque demande envoyée passe par les commandes signées existantes, l'attachement courant et les autorisations déjà nécessaires ; le rapprochement relit la phase actuelle et ses droits, le sommaire sa projection filtrée, sans instantané de l'ancienne audience. Le guide indique cette limite au joueur avant le choix.

Source overlay notebook uniquement, base main `bda9e1f60dd215b0f561a343d92b809a0e5b5f46`. Aucun changement de route, du propriétaire durable, de la version des données, du groupe de sources ou de la logique de consentement. Les dix assertions synthétiques supplémentaires concernent la composition des arguments, les bornes, le filtre et l'appartenance de la phase affichée. L'ABI native du nouveau style de chat et son comportement réel restent non qualifiés ; aucun lancement, activation, envoi de vrai chat, monde, sauvegarde ou test joueur. CI ordinaire hors jeu seule applicable. #521 reste ouvert.
