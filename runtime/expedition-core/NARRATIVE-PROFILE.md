# Profil narratif volontaire — contrat pur (#277, #121)

**Statut :** prototype de modèle, non activé, indépendant de Minecraft et du canon.

## Contrat et limites

- Une instance par joueur et campagne, liée aux UUID opaques fournis par un hôte serveur authentifié. Aucun registre de joueurs ni agrégat collectif, aucune collecte passive/tick/chat, aucune inférence psychologique. L'hôte doit authentifier l'acteur et certifier une interaction personnelle dans une occasion autorisée : la classe seule ne prouve pas une interaction Minecraft. Un vote collectif ne constitue pas un choix personnel.
- Par défaut neutre. L'accord individuel explicite ouvre une époque ; le retrait efface les choix, et le reset volontaire efface sans modifier l'accord. Les époques empêchent un choix en vol de réintroduire l'historique après retrait ou reset. L'identifiant de contexte fait office de clé stable d'idempotence dans une époque. Même choix rejoué : no-op ; autre choix pour la même occasion : refus. Un contexte nouveau peut faire évoluer le profil. Aucun gain répétable.
- Catalogue révisé et immuable : choix positifs seuls (1–3 points, 1–3 axes) ; 10 axes ; au plus 64 contextes, 8 choix par contexte, 32 archétypes. Exemple séparé : 16 archétypes et 8 occasions abstraites, chaque paire d'axes accessible dans deux contextes différents. L'exemple n'est pas une grille de prologue adoptée. Pas de hiérarchie morale, de bonus, classe, déverrouillage mécanique ni restriction de poste.
- Un archétype exige deux contextes distincts **pour chacun** de ses deux axes. Sa force est le minimum des deux sommes positives (borne 192 par axe). Les contextes non répondus, refusés et ambigus n'apportent pas de preuve et ne pénalisent pas. Une seule décision ne peut produire de profil. Classement déterministe : meilleur unique, second unique facultatif ; deux meilleurs à égalité = hybride sans ordre de préférence, plus de deux = indéterminé. Un profil neutre volontaire est différent d'un profil consenti indéterminé.
- Le seul résultat est un profil **personnel**, à réserver à son propriétaire. Les scores et l'historique n'ont pas d'API de projection ; les labels sont masqués dans le toString. Les UUID passés en argument ne sont pas une preuve d'identité : l'adaptateur doit les dériver de la connexion authentifiée, ne jamais accepter une identité client, ne jamais publier le résultat dans le carnet commun, chat, logs ou paquets de diffusion. Deux joueurs peuvent partager le même archétype indépendamment. Les données réelles ne doivent pas apparaître dans les tests.

## Vérification

Depuis la racine, Java 21 :

```sh
mkdir -p /tmp/tlc-expedition-tests
javac --release 21 -d /tmp/tlc-expedition-tests runtime/expedition-core/src/main/java/fr/tlc/expedition/core/*.java runtime/expedition-core/model-tests/NarrativeProfileTest.java
java -cp /tmp/tlc-expedition-tests NarrativeProfileTest
```

La CI doit exécuter explicitement NarrativeProfileTest, pas seulement le compiler. Fixtures : 16 résultats atteignables avec deux contextes, ordres inversés, plusieurs acteurs, absence/refus/passif/collectif, rejouabilité, conflit, retrait/reset et choix périmés, égalités et profil indéterminé, variantes et bornes. Aucun test serveur ou humain n'est couvert par ce lot.

## Étape suivante

Après preuve et revue du contrat : intégrer un stockage **privé** versionné dans le mécanisme de sauvegarde existant (identité du catalogue, migration additive de contextes, scope joueur/campagne, conservation des époques, retrait avec suppression effective). Ne pas créer un deuxième stockage concurrent ni réutiliser tel quel le journal collectif des faits narratifs. Une migration qui change une interprétation doit être explicite, pas silencieuse. Puis adaptateur autoritatif pour deux ou trois décisions réelles sur copie privée, opt-in/opt-out diégétique accessible et rattrapage facultatif. Vérifier faux événements, confidentialité réseau, redémarrage, signalement d'une absence, choix concurrents, interactions personnelles non essentielles. La sélection de contenu et les dilemmes restent des systèmes séparés ; aucun profil n'est un prérequis obligatoire. #75 figé et équipage #120 restent indépendants. Qualification humaine de la tension, du rythme et de la discrétion du dispositif indispensable.


**Vérification locale (23/12/2026)** : 277 assertions passées sous Java 21 (module compilateur, cible 21). La CI exécute explicitement le test avec l'ensemble des modèles. Revue indépendante sans P1 pour le modèle inerte ; aucune authentification, persistance, interaction en jeu ou perception humaine revendiquée.
