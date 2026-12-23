#!/usr/bin/env bash
# One-shot only, invoked by separately reviewed exact event workflow, not on a personal host.
set -euo pipefail
umask 077
[[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_ENVIRONMENT:-} == github-hosted && ${RUNNER_OS:-} == Linux ]]
[[ ${GITHUB_REPOSITORY:-} == Braoux/Minecraft---The-Lost-Civilization && ${TLC_GROUND289_CONTACT_ARMED:-} == yes ]]
[[ ${GITHUB_RUN_ATTEMPT:-} == 1 && -n ${RUNNER_TEMP:-} && -n ${JAVA_HOME_21_X64:-} ]]
[[ $(id -u) != 0 && ${TLC_GROUND289_CONTACT_SOURCE:-} =~ ^[0-9a-f]{40}$ ]]
approved="$TLC_GROUND289_CONTACT_SOURCE"
[[ $(git rev-parse HEAD^) == "$approved" ]]
[[ -z $(git diff --name-only "$approved" HEAD -- tests/gametest-harness lab/playable/candidates/ground289 pack/core.index.json) ]]
scratch=$(mktemp -d "$RUNNER_TEMP/tlc-ground289-contact.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
[[ $(realpath "$scratch") == "$scratch" ]]
git archive "$approved" tests/gametest-harness lab/playable/candidates/ground289 pack/core.index.json | tar -x -C "$scratch"
module="$scratch/tests/gametest-harness"
source="$scratch/mod-input"
mkdir "$source" "$scratch/home" "$scratch/tmp"
export TMPDIR="$scratch/tmp" HOME="$scratch/home" JAVA_HOME="$JAVA_HOME_21_X64" GRADLE_USER_HOME="$scratch/gradle-home"
export PATH="$JAVA_HOME/bin:$PATH"
# Exact independent #289 geometry diagnostic, parser, ABI checker and unchanged #291 fixture: no live copies.
(
 cd "$scratch"
 echo "66df8c6fb3c7401301b4a3b36adae52a22b49cbf10bdd594c0f6a2acb53dac27  tests/gametest-harness/src/ground289ContactProbe/java/fr/tlc/lab/Ground289ContactDiagnosticTests.java" | sha256sum -c
 echo "edf8e8ab110bdfbad9304a16f2ffecf05606c926ac962a675afc0a84b6b0d726  tests/gametest-harness/parse_ground289_contact.py" | sha256sum -c
 echo "f7190e387d5fccdcaa2b0e975581e0267bab292306e25184f696b3fd73f6c7e7  tests/gametest-harness/test_parse_ground289_contact.py" | sha256sum -c
 echo "f826ff9f48c2d7388771fbd270c5f32d1ac9b7994d9994ab2349a2d8c9852436  tests/gametest-harness/check_ground289_contact_abi.py" | sha256sum -c
 echo "880f2118fe4a0d84f46e504589f15cc0bc2f622d15580c312fa9828cb69d78e4  tests/gametest-harness/check_ground289_abi.py" | sha256sum -c
 echo "f8cb41f205a07a04b13804cb89e7ff703c00f24c42beba97c0fe492d7e01ad78  lab/playable/candidates/ground289/ground289_diagnostic_pad.nbt" | sha256sum -c
 echo "9203c756aed3801ff5b2439b3a96046e3cc701e2afb90f6c032e4cebdca5178d  tests/gametest-harness/src/main/java/fr/tlc/lab/PadTests.java" | sha256sum -c
 echo "83038ec01b92dce0f2504f4563b18e4a4845063b7d9505627d150d9cdb31b80e  pack/core.index.json" | sha256sum -c
)
# Check fixed parser fixtures before network prefetch; these are synthetic only.
python3 -B "$module/test_parse_ground289_contact.py"
# Same three official artifacts as #69, #259. No remote redirect or arbitrary URL.
fetch_core(){
 local name="$1" url="$2" pin="$3"
 curl -fsS --proto '=https' --max-time 120 --max-filesize 67108864 --retry 2 -o "$source/$name" "$url"
 echo "$pin  $source/$name" | sha256sum -c
}
fetch_core create-1.21.1-6.0.10.jar https://cdn.modrinth.com/data/LNytGWDc/versions/UjX6dr61/create-1.21.1-6.0.10.jar ef87fe5709f1ba1f5b8bb20a2925b5afb4669e178fd6d8bf10c167759eefe37a
fetch_core sable-neoforge-1.21.1-2.0.6.jar https://cdn.modrinth.com/data/T9PomCSv/versions/fg9dTRz9/sable-neoforge-1.21.1-2.0.6.jar 9c199157843bf953a47dff625fc5bb41c01a90538d35ad18e6996bbcb8a617c2
fetch_core create-aeronautics-bundled-1.21.1-1.3.3.jar https://cdn.modrinth.com/data/oWaK0Q19/versions/demX2roU/create-aeronautics-bundled-1.21.1-1.3.3.jar f430c52eedc1a20f7458c9f5b07cc212fe90869bd302c69c6dedf7b75a2a5c9f
python3 -B "$module/check_ground289_contact_abi.py" "$source" "$JAVA_HOME"
python3 -B "$module/stage_core_mods.py" --source "$source" --game-dir "$module/run"
printf 'TLC_GROUND289_CONTACT_CORE_STAGING_OK\n'
zip="$scratch/gradle.zip"
curl -fsSL --proto '=https' --proto-redir '=https' --max-time 180 --retry 2 https://services.gradle.org/distributions/gradle-9.2.1-bin.zip -o "$zip"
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
            root.layout.buildDirectory.file('tlc-ground289-contact-runtime-classpath.txt').get().asFile.text = artifacts.collect { it.absolutePath }.sort().join('\n') + '\n'
            println('Resolved runtime classpath: ' + artifacts.size() + ' local artifacts')
        }
    }
}
GRADLE
# Build exactly the opt-in source set and materialize the runtime dependencies before isolated launch.
if ! timeout 8m "$gradle" -I "$scratch/prefetch.gradle" -p "$module" -PtlcGround289ContactProbe=true --no-daemon clean jar prepareGameTestServerRun tlcPrefetchRuntimeClasspath >"$scratch/prepare.log" 2>&1; then
    echo TLC_GROUND289_CONTACT_PREPARE_REFUSED
    exit 2
fi
printf 'TLC_GROUND289_CONTACT_PREFETCH_OK\n'
if ! timeout 3m "$gradle" -I "$scratch/prefetch.gradle" -p "$module" -PtlcGround289ContactProbe=true --offline --no-daemon prepareGameTestServerRun tlcPrefetchRuntimeClasspath >"$scratch/offline-deps.log" 2>&1; then
    echo TLC_GROUND289_CONTACT_OFFLINE_DEPENDENCIES_REFUSED
    exit 2
fi
printf 'TLC_GROUND289_CONTACT_OFFLINE_DEPENDENCIES_OK\n'
# Exact public interface and concrete vector/quaternion access in resolved runtime classpath.
python3 -B - "$module/build/tlc-ground289-contact-runtime-classpath.txt" "$scratch" "$JAVA_HOME/bin/javap" <<'PY'
import re,subprocess,sys,zipfile
from pathlib import Path
paths,scratch,javap=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
classes={"Vector3dc":"xyz","Vector3d":"xyz","Quaterniondc":"xyzw","Quaterniond":"xyzw"}
hits={name:[] for name in classes}
for raw in paths.read_text().splitlines():
 p=Path(raw)
 if not p.is_file() or not p.resolve().is_relative_to(scratch):raise SystemExit("Ground289 contact runtime classpath refusal")
 if p.suffix==".jar":
  with zipfile.ZipFile(p) as z:
   names=z.namelist()
   for name in classes:
    count=names.count("org/joml/"+name+".class")
    if count==1:hits[name].append(p)
    elif count>1:raise SystemExit("Ground289 contact duplicate JOML class entry")
for name,axes in classes.items():
 if len(hits[name])!=1:raise SystemExit("Ground289 contact JOML class uniqueness refusal")
 out=subprocess.run([javap,"-public","-classpath",str(hits[name][0]),"org.joml."+name],
                    capture_output=True,text=True,check=True,timeout=20).stdout
 modifier=r"abstract " if name.endswith("dc") else r"(?:final )?"
 for axis in axes:
  if sum(bool(re.fullmatch(r"public "+modifier+r"double "+axis+r"\(\);",line.strip())) for line in out.splitlines())!=1:
   raise SystemExit("Ground289 contact JOML ABI refusal")
print("TLC_GROUND289_CONTACT_JOML_ABI_OK")
PY
jar="$module/build/libs/tlc-gametest-harness-0.1.0.jar"
"$JAVA_HOME/bin/jar" tf "$jar" >"$scratch/jar-files.txt"
grep -Fx 'fr/tlc/lab/PadTests.class' "$scratch/jar-files.txt"
grep -Fx 'fr/tlc/lab/Ground289ContactDiagnosticTests.class' "$scratch/jar-files.txt"
grep -Fx 'data/tlc_gametest/structure/placement_pad.nbt' "$scratch/jar-files.txt"
grep -Fx 'data/tlc_gametest/structure/ground289_diagnostic_pad.nbt' "$scratch/jar-files.txt"
# Refuse any additional Java test class or structure from a different probe.
python3 - "$scratch/jar-files.txt" <<'PY'
import re,sys
from pathlib import Path
lines=Path(sys.argv[1]).read_text().splitlines()
java=[s for s in lines if re.fullmatch(r'fr/tlc/lab/[^/$]+Tests\.class',s)]
struct=[s for s in lines if re.fullmatch(r'data/tlc_gametest/structure/[^/]+\.nbt',s)]
if sorted(java)!=['fr/tlc/lab/Ground289ContactDiagnosticTests.class','fr/tlc/lab/PadTests.class']:raise SystemExit('unexpected GameTest classes')
if sorted(struct)!=['data/tlc_gametest/structure/ground289_diagnostic_pad.nbt','data/tlc_gametest/structure/placement_pad.nbt']:raise SystemExit('unexpected GameTest structures')
PY
unzip -p "$jar" data/tlc_gametest/structure/ground289_diagnostic_pad.nbt | sha256sum | grep -Fx 'f8cb41f205a07a04b13804cb89e7ff703c00f24c42beba97c0fe492d7e01ad78  -'
test ! -e "$module/run/world"
test ! -e "$module/run/playerdata"
printf 'eula=true\n' >"$module/run/eula.txt"
printf 'server-ip=127.0.0.1\nserver-port=0\nenable-query=false\nenable-rcon=false\nenable-status=false\nonline-mode=true\nwhite-list=true\nenforce-whitelist=true\nmax-players=1\n' >"$module/run/server.properties"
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
 echo TLC_GROUND289_NETPID_LOOPBACK_ONLY
 ulimit -f 32768
 exec setpriv --reuid "$1" --regid "$2" --clear-groups --no-new-privs --inh-caps=-all --ambient-caps=-all --bounding-set=-all \
 env -i HOME="$3" GRADLE_USER_HOME="$4" JAVA_HOME="$5" PATH="$5/bin:/usr/bin:/bin" TMPDIR="$6" LANG=C.UTF-8 \
 "$7" -I "$8" -p "$9" -PtlcGround289ContactProbe=true --offline --no-daemon runGameTestServer
' tlc-ground289-contact "$(id -u)" "$(id -g)" "$scratch/home" "$GRADLE_USER_HOME" "$JAVA_HOME" "$scratch/tmp" "$gradle" "$scratch/prefetch.gradle" "$module" >"$scratch/game.log" 2>&1 || game_rc=$?
# Complete geometry is diagnostic even if the original unchanged traction endpoint failed.
# Parser explicitly publishes game_exit, actual_contact_proof=0 and traction_proof=0.
python3 -B "$module/parse_ground289_contact.py" "$scratch/game.log" "$game_rc"
