# Experimental client candidate — no player release

Native server proof 51538599269 established the nine-JAR union with Core,
Deep Seas, civil aviation and Ad Astra, but Deep Seas requires Sodium on the
client. The old 0.6.13 conflicts with the exact Sable and Veil metadata.
The official Sodium 0.8.12 stable release for NeoForge 1.21.1 (Modrinth
version S3DUMfBo) declares a compatible generation of Aeronautics, Sable and
Veil: https://modrinth.com/mod/sodium/version/mc1.21.1-0.8.12-neoforge.
It is an explicit alternate candidate, not an update to historical packs.

The runner requests this one exact public version, validates project ID,
release, game/loader, filename, URL, size and both SHA1/SHA512, verifies all
ten artifacts, audits nested metadata, and logs only the candidate index
entry and SHA of the reproducible index-only candidate. No third-party JAR
is published. User client readiness remains false.

The official NeoForge ModDevGradle 2.0.150 development client is isolated in
a scratch project, Java 21, Gradle 9.2.1 with existing exact distribution
SHA; no user account or server interaction. Dependencies resolved before
native execution. Offline run under network/PID namespace, loopback only,
Xvfb with software GL. Actual title screen render event must run forty
frames with eleven exact mod IDs including nested High Seas. It checks
no loaded world/player/connection, then stops the game. No authentication
bypass, no fake player, no server connection, no saves or user credentials.
This is a dev menu proof, not a Prism/Windows/GPU or authenticated playtest.
If metadata or software GL fails, diagnose; don't silently replace Sodium,
downgrade other mods, or claim a hardware incompatibility from Xvfb alone.
