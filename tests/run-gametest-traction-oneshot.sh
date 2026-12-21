#!/usr/bin/env bash
set -euo pipefail
umask 077
approved=ab0debae40b11a164d571c26df1f890586b355cd
[[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_ENVIRONMENT:-} == github-hosted && ${RUNNER_OS:-} == Linux ]]
[[ -n ${RUNNER_TEMP:-} && -n ${JAVA_HOME_21_X64:-} ]]
scratch=$(mktemp -d "$RUNNER_TEMP/tlc-gametest.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
[[ $(git rev-parse HEAD^^) == "$approved" ]]
[[ -z $(git diff --name-only "$approved" HEAD -- tests/gametest-harness pack/core.index.json) ]]
git archive "$approved" tests/gametest-harness pack/core.index.json | tar -x -C "$scratch"
module="$scratch/tests/gametest-harness"
source="$scratch/mod-input"
mkdir "$source"
curl -fsS --proto '=https' --retry 2 -o "$source/create-1.21.1-6.0.10.jar" https://cdn.modrinth.com/data/LNytGWDc/versions/UjX6dr61/create-1.21.1-6.0.10.jar
curl -fsS --proto '=https' --retry 2 -o "$source/sable-neoforge-1.21.1-2.0.6.jar" https://cdn.modrinth.com/data/T9PomCSv/versions/fg9dTRz9/sable-neoforge-1.21.1-2.0.6.jar
curl -fsS --proto '=https' --retry 2 -o "$source/create-aeronautics-bundled-1.21.1-1.3.3.jar" https://cdn.modrinth.com/data/oWaK0Q19/versions/demX2roU/create-aeronautics-bundled-1.21.1-1.3.3.jar
python3 "$module/stage_core_mods.py" --source "$source" --game-dir "$module/run"
printf 'TLC_GAMETEST_CORE_STAGING_OK\n'
export JAVA_HOME="$JAVA_HOME_21_X64"
export PATH="$JAVA_HOME/bin:$PATH"
export GRADLE_USER_HOME="$scratch/gradle-home"
zip="$scratch/gradle.zip"
curl -fsSL --retry 2 https://services.gradle.org/distributions/gradle-9.2.1-bin.zip -o "$zip"
echo "72f44c9f8ebcb1af43838f45ee5c4aa9c5444898b3468ab3f4af7b6076c5bc3f  $zip" | sha256sum -c
unzip -q "$zip" -d "$scratch"
gradle="$scratch/gradle-9.2.1/bin/gradle"
cat >"$scratch/prefetch.gradle" <<'GRADLE'
gradle.projectsEvaluated {
    def root = gradle.rootProject
    root.tasks.register('tlcPrefetchRuntimeClasspath') {
        doLast {
            def artifacts = root.configurations.getByName('runtimeClasspath').files
            if (artifacts.empty || artifacts.any { !it.isFile() }) {
                throw new GradleException('Missing runtime classpath materialization')
            }
            println('Resolved runtime classpath: ' + artifacts.size() + ' local artifacts')
        }
    }
}
GRADLE
if ! "$gradle" -I "$scratch/prefetch.gradle" -p "$module" -PtlcTractionProbe=true --no-daemon classes prepareGameTestServerRun tlcPrefetchRuntimeClasspath >"$scratch/prepare.log" 2>&1; then
    tail -n 40 "$scratch/prepare.log"
    exit 2
fi
printf 'TLC_GAMETEST_PREFETCH_OK\n'
if ! "$gradle" -I "$scratch/prefetch.gradle" -p "$module" -PtlcTractionProbe=true --offline --no-daemon prepareGameTestServerRun tlcPrefetchRuntimeClasspath >"$scratch/offline-deps.log" 2>&1; then
    tail -n 40 "$scratch/offline-deps.log"
    exit 2
fi
printf 'TLC_GAMETEST_OFFLINE_DEPENDENCIES_OK\n'
test -d "$module/run/mods"
classes="$module/build/classes/java/main/fr/tlc/lab"
test -f "$classes/PadTests.class"
[[ $(find "$classes" -maxdepth 1 -name '*ProbeTests.class' -printf '%f\n') == AssembledTractionProbeTests.class ]]
printf 'eula=true\n' >"$module/run/eula.txt"
printf 'server-ip=127.0.0.1\nserver-port=0\nenable-query=false\nenable-rcon=false\n' >"$module/run/server.properties"
# Require a fresh network namespace, then run as the ordinary runner user, not root.
game_rc=0
timeout --kill-after=15s 6m sudo -n unshare --net -- /bin/bash -c '
    set -euo pipefail
    [[ $(ip -o link show | wc -l) == 1 && -d /sys/class/net/lo ]]
    ip link set lo up
    [[ -z $(ip route show) ]]
    echo TLC_GAMETEST_NETNS_LOOPBACK_ONLY
    exec runuser -u "$1" -- env -i HOME="$2" GRADLE_USER_HOME="$3" JAVA_HOME="$4" PATH="$4/bin:/usr/bin:/bin" "$5" -p "$6" -PtlcTractionProbe=true --offline --no-daemon runGameTestServer
' tlc "$(id -un)" "$HOME" "$GRADLE_USER_HOME" "$JAVA_HOME" "$gradle" "$module" >"$scratch/game.log" 2>&1 || game_rc=$?
python3 - "$scratch/game.log" "$game_rc" <<'PY'
import math, re, sys, uuid
from pathlib import Path
lines = Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()
rc = int(sys.argv[2])
def refuse(phase):
    print(f"TLC_GAMETEST_PHASE={phase} game_exit={rc}")
    allow = re.compile(r"TLC_TRACTION(?:_DIAGNOSTIC)? |GameTestServer|traction inconclusive|outside its permitted window|insufficient X/Z endpoint|did not produce both expected")
    for line in (line for line in lines if allow.search(line)):
        # No raw runtime logs are distributed; capped selected diagnostic rows only.
        selected.append(line[:380])
    for line in selected[-14:]:
        print(line)
    sys.exit(3)
selected = []
if rc:
    text = "\n".join(lines)
    if "exited finite lane" in text:
        refuse("INCONCLUSIVE_LANE_EXIT")
    if "drifted outside its permitted window" in text or "both rigs must settle" in text:
        refuse("INCONCLUSIVE_BALANCE")
    if "sampled floor or clearance changed" in text or "test lanes are no longer disjoint" in text:
        refuse("INCONCLUSIVE_CLEARANCE")
    if "insufficient X/Z endpoint displacement" in text:
        refuse("OBSERVED_BELOW_THRESHOLD")
    if "expected exactly the two original loaded/occupied Sable plots" in text or "dimension must be fresh" in text:
        refuse("INCONCLUSIVE_SABLE_ISOLATION")
    refuse("TIMEOUT_OR_KILLED" if rc in (124, 137) else "GAME_OR_LAUNCH_FAILED")
if lines.count("TLC_GAMETEST_NETNS_LOOPBACK_ONLY") != 1:
    refuse("ISOLATION_MARKER_INVALID")
verdict = [line for line in lines if re.search(r"\bAll \d+ required tests passed\b", line)]
if len(verdict) != 1 or "All 2 required tests passed" not in verdict[0] or any(
    re.search(r"required tests? failed|optional tests? failed|gametest.*(?:exception|crash)", line, re.I) for line in lines
):
    refuse("REQUIRED_TEST_VERDICT_INVALID")
num = r"(-?\d+\.\d+)"
uid = r"([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})"
row = re.compile(r"\bTLC_TRACTION tick=(40|60|140) role=(candidate|control) uuid=" + uid
                 + r" x=" + num + r" y=" + num + r" z=" + num + r" horizontal=" + num
                 + r" burn=(\d+) engine_rpm=" + num + r" driven_rpm=" + num + r" original_tires=4$")
obs = {}
ids = {}
for line in lines:
    if "TLC_TRACTION " not in line:
        continue
    m = row.search(line)
    if m is None:
        refuse("MALFORMED_OBSERVATION")
    tick, role, identity, *raw = m.groups()
    tick = int(tick)
    data = tuple(map(float, raw))
    if ((tick, role) in obs or uuid.UUID(identity).int == 0
            or ids.setdefault(role, identity) != identity or not all(map(math.isfinite, data))):
        refuse("INVALID_OBSERVATION_IDENTITY")
    obs[tick, role] = data
if set(obs) != {(t, role) for t in (40, 60, 140) for role in ("candidate", "control")} or len(set(ids.values())) != 2:
    refuse("INCOMPLETE_OBSERVATIONS")
for (tick, role), (x, y, z, horizontal, burn, engine, driven) in obs.items():
    bx, _, bz, *_ = obs[40, role]
    if abs(math.hypot(x - bx, z - bz) - horizontal) > 0.00003:
        refuse("INCONSISTENT_COORDINATES")
    if role == "control" or tick == 40:
        if burn != 0 or abs(engine) > 0.1005 or abs(driven) > 0.1005 or horizontal > 0.200005:
            refuse("INCONSISTENT_CONTROL")
    elif burn <= 0 or abs(abs(engine) - 32) > 0.1005 or abs(driven) < 0.0995:
        refuse("INCONSISTENT_POWER")
if obs[140, "candidate"][3] < 0.999995:
    refuse("INCONSISTENT_ENDPOINT")
diagnostics = [line for line in lines if "TLC_TRACTION_DIAGNOSTIC " in line]
m = re.search(r"\bTLC_TRACTION_DIAGNOSTIC from=60 to=140 horizontal=" + num + "$", diagnostics[0]) if len(diagnostics) == 1 else None
x60, _, z60, *_ = obs[60, "candidate"]
x140, _, z140, *_ = obs[140, "candidate"]
if m is None or abs(math.hypot(x140 - x60, z140 - z60) - float(m[1])) > 0.00003:
    refuse("INCONSISTENT_DIAGNOSTIC")
print(verdict[0])
for line in lines:
    if row.search(line) or line == diagnostics[0]:
        print(line[:380])
PY
printf 'TLC_GAMETEST_REAL_RESULT=PASS count=2 namespace=tlc_gametest probe=traction\n'
