#!/usr/bin/env bash
# Synthetic CI fixture only. Never accept externally supplied volumes or world data.
set -euo pipefail
export LC_ALL=C
if [[ "${GITHUB_ACTIONS:-}" != true || "${RUNNER_ENVIRONMENT:-}" != github-hosted || "${RUNNER_OS:-}" != Linux ]]; then
  echo "This fixture is restricted to the isolated GitHub-hosted Linux runner." >&2
  exit 2
fi
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
docker_local() { env -u DOCKER_CONTEXT -u DOCKER_HOST docker --host unix:///var/run/docker.sock "$@"; }
helper='docker.io/library/busybox:1.37.0@sha256:5b0da975d434fb4475a57a353c505122dffbe8b066b7414a3a4391e20bc41028'
sandbox=(--network none --read-only --cap-drop ALL --security-opt no-new-privileges)
tag="tlc-fixture-$(python3 -c 'import uuid; print(uuid.uuid4().hex)')"
scratch="$(mktemp -d)"
src="$tag-src"
dst="$tag-dst"
active=''
owned=()
owner() {
  docker_local volume inspect --format '{{ index .Labels "tlc.fixture" }}' "$1"
}
cleanup() {
  local v
  if [[ -n "$active" ]]; then docker_local rm -f "$active" >/dev/null || true; fi
  for v in "${owned[@]}"; do
    if [[ "$(owner "$v")" == "$tag" ]]; then docker_local volume rm "$v" >/dev/null || true; fi
  done
  rm -rf -- "$scratch"
}
trap cleanup EXIT

create_fixture_volume() {
  local v="$1"
  if docker_local volume inspect "$v" >/dev/null 2>&1; then
    echo "Refused existing volume: $v" >&2
    return 3
  fi
  docker_local volume create --driver local --label "tlc.fixture=$tag" "$v" >/dev/null
  [[ "$(owner "$v")" == "$tag" ]] || return 4
  owned+=("$v")
}
quiet_fixture_volume() {
  local v="$1" attached
  [[ "$v" == "$src" || "$v" == "$dst" ]] || return 4
  [[ "$(owner "$v")" == "$tag" ]] || return 4
  attached="$(docker_local ps -q --filter "volume=$v")" || return 4
  [[ -z "$attached" ]] || return 5
}
export_fixture() {
  local v="$1" out="$2"
  quiet_fixture_volume "$v" || return "$?"
  docker_local run --rm "${sandbox[@]}" \
    --mount "type=volume,source=$v,target=/data,readonly,volume-nocopy" \
    "$helper" tar -C /data -cf - . >"$out"
}
import_fixture() {
  local input="$1"
  quiet_fixture_volume "$dst" || return "$?"
  docker_local run --rm -i "${sandbox[@]}" \
    --mount "type=volume,source=$dst,target=/data,volume-nocopy" "$helper" \
    sh -ec 'test -z "$(find /data -mindepth 1 -maxdepth 1 -print)" || exit 6; tar -C /data -xf -' <"$input"
}

docker_local info >/dev/null
docker_local pull "$helper" >/dev/null
create_fixture_volume "$src"
create_fixture_volume "$dst"
docker_local run --rm "${sandbox[@]}" \
  --mount "type=volume,source=$src,target=/data,volume-nocopy" "$helper" sh -ec '
    mkdir /data/region
    printf "synthetic level\n" > /data/level.dat
    printf "synthetic region\000\001\n" > /data/region/r.0.0.mca
  '
active="$(docker_local run -d "${sandbox[@]}" \
  --mount "type=volume,source=$src,target=/data,readonly,volume-nocopy" "$helper" sleep 120)"
code=0
export_fixture "$src" "$scratch/blocked.tar" || code=$?
[[ "$code" == 5 && ! -e "$scratch/blocked.tar" ]]
docker_local rm -f "$active" >/dev/null
active=''

export_fixture "$src" "$scratch/source.tar"
mkdir "$scratch/export"
tar -C "$scratch/export" -xf "$scratch/source.tar"
python3 "$root/server/world_backup.py" backup "$scratch/export" "$scratch/world.zip"
python3 "$root/server/world_backup.py" verify "$scratch/world.zip"
python3 "$root/server/world_backup.py" restore "$scratch/world.zip" "$scratch/restored"
tar --owner=0 --group=0 -C "$scratch/restored" -cf "$scratch/restore.tar" .
import_fixture "$scratch/restore.tar"
code=0
import_fixture "$scratch/restore.tar" || code=$?
[[ "$code" == 6 ]]
export_fixture "$dst" "$scratch/destination.tar"
mkdir "$scratch/destination"
tar -C "$scratch/destination" -xf "$scratch/destination.tar"
diff -r "$scratch/export" "$scratch/destination"
export_fixture "$src" "$scratch/source-after.tar"
cmp "$scratch/source.tar" "$scratch/source-after.tar"
echo 'LAB-09 fixture: active source refused, untouched source, empty destination restored, overwrite refused.'
