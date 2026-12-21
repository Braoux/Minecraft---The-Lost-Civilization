"""Inspect the pinned Core public ABI without loading any Minecraft class."""
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pack"))
from build import build
from verify_artifacts import download

# Match javap's public declarations, not private or decompiled implementation.
CHECKS = {
    "dev.ryanhcode.sable.api.sublevel.SubLevelContainer": (
        r"public static dev\.ryanhcode\.sable\.api\.sublevel\.ServerSubLevelContainer getContainer\(net\.minecraft\.server\.level\.ServerLevel\);",
        r"public java\.util\.BitSet getOccupancy\(\);",
    ),
    "dev.ryanhcode.sable.api.sublevel.ServerSubLevelContainer": (
        r"public java\.util\.List<dev\.ryanhcode\.sable\.sublevel\.ServerSubLevel> getAllSubLevels\(\);",
    ),
    "dev.ryanhcode.sable.api.SubLevelAssemblyHelper": (
        r"public static .*ServerSubLevel assembleBlocks\(net\.minecraft\.server\.level\.ServerLevel, net\.minecraft\.core\.BlockPos, java\.lang\.Iterable<.*BlockPos>, .*BoundingBox3ic\);",
    ),
    "dev.ryanhcode.sable.companion.math.BoundingBox3i": (
        r"public dev\.ryanhcode\.sable\.companion\.math\.BoundingBox3i\(int, int, int, int, int, int\);",
    ),
    "dev.ryanhcode.sable.sublevel.SubLevel": (
        r"public (?:final )?boolean isRemoved\(\);",
        r"public (?:final )?dev\.ryanhcode\.sable\.companion\.math\.Pose3d logicalPose\(\);", r"public .* getPlot\(\);",
        r"public .* getLevel\(\);", r"public java\.util\.UUID getUniqueId\(\);",
    ),
    "dev.ryanhcode.sable.companion.math.Pose3d": (r"public (?:final )?org\.joml\.Vector3d position\(\);",),
    "dev.ryanhcode.sable.sublevel.plot.LevelPlot": (r"public .* getCenterBlock\(\);",),
    "dev.simulated_team.simulated.content.blocks.portable_engine.PortableEngineBlockEntity": (
        r"public int getCurrentBurnTime\(\);", r"public float getGeneratedSpeed\(\);",
    ),
    "dev.ryanhcode.offroad.content.blocks.wheel_mount.WheelMountBlockEntity": (
        r"public net\.minecraft\.world\.item\.ItemStack getHeldItem\(\);",
        r"public .*SingleSlotContainer getInventory\(\);", r"public void onStackChanged\(\);",
    ),
    "dev.simulated_team.simulated.multiloader.inventory.SingleSlotContainer": (
        r"public .*ContainerSlot slot;",
    ),
    "dev.simulated_team.simulated.multiloader.inventory.ContainerSlot": (
        r"public void setStack\(net\.minecraft\.world\.item\.ItemStack\);",
    ),
    "dev.ryanhcode.offroad.index.OffroadDataComponents": (r"public .* TIRE;",),
    "com.simibubi.create.content.kinetics.base.KineticBlockEntity": (r"public float getSpeed\(\);",),
}
MAX_JAR = 80 * 1024 * 1024
MAX_JARS = 32


def collect(data, directory, staged, depth=0):
    if depth > 3 or len(staged) >= MAX_JARS or len(data) > MAX_JAR:
        raise ValueError("unexpected nested archive limits")
    path = directory / f"{len(staged):02d}.jar"
    path.write_bytes(data)
    staged.append(path)
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        manifest = "META-INF/jarjar/metadata.json"
        if manifest not in archive.namelist():
            return
        if archive.getinfo(manifest).file_size > 64 * 1024:
            raise ValueError("oversized nested manifest")
        for entry in json.loads(archive.read(manifest))["jars"]:
            name = entry["path"]
            if not re.fullmatch(r"META-INF/jarjar/[\w.+-]+\.jar", name, re.ASCII):
                raise ValueError(f"unapproved nested archive path {name}")
            if archive.getinfo(name).file_size > MAX_JAR:
                raise ValueError("oversized nested archive")
            collect(archive.read(name), directory, staged, depth + 1)


def main():
    lock = json.loads((ROOT / "pack/core.index.json").read_text(encoding="utf-8"))
    build(lock, "core")
    failures = []
    with tempfile.TemporaryDirectory(prefix="tlc-assembled-abi-") as work:
        staged = []
        for entry in lock["files"]:
            url, = entry["downloads"]
            size = entry["fileSize"]
            data = download(url, size)
            if len(data) != size or any(
                hashlib.new(algo, data).hexdigest() != entry["hashes"][algo] for algo in ("sha1", "sha512")
            ):
                raise ValueError(f"locked artifact differs: {entry['path']}")
            collect(data, Path(work), staged)
        for classname, patterns in CHECKS.items():
            member = classname.replace(".", "/") + ".class"
            count = 0
            for artifact in staged:
                with zipfile.ZipFile(artifact) as archive:
                    count += archive.namelist().count(member)
            if count != 1:
                failures.append(f"{classname}: expected unique class, found {count}")
                continue
            result = subprocess.run(
                ["javap", "-public", "-classpath", os.pathsep.join(map(str, staged)), classname],
                check=True, capture_output=True, text=True, timeout=20,
            ).stdout
            for pattern in patterns:
                matches = [line.strip() for line in result.splitlines() if re.fullmatch(pattern, line.strip())]
                if len(matches) != 1:
                    failures.append(f"{classname}: public declaration did not match exactly once {pattern}: {matches!r}")
                    if "logicalPose" in pattern or "position" in pattern:
                        print(result, file=sys.stderr)
                else:
                    print(f"{classname}: {matches[0]}")
    if failures:
        for failure in failures:
            print(failure, file=sys.stderr)
        return 1
    print("Pinned Core public ABI only; no class loading, tire staged, or GameTest.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
