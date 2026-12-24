# #546 / #289 / #407 — propriétaire schéma7, source verrouillée

Le monde schéma7 regroupe les véhicules, dont le châssis F 64 RPM et le grand dirigeable, en **une unique** sauvegarde synthétique. Le propriétaire précédent stock64 schéma5 et son archive restent immuables. Aucune substitution ou activation d'une vieille preuve.

- `stock7_lineage.py` : format dédié `TLC_NATIVE_PLAYER_3` qui lie les empreintes exactes archive/proof/provenance, le commit source, le profil et l'identité monde/rail. La preuve locale est un SHA, **pas** un faux identifiant de run GitHub. `READY=false` et tout appel active refusé.
- `stock7_access_roster.py` : strict import du TAR dans une copie temporaire privée (pas un monde propriétaire), 10 reçus, 12 UUID, quatre slots séparés, seul le header `TLC_STOCK_ACCESS_7` est produit. Le futur lanceur doit appeler exclusivement `from_approved_archive`, puis épingler ses octets exacts et le seal ; `make` est une sérialisation, pas une autorisation.
- `StockReadback.java` : preserve les lectures existantes train/sol/naval/spatial et associe chaque UUID à **son** slot natif Sable (getSubLevel, plot owner et occupancy). Lecture ciblée du quatrième corps à l'arrêt, ancre et huit coins ≤0,005, six chunks, vitesses natives bornées, deux moteurs256 et commandes/propulseurs arrêtés, chauffe91/portance/gaz nuls, toit/amarrage rétractés. Pas de nouvel oracle exhaustif 698 cellules/quai, de manipulation, de preuve de vol ou de joueur.
- `owner_sources.py` : dérive les sources exactes révisées stock64, contrat seal/provenance distinct et matériau 29 points, ajoute uniquement les six chunks du dirigeable pour le readback initial. Les anciennes règles d'authentification, whitelist, profil sécurisé effectif, absence d'OP, contraintes de corps et de mouvement restent en place. `ACTIVATION=false`, `STOCK_ROUTES_ACTIVE=false`, `TARGET_TRIAL_ACTIVE=false` ; aucun nouveau menu/route ou événement narratif. Le prochain essai ciblé doit conserver les routes voiture+train existantes et ne débloquer grand dirigeable qu'après vrai contrôle spécifique.

**Résultats 24/12 20h42** : import réel strict + roster 1221 octets/10 reçus, aucun monde conservé par le sérialiseur ; quatre tests roster + trois tests owner. Java21 réel `TLC_STOCK7_LOCKED_COMPILE_PASS`, 52 classes exactes (même roster), 105 fichiers Core, neuf JAR union + 17 imbriqués compile-only, source inchangée, zéro activation/acteur. Revue indépendante GO, aucune autorité de joueur, aucun serveur lancé par ce lot.

```sh
python -B lab/playable/unified/native/player/stock7/test_stock7_access_roster.py
python -B lab/playable/unified/native/player/stock7/test_owner_sources.py
python -B lab/playable/unified/native/player/stock7/compile_locked.py --runtime /CHEMIN/CORE --union-cache /CHEMIN/UNION --java-home /CHEMIN/JDK21
```

**Prochain :** preuve native indépendante des nouveaux readbacks à partir du TAR restauré, puis compilation/activation privée sous autorité distincte du futur propriétaire et raccord conditionnel au lanceur unique (nouvelle instance de test séparée de toute sauvegarde existante, pas de nouveau profil joueur). Ne pas contourner les gardes d'authentification, ne pas promouvoir les preuves closes en qualification client/joueur. Le mode réellement connecté, les contrôles du grand dirigeable et ses quatre postes demeurent ouverts. Alpha campagne indépendante.
