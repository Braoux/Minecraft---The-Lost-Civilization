#!/usr/bin/env bash
set -euo pipefail
umask 077
approved=a4219acf5d1c5338d3349be9da7c622ab5b6b90a
[[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_ENVIRONMENT:-} == github-hosted && ${RUNNER_OS:-} == Linux ]]
[[ -n ${RUNNER_TEMP:-} && -n ${JAVA_HOME_21_X64:-} ]]
scratch=$(mktemp -d "$RUNNER_TEMP/tlc-gametest.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
[[ $(git rev-parse HEAD^^) == "$approved" ]]
[[ -z $(git diff --name-only "$approved" HEAD -- tests/gametest-harness) ]]
git archive "$approved" tests/gametest-harness | tar -x -C "$scratch"
module="$scratch/tests/gametest-harness"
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
if ! "$gradle" -I "$scratch/prefetch.gradle" -p "$module" --no-daemon classes prepareGameTestServerRun tlcPrefetchRuntimeClasspath >"$scratch/prepare.log" 2>&1; then
    tail -n 40 "$scratch/prepare.log"
    exit 2
fi
printf 'TLC_GAMETEST_PREFETCH_OK\n'
if ! "$gradle" -I "$scratch/prefetch.gradle" -p "$module" --offline --no-daemon prepareGameTestServerRun tlcPrefetchRuntimeClasspath >"$scratch/offline-deps.log" 2>&1; then
    tail -n 40 "$scratch/offline-deps.log"
    exit 2
fi
printf 'TLC_GAMETEST_OFFLINE_DEPENDENCIES_OK\n'
mkdir -p "$module/run"
printf 'eula=true\n' >"$module/run/eula.txt"
printf 'server-ip=127.0.0.1\nserver-port=0\nenable-query=false\nenable-rcon=false\n' >"$module/run/server.properties"
# Require a fresh network namespace, then run as the ordinary runner user, not root.
if ! timeout --kill-after=15s 6m sudo -n unshare --net -- /bin/bash -c '
    set -euo pipefail
    [[ $(ip -o link show | wc -l) == 1 && -d /sys/class/net/lo ]]
    ip link set lo up
    [[ -z $(ip route show) ]]
    echo TLC_GAMETEST_NETNS_LOOPBACK_ONLY
    exec runuser -u "$1" -- env -i HOME="$2" GRADLE_USER_HOME="$3" JAVA_HOME="$4" PATH="$4/bin:/usr/bin:/bin" "$5" -p "$6" --offline --no-daemon runGameTestServer
' tlc "$(id -un)" "$HOME" "$GRADLE_USER_HOME" "$JAVA_HOME" "$gradle" "$module" >"$scratch/game.log" 2>&1; then
    tail -n 60 "$scratch/game.log"
    exit 3
fi
grep -Fx 'TLC_GAMETEST_NETNS_LOOPBACK_ONLY' "$scratch/game.log"
[[ $(grep -cE 'All 1 required tests passed' "$scratch/game.log") == 1 ]]
if grep -Ei 'required tests? failed|optional tests? failed|gametest.*(exception|crash)' "$scratch/game.log"; then exit 4; fi
grep -E 'All 1 required tests passed' "$scratch/game.log"
printf 'TLC_GAMETEST_REAL_RESULT=PASS count=1 namespace=tlc_gametest\n'
