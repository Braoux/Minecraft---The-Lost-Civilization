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
