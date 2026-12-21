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
