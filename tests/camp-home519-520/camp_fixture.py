"""Synthetic stock Minecraft 1.21.1 camp/base fixture, source-only.
No world/API, command emission, network or filesystem mutation. A separately
reviewed isolated native seed host must enforce all preconditions before any
write, and use native block/entity/inventory APIs; this recipe is NOT authority.
"""
import hashlib,json
AIR="minecraft:air"; GRASS="minecraft:grass_block[snowy=false]"
PLANK="minecraft:oak_planks"; WALL="minecraft:spruce_planks"; STONE="minecraft:smooth_stone"
GATE="minecraft:oak_fence_gate[facing=east,in_wall=false,open=false,powered=false]"
BARREL="minecraft:barrel[facing=up,open=false]"
FURNACE="minecraft:furnace[facing=south,lit=false]"
FIRE="minecraft:campfire[facing=north,lit=true,signal_fire=false,waterlogged=false]"
BED_F="minecraft:white_bed[facing=north,occupied=false,part=foot]"
BED_H="minecraft:white_bed[facing=north,occupied=false,part=head]"
BOUNDS=(-2,25,-2,13,-1,5) # x min,max,z min,max,y min,max; synthetic only
APPROVED={PLANK,WALL,STONE,GATE,BARREL,FURNACE,FIRE,BED_F,BED_H,
          "minecraft:crafting_table","minecraft:glass","minecraft:oak_log[axis=y]","minecraft:lantern[hanging=false,waterlogged=false]"}
class Refused(ValueError):pass
def need(test,reason):
    if not test:raise Refused(reason)
def canonical(d):return (json.dumps(d,sort_keys=True,ensure_ascii=True,separators=(",",":"))+"\n").encode()
def add(w,pos,state):
    need(pos not in w and state in APPROVED,"WRITE")
    w[pos]=state
def build():
    w={}
    # One modest open-front shelter, useful stations rather than prescribed base.
    for x in range(9):
      for z in range(7):
        add(w,(x,0,z),STONE if z==1 and x in (1,2,3) else PLANK)
        add(w,(x,3,z),WALL)
    for y in (1,2):
      for x in range(9):
       for z in range(7):
        if x not in (0,8) and z not in (0,6):continue
        if z==6 and x in (3,4,5):continue
        state="minecraft:glass" if y==2 and ((x in (0,8) and z in (2,4)) or (z==0 and x in (2,6))) else WALL
        add(w,(x,y,z),state)
    kitchen=(1,1,1);supply=(3,1,1);shared=(7,1,1)
    for pos,state in [(kitchen,FURNACE),((2,1,1),"minecraft:crafting_table"),(supply,BARREL),(shared,BARREL),
                      ((6,1,4),BED_F),((6,1,3),BED_H),((4,1,1),"minecraft:lantern[hanging=false,waterlogged=false]")]:add(w,pos,state)
    # Separate stock wolf/cat pens, two full-block wall heights; closed native gates.
    animal=[]
    for z0,kind in ((0,"minecraft:wolf"),(5,"minecraft:cat")):
      for x in range(11,16):
       for z in range(z0,z0+4):
        if x not in (11,15) and z not in (z0,z0+3):continue
        if x==11 and z==z0+1:
          add(w,(x,0,z),GATE);continue
        for y in (0,1):add(w,(x,y,z),WALL)
      animal.append({"type":kind,"spawn_block":[13,0,z0+1],"pen":[11,15,z0,z0+3],"gate":[11,0,z0+1],
                     "persistence_required":True,"tamed":False,"owner":None,"count":1})
    # Second small open shelter, distinct from the main base. No permanent
    # progression/teleport, outdoor campfire raised on stone away from wood.
    for x in range(19,24):
      for z in range(5,9):
        add(w,(x,0,z),PLANK);add(w,(x,3,z),WALL)
    for y in (1,2):
      for x in range(19,24):
       for z in range(5,9):
        if z==5 or x==23:add(w,(x,y,z),WALL)
    campbarrel=(22,1,6)
    for pos,state in [(campbarrel,BARREL),((21,1,7),BED_F),((21,1,6),BED_H),((22,1,7),"minecraft:lantern[hanging=false,waterlogged=false]")]:add(w,pos,state)
    for x in range(20,23):
      for z in range(10,13):add(w,(x,0,z),STONE)
    add(w,(21,1,11),FIRE)
    # Explicit human route: start/return through open home and camp entrance,
    # non-obligatory detour to outdoor fire approach; no actual terrain claim.
    path=[(4,1,5),(4,1,6),(4,0,7),(4,0,8),(4,0,9)]
    path += [(x,0,9) for x in range(5,19)]
    path += [(18,0,8),(19,1,8),(20,1,8)]
    hearth=[(18,0,9),(19,0,9),(19,0,10),(19,0,11),(20,1,11)]
    pens=[[(10,0,z)] for z in (1,6)]
    stock=[{"pos":list(supply),"type":"minecraft:barrel","slots":[
        [0,"minecraft:beef",8],[1,"minecraft:potato",4],[2,"minecraft:coal",4],[3,"minecraft:bone",16],
        [4,"minecraft:cod",16],[5,"minecraft:oak_planks",16],[6,"minecraft:white_wool",8],[7,"minecraft:campfire",1],[8,"minecraft:white_bed",1],[9,"minecraft:barrel",1]]},
       {"pos":list(shared),"type":"minecraft:barrel","slots":[]},
       {"pos":list(campbarrel),"type":"minecraft:barrel","slots":[]},
       {"pos":list(kitchen),"type":"minecraft:furnace","slots":[]}]
    before={(x,y,z):GRASS if y==-1 else AIR for x in range(BOUNDS[0],BOUNDS[1]+1) for z in range(BOUNDS[2],BOUNDS[3]+1) for y in range(BOUNDS[4],BOUNDS[5]+1)}
    plan={"schema":1,"id":"tlc-camp-home-519-520","status":"source-only synthetic candidate; not installed",
          "profile":"Core exact existing, only Vanilla used","bounds":list(BOUNDS),
          "writes":[[list(p),v] for p,v in sorted(w.items(),key=lambda kv:(kv[0][1],kv[0][0],kv[0][2]))],
          "preflight":[[list(p),v] for p,v in sorted(before.items())],"inventories":stock,"native_animals":animal,
          "routes":[[list(p) for p in path],[list(p) for p in reversed(path)],[list(p) for p in hearth]]+[[list(p) for p in r] for r in pens],
          "native_preconditions":{"isolated_fresh_synthetic":True,"players":0,"other_entities":0,"existing_block_entities":0,
             "dimension":"minecraft:overworld","flat_floor_required":True,"all_target_chunks_loaded":True,"source_hash_required":True,
             "single_seed_install":True,"scheduled_block_updates_checked":True,"no_network_outside_closed_harness":True},
          "native_proof_required":["actual native state of all writes and supports, same empty/stock inventories before qualification",
            "one actual untamed wolf and one actual untamed cat, persistent native UUIDs read back at cold restart",
            "clean saved stop, separate cold clone same animals/no player/unchanged original"],
          "limits":["no actor, no fabricated tame/feeding/cooking/multiplayer/gameplay proof","native spawn and inventory APIs not yet implemented",
            "state changes after authenticated interactions belong to player lab, not seed proof","no skill/quest/canon/new mods, no runtime source calls"]}
    validate(plan)
    return plan
def validate(p):
    before={tuple(q):v for q,v in p["preflight"]};w={tuple(q):v for q,v in p["writes"]}
    need(len(before)==len(p["preflight"]) and len(w)==len(p["writes"]),"DUP")
    need(len(w)<=512 and len(before)<=4096 and set(w)<=set(before) and all(before[q]==AIR and v in APPROVED for q,v in w.items()),"WRITE_GUARD")
    after=before|w
    # floor/air continuity; each path is pedestrian, no teleport.
    for route in p["routes"]:
      pp=[tuple(x) for x in route]
      need(len(pp)>0 and all(after.get((x,y-1,z)) in (GRASS,PLANK,STONE) and after.get((x,y,z))==AIR and after.get((x,y+1,z))==AIR for x,y,z in pp),"WALK")
      need(all(abs(a[0]-b[0])+abs(a[2]-b[2])==1 and abs(a[1]-b[1])<=1 for a,b in zip(pp,pp[1:])),"ADJACENCY")
    inv=set()
    for box in p["inventories"]:
      q=tuple(box["pos"]);need(q not in inv and w.get(q,"").startswith(box["type"]+"["),"INVENTORY");inv.add(q)
      used=set()
      for slot,item,count in box["slots"]:
       need(type(slot) is int and 0<=slot<(3 if box["type"]=="minecraft:furnace" else 27) and slot not in used and type(count) is int and 1<=count<=64 and item.startswith("minecraft:"),"STOCK");used.add(slot)
    entities=p["native_animals"];need(len(entities)==2 and {a["type"] for a in entities}=={"minecraft:wolf","minecraft:cat"},"ANIMALS")
    for a in entities:
      x,y,z=a["spawn_block"];x0,x1,z0,z1=a["pen"];gate=tuple(a["gate"])
      need(a["count"]==1 and a["persistence_required"] is True and a["owner"] is None and a["tamed"] is False,"NATIVE_UNTAMED")
      need(x0<x<x1 and z0<z<z1 and y==0 and after[(x,-1,z)]==GRASS and after[(x,0,z)]==after[(x,1,z)]==AIR and w[gate]==GATE,"SPAWN")
      for xx in range(x0,x1+1):
       for zz in range(z0,z1+1):
        if xx not in (x0,x1) and zz not in (z0,z1):continue
        if (xx,0,zz)==gate:continue
        need(w.get((xx,0,zz))==w.get((xx,1,zz))==WALL,"PEN")
    need(any(v==FIRE for v in w.values()) and all(after[(x,y-1,z)]==STONE for (x,y,z),v in w.items() if v==FIRE),"FIRE_SUPPORT")
    for (x,y,z),v in w.items():
      if v==BED_F:need(w.get((x,y,z-1))==BED_H,"BED_PAIR")
      if v==BED_H:need(w.get((x,y,z+1))==BED_F,"BED_PAIR")
    return True
def guard(plan,observed,native):
    # Shape check of an externally collected snapshot. No native authority.
    need(canonical(plan)==canonical(build()),"PLAN_PIN")
    expected={tuple(q):v for q,v in plan["preflight"]}
    need(type(observed) is dict and observed==expected,"PREFLIGHT")
    need(type(native) is dict and set(native)==set(plan["native_preconditions"]) and all(type(native[k]) is type(v) and native[k]==v for k,v in plan["native_preconditions"].items()),"NATIVE_REFUSED")
    return "MODEL_PRECONDITION_MATCH_ONLY"
