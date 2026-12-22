# Runtime géographique générique (candidat 0.1.1)
 
Ce module interne enregistre des codecs NeoForge 1.21.1 pour des champs de densité bornés et un délégué de biomes. Il n'inclut **aucune** graine, coordonnée, carte, vérité narrative, sauvegarde, configuration de campagne ou JAR tiers. Il ne modifie aucun bloc en jeu et ne fournit aucun mécanisme de migration. La génération n'est utilisable que sur un nouveau monde avec des données d'auteur séparées et explicitement validées.

Build avec Java 21 et Gradle 9.2.1 : `gradle --no-daemon jar`. La version exacte 0.1.1 a été compilée et utilisée sur des serveurs isolés du Core avec des fixtures privées. Les observations natives concernent des échantillons bornés de relief et de biome, pas une carte officielle, un véhicule, une vraie traversée ou un rendu client. Les JAR tiers ne sont pas redistribués.

Le contrat synthétique `tools/atlas-corridor-contract.py` est indépendant : il teste des profils et bandes d'influence de démonstration ; aucune qualification de génération de ce nouveau profil ou de pose d'ouvrage n'en découle. Le runtime de campagne volontaire reste séparé et ses données ne sont pas publiées.

## Incrément candidat 0.1.2 (#123)

Nouveau codec optionnel de poids borné en trois dimensions pour réserver un profil d'auteur **à la création d'un nouveau monde**. Il n'est référencé par aucun preset public et n'effectue aucune action dans un monde existant. Le champ retourne zéro hors enveloppe et hors bande verticale ; le profil est immuable et limité. Le code est testé hors jeu sur une fixture inventée. La CI compile le codec, sans lancer un serveur depuis une PR. La réalisation exacte du relief, les effets de voisinage, la conservation de la géologie et du drainage, le gabarit d'un vrai véhicule et la circulation ne sont pas prouvés par ces tests. Aucun corridor ni carte officielle n'est adopté.
