# #289 — qualification terrestre native, résultat non établi

Date : 23 décembre 2026, [run 51300414805](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51300414805), job 158473760479, source exacte `6b1ab829e01665034cf84159530019c4e438066b`, enveloppe unique `f5f5d649425bfedee573b8a71575610289fa0917`.

- Garde événement et révision acceptés ; Core exact, 13 ABI incluant extension et JOML, staging, préchargement et résolution offline réussis ; classes/structures attendues dans le JAR, SHA fixture exact.
- Exécution du processus GameTest : code 1, verdict conservateur `TLC_GROUND289_NOT_PROVEN reason=GAME_OR_LAUNCH_FAILED`, catégories inconnues ; seul marqueur `PRECONTAINER` observé. Pas de `BUILD_PAIR`, aucun assemblage de la paire, échantillon de RPM, déplacement, traction, retour, reset ou joueur prouvé.
- La cause précise ne peut être déduite des sorties bornées. L'usine actuelle vérifie un conteneur Sable et l'origine du contrôleur avant assemblage : distinguer lookup nul/exception, liste des sublevels, occupation, fraîcheur et origine. Ne pas traiter l'échec comme une absence de traction.
- Correctif de diagnostic uniquement : étapes et quantités bornées, refus à cause énumérée, aucun message brut et aucune modification des préconditions ou seuils. 13 cas synthétiques du parseur, incluant marqueurs absents ou malformés et donnée brute interdite, et contrôle Bash OK localement. Le nouveau Java doit compiler avant tout runtime. Une exécution exacte fraîche et revue pourra isoler l'étape ; pas de relance du wrapper précédent.

Cette preuve n'est pas une qualification du véhicule ; #289 et #38 restent ouverts. Le laboratoire Create #284 reste indépendant.

## Diagnostic ciblé puis alternative de liaison publique

[Run 51302791607](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51302791607), job 158481807687, source `2fc9bcde4646d1dab822f73f27e74b394582fdab`, enveloppe `f7498e020950510b23d76a5e46003432ed9e8628` : mêmes gardes ABI/Core et préparation réussies, `PRECONTAINER`, puis `SETUP_REFUSED step=CONTAINER_LOOKUP cause=GUARD_OR_OTHER`, code 1. Pas d'assemblage. Le run traction #69 (50857289807) n'a pas publié une preuve de conteneur ; la preuve pneus #61 réussie utilise l'API d'assemblage, qui appelle directement le même overload statique `getContainer(ServerLevel)` d'après le bytecode Sable exact.

Hypothèse ciblée : la recherche réflexive `Class.getMethod` sur une classe comportant aussi un overload client peut résoudre des descripteurs inappropriés au serveur. Non démontré. Alternative : `MethodHandles.publicLookup`, sélectionner le descripteur statique exact serveur, puis méthodes virtuelles exactes pour niveau, liste et occupation ; vérifier conteneur non null, appartenance au même niveau et zéro emplacement avant la même logique d'assemblage. Aucun contournement d'accès module, lookup privé, setAccessible ou récupération de secours. Nouveaux marqueurs séparés, refus classifiés ; 27 cas parseur synthétiques testés, pin Java et ABI mis à jour. La compilation et le test natif demeurent requis. Aucun changement de seuil de mouvement ni preuve de traction.
