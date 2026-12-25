"""Private author preparation of a bounded relative placement-guard plan.

No site selection, world/registry read, placement, air write, authorization,
qualification or backup/restore. Only a pinned authored source and an
explicitly chosen local route. Never publishes generated geometry.
"""
import argparse
import base64
import binascii
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
import types

PREVIEW_VALIDATOR = "preview-author-structure.py"
PREVIEW_SHA256 = "26d2dee57df39db6e7d6698cd72241c64f376866e132f0e69e60d6f4277bedf9"
HEX = re.compile(r"[0-9a-f]{64}")
MAX_INPUT = 512 * 1024
MAX_OUTPUT = 2 * 1024 * 1024
MAX_VALIDATOR = 128 * 1024
MAX_COLUMNS = 1024
MAX_PATHS = 8
MAX_POINTS = 256
MARGIN = 8


def require(ok):
    if not ok:
        raise ValueError("relative guard refused")


def pairs(items):
    result = {}
    for key, value in items:
        require(key not in result)
        result[key] = value
    return result


def exact_pin(raw, pin):
    require(type(pin) is str and HEX.fullmatch(pin) is not None
            and hmac.compare_digest(hashlib.sha256(raw).hexdigest(), pin))


def load_exact_validator():
    # Fixed trusted sibling bytes at an independent known hash. The helper
    # itself pins the historical compiler, and reuses only schema validators.
    # No raw user JSON is executed, no preview/compile_pack/main invoked.
    path = Path(__file__).absolute().with_name(PREVIEW_VALIDATOR)
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and 0 < before.st_size <= MAX_VALIDATOR)
    flags = os.O_RDONLY | getattr(os,"O_NOFOLLOW",0) | getattr(os,"O_NONBLOCK",0)
    fd = os.open(path,flags)
    with os.fdopen(fd,"rb") as stream:
        opened = os.fstat(stream.fileno())
        require(stat.S_ISREG(opened.st_mode) and os.path.samestat(before,opened))
        data = stream.read(MAX_VALIDATOR+1)
        require(len(data)==before.st_size<=MAX_VALIDATOR and os.path.samestat(opened,os.fstat(stream.fileno())))
    exact_pin(data,PREVIEW_SHA256)
    module=types.ModuleType("_tlc_pinned_author_preview_validator")
    module.__file__=str(path)
    exec(compile(data, PREVIEW_VALIDATOR, "exec"), module.__dict__)
    return module


def load_envelope(raw, outer_pin, validator):
    require(0 < len(raw) <= MAX_INPUT)
    exact_pin(raw,outer_pin)
    envelope=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=pairs,
                        parse_constant=lambda _: require(False))
    require(type(envelope) is dict and set(envelope)=={
        "schema","structure_b64","structure_sha256","asset","extra_clearance","paths"})
    require(type(envelope["schema"]) is int and envelope["schema"]==1)
    encoded=envelope["structure_b64"]
    require(type(encoded) is str and 0<len(encoded)<=4*((256*1024+2)//3))
    source=base64.b64decode(encoded,validate=True)
    require(base64.b64encode(source).decode("ascii")==encoded)
    exact_pin(source,envelope["structure_sha256"])
    schema=validator.pinned_validators()
    assets=validator.load_source(source,envelope["structure_sha256"],schema)
    ordinal=envelope["asset"]
    require(type(ordinal) is int and 1<=ordinal<=len(assets))
    size,cells=assets[ordinal-1]
    return envelope,size,cells


def column(value,size):
    require(type(value) is list and len(value)==2 and all(type(n) is int for n in value))
    x,z=value
    require(-MARGIN<=x<size[0]+MARGIN and -MARGIN<=z<size[2]+MARGIN)
    return x,z


def specified_routes(envelope,size):
    extras=envelope["extra_clearance"]
    require(type(extras) is list and len(extras)<=MAX_COLUMNS)
    extra_points=tuple(column(x,size) for x in extras)
    require(len(set(extra_points))==len(extra_points))
    corridors=set(extra_points)
    routes=envelope["paths"]
    require(type(routes) is list and 1<=len(routes)<=MAX_PATHS)
    declared=[]
    seen_equiv=set()
    total=0
    for route in routes:
        require(type(route) is list and 2<=len(route)<=MAX_POINTS-total)
        points=tuple(column(p,size) for p in route)
        require(len(set(points))==len(points))
        require(all(abs(a[0]-b[0])+abs(a[1]-b[1])==1
                    for a,b in zip(points,points[1:])))
        key=min(points,points[::-1])
        require(key not in seen_equiv)
        seen_equiv.add(key)
        total+=len(points)
        corridors.update(points)
        require(len(corridors)<=MAX_COLUMNS)
        declared.append(points)
    return corridors,declared


def derive(envelope,size,cells,outer_pin):
    """Conservative flat-ground V1, not a simulator or support theorem.

    Every occupied column must start at y=0 and each higher occupied cell
    have a lower occupied neighbour. Unsupported intentional overhangs and
    multi-level access need another explicit author design; no exception.
    Actual material stability/support must still be inspected by the owner.
    """
    occupied={pos:state for pos,state in cells}
    require(len(occupied)==len(cells)>0)
    foundations={(x,-1,z) for (x,y,z) in occupied if y==0}
    require(foundations)
    for x,y,z in occupied:
        if y>0:
            require((x,y-1,z) in occupied)
    cols,routes=specified_routes(envelope,size)
    # An explicit planned flat corridor expects three local clearance cells,
    # never air writes. Floor predicates at y=-1 are also only reads.
    clear={(x,y,z) for x,z in cols for y in range(3)}
    walk_support={(x,-1,z) for x,z in cols}
    sets=(set(occupied),foundations,clear,walk_support)
    require(all(not a.intersection(b) for i,a in enumerate(sets) for b in sets[i+1:]))
    writes=[]
    for pos,(name,props) in sorted(occupied.items()):
        writes.append({"pos":list(pos),"state":{"name":name,"properties":dict(props)},
                       "require":"external_empty_authorized_and_verified_before_any_future_write"})
    def guard(items,predicate):
        return [{"pos":list(p),"require":predicate,"write":False} for p in sorted(items)]
    return {
        "schema":1,
        "kind":"private_relative_author_guard_candidate_not_placement",
        "source_sha256":envelope["structure_sha256"],
        "author_envelope_sha256":outer_pin,
        "asset_ordinal":envelope["asset"],
        "relative_only":True,
        "orientation":"identity_only",
        "size_relative":list(size),
        "writes_proposed_not_executed":writes,
        "foundation_read_guards":guard(foundations,"external_actual_material_support_and_permissions"),
        "clearance_read_guards":guard(clear,"external_actual_empty_clearance_and_permissions"),
        "circulation_support_read_guards":guard(walk_support,"external_actual_walkable_support_safe_and_authorized"),
        "paths_planned_not_observed":[
            {"out":[[x,0,z] for x,z in p],"return":[[x,0,z] for x,z in p[::-1]]}
            for p in routes
        ],
        "policy":{
            "unknown_or_conflict":"refuse_no_placement",
            "air_writes":False,"terrain_change":False,"overwrite":False,
            "automatic_dispatch":False,"progression_credit":False,
            "qualification":False,"installation":False,
            "external_prerequisites":[
                "explicit_editorial_selection_and_context",
                "actual_owner_rights_and_exact_site",
                "actual_registry_block_states_and_item_semantics",
                "actual_world_lineage_and_current_revision",
                "separate_verified_closed_backup_copy_and_restore",
                "actual_loaded_footprint_and_all_guards",
                "actual_support_collision_entities_protection_and_hazard",
                "actual_approach_safe_return_and_optional_replay",
                "independent_review_before_any_future_authorized_mutation"
            ]
        }
    }


class QuietParser(argparse.ArgumentParser):
    def error(self,_message):
        raise ValueError("relative guard refused")


def main():
    parser=QuietParser(description=__doc__)
    parser.add_argument("--envelope-sha256",required=True)
    args=parser.parse_args()
    require(os.name=="posix")
    validator=load_exact_validator()
    raw=sys.stdin.buffer.read(MAX_INPUT+1)
    envelope,size,cells=load_envelope(raw,args.envelope_sha256,validator)
    plan=derive(envelope,size,cells,args.envelope_sha256)
    output=(json.dumps(plan,sort_keys=True,ensure_ascii=True,separators=(",",":"))+"\n").encode("ascii")
    require(0<len(output)<=MAX_OUTPUT)
    directory=Path(tempfile.mkdtemp(prefix="tlc-author-relative-guards-",dir="/tmp")).absolute()
    require(directory.parent==Path("/tmp") and directory.resolve(strict=True)==directory)
    before=directory.lstat()
    require(stat.S_ISDIR(before.st_mode) and before.st_uid==os.getuid()
            and stat.S_IMODE(before.st_mode)==0o700)
    path=directory/"relative-guards.json"
    fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|getattr(os,"O_NOFOLLOW",0),0o600)
    with os.fdopen(fd,"wb") as stream:
        st=os.fstat(stream.fileno())
        require(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_uid==os.getuid()
                and stat.S_IMODE(st.st_mode)==0o600 and os.path.samestat(st,path.lstat())
                and os.path.samestat(before,directory.lstat()))
        stream.write(output);stream.flush();os.fsync(stream.fileno())
        require(os.path.samestat(st,path.lstat()) and os.path.samestat(before,directory.lstat()))
    # Private author receipt only. Never print relative geometry or names.
    print(f"TLC_AUTHOR_RELATIVE_GUARDS_CREATED writes={len(cells)} foundation={len(plan['foundation_read_guards'])} clearance={len(plan['clearance_read_guards'])} circulation={len(plan['circulation_support_read_guards'])} paths={len(plan['paths_planned_not_observed'])} installed=0 stage={directory.name}")


if __name__=="__main__":
    try:
        main()
    except (ValueError,TypeError,UnicodeError,OSError,RecursionError,OverflowError,binascii.Error):
        print("TLC_AUTHOR_RELATIVE_GUARDS_REFUSED",file=sys.stderr)
        raise SystemExit(2)
