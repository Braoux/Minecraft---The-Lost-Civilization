#!/usr/bin/env bash
set -euo pipefail
umask 077
approved=b222418ba95190eea28b9ae8f7ed463eea43a346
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
if ! "$gradle" -I "$scratch/prefetch.gradle" -p "$module" -PtlcTireProbe=true --no-daemon classes prepareGameTestServerRun tlcPrefetchRuntimeClasspath >"$scratch/prepare.log" 2>&1; then
    tail -n 40 "$scratch/prepare.log"
    exit 2
fi
printf 'TLC_GAMETEST_PREFETCH_OK\n'
if ! "$gradle" -I "$scratch/prefetch.gradle" -p "$module" -PtlcTireProbe=true --offline --no-daemon prepareGameTestServerRun tlcPrefetchRuntimeClasspath >"$scratch/offline-deps.log" 2>&1; then
    tail -n 40 "$scratch/offline-deps.log"
    exit 2
fi
printf 'TLC_GAMETEST_OFFLINE_DEPENDENCIES_OK\n'
test -d "$module/run/mods"
printf 'eula=true\n' >"$module/run/eula.txt"
printf 'server-ip=127.0.0.1\nserver-port=0\nenable-query=false\nenable-rcon=false\n' >"$module/run/server.properties"
# Require a fresh network namespace, then run as the ordinary runner user, not root.
if ! timeout --kill-after=15s 6m sudo -n unshare --net -- /bin/bash -c '
    set -euo pipefail
    [[ $(ip -o link show | wc -l) == 1 && -d /sys/class/net/lo ]]
    ip link set lo up
    [[ -z $(ip route show) ]]
    echo TLC_GAMETEST_NETNS_LOOPBACK_ONLY
    exec runuser -u "$1" -- env -i HOME="$2" GRADLE_USER_HOME="$3" JAVA_HOME="$4" PATH="$4/bin:/usr/bin:/bin" "$5" -p "$6" -PtlcTireProbe=true --offline --no-daemon runGameTestServer
' tlc "$(id -un)" "$HOME" "$GRADLE_USER_HOME" "$JAVA_HOME" "$gradle" "$module" >"$scratch/game.log" 2>&1; then
    tail -n 60 "$scratch/game.log"
    exit 3
fi
python3 - "$scratch/game.log" <<'PY'
import re, sys, uuid
from pathlib import Path
lines = Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()
def ensure(condition, reason):
    if not condition:
        raise SystemExit(reason)
ensure(lines.count("TLC_GAMETEST_NETNS_LOOPBACK_ONLY") == 1, "Network isolation marker missing or duplicated")
verdict = [line for line in lines if re.search(r"\bAll \d+ required tests passed\b", line)]
ensure(len(verdict) == 1 and "All 2 required tests passed" in verdict[0], "Expected exactly two required passes")
ensure(not any(re.search(r"required tests? failed|optional tests? failed|gametest.*(?:exception|crash)", line, re.I)
               for line in lines), "GameTest failure marker")
records = [line for line in lines if "TLC_TIRE_RETENTION" in line]
ensure(len(records) == 1, "Expected exactly one tire retention record")
m = re.search(r"\bTLC_TIRE_RETENTION tick=10 uuid=([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}) original_tires=4$", records[0])
ensure(m is not None and uuid.UUID(m[1]).int != 0, "Invalid rig UUID, tick or tire count")
print(verdict[0])
print(f"TLC_TIRE_RETENTION tick=10 uuid={m[1]} original_tires=4")
PY
printf 'TLC_GAMETEST_REAL_RESULT=PASS count=2 namespace=tlc_gametest probe=tire-retention\n'
