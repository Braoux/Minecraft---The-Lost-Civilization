# Exact dev menu proven — no player release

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
bypass, no fake player, no server connection, no world saves or user credentials.
The native constructor can create an empty ordinary `saves` directory;
its emptiness and identity are checked after render.
This is a dev menu proof, not a Prism/Windows/GPU or authenticated playtest.
If metadata or software GL fails, diagnose; don't silently replace Sodium,
downgrade other mods, or claim a hardware incompatibility from Xvfb alone.

First run [51540153283](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51540153283): exact ten JAR byte checks and index-only digest `19878fdb3cc71b81566270623810df06f2c5167d7cf7c0ac7fbbfb51e8cdc588` observed; Gradle prefetch/offline preparation reached render, process exited -9 with no recognized category. Neither a mod crash nor successful client is proven. Retry pins the observed public Sodium hashes, caps JVM/GL workers and heap, reduces software render window, and reports only bounded phase counters, duration and cgroup OOM-event deltas (if available). No weakening of version or authentication requirements.

Second run [51542266879](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51542266879) reached the sealed namespace, then killed at 375 seconds; 97 bytes private log, zero Gradle/runClient/Minecraft/render signals. This is a pre-client harness timeout, not an observed mod failure. Replace xvfb-run wait with explicitly authenticated Xvfb, fixed unoccupied display, private Xauthority and bounded xdpyinfo readiness; separately mark Xauthority, display, Gradle start and clean exit. No TCP display or account, no network expansion. Fresh smoke required.

Third run [51545081180](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51545081180) refused at tools before downloads/render. Replace optional xdpyinfo/mcookie binaries with Python standard-library authenticated local X11 setup handshake and cryptographic cookie; keep xauth, Xvfb, UNIX-only socket, explicit readiness and bounded timeout. Report exact missing expected tool names on future refusal. No mod/runtime/authentication changes. This is not a successful client proof.

Fourth run [51545629480](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51545629480) reached Xauthority, authenticated X11 display, Gradle runClient, Minecraft and the render thread; 138445 bytes of private log, 361 seconds and exit 124, no title proof. The coarse classifier reported linkage and graphics; it does not identify a causal exception or prove a mod/GPU conflict. The next one-shot run keeps the same ten exact JARs, software GL and all isolation gates; reports bounded error fingerprints (severity, error type, public Java namespace symbol only) from console, latest.log and at most two crash reports. Raw logs remain private. Fingerprints describe observations, not causality. No release or player readiness.


[51550553946](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51550553946):
360 s, exit 124, 141679 bytes, same exact modpack digest, render context
ERROR with native missing shared object signature but family unknown.
No title witness. A missing optional audio library is one possibility, not
a proven cause. The next controlled diagnostic adds fixed speech, sound and
desktop library family classifications and a bounded daemon observer of the
actual render-thread state/stack *category* and whether a screen rendered.
No raw stack, file path, thread ID, account, or message emitted; maximum 12
samples at 20 s intervals; the 40-title-frame oracle and exact mods unchanged.
This distinguishes a library warning from an actual load/render stall before
changing any mod or runtime.

## 24 décembre — écran de première installation

[51562597234](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51562597234) :
12 échantillons RUNNABLE / graphics / autre écran ; signature de liaison native
speech/missing_shared_object mais aucun lien causal établi. La nouvelle hypothèse
est un écran de premier lancement, pas un blocage graphique : Minecraft 1.21.1
possède l'option `onboardAccessibility` et la classe native
`AccessibilityOnboardingScreen` avec `onClose()` (mappings 1.21.1 :
https://mappings.dev/1.21.1/net/minecraft/client/Options.html et
https://mappings.dev/1.21.1/net/minecraft/client/gui/screens/AccessibilityOnboardingScreen.html).
Le profil **synthétique uniquement** demande explicitement cet écran. Après 20
rendus natifs de cet écran exact avec versions, identité de screen et absence
de monde/connexion vérifiées, le harnais appelle une seule fois son vrai
callback de fermeture. Les 40 rendus consécutifs du vrai titre sont toujours
obligatoires, ainsi que l'arrêt propre et les mêmes dix JAR. Le parseur
accepte uniquement les deux parcours exacts (titre direct ou onboarding puis
titre), jamais une fermeture seule ou un marqueur réordonné. Ni le fichier
options synthétique ni le mod QA ne doivent être distribués aux joueurs.
Une vraie preuve de l'écran rencontré reste nécessaire avant d'attribuer
la cause des anciens timeouts.

### Exact screen diagnostic
Run 51564951459 did not observe the native accessibility onboarding or title screen.
The render thread repeatedly rendered another screen. The next controlled run logs
up to eight distinct public class/translation-key tuples for the event, active
screen and overlay. No raw titles or button messages are exposed. A real, stable
other screen (at least 40 frames over 45 seconds) stops the disposable client
with explicit refusal without dismissing it. Only forty actual title frames can
pass the menu proof; this remains a dev client, not a player-ready release.

Run 51567116564 stopped cleanly after 87 seconds with one stable unknown screen,
no overlay and no title. The original package allowlist obscured the class.
The next diagnostic accepts bounded Java class identifiers from the exact
public synthetic runtime only; no arbitrary titles, arguments, or paths.

### Actual first-run screen identified
Run 51568240066 (84 s, exit 0 via diagnostic refusal) identified the exact
native `com.maxenonyme.createsubmarine.submarine.client.DeepSeasSafetyScreen`.
The upstream 3.4.8 release commit f477fee3a95553e1a3d231b6a699f75515a8c4b1
confirms the first-run photosensitivity warning, a reduced-effects checkbox
and native close callback. The checkbox alone does not eliminate all flashing.
In the fresh, non-human Xvfb development test only, after validating exact mod
versions and 20 native safety-screen frames, select the exact checkbox and
invoke the native close callback. Require 40 actual title frames and clean exit.
The actual player's warning, choice and configuration must remain untouched:
never ship the QA mod, options, or generated client state. No world/connection
or GPU readiness is inferred from this test.

Run 51569620918 proved the real photosensitivity UI callback with its checkbox
selected, then reached a second screen: `PressureModelScreen`. Its exact upstream
3.4.8 source initializes the fresh profile to recommended HYBRID, then applies
the selected model in the native confirm callback. The next isolated run
requires 20 actual frames, the exact confirm widget, native close and a
single HYBRID assignment in the generated disposable config before menu proof.
Never ship that config or mark the player's screens as seen; player pressure
and accessibility settings remain a separate decision.

### Repeat flood diagnosis (candidate; no runtime qualification)
Run 51570742112 (job 159388601679) reached the render thread, then hit
the unchanged 24 MiB log cap after 38 s and stopped with exit 143; no
screen tuple, watchdog, safety, pressure or title proof was observed.
The prior run reached pressure but that does not establish this run
reached the callback. Existing filtered categories alone cannot identify
the dominant repeated failure. The bounded two-pass heavy-hitter
diagnostic reports up to twelve repeated exact counts for shortlisted
public signatures from the captured prefix, without raw messages,
paths, arbitrary labels or payload hashes. Fixed phase markers distinguish
a native rendered screen, callback entry and callback return; safety and
pressure PASS now follow actual native return. All existing strict menu,
config, offline isolation and cap gates are preserved. No player config,
dependency, profile, or graphics substitutions; no release qualification.

### Capture-limit diagnostics hardening (candidate)
Run 51578712906 / job 159415099693 passed the exact source gate/tests,
printed the ten-JAR index and render budget (38 seconds), then failed with
generic stage=render before any observation, repeat or screen marker.
The exact Python exception and pressure callback are not established.
The previous marker parser materialized all log rows even for an aborted
process. This revision prints the bounded exit/abort/size evidence before
any parsing, refuses non-clean outcomes without scanning menu markers,
uses a bounded direct marker scan and row spans instead of splitlines
lists, and reports only fixed diagnostic exception classes and substeps.
An isolated diagnostic failure cannot erase the refusal or suppress the
other sections. No raw log, player config, profile, dependency, isolation,
or capture-cap change; no live client qualification implied.


### Checked native title-menu proof (run 51582181085)

Prior run [51580428051](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51580428051)
exited 0 with 139767 bytes of render output, but the generic post-render
refusal gave no qualified menu or identified failed postcheck. Static inspection
of the official Minecraft 1.21.1 client bytecode and mappings established that
the Minecraft constructor resolves `saves` and constructs `LevelStorageSource`,
whose constructor calls `FileUtil.createDirectoriesSafe`. An exactly empty
ordinary directory is thus an expected native side effect; it is not a
world save. This does not establish the precise failed gate of that earlier run.

On 24 December, [51582181085](https://github.com/Braoux/Minecraft---The-Lost-Civilization/actions/runs/51582181085/job/159426704510)
(source parent `cc3e38c71d5398186cb12a6a096ee4657f96899e`) passed the
full isolated development-client menu proof:

- 34 seconds of render processing, 136515 captured bytes, clean exit 0.
- Exact index-only pack SHA256
  `19878fdb3cc71b81566270623810df06f2c5167d7cf7c0ac7fbbfb51e8cdc588`;
  ten exact official outer JARs, eleven loaded-mod-ID marker scope (including
  nested High Seas; not eleven redistributed JARs).
- Native route `deep_seas_safety_pressure_closed`: twenty safety-screen frames,
  checkbox selected and native close callback returned to pressure; twenty
  pressure-screen frames, verified native confirm widget and callback returned
  to title. The generated synthetic pressure configuration had exactly HYBRID.
- All seven postchecks passed: run root, exact mods, absence of server and
  account paths, truly empty native saves directory, pressure configuration,
  and phase evidence. The strict route observation preceded the postchecks;
  the final menu marker followed them.
- Forty actual title frames; no loaded world, player connection, user account,
  or hardware GPU qualification. Clean final completion: `release=0`.

The exact development client's menu is now **native-proven**. This does not
resolve historical linker warning causality, qualify hardware rendering or
authenticate a real client session. No Windows, Prism, player-server
connection, vehicle driving, gameplay, four-player cooperation or campaign
qualification was performed. Do not distribute the QA mod, generated
configuration, options, user state or raw logs. The actual player's safety
and pressure choices remain untouched. The release gate stays closed.
