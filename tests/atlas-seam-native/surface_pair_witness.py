"""Read-only visible-fluid witness for closed, bounded synthetic native seam worlds."""
import json
import sys
import zlib
from collections import Counter

import compare_native_seam as native

MAX_FULL=128
AIR={"minecraft:air","minecraft:cave_air","minecraft:void_air"}
# Explicitly conservative: unknown modded, transient, frozen or aquatic blocks
# do not become dry merely because no waterlogged field is serialized.
DRY={f"minecraft:{n}" for n in (
    "stone","dirt","coarse_dirt","grass_block","podzol","sand","red_sand",
    "gravel","clay","deepslate","andesite","diorite","granite","bedrock",
    "sandstone","red_sandstone","terracotta","mud","moss_block","snow_block",
    "short_grass","tall_grass","fern","large_fern","dead_bush","dandelion","poppy",
    "blue_orchid","allium","azure_bluet","oxeye_daisy","cornflower",
    "oak_log","birch_log","spruce_log","dark_oak_log","jungle_log","acacia_log",
    "oak_leaves","birch_leaves","spruce_leaves","dark_oak_leaves","jungle_leaves","acacia_leaves",
)}


def fluid_kind(state):
    if type(state) is not dict or type(state.get("Name")) is not str:return "unknown"
    name=state["Name"]
    attrs=state.get("Properties",{})
    if type(attrs) is not dict:return "unknown"
    logged=attrs.get("waterlogged")
    if name in AIR:return "air" if not attrs else "unknown"
    if logged is not None and logged not in ("true","false"):return "unknown"
    if name=="minecraft:water":return "water_block"
    if name.startswith("minecraft:") and logged=="true":return "waterlogged"
    return "dry" if name in DRY else "unknown"


def surface(chunk):
    sections=native.sections(chunk)
    result=[None]*256
    pending=set(range(256))
    for section_y in range(19,-5,-1):
        field=sections[section_y].get("block_states",native.AIR)
        blocks=native.unpack(field,4096,4)
        for ly in range(15,-1,-1):
            for i in tuple(pending):
                kind=fluid_kind(blocks[256*ly+i])
                if kind!="air":
                    result[i]=(16*section_y+ly,kind)
                    pending.remove(i)
            if not pending:return result
    for i in pending:result[i]=(None,"unknown")
    return result


def pair_kind(a,b):
    when=lambda k: "wet" if k in ("water_block","waterlogged") else k
    x,y=when(a[1]),when(b[1])
    if "unknown" in (x,y):return "unknown"
    return x if x==y else "mixed"


def summarize(tops,statuses=None):
    pair_counts=Counter(dict(dry=0,wet=0,mixed=0,unknown=0))
    kinds=Counter(dict(dry=0,water_block=0,waterlogged=0,unknown=0))
    for values in tops.values():kinds.update(k for _,k in values)
    deltas=[]
    adjacent=0
    for (x,z),left in sorted(tops.items()):
        for dx,dz in ((1,0),(0,1)):
            right=tops.get((x+dx,z+dz))
            if right is None:continue
            adjacent+=1
            for i in range(16):
                if dx:a,b=left[16*i+15],right[16*i]
                else:a,b=left[240+i],right[i]
                pair_counts[pair_kind(a,b)]+=1
                if a[0] is not None and b[0] is not None:deltas.append(abs(a[0]-b[0]))
    missing={"adjacent_non_full_records":0,"adjacent_absent_records":0}
    if statuses is not None:
        for x,z in tops:
            for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)):
                k=(x+dx,z+dz)
                if k not in tops:
                    missing["adjacent_non_full_records" if k in statuses else "adjacent_absent_records"]+=1
    return dict(full_chunks=len(tops),full_adjacent_chunk_pairs=adjacent,side_column_pairs=adjacent*16,
        incomplete_faces=missing,
        across_face_pair_kinds=dict(pair_counts),unique_full_surface_column_kinds=dict(kinds),
        rough_surface_delta=dict(pairs_with_top=len(deltas),max=max(deltas,default=None),
                                 total=sum(deltas),zero=sum(d==0 for d in deltas)),
        depth="not-measured",flow="not-measured",hydrology="not-validated",authority="none")


def main(argv):
    native.need(len(argv)==1)
    root=native.fixture(argv[0],"extend")
    before=native.tree(root); sha_before=native.sha_index(before)
    tops={}
    def collect(key,obj,status):
        if status=="full":
            native.need(len(tops)<MAX_FULL)
            tops[key]=surface(obj)
    statuses,_=native.chunks(root,native.loads,visit=collect)
    native.need(len(tops)==sum(v=="full" for v in statuses.values()) and bool(tops))
    result=summarize(tops,statuses)
    after=native.tree(root);sha_after=native.sha_index(after)
    native.need(before==after and sha_before==sha_after)
    result["source_tree_unchanged"]=True
    result["evidence_class"]="synthetic-closed-native-surface"
    print(json.dumps(result,sort_keys=True))
    return sha_before,sha_after


if __name__=="__main__":
    try:main(sys.argv[1:])
    except (OSError,ValueError,TypeError,KeyError,IndexError,AssertionError,RecursionError,zlib.error):
        raise SystemExit("Synthetic surface evidence refused")
