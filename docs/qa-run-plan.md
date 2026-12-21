# Plan local d’une exécution QA

`python3 tools/qa-run-plan.py < demande.json` émet un seul plan JSON borné sans
réseau, sans créer de branche ou de workflow et sans exécuter le jeu.
La demande JSON contient seulement `suite` (core-rig, core-restart,
core-archive-restore ou gametest-baseline), `repository` (dépôt canonique),
`ref` (branche qa/ avec nonce de 32 hexadécimaux), `base_commit` (SHA Git complet),
`runtime_digest` (SHA-256 du fichier de lancement examiné) et `deadline`
(UTC seconde, au plus 24 h dans le futur).

Le plan fixe un runner Ubuntu GitHub en lecture seule, sans fork, déclencheur
de PR, runner personnel, identifiant permanent ni port public. Ces contraintes
ne sont pas des contrôles d’exécution : le générateur ne peut pas garantir
la disponibilité de la branche, la conformité du fichier, un droit de
lancement ou l’acceptation d’une licence. Une autorité habilitée doit encore confirmer
le mandat, le périmètre et les éléments figés avant tout déclenchement distinct.
Aucun champ d’autorisation ou d’acceptation de licence n’est accepté.

Tests hors ligne : `python3 -B tests/test_qa_run_plan.py`.
