"""QA-only oracle for fictional two-reading comparison. No player progression or world writes."""
from dataclasses import dataclass
import re
from collections.abc import Mapping

IDENT = re.compile(r"[a-z0-9][a-z0-9_-]{0,31}")
KNOWN = ("present", "absent")
VALUES = KNOWN + ("unknown",)


def need(ok):
    if not ok:
        raise ValueError("invalid comparison fixture")


def ident(value):
    return type(value) is str and IDENT.fullmatch(value) is not None


@dataclass(frozen=True)
class Reading:
    capture: str
    trial: str
    phase: int
    calibration: str
    calibrated: bool
    post: str
    sample: str
    control: str
    shared: bool

    def __post_init__(self):
        need(all(ident(x) for x in (self.capture, self.trial, self.calibration)))
        need(type(self.phase) is int and 0 <= self.phase < 2**63)
        need(type(self.calibrated) is bool and type(self.shared) is bool)
        need(self.post in ("a", "b") and self.sample in VALUES and self.control in VALUES)
        need(all(type(x) is str for x in (self.post, self.sample, self.control)))


@dataclass(frozen=True)
class Result:
    status: str
    compatible: tuple = ()


def checked_models(models):
    # A model is just a stated synthetic prediction for (post A, post B).
    # Contradictory predictions are allowed; multiple names may have the same pair.
    need(isinstance(models, Mapping) and 1 <= len(models) <= 16)
    result = {}
    for key, pair in models.items():
        need(ident(key) and type(pair) is tuple and len(pair) == 2
             and all(type(v) is str and v in KNOWN for v in pair))
        result[key] = pair
    return result


def compare(first, second, *, models):
    """Pure author/test comparison of voluntarily shared exact fixture readings.

    'compatible' means compatible with a stated signature, never uniquely true
    or a player-visible answer. The host, if one is later built, must establish
    independent captures/calibration and consent; this oracle is not authority.
    """
    models = checked_models(models)
    need(all(r is None or type(r) is Reading for r in (first, second)))
    # A withdrawal or missing card contributes nothing to the paired oracle.
    if any(r is None or not r.shared for r in (first, second)):
        return Result("insufficient")
    if first.capture == second.capture or first.post == second.post:
        return Result("non-independent")
    if (first.trial, first.phase) != (second.trial, second.phase):
        return Result("different-phase")
    if (first.calibration != second.calibration
            or not first.calibrated or not second.calibrated):
        return Result("uncalibrated")
    # Only independently witnessed presence qualifies the comparison.
    # An absent control is never read as evidence of a missing sample.
    if any(r.control != "present" or r.sample == "unknown" for r in (first, second)):
        return Result("unqualified")
    a, b = (first, second) if first.post == "a" else (second, first)
    matched = tuple(sorted(k for k, v in models.items() if v == (a.sample, b.sample)))
    if not matched:
        return Result("unexplained")
    if len(matched) > 1:
        return Result("multiple-compatible", matched)
    return Result("signature-compatible", matched)
