#!/usr/bin/env bash
# Dedicated, audited one-shot continuation after the workflow's event gate.
set -euo pipefail
export LC_ALL=C
expected_base='6d3e0e1a084145511812525313306923bd538dc7'
expected_ref='refs/heads/qa/core-world-zip-restore-20261221'
if [[ "${GITHUB_ACTIONS:-}" != true || "${GITHUB_EVENT_NAME:-}" != push ||
      "${GITHUB_REPOSITORY:-}" != 'Braoux/Minecraft---The-Lost-Civilization' || "${GITHUB_REF:-}" != "$expected_ref" ||
      "${GITHUB_ACTOR:-}" != Braoux || "${GITHUB_TRIGGERING_ACTOR:-}" != Braoux ||
      "${GITHUB_REPOSITORY_OWNER:-}" != Braoux || "${GITHUB_RUN_ATTEMPT:-}" != 1 ||
      "${RUNNER_ENVIRONMENT:-}" != github-hosted || "${RUNNER_OS:-}" != Linux ]]; then
  echo 'Refused unexpected QA execution context before Docker.' >&2
  exit 2
fi
root="$(git rev-parse --show-toplevel)"
cd "$root"
[[ "$(git rev-list --parents -n1 HEAD)" == "${GITHUB_SHA:?} $expected_base" ]]
expected_delta="$(printf 'A\t%s\n' '.github/workflows/core-world-zip-restore.yml' 'tests/run-core-world-zip-restore.sh' 'tests/verify-core-rig-restart.py' 'tests/verify-world-zip-bytes.py')"
[[ "$(git diff --name-status "$expected_base" HEAD)" == "$expected_delta" ]]
mode=rig
docker_local() { env -u DOCKER_CONTEXT -u DOCKER_HOST docker --host unix:///var/run/docker.sock "$@"; }
image='docker.io/itzg/minecraft-server:2026.12.0-java21@sha256:b3f2444c7103216e6786d4bc4803881263e56a6820e2177db903fd2d7425a456'
scratch="$(mktemp -d)"
container=''
cleanup() {
  if [[ -n "$container" ]]; then docker_local rm -f "$container" >/dev/null 2>&1 || true; fi
  rm -rf -- "$scratch"
}
trap cleanup EXIT
source_data="$scratch/data"
data_dir="$source_data"
mkdir "$source_data"
rcon_env=(--env ENABLE_RCON=FALSE)
if [[ "$mode" == rig ]]; then
  src="$root/tests/lab03-vehicle/datapack"
  test -f "$src/data/tlc_lab03/function/spawn.mcfunction"
  test -f "$src/data/tlc_lab03/function/assemble.mcfunction"
  mkdir -p "$scratch/data/world/datapacks"
  cp -R -- "$src" "$scratch/data/world/datapacks/tlc_lab03"
  export RCON_PASSWORD="$(python3 -c 'import secrets; print(secrets.token_hex(24))')"
  printf '::add-mask::%s\n' "$RCON_PASSWORD"
  rcon_env=(--env ENABLE_RCON=TRUE --env RCON_PORT=25575 --env RCON_PASSWORD)
fi
python3 "$root/pack/build.py" --out "$scratch/packs"
docker_local pull --quiet "$image" >/dev/null
start_core() {
container="$(docker_local run --detach --pull never --network bridge --memory 6g --cpus 2 \
  --security-opt no-new-privileges \
  --env "UID=$(id -u)" --env "GID=$(id -g)" --env MEMORY=3G \
  --env TYPE=MODRINTH --env VERSION=1.21.1 --env MODRINTH_LOADER=neoforge \
  --env MODRINTH_MODPACK=/pack/tlc-lab.mrpack --env MODRINTH_MODPACK_VERSION_TYPE=release \
  --env ONLINE_MODE=TRUE --env ENABLE_WHITELIST=TRUE --env LEVEL=world \
  --env LEVEL_TYPE=minecraft:flat --env GENERATE_STRUCTURES=FALSE --env DIFFICULTY=peaceful \
  "${rcon_env[@]}" \
  --env EULA=TRUE \
  --mount "type=bind,source=$scratch/packs/tlc-lab-core.mrpack,target=/pack/tlc-lab.mrpack,readonly" \
  --mount "type=bind,source=$data_dir,target=/data" "$image")"
}
wait_ready() {
if [[ -n "$(docker_local port "$container")" ]]; then
  echo 'Refused: unexpected host port.' >&2
  exit 3
fi
deadline=$((SECONDS + 210))
ready=0
while (( SECONDS < deadline )); do
  docker_local logs --tail 2000 "$container" >"$scratch/boot.log" 2>&1
  if grep -Eq '\[Server thread/INFO\].*Done \([^)]+\)!' "$scratch/boot.log"; then
    ready=1
    break
  fi
  if [[ "$(docker_local inspect --format '{{.State.Running}}' "$container")" != true ]]; then
    break
  fi
  sleep 4
done
if [[ "$ready" != 1 ]]; then
  echo 'Core boot did not reach Done within the bound. Raw logs are not published.' >&2
  exit 4
fi
docker_local exec "$container" grep -Fxq 'online-mode=true' /data/server.properties
docker_local exec "$container" grep -Fxq 'white-list=true' /data/server.properties
if [[ "$mode" == rig ]]; then
  docker_local exec "$container" grep -Fxq 'enable-rcon=true' /data/server.properties
else
  docker_local exec "$container" grep -Fxq 'enable-rcon=false' /data/server.properties
fi
}
restart_password="$RCON_PASSWORD"
start_core
unset RCON_PASSWORD
wait_ready
python3 - "$scratch/packs/tlc-lab-core.mrpack" "$scratch/data" <<'PY'
import hashlib
import json
from pathlib import Path
import sys
import zipfile

archive, data = map(Path, sys.argv[1:])
with zipfile.ZipFile(archive) as z:
    idx = json.loads(z.read("modrinth.index.json"))
assert idx["dependencies"] == {"minecraft": "1.21.1", "neoforge": "21.1.268"}
expected = {entry["path"] for entry in idx["files"]}
assert len(expected) == 3 and expected == {p.relative_to(data).as_posix() for p in (data / "mods").glob("*.jar")}
for entry in idx["files"]:
    with (data / entry["path"]).open("rb") as f:
        assert hashlib.file_digest(f, "sha512").hexdigest() == entry["hashes"]["sha512"]
args = data / "libraries/net/neoforged/neoforge/21.1.268/unix_args.txt"
assert args.is_file()
PY
if [[ "$mode" == rig ]]; then
  # The client is inside the container and uses loopback. No host port is published.
  rcon() {
    timeout --kill-after=2s 10s env -u DOCKER_CONTEXT -u DOCKER_HOST \
      docker --host unix:///var/run/docker.sock exec "$container" \
      rcon-cli --host 127.0.0.1 --port 25575 "$1"
  }
  position='execute in minecraft:overworld positioned 1600 80 1600 run'
  evidence="$scratch/evidence"
  mkdir "$evidence"
  rcon 'execute in minecraft:overworld run forceload add 1600 1600' >"$scratch/rcon.log" 2>&1
  rcon 'data modify storage tlc_lab03:probe loaded set value "TLC_CHUNK_LOADED"' >>"$scratch/rcon.log" 2>&1
  rcon 'data modify storage tlc_lab03:probe placed set value "TLC_WHEEL_PLACED"' >>"$scratch/rcon.log" 2>&1
  rcon 'data modify storage tlc_lab03:probe air set value "TLC_SOURCE_VACATED"' >>"$scratch/rcon.log" 2>&1
  loaded=0
  for _ in {1..5}; do
    rcon 'execute in minecraft:overworld if loaded 1600 80 1600 run data get storage tlc_lab03:probe loaded' >"$evidence/loaded"
    if grep -Fq 'has the following contents: "TLC_CHUNK_LOADED"' "$evidence/loaded"; then loaded=1; break; fi
    sleep 2
  done
  [[ "$loaded" == 1 ]]
  rcon 'execute in minecraft:overworld run fill 1600 79 1600 1604 79 1604 minecraft:stone keep' >>"$scratch/rcon.log" 2>&1
  rcon "$position sable info @e" >"$evidence/before"
  python3 "$root/tests/verify-headless-rig-evidence.py" --baseline-only "$evidence"
  rcon "$position function tlc_lab03:spawn" >>"$scratch/rcon.log" 2>&1
  rcon 'execute in minecraft:overworld if block 1601 81 1601 offroad:wheel_mount[facing=west] run data get storage tlc_lab03:probe placed' >"$evidence/placed"
  python3 "$root/tests/verify-headless-rig-evidence.py" --before-assembly "$evidence"
  rcon "$position function tlc_lab03:assemble" >"$evidence/assemble"
  rcon 'execute in minecraft:overworld if block 1601 81 1601 minecraft:air run data get storage tlc_lab03:probe air' >"$evidence/vacated"
  rcon "$position sable info @e" >"$evidence/all"
  rcon "$position sable info @l" >"$evidence/latest"
  python3 "$root/tests/verify-headless-rig-evidence.py" "$evidence" >>"${GITHUB_STEP_SUMMARY:?}"
  rcon 'execute in minecraft:overworld run forceload remove 1600 1600' >>"$scratch/rcon.log" 2>&1
fi

# Initial independent placement/assembly proof has already passed.
rcon 'execute in minecraft:overworld run forceload add 1600 1600' >>"$scratch/rcon.log" 2>&1
rcon 'save-all flush' >"$scratch/save.reply" 2>&1
grep -Fq 'Saved the game' "$scratch/save.reply" || {
  echo 'Restart inconclusive: no accepted flush acknowledgement.' >&2; exit 5;
}
# The socket may close as the stop command completes; exit status and save markers are the gate.
rcon 'stop' >"$scratch/stop.reply" 2>&1 || true
first_container="$container"
deadline=$((SECONDS + 55))
stopped=0
while (( SECONDS < deadline )); do
  if [[ "$(docker_local inspect --format '{{.State.Running}}' "$first_container")" == false ]]; then
    stopped=1
    break
  fi
  sleep 2
done
[[ "$stopped" == 1 && "$(docker_local inspect --format '{{.State.ExitCode}}' "$first_container")" == 0 ]] || {
  echo 'Restart inconclusive: first process did not stop cleanly inside deadline.' >&2; exit 6;
}
docker_local logs --tail 2000 "$first_container" >"$scratch/stop.log" 2>&1
grep -Eq 'Stopping server|Stopping the server' "$scratch/stop.log"
grep -Eq 'All dimensions are saved|All chunks are saved' "$scratch/stop.log"
test -s "$scratch/data/world/level.dat"
docker_local rm "$first_container" >/dev/null
container=''
printf '%s\n' 'ZIP QA: source rig verified and first server flushed and stopped cleanly.' >>"${GITHUB_STEP_SUMMARY:?}"
archive="$scratch/core-world.zip"
snapshot="$scratch/original-world.json"
restore_data="$scratch/restore-data"
mkdir "$restore_data"
[[ "$restore_data" != "$source_data" && ! -e "$restore_data/world" ]]
python3 "$root/tests/verify-world-zip-bytes.py" snapshot "$source_data/world" "$snapshot"
python3 "$root/server/world_backup.py" backup "$source_data/world" "$archive"
python3 "$root/server/world_backup.py" verify "$archive"
python3 "$root/server/world_backup.py" restore "$archive" "$restore_data/world"
python3 "$root/tests/verify-world-zip-bytes.py" compare "$restore_data/world" "$snapshot" >>"${GITHUB_STEP_SUMMARY:?}"
data_dir="$restore_data"
export RCON_PASSWORD="$restart_password"
start_core
unset RCON_PASSWORD restart_password
[[ "$container" != "$first_container" ]]
actual_mount="$(docker_local inspect --format '{{range .Mounts}}{{if eq .Destination "/data"}}{{.Source}}{{end}}{{end}}' "$container")"
[[ "$actual_mount" == "$restore_data" && "$actual_mount" != "$source_data" ]]
wait_ready
printf '%s\n' 'ZIP QA: a different container reached Ready with only the new restored data mount.' >>"${GITHUB_STEP_SUMMARY:?}"

restored="$scratch/reopened"
mkdir "$restored"
rcon 'execute in minecraft:overworld run forceload add 1600 1600' >>"$scratch/rcon.log" 2>&1
found=0
for _ in {1..10}; do
  rcon 'execute in minecraft:overworld if loaded 1600 80 1600 run data get storage tlc_lab03:probe loaded' >"$restored/loaded"
  rcon 'execute in minecraft:overworld if block 1601 81 1601 minecraft:air run data get storage tlc_lab03:probe air' >"$restored/vacated"
  rcon "$position sable info @e" >"$restored/all"
  rcon "$position sable info @l" >"$restored/latest"
  if python3 "$root/tests/verify-core-rig-restart.py" --quiet "$evidence" "$restored"; then
    found=1
    break
  fi
  sleep 4
done
if [[ "$found" != 1 ]]; then
  python3 "$root/tests/verify-core-rig-restart.py" "$evidence" "$restored" || true
  echo 'ZIP restore inconclusive: the archive-only server did not recover the same independently validated rig in the loaded pad.' >&2
  exit 7
fi
python3 "$root/tests/verify-core-rig-restart.py" "$evidence" "$restored" >>"${GITHUB_STEP_SUMMARY:?}"
rcon 'execute in minecraft:overworld run forceload remove 1600 1600' >>"$scratch/rcon.log" 2>&1
docker_local stop --time 20 "$container" >/dev/null
python3 "$root/tests/verify-world-zip-bytes.py" compare "$source_data/world" "$snapshot" >/dev/null
printf '%s\n' 'ZIP QA: the original stopped world remained byte-for-byte unchanged.' >>"${GITHUB_STEP_SUMMARY:?}"
