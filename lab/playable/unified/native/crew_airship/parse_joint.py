"""Fail closed on missing, reordered, duplicate or unrecognized native markers."""
import re
MAX_LOG=8<<20
PREFIX=b'TLC_UNIFIED_CORE_'
TRAVEL=r'TLC_UNIFIED_CORE_RAIL_TRAVEL signed=(-?\d+\.\d{5}) stable=21 create_active=1'
PARK_WITNESS=r'TLC_UNIFIED_CORE_RAIL_PARK_WITNESS samples=45 gaps=0'
CREW_PHASE=r'TLC_UNIFIED_CORE_CREW_AIRSHIP_PHASE prior_ticks=([0-9]{1,3}) build_ticks=199 park_ticks=45'
MARKS={
 'seed':[
 'TLC_UNIFIED_CORE_SCOPE mode=seed chunks=216 players=0',
 'TLC_UNIFIED_CORE_ENTITY_CHUNKS_READY chunks=216 samples=3',
 'TLC_UNIFIED_CORE_INSTALLED hub_pads=19 rail_blocks=204 stations=2 routes=0',
 'TLC_UNIFIED_CORE_STOCK_INSTALLED air=2 rocket=1 fuel_coal=64 fuel_rocket_mb=3000',
 'TLC_UNIFIED_CORE_ANCILLARY_INSTALLED camp_blocks=307 containers=4 animals=2 discovery_blocks=8 spawn_preserved=1',
 'TLC_UNIFIED_CORE_TRAIN_TRACK track=384 stations_expected=2',
 'TLC_UNIFIED_CORE_CREATE_ACTIVE rail_parked=1 samples=21',
 'TLC_UNIFIED_CORE_CREATE_STOP rail_preserved=1',
 'TLC_UNIFIED_CORE_CREATE_RESUME rail_preserved=1',
 'TLC_UNIFIED_CORE_CREATE_RESET rail_preserved=1 hub_preserved=1',
 TRAVEL,
 'TLC_UNIFIED_CORE_RAIL_RESET same_uuid=1 foreign_refusal=1 create_preserved=1 hub_preserved=1',
 CREW_PHASE,
 'TLC_UNIFIED_CORE_CREW_AIRSHIP_SEED same_body=1 bodies=4 hull=698 quay=11 settings=1 players=0',
 PARK_WITNESS,
 'TLC_UNIFIED_CORE_STOCK_SEED_VALIDATED same_uuids=3 fuel_preserved=1 stock_tick_progress=3',
 'TLC_UNIFIED_CORE_ANCILLARY_SEED_VALIDATED same_animals=2 stock_preserved=1 discovery_preserved=1 animal_tick_progress=2',
 'TLC_UNIFIED_CORE_TRAIN_SEED_VALIDATED same_train=1 parked=1 track=384 carriage_blocks=204 seats=4 controls=2 conductors=2 schedule_item=1 idle_samples=21',
 'TLC_UNIFIED_CORE_CREW_SEED_VALIDATED distinct_graphs=2 parked=1 track=128 carriage_blocks=25 seats=4 controls=2 stations=3 mounted_barrels=2 idle_samples=21 stock_preserved=1',
 'TLC_UNIFIED_CORE_GROUND_SEED_VALIDATED same_body=1 slots=4 blocks=53 coal=8 brakes=4',
 'TLC_UNIFIED_CORE_NAVAL_SEED_VALIDATED distinct_bodies=4 hull=58 seats=3 coal=8 disabled=1 idle_samples=20',
 'TLC_UNIFIED_CORE_SUB415_SEED_VALIDATED distinct_bodies=4 cells=203 dry_hull=199 static=4117 signs=4 corners=1624 water=17383 wet_ladders=32 samples=21 motors=4 downstream_zero=1 players=0 dive=0',
 'TLC_UNIFIED_CORE_TRANSIT_GEOMETRY safe_points=7 floor_refusal=1 obstruction_refusal=1 foreign_aabb_refusal=1 oversize_refusal=1 return_when_disabled=1 players=0',
 'TLC_UNIFIED_CORE_HABITABLE_TRANSIT mode=seed safe_points=29 sable_overlap=4 foreign_overlap=3 players=0 routes=0',
 'TLC_UNIFIED_CORE_SEED_PASS same_uuid=1 create_active=1 hub_pads=19 stock_fixtures=12 players=0 routes=0'],
 'cold':[
 'TLC_UNIFIED_CORE_SCOPE mode=cold chunks=216 players=0',
 'TLC_UNIFIED_CORE_ENTITY_CHUNKS_READY chunks=216 samples=3',
 'TLC_UNIFIED_CORE_STOCK_COLD_FIRST same_uuids=3 fuel_preserved=1',
 'TLC_UNIFIED_CORE_ANCILLARY_COLD_FIRST same_animals=2 stock_preserved=1 discovery_preserved=1',
 'TLC_UNIFIED_CORE_TRAIN_COLD_FIRST same_train=1 parked=1',
 'TLC_UNIFIED_CORE_CREW_COLD_FIRST distinct_trains=2 same_train=1 stock_preserved=1',
 'TLC_UNIFIED_CORE_GROUND_COLD_FIRST same_body=1 slots=4 blocks=53 coal=8 brakes=4',
 'TLC_UNIFIED_CORE_NAVAL_COLD_FIRST distinct_bodies=4 hull=58 seats=3 coal=8 disabled=1',
 'TLC_UNIFIED_CORE_COLD_FIRST same_uuid=1 create_active=1',
 'TLC_UNIFIED_CORE_STOCK_COLD_SECOND same_uuids=3 fuel_preserved=1 stock_tick_progress=3',
 'TLC_UNIFIED_CORE_ANCILLARY_COLD_SECOND same_animals=2 stock_preserved=1 discovery_preserved=1 animal_tick_progress=2',
 'TLC_UNIFIED_CORE_TRAIN_COLD_SECOND same_train=1 parked=1 track=384 carriage_blocks=204 seats=4 controls=2 conductors=2 schedule_item=1',
 'TLC_UNIFIED_CORE_CREW_COLD_SECOND distinct_graphs=2 same_train=1 parked=1 track=128 carriage_blocks=25 seats=4 controls=2 stations=3 mounted_barrels=2',
 'TLC_UNIFIED_CORE_GROUND_COLD_SECOND same_body=1 slots=4 blocks=53 coal=8 brakes=4',
 'TLC_UNIFIED_CORE_NAVAL_COLD_SECOND distinct_bodies=4 hull=58 seats=3 coal=8 disabled=1',
 'TLC_UNIFIED_CORE_CREW_AIRSHIP_COLD same_body=1 bodies=4 hull=698 quay=11 settings=1 players=0',
 'TLC_UNIFIED_CORE_SUB415_COLD_VALIDATED distinct_bodies=4 same_uuid=1 cells=203 corners=1624 water=17383 samples=21 motors=4 downstream_zero=1 players=0 dive=0',
 'TLC_UNIFIED_CORE_TRANSIT_COLD safe_points=7 players=0',
 'TLC_UNIFIED_CORE_HABITABLE_TRANSIT mode=cold safe_points=29 sable_overlap=4 foreign_overlap=3 players=0 routes=0',
 'TLC_UNIFIED_CORE_COLD_PASS same_uuid=1 create_active=1 hub_pads=19 stock_fixtures=12 players=0 routes=0']
}
REFUSAL=r'TLC_UNIFIED_CORE_REFUSED stage=(?:scope|rules|actor|tick_guard|wall_budget|tick_budget|cart_identity|cart_tick|chunks|preflight|hub|create_install|rail_install|stocks_install|stocks_cold|stocks_seed|ancillary_install|ancillary_seed|ancillary_cold|train_install|train_seed|train_cold|crew_seed|crew_cold|ground_install|ground_seed|ground_cold|naval_seed|naval_cold|submarine_seed|submarine_cold|crew_airship_seed|crew_airship_cold|initial|create_stop|create_resume|create_reset_settle|reset_create|rail_travel|foreign_reset|park|cold|transit|habitable_transit|save|cleanup) phase=[0-6]'

UNION_MARK="TLC_UNIFIED_CORE_UNION_MODS loaded=10 space_dimensions=11 sodium=0"

def parse(raw,code,mode,profile="core"):
    if profile!="union" or mode not in MARKS or len(raw)>MAX_LOG or code!=0 or b'joined the game' in raw or b'logged in with entity id' in raw:
        return None
    if raw.splitlines().count(b'TLC_UNIFIED_CORE_NAMESPACE_LOOPBACK_ONLY')!=1:return None
    try:
        lines=[line for line in raw.splitlines() if PREFIX in line and line!=b'TLC_UNIFIED_CORE_NAMESPACE_LOOPBACK_ONLY']
        if any(not line.startswith(PREFIX) or line!=line.strip() for line in lines):return None
        marks=[line.decode('ascii','strict') for line in lines]
    except UnicodeError:return None
    want=[UNION_MARK]+MARKS[mode]
    if len(marks)!=len(want):return None
    for actual,pattern in zip(marks,want,strict=True):
        m=re.fullmatch(pattern,actual)
        if not m:return None
        if pattern==TRAVEL and not 15<=float(m[1])<=23:return None
        if pattern==CREW_PHASE and not 0<=int(m[1])<=500:return None
    return marks

TRANSIT_DIAGS=[
 r'TLC_UNIFIED_CORE_HABITABLE_TRANSIT_REFUSAL station=(?:GROUND|TRAIN|CREW120|NAVAL|SUB415|CIVILAIR|SPACE|DISCOVERY|CAMP|CREW_AIRSHIP|NEGATIVE) kind=[012] check=(?:OK|SCOPE|BODY|CHUNK|FLOOR|OBSTRUCTION|FOREIGN|COLLISION|SABLE|ACTOR|NATIVE_ERROR)', 
 r"TLC_UNIFIED_CORE_CART_TICK_GAP phase=[0-6] prior=[0-9]{1,6} actual=[0-9]{1,6} post_prior=[0-9]{1,6} post_actual=[0-9]{1,6} same_game_tick=[01]",
 r'TLC_UNIFIED_CORE_CREW_AIRSHIP_REFUSAL gate=[a-z_]{1,48}',
 r'TLC_UNIFIED_CORE_SUB415_REFUSAL gate=[a-z_]{1,48}',
 r'TLC_UNIFIED_CORE_NAVAL_REFUSAL gate=[a-z_]{1,48}',
 r'TLC_UNIFIED_CORE_NAVAL_ACTORS count=[0-9]{1,3} family=(?:none|item|xp|armor_stand|create_seat|vanilla|sable|high_seas|other|mixed)',
 r'TLC_UNIFIED_CORE_NAVAL_METRICS tick=(?:[0-9]{1,3}) samples=(?:[0-9]{1,2}) pose=[01] dx_mm=-?[0-9]{1,6} dz_mm=-?[0-9]{1,6} drop_mm=-?[0-9]{1,6} height_mm=-?[0-9]{1,6} steady_h_mm=-?[0-9]{1,6} steady_v_mm=-?[0-9]{1,6}',
 r'TLC_UNIFIED_CORE_GROUND_REFUSAL gate=[a-z_]{1,48}',
 r'TLC_UNIFIED_CORE_TRAIN_REFUSAL phase_gate=[A-Z_]{1,48}',
 r'TLC_UNIFIED_CORE_CREW_REFUSAL phase_gate=[A-Z_]{1,48}',
 r'TLC_UNIFIED_CORE_ROCKET_VISIBILITY count=[012] identity_lookup=[01] entities_loaded=[01] entity_ticking=[01]',
 r'TLC_UNIFIED_CORE_STOCK_REFUSAL gate=(?:guard|air_preflight|space_clear|space_floor|space_seed|air_seed|receipt|space_verify|air_verify) detail=[a-z_]{1,32}',
 r'TLC_UNIFIED_CORE_ANCILLARY_REFUSAL camp_phase=[A-Z_]{1,40}', 
 r'TLC_UNIFIED_CORE_TRANSIT_REFUSAL step=(?:point|floor|floor_restore|head|head_restore|foreign|foreign_restore|oversize) point=(?:HUB|CREATE_ENTRY|CREATE_RETURN|RAIL_ENTRY|RAIL_RETURN|CREATE_PAD|RAIL_PAD) expected=(?:OK|SCOPE|BODY|CHUNK|FLOOR|OBSTRUCTION|COLLISION|FOREIGN) actual=(?:OK|SCOPE|BODY|CHUNK|FLOOR|OBSTRUCTION|COLLISION|FOREIGN)',
 r'TLC_UNIFIED_CORE_TRANSIT_FOREIGN_SETUP outside=[01] overlap=[01]'
]
def diagnostics(raw):
    out=[]
    try:
        for line in raw[:MAX_LOG].splitlines():
            if PREFIX in line:
                mark=line[line.index(PREFIX):].strip().decode('ascii','strict')
                if mark==UNION_MARK or re.fullmatch(REFUSAL,mark) or any(re.fullmatch(x,mark) for x in TRANSIT_DIAGS) or any(re.fullmatch(x,mark) for m in MARKS.values() for x in m):
                    out.append(mark)
    except UnicodeError:pass
    return out[:32]

