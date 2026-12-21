#!/usr/bin/env bash
# Runs the exact image's installer entrypoint, not its server entrypoint.
set -euo pipefail
if [[ "${GITHUB_ACTIONS:-}" != true || "${RUNNER_ENVIRONMENT:-}" != github-hosted || "${RUNNER_OS:-}" != Linux ]]; then
  echo "This preflight runs only on a fresh GitHub-hosted Linux runner." >&2
  exit 2
fi
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
docker_local() { env -u DOCKER_CONTEXT -u DOCKER_HOST docker --host unix:///var/run/docker.sock "$@"; }
image='docker.io/itzg/minecraft-server:2026.12.0-java21@sha256:b3f2444c7103216e6786d4bc4803881263e56a6820e2177db903fd2d7425a456'
scratch="$(mktemp -d)"
trap 'rm -rf -- "$scratch"' EXIT
mkdir "$scratch/data"
python3 "$root/pack/build.py" --out "$scratch/packs"
docker_local pull "$image"
docker_local run --rm --pull never --entrypoint /usr/bin/mc-image-helper \
  --user "$(id -u):$(id -g)" --read-only --tmpfs /tmp:rw,nosuid,nodev \
  --cap-drop ALL --security-opt no-new-privileges \
  --workdir /data --env HOME=/data --env EULA=FALSE \
  --mount "type=bind,source=$scratch/packs/tlc-lab-core.mrpack,target=/pack/tlc-lab.mrpack,readonly" \
  --mount "type=bind,source=$scratch/data,target=/data" "$image" \
  install-modrinth-modpack \
  --results-file=/data/.install-modrinth.env --project=/pack/tlc-lab.mrpack \
  --output-directory=/data --game-version=1.21.1 --loader=neoforge \
  --default-exclude-includes=/image/modrinth-exclude-include.json
python3 - "$scratch/packs/tlc-lab-core.mrpack" "$scratch/data" <<'PY'
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile

archive, data = map(Path, sys.argv[1:])
with zipfile.ZipFile(archive) as z:
    index = json.loads(z.read("modrinth.index.json"))
assert index["dependencies"] == {"minecraft": "1.21.1", "neoforge": "21.1.268"}
expected = {entry["path"] for entry in index["files"]}
actual = {p.relative_to(data).as_posix() for p in (data / "mods").glob("*.jar")}
assert len(expected) == 3 and expected == actual, (expected, actual)
for entry in index["files"]:
    file = data / entry["path"]
    assert entry["env"]["server"] == "required" and file.stat().st_size == entry["fileSize"]
    for algo in ("sha512", "sha1"):
        with file.open("rb") as src:
            assert hashlib.file_digest(src, algo).hexdigest() == entry["hashes"][algo]
args = data / "libraries/net/neoforged/neoforge/21.1.268/unix_args.txt"
assert args.is_file() and args.stat().st_size > 0, "NeoForge launch metadata missing"
assert (data / ".install-modrinth.env").is_file(), "installer result missing"
eula = data / "eula.txt"
if eula.is_file():
    assert not re.search(r"(?mi)^\s*eula\s*=\s*true\b", eula.read_text())
assert not (data / "world").exists(), "unexpected world generated"
assert not (data / "server.properties").exists(), "unexpected server properties generated"
print("Core install-only preflight: NeoForge 21.1.268 prepared; 3/3 server mod files match exact hashes.")
print("No Minecraft server launch, world or EULA acceptance.")
PY
