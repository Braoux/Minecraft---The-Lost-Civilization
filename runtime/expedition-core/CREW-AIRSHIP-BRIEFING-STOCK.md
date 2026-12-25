# #120 / #729 — plan propriétaire de stock documentaire, sans écriture

Le catalogue matériel de six livres Vanilla de CrewAirshipBriefing est
réutilisé, sans réécriture du guide ni autre autorité. Le propriétaire
sélectionne explicitement un tonneau Vanilla dédié, à un quai relu sur
une nouvelle lignée, ainsi que l'identité exacte de l'entité de bloc et
un témoin de revue indépendant. La lignée doit différer de la lignée
historique protégée déclarée ; ce code n'authentifie pas à lui seul ces
preuves et ne prétend pas démontrer qu'un tonneau n'a jamais été utilisé.
L'historique de pose/occupation et l'absence de lien au stock7 doivent
être établis par le propriétaire dans une revue indépendante avant
emploi. Aucun sélecteur client, recherche de site ou coordonnée fournie
par le jeu.

La préparation vérifie le serveur dédié authentifié et son thread,
niveau enregistré, limites de construction, un seul chunk déjà chargé
avec niveau et position exacts, le vrai objet natif
BarrelBlockEntity exact (pas de sous-classe), type et état de bloc
Barrel exact fermé, identité de l'entité dans la map existante et
conteneur de 27 slots sans loot table ni seed de loot. Elle vérifie les
27 slots vides et répète ce contrôle après constitution des candidats.
Le chemin natif getBlockEntity(CHECK) n'est pas utilisé, car il peut
promouvoir NBT pending. RandomizableContainerBlockEntity.getItem
appelle unpackLootTable ; le gate strict de loot table null précède
chaque appel et son absence reste revalidée. Pas de chargement volontaire,
promotion de BE, génération, ouverture, lectern, inventaire joueur,
don, redstone ou mutation.

Le plan est une valeur bornée : slots proposés 0–5, cinq livres écrits et
un livre éditable, chacun de compte 1, comparés par ItemStack.matches
au même catalogue exact indépendamment reconstruit en mémoire.
Le plan ne retient aucun ItemStack ni graphe Component : ItemStack.copy
peut partager des valeurs Component mutables. Chaque lecture des six
livres reconstruit donc les composants littéraux neufs via le catalogue
#729, les compare à une deuxième construction indépendante et retourne
uniquement le nouveau matériel. Une mutation d'un résultat ne peut pas
atteindre une construction ultérieure. Aucune référence à l'entité
de bloc ou à l'emplacement n'est exposée. Un contrôle stillEmpty
optionnel exige le même objet de revue et la même identité native,
mais ne réserve rien. Il n'existe aucun apply, setItem, spawn/give,
écriture, événement, droit d'accès, attribution de poste ou restauration
implicite. Un plan expiré ou non vide est à refuser ; une égalité de
l'inventaire présent ne prouve pas l'absence d'occupation passée.

Un futur lot propriétaire distinct devra établir l'historique exact
et la lignée indépendante, une fenêtre d'accès exclusive et les
garanties de commit/rollback avant toute écriture ; pas d'acceptation
sur le stock7 historique, pas de lectern même vide. Cette source
n'est pas activée : aucune préparation native exécutée, aucune
constitution de stock dans Minecraft, aucun test de jeu.
