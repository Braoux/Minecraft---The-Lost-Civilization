"""TLC generic naval lab #294, static candidate only. No campaign data.
Compile exact relative placement intent + guards; never launches or writes a world.
"""
import json, hashlib, gzip, io, collections, math
AIR='minecraft:air';WATER='minecraft:water[level=0]';STONE='minecraft:stone_bricks';WOOD='minecraft:spruce_planks'
ENGINE='create_high_seas:boat_engine[facing=north,powered=false]'
SEAT='create:white_seat[waterlogged=false]'
DEEP_ID='HedLh8ql'
CORE_IDS=('UjX6dr61','fg9dTRz9','demX2roU')
def need(ok):
    if not ok: raise ValueError('NAVAL_LAB_REFUSED')
def canon(o):return (json.dumps(o,sort_keys=True,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def box(lo,hi):
    return {(x,y,z) for x in range(lo[0],hi[0]+1) for y in range(lo[1],hi[1]+1) for z in range(lo[2],hi[2]+1)}
def adjacent(p,q):return sum(abs(a-b) for a,b in zip(p,q))==1
def build(core,optional):
    # Existing public pin metadata; actual downloaded artifacts/runtime
    # MUST be matched independently. No default Core overlay.
    need(sha(canon(core))=='2dcef205853c01019b31c46f43d57470833514b9937f65fe63a63c4c1ece6fec' and sha(canon(optional))=='a3b6842484964b0f2409b869c9c80f4f1b46c6a9ea6c61bf60593307865de781')
    need(core['dependencies']=={'minecraft':'1.21.1','neoforge':'21.1.268'})
    need(tuple(f['downloads'][0].split('/')[6] for f in core['files'])==CORE_IDS)
    d=optional['deep-seas'];need(d['downloads'][0].split('/')[6]==DEEP_ID)
    profile={**core,'versionId':'0.2.0-lab-deep-seas','name':'The Lost Civilization — Lab deep-seas','files':[*core['files'],d]}
    need(len(profile['files'])==4 and len({f['path'] for f in profile['files']})==4)
    for f in profile['files']:
        need(f['env']=={'client':'required','server':'required'} and len(f['hashes']['sha1'])==40 and len(f['hashes']['sha512'])==128 and f['fileSize']>0)
    # Isolated new all-air station volume, relative local coordinates only:
    # full solid enclosed basin floor/walls; water source cells do not overwrite.
    # Standalone dedicated lab instance, not a dimension copied from campaign.
    xlo,xhi,zlo,zhi=-16,16,-20,20
    guard=box((-17,-5,-21),(17,6,21))
    solids={}
    def put(p,v):
        need(p in guard and p not in solids);solids[p]=v
    for p in box((xlo,-5,zlo),(xhi,-5,zhi)):put(p,STONE)
    for y in range(-4,2):
        for x in range(xlo,xhi+1):
            for z in range(zlo,zhi+1):
                if x in (xlo,xhi) or z in (zlo,zhi):put((x,y,z),STONE)
    # Dry quay deck and discrete support posts; avoid hull assembly region.
    # West quay x=-15..-10 z=-4..4, y=1. The boat starts x=-7, nose north.
    for p in box((-15,1,-4),(-10,1,4)):put(p,WOOD)
    for x,z in [(-15,-4),(-15,4),(-10,-4),(-10,4)]:
        for y in range(-4,1):put((x,y,z),STONE)
    # Recovery staircase on the west side OUTSIDE maneuver envelope:
    # five ascending treads, independent from boat; water around it.
    for j in range(5):
        for y in range(-4,-2+j+1):put((-15,y,8+j),STONE)
    # Rim indicators are dry and outside the navigable fluid volume.
    for x,z,color in [(-16,-12,'minecraft:yellow_wool'),(7,-20,'minecraft:blue_wool'),(-16,0,'minecraft:white_wool')]:
        put((x,2,z),color)
    # Basin source water all y=-4..0, interior walls and quay supports excluded.
    wet={p:WATER for p in box((-15,-4,-19),(15,0,19)) if p not in solids}
    need(set(wet).isdisjoint(solids))
    # GENERIC candidate vessel, unique layout independent of campaign.
    # Place above water in a DRY assembly AABB so no source water/quay can be
    # assembled. Sable release/settling are future actual proof, not scripted.
    o=(-7,3,0);boat={}
    def bp(x,y,z,v):
        p=(o[0]+x,o[1]+y,o[2]+z);need(p not in boat and p in guard);boat[p]=v
    for x in range(-2,3):
        for z in range(-3,4):bp(x,0,z,WOOD)
    for x in (-2,2):
        for z in range(-3,4):
            if (x,z)!=(-2,0):bp(x,1,z,WOOD) # separate boarding gap
    for z in (-3,3):
        for x in range(-1,2):bp(x,1,z,WOOD)
    bp(0,1,4,ENGINE) # stern, physically coupled to rim; below prop empty
    # Three separately testable passenger seats. Not four active crew roles.
    for x,z in [(-1,-1),(1,-1),(1,1)]:bp(x,1,z,SEAT)
    area=box((-9,3,-3),(-5,4,4))
    need(set(boat)<=area and area.isdisjoint(solids) and area.isdisjoint(wet))
    # Entire boat one face-connected set of blocks as static geometry only.
    reached={next(iter(boat))};pending=list(reached)
    while pending:
        p=pending.pop()
        for q in boat:
            if q not in reached and adjacent(p,q):reached.add(q);pending.append(q)
    need(reached==set(boat))
    engine=next(p for p,v in boat.items() if v==ENGINE)
    need(engine==(-7,4,4))
    # Support/helm candidate local to dry source. Propeller cell below engine
    # remains clear in assembly; after actual settle must be wet/unblocked.
    need((engine[0],engine[1]-1,engine[2]) not in boat)
    need((-7,4,2) not in boat and (-7,3,2) in boat)
    need((-9,4,0) not in boat)
    need(len([p for p,v in boat.items() if v==SEAT])==3)
    # Geometry envelopes: turn only in open water away from actual quay and
    # boundary. Nominal straight departure, then open-water maneuver area.
    checkpoints=[(-7,-12),(6,-12),(6,2),(-7,2),(-7,0)]
    maneuver_centers=[(-7,-12),(6,-12),(6,2)]
    # Conservative horizontal envelope radius 5 cells for the nominal hull.
    # No proof of physics trajectory, drift radius or collision shape.
    for x,z in maneuver_centers:
        cells=box((x-5,-3,z-5),(x+5,1,z+5))
        need(not any(p in solids for p in cells))
        need(x-5>xlo and x+5<xhi and z-5>zlo and z+5<zhi)
    # Straight outbound corridor avoids turning adjacent to quay.
    for z in range(0,-13,-1):
        need(all((x,y,zz) not in solids for x in range(-9,-4) for y in range(-3,2) for zz in range(z-3,z+5)))
    need(set(solids).isdisjoint(boat) and set(wet).isdisjoint(boat))
    pre={p:AIR for p in guard}
    placed={**pre,**solids,**wet,**boat}
    return {'pre':pre,'placed':placed,'solids':solids,'wet':wet,'boat':boat,'assembly_area':area,
            'checkpoints':checkpoints,'maneuver_centers':maneuver_centers,'engine':engine,'profile':profile,
            'assembly_action':'sable assemble area ~-9 ~3 ~-3 ~-5 ~4 ~4'}
def preflight(p,observed,occupants,world_is_dedicated,exact_profile,registry_ok):
    # These booleans are synthetic gate inputs only; a native adapter must
    # obtain evidence independently, not set them to true from this function.
    need(world_is_dedicated is True and exact_profile is True and registry_ok is True and type(occupants)==int and occupants==0)
    need(observed==p['pre'])
    return True
def assembly_guard(p,observed,occupants):
    need(type(occupants)==int and occupants==0)
    need(set(observed)==set(p['pre']) and observed==p['placed'])
    need(all(observed[q]==p['boat'].get(q,AIR) for q in p['assembly_area']))
    return p['assembly_action']
def reset_plan(*,dedicated,stopped,occupants,baseline_pinned,source_station_only,target_empty,save_verified):
    # Pure eligibility; no destructive command. Native service must validate
    # ownership, paths, active station/session and checksum from trusted data.
    need(all(v is True for v in (dedicated,stopped,baseline_pinned,source_station_only,target_empty,save_verified)))
    need(type(occupants)==int and occupants==0)
    return ('preserve-current','restore-pinned-station-to-new-empty-target','verify-restored-world-and-other-stations','switch-only-after-verification')
def smoke_verdict(s):
    # Synthetic criteria oracle for future independently recorded samples.
    # Does not fabricate physics or movement. Every boolean requires native
    # provenance and authoritative evidence when used in a real test.
    need(all(s.get(k) is True for k in ('profile_exact','one_exact_sublevel','same_uuid','no_teleport_evidence','movement_provenance','source_dry_cleared','hull_persisted','settled','prop_wet_clear','fuel_observed','no_collision','safe_return','source_unchanged')))
    need(type(s.get('fuel_initial')) is int and type(s.get('fuel_remaining')) is int and s['fuel_initial']>s['fuel_remaining']>=0 and s.get('burn_time_positive') is True)
    # Predeclared thresholds only, not inferred capability: >1 block directional
    # movement over paired same-tick drift by >=.5; reversal requires its own segment;
    # left/right yaw with signed shortest-angle difference; stop must remain low speed.
    for field in ('forward','reverse','drift','yaw_left','yaw_right'):
        need(type(s.get(field)) in (int,float) and math.isfinite(s[field]))
    need(s['drift']>=0 and s['forward']>=1.0 and s['reverse']>=1.0 and min(s['forward'],s['reverse'])-s['drift']>=0.5)
    need(s['yaw_left']>=15 and s['yaw_right']<=-15)
    speeds=s.get('stop_speeds');need(type(speeds) is list and len(speeds)==20 and all(type(v) in (float,int) and math.isfinite(v) and 0<=v<=0.05 for v in speeds))
    return 'native-smoke-eligible-if-evidence-authenticated'
def serialize(p):
    def pairs(d):return [[list(k),v] for k,v in sorted(d.items())]
    return {'schema':1,'station_id':'naval-basin-001','status':'experimental-static-not-playable','profile':p['profile'],
      'relative_all_air_preflight':pairs(p['pre']),'solid_stage':pairs(p['solids']),'water_stage':pairs(p['wet']),'boat_stage':pairs(p['boat']),
      'poststage_expected':pairs(p['placed']),'assembly_area':[list(q) for q in sorted(p['assembly_area'])],
      'assembly_action_candidate':p['assembly_action'],'course':p['checkpoints'],'maneuver_centers':p['maneuver_centers'],
      'engine_relative':p['engine'],'fuel_intent':{'item':'minecraft:coal','count':8,'method':'real post-assembly engine slot/menu via verified version API; no injected NBT; reject remainder','reserve':'separate lab supply, not player inventory or creative mode'},
      'guard':'Trusted native adapter only: no loader, placement authorization or direct player commands; fresh private station world, full exact guards, no occupants or matching-world ambiguity.',
      'limitations':['Core and Deep Seas 3.2.0 separate exact candidate profile. No actual JAR re-read in this run.',
                     'High Seas engine controls corroborated by public 3.0/3.3 sources, not exact 3.2.0 class; native exact registry/API/input required.',
                     'Boat release and waterline are hypotheses. No proof of seating, motion, turning, stopping, water stability or persistence.',
                     'Three passenger seats not four active roles. First collective campaign rules untouched.',
                     'Reset requires private station instance isolated from other stations; preserve old save and switch after verified restore; no destructive reset command.']}
def exercise(core,optional):
    p=build(core,optional);cases=[]
    def check(name,fn):need(fn());cases.append(name)
    def refusal(name,fn):
        try:fn()
        except ValueError:cases.append(name);return
        raise AssertionError('negative accepted')
    check('deterministic recipe',lambda:canon(serialize(p))==canon(serialize(build(core,optional))))
    badcore=json.loads(json.dumps(core));badcore['files'][0]['hashes']['sha1']='0'*40
    refusal('exact core bytes changed',lambda:build(badcore,optional))
    check('preflight exact',lambda:preflight(p,p['pre'],0,True,True,True))
    check('assembly dry guard',lambda:assembly_guard(p,p['placed'],0)==p['assembly_action'])
    bad=dict(p['pre']);bad[next(iter(p['boat']))]=STONE
    refusal('occupied cell',lambda:preflight(p,bad,0,True,True,True))
    refusal('occupied actor',lambda:preflight(p,p['pre'],1,True,True,True))
    refusal('wrong world',lambda:preflight(p,p['pre'],0,False,True,True))
    refusal('wrong profile',lambda:preflight(p,p['pre'],0,True,False,True))
    refusal('registry missing',lambda:preflight(p,p['pre'],0,True,True,False))
    bad=dict(p['placed']);empty=next(q for q in p['assembly_area'] if q not in p['boat']);bad[empty]=WATER
    refusal('water in dry assembly area',lambda:assembly_guard(p,bad,0))
    bad=dict(p['placed']);bad[p['engine']]=AIR
    refusal('missing engine',lambda:assembly_guard(p,bad,0))
    refusal('actor during assembly',lambda:assembly_guard(p,p['placed'],1))
    # Smoke oracle controls abstract values only; never observations.
    evidence={k:True for k in ('profile_exact','one_exact_sublevel','same_uuid','no_teleport_evidence','movement_provenance','source_dry_cleared','hull_persisted','settled','prop_wet_clear','fuel_observed','no_collision','safe_return','source_unchanged')}
    evidence.update(fuel_initial=8,fuel_remaining=7,burn_time_positive=True,forward=2.0,reverse=1.5,drift=.1,yaw_left=20,yaw_right=-20,stop_speeds=[.01]*20)
    check('smoke model positive',lambda:smoke_verdict(evidence)=='native-smoke-eligible-if-evidence-authenticated')
    for k,v in [('same_uuid',False),('no_teleport_evidence',False),('movement_provenance',False),('fuel_remaining',8),('burn_time_positive',False),('forward',.3),('reverse',.3),('drift',1.2),('yaw_left',0),('yaw_right',20),('stop_speeds',[.1]*20),('safe_return',False),('prop_wet_clear',False)]:
        refusal('smoke refuses '+k,lambda k=k,v=v:smoke_verdict({**evidence,k:v}))
    q=dict(dedicated=True,stopped=True,occupants=0,baseline_pinned=True,source_station_only=True,target_empty=True,save_verified=True)
    check('reset model eligible',lambda:len(reset_plan(**q))==4)
    for k,v in [('stopped',False),('occupants',1),('source_station_only',False),('target_empty',False),('save_verified',False)]:
        refusal('reset refuses '+k,lambda k=k,v=v:reset_plan(**{**q,k:v}))
    data=canon(serialize(p));b=io.BytesIO()
    with gzip.GzipFile(filename='',mode='wb',fileobj=b,mtime=0,compresslevel=9) as f:f.write(data)
    compressed=b.getvalue();check('gzip exact',lambda:gzip.decompress(compressed)==data)
    return {'cases':len(cases),'guard_cells':len(p['pre']),'solid_cells':len(p['solids']),'water_cells':len(p['wet']),'boat_cells':len(p['boat']),'assembly_guard_cells':len(p['assembly_area']),'profile_files':len(p['profile']['files']),'raw_bytes':len(data),'gzip_bytes':len(compressed),'recipe_sha256':sha(data),'gzip_sha256':sha(compressed),'no_world':True},compressed,cases
