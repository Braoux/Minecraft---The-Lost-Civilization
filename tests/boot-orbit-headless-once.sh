#!/usr/bin/env bash
# Inert review candidate. Only a separate, reviewed QA push may invoke this runtime.
set -euo pipefail
export LC_ALL=C
python3 - <<'PY'
import json, os, re, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path
e=os.environ
def reject():
    sys.exit("Refused before Docker: invalid hosted one-shot event or unreviewed checkout.")
def unique(pairs):
    result={}
    for key,value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key]=value
    return result
repo="Braoux/Minecraft---The-Lost-Civilization"
base="38cb85e5411061af124a878bdf67112a7d814a2d"
required={
    "GITHUB_ACTIONS":"true", "GITHUB_EVENT_NAME":"push",
    "RUNNER_ENVIRONMENT":"github-hosted", "RUNNER_OS":"Linux",
    "GITHUB_RUN_ATTEMPT":"1", "GITHUB_REPOSITORY":repo,
    "GITHUB_REPOSITORY_OWNER":"Braoux", "GITHUB_ACTOR":"Braoux", "GITHUB_TRIGGERING_ACTOR":"Braoux",
}
if any(e.get(k)!=v for k,v in required.items()):
    reject()
try:
    sha=e["GITHUB_SHA"]
    ref=e["TLC_ORBIT_EXPECTED_REF"]
    deadline=datetime.strptime(e["TLC_ORBIT_DEADLINE_UTC"],"%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    if not datetime.now(timezone.utc)<deadline or e.get("GITHUB_REF")!=ref or not re.fullmatch(r"refs/heads/qa/orbit-runtime-[a-f0-9]{32}",ref) or not re.fullmatch(r"[a-f0-9]{40}",sha) or sha==base:
        reject()
    with Path(e["GITHUB_EVENT_PATH"]).open("rb") as f:
        raw=f.read(1048577)
    if len(raw)>1048576:
        reject()
    event=json.loads(raw,object_pairs_hook=unique)
    if any(event.get(k) is not False for k in ("created","deleted","forced")):
        reject()
    if (event["repository"]["full_name"],event["sender"]["login"],event["ref"],event["before"],event["after"])!=(repo,"Braoux",ref,base,sha):
        reject()
    head=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
    parent=subprocess.check_output(["git","show","-s","--format=%P","HEAD"],text=True).strip()
    delta=subprocess.check_output(["git","diff","--name-status",base,"HEAD"],text=True).strip().splitlines()
    if head!=sha or parent!=base or sorted(delta)!=["A\t.github/workflows/qa-once-generated.yml","A\tqa-once-runtime.sh"]:
        reject()
except (OSError, KeyError, TypeError, ValueError, AttributeError, RecursionError, subprocess.SubprocessError):
    reject()
PY

root="$(git rev-parse --show-toplevel)"
docker_local() { env -u DOCKER_CONTEXT -u DOCKER_HOST docker --host unix:///var/run/docker.sock "$@"; }
image='docker.io/itzg/minecraft-server:2026.12.0-java21@sha256:b3f2444c7103216e6786d4bc4803881263e56a6820e2177db903fd2d7425a456'
scratch="$(mktemp -d)"
container=''
cleanup() {
  if [[ -n "$container" ]]; then docker_local rm -f "$container" >/dev/null 2>&1 || true; fi
  rm -rf -- "$scratch"
}
trap cleanup EXIT
mkdir -p "$scratch/data/world/datapacks"
python3 "$root/tests/orbit-fixture/build.py" --out "$scratch/data/world/datapacks/tlc-orbit-fixture.zip"
python3 "$root/pack/build.py" --out "$scratch/packs"
export RCON_PASSWORD="$(python3 -c 'import secrets; print(secrets.token_hex(24))')"
printf '::add-mask::%s\n' "$RCON_PASSWORD"
docker_local pull --quiet "$image" >/dev/null

start() {
  container="$(docker_local run --detach --pull never --network bridge --memory 6g --cpus 2 \
    --security-opt no-new-privileges --env "UID=$(id -u)" --env "GID=$(id -g)" --env MEMORY=3G \
    --env TYPE=MODRINTH --env VERSION=1.21.1 --env MODRINTH_LOADER=neoforge \
    --env MODRINTH_MODPACK=/pack/tlc-lab.mrpack --env MODRINTH_MODPACK_VERSION_TYPE=release \
    --env ONLINE_MODE=TRUE --env ENABLE_WHITELIST=TRUE --env LEVEL=world \
    --env LEVEL_TYPE=minecraft:flat --env GENERATE_STRUCTURES=FALSE --env DIFFICULTY=peaceful \
    --env ENABLE_RCON=TRUE --env RCON_PORT=25575 --env RCON_PASSWORD --env EULA=TRUE \
    --mount "type=bind,source=$scratch/packs/tlc-lab-core.mrpack,target=/pack/tlc-lab.mrpack,readonly" \
    --mount "type=bind,source=$scratch/data,target=/data" "$image")"
  [[ -z "$(docker_local port "$container")" ]]
  local end=$((SECONDS + 440))
  while (( SECONDS < end )); do
    docker_local logs --tail 2000 "$container" >"$scratch/boot.log" 2>&1
    if grep -Eq '\[Server thread/INFO\].*Done \([^)]+\)!' "$scratch/boot.log"; then
      docker_local exec "$container" grep -Fxq 'online-mode=true' /data/server.properties
      docker_local exec "$container" grep -Fxq 'white-list=true' /data/server.properties
      docker_local exec "$container" grep -Fxq 'enable-rcon=true' /data/server.properties
      python3 - "$scratch/packs/tlc-lab-core.mrpack" "$scratch/data" <<'PY'
import hashlib, json, zipfile, sys
from pathlib import Path
archive, data = map(Path, sys.argv[1:])
with zipfile.ZipFile(archive) as pack:
    core = json.loads(pack.read("modrinth.index.json"))
entries = core["files"]
if core["dependencies"] != {"minecraft":"1.21.1", "neoforge":"21.1.268"}:
    raise SystemExit("Incorrect Core manifest")
pinned = {entry["path"] for entry in entries}
installed = {p.relative_to(data).as_posix() for p in (data/"mods").glob("*.jar")}
if len(entries) != 3 or pinned != installed:
    raise SystemExit("Unexpected Core file set")
for entry in entries:
    with (data/entry["path"]).open("rb") as jar:
        if hashlib.file_digest(jar, "sha512").hexdigest() != entry["hashes"]["sha512"]:
            raise SystemExit("Incorrect pinned Core artifact")
if not (data/"libraries/net/neoforged/neoforge/21.1.268/unix_args.txt").is_file():
    raise SystemExit("Expected NeoForge runtime metadata absent")
PY
      return
    fi
    [[ "$(docker_local inspect --format '{{.State.Running}}' "$container")" == true ]] || break
    sleep 4
  done
  echo 'Server failed to reach Done. No raw log is published.' >&2
  return 4
}

rcon() {
  timeout --kill-after=2s 10s env -u DOCKER_CONTEXT -u DOCKER_HOST \
    docker --host unix:///var/run/docker.sock exec "$container" \
    rcon-cli --host 127.0.0.1 --port 25575 "$1"
}

expect() {
  local cmd="$1" step="$2" marker="$3"
  rcon "$cmd" >"$scratch/command-result" 2>&1
  if ! grep -Fxq "Storage tlc_orbit_lab:qa has the following contents: \"$marker\"" <(tr -d '\r' <"$scratch/command-result"); then
    echo "Expected evidence not found: $step" >&2
    return 5
  fi
}

prime_chunks() {
  rcon 'execute in minecraft:overworld run forceload add 1600 1600' >"$scratch/rcon.log" 2>&1
  rcon 'execute in tlc_orbit_lab:fixture run forceload add 1600 1600' >>"$scratch/rcon.log" 2>&1
  local probes i
  probes='execute in minecraft:overworld if loaded 1600 80 1600 in tlc_orbit_lab:fixture if loaded 1600 4 1600 run data get storage tlc_orbit_lab:qa token'
  for i in {1..10}; do
    if expect "$probes" 'both chunks loaded' TLC_ORBIT_QA 2>/dev/null; then return; fi
    sleep 2
  done
  echo 'Both synthetic chunks did not become available within the bound.' >&2
  return 5
}

check_markers() {
  expect 'execute in minecraft:overworld if block 1600 80 1600 minecraft:gold_block if block 1600 4 1600 minecraft:air run data get storage tlc_orbit_lab:qa token' 'Overworld sentinel unchanged and orbital marker absent in Overworld' TLC_ORBIT_QA
  expect 'execute in tlc_orbit_lab:fixture if block 1600 4 1600 minecraft:lapis_block if block 1600 80 1600 minecraft:air run data get storage tlc_orbit_lab:qa token' 'orbital sentinel and no Overworld marker in orbit' TLC_ORBIT_QA
}

stop_cleanly() {
  rcon 'save-all flush' >"$scratch/save.log" 2>&1
  docker_local stop --time 35 "$container" >/dev/null
  [[ "$(docker_local inspect --format '{{.State.ExitCode}}' "$container")" == 0 ]]
  docker_local rm "$container" >/dev/null
  container=''
}

start
rcon 'data modify storage tlc_orbit_lab:qa token set value "TLC_ORBIT_QA"' >"$scratch/rcon.log" 2>&1
prime_chunks
expect 'execute in tlc_orbit_lab:fixture if block 1600 0 1600 minecraft:bedrock if block 1600 1 1600 minecraft:smooth_stone if block 1600 4 1600 minecraft:air run data get storage tlc_orbit_lab:qa token' 'orbital flat fixture blocks and clear sentinel site' TLC_ORBIT_QA
expect 'execute in minecraft:overworld if block 1600 80 1600 minecraft:air if block 1600 4 1600 minecraft:air run data get storage tlc_orbit_lab:qa token' 'Overworld sentinel sites clear' TLC_ORBIT_QA
rcon 'execute in minecraft:overworld run setblock 1600 80 1600 minecraft:gold_block keep' >>"$scratch/rcon.log" 2>&1
rcon 'execute in tlc_orbit_lab:fixture run setblock 1600 4 1600 minecraft:lapis_block keep' >>"$scratch/rcon.log" 2>&1
check_markers
rcon 'execute in tlc_orbit_lab:fixture run forceload remove 1600 1600' >>"$scratch/rcon.log" 2>&1
rcon 'execute in minecraft:overworld run forceload remove 1600 1600' >>"$scratch/rcon.log" 2>&1
stop_cleanly

start
# Re-use storage and world data only inside this fresh VM; don't rewrite sentinels.
prime_chunks
check_markers
rcon 'execute in tlc_orbit_lab:fixture run forceload remove 1600 1600' >>"$scratch/rcon.log" 2>&1
rcon 'execute in minecraft:overworld run forceload remove 1600 1600' >>"$scratch/rcon.log" 2>&1
stop_cleanly
unset RCON_PASSWORD
printf '%s\n' 'Two cold starts; exact orbital block palette and direct command access observed.' \
  'Both dimension-specific sentinels retained after a clean restart; no host ports.' \
  'No player, return gameplay, spacecraft, multiplayer, graphics or performance tested.' >>"${GITHUB_STEP_SUMMARY:?}"
