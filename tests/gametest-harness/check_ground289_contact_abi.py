#!/usr/bin/env python3
"""Opt-in Ground289 contact probe exact pinned public classfile checks; no JVM class loading."""
from pathlib import Path
import sys
import check_ground289_abi as base

base.CHECKS.update({
    "dev.ryanhcode.offroad.content.components.TireLike": (
        r"public float radius\(\);",
        r"public float minimumFriction\(\);",
    ),
    "dev.ryanhcode.sable.companion.math.Pose3dc": (
        r"public default net\.minecraft\.world\.phys\.Vec3 transformPosition\(net\.minecraft\.world\.phys\.Vec3\);",
        r"public default net\.minecraft\.world\.phys\.Vec3 transformPositionInverse\(net\.minecraft\.world\.phys\.Vec3\);",
        r"public abstract org\.joml\.Vector3dc scale\(\);",
        r"public abstract org\.joml\.Quaterniondc orientation\(\);",
    ),
    "dev.ryanhcode.sable.physics.config.block_properties.PhysicsBlockPropertyHelper": (
        r"public static double getFriction\(net\.minecraft\.world\.level\.block\.state\.BlockState\);",
    ),
})
if __name__ == "__main__":
    try:
        base.need(len(sys.argv) == 3)
        base.main(Path(sys.argv[1]), Path(sys.argv[2]))
        print("TLC_GROUND289_CONTACT_ABI_OK")
    except Exception:
        print("TLC_GROUND289_CONTACT_ABI_REFUSED", file=sys.stderr)
        raise SystemExit(2)
