#!/usr/bin/env python3
"""Validate the public playable-lab catalogue. No game execution or claims."""
import json, re, sys
from pathlib import Path
from datetime import date

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "lab/playable/stations.json"
REPO = "https://github.com/Braoux/Minecraft---The-Lost-Civilization/"
ID = re.compile(r"[a-z][a-z0-9-]{0,47}")
PROFILES = {"laboratory", "experimental", "qualified"}
STATES = {"not-available", "experimental", "ready-for-test", "human-validated"}
LEVELS = {"documentary", "offline", "server-no-player", "human-laboratory"}
STATION_KEYS = {"id", "title", "category", "profile", "status", "blocked_by",
                "mechanic_evidence", "fixture", "release", "reset", "smoke", "station_human", "protocol"}
PREPARED = {"ready-for-test", "human-validated"}
REQUIRED_FAMILIES = {"ground", "rail", "naval", "underwater", "air", "space", "crew",
                     "engineering", "infrastructure", "narrative-system", "companions", "qa"}

class Invalid(ValueError): pass
def need(test, reason):
    if not test: raise Invalid(reason)
def string(x, limit=500):
    return type(x) is str and 0 < len(x) <= limit and x.strip() == x and not any(ord(c) < 32 for c in x)
def shape(x, keys):
    return type(x) is dict and set(x) == set(keys)
def slug(x):
    return string(x, 48) and bool(ID.fullmatch(x))
def path(x):
    return string(x, 250) and bool(re.fullmatch(r"[a-zA-Z0-9_.\-/]+", x)) and not x.startswith("/") and all(p not in ("", ".", "..") for p in x.split("/"))
def issue_link(x):
    return string(x, 250) and bool(re.fullmatch(re.escape(REPO) + r"(issues|pull)/[1-9][0-9]*|"+re.escape(REPO)+r"actions/runs/[1-9][0-9]*", x))
def sha256(x):
    return type(x) is str and bool(re.fullmatch(r"[a-f0-9]{64}", x))
def commit(x):
    return type(x) is str and bool(re.fullmatch(r"[a-f0-9]{40}", x))
def run_link(x):
    return type(x) is str and bool(re.fullmatch(re.escape(REPO)+r"actions/runs/[1-9][0-9]*",x))

def validate(c):
    need(shape(c, {"schema", "revision", "as_of", "scope", "profiles", "stations"}), "catalogue shape")
    need(type(c["schema"]) is int and c["schema"] == 1, "schema")
    need(type(c["revision"]) is str and bool(re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", c["revision"])), "revision")
    try:
        need(type(c["as_of"]) is str and date.fromisoformat(c["as_of"]).isoformat() == c["as_of"], "date")
    except (ValueError, TypeError): raise Invalid("date") from None
    need(c["scope"] == "laboratoire-public-synthetique", "scope")
    profiles = c["profiles"]
    need(type(profiles) is dict and 1 <= len(profiles) <= 16, "profiles")
    for k, p in profiles.items():
        need(slug(k) and shape(p, {"manifest", "minecraft", "neoforge", "status"}), "profile shape")
        need(p["status"] in PROFILES and (p["manifest"] is None or path(p["manifest"])), "profile status/manifest")
        need(string(p["minecraft"], 25) and string(p["neoforge"], 25), "profile versions")
        if p["status"] in {"laboratory", "qualified"}: need(path(p["manifest"]), "profile manifest required")
    st = c["stations"]
    need(type(st) is list and 1 <= len(st) <= 96, "stations")
    ids = set(); families = set()
    for s in st:
        need(shape(s, STATION_KEYS), "station shape")
        need(slug(s["id"]) and s["id"] not in ids, "station id/duplicate")
        ids.add(s["id"])
        need(string(s["title"], 120) and slug(s["category"]), "station title/category")
        families.add(s["category"])
        need(type(s["profile"]) is str and s["profile"] in profiles, "station profile")
        need(type(s["status"]) is str and s["status"] in STATES, "station state")
        blocked = s["blocked_by"]
        need(type(blocked) is list and len(blocked) <= 12 and all(type(i) is int and 0 < i < 10**7 for i in blocked) and len(set(blocked)) == len(blocked), "station blockers")
        evidence = s["mechanic_evidence"]
        need(type(evidence) is list and len(evidence) <= 12, "mechanic evidence")
        for e in evidence:
            need(shape(e, {"level","source","summary"}) and e["level"] in LEVELS and issue_link(e["source"]) and string(e["summary"]), "mechanic evidence entry")
        p = s["protocol"]
        need(shape(p, {"status","duration_minutes","steps","expected"}) and p["status"] in {"draft","approved"}, "protocol")
        need(type(p["duration_minutes"]) is int and 1 <= p["duration_minutes"] <= 60, "duration estimate")
        need(type(p["steps"]) is list and 3 <= len(p["steps"]) <= 8 and all(string(t,250) for t in p["steps"]) and string(p["expected"]), "protocol steps")
        if s["fixture"] is not None: need(shape(s["fixture"],{"path","sha256"}) and path(s["fixture"]["path"]) and sha256(s["fixture"]["sha256"]), "fixture pin")
        if s["release"] is not None:
            need(shape(s["release"],{"version","commit","artifact","sha256"}) and string(s["release"]["version"], 50) and commit(s["release"]["commit"]) and path(s["release"]["artifact"]) and sha256(s["release"]["sha256"]), "release")
        if s["reset"] is not None:
            need(shape(s["reset"],{"scope","action","evidence","station_id","profile","fixture_sha256","release_sha256"}) and s["reset"]["scope"]=="station-only" and string(s["reset"]["action"],250) and run_link(s["reset"]["evidence"]) and slug(s["reset"]["station_id"]) and slug(s["reset"]["profile"]) and sha256(s["reset"]["fixture_sha256"]) and sha256(s["reset"]["release_sha256"]), "reset")
        if s["smoke"] is not None:
            need(shape(s["smoke"],{"run","commit","result","checks","station_id","profile","fixture_path","fixture_sha256","release_path","release_sha256"}) and run_link(s["smoke"]["run"]) and commit(s["smoke"]["commit"]) and s["smoke"]["result"]=="success" and slug(s["smoke"]["station_id"]) and slug(s["smoke"]["profile"]) and path(s["smoke"]["fixture_path"]) and sha256(s["smoke"]["fixture_sha256"]) and path(s["smoke"]["release_path"]) and sha256(s["smoke"]["release_sha256"]), "smoke")
            checks=s["smoke"]["checks"]
            need(type(checks) is list and all(slug(k) for k in checks) and len(set(checks))==len(checks) and {"placement","interaction","reset","return"} <= set(checks), "smoke checks")
        if s["station_human"] is not None:
            need(shape(s["station_human"],{"source","result","version","players","commit","station_id","profile","fixture_sha256","release_sha256"}) and issue_link(s["station_human"]["source"]) and s["station_human"]["result"]=="pass" and string(s["station_human"]["version"],50) and type(s["station_human"]["players"]) is int and 1 <= s["station_human"]["players"] <= 4 and commit(s["station_human"]["commit"]) and slug(s["station_human"]["station_id"]) and slug(s["station_human"]["profile"]) and sha256(s["station_human"]["fixture_sha256"]) and sha256(s["station_human"]["release_sha256"]), "human evidence")
        if s["status"] in PREPARED:
            need(not blocked and all(s[k] is not None for k in ("fixture","release","reset","smoke")), "prepared requires release/fixture/reset/smoke and zero blockers")
            need(profiles[s["profile"]]["status"] in {"laboratory","qualified"} and p["status"]=="approved", "prepared requires qualified lab profile and approved protocol")
            need(s["smoke"]["commit"] == s["release"]["commit"] and s["reset"]["evidence"]==s["smoke"]["run"], "prepared exact revision and reset proof")
            for proof in (s["smoke"],s["reset"]):
                need(proof["station_id"]==s["id"] and proof["profile"]==s["profile"] and proof["fixture_sha256"]==s["fixture"]["sha256"] and proof["release_sha256"]==s["release"]["sha256"], "prepared station/profile/content proof")
            need(s["smoke"]["fixture_path"]==s["fixture"]["path"] and s["smoke"]["release_path"]==s["release"]["artifact"], "prepared exact paths")
        if s["status"] == "human-validated":
            need(s["station_human"] is not None and s["station_human"]["version"]==s["release"]["version"], "human exact release")
            h=s["station_human"]
            need(h["commit"]==s["release"]["commit"] and h["release_sha256"]==s["release"]["sha256"] and h["fixture_sha256"]==s["fixture"]["sha256"] and h["station_id"]==s["id"] and h["profile"]==s["profile"], "human exact station/profile/content")
            if s["category"]=="crew" or s["id"].endswith("-crew") or s["id"]=="space": need(s["station_human"]["players"]==4, "crew requires four")
        else: need(s["station_human"] is None, "human evidence only for human-validated")
    need(REQUIRED_FAMILIES <= families, "coverage families")
    return {state:sum(s["status"]==state for s in st) for state in sorted(STATES)}

def strict_load(p):
    def pairs(xs):
        result={}
        for k,v in xs:
            if k in result: raise Invalid("duplicate JSON key")
            result[k]=v
        return result
    raw=p.read_bytes()
    need(len(raw)<=512*1024,"catalogue bound")
    return json.loads(raw, object_pairs_hook=pairs)

if __name__=="__main__":
    try:
        if len(sys.argv)>2: raise Invalid("usage")
        print(json.dumps(validate(strict_load(Path(sys.argv[1]) if len(sys.argv)==2 else CATALOG)), sort_keys=True))
    except (Invalid, OSError, TypeError, KeyError, json.JSONDecodeError):
        print("catalogue refused", file=sys.stderr)
        raise SystemExit(2)
