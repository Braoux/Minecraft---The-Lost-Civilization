#!/usr/bin/env bash
# The owner personally opts in on GitHub (first attempt only), not here.
set -euo pipefail
export LC_ALL=C
mode="$(python3 - <<'PY'
import json
import os
from pathlib import Path
import sys


def validation():
    if os.getenv("GITHUB_ACTIONS") != "true" or os.getenv("GITHUB_EVENT_NAME") != "workflow_dispatch":
        return "manual dispatch required", None
    if os.getenv("RUNNER_ENVIRONMENT") != "github-hosted" or os.getenv("RUNNER_OS") != "Linux":
        return "GitHub-hosted Linux runner required", None
    if os.getenv("GITHUB_RUN_ATTEMPT") != "1":
        return "re-run refused; use a new manual dispatch", None
    owner = os.getenv("GITHUB_REPOSITORY_OWNER")
    if not owner or os.getenv("GITHUB_ACTOR") != owner or os.getenv("GITHUB_TRIGGERING_ACTOR") != owner:
        return "repository owner must dispatch the run personally", None
    try:
        with Path(os.environ["GITHUB_EVENT_PATH"]).open("rb") as source:
            raw = source.read(1024 * 1024 + 1)
        if len(raw) > 1024 * 1024:
            return "manual dispatch payload exceeds its safety bound", None
        payload = json.loads(raw, object_pairs_hook=unique)
    except (OSError, KeyError, ValueError, UnicodeError):
        return "manual dispatch payload missing or unreadable", None
    if not isinstance(payload, dict) or not isinstance(payload.get("inputs"), dict):
        return "manual dispatch payload contains no inputs", None
    inputs = payload["inputs"]
    if "eula_confirmation" not in inputs:
        return "manual dispatch payload is missing the EULA confirmation field", None
    consent = inputs["eula_confirmation"]
    if type(consent) is not str or consent != "J ACCEPTE":
        return "EULA confirmation must be exactly J ACCEPTE; submitted text is not logged", None
    mode = inputs.get("test_mode")
    if mode not in ("boot", "rig"):
        return "manual dispatch payload must select boot or rig", None
    return None, mode


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result

reason, mode = validation()
if not reason and os.getenv("TLC_PREFLIGHT_MODE") != mode:
    reason = "validated mode differs from the original manual dispatch payload"
if reason:
    message = "Refused before Docker: " + reason
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf-8") as out:
            print(message, file=out)
    print(message, file=sys.stderr)
    sys.exit(2)
print(mode)
PY
)"
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
docker_local() { env -u DOCKER_CONTEXT -u DOCKER_HOST docker --host unix:///var/run/docker.sock "$@"; }
image='docker.io/itzg/minecraft-server:2026.12.0-java21@sha256:b3f2444c7103216e6786d4bc4803881263e56a6820e2177db903fd2d7425a456'
scratch="$(mktemp -d)"
container=''
cleanup() {
  if [[ -n "$container" ]]; then docker_local rm -f "$container" >/dev/null 2>&1 || true; fi
  rm -rf -- "$scratch"
}
trap cleanup EXIT
mkdir "$scratch/data"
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
  --mount "type=bind,source=$scratch/data,target=/data" "$image")"
unset RCON_PASSWORD
if [[ -n "$(docker_local port "$container")" ]]; then
  echo 'Refused: unexpected host port.' >&2
  exit 3
fi
deadline=$((SECONDS + 480))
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
docker_local stop --time 20 "$container" >/dev/null
printf '%s\n' 'Core reached Done with NeoForge 21.1.268 metadata and all 3 pinned mod archives present.' \
  "Online mode and whitelist enabled; no host ports. Qualification mode: $mode." \
  'No players, powered motion, multiplayer, or graphics tested.' >>"${GITHUB_STEP_SUMMARY:?}"
