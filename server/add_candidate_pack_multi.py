"""Add one unarmed pack to an exclusively owned stopped disposable copy with an exact prior catalogue."""
import hashlib
import json
import os
from pathlib import Path
import stat
import tempfile
import types
import zipfile

PKG = Path(__file__).absolute().parent
PINS = {
    "add_candidate_pack": "eb8d2ce2fb027b04189e00635e42927667ad783082551e5ebd94268471dcad04",
    "validate_prior_packs": "520674e1eed57455ab270b9d981921466e8d89d51bb0b1c06bad6415cb503f2e",
}


class CandidateUncertain(ValueError):
    """Quarantine the staged copy; no retry or promotion."""


def need(ok):
    if not ok:
        raise ValueError("multi-pack candidate refused")


def pinned(name):
    path = PKG / (name + ".py")
    need(path.resolve(strict=True) == path)
    for part in (path, *path.parents):
        stamp = part.lstat()
        need(not stat.S_ISLNK(stamp.st_mode) and not getattr(stamp, "st_file_attributes", 0) & 0x400)
    before = path.lstat()
    need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and 0 < before.st_size <= 65536)
    with path.open("rb") as stream:
        raw = stream.read(65537)
    need(hashlib.sha256(raw).hexdigest() == PINS[name])
    module = types.ModuleType("_tlc386_multi_" + name)
    module.__file__ = str(path)
    exec(compile(raw, str(path), "exec"), module.__dict__)
    return module


def close_copy(world, capsule_path, base_path, plan_path, zip_path, catalogue_path, *,
               expected_base_sha256, expected_capsule_sha256, expected_plan_sha256, expected_payload_sha256,
               expected_base_pack_sha256, expected_catalogue_sha256):
    first, prior = (pinned(name) for name in PINS)
    _, _, _, pre, checker, gen = first.load_package()
    guard = checker.guard
    need(all(pre.sha(pin) for pin in (expected_base_sha256, expected_capsule_sha256, expected_plan_sha256,
             expected_payload_sha256, expected_base_pack_sha256, expected_catalogue_sha256)))
    world = Path(world)
    need(world.is_absolute() and world.resolve(strict=True) == world)
    pre.checked(world, directory=True)
    pre.absent(world / "session.lock")
    paths = tuple(map(Path, (capsule_path, base_path, plan_path, zip_path, catalogue_path)))
    need(all(path.is_absolute() and path.resolve(strict=True) == path for path in paths))
    capsule_path, base_path, plan_path, zip_path, catalogue_path = pre.external_inputs(world, *paths)
    limits = (pre.META_MAX, pre.META_MAX, first.PLAN_CAP, first.ZIP_CAP, 64 << 10)
    pins = (expected_capsule_sha256, expected_base_sha256, expected_plan_sha256, expected_payload_sha256,
            expected_catalogue_sha256)

    def inputs_now():
        stamps = tuple(pre.sealed_read(path, limit, True) for path, limit in zip(paths, limits))
        need(tuple(entry[1] for entry in stamps) == pins)
        return stamps

    stamps = inputs_now()
    capsule, base = pre.parse(stamps[0][0], pre.CAPSULE), pre.parse(stamps[1][0], pre.BASE)
    need(base["base_pack_sha256"] == expected_base_pack_sha256)
    plan = json.loads(stamps[2][0], object_pairs_hook=pre.unique_object)
    generated = gen.generate(plan)
    zip_bytes = stamps[3][0]
    first.validate_zip(zip_bytes, generated)
    catalogue = prior.j(stamps[4][0])
    _, names = prior.catalog(catalogue)
    need(bool(names) and catalogue["new_namespace"] == plan["namespace"])
    prior_inputs = [(Path(row[key]), cap, row[sha]) for row in catalogue["prior"] for key, cap, sha in (
        ("plan_path", 128 << 10, "plan_sha256"), ("zip_path", 1 << 20, "zip_sha256"))]
    pre.external_inputs(world, *paths, *(path for path, _, _ in prior_inputs))

    def prior_inputs_now():
        values = tuple(guard.small_read(path, cap) for path, cap, _ in prior_inputs)
        need(all(guard.digest(raw) == sha for (raw, _), (_, _, sha) in zip(values, prior_inputs)))
        return values

    original_prior = prior_inputs_now()
    def verify_prior():
        outcome = prior.verify(world, catalogue_path, expected_catalogue_sha256, guard.small_read, gen.generate)
        need(outcome["ok"] is True and outcome["prior_packs"] == len(names)
             and outcome["installed"] + outcome["disabled"] == len(names)
             and outcome["placement_authorized"] is False)
        return outcome

    verified_prior = verify_prior()
    x, _, z = plan["anchor"]
    need((x // 16, z // 16) in pre.selection(capsule["selection"]))
    backup, restore = guard.support()
    target_dir = world / "datapacks"
    pre.checked(target_dir, directory=True)
    filename = plan["namespace"] + ".zip"
    target = target_dir / filename
    need(filename not in names and filename.casefold() not in guard.prior_names(target_dir))
    initial = checker.inventory(world, backup, restore)
    need(first.tree_commitment(initial[0], guard) == base["world_tree_sha256"])
    need(checker.inventory(world, backup, restore) == initial)
    expected_tree = initial[0] | {"datapacks/" + filename: ("file", len(zip_bytes), expected_payload_sha256)}
    preflight_args = dict(expected_capsule_sha256=expected_capsule_sha256,
                          expected_base_sha256=expected_base_sha256, expected_payload_sha256=expected_payload_sha256)

    descriptor, temp = tempfile.mkstemp(prefix=".tlc-multi-candidate-", dir=world.parent)
    temp = Path(temp)
    mutated = False
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(zip_bytes)
            stream.flush()
            os.fsync(stream.fileno())
        need(pre.sealed_read(temp, first.ZIP_CAP, False)[1] == expected_payload_sha256)
        need(inputs_now() == stamps and prior_inputs_now() == original_prior and verify_prior() == verified_prior)
        absence = pre.preflight(world, capsule_path, base_path, zip_path, **preflight_args)
        need(filename.casefold() not in guard.prior_names(target_dir))
        os.link(temp, target)
        mutated = True
        temp.unlink()
        observed = checker.inventory(world, backup, restore)
        need(observed[0] == expected_tree and all(observed[1].get(path) == bits
             for path, bits in initial[1].items() if path not in {"", "datapacks"}))
        need(inputs_now() == stamps and prior_inputs_now() == original_prior)
        pre.preflight(world, capsule_path, base_path, zip_path,
                      expected_preflight_sha256=absence["bound_receipt_sha256"], **preflight_args)
        need(checker.inventory(world, backup, restore) == observed)
        pre.absent(world / "session.lock")
    except (ValueError, OSError, zipfile.BadZipFile):
        if mutated:
            raise CandidateUncertain("candidate uncertain; quarantine disposable copy") from None
        raise
    finally:
        if os.path.lexists(temp):
            try:
                temp.unlink()
            except OSError:
                if mutated:
                    raise CandidateUncertain("candidate uncertain; quarantine disposable copy") from None
                raise
    return {"status": "candidate-added-unarmed", "files_added": 1, "prior_packs": len(names),
            "placement_authorized": False}
