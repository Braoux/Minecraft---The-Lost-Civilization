# #521 — comparaison volontaire des cartes tenues, incrément natif

Première fonction concrète de cartographie : le joueur tient ses deux
cartes remplies Vanilla et demande /tlc-cartes comparer. La réponse
personnelle vérifie uniquement les objets réellement tenus : carte
remplie ou non, composant MapId présent et non négatif (validité syntaxique uniquement,
pas existence des données natives), traitement Vanilla
en attente refusé, même référence ou références distinctes. L'identifiant
n'est jamais affiché. Si une seule carte est tenue, le guide explique
comment préparer la comparaison. L'entrée /tlc-cartes aide ne consulte
rien. Les références distinctes ne prouvent pas des territoires distincts,
et la possession ne vaut pas accord de partage. Aucune copie, mise à
jour, bloc, décor, couleur, pixel, coordonnée, nom de repère, suivi
automatique, inventaire entier ni donnée d'autre joueur n'est consulté.

**Limite native vérifiée statiquement :** MapItem.getSavedData(MapId,Level)
délègue à ServerLevel.getMapData, qui appelle DimensionDataStorage.get
sur le stockage de l'Overworld. Dans l'ABI exacte NeoForge 21.1.268,
une absence du cache déclenche readSavedData, puis insertion au cache.
MapItemSavedData.load rétablit bannières et cadres par addDecoration,
qui peut appeler setDecorationsDirty puis SavedData.setDirty().
Cette voie n'est donc pas suffisante pour garantir une consultation
sans modification. Le cache est privé, sans peek public. Ce lot refuse
d'appeler ce getter, reflection/AT ou lecture brute du disque. Échelle,
verrouillage, même zone ou autre région restent expressément non vérifiés
et non affichés. L'infobulle Vanilla avancée peut déjà montrer l'échelle
et l'état verrouillé si ses données sont disponibles ; la comparaison
visuelle et le partage volontaire restent au joueur. Aucun ID, texte
d'infobulle brut ou état issu d'une autre carte n'est récupéré ici.
Une future intégration native cache-only réellement read-only sera une
condition distincte avant tout comparatif de cadrage/échelle/verrouillage.

Le host est le seul à pouvoir enregistrer la route, une fois, sur
l'exact dispatcher dédié courant, sans écrasement ni activation
automatique. Signature MessageArgument d'un ServerPlayer authentifié,
non FakePlayer, niveau, profil, listener réciproque et PlayerList exacts.
Un reload invalide l'ancien guide, comme #512. Quota éphémère au plus
256 UUID d'acteurs retenus temporairement dans le seul quota et une
demande/tick/acteur ; aucun registre de cartes, télémétrie de position
ou persistance d'identité. Les objets des deux mains et leurs
composants sont revérifiés avant réponse privée. Rien ne s'affiche
sans choix. Pas de nouveau monde/mod, pas de publication de carnet ou
consentement inféré, pas de capture de données, pas de transfert.
Le partage collaboratif annoté, la photo, la persistance et la
validation joueur restent ouverts. Source non activée, aucun test
natif/exécution de Minecraft ou stockage ici.

Une référence de même objet ItemStack dans les deux mains n'est pas
deux objets distincts : comparaison refusée. Une exception de garde
ou de lecture provoque un refus neutre, aucun détail émis si l'acteur
ne peut plus être authentifié.
