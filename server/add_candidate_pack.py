"""Private create-only installation into a prepared, exclusively owned stopped copy."""
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import zipfile

PKG = Path(__file__).absolute().parent
PINS = {
    "world_backup": "5dac02a80698313cf15242402254c93305df47f4d5fef4b0d3017f42d3da7051",
    "alpha_tar_restore": "867ad7960e978374b270b7e756b9972d870b359f72aee9a25452be8bb5ca1643",
    "check_anvil_absence": "7e85e593e0cb376fb91c7687290f942fbbe607fa358e1884441722afcf162c23",
    "check_capsule_preflight": "1f2b1c7d7956a59b276cc0437925da9a63ac0f75ca7f2b9f481c6c55bff44dd5",
    "compare_stopped_tree": "0e6d3cb69b39cd2700cfcacf432c621ab643ef9621c83102ca3dd9efaeed0e79",
    "generate_marker_pack": "58c3bac015cdb4c018b0a329b85073af380bfdb3bce989235d82c1c81a74b4b8",
}
ZIP_CAP = 128 * 1024
PLAN_CAP = 64 * 1024


class CandidateUncertain(ValueError):
    """Own and quarantine the disposable copy; no retry or promotion."""


def need(ok):
    if not ok:
        raise ValueError("candidate preparation refused")


def pinned(name):
    """Only trusted fixed sibling code. Refuse an already imported foreign implementation."""
    path = PKG / (name + ".py")
    need(path.resolve(strict=True) == path)
    for part in (path, *path.parents):
        stamp = part.lstat()
        need(not stat.S_ISLNK(stamp.st_mode) and not getattr(stamp, "st_file_attributes", 0) & 0x400)
    stamp = path.lstat()
    need(stat.S_ISREG(stamp.st_mode) and stamp.st_nlink == 1 and 0 < stamp.st_size <= PLAN_CAP)
    with path.open("rb") as stream:
        raw = stream.read(PLAN_CAP + 1)
    need(hashlib.sha256(raw).hexdigest() == PINS[name])
    # Execute exact verified bytes; do not invoke importer or cached bytecode.
    import types
    module = types.ModuleType(name)
    module.__file__ = str(path)
    existing = sys.modules.get(name)
    need(existing is None)
    sys.modules[name] = module
    try:
        exec(compile(raw, str(path), "exec"), module.__dict__)
    except BaseException:
        del sys.modules[name]
        raise
    return module


def load_package():
    loaded = []
    try:
        for name in PINS:
            loaded.append(pinned(name))
    finally:
        for module in loaded:
            del sys.modules[module.__name__]
    return loaded


def validate_zip(raw, generated):
    need(len(generated) == 6 and raw.startswith(b"PK\x03\x04")
         and len(raw) >= 22 and raw[-22:-18] == b"PK\x05\x06" and raw[-2:] == b"\0\0")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        members = archive.infolist()
        need(not archive.comment and len(members) == len(generated)
             and {member.filename for member in members} == generated.keys()
             and min(member.header_offset for member in members) == 0)
        for member in members:
            mode = (member.external_attr >> 16) & 0xFFFF
            need(not member.is_dir() and not member.extra and not member.comment
                 and not (member.external_attr & 0x10)
                 and stat.S_IFMT(mode) in {0, stat.S_IFREG}
                 and member.flag_bits & ~0x800 == 0
                 and member.compress_type in {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}
                 and member.orig_filename == member.filename
                 and member.file_size == len(generated[member.filename]))
            with archive.open(member) as content:
                need(content.read(member.file_size + 1) == generated[member.filename])


def tree_commitment(tree, guard):
    return guard.digest(b"TLC-RESTORED-TREE-V1\0" + guard.canonical(sorted(tree.items())))


def first_update_storage(world, namespace, guard, pre):
    # Reject stale active storage or a leftover backup for this exact namespace.
    data = world / "data"
    if pre.checked(data, directory=True, missing=True) is None:
        need("data" not in guard.prior_names(world))
        return
    exact = []
    with os.scandir(world) as items:
        for i, entry in enumerate(items):
            need(i < 100000)
            if entry.name.casefold() == "data":
                exact.append(entry.name)
    need(exact == ["data"])
    filename = f"command_storage_{namespace}.dat".casefold()
    names = guard.prior_names(data)
    need(filename not in names and filename + "_old" not in names)


def close_copy(world, capsule_path, base_path, plan_path, zip_path, *, expected_base_sha256,
               expected_capsule_sha256, expected_plan_sha256, expected_payload_sha256,
               expected_base_pack_sha256):
    """Caller owns the whole stopped copy and pinned package; no game or activation."""
    _, _, _, pre, checker, gen = load_package()
    need(all(pre.sha(pin) for pin in (expected_base_sha256, expected_capsule_sha256,
             expected_plan_sha256, expected_payload_sha256, expected_base_pack_sha256)))
    # Refuse noncanonical scope rather than silently normalizing caller paths.
    world = Path(world)
    need(world.is_absolute() and world.resolve(strict=True) == world)
    pre.checked(world, directory=True)
    pre.absent(world / "session.lock")
    inputs = [Path(p) for p in (capsule_path, base_path, plan_path, zip_path)]
    need(all(p.is_absolute() and p.resolve(strict=True) == p for p in inputs))
    capsule_path, base_path, plan_path, zip_path = pre.external_inputs(world, *inputs)
    paths = (capsule_path, base_path, plan_path, zip_path)
    limits = (pre.META_MAX, pre.META_MAX, PLAN_CAP, ZIP_CAP)
    pins = (expected_capsule_sha256, expected_base_sha256, expected_plan_sha256, expected_payload_sha256)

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
    validate_zip(zip_bytes, generated)
    x, _, z = plan["anchor"]
    need((x // 16, z // 16) in pre.selection(capsule["selection"]))
    guard = checker.guard
    backup, restore = guard.support()
    target_dir = world / "datapacks"
    existing_directory = pre.checked(target_dir, directory=True, missing=True) is not None
    filename = plan["namespace"] + ".zip"
    target = target_dir / filename
    first_update_storage(world, plan["namespace"], guard, pre)
    if existing_directory:
        need(not guard.prior_names(target_dir))
    else:
        need("datapacks" not in guard.prior_names(world))
    initial = checker.inventory(world, backup, restore)
    need(tree_commitment(initial[0], guard) == base["world_tree_sha256"])
    need(checker.inventory(world, backup, restore) == initial)
    expected_rel = "datapacks/" + filename
    need((initial[0].get("datapacks") == ("directory",)) if existing_directory
         else "datapacks" not in initial[0])
    expected_tree = initial[0] | {
        "datapacks": ("directory",), expected_rel: ("file", len(zip_bytes), expected_payload_sha256),
    }
    preflight_args = dict(expected_capsule_sha256=expected_capsule_sha256,
                          expected_base_sha256=expected_base_sha256, expected_payload_sha256=expected_payload_sha256)

    descriptor, temp = tempfile.mkstemp(prefix=".tlc-candidate-", dir=world.parent)
    temp = Path(temp)
    mutated = False
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(zip_bytes)
            stream.flush()
            os.fsync(stream.fileno())
        need(pre.sealed_read(temp, ZIP_CAP, False)[1] == expected_payload_sha256)
        need(inputs_now() == stamps)
        check = pre.preflight(world, capsule_path, base_path, zip_path, **preflight_args)
        if not existing_directory:
            need("datapacks" not in guard.prior_names(world))
            target_dir.mkdir(mode=0o700)
            mutated = True
        pre.checked(target_dir, directory=True)
        need(not guard.prior_names(target_dir))
        first_update_storage(world, plan["namespace"], guard, pre)
        os.link(temp, target)  # No clobber and no fall back; cross-device links fail.
        mutated = True
        temp.unlink()
        first = checker.inventory(world, backup, restore)
        need(first[0] == expected_tree and all(first[1].get(path) == bits
             for path, bits in initial[1].items() if path not in {"", "datapacks"}))
        need(inputs_now() == stamps)
        pre.preflight(world, capsule_path, base_path, zip_path,
                      expected_preflight_sha256=check["bound_receipt_sha256"], **preflight_args)
        need(checker.inventory(world, backup, restore) == first)
        first_update_storage(world, plan["namespace"], guard, pre)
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
    return {"status": "candidate-added-unarmed", "files_added": 1, "directory_created": not existing_directory, "placement_authorized": False}
