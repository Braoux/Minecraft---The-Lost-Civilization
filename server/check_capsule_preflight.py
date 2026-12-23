"""Private offline preflight only. No authorization, write, or world-tree attestation."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys

from alpha_tar_restore import windows_api, windows_unchanged
from check_anvil_absence import absent, checked, fingerprint, reparse, selection, unique_object, verify
from world_backup import safe_path

META_MAX = 16384
PAYLOAD_MAX = 8 * 1024 * 1024
TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}\Z")
SHA = re.compile(r"[a-f0-9]{64}\Z")
SCOPE = "stopped-restored-disposable-copy"
CAPSULE = {"schema", "source_lineage", "source_release", "base_pack_sha256",
           "lot_id", "lot_version", "selection", "author_payload_sha256"}
BASE = {"schema", "source_lineage", "source_release", "base_pack_sha256",
        "world_tree_sha256", "copy_scope"}


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(value):
    return isinstance(value, str) and SHA.fullmatch(value) is not None


def token(value):
    return isinstance(value, str) and TOKEN.fullmatch(value) is not None


def sealed_read(path, limit, metadata=False):
    path = safe_path(Path(os.path.abspath(path)))
    initial = checked(path)
    need(0 < initial.st_size <= limit, "file-size")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    win = os.name == "nt"
    stream = windows_api().open(path) if win else os.fdopen(os.open(path, flags), "rb")
    with stream:
        if win:
            native = windows_api().snapshot(stream)
            need(native[2] == initial.st_size, "input-changed")
            windows_unchanged(path, initial, stream, native)
        else:
            opened = os.fstat(stream.fileno())
            need(not reparse(opened) and fingerprint(opened) == fingerprint(initial), "input-changed")
        raw = stream.read(initial.st_size + 1)
        need(len(raw) == initial.st_size, "input-changed")
        if win:
            windows_unchanged(path, initial, stream, native)
        else:
            after = os.fstat(stream.fileno())
            need(not reparse(after) and fingerprint(after) == fingerprint(initial), "input-changed")
    need(fingerprint(checked(path)) == fingerprint(initial), "input-changed")
    return (raw if metadata else None), hashlib.sha256(raw).hexdigest(), fingerprint(initial)


def parse(raw, keys):
    value = json.loads(raw, object_pairs_hook=unique_object)
    need(type(value) is dict and value.keys() == keys and type(value["schema"]) is int and value["schema"] == 1,
         "metadata-schema")
    return value


def external_inputs(world, *inputs):
    # Paths are validated before opening any payload or metadata file.
    forbidden = {"playerdata", "advancements", "stats", "session.lock"}
    canonical = []
    world_identity = str(world).casefold()
    seen = set()
    for raw in inputs:
        need(not any(part.casefold() in forbidden for part in Path(raw).parts), "private-path")
        path = safe_path(Path(os.path.abspath(raw)))
        checked(path)
        path = safe_path(path.resolve(strict=True))
        need(not any(part.casefold() in forbidden for part in path.parts), "private-path")
        identity = str(path).casefold()
        try:
            inside = os.path.commonpath((world_identity, identity)) == world_identity
        except ValueError:
            inside = False  # Different Windows drive.
        need(not inside and identity not in seen, "inputs-must-be-distinct-and-outside-world")
        checked(path)
        seen.add(identity)
        canonical.append(path)
    return canonical


def preflight(world, capsule_path, base_path, payload_path, *, expected_capsule_sha256, expected_base_sha256,
              expected_payload_sha256, expected_preflight_sha256=None, _between=None):
    need(all(sha(x) for x in (expected_capsule_sha256, expected_base_sha256, expected_payload_sha256)),
         "pins-required")
    need(expected_preflight_sha256 is None or sha(expected_preflight_sha256), "preflight-pin")
    world = safe_path(Path(os.path.abspath(world)))
    checked(world, directory=True)
    world = safe_path(world.resolve(strict=True))
    root_before = fingerprint(checked(world, directory=True))
    absent(world / "session.lock")
    capsule_path, base_path, payload_path = external_inputs(world, capsule_path, base_path, payload_path)
    absent(world / "session.lock")
    capsule_read = sealed_read(capsule_path, META_MAX, True)
    base_read = sealed_read(base_path, META_MAX, True)
    payload_read = sealed_read(payload_path, PAYLOAD_MAX)
    need(capsule_read[1] == expected_capsule_sha256 and base_read[1] == expected_base_sha256
         and payload_read[1] == expected_payload_sha256, "pin-mismatch")
    capsule = parse(capsule_read[0], CAPSULE)
    base = parse(base_read[0], BASE)
    for field in ("source_lineage", "source_release"):
        need(token(capsule[field]) and capsule[field] == base[field], "base-lineage-or-release")
    need(sha(capsule["base_pack_sha256"]) and capsule["base_pack_sha256"] == base["base_pack_sha256"],
         "base-pack")
    need(sha(base["world_tree_sha256"]) and base["copy_scope"] == SCOPE, "base-scope-or-tree")
    need(token(capsule["lot_id"]) and token(capsule["lot_version"]), "lot-id-version")
    need(capsule["author_payload_sha256"] == expected_payload_sha256, "capsule-payload")
    selection(capsule["selection"])

    need(fingerprint(checked(world, directory=True)) == root_before, "world-root-changed")
    result = verify(world, capsule["selection"])
    need(result["status"] == "absent" and result["occupied_slots"] == 0, "selection-occupied")
    if _between is not None:
        _between()
    for path, limit, prior, metadata in (
        (capsule_path, META_MAX, capsule_read, True), (base_path, META_MAX, base_read, True),
        (payload_path, PAYLOAD_MAX, payload_read, False),
    ):
        need(sealed_read(path, limit, metadata) == prior, "input-changed")
    need(fingerprint(checked(world, directory=True)) == root_before, "world-root-changed")
    # Revérifier les slots après le second contrôle des entrées. Aucun autre fichier du monde n'est attesté.
    refreshed = verify(world, capsule["selection"])
    need(refreshed == result, "absence-receipt-changed")
    need(fingerprint(checked(world, directory=True)) == root_before, "world-root-changed")
    absent(world / "session.lock")
    binding = ["capsule-preflight-v1", capsule_read[1], base_read[1], payload_read[1], result["control_sha256"]]
    bound = hashlib.sha256(json.dumps(binding, separators=(",", ":")).encode()).hexdigest()
    # Optional rerun pin covers only the selected #357 control and pinned files, never unrelated world data.
    need(expected_preflight_sha256 is None or expected_preflight_sha256 == bound, "stale-preflight")
    return {"schema": 1, "status": "preflight-only", "selected_chunks": result["selected_chunks"],
            "layers": result["layers"], "bound_receipt_sha256": bound,
            "placement_authorized": False, "full_world_identity_verified": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("world", "capsule", "base", "payload", "expected_capsule_sha256", "expected_base_sha256", "expected_payload_sha256"):
        parser.add_argument(name)
    parser.add_argument("--expected-preflight-sha256")
    args = parser.parse_args()
    try:
        result = preflight(args.world, args.capsule, args.base, args.payload,
                           expected_capsule_sha256=args.expected_capsule_sha256,
                           expected_base_sha256=args.expected_base_sha256,
                           expected_payload_sha256=args.expected_payload_sha256,
                           expected_preflight_sha256=args.expected_preflight_sha256)
    except (ValueError, OSError, RecursionError):
        print("capsule preflight refused", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
