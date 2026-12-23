# #289 — qualification terrestre native, résultat non établi

Date : 23 décembre 2026, [run 51300414805](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51300414805), job 158473760479, source exacte `6b1ab829e01665034cf84159530019c4e438066b`, enveloppe unique `f5f5d649425bfedee573b8a71575610289fa0917`.

- Garde événement et révision acceptés ; Core exact, 13 ABI incluant extension et JOML, staging, préchargement et résolution offline réussis ; classes/structures attendues dans le JAR, SHA fixture exact.
- Exécution du processus GameTest : code 1, verdict conservateur `TLC_GROUND289_NOT_PROVEN reason=GAME_OR_LAUNCH_FAILED`, catégories inconnues ; seul marqueur `PRECONTAINER` observé. Pas de `BUILD_PAIR`, aucun assemblage de la paire, échantillon de RPM, déplacement, traction, retour, reset ou joueur prouvé.
- La cause précise ne peut être déduite des sorties bornées. L'usine actuelle vérifie un conteneur Sable et l'origine du contrôleur avant assemblage : distinguer lookup nul/exception, liste des sublevels, occupation, fraîcheur et origine. Ne pas traiter l'échec comme une absence de traction.
- Correctif de diagnostic uniquement : étapes et quantités bornées, refus à cause énumérée, aucun message brut et aucune modification des préconditions ou seuils. 13 cas synthétiques du parseur, incluant marqueurs absents ou malformés et donnée brute interdite, et contrôle Bash OK localement. Le nouveau Java doit compiler avant tout runtime. Une exécution exacte fraîche et revue pourra isoler l'étape ; pas de relance du wrapper précédent.

Cette preuve n'est pas une qualification du véhicule ; #289 et #38 restent ouverts. Le laboratoire Create #284 reste indépendant.
