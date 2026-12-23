#!/usr/bin/env python3
"""Offline station blueprint tests; never builds a world."""
import hashlib
from pathlib import Path
from air407_station import plan,HULL_SHA
raw=(Path(__file__).resolve().parents[2]/"lab/playable/candidates/air407/air407-fixture.json").read_bytes()
assert hashlib.sha256(raw).hexdigest()==HULL_SHA
p=plan(raw)
assert len(p["static"])==1378 and len(p["source_body"])==44 and len(p["signs"])==4
assert p["spawn"]==[0,-59,-23] and p["bounds"]["x"]==[-14,15]
for b in (raw+b" ",b"{}"):
 try:plan(b)
 except ValueError:pass
 else:raise AssertionError("altered fixture accepted")
print("Air407 player-station source geometry and negative pin checks PASS; no game.")
