#!/usr/bin/env bash
# The owner personally opts in on GitHub (first attempt only), not here.
set -euo pipefail
export LC_ALL=C
if [[ "${GITHUB_ACTIONS:-}" != true || "${GITHUB_EVENT_NAME:-}" != workflow_dispatch ||
      "${RUNNER_ENVIRONMENT:-}" != github-hosted || "${RUNNER_OS:-}" != Linux ||
      "${GITHUB_RUN_ATTEMPT:-}" != 1 || "${TLC_OPERATOR_ACCEPTS_RUN:-}" != true ||
      -z "${GITHUB_REPOSITORY_OWNER:-}" || "${GITHUB_ACTOR:-}" != "$GITHUB_REPOSITORY_OWNER" ||
      "${GITHUB_TRIGGERING_ACTOR:-}" != "$GITHUB_REPOSITORY_OWNER" ]]; then
  echo "Refused: a new manual, owner-accepted, GitHub-hosted run is required." >&2
  exit 2
fi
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
python3 "$root/pack/build.py" --out "$scratch/packs"
docker_local pull --quiet "$image" >/dev/null
container="$(docker_local run --detach --pull never --network bridge --memory 6g --cpus 2 \
  --security-opt no-new-privileges \
  --env "UID=$(id -u)" --env "GID=$(id -g)" --env MEMORY=3G \
  --env TYPE=MODRINTH --env VERSION=1.21.1 --env MODRINTH_LOADER=neoforge \
  --env MODRINTH_MODPACK=/pack/tlc-lab.mrpack --env MODRINTH_MODPACK_VERSION_TYPE=release \
  --env ONLINE_MODE=TRUE --env ENABLE_WHITELIST=TRUE --env ENABLE_RCON=FALSE \
  --env EULA=TRUE \
  --mount "type=bind,source=$scratch/packs/tlc-lab-core.mrpack,target=/pack/tlc-lab.mrpack,readonly" \
  --mount "type=bind,source=$scratch/data,target=/data" "$image")"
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
docker_local exec "$container" grep -Fxq 'enable-rcon=false' /data/server.properties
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
docker_local stop --time 20 "$container" >/dev/null
printf '%s\n' 'Core reached Done with NeoForge 21.1.268 metadata and all 3 pinned mod archives present.' \
  'Online mode and whitelist enabled; RCON disabled; no host ports.' \
  'No player, fixture placement, assembly, motion, or graphics tested.' >>"${GITHUB_STEP_SUMMARY:?}"
