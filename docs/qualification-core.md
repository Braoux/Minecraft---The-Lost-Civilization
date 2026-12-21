# Qualification documentaire du socle — 21 décembre 2026

Aucun test réel. Les versions du dépôt de développement ne constituent pas un verrou de versions publiées.

- [Aeronautics](https://modrinth.com/mod/create-aeronautics) : NeoForge 1.21.1 client et serveur, dépend de Create et Sable ; problèmes visuels Iris annoncés ; Simulated Project License (texte exact à examiner).
- [Deep Seas](https://modrinth.com/mod/create-deep-seas) : bêta, NeoForge 1.21.1 client et serveur ; dépend de Create, Aeronautics et Sable ; support Complementary annoncé depuis 3.4.1 ; licence ARR, pas de redistribution directe. La dimension Abyss future ne constitue pas une fonctionnalité acquise.
- [Sable](https://github.com/ryanhcode/sable) : avertissement explicite sur les conflits de mixins ; PolyForm Shield 1.0.0, obligations de notices et restriction concurrentielle.
- [Configuration de développement Sable](https://github.com/ryanhcode/sable/blob/main/gradle.properties) : Sable 2.0.7, Java 21, NeoForge 21.1.228, Create 6.0.10-280, Sodium 0.8.14-beta.3, Iris 1.8.14-beta.1, Sable Companion 1.6.0. Ne pas présumer que ces builds sont publiés ou compatibles avec les versions Deep Seas disponibles.
- [Métadonnées NeoForge Sable](https://github.com/ryanhcode/sable/blob/main/neoforge/src/main/resources/META-INF/neoforge.mods.toml) : contrainte minimale Sodium issue du build, restrictions Lithium et Sable Companion ; vérifier les métadonnées des artefacts publiés.
- [Changelog Deep Seas](https://modrinth.com/mod/create-deep-seas/changelog) : correctifs historiques serveur dédié, synchronisation et rendu ; tests de non-régression nécessaires.

## Décision réversible
Tester d'abord Create/Sable/Aeronautics sans shader, puis Deep Seas, puis Sodium, puis Iris et Complementary. Distant Horizons et autres optimisations différés. Ne pas ajouter de second moteur physique.

## Reste à faire
Identifier les artefacts publiés exacts et leurs dépendances transitives, vérifier licence Create et texte Aeronautics, vérifier règles de distribution via manifeste, enregistrer les empreintes, construire le laboratoire. Ticket #3 reste ouvert.

## Distribution — décision de prudence (21 décembre 2026)

- [Create](https://github.com/Creators-of-Create/Create/blob/mc1.21.1/dev/LICENSE.md) et [Aeronautics](https://github.com/Creators-of-Aeronautics/Simulated-Project/blob/main/LICENSE.md) : les sources amont distinguent code MIT et assets réservés. Ne pas traiter leurs JAR complets comme redistribuables sous MIT.
- [Sable](https://github.com/ryanhcode/sable/blob/main/LICENSE.md) : PolyForm Shield 1.0.0, obligations de notices en cas de copie et exclusion des usages concurrents. [Deep Seas](https://modrinth.com/mod/create-deep-seas) : artefact tiers réservé ; reste isolé du socle.
- Le dépôt et les archives du projet ne doivent contenir ni JAR, ni assets tiers copiés. Préférer un [manifeste .mrpack](https://support.modrinth.com/en/articles/8802351-modrinth-modpack-format-mrpack) avec URL de distribution de l’éditeur, empreintes SHA-1/SHA-512 requises par le format et déclarations client/serveur explicites. Une URL publiée ne vaut pas autorisation de republier l’artefact.
- Ce point documente les politiques amont, pas encore les exceptions d’une version exacte ni l’autorisation d’une place de marché. Avant de distribuer, conserver les liens et notices applicables de l’artefact choisi ; si téléchargement automatisé ou intégration refusés, utiliser la procédure officielle autorisée ou retirer le mod de cet ensemble. [#3](https://github.com/Braoux/Minecraft---The-Lost-Civilization/issues/3) reste ouvert.
