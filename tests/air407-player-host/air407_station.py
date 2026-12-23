"""Inert near-origin Air407 player-station blueprint; no world/mod execution."""
import hashlib,json
from pathlib import Path
HULL_SHA="d659c9a130ad737d9cf90464a380e08968da54b56f65d0d2857b48aa02f757ab"
FLOOR=-60
ANCHOR=(0,-59,0)
SIGNS={
 (-3,-59,-23):["TLC AIR","Rotorcraft LAB","Vers aire ->","Moteurs créatifs"],
 (-3,-59,-17):["Monter à sec","Levier central","Deux latéraux","Tout couper"],
 (3,-59,-17):["Retour à pied","Rester dans l'aire","Ne pas sauter","Attendre arrêt"],
 (3,-59,-25):["Reset au hub","Hors véhicule","Attendre arrêt","Nouvelle instance"]}
def plan(raw):
 if type(raw) is not bytes or hashlib.sha256(raw).hexdigest()!=HULL_SHA:raise ValueError("fixture pin")
 f=json.loads(raw)
 if len(f["blocks"])!=44:raise ValueError("fixture count")
 static={}
 def setblock(p,state):
  if p in static:raise ValueError("static overlap")
  static[p]=state
 for x in range(-15,16):
  for z in range(-15,16):setblock((x,FLOOR,z),"minecraft:stone")
 for x in range(-4,5):
  for z in range(-27,-15):setblock((x,FLOOR,z),"minecraft:stone_bricks")
 for z in range(-15,16):
  for x in (-16,16):setblock((x,FLOOR,z),"minecraft:stone_bricks")
 for x in range(-16,17):
  setblock((x,FLOOR,16),"minecraft:stone_bricks")
  if not -4<=x<=4:setblock((x,FLOOR,-16),"minecraft:stone_bricks")
 # Rim beyond the declared motion area; broad north exit for foot return.
 for z in range(-15,16):
  for x in (-16,16):setblock((x,FLOOR+1,z),"minecraft:stone_brick_wall")
 for x in range(-16,17):
  setblock((x,FLOOR+1,16),"minecraft:stone_brick_wall")
  if not -4<=x<=4:setblock((x,FLOOR+1,-16),"minecraft:stone_brick_wall")
 for x in (-5,5):
  for z in range(-27,-16):
   setblock((x,FLOOR,z),"minecraft:stone_bricks")
   setblock((x,FLOOR+1,z),"minecraft:stone_brick_wall")
 for x in range(-5,6):
  setblock((x,FLOOR,-28),"minecraft:stone_bricks")
  setblock((x,FLOOR+1,-28),"minecraft:stone_brick_wall")
 # Standalone block signs face south; their text is written as vanilla sign BE by
 # a FUTURE whitelisted seed builder; no hook or command in this data.
 for p in SIGNS:setblock(p,"minecraft:oak_sign[rotation=0,waterlogged=false]")
 reset=(3,-59,-23);setblock(reset,"minecraft:stone_button[face=floor,facing=north,powered=false]")
 body=[{"at":[ANCHOR[0]+c["x"],ANCHOR[1]+c["y"],ANCHOR[2]+c["z"]],"state":c["state"],"role":c["role"]} for c in f["blocks"]]
 points={tuple(c["at"]) for c in body}
 if len(points)!=44 or points.intersection(static):raise ValueError("body source overlaps static")
 signs=[{"at":list(p),"text":v} for p,v in sorted(SIGNS.items())]
 for p in [*SIGNS,reset,(0,-59,-23)]:
  if static.get((p[0],p[1]-1,p[2]))!="minecraft:stone_bricks":raise ValueError("unsupported hub")
 for z in range(-23,1):
  if (0,-59,z) in static or (0,-58,z) in static:raise ValueError("blocked foot path")
 return {"schema":"tlc-air407-player-station-v0.1","status":"source-only, no native or player",
  "world":"tlc-air407-player-station","seed":4072026,"floor":FLOOR,"source_anchor":list(ANCHOR),
  "spawn":[0,-59,-23],"spawn_radius":0,"reset_button":list(reset),
  "static":[{"at":list(p),"state":v} for p,v in sorted(static.items())],"signs":signs,"source_body":body,
  "bounds":{"x":[-14,15],"y":[FLOOR+1-.05,FLOOR+16],"z":[-14,15],"near_origin_abs":128},
  "policy":{"no_admin":True,"no_fuel_claim":True,"no_flight_claim":True,"reset_activates_host_only_after_qualified_archive":True,
   "safety_stop_real_levers_only":True,"clean_archive_and_same_uuid_required":True}}
if __name__=="__main__":
 print(json.dumps(plan(Path(__file__).with_name("air407-fixture.json").read_bytes()),sort_keys=True,separators=(",",":")))
