# #259 — Premier effet conditionnel natif, preuve nominale

**Vérifié** par le run [51173169432](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51173169432), job [158048067748](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51173169432/job/158048067748), le 22 décembre 2026. Head exact [642d2f14](https://github.com/Braoux/Minecraft---The-Lost-Civilization/commit/642d2f14ac2ebfcc0c60568b74dfda1da7f655d4), parent source immuable [ef5badbd](https://github.com/Braoux/Minecraft---The-Lost-Civilization/commit/ef5badbd44ecf7603e0043a39d87090547071527), seul commit d'activation sur branche CI dédiée, non fusionné sur main. Garde d'événement/owner/ref/parent/empreintes réussie ; exécution unique GitHub-hosted Linux, droits du jeton contents:read, préfetch officiel séparé, puis réseau et PID isolés, loopback seul, sans acteur, port public ou secret. Exact Minecraft 1.21.1 / NeoForge 21.1.268 / Create 6.0.10 / Sable 2.0.6 / Aeronautics 1.3.3, source modèle/codec/dépôt pinée. Aucun monde privé, sauvegarde jouée ni scénario.

## Résultat réellement exécuté

Les sorties de job, pas seulement la présence du workflow, contiennent exactement les trois marqueurs de résultat :

- `TLC_259 PASS_STAGE branches=2 effects=1 settled=1`
- `TLC_259 PASS_CLONE effects=0 receipt=1 digest_unchanged=1`
- `TLC_259 COMPLETE clean_clone=1 source_unchanged=1`

Le processus a testé les deux voies d'éligibilité alternatives avec un témoin commun sur vrais blocs synthétiques (absence du commun et commun seul refusés) ; une seule voie a été autorisée par le harnais de maintenance. Les blocs de témoin initialement posés par le banc sont distincts de l'effet. Préflight de cible vide, sans entité de bloc ; enregistrement puis relecture du PENDING avant mutation. Un changement de bloc réel, relecture exacte de cible et maintien des témoins ; règlement du reçu dans le registre sauvegardé. Le vérificateur de terrain est instrumenté dans le même processus, pas un acteur indépendant.

Après arrêt et sauvegarde propre, clone séparé et byte-exact de l'état fermé/registre ; seconde ouverture, relecture du bloc et du reçu, rejeu qui ne fait aucune nouvelle pose ni sauvegarde du registre. Digest de registre inchangé et source fermée préservée. Jobs et étapes success, aucune preuve d'authentification joueur ou de commande cliente.

## Décision de suite

Le **cas nominal d'un premier effet et de sa persistance** est validé. Ce n'est pas une transaction atomique entre fichiers et blocs, une garantie après coupure/crash ni une validation d'autorité d'un joueur. Les refus d'éligibilité exercés ne couvrent pas encore toutes les protections concurrentes et l'effet inconnu ou partiellement appliqué. La tranche distincte [#268](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/268) conserve explicitement les essais d'interruption, réconciliation sans relance, absence d'effet prouvée, contradictions et refus d'autorité/protection non vérifiés ici. #244 reste distinct pour l'authentification. Aucun événement de campagne activé, ni crédit ni promotion. Ne pas réarmer cette exécution nominale.
