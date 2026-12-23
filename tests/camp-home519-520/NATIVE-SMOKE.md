# Camp/home bounded native seed + cold (inert)
This is a fictional stock Survival camp laboratory only, no campaign place,
player data, tame pet or player role proof. Source ACTIVATION=false remains.
The reviewed one-shot wrapper must be independently accepted and sealed.
Build toggles only the exact pinned host token in a new private source
copy and regenerates the exact author recipe 108293 bytes (SHA pinned).
Same Core artifacts and official NeoForge installer fetched only before
game runtime; installer and runtime each own and clean their process group,
bounded outputs and scratch; native net+PID namespace loopback only.

Seed: exact fresh flat seed, Survival forced, peaceful, PvP off,
authentication/secure profile, empty whitelist, no ops/RCON/query/status,
port 0, no players. Source host preflights 3136 cells and non-BE/entity
guards, consumes exclusive pending marker, then 307 authored blocks,
four exact stock containers and two actual adult persistent untamed stock
wolf/cat, no owner. Native after 40 ticks validates both same private UUIDs,
contents and fixture. Actual checked marker and clean-stop/save/group
absence mandatory. This does not claim that anyone has fed/cooked,
slept, tamed an animal, travelled, built a house or used a client.

Cold: copy the stopped clean seed through an exact safe archive into distinct
new owned root, with same nonce/recipe and checked attempt+ready markers
privately copied, mode cold. Native host validates real same UUIDs and
stock before and after bounded native ticks; parse only aggregate markers.
Source stopped world and both private markers unchanged, staged clean
archive hash unchanged. The archive intentionally omits locks, QA host,
logs, player files, marker raw UUIDs and third-party mods; entity-region
files are actual synthetic wolf/cat data, not player data. Same exact
shared neutral no-Sable archive validator is pinned from the weather
lab (no broadened path families and no general Anvil/NBT claim).
Only checked archive and aggregate receipt eligible to upload after
both runs. Future player preparation must independently verify artifact,
recover the two synthetic UUIDs from native saved entity records without
exposing them, bind exact new copy and private mode/nonce/recipe markers
under a separately reviewed authorization. A later real player Survival
mode never refills or resets existing stock; no in-place production update.

## Closed profile correction from native refusal
Actual 51439896300 reached isolated native host but refused before seed
witness; about 240 seconds elapsed from compile to parser result, consistent
with the prior failure-before-owned-halt gate. Exact installed Minecraft
1.21.1 DedicatedServer.enforceSecureProfile returns configured
enforceSecureProfile && onlineMode && Services.canValidateProfileKeys;
Services requires a nonempty PROFILE_KEY services key set. Exact Authlib
6.0.54 YggdrasilServicesKeyInfo.get starts an external fetch and its lazy
supplier returns ServicesKeySet.EMPTY after failed fetch. Closed runtime
intentionally denies that fetch. Seed/cold now require actual online mode,
raw configured secure-profile=true, actual localhost binding port0,
empty whitelist, zero actors, network/PID isolation; never assert actual
effective profile-key validation in this context. An explicit aggregate
configured=1 effective=not_tested actors=0 marker is mandatory. Player
mode still requires actual effective enforceSecureProfile continuously.
The actual failure guard was not visible previously; bounded host stage
and fixture phase labels now distinguish AUTH_CONFIG/ROOT/SEAL/etc and
PRECHECK/WRITE/SHAPE/STOCK/ANIMAL/VERIFY, never paths, coordinates, UUIDs
or exception text. Actual login in closed mode disconnects and halts
rather than allowing a transient connection to count as zero actors.

Post-settle animal refusal is now categorized by exact region count low/high, pen count empty/multiple, entity kind, alive, type, untamed, owner absent, persistence, adult age, bounded pen position and UUID match. All prior acceptance predicates and geometry are preserved; no raw identity or coordinates. A categorized failure is not an animal movement or persistence proof.

## Reprise — run 51445299058 et régression de verrou partagé

[Run 51445299058](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51445299058), job 158972805521 : compilation réelle, profil fermé, refus `HOST_REFUSED_SETTLE_VERIFY_ANIMAL_COUNT_LOW` après installation. Indique moins de deux entités dans le volume au contrôle différé ; ne permet pas de déduire disparition, mort ou fuite. L'ancien contrôle demeure strict : en cas de compte bas, la recherche native par les deux UUID privés classe seulement l'absence de chargement, l'entité non vivante, la sortie du volume exact ou la divergence du query. Aucune identité ni coordonnée publiée ; aucun ajout, téléportation ou respawn pour forcer un succès.

Après #545 la dépendance interne `weather_archive.py` a changé et le verrou strict du runner camp refuse même l'import des tests offline. Verrou repiqué vers l'empreinte exacte `b36cddd9650d0bde6528ecc21d05c3ec98defd4a8586f5b0b7c33667f88ab487`, revue de la permission limitée aux deux dossiers natifs Sable vides ; fichiers/descendants interdits. Deux tests camp propres couvrent cette limite. L'activation demeure false, aucun workflow historique réarmé, nouveau test natif isolé nécessaire pour vérifier les diagnostics et le foyer.

## Diagnostic natif du 23 décembre — présence des animaux
[Run 51452613419](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51452613419) : Java 4 classes, `HOST_REFUSED_SETTLE_VERIFY_ANIMAL_ID_NOT_LOADED` (deux marqueurs). L'identité existait à l'installation mais n'est plus retrouvée dans le registre chargé au settle. Une cause concrète est le `spawn-animals=false` du runner de génération, qui peut supprimer des animaux existants indépendamment de leur persistance. Les mappings exacts 1.21.1 documentent `DedicatedServerProperties.spawnAnimals`, `MinecraftServer.isSpawningAnimals` et `ServerLevel.shouldDiscardEntity` : https://mappings.dev/1.21.1/net/minecraft/server/dedicated/DedicatedServerProperties.html et https://mappings.dev/1.21.1/net/minecraft/server/level/ServerLevel.html ; comportement pratique rapporté https://www.spigotmc.org/threads/entities-mysteriously-disappearing-check-your-server-properties.560849/. C'est une hypothèse causale vérifiable, pas un résultat déjà validé. Corriger le flag dédié à true et le contrôler en natif au démarrage et continuellement ; `doMobSpawning=false` reste obligatoire avant installation et au contrôle, pas de spawn naturel admis dans la fixture. Préflight entités et count exact, deux mêmes UUID, état adulte/non apprivoisé, stocks, save/cold restent stricts ; aucun ajout au compte, pas de respawn/téléportation. Essai unique frais.

## Seed réussi ; chargement cold encore refusé
[Run 51453308218](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51453308218) : vrai `TLC_CAMP_SEED_CHECKED blocks=307 guards=3136 containers=4 untamed_animals=2 players=0`, après correction du flag animal. L'étape cold retourne `HOST_REFUSED_COLD_VERIFY_ANIMAL_ID_NOT_LOADED` avant stabilisation. La disponibilité des sections entités juste après ServerStartedEvent peut être différée ; c'est une hypothèse non prouvée, distincte d'une perte sur disque. Le nouveau candidat conserve le contrôle exact blocs/stocks et identité scellée au démarrage cold, puis exige DEUX contrôles complets des mêmes UUID et états au bout de 40 et 80 ticks. Aucune attente indéfinie, réparation, refabrication, repositionnement, chunk forcé ni hausse de seuil. Le seed garde son contrôle immédiat + 40 ticks ; le mode joueur ne change pas. Pas d'archive qualifiée tant que les deux vérifications et l'arrêt final ne passent pas.

## Succès seed/cold fermé — 23 décembre 2026

[Run 51454183352](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51454183352) sur le socle exact `9ea3a68c81eca05134fb920d083ddc97450994de` (#553 fusionnée) : compilation 4 classes, `TLC_CAMP_SEED_CHECKED blocks=307 guards=3136 containers=4 untamed_animals=2 players=0`, puis `TLC_CAMP_COLD_CHECKED same_uuids=2 untamed_animals=2 players=0`, `TLC_CAMP_COLD_ARCHIVE_PASS` (28 fichiers), arrêt et archive contrôlés. L’archive synthétique a pour SHA256 `585bdfc2350b9b813a8577d041e1202e6f62a7fb42e69106d37c21b7f245acae`, artifact Actions `17712853741` (temporaire, expire le 24 décembre). Aucun actor/client, release=0, état non jouable. Cela prouve uniquement la persistance serveur dans ce banc isolé, pas l’expérience joueur ni la coexistence dans le laboratoire unifié. Aucun monde de campagne modifié.
