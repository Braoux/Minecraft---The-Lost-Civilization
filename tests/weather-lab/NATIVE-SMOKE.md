# Exact weather seed/cold native candidate (inactive trigger)
The reviewed wrapper is inert until a fresh branch with the exact source
parent, matching owner event, sole workflow add and bounded UTC expiry is
separately approved. No execution here. Exact source-only v2 hardblock
remains false; the build tool toggles the one exact source token solely
in a private temporary copy and pins activated bytes.

Core artifacts and patched NeoForge installer fetched only before runtime.
Fresh disposable flat plains, exact four layers (grass y=-61), no structures,
online/secure-profile, whitelist empty, Adventure, peaceful, closed port0.
Both native runs use owned process group + net/PID namespace, loopback only,
bounded time/live world/log budgets, no players/stdin, no raw log export.
Parser requires isolation, one READY, all six ordered states and terminal PASS
then actual clean-stop/save and process-group absence; the pin binds the
native code's RESET/RAIN/STORM/NIGHT/CLEAR/RESET sequence and actual scalar,
time, roof and precipitation checks. This is native server behavior,
not client perception or actor behavior.

The second process restores the first closed world into a distinct empty
root, uses copied private exact same-mode/nonce attempt/ready markers, and
must verify the existing fixture before repeating the six states. Exact
source and original clean archive remain byte-identical. Archive contains
only allowlisted clean synthetic world files, no lock, player records,
host JAR, identity or logs. No general world-format/NBT qualification, no
metadata that authorizes use of a player's existing save. Archive + aggregate
receipt can be preserved only after all guards pass. Future player host mode
must qualify an explicit seed-to-player preparation with separately trusted
world identity and marker enrollment; never edit a smoke marker to claim
authorization, never reuse the mutated smoke copy as the player volume.

Future actual player session telemetry, separate from closed smoke:
bounded aggregate counters only for requested native state transitions
by enumerated action, accepted/refused reasons, verified readback,
storm shelter cancellation, and safe red reset; no chat, PII, roster,
account, coordinates, UUID, raw logs or client payload. Use fixed
bounded integer saturation, no upload unless authorized, record zero
actors explicitly when closed smoke, don't count it as player interaction.

Correction du périmètre d'installation : même installer NeoForge/Core exact et contrôle Modrinth, processus d'installation dans un groupe dédié, deadline 420 s, sortie 8 Mio, taille fichier 128 Mio, scratch agrégé 2 Gio/16 000 entrées, groupe absent exigé avant toute compilation ou exécution native. Un descendant même après sortie 0 refuse. Inventaire fermé par traversal sans suivre de liens et erreur de lecture refusée, identité racine/fichier vérifiée. Aucune modification du host Java, des six états, des artefacts admis ou de la séparation télémétrie/usage joueur.

## Diagnostic précis du refus réel 51440172413

Le précédent run a atteint le parser avec LAB_REFUSED (matched=1), sans LAB_READY ni six états qualifiés. Le binaire exact MC 1.21.1 DedicatedServer.enforceSecureProfile() exige le flag configuré, onlineMode et Services.canValidateProfileKeys(), qui requiert PROFILE_KEY non vide. Authlib 6.0.54 récupère ces clés auprès de Yggdrasil et renvoie un ensemble vide si l'accès échoue. Le réseau fermé rend cette dernière condition non disponible ; c'est une incompatibilité de précondition étayée, pas une cause unique observée dans le log du run. Dans le seul mode smoke fermé sans aucun acteur, exiger les flags bruts onlineMode/enforceSecureProfile, usesAuthentication, loopback:0, whitelist/ops/acteurs vides et isolation de processus/réseau d'origine. Le mode joueur continue d'exiger la vraie validation effective à l'entrée et à chaque contrôle de scope. Aucun profil validé, client, joueur ou réseau n'est revendiqué par smoke.

Un refus de démarrage imprime une unique catégorie de phase et un détail fixe allowlisté, puis le marqueur LAB_REFUSED originel. Le parser ne valide jamais ces diagnostics comme succès ; les six états, ordre, arrêt/save et absence d'acteur restent strictement identiques. Une absence de chunk, sol différent, BE, bloc ou acteur conflit n'est pas contournée. Nouvelle branche à usage unique ; pas de réarmement historique.

## Archive gate witness — 23 December, after real six-state smoke

Real hosted [run 51444164545](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51444164545) (job 158968938297) emitted `TLC_WEATHER_SMOKE_PASS states=6 actors=0 client=0`, then stopped at `seed_inventory` with `archive_guard`. This proves the six observed native weather states only; there is no approved seed/cold artifact. The exact failed inventory predicate was suppressed by the previous runner. A source-backed common cause is the over-strict rejection of even the empty native Sable directory in the Nether/End:

- Exact pinned Sable 2.0.6 artifact SHA256 `9c199157843bf953a47dff625fc5bb41c01a90538d35ad18e6996bbcb8a617c2`, classfile inspection (javap) of `ServerLevelMixin.sable$init` calls `ServerSubLevelContainer.initialize`, whose `SubLevelHoldingChunkMap` constructor reads the level's DimensionDataStorage parent and unconditionally calls File.mkdirs on its `sublevels` child. The SubLevelStorage constructor initializes caches and stores the folder, not a data page.
- Existing native #415/#478 precedent explicitly corrected the admission of empty native Sable dimension data; this does not prove which predicate failed in the weather run and does not authorize the broader prior data policy here.

The sole admission delta is the **exact empty directory** in each of vanilla DIM1 and DIM-1, with no children of any kind, checked from a canonical descriptor opened without following links and rechecked for identity. Any child (even a correctly named zero page), wrong type, alias, linked/raced/unreadable directory, nonempty page, or other unknown entry still refuses. No new file or metadata name is admitted. No empty directory is included in the exported archive; the generator's constructor recreates it during the independent cold run.

The next exact isolated attempt prints an archive reason selected only from a fixed finite set. For path-family refusals of the already stopped zero-actor seed only, it may also print a bounded metadata-only category of the offending path family; no raw names, coordinates, logs, bytes, or identities. The diagnostic is advisory, never admission and never converts a failure into success. All existing world/hash/ownership/process/network/player/receipt gates and the weather thresholds are unchanged. This source is not proof of a seed/cold result until the fresh one-shot actually passes.
