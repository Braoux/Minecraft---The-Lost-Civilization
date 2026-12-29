"""Static source selection witness only: never invokes Gradle or Minecraft."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "fr/tlc/expedition/core"
NAMES = (
    "CampPreparationGuide",
    "ExpeditionGuideLifecycle",
    "ExpeditionGuideOwner",
    "ExpeditionSafetyGuide",
    "HeldMapComparisonGuide",
    "SignedCampGuide",
)
GUIDES = [f"src/minecraft/java/{PACKAGE}/{name}.java" for name in NAMES]


def inventory(name):
    lines = (ROOT / name).read_text(encoding="utf-8").splitlines()
    if not lines or lines != sorted(set(lines)):
        raise ValueError("unsorted or duplicate inventory")
    for line in lines:
        if not re.fullmatch(r"src/(main|minecraft|notebook)/java/fr/tlc/expedition/core/[A-Za-z][A-Za-z0-9]*\.java", line):
            raise ValueError("invalid inventory path")
        p = ROOT / line
        if not p.is_file() or p.is_symlink() or p.resolve() != ROOT / line:
            raise ValueError("missing or alias inventory path")
    if len({Path(p).name for p in lines}) != len(lines):
        raise ValueError("duplicate class stem")
    return lines


class InactiveGuidesSelection(unittest.TestCase):
    def setUp(self):
        self.core = inventory("inactive-sources.txt")
        self.notebook = inventory("inactive-notebook-sources.txt")
        self.guides = inventory("inactive-guides-sources.txt")
        self.gradle = (ROOT / "build.gradle").read_text(encoding="utf-8")

    def test_six_exact_native_sources(self):
        self.assertEqual(self.guides, GUIDES)
        for name, path in zip(NAMES, self.guides):
            source = (ROOT / path).read_text(encoding="utf-8")
            self.assertRegex(source, r"(?m)^package fr\.tlc\.expedition\.core;")
            self.assertRegex(source, rf"(?m)^public final class {name}\b")

    def test_alternative_overlap_not_union(self):
        self.assertTrue(set(self.guides) < set(self.core))
        core_names = {Path(p).name for p in self.core}
        guide_names = {Path(p).name for p in self.guides}
        notebook_names = {Path(p).name for p in self.notebook}
        self.assertEqual(core_names & guide_names, guide_names)
        self.assertFalse(guide_names & notebook_names)
        self.assertFalse(core_names & notebook_names)

    def test_explicit_project_imports_and_owner_edges(self):
        # A narrow textual check, not a proof of Java dependency closure.
        for path in self.guides:
            text = (ROOT / path).read_text(encoding="utf-8")
            imports = re.findall(r"(?m)^import (?:static )?fr\.tlc\.expedition\.core\.([A-Za-z][A-Za-z0-9]*)[.;]", text)
            self.assertLessEqual(set(imports), set(NAMES))
        lifecycle = (ROOT / GUIDES[1]).read_text(encoding="utf-8")
        owner = (ROOT / GUIDES[2]).read_text(encoding="utf-8")
        camp = (ROOT / GUIDES[5]).read_text(encoding="utf-8")
        self.assertIn("ExpeditionGuideOwner.installSelected(", lifecycle)
        for name in ("ExpeditionSafetyGuide", "HeldMapComparisonGuide", "SignedCampGuide"):
            self.assertIn(f"new {name}(", owner)
        self.assertIn("CampPreparationGuide.readOwn(", camp)

    def test_build_declares_independent_exact_guides_roster(self):
        # Textual descriptor check only; actual Gradle selection is unqualified.
        match = re.search(r"def reviewedGuidePaths = \[\n(.*?)\n    \]", self.gradle, re.S)
        self.assertIsNotNone(match)
        self.assertEqual(re.findall(r"'([^']+)'", match.group(1)), GUIDES)
        for text in (
            "getOrElse('core')",
            "sourceGroup in ['core', 'notebook', 'guides']",
            "guidesGroup ? 'inactive-guides-sources.txt'",
            "guidesGroup ? 'tlc-expedition-guides-inactive'",
            "guidesGroup ? 'inactive-personal-guides-library-not-a-mod'",
            "dir('build-guides-inactive')",
            "guidesGroup ? ['src/minecraft/java']",
            "options.sourcepath = files()",
            "options.compilerArgs.add('-implicit:none')",
            "tasks.register('verifyInactiveArchive')",
        ):
            self.assertIn(text, self.gradle)
        self.assertIn("/build-guides-inactive/", (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines())

if __name__ == "__main__":
    unittest.main()
