#!/usr/bin/env bash
# One-shot only, invoked by separately reviewed exact event workflow, not on a personal host.
set -euo pipefail
umask 077
[[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_ENVIRONMENT:-} == github-hosted && ${RUNNER_OS:-} == Linux ]]
[[ ${GITHUB_REPOSITORY:-} == Braoux/Minecraft---The-Lost-Civilization && ${TLC_GROUND289_BALANCED_ARMED:-} == yes ]]
[[ ${GITHUB_RUN_ATTEMPT:-} == 1 && -n ${RUNNER_TEMP:-} && -n ${JAVA_HOME_21_X64:-} ]]
[[ $(id -u) != 0 && ${TLC_GROUND289_BALANCED_SOURCE:-} =~ ^[0-9a-f]{40}$ ]]
approved="$TLC_GROUND289_BALANCED_SOURCE"
[[ ${GITHUB_REF:-} == refs/heads/ci/289-near-origin-once-20261223 ]]
[[ $(git rev-parse HEAD) == "$GITHUB_SHA" && $(git rev-list --parents -n1 HEAD) == "$GITHUB_SHA $approved" ]]
[[ $(git diff-tree --no-commit-id --name-status --no-renames -r HEAD) == "$(printf 'A\t%s' .github/workflows/ground289-balanced-oneshot.yml)" ]]
[[ -z $(git diff --name-only "$approved" HEAD -- tests/gametest-harness lab/playable/candidates/ground289 pack/core.index.json) ]]
scratch=$(mktemp -d "$RUNNER_TEMP/tlc-ground289-balanced.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
[[ $(realpath "$scratch") == "$scratch" ]]
paths=(
    tests/gametest-harness/src/ground289BalancedProbe/java/fr/tlc/lab/Ground289BalancedTests.java
    tests/gametest-harness/src/ground289BalancedProbe/java/fr/tlc/lab/Ground289NearOriginEntry.java
    tests/gametest-harness/parse_ground289_balanced_result.py
    tests/gametest-harness/test_ground289_balanced_result.py
    tests/gametest-harness/check_ground289_abi.py
    tests/gametest-harness/stage_core_mods.py
    tests/gametest-harness/run_ground289_balanced_prefetch.py
    tests/gametest-harness/test_ground289_balanced_prefetch.py
    tests/gametest-harness/build.gradle
    tests/gametest-harness/generate_fixture.py
    tests/gametest-harness/settings.gradle
    tests/gametest-harness/src/main/java/fr/tlc/lab/PadTests.java
    tests/gametest-harness/src/main/resources/META-INF/neoforge.mods.toml
    lab/playable/candidates/ground289/ground289_diagnostic_pad.nbt
    pack/core.index.json
)
git archive "$approved" "${paths[@]}" | tar -x -C "$scratch"
module="$scratch/tests/gametest-harness"
source="$scratch/mod-input"
mkdir "$source" "$scratch/home" "$scratch/tmp"
export TMPDIR="$scratch/tmp" HOME="$scratch/home" JAVA_HOME="$JAVA_HOME_21_X64" GRADLE_USER_HOME="$scratch/gradle-home"
export PATH="$JAVA_HOME/bin:/usr/bin:/bin"
# Every executable/source/profile input is an exact immutable reviewed file.
(
 cd "$scratch"
 sha256sum --strict -c <<'PINS'
d1bb75e6de774a5f37320c6efbb7a7818a27f468ae88287aac72c19d5f937c73  tests/gametest-harness/src/ground289BalancedProbe/java/fr/tlc/lab/Ground289BalancedTests.java
1488c508fabb4ead9ad73dba09f59a0cb4805134fb9cd81516b1e40aa72e8c92  tests/gametest-harness/src/ground289BalancedProbe/java/fr/tlc/lab/Ground289NearOriginEntry.java
d3363d527f71cd6885d2f12c1bb11acfeeaf4fd1fd8debe6a1a08b3774d4fd7b  tests/gametest-harness/parse_ground289_balanced_result.py
291812613a49132b705d679c7976659db0aa010ea8572bb803ff334834a83fd6  tests/gametest-harness/test_ground289_balanced_result.py
880f2118fe4a0d84f46e504589f15cc0bc2f622d15580c312fa9828cb69d78e4  tests/gametest-harness/check_ground289_abi.py
2a8e06c41c51d9302c172e83b97010dc7d60d492b9548f67885692762a1ff0ff  tests/gametest-harness/stage_core_mods.py
7f80514bd0a5d595c6881949e155f0bc4b0407bb2640796da825cd5ffa245e87  tests/gametest-harness/run_ground289_balanced_prefetch.py
9cc2ef38b0509dd6da3eecd95d7c6b359f5d705337b56d37015a145aaea0e954  tests/gametest-harness/test_ground289_balanced_prefetch.py
ea46f6c068e74deb46b069400911100d41d00b3ac2f5d90d8f7fab1c55f35bd4  tests/gametest-harness/build.gradle
b1dc4da649cba9e572cdff3f4d6e02dcf8b461c13136b1bde4cae19373bc8059  tests/gametest-harness/generate_fixture.py
b97bff3d1478438f3a255a013f7219db21c72c03b192ee81cb410a5903cc68d8  tests/gametest-harness/settings.gradle
9203c756aed3801ff5b2439b3a96046e3cc701e2afb90f6c032e4cebdca5178d  tests/gametest-harness/src/main/java/fr/tlc/lab/PadTests.java
cc27ca34bbb18002482e6decc00cd9a19b3d6354645bf60490e0b5de7ce3d267  tests/gametest-harness/src/main/resources/META-INF/neoforge.mods.toml
f8cb41f205a07a04b13804cb89e7ff703c00f24c42beba97c0fe492d7e01ad78  lab/playable/candidates/ground289/ground289_diagnostic_pad.nbt
83038ec01b92dce0f2504f4563b18e4a4845063b7d9505627d150d9cdb31b80e  pack/core.index.json
PINS
 test "$(find . -type f | wc -l)" = 15
 bad=$(find . ! -type f ! -type d -print -quit);test -z "$bad"
)
# Synthetic parser and adapted reviewed prefetch fixtures only; no Gradle yet.
python3 -B "$module/test_ground289_balanced_result.py"
python3 -B "$module/test_ground289_balanced_prefetch.py"
# Same three official artifacts as #69, #259. No remote redirect or arbitrary URL.
fetch_core(){
 local name="$1" url="$2" pin="$3"
 env -i HOME="$HOME" PATH=/usr/bin:/bin LANG=C.UTF-8 curl -fsS --proto '=https' --max-time 120 --max-filesize 67108864 --retry 2 -o "$source/$name" "$url"
 echo "$pin  $source/$name" | sha256sum -c
}
fetch_core create-1.21.1-6.0.10.jar https://cdn.modrinth.com/data/LNytGWDc/versions/UjX6dr61/create-1.21.1-6.0.10.jar ef87fe5709f1ba1f5b8bb20a2925b5afb4669e178fd6d8bf10c167759eefe37a
fetch_core sable-neoforge-1.21.1-2.0.6.jar https://cdn.modrinth.com/data/T9PomCSv/versions/fg9dTRz9/sable-neoforge-1.21.1-2.0.6.jar 9c199157843bf953a47dff625fc5bb41c01a90538d35ad18e6996bbcb8a617c2
fetch_core create-aeronautics-bundled-1.21.1-1.3.3.jar https://cdn.modrinth.com/data/oWaK0Q19/versions/demX2roU/create-aeronautics-bundled-1.21.1-1.3.3.jar f430c52eedc1a20f7458c9f5b07cc212fe90869bd302c69c6dedf7b75a2a5c9f
python3 -B "$module/check_ground289_abi.py" "$source" "$JAVA_HOME"
# Exact Create cogwheel state/class verified from the already pinned archive, never execute a mod.
python3 -B - "$source/create-1.21.1-6.0.10.jar" <<'PY_COG'
import json,sys,zipfile
with zipfile.ZipFile(sys.argv[1]) as z:
 names=z.namelist()
 state='assets/create/blockstates/cogwheel.json'
 for n in (state,'com/simibubi/create/content/kinetics/simpleRelays/CogWheelBlock.class','com/simibubi/create/content/kinetics/RotationPropagator.class'):
  if names.count(n)!=1:raise SystemExit('balanced cog archive refusal')
 if z.getinfo(state).file_size>65536:raise SystemExit('balanced cog state bound')
 d=json.loads(z.read(state))
 if set(d['variants'])!={'axis=x','axis=y','axis=z'} or d['variants']['axis=x'].get('model')!='create:block/cogwheel':raise SystemExit('balanced cog axis refusal')
print('TLC_GROUND289_BALANCED_COG_STATIC_OK')
PY_COG
python3 -B "$module/stage_core_mods.py" --source "$source" --game-dir "$module/run"
printf 'TLC_GROUND289_BALANCED_CORE_STAGING_OK\n'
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
            root.layout.buildDirectory.file('tlc-ground289-balanced-runtime-classpath.txt').get().asFile.text = artifacts.collect { it.absolutePath }.sort().join('\n') + '\n'
            println('Resolved runtime classpath: ' + artifacts.size() + ' local artifacts')
        }
    }
}
GRADLE
# Same reviewed #294 P1 bounded output-only prefetch pattern, adapted to exact balanced flag.
prefetch="$module/run_ground289_balanced_prefetch.py"
if ! timeout --kill-after=20s 9m python3 -B "$prefetch" online "$scratch"; then
 echo TLC_GROUND289_BALANCED_PREPARE_REFUSED; exit 2
fi
printf 'TLC_GROUND289_BALANCED_PREFETCH_OK\n'
if ! timeout --kill-after=20s 4m python3 -B "$prefetch" offline "$scratch"; then
 echo TLC_GROUND289_BALANCED_OFFLINE_DEPENDENCIES_REFUSED; exit 2
fi
printf 'TLC_GROUND289_BALANCED_OFFLINE_DEPENDENCIES_OK\n'
# Exact public interface and concrete vector/quaternion access in resolved runtime classpath.
python3 -B - "$module/build/tlc-ground289-balanced-runtime-classpath.txt" "$scratch" "$JAVA_HOME/bin/javap" <<'PY'
import re,subprocess,sys,zipfile
from pathlib import Path
paths,scratch,javap=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
classes={"Vector3dc":"xyz","Vector3d":"xyz","Quaterniondc":"xyzw","Quaterniond":"xyzw"}
hits={name:[] for name in classes}
for raw in paths.read_text().splitlines():
 p=Path(raw)
 if not p.is_file() or not p.resolve().is_relative_to(scratch):raise SystemExit("Ground289 balanced runtime classpath refusal")
 if p.suffix==".jar":
  with zipfile.ZipFile(p) as z:
   names=z.namelist()
   for name in classes:
    count=names.count("org/joml/"+name+".class")
    if count==1:hits[name].append(p)
    elif count>1:raise SystemExit("Ground289 balanced duplicate JOML class entry")
for name,axes in classes.items():
 if len(hits[name])!=1:raise SystemExit("Ground289 balanced JOML class uniqueness refusal")
 out=subprocess.run([javap,"-public","-classpath",str(hits[name][0]),"org.joml."+name],
                    capture_output=True,text=True,check=True,timeout=20).stdout
 modifier=r"abstract " if name.endswith("dc") else r"(?:final )?"
 for axis in axes:
  if sum(bool(re.fullmatch(r"public "+modifier+r"double "+axis+r"\(\);",line.strip())) for line in out.splitlines())!=1:
   raise SystemExit("Ground289 balanced JOML ABI refusal")
print("TLC_GROUND289_BALANCED_JOML_ABI_OK")
PY
jar="$module/build/libs/tlc-gametest-harness-0.1.0.jar"
"$JAVA_HOME/bin/jar" tf "$jar" >"$scratch/jar-files.txt"
grep -Fx 'fr/tlc/lab/PadTests.class' "$scratch/jar-files.txt"
grep -Fx 'fr/tlc/lab/Ground289NearOriginEntry.class' "$scratch/jar-files.txt"
grep -Fx 'fr/tlc/lab/Ground289BalancedTests.class' "$scratch/jar-files.txt"
grep -Fx 'data/tlc_gametest/structure/placement_pad.nbt' "$scratch/jar-files.txt"
grep -Fx 'data/tlc_gametest/structure/ground289_balanced_pad.nbt' "$scratch/jar-files.txt"
# Refuse any additional Java test class or structure from a different probe.
python3 - "$scratch/jar-files.txt" <<'PY'
import re,sys
from pathlib import Path
lines=Path(sys.argv[1]).read_text().splitlines()
java=[s for s in lines if re.fullmatch(r'fr/tlc/lab/[^/$]+Tests\.class',s)]
struct=[s for s in lines if re.fullmatch(r'data/tlc_gametest/structure/[^/]+\.nbt',s)]
if sorted(java)!=['fr/tlc/lab/Ground289BalancedTests.class','fr/tlc/lab/PadTests.class']:raise SystemExit('unexpected GameTest classes')
if sorted(struct)!=['data/tlc_gametest/structure/ground289_balanced_pad.nbt','data/tlc_gametest/structure/placement_pad.nbt']:raise SystemExit('unexpected GameTest structures')
PY
unzip -p "$jar" data/tlc_gametest/structure/ground289_balanced_pad.nbt | sha256sum | grep -Fx 'f8cb41f205a07a04b13804cb89e7ff703c00f24c42beba97c0fe492d7e01ad78  -'
# Recheck exact staged bytes AFTER prefetch; no stale saves/players/region or other mods.
test -d "$module/run/mods" && test "$(find "$module/run/mods" -mindepth 1 -maxdepth 1 | wc -l)" = 3
test "$(find "$module/run/mods" -mindepth 1 -maxdepth 1 -type f | wc -l)" = 3
bad=$(find "$module/run" \( -type l -o -name level.dat -o -name world -o -name tlc-ground289-near-origin -o -name region -o -name playerdata -o -name dimensions -o -name datapacks \) -print -quit)
test -z "$bad"
for name in create-1.21.1-6.0.10.jar sable-neoforge-1.21.1-2.0.6.jar create-aeronautics-bundled-1.21.1-1.3.3.jar; do
 cmp -s "$source/$name" "$module/run/mods/$name"
done
printf 'eula=true\n' >"$module/run/eula.txt"
printf 'level-name=tlc-ground289-near-origin\nlevel-type=minecraft:flat\ngenerate-structures=false\nserver-ip=127.0.0.1\nserver-port=0\nenable-query=false\nenable-rcon=false\nenable-status=false\nenable-jmx-monitoring=false\nonline-mode=true\nwhite-list=true\nenforce-whitelist=true\nmax-players=1\n' >"$module/run/server.properties"
printf '[]\n' >"$module/run/ops.json"
printf '[]\n' >"$module/run/whitelist.json"
# Real GameTest process only after prefetch closes; PID/network namespaces and privilege drop.
game_rc=0
timeout --kill-after=15s 6m sudo -n unshare --net --pid --fork --kill-child --mount-proc -- /bin/bash -c '
 set -euo pipefail
 ip link set lo up
 test "$(ip -o link show | wc -l)" -eq 1
 test "$(ip -o link show | awk -F": " "{print \$2}")" = lo
 test -z "$(ip -o -4 route show default)"
 test -z "$(ip -o -6 route show default)"
 echo TLC_GROUND289_BALANCED_NETPID_LOOPBACK_ONLY
 ulimit -f 32768
 exec setpriv --reuid "$1" --regid "$2" --clear-groups --no-new-privs --inh-caps=-all --ambient-caps=-all --bounding-set=-all \
 env -i HOME="$3" GRADLE_USER_HOME="$4" JAVA_HOME="$5" PATH="$5/bin:/usr/bin:/bin" TMPDIR="$6" LANG=C.UTF-8 \
 "$7" -I "$8" -p "$9" -PtlcGround289BalancedProbe=true -PtlcGround289NearOrigin=true --offline --no-daemon runGround289NearOrigin
' tlc-ground289-balanced "$(id -u)" "$(id -g)" "$scratch/home" "$GRADLE_USER_HOME" "$JAVA_HOME" "$scratch/tmp" "$gradle" "$scratch/prefetch.gradle" "$module" </dev/null >"$scratch/game.log" 2>&1 || game_rc=$?
# Only a real passing signed paired drive and >=1m endpoint can pass.
# Parser explicitly does not claim contact or a player-ready vehicle.
python3 -B "$module/parse_ground289_balanced_result.py" "$scratch/game.log" "$game_rc"
