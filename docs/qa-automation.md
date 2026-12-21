# P0 — Assurance qualité automatisée

Responsable : chantier [#32](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/32). Priorité avant le monde officiel ; les essais d’extensions restent distincts et ne changent pas le Core. Les qualifications doivent avancer avec le minimum d’interventions de l’opérateur.

## Une preuve par niveau

| Niveau | Environnement et test | Ne prouve pas |
|---|---|---|
| Q0 Artefacts | CI sans jeu : exactitude des versions, tailles et empreintes ; archives hermétiques, tests de contrats et réponses simulées | Démarrage, jeu ni compatibilité physique |
| Q1 Serveur réel | GitHub Actions standard sur révision approuvée ; Docker épinglé, NeoForge 21.1.268, monde neuf ; `Done` et liste d’artefacts sur la même exécution | Initialisation fonctionnelle de tous les mods, client |
| Q2 GameTest réel | [GameTest de NeoForge 1.21.1](https://docs.neoforged.net/docs/1.21.1/misc/gametest/) : module Java 21 de test, formats et dossiers de cette version, structures NBT originales ; assertion sur état de blocs, puis Sable et état coopératif | Un client connecté, graphique ou session à deux |
| Q3 Jeu serveur réel | Monde jetable : poser, assembler, mesurer un déplacement horizontal ; comparer à un témoin non motorisé ; vérifier identité, chunks et état avant/après redémarrage | Rendement GTX, authentification client ou passager réel |
| Q4 Intégration client | Instances Java NeoForge et mods identiques, comptes autorisés distincts, réseau privé et whitelist ; négociation, passager, caméra et synchronisation, retour de C | Rendement sur les machines de référence |
| Q5 Matériel | Jeu à 1080p sur les PC concernés, parcours identique, option sans shader et trois mesures comparables ; viser 60 FPS moyens et 1 % bas ≥40, sans extrapoler depuis la CI | Performances de tous les mondes ou sous toutes les charges |

TLC Test Harness est un mod **interne au test**, absent du pack des joueurs. Une scène minimale, une raison vérifiable de réussite et un diagnostic séparé par échec. Pas d’assets amont recopiés. Les tests de physique distinguent présence, assemblage, traction motorisée et persistance ; le nombre de structures seules ne prouve pas le déplacement. Une simple chute ou une téléportation n’est pas un roulage. Prioriser un mécanisme Create et un véhicule rectiligne court ; Deep Seas reste un profil distinct et la plongée est une épreuve à part. Les passagers ne sont pas prouvés par FakePlayer.

## Ordre d’adoption

1. **Serveur hébergé** : finir la qualification de la pose/assemblage du rig #24, puis vérifier arrêt, reprise et sauvegarde avec copie de monde et comparaison ciblée. Le grand test d’endurance est rare et borné ; les contrôles rapides restent fréquents.
2. **Harness** : compiler et exécuter une première scène minimale d’origine avec les API de 1.21.1. Enchaîner état de bloc, Create, identité de sous-niveau, comparaison témoin/énergie, puis Deep Seas. Conserver des seuils/ticks et seeds reproductibles avant de généraliser.
3. **Progression et sauvegarde** : distinguer assertions de modèle, chargement du datapack et vrais joueurs ; pour restauration, rouvrir dans un second monde et comparer inventaire, construction et journal. Préparer une attente bornée et un code d’échec explicite.
4. **Clients** : les [payloads NeoForge](https://docs.neoforged.net/docs/1.21.1/networking/payload/) de configuration et de jeu font partie du test. Un client de protocole vanilla est un contrôle négatif, pas une preuve d’interopérabilité moddé. Un FakePlayer peut exercer une règle serveur ; tester au moins deux vrais clients moddés autorisés pour la synchronisation lorsque le protocole est stabilisé. Pas d’automatisation de connexion à des comptes personnels ni stockage de mots de passe dans le dépôt. Un client sous rendu logiciel éventuel ne remplace jamais le test GTX 1660 Ti.
5. **VM seulement en dernier recours** : essayer d’abord GitHub Actions standard (gratuit pour un dépôt public selon la [tarification GitHub](https://docs.github.com/en/billing/concepts/product-billing/github-actions)) et l’environnement cloud disponible ; celui-ci a Java mais aucun Docker/Podman/QEMU/KVM observé dans l’étude initiale. Un échec de faisabilité doit être chiffré et documenté avant d’envisager une autre infrastructure.

## Déclenchement et isolation

- Les PR, forks et dépendances non approuvés ne déclenchent que les contrôles non privilégiés existants. L’essai réel s’exécute sur branche/révision autorisée, hôte GitHub standard éphémère, droits de lecture uniquement, actions et image épinglées, aucun port publié, aucun vrai monde et aucun secret utilisateur. Pour une délégation d’acceptation liée à la licence Minecraft, le [texte officiel](https://www.minecraft.net/eula), le projet et les conditions propres au run font foi ; ne pas étendre à d’autres logiciels, services ou textes modifiés. Ne pas assouplir les conditions pour faire passer un échec.
- S’il faut un runner auto-hébergé : suivre le [guide de sécurité GitHub](https://docs.github.com/en/actions/reference/security/secure-use). Jamais sur les évènements de PR de ce dépôt public, ni sur un poste personnel. Prévoir un dépôt d’infrastructure privé et séparé, workflow déclenché par un opérateur autorisé, révisions et empreintes contrôlées avant exécution, VM jetable/snapshot neuf à chaque job, aucun jeton permanent ni montage partagé, egress limité et destruction en fin de job. Une création de dépôt privé, une permission supplémentaire ou un abonnement n’est pas implicite.
- Journal compact seulement : révision, profil, Java/NeoForge et empreintes, seed et cadence, preuve source avant/après, résultat et temps, limites ; journaux techniques filtrés de secrets, adresses et identifiants, rétention courte. Une erreur de test doit rester distincte d’un problème d’hôte ou d’installation. Ne jamais présenter un cas simulé comme un test réel.

Le premier lancement ciblé n’établit pas le taux de stabilité ni la qualité du modpack. Les portes restent séparées dans la [matrice](compatibility-matrix.md).
