"""Private author-side comparison of two independently authorized alternatives.

No game/world I/O, no ledger creation, no selection or construction authority.
Compare only within the SAME observed cells and SAME planned footprint/guards.
"""
import hashlib
import importlib.util
from pathlib import Path

BRIEF_SHA256 = "b16d99ba16bc44efa734fe6543ac63ca706d17517fd00bc5aab4a52befda11f1"


def need(ok):
    if not ok:
        raise ValueError("work comparison unavailable")


def _brief():
    path = Path(__file__).resolve().with_name("atlas-construction-brief.py")
    need(path.is_file() and path.resolve() == path)
    raw = path.read_bytes()
    need(hashlib.sha256(raw).hexdigest() == BRIEF_SHA256)
    spec = importlib.util.spec_from_file_location("tlc_pinned_work_brief", path)
    need(spec is not None and spec.loader is not None)
    module = importlib.util.module_from_spec(spec)
    exec(compile(raw, str(path), "exec"), module.__dict__)
    return module


def prepare(current, request_a, submitted_a, request_b, submitted_b, *,
            expected_digest_a, expected_bill_a, expected_digest_b, expected_bill_b):
    """Both requests and both ledger witnesses MUST be independently trusted.

    An exact common observed source and the same affected cells are required.
    Different geographic options are intentionally unsupported. Host still must
    verify that the two designs serve the same purpose and both are disclosed.
    """
    need(expected_digest_a != expected_digest_b)
    brief = _brief()
    a = brief.prepare(current, request_a, submitted_a,
                      expected_plan_digest=expected_digest_a, expected_bill=expected_bill_a)
    b = brief.prepare(current, request_b, submitted_b,
                      expected_plan_digest=expected_digest_b, expected_bill=expected_bill_b)
    need(all(submitted_a[k] == submitted_b[k] for k in ("worldPin", "dimension", "source")))
    # Same footprint and exact supporting/clearance/protected set. Compare
    # actual observation, not the declared before states of the alternatives.
    need(sorted(tuple(r["at"]) for r in request_a["edits"])
         == sorted(tuple(r["at"]) for r in request_b["edits"]))
    for field in ("foundations", "clearance", "protected"):
        def rows(request):
            return sorted(request[field], key=lambda r: tuple(r["at"]))
        need(rows(request_a) == rows(request_b))
    # No coordinate, source pin, raw state or candidate name in returned object.
    return {"schema": "tlc-work-alternatives-v1", "first": a, "second": b}
