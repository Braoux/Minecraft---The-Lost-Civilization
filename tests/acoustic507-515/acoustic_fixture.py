"""Synthetic stock acoustic reference station; no audio/voice, game or network.
Fixed relative recipe only; a separately approved isolated seed host must
derive real Minecraft states, no automatic install/ticking/commands here.
"""
import json
AIR="minecraft:air"; GRASS="minecraft:grass_block[snowy=false]"
STONE="minecraft:stone_bricks"
NOTE="minecraft:note_block[instrument=harp,note=12,powered=false]"
BUTTON="minecraft:stone_button[face=floor,facing=north,powered=false]"
JUKE="minecraft:jukebox[has_record=false]"
BARREL="minecraft:barrel[facing=up,open=false]"
LOWER="minecraft:oak_door[facing=east,half=lower,hinge=left,open=false,powered=false]"
UPPER="minecraft:oak_door[facing=east,half=upper,hinge=left,open=false,powered=false]"
ALLOWED={STONE,NOTE,BUTTON,JUKE,BARREL,LOWER,UPPER,"minecraft:yellow_wool","minecraft:blue_wool","minecraft:white_wool"}
class Refused(ValueError):pass
def need(test,reason):
 if not test:raise Refused(reason)
def canonical(d):return (json.dumps(d,sort_keys=True,ensure_ascii=True,separators=(",",":"))+"\n").encode()
def build():
 w={}
 def add(p,v):
  need(p not in w and v in ALLOWED,"WRITE");w[p]=v
 # Single near/far source; note and jukebox are independent stock stimuli.
 add((0,0,0),JUKE);add((1,0,2),BARREL)
 add((0,0,-2),NOTE);add((1,0,-2),STONE);add((1,1,-2),BUTTON)
 # Acoustic reference room. The door is the only entrance; do not infer occlusion
 # in stock Minecraft. Two listener points have equal horizontal source radius.
 for x in range(-8,-1):
  for z in range(-3,4):add((x,3,z),STONE)
 for y in range(3):
  for x in range(-8,-1):
   for z in range(-3,4):
    if x not in (-8,-2) and z not in (-3,3):continue
    if x==-2 and z==0 and y<2:continue
    add((x,y,z),STONE)
 add((-2,0,0),LOWER);add((-2,1,0),UPPER)
 # Visible marks are beside the listening places, not blocking feet.
 for x,z,v in [(4,1,"minecraft:yellow_wool"),(-4,1,"minecraft:blue_wool"),(12,1,"minecraft:white_wool")]:add((x,0,z),v)
 cells={(x,y,z):GRASS if y==-1 else AIR for x in range(-9,14) for z in range(-5,6) for y in range(-1,5)}
 # Route to the closed door is separated from conditional room entry.
 # Actual walking through door requires native interaction, not asserted here.
 routes=[[(4,0,0),(4,0,-1),(3,0,-1),(2,0,-1),(1,0,-1),(0,0,-1),(-1,0,-1),(-1,0,0)],
         [(-3,0,0),(-4,0,0)],[(x,0,0) for x in range(5,13)]]
 p={"schema":1,"id":"tlc-stock-acoustic-507-515","status":"source-only stock geometry, no audio proof","profile":"Core exact existing, only Vanilla",
 "writes":[[list(k),v] for k,v in sorted(w.items(),key=lambda kv:(kv[0][1],kv[0][0],kv[0][2]))],
 "preflight":[[list(k),v] for k,v in sorted(cells.items())],
 "routes":[[list(k) for k in r] for r in routes],
 "conditional_door":[-2,0,0],
 "listening_points":{"near_open":[4,0,0],"equal_radius_behind_closed_door":[-4,0,0],"far_open":[12,0,0]},
 "sources":{"jukebox":[0,0,0],"note":[0,0,-2],"manual_button":[1,1,-2]},
 "inventory":{"pos":[1,0,2],"type":"minecraft:barrel","slots":[[0,"minecraft:music_disc_cat",1]]},
 "native_preconditions":{"isolated_fresh_synthetic":True,"players":0,"other_entities":0,"existing_block_entities":0,"all_chunks_loaded":True,"single_install":True,"source_hash_required":True,"network_none":True},
 "limits":["no player or sound heard, no voice mod, mic, file recording/upload or network","no custom audio files or copied music, only stock item IDs",
 "stock Minecraft room is not acoustic proof; compare with optional Sound Physics trial only after qualification",
 "no guaranteed ambient music transition (biome/state dependent), no adaptive music claim",
 "note button interaction/powered state and actual emitted sound to verify separately natively","door opening/closing and walking through are not proved by shape"]}
 validate(p);return p
def validate(p):
 cells={tuple(k):v for k,v in p["preflight"]};w={tuple(k):v for k,v in p["writes"]}
 need(len(cells)==len(p["preflight"]) and len(w)==len(p["writes"]),"DUP")
 need(len(cells)<=2048 and len(w)<=256 and set(w)<=set(cells) and all(cells[k]==AIR and v in ALLOWED for k,v in w.items()),"WRITE_GUARD")
 after=cells|w
 for route in p["routes"]:
  pp=[tuple(x) for x in route]
  need(pp and all(after.get((x,y-1,z))==GRASS and after.get((x,y,z))==after.get((x,y+1,z))==AIR for x,y,z in pp),"WALK")
  need(all(sum(abs(a-b) for a,b in zip(u,v))==1 for u,v in zip(pp,pp[1:])),"PATH")
 need(w.get((-2,0,0))==LOWER and w.get((-2,1,0))==UPPER,"DOOR")
 need(w.get((1,0,-2))==STONE and w.get((1,1,-2))==BUTTON and w.get((0,0,-2))==NOTE and after[(0,1,-2)]==AIR,"NOTE")
 need(w.get((0,0,0))==JUKE and w.get((1,0,2))==BARREL,"MUSIC")
 need(p["inventory"]=={"pos":[1,0,2],"type":"minecraft:barrel","slots":[[0,"minecraft:music_disc_cat",1]]},"STOCK")
 q=p["listening_points"];need(q=={"near_open":[4,0,0],"equal_radius_behind_closed_door":[-4,0,0],"far_open":[12,0,0]},"LISTEN")
 for x in range(-8,-1):
  for z in range(-3,4):need(w.get((x,3,z))==STONE,"ROOF")
 return True
def guard(plan,observed,native):
 # No actual authority: external native verifier required before any writes.
 need(canonical(plan)==canonical(build()),"PLAN_PIN")
 need(type(observed) is dict and observed=={tuple(k):v for k,v in plan["preflight"]},"PREFLIGHT")
 e=plan["native_preconditions"];need(type(native) is dict and set(native)==set(e) and all(type(native[k]) is type(v) and native[k]==v for k,v in e.items()),"NATIVE_REFUSED")
 return "MODEL_PRECONDITION_MATCH_ONLY"
