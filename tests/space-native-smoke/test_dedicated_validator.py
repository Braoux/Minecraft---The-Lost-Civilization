#!/usr/bin/env python3
"""Offline synthetic verdict tests only. Never invoke run.py's entry point."""
import contextlib
import hashlib
import importlib.util
import io
from pathlib import Path
import unittest
from unittest.mock import patch
from zipfile import ZipFile

PATH = Path(__file__).with_name("run.py")
PIN = "b2968bd20e078080e4db77feb301ae7bc74650a63132315affb92365244e2996"
assert hashlib.sha256(PATH.read_bytes()).hexdigest() == PIN, "runner pin changed; review fixture assumptions"
SPEC = importlib.util.spec_from_file_location("tlc264_offline_validator", PATH)
TARGET = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(TARGET)  # guarded __main__ not called

RESULT = "[Server thread/INFO] TLC_264 PASS started=1 mods=5 static_dimensions=3 loaded_dimensions=6 players=0"
POST = 'TLC_264_RAPIER_POSTCHECK_PASS'
HANDOFF = "TLC_264_WORLD_HANDOFF_PASS entries=10 bytes=1000 restricted_before=3"
GOOD = [*TARGET.JAIL_MARKS, *TARGET.PROOF_STEPS, RESULT, POST, HANDOFF]
DIMS = ("synthetic:a", "synthetic:b", "synthetic:c")


class DedicatedVerdictTest(unittest.TestCase):
    def invoke(self, lines, *, rc=0, abort=False, passed=False):
        output = io.StringIO()
        raw = ("\n".join(lines) + "\n").encode()
        with contextlib.redirect_stdout(output):
            if passed:
                TARGET.validate_dedicated(raw, rc, abort, DIMS)
            else:
                with self.assertRaises(RuntimeError):
                    TARGET.validate_dedicated(raw, rc, abort, DIMS)
        text = output.getvalue()
        self.assertNotIn("PRIVATE_SENTINEL", text)
        if not passed:
            self.assertNotIn("TLC_264 PASS started=1", text)
        return text

    def test_supervisor_requires_exact_namespace_pid_and_mounts(self):
        s = TARGET.NS
        self.assertEqual(s.count('test "$$" -eq 1'),2)
        self.assertIn('test "${d##*/}" = "$$"',s)
        self.assertNotIn('test "$" -eq 1',s)
        for marker in ('= "$native_id"', '= "$world_id"', 'rw nosuid nodev noexec'):
            self.assertIn(marker,s)

    def test_exact_good(self):
        self.assertIn("TLC_264 PASS started=1 mods=5", self.invoke(GOOD, passed=True))

    def test_missing_result(self):
        self.invoke([row for row in GOOD if row != RESULT])

    def test_nonzero_exit(self):
        self.assertIn("stop_or_exit", self.invoke(GOOD, rc=1))

    def test_timeout(self):
        self.assertIn("process_timeout", self.invoke(GOOD, abort=True))

    def test_duplicate_namespace_step(self):
        self.invoke([*GOOD, GOOD[0]])

    def test_unknown_jail_stage_not_echoed(self):
        self.invoke([*GOOD, "TLC_264_JAIL_STEP PRIVATE_SENTINEL"])

    def test_missing_jail_stage(self):
        self.invoke(GOOD[:3] + GOOD[4:])

    def test_refusal_with_pass(self):
        self.assertIn("proof_refused", self.invoke([*GOOD, "TLC_264 REFUSED"]))

    def test_loaded_dimensions_inadequate(self):
        self.invoke([row.replace("loaded_dimensions=6", "loaded_dimensions=2") if row==RESULT else row for row in GOOD])

    def test_static_dimension_count_mismatch(self):
        self.invoke([row.replace("static_dimensions=3", "static_dimensions=4") if row==RESULT else row for row in GOOD])

    def test_player_join_refused(self):
        self.invoke([*GOOD, "joined the game"])

    def test_result_before_dedicated_exec(self):
        self.invoke([RESULT, *[row for row in GOOD if row!=RESULT]])

    def test_elf_reason_allowlisted(self):
        line = "TLC_264_ELF_REFUSED target=LIBJAVA reason=DEP_MISSING"
        self.assertIn(line, self.invoke([*GOOD[:8], line]))

    def test_loader_error_only_category(self):
        self.assertIn("mod_loader", self.invoke([*GOOD[:-2], "ModLoadingException PRIVATE_SENTINEL"]))


    def test_missing_proof_milestone(self):
        rows = [x for x in GOOD if x != TARGET.PROOF_STEPS[1]]
        self.assertIn("proof_sequence", self.invoke(rows))

    def test_wrong_order_proof_milestone(self):
        rows = GOOD.copy()
        q = rows.index(TARGET.PROOF_STEPS[0])
        rows[q], rows[q+1] = rows[q+1], rows[q]
        self.assertIn("proof_sequence", self.invoke(rows))

    def test_scoped_report_filters_raw_error(self):
        out = self.invoke(GOOD[:-3]+["UnsatisfiedLinkError PRIVATE_SENTINEL"], rc=41)
        self.assertIn("jni",out)
        self.assertIn("exit=41",out)


    def test_postcheck_out_of_order(self):
        self.invoke([*GOOD[:-3], POST, RESULT, HANDOFF])

    def test_duplicate_postcheck(self):
        self.invoke([*GOOD, POST])

    def test_postcheck_refusal_even_after_pass(self):
        self.assertIn("rapier_postcheck",self.invoke([*GOOD, 'TLC_264_RAPIER_POSTCHECK_REFUSED']))

    def test_no_fml_game_directory(self):
        rows=[x for x in GOOD if x != TARGET.PROOF_STEPS[0]]
        self.assertIn("proof_sequence",self.invoke(rows))


    def test_rapier_wrong_nested_archive_hash_refused(self):
        blob=io.BytesIO()
        with ZipFile(blob,'w') as archive:
            archive.writestr(TARGET.RAPIER_JAR,b'wrong')
        with self.assertRaises(RuntimeError):
            TARGET.check_rapier_archive(blob.getvalue())

    def test_rapier_frame_wrong_hash_refused(self):
        inner=io.BytesIO()
        with ZipFile(inner,'w') as archive:
            archive.writestr(TARGET.RAPIER_FRAME,b'x'*9072872)
        nested=inner.getvalue()
        outer=io.BytesIO()
        with ZipFile(outer,'w') as archive:
            archive.writestr(TARGET.RAPIER_JAR,nested)
        with patch.object(TARGET,'RAPIER_JAR_SHA256',hashlib.sha256(nested).hexdigest()):
            with self.assertRaises(RuntimeError):
                TARGET.check_rapier_archive(outer.getvalue())


if __name__ == "__main__":
    unittest.main()
