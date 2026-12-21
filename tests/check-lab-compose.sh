#!/usr/bin/env bash
set -euo pipefail

root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
config() {
  docker compose -f "$root/server/compose.yaml" --env-file "$root/server/.env.example" config "$@"
}
if (unset WHITELIST; config --quiet >/dev/null 2>&1); then
  echo "La liste vide doit être refusée" >&2
  exit 1
fi
export WHITELIST=LabPlayer EULA=FALSE
config --format json | python3 -c '
import json, sys
d = json.load(sys.stdin)
s = d["services"]["minecraft"]
assert d["name"] == "tlc-lab"
assert len(s["ports"]) == 1
p = s["ports"][0]
assert p["host_ip"] == "127.0.0.1" and int(p["published"]) == int(p["target"]) == 25565
e = s["environment"]
assert e["EULA"] == "FALSE" and e["ONLINE_MODE"] == e["ENABLE_WHITELIST"] == "TRUE"
assert e["WHITELIST"] == "LabPlayer" and e["MAX_PLAYERS"] == "4"
assert (e["TYPE"], e["VERSION"], e["NEOFORGE_VERSION"]) == ("NEOFORGE", "1.21.1", "21.1.268")
assert s["image"].endswith("@sha256:b3f2444c7103216e6786d4bc4803881263e56a6820e2177db903fd2d7425a456")
print("LAB-00: configuration Compose locale validée; aucun serveur démarré.")
'
