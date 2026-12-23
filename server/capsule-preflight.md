# Préflight de capsule additive — #364

Outil en lecture seule pour une copie restaurée, arrêtée et distincte. Ne copie ni n'édite une région ; ne lit aucun fichier joueur ; ne démarre pas Minecraft ; n'autorise ni placement ni migration. Source de vérité sur la sauvegarde complète : reçu d'identité produit et validé par un garde indépendant de sauvegarde/copie, **pas** cette commande.

Entrées privées hors dossier monde, distinctes, chemins sûrs :
- Capsule JSON strict v1 : schema, source_lineage, source_release, base_pack_sha256, lot_id, lot_version, selection (liste de slots/halo #357), author_payload_sha256.
- Reçu de base v1 : schema, source_lineage, source_release, base_pack_sha256, world_tree_sha256, copy_scope exactement stopped-restored-disposable-copy.
- Payload auteur opaque borné (8 Mio), jamais interprété ou exécuté. Les trois SHA-256 attendus proviennent d'une décision/manifestation de confiance distincte ; recalculer une empreinte sur un fichier non approuvé ne constitue pas un contrôle d'autorité.

```text
python server/check_capsule_preflight.py MONDE_COPIE capsule.json base.json payload.zip SHA_CAPSULE SHA_BASE SHA_PAYLOAD
```

Le contrôle exige les empreintes exactes, la concordance de lignée/release/pack, l'absence du verrou et des slots dans les trois index, relit les fichiers et revérifie l'absence. Les chemins internes au monde et les composants réservés aux données joueur sont refusés avant lecture du contenu. Sortie agrégée, empreinte liée à la sélection (à conserver privée), placement_authorized=false et full_world_identity_verified=false. `--expected-preflight-sha256` permet de refaire le contrôle et refuser un reçu devenu périmé, même si les slots sont encore absents ; **ne détecte pas les changements hors des régions contrôlées**. La vérification native d'identité générale de la sauvegarde, le contrôle du monde exact et son CAS restent indépendants et indispensables.

Preuve : 6 tests locaux factices et revue indépendante GO. Sur une extraction de l'archive privée alpha de départ, 58 fichiers vérifiés indépendamment et 16 slots absents aux trois couches ; capsule privée portant la preuve du micro-lot #362 liée au reçu exact et seconde exécution identique. Aucun monde joueur utilisé, aucun placement. La migration future doit se faire sur copie de la sauvegarde réelle, génération native et garde d'emprise contrôlées, conservation de toutes données pertinentes, arrêt/sauvegarde testés et décision de promotion ; ne jamais transférer les écritures ambiantes d'un clone scout. Si cible déjà explorée, replanifier.
