#!/usr/bin/env bash
# Naval294 assembly/settled pose diagnostic ONLY, isolated Deep Seas 3.4.8 alternative.
# A separately reviewed exact one-shot hosted workflow must set the arming
# inputs; never invoke on a private host, prior save or self-hosted runner.
set -euo pipefail
umask 077
[[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_ENVIRONMENT:-} == github-hosted && ${RUNNER_OS:-} == Linux ]]
[[ ${GITHUB_REPOSITORY:-} == Braoux/Minecraft---The-Lost-Civilization && ${TLC_NAVAL294_ARMED:-} == yes ]]
[[ ${GITHUB_RUN_ATTEMPT:-} == 1 && -n ${RUNNER_TEMP:-} && -n ${JAVA_HOME_21_X64:-} ]]
[[ $(id -u) != 0 && ${TLC_NAVAL294_SOURCE:-} =~ ^[0-9a-f]{40}$ ]]
[[ ${TLC_NAVAL294_WRAPPER_FILE:-} =~ ^\.github/workflows/naval294-[a-z0-9-]+\.ya?ml$ ]]
approved="$TLC_NAVAL294_SOURCE"
[[ $(git rev-parse HEAD^) == "$approved" ]]
[[ $(git diff --name-only "$approved" HEAD) == "$TLC_NAVAL294_WRAPPER_FILE" ]]
[[ -z $(git diff --name-only "$approved" HEAD -- tests/gametest-harness lab/playable/candidates/naval294 pack/core.index.json pack/optional.index.json) ]]
scratch=$(mktemp -d "$RUNNER_TEMP/tlc-naval294.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
[[ $(realpath "$scratch") == "$scratch" ]]
git archive "$approved" tests/gametest-harness lab/playable/candidates/naval294 pack/core.index.json pack/optional.index.json | tar -x -C "$scratch"
module="$scratch/tests/gametest-harness"
source="$scratch/mod-input"
mkdir "$source" "$scratch/home" "$scratch/tmp"
export TMPDIR="$scratch/tmp" HOME="$scratch/home" JAVA_HOME="$JAVA_HOME_21_X64" GRADLE_USER_HOME="$scratch/gradle-home"
export PATH="$JAVA_HOME/bin:/usr/bin:/bin"
# Exact revised top-level schedule/lifecycle diagnostic source. Never execute wet/dry clearance
# source set, other probes, private content or a changed fixture.
(
 cd "$scratch"
 echo "187561654db36421ea0bf41b6b139dce274d24e7c77ce9536733dd16257ab9ac  tests/gametest-harness/src/naval294Probe/java/fr/tlc/lab/Naval294ReferenceTests.java" | sha256sum -c
 echo "fd59077972baf33f92255672dd3344219712a158f7d8afe26d3a7842ee92433f  lab/playable/candidates/naval294/naval-basin-v0.1-fixture-rle.json" | sha256sum -c
 echo "9203c756aed3801ff5b2439b3a96046e3cc701e2afb90f6c032e4cebdca5178d  tests/gametest-harness/src/main/java/fr/tlc/lab/PadTests.java" | sha256sum -c
 echo "83038ec01b92dce0f2504f4563b18e4a4845063b7d9505627d150d9cdb31b80e  pack/core.index.json" | sha256sum -c
 echo "6d6ca6b2c6c89ad9705c085d0317f025ddb9c5a880734ae654fb73368017720d  pack/optional.index.json" | sha256sum -c
 echo "16decc1e84a28266ced38736760ac7c36e32890f169eed31a20ab925d6625c71  lab/playable/candidates/naval294/naval-deep-seas-3.4.8-profile.json" | sha256sum -c
 echo "974e93ee6b12eb99cc782b92e214c2654cbc8701d40dc8dc16211d76ef74043f  tests/gametest-harness/check_naval294_348_abi.py" | sha256sum -c
 echo "1e9dbcda6ee0663c210a44488f36345720d0759d49e7e670fd4947d374a3f114  tests/gametest-harness/parse_naval294_result.py" | sha256sum -c
)
# Clean environment even during network prefetch, no credentials. Fixed CDN
# URLs, no redirect, bounded exact files subsequently verified by all digests.
fetch_fixed(){
 local name="$1" url="$2" max="$3"
 env -i HOME="$HOME" PATH=/usr/bin:/bin LANG=C.UTF-8 curl -fsS --proto '=https' --max-time 120 --max-filesize "$max" --retry 2 -o "$source/$name" "$url"
 test "$(stat -c %s "$source/$name")" -eq "$max"
}
fetch_fixed create-1.21.1-6.0.10.jar https://cdn.modrinth.com/data/LNytGWDc/versions/UjX6dr61/create-1.21.1-6.0.10.jar 19123767
fetch_fixed sable-neoforge-1.21.1-2.0.6.jar https://cdn.modrinth.com/data/T9PomCSv/versions/fg9dTRz9/sable-neoforge-1.21.1-2.0.6.jar 12986135
fetch_fixed create-aeronautics-bundled-1.21.1-1.3.3.jar https://cdn.modrinth.com/data/oWaK0Q19/versions/demX2roU/create-aeronautics-bundled-1.21.1-1.3.3.jar 33133981
fetch_fixed create_submarine-3.4.8.jar https://cdn.modrinth.com/data/mva5q4qZ/versions/ZL3n46XL/create_submarine-3.4.8.jar 12435647
abi="$module/check_naval294_348_abi.py"
profile="$scratch/lab/playable/candidates/naval294/naval-deep-seas-3.4.8-profile.json"
python3 -B "$abi" abi "$source" "$JAVA_HOME" "$scratch/pack/core.index.json" "$profile"
python3 -B "$abi" stage "$source" "$module/run" "$scratch/pack/core.index.json" "$profile"
zip="$scratch/gradle.zip"
env -i HOME="$HOME" PATH=/usr/bin:/bin LANG=C.UTF-8 curl -fsSL --proto '=https' --proto-redir '=https' --max-time 180 --max-filesize 150994944 --retry 2 https://services.gradle.org/distributions/gradle-9.2.1-bin.zip -o "$zip"
echo "72f44c9f8ebcb1af43838f45ee5c4aa9c5444898b3468ab3f4af7b6076c5bc3f  $zip" | sha256sum -c
unzip -q "$zip" -d "$scratch"; gradle="$scratch/gradle-9.2.1/bin/gradle"
cat >"$scratch/prefetch.gradle" <<'GRADLE'
gradle.projectsEvaluated {
    def root = gradle.rootProject
    root.tasks.register('tlcPrefetchRuntimeClasspath') {
        doLast {
            def artifacts = root.configurations.getByName('runtimeClasspath').files
            if (artifacts.empty || artifacts.any { !it.isFile() }) {
                throw new GradleException('Missing runtime classpath materialization')
            }
            root.layout.buildDirectory.file('tlc-naval294-runtime-classpath.txt').get().asFile.text = artifacts.collect { it.absolutePath }.sort().join('\n') + '\n'
            println('Resolved runtime classpath: ' + artifacts.size() + ' local artifacts')
        }
    }
}
GRADLE
# Dependency/cache files legitimately exceed the old 32MiB preflight RLIMIT_FSIZE.
# The reviewed helper drains bounded output without exporting raw logs, budgets
# the whole scratch tree, and preserves exact clean environment and deadlines.
prefetch="$module/run_naval294_prefetch.py"
(cd "$module"; echo "743e99f07ccfe3de264a7caadaf66076e7596bfa1602a8985f556642baf96bf2  run_naval294_prefetch.py" | sha256sum -c)
if ! timeout --kill-after=20s 9m python3 -B "$prefetch" online "$scratch"; then
 echo TLC_NAVAL294_PREPARE_REFUSED; exit 2
fi
printf 'TLC_NAVAL294_PREFETCH_OK\n'
if ! timeout --kill-after=20s 4m python3 -B "$prefetch" offline "$scratch"; then
 echo TLC_NAVAL294_OFFLINE_DEPENDENCIES_REFUSED; exit 2
fi
printf 'TLC_NAVAL294_OFFLINE_DEPENDENCIES_OK\n'
# Exact JOML getters used by reviewed probe (no fallback).
python3 -B - "$module/build/tlc-naval294-runtime-classpath.txt" "$scratch" "$JAVA_HOME/bin/javap" <<'PY'
import re,subprocess,sys,zipfile
from pathlib import Path
paths,scratch,javap=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
hits=[]
for raw in paths.read_text().splitlines():
 p=Path(raw)
 if not p.is_file() or not p.resolve().is_relative_to(scratch):raise SystemExit("Naval294 runtime classpath refusal")
 if p.suffix==".jar":
  with zipfile.ZipFile(p) as z:
   if "org/joml/Vector3d.class" in z.namelist():hits.append(p)
if len(hits)!=1:raise SystemExit("Naval294 JOML uniqueness refusal")
out=subprocess.run([javap,"-public","-classpath",str(hits[0]),"org.joml.Vector3d"],capture_output=True,text=True,check=True,timeout=20).stdout
for axis in "xyz":
 if sum(bool(re.fullmatch(r"public (?:final )?double "+axis+r"\(\);",line.strip())) for line in out.splitlines())!=1:
  raise SystemExit("Naval294 JOML ABI refusal")
print("TLC_NAVAL294_JOML_ABI_OK")
PY
jar="$module/build/libs/tlc-gametest-harness-0.1.0.jar"
python3 -B - "$jar" <<'PY'
import hashlib,re,sys,zipfile
with zipfile.ZipFile(sys.argv[1]) as z:
 lines=z.namelist()
 java=[s for s in lines if re.fullmatch(r'fr/tlc/lab/[^/$]+Tests\.class',s)]
 struct=[s for s in lines if re.fullmatch(r'data/tlc_gametest/structure/[^/]+\.nbt',s)]
 if sorted(java)!=['fr/tlc/lab/Naval294ReferenceTests.class','fr/tlc/lab/PadTests.class']:raise SystemExit('unexpected GameTest classes')
 if sorted(struct)!=['data/tlc_gametest/structure/naval294_empty_pad.nbt','data/tlc_gametest/structure/placement_pad.nbt']:raise SystemExit('unexpected GameTest structures')
 if lines.count('tlc294/naval-basin-v0.1-fixture-rle.json')!=1:raise SystemExit('fixture missing/duplicated')
 if hashlib.sha256(z.read('tlc294/naval-basin-v0.1-fixture-rle.json')).hexdigest()!='fd59077972baf33f92255672dd3344219712a158f7d8afe26d3a7842ee92433f':raise SystemExit('fixture bytes differ')
 if hashlib.sha256(z.read('data/tlc_gametest/structure/naval294_empty_pad.nbt')).hexdigest()!='ac3f70263e1cacf738d5aeb368352e77d65718b741d1a28fa7e21af4cd4005f9':raise SystemExit('pad bytes differ')
print('TLC_NAVAL294_EXACT_PROBE_ONLY')
PY
python3 -B "$abi" verify-stage "$source" "$module/run" "$scratch/pack/core.index.json" "$profile"
# No preexisting save, playerdata, region, datapack, custom configuration of world.
test -d "$module/run"
test -z "$(find "$module/run" \( -type l -o -name level.dat -o -name world -o -name region -o -name playerdata -o -name dimensions -o -name datapacks \) -print -quit)"
printf 'eula=true\n' >"$module/run/eula.txt"
printf 'server-ip=127.0.0.1\nserver-port=0\nenable-query=false\nenable-rcon=false\nenable-status=false\nonline-mode=true\nwhite-list=true\nenforce-whitelist=true\nmax-players=1\n' >"$module/run/server.properties"
printf '[]\n' >"$module/run/ops.json"
printf '[]\n' >"$module/run/whitelist.json"
# Run exactly one fresh GameTest process only after dependency transfer
# closes; no public listening, zero capabilities, no credential environment.
game_rc=0
timeout --kill-after=15s 6m sudo -n unshare --net --pid --fork --kill-child --mount-proc -- /bin/bash -c '
 set -euo pipefail
 ip link set lo up
 test "$(ip -o link show | wc -l)" -eq 1
 test "$(ip -o link show | awk -F": " "{print \$2}")" = lo
 test -z "$(ip -o -4 route show default)"
 test -z "$(ip -o -6 route show default)"
 echo TLC_NAVAL294_NETPID_LOOPBACK_ONLY
 ulimit -f 32768
 exec setpriv --reuid "$1" --regid "$2" --clear-groups --no-new-privs --inh-caps=-all --ambient-caps=-all --bounding-set=-all \
 env -i HOME="$3" GRADLE_USER_HOME="$4" JAVA_HOME="$5" PATH="$5/bin:/usr/bin:/bin" TMPDIR="$6" LANG=C.UTF-8 \
 "$7" -I "$8" -p "$9" -PtlcNaval294Probe=true --offline --no-daemon runGameTestServer
' tlc-naval294 "$(id -u)" "$(id -g)" "$scratch/home" "$GRADLE_USER_HOME" "$JAVA_HOME" "$scratch/tmp" "$gradle" "$scratch/prefetch.gradle" "$module" >"$scratch/game.log" 2>&1 || game_rc=$?
python3 -B "$module/parse_naval294_result.py" "$scratch/game.log" "$game_rc"
