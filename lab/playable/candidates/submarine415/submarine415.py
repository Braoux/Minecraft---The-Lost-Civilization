"""#415 inert Minecraft block-coordinate candidate, no world writes, no runtime."""
import json
def fixture():
 p={}
 def put(x,y,z,state,role,replace=False):
  key=(x,y,z)
  assert (key in p)==replace
  p[key]={"at":[x,y,z],"state":state,"role":role}
 # Game blocks only, no real-world engineering dimensions/material design.
 for x in range(-3,4):
  for y in range(5):
   for z in range(-3,4):
    if abs(x)==3 or abs(z)==3 or y in (0,4):put(x,y,z,"minecraft:iron_block","sealed-shell")
 for y,half in ((1,"lower"),(2,"upper")):
  put(0,y,-3,f"minecraft:oak_door[facing=north,half={half},hinge=left,open=false,powered=false]","surface-only entry; native seal check",True)
 for x in (-3,3):
  for z in (-1,0,1):put(x,2,z,"minecraft:glass","shallow-test window; actual seal check",True)
 for sign in (-1,1):
  x=sign*2
  put(x,1,-3,"create_submarine:ballast_vent","sea-facing port",True)
  for z in (-2,0):put(x,1,z,"create:fluid_pipe[north=true,south=true,east=false,west=false,up=false,down=false,waterlogged=false]","author pipe state; settle readback mandatory")
  put(x,1,-1,"create_submarine:pump_controller[facing=south,seized=false]","depth controller; actual flow/pump axis test")
  put(x,1,1,"create_submarine:ballast_tank[bottom=true,top=true]","independent tank; actual amount test")
  put(sign,1,-1,"create:cogwheel[axis=z]","candidate pump drive cog")
  put(sign,1,0,"create:clutch[axis=z,powered=true]","initial mechanical pump isolation; actual zero speed required")
  put(sign,2,0,"minecraft:lever[face=floor,facing=north,powered=true]","pump stop; place and verify before adding motor")
  put(sign,1,1,"create:creative_motor[facing=north]","lab-only pump rotation; install last after isolation verified")
  put(x,2,0,"create:creative_motor[facing=south]","lab-only independent propulsion rotation")
  put(x,2,1,"create:clutch[axis=z,powered=true]","initial stop; actual lever signal check")
  put(x,2,2,"create:gearshift[axis=z,powered=false]","direction change; actual sign check")
  put(x,2,3,"create:shaft[axis=z]","sealed penetration; native leak check",True)
  put(x,2,4,"create_submarine:submarine_propeller[facing=south,reversed=false]","single independent wet propeller")
  put(x,3,1,"minecraft:lever[face=floor,facing=north,powered=true]","propulsion stop control")
  put(x,3,2,"minecraft:lever[face=floor,facing=north,powered=false]","reverse control")
  put(sign,1,2,"create:red_seat","test passenger position; actual seating not proved")
 put(-1,2,-2,"create_submarine:creative_oxygenator","test-only active submarine classification")
 put(1,2,-2,"create_submarine:command_sub[facing=south]","depth and diagnostic panel; actual UI test")
 put(-1,2,1,"create_submarine:barometer[facing=east]","independent depth display")
 return [p[k] for k in sorted(p)]
def validate(rows):
 p={tuple(v["at"]):v for v in rows};assert len(p)==len(rows)==203
 assert p=={tuple(v["at"]):v for v in fixture()}  # exact allowlist, no bypass block or extra mutation
 assert all((x,y,z) in p for x in range(-3,4) for y in range(5) for z in range(-3,4) if abs(x)==3 or abs(z)==3 or y in (0,4))
 assert all((0,y,z) not in p for y in (1,2,3) for z in range(-2,3))  # interior central 3-high aisle
 assert all((x,2,4) in p and "submarine_propeller" in p[x,2,4]["state"] for x in (-2,2))
 assert (0,2,4) not in p  # no merged propeller group
 assert all(p[x,2,1]["state"]=="create:clutch[axis=z,powered=true]" and p[x,3,1]["state"].endswith("powered=true]") for x in (-2,2))
 assert all(p[x,1,1]["state"].startswith("create_submarine:ballast_tank") for x in (-2,2))
 # Separate power feed must physically cross an initially stopped clutch.
 assert all(p[x,1,0]["state"]=="create:clutch[axis=z,powered=true]" and p[x,2,0]["state"]=="minecraft:lever[face=floor,facing=north,powered=true]" and p[x,1,1]["state"]=="create:creative_motor[facing=north]" and p[x,1,-1]["state"]=="create:cogwheel[axis=z]" for x in (-1,1))
 assert all(p[x,1,-1]["state"]=="create_submarine:pump_controller[facing=south,seized=false]" for x in (-2,2))
 assert sum(v["state"].startswith("create:creative_motor") for v in rows)==4
 return {"blocks":len(rows),"sealed_boundary_cells":170,"player_central_cells":15,"propellers":2,"tanks":2,"creative_motors":4,"pump_isolation_clutches":2,"native_verified":False}
if __name__=="__main__":
 rows=fixture();print(json.dumps({"schema":"tlc-submarine415-candidate-v0.2","scope":"isolated fictional Minecraft test lab, not ready","metrics":validate(rows),"placement_order":["dry shell and inactive machinery excluding motors","all clutch stop levers and readback","confirm actual neutral depth target and empty tanks; if cannot inspect HOLD","motors last after both stop circuits verified","actual zero pump speed and prop speed before assembly, water or flow; if any mismatch HOLD"],"placements":rows},sort_keys=True,separators=(",",":")))
