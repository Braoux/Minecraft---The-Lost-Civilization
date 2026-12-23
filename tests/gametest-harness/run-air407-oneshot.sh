#!/usr/bin/env bash
# One-shot only, invoked by separately reviewed exact event workflow, not on a personal host.
set -euo pipefail
umask 077
[[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_ENVIRONMENT:-} == github-hosted && ${RUNNER_OS:-} == Linux ]]
[[ ${GITHUB_REPOSITORY:-} == Braoux/Minecraft---The-Lost-Civilization && ${TLC_AIR407_ARMED:-} == yes ]]
[[ ${GITHUB_RUN_ATTEMPT:-} == 1 && -n ${RUNNER_TEMP:-} && -n ${JAVA_HOME_21_X64:-} ]]
[[ $(id -u) != 0 && ${TLC_AIR407_SOURCE:-} =~ ^[0-9a-f]{40}$ ]]
approved="$TLC_AIR407_SOURCE"
[[ ${GITHUB_REF:-} == refs/heads/ci/407-air-native-elevated-levitite-once-20261223 ]]
[[ $(git rev-parse HEAD) == "$GITHUB_SHA" && $(git rev-list --parents -n1 HEAD) == "$GITHUB_SHA $approved" ]]
[[ $(git diff-tree --no-commit-id --name-status --no-renames -r HEAD) == "$(printf 'A\t%s' .github/workflows/air407-elevated-levitite-once.yml)" ]]
[[ -z $(git diff --name-only "$approved" HEAD -- tests/gametest-harness lab/playable/candidates/air407 pack/core.index.json) ]]
scratch=$(mktemp -d "$RUNNER_TEMP/tlc-air407.XXXXXXXX")
[[ $(realpath "$scratch") == "$scratch" ]]
paths=(
    tests/gametest-harness/src/air407Probe/java/fr/tlc/lab/Aircraft407ReferenceTests.java
    tests/gametest-harness/src/air407Probe/java/fr/tlc/lab/Air407NearOriginEntry.java
    tests/gametest-harness/parse_air407_result.py
    tests/gametest-harness/test_air407_result.py
    tests/gametest-harness/run_air407_owned.py
    tests/gametest-harness/test_air407_owned.py
    tests/gametest-harness/stage_core_mods.py
    tests/gametest-harness/run_air407_prefetch.py
    tests/gametest-harness/test_air407_prefetch.py
    tests/gametest-harness/build.gradle
    tests/gametest-harness/generate_fixture.py
    tests/gametest-harness/settings.gradle
    tests/gametest-harness/src/main/java/fr/tlc/lab/PadTests.java
    tests/gametest-harness/src/main/resources/META-INF/neoforge.mods.toml
    lab/playable/candidates/air407/air407_reference_pad.nbt.base64
    lab/playable/candidates/air407/air407-balanced-fixture.json
    lab/playable/candidates/air407/air407-balanced-profile.json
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
ffa3a4136dce232cc0ced1c0512d3063a8e0eb0523bad9bd5b95851dd9325ef7  tests/gametest-harness/src/air407Probe/java/fr/tlc/lab/Aircraft407ReferenceTests.java
60d2e18c1717af6ff0398dd62047d6d656574c7c9c43e99da240a9e6d2aa55c1  tests/gametest-harness/src/air407Probe/java/fr/tlc/lab/Air407NearOriginEntry.java
83ad6e00106748feb393bf9aa2cac8511f54c03d192f5a41b531281cee658542  tests/gametest-harness/parse_air407_result.py
e92a2024ee39dc18cc70bac7f9ba488991ae1b3623a23eed8c6038f24bcf999e  tests/gametest-harness/test_air407_result.py
74717312144ef9b7186b3cb6a95cdd06155e15e311a7f4d01cc2b2fff8388db2  tests/gametest-harness/run_air407_owned.py
b93dca03f04f6ad63b18eae4acb01f3b320e0350ea892dbed0cc18472c0e16f2  tests/gametest-harness/test_air407_owned.py
2a8e06c41c51d9302c172e83b97010dc7d60d492b9548f67885692762a1ff0ff  tests/gametest-harness/stage_core_mods.py
46a535c3552132f97937a2aac2ce15a881f003f7b5a7cb3c5066d12cea02d004  tests/gametest-harness/run_air407_prefetch.py
cd6e64857e79027c8c110363c68fba89266c0ed4985798c5007655d972dee029  tests/gametest-harness/test_air407_prefetch.py
6e10678009b5d3c22790b8965c79a72568fc2565932b2e3ec8baa34b40bc9c8e  tests/gametest-harness/build.gradle
b1dc4da649cba9e572cdff3f4d6e02dcf8b461c13136b1bde4cae19373bc8059  tests/gametest-harness/generate_fixture.py
b97bff3d1478438f3a255a013f7219db21c72c03b192ee81cb410a5903cc68d8  tests/gametest-harness/settings.gradle
9203c756aed3801ff5b2439b3a96046e3cc701e2afb90f6c032e4cebdca5178d  tests/gametest-harness/src/main/java/fr/tlc/lab/PadTests.java
cc27ca34bbb18002482e6decc00cd9a19b3d6354645bf60490e0b5de7ce3d267  tests/gametest-harness/src/main/resources/META-INF/neoforge.mods.toml
98da5294b700944d70489cd307cd91a306f42d4275c87e9de4211e7ae9418598  lab/playable/candidates/air407/air407_reference_pad.nbt.base64
2e499f18b3da6cb454c5a5b7d65badb7494b1ed592740165db48aef3edaa1bbf  lab/playable/candidates/air407/air407-balanced-fixture.json
ba87c87adbe7ea5a8cc6526899e73d9b5aed47312693d9f7aca304a4d86fefc8  lab/playable/candidates/air407/air407-balanced-profile.json
83038ec01b92dce0f2504f4563b18e4a4845063b7d9505627d150d9cdb31b80e  pack/core.index.json
PINS
 test "$(find . -type f | wc -l)" = 18
 bad=$(find . ! -type f ! -type d -print -quit);test -z "$bad"
)
# Synthetic parser and adapted reviewed prefetch fixtures only; no Gradle yet.
python3 -B "$module/test_air407_result.py"
python3 -B "$module/test_air407_owned.py"
python3 -B "$module/test_air407_prefetch.py"
# Same three official artifacts as #69, #259. No remote redirect or arbitrary URL.
fetch_core(){
 local name="$1" url="$2" pin="$3"
 env -i HOME="$HOME" PATH=/usr/bin:/bin LANG=C.UTF-8 curl -fsS --proto '=https' --max-time 120 --max-filesize 67108864 --retry 2 -o "$source/$name" "$url"
 echo "$pin  $source/$name" | sha256sum -c
}
fetch_core create-1.21.1-6.0.10.jar https://cdn.modrinth.com/data/LNytGWDc/versions/UjX6dr61/create-1.21.1-6.0.10.jar ef87fe5709f1ba1f5b8bb20a2925b5afb4669e178fd6d8bf10c167759eefe37a
fetch_core sable-neoforge-1.21.1-2.0.6.jar https://cdn.modrinth.com/data/T9PomCSv/versions/fg9dTRz9/sable-neoforge-1.21.1-2.0.6.jar 9c199157843bf953a47dff625fc5bb41c01a90538d35ad18e6996bbcb8a617c2
fetch_core create-aeronautics-bundled-1.21.1-1.3.3.jar https://cdn.modrinth.com/data/oWaK0Q19/versions/demX2roU/create-aeronautics-bundled-1.21.1-1.3.3.jar f430c52eedc1a20f7458c9f5b07cc212fe90869bd302c69c6dedf7b75a2a5c9f
# Exact public stock Create motor knob API: inspect the pinned classfile only.
python3 -B - "$JAVA_HOME/bin/javap" "$source/create-1.21.1-6.0.10.jar" <<'PY_MOTOR'
import re,subprocess,sys
javap,jar=sys.argv[1:]
checks={
 "com.simibubi.create.content.kinetics.motor.CreativeMotorBlockEntity":(r"public com\.simibubi\.create\.foundation\.blockEntity\.behaviour\.scrollValue\.ScrollValueBehaviour generatedSpeed;",r"public float getGeneratedSpeed\(\);"),
 "com.simibubi.create.foundation.blockEntity.behaviour.scrollValue.ScrollValueBehaviour":(r"public void setValue\(int\);",r"public int getValue\(\);"),
}
for name,pats in checks.items():
 q=subprocess.run([javap,"-public","-classpath",jar,name],capture_output=True,text=True,check=True,timeout=20)
 for pat in pats:
  if sum(bool(re.fullmatch(pat,l.strip())) for l in q.stdout.splitlines())!=1:raise SystemExit("Air407 stock motor ABI refused")
print("TLC_AIR407_STOCK_MOTOR_ABI_OK")
PY_MOTOR
# Exact Sable native signed thrust/pressure API; inspect the pinned classfile only.
python3 -B - "$JAVA_HOME/bin/javap" "$source/sable-neoforge-1.21.1-2.0.6.jar" <<'PY_PROP'
import re,subprocess,sys
q=subprocess.run([sys.argv[1],"-public","-classpath",sys.argv[2],"dev.ryanhcode.sable.api.block.propeller.BlockEntityPropeller"],capture_output=True,text=True,check=True,timeout=20)
for name in ("getScaledThrust","getAirflowScaling","getCurrentAirPressure"):
 if sum(bool(re.fullmatch(r"public default double "+name+r"\(\);",l.strip())) for l in q.stdout.splitlines())!=1:raise SystemExit("Air407 signed thrust ABI refused")
for cls,pats in {
 "dev.ryanhcode.sable.sublevel.ServerSubLevel":(r"public dev\.ryanhcode\.sable\.api\.physics\.mass\.MassData getMassTracker\(\);",),
 "dev.ryanhcode.sable.api.physics.mass.MassData":(r"public abstract double getMass\(\);",r"public abstract org\.joml\.Vector3dc getCenterOfMass\(\);"),
}.items():
 q=subprocess.run([sys.argv[1],"-public","-classpath",sys.argv[2],cls],capture_output=True,text=True,check=True,timeout=20)
 for pat in pats:
  if sum(bool(re.fullmatch(pat,l.strip())) for l in q.stdout.splitlines())!=1:raise SystemExit("Air407 mass ABI refused")
print("TLC_AIR407_SCALED_THRUST_ABI_OK")
PY_PROP
python3 -B - "$JAVA_HOME/bin/javap" "$source/create-aeronautics-bundled-1.21.1-1.3.3.jar" "$scratch" <<'PY_DIRECTION'
import re,subprocess,sys,zipfile
from pathlib import Path
name="META-INF/jarjar/dev.eriksonn.aeronautics.aeronautics-neoforge-1.21.1-1.3.3.jar"
target=Path(sys.argv[3])/"air407-abi-aero.jar"
with zipfile.ZipFile(sys.argv[2]) as z:
 info=z.getinfo(name)
 if not 0<info.file_size<=64<<20:raise SystemExit("Air407 Aero ABI artifact refused")
 with target.open("xb") as f:f.write(z.read(info))
q=subprocess.run([sys.argv[1],"-public","-classpath",str(target),"dev.eriksonn.aeronautics.content.blocks.propeller.small.smart_propeller.SmartPropellerBlockEntity"],capture_output=True,text=True,check=True,timeout=20)
if sum(bool(re.fullmatch(r"public final org\.joml\.Vector3d thrustDir;",l.strip())) for l in q.stdout.splitlines())!=1:raise SystemExit("Air407 native direction ABI refused")
target.unlink()
print("TLC_AIR407_MASS_DIRECTION_ABI_OK")
PY_DIRECTION
python3 -B "$module/stage_core_mods.py" --source "$source" --game-dir "$module/run"
printf 'TLC_AIR407_CORE_STAGING_OK\n'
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
            root.layout.buildDirectory.file('tlc-air407-runtime-classpath.txt').get().asFile.text = artifacts.collect { it.absolutePath }.sort().join('\n') + '\n'
            println('Resolved runtime classpath: ' + artifacts.size() + ' local artifacts')
        }
    }
}
GRADLE
# Same reviewed #294 P1 bounded output-only prefetch pattern, adapted to exact aircraft flags.
prefetch="$module/run_air407_prefetch.py"
if ! timeout --kill-after=20s 9m python3 -B "$prefetch" online "$scratch"; then
 echo TLC_AIR407_PREPARE_REFUSED; exit 2
fi
printf 'TLC_AIR407_PREFETCH_OK\n'
if ! timeout --kill-after=20s 4m python3 -B "$prefetch" offline "$scratch"; then
 echo TLC_AIR407_OFFLINE_DEPENDENCIES_REFUSED; exit 2
fi
printf 'TLC_AIR407_OFFLINE_DEPENDENCIES_OK\n'
# Exact public interface and concrete vector/quaternion access in resolved runtime classpath.
python3 -B - "$module/build/tlc-air407-runtime-classpath.txt" "$scratch" "$JAVA_HOME/bin/javap" <<'PY'
import re,subprocess,sys,zipfile
from pathlib import Path
paths,scratch,javap=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
classes={"Vector3dc":"xyz","Vector3d":"xyz","Quaterniondc":"xyzw","Quaterniond":"xyzw"}
hits={name:[] for name in classes}
for raw in paths.read_text().splitlines():
 p=Path(raw)
 if not p.is_file() or not p.resolve().is_relative_to(scratch):raise SystemExit("Air407 runtime classpath refusal")
 if p.suffix==".jar":
  with zipfile.ZipFile(p) as z:
   names=z.namelist()
   for name in classes:
    count=names.count("org/joml/"+name+".class")
    if count==1:hits[name].append(p)
    elif count>1:raise SystemExit("Air407 duplicate JOML class entry")
for name,axes in classes.items():
 if len(hits[name])!=1:raise SystemExit("Air407 JOML class uniqueness refusal")
 out=subprocess.run([javap,"-public","-classpath",str(hits[name][0]),"org.joml."+name],
                    capture_output=True,text=True,check=True,timeout=20).stdout
 modifier=r"abstract " if name.endswith("dc") else r"(?:final )?"
 for axis in axes:
  if sum(bool(re.fullmatch(r"public "+modifier+r"double "+axis+r"\(\);",line.strip())) for line in out.splitlines())!=1:
   raise SystemExit("Air407 JOML ABI refusal")
print("TLC_AIR407_JOML_ABI_OK")
PY
jar="$module/build/libs/tlc-gametest-harness-0.1.0.jar"
"$JAVA_HOME/bin/jar" tf "$jar" >"$scratch/jar-files.txt"
grep -Fx 'fr/tlc/lab/PadTests.class' "$scratch/jar-files.txt"
grep -Fx 'fr/tlc/lab/Air407NearOriginEntry.class' "$scratch/jar-files.txt"
grep -Fx 'fr/tlc/lab/Aircraft407ReferenceTests.class' "$scratch/jar-files.txt"
grep -Fx 'data/tlc_gametest/structure/placement_pad.nbt' "$scratch/jar-files.txt"
grep -Fx 'data/tlc_gametest/structure/air407_reference_pad.nbt' "$scratch/jar-files.txt"
# Refuse any additional Java test class or structure from a different probe.
python3 - "$scratch/jar-files.txt" <<'PY'
import re,sys
from pathlib import Path
lines=Path(sys.argv[1]).read_text().splitlines()
air=[s for s in lines if re.fullmatch(r'fr/tlc/lab/(Aircraft407ReferenceTests|Air407NearOriginEntry)(\$[^/]+)?\.class',s)]
if sorted(air)!=['fr/tlc/lab/Air407NearOriginEntry$1.class','fr/tlc/lab/Air407NearOriginEntry.class','fr/tlc/lab/Aircraft407ReferenceTests$Balance.class','fr/tlc/lab/Aircraft407ReferenceTests$Cell.class','fr/tlc/lab/Aircraft407ReferenceTests$FlightGate.class','fr/tlc/lab/Aircraft407ReferenceTests$NativeForce.class','fr/tlc/lab/Aircraft407ReferenceTests$Rig.class','fr/tlc/lab/Aircraft407ReferenceTests$Sample.class','fr/tlc/lab/Aircraft407ReferenceTests.class']:raise SystemExit('unexpected aircraft classes')
java=[s for s in lines if re.fullmatch(r'fr/tlc/lab/[^/$]+Tests\.class',s)]
struct=[s for s in lines if re.fullmatch(r'data/tlc_gametest/structure/[^/]+\.nbt',s)]
if sorted(java)!=['fr/tlc/lab/Aircraft407ReferenceTests.class','fr/tlc/lab/PadTests.class']:raise SystemExit('unexpected GameTest classes')
if sorted(struct)!=['data/tlc_gametest/structure/air407_reference_pad.nbt','data/tlc_gametest/structure/placement_pad.nbt']:raise SystemExit('unexpected GameTest structures')
PY
unzip -p "$jar" data/tlc_gametest/structure/air407_reference_pad.nbt | sha256sum | grep -Fx 'ac1565fe2af946d1af897143b991d152fb39b0b15260a0a2c11f1373aacf2c21  -'
# Recheck exact staged bytes AFTER prefetch; no stale saves/players/region or other mods.
test -d "$module/run/mods" && test "$(find "$module/run/mods" -mindepth 1 -maxdepth 1 | wc -l)" = 3
test "$(find "$module/run/mods" -mindepth 1 -maxdepth 1 -type f | wc -l)" = 3
bad=$(find "$module/run" \( -type l -o -name level.dat -o -name world -o -name tlc-air407-near-origin -o -name region -o -name playerdata -o -name dimensions -o -name datapacks \) -print -quit)
test -z "$bad"
for name in create-1.21.1-6.0.10.jar sable-neoforge-1.21.1-2.0.6.jar create-aeronautics-bundled-1.21.1-1.3.3.jar; do
 cmp -s "$source/$name" "$module/run/mods/$name"
done
printf 'eula=true\n' >"$module/run/eula.txt"
printf 'level-name=tlc-air407-near-origin\nlevel-type=minecraft:flat\ngenerate-structures=false\nserver-ip=127.0.0.1\nserver-port=0\nenable-query=false\nenable-rcon=false\nenable-status=false\nenable-jmx-monitoring=false\nonline-mode=true\nwhite-list=true\nenforce-whitelist=true\nmax-players=1\n' >"$module/run/server.properties"
printf '[]\n' >"$module/run/ops.json"
printf '[]\n' >"$module/run/whitelist.json"
# Exact pinned helper owns timeout + net/PID process group and verifies group absent
# before reading the bounded private log. Any failure leaves scratch for hosted disposal.
python3 -B "$module/run_air407_owned.py" "$scratch"
# Only verified native parser exit0 and owned process group absence reach cleanup.
test "$(realpath "$scratch")" = "$scratch"
rm -rf -- "$scratch"
test ! -e "$scratch"
echo TLC_AIR407_CLEANUP_PASS
