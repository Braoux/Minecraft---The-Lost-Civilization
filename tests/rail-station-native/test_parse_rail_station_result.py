#!/usr/bin/env python3
"""Offline synthetic fixture tests for the pinned rail-station result parser.

No network, files created, server launch, or import of the native runner.
The exact run.py is hash-pinned; only its selected constant assignments and
validation expressions are compiled in memory from the Python AST.
"""
import ast
import hashlib
from pathlib import Path
import re
from types import SimpleNamespace
import unittest

PIN = "679c163fc6586efa371f28ecb9de6d7ee1afac08e2c51081bf7099ff22c2f116"
SOURCE = Path(__file__).with_name("run.py")

def assignment(node, target):
    return (isinstance(node, ast.Assign) and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id == target)

def load_validation():
    source = SOURCE.read_bytes()
    if hashlib.sha256(source).hexdigest() != PIN:
        raise RuntimeError("native parser source pin mismatch")
    tree = ast.parse(source, filename=str(SOURCE))
    constants = []
    for name in ("UID", "NUM", "MARKS"):
        found = [n for n in tree.body if assignment(n, name)]
        if len(found) != 1:
            raise RuntimeError("parser constant missing/ambiguous")
        constants += found
    run, = (n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "run")
    initial, = (n for n in run.body if assignment(n, "valid"))
    identity, = (n for n in run.body if isinstance(n, ast.If)
                and isinstance(n.test, ast.Name) and n.test.id == "valid")
    # Exact reviewed block has six AST assignments, including four statements
    # sharing a physical line. Refuse any structural drift.
    targets = ("groups", "identity", "signed", "end", "ticks", "valid")
    if len(identity.body) != len(targets) or identity.orelse or not all(
            assignment(n, target) for n, target in zip(identity.body, targets, strict=True)):
        raise RuntimeError("unexpected identity validation AST")
    env = {"re": re}
    exec(compile(ast.Module(body=constants,type_ignores=[]), str(SOURCE), "exec"), env)
    return env, compile(ast.Module(body=[initial, identity],type_ignores=[]), str(SOURCE), "exec")

ENV, CHECK = load_validation()
A = "11111111-2222-3333-4444-555555555555"
B = "66666666-7777-8888-9999-aaaaaaaaaaaa"
MARKS = [
    "TLC_RAILSTATION290_PREFLIGHT guards=525 halo=1914 entities=0 attempt=1",
    f"TLC_RAILSTATION290_INSTALL uuid={A} blocks=204 signs=3 halo=1914 outside=1",
    f"TLC_RAILSTATION290_IDLE uuid={A} samples=21 span_ticks=20 cart_tick_span=20 cart_post_span=20",
    "TLC_RAILSTATION290_STIMULUS lever=1 signal=0 rail=0 actor=0",
    f"TLC_RAILSTATION290_START_POWERED uuid={A} lever=1 signal=1 rail=1",
    f"TLC_RAILSTATION290_TRAVEL uuid={A} signed=19.00000 terminal_x=220.50000 midpoint=1 stable=21 span_ticks=20 cart_tick_span=20 cart_post_span=20 ticks=65",
    f"TLC_RAILSTATION290_FOREIGN_REFUSAL uuid={A} foreign={B} preserved=1",
    f"TLC_RAILSTATION290_RESET uuid={A} disarmed=1 admin_reposition=1",
    f"TLC_RAILSTATION290_PASS uuid={A} park_ticks=45 cart_tick_span=44 cart_post_span=44 same_uuid=1 outside=1 players=0 continuous_return=0",
]

def check(marks, logged=False):
    raw = b"TLC_RAILSTATION290_NAMESPACE_LOOPBACK_ONLY\n"
    if logged:
        raw += b"joined the game\n"
    env = dict(ENV, marks=marks, raw=raw, proc=SimpleNamespace(returncode=0), abort=False)
    exec(CHECK, env)
    return env["valid"]

class ResultParserTests(unittest.TestCase):
    def altered(self, i, old, new):
        marks = MARKS.copy()
        self.assertIn(old,marks[i])
        marks[i] = marks[i].replace(old,new)
        self.assertFalse(check(marks))

    def test_exact_positive(self): self.assertTrue(check(MARKS))
    def test_wrong_reset_uuid(self): self.altered(7,A,B)
    def test_same_foreign_uuid(self): self.altered(6,B,A)
    def test_false_signed_displacement(self): self.altered(5,"19.00000","18.00000")
    def test_outside_terminal(self): self.altered(5,"220.50000","228.50000")
    def test_insufficient_idle(self): self.altered(2,"samples=21","samples=20")
    def test_insufficient_idle_span(self): self.altered(2,"span_ticks=20","span_ticks=19")
    def test_insufficient_terminal(self): self.altered(5,"stable=21","stable=10")
    def test_insufficient_terminal_span(self): self.altered(5,"span_ticks=20","span_ticks=19")
    def test_insufficient_travel_ticks(self): self.altered(5,"ticks=65","ticks=20")
    def test_missing_marker(self): self.assertFalse(check(MARKS[:-1]))
    def test_player_login(self): self.assertFalse(check(MARKS,logged=True))
    def test_old_idle_marker(self): self.altered(2," cart_tick_span=20 cart_post_span=20","")
    def test_absent_post_span(self): self.altered(5," cart_post_span=20","")
    def test_wrong_actual_tick_span(self): self.altered(5,"cart_tick_span=20","cart_tick_span=19")
    def test_wrong_actual_post_span(self): self.altered(5,"cart_post_span=20","cart_post_span=19")
    def test_missing_park_post_span(self): self.altered(8," cart_post_span=44","")
    def test_duplicate_marker(self): self.assertFalse(check(MARKS[:6]+[MARKS[5]]+MARKS[6:]))

if __name__ == "__main__":
    unittest.main()
