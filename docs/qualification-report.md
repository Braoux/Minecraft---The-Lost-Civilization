# Contrat de rapport de qualification v1

`python3 tools/qualification-report.py < tests/qualification-report.lab03.pending.json`
valide le format et les règles ci-dessous, pas la réalité des observations, une validation
humaine ou l'adoption d'une version. Le code de sortie est 0 si valide, 2 sinon.

- `revision` : SHA Git complet de la révision testée ; `profile` et `scenario` : identifiants.
- `artifact` : empreinte SHA-256 préfixée par `sha256:` quand une observation est revendiquée.
  Un rapport `not_run` peut mentionner `pending-unselected` sans inventer d'empreinte.
- `level` : `offline`, `synthetic`, `real-server`, `real-client`, `hardware`. Un rapport
  ne mélange pas ces niveaux. Le niveau d'un rapport `not_run` est le niveau attendu.
- `result` : `pass`, `fail`, `not_run` ou `partial`. Documenter les limites ou ce qui
  manque ; aucune observation en `not_run`, aucune réussite déduite d'un autre niveau.
- Une observation a un identifiant unique, une provenance résumée par un identifiant
  (`source`, pas le journal brut), une catégorie et un résultat `pass` ou `fail`.
  Un état du monde ou une mesure matérielle exige en plus un témoin ou un protocole
  de référence (`control`). Un journal serveur atteste seulement du signal déclaré.
- LAB-03 agrégé reste au plus `partial` après une observation serveur : une preuve
  serveur seule ne couvre pas les interactions à deux joueurs. Le format v1 refuse
  `pass` pour LAB-03. Pour le sous-scénario `LAB-03-SERVER`, un `pass` exige l'état
  du monde d'un vrai serveur pour `powered-motion` et `restart-persistence`, pas
  deux marqueurs de journal.
  Les identifiants ne sont pas un substitut à l'inspection des preuves.

Vérifications hors jeu : `python3 -B tests/test_qualification_report.py`.
Ne pas mettre de journaux bruts, de noms de comptes ou de secrets dans un rapport.
