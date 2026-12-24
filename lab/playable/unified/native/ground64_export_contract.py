"""Schema5: independently captured 64 RPM common lab, never schema4 authority.
Provisional restrictive expected inventory (historical shape only); the actual
same-run seed, cold and third-cold must match before any export.
"""
import re
SCHEMA=5
FIXTURE='joint_habitable_train_ground64_v1'
CHUNKS=210
LANDINGS=27
SABLE_OVERLAP=3
FOREIGN_OVERLAP=3
GROUND_VARIANT='64rpm'
GROUND_PLAN_SHA256='8145a46416e81d293873122e53d8f2baf439619e35a76ecc57bd78bf0f5e9059'
SEED_MASKS={'hold':0xff3f3ff,'slot':0x010a000,'region_dir':0x010a000,'slot_dir':0}
COLD_MASKS=dict(SEED_MASKS)
SEED_FILES=161
COLD_FILES=182
SEED_DIRS=60
COLD_DIRS=60
KEYS={'ground_variant','ground_plan_sha256','seed_inventory','cold_inventory','third_cold_inventory','cold_markers_sha256','third_cold_markers_sha256'}
def expected(cold=False):
    return (COLD_FILES,COLD_DIRS,dict(COLD_MASKS)) if cold else (SEED_FILES,SEED_DIRS,dict(SEED_MASKS))
def inventory_fields(inv):
    return {'files':inv[0],'directories':inv[1],'masks':dict(inv[2])}
def fields(commit,run,seed,cold,third,cold_sha,third_sha):
    if (type(commit) is not str or re.fullmatch(r'[a-f0-9]{40}',commit) is None or
        type(run) is not str or re.fullmatch(r'[1-9][0-9]{0,13}',run) is None or
        seed!=expected() or cold!=expected(True) or third!=expected(True) or
        type(cold_sha) is not str or re.fullmatch(r'[a-f0-9]{64}',cold_sha) is None or cold_sha!=third_sha):
        raise ValueError('ground64_inventory_hold')
    return {'fixture':FIXTURE,'chunks':CHUNKS,'landing_points':LANDINGS,
       'sable_overlap':SABLE_OVERLAP,'foreign_overlap':FOREIGN_OVERLAP,
       'inventory_run':run,'inventory_source':commit,
       'ground_variant':GROUND_VARIANT,'ground_plan_sha256':GROUND_PLAN_SHA256,
       'seed_inventory':inventory_fields(seed),'cold_inventory':inventory_fields(cold),
       'third_cold_inventory':inventory_fields(third),'cold_markers_sha256':cold_sha,
       'third_cold_markers_sha256':third_sha}
def valid(p):
    try:
        # Exact JSON types: bool is not int, disallow equal-but-wrong numeric values.
        want=fields(p['source_commit'],p['source_run'],expected(),expected(True),expected(True),p['cold_markers_sha256'],p['third_cold_markers_sha256'])
        return all(type(p.get(k)) is type(v) and p[k]==v for k,v in want.items()) and all(
            type(p[k]['files']) is int and type(p[k]['directories']) is int and
            type(p[k]['masks']) is dict and all(type(v) is int for v in p[k]['masks'].values())
            for k in ('seed_inventory','cold_inventory','third_cold_inventory'))
    except (ValueError,TypeError,KeyError):return False
