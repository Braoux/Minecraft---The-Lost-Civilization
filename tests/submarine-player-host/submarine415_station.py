"""#415 isolated near-origin *station layout*, source only; never writes game blocks.
Exact hull source remains the reviewed 203-block #420 candidate.
"""
import hashlib,json
from pathlib import Path
CANDIDATE_SCHEMA="tlc-submarine415-candidate-v0.2"
HULL_PIN="cf2cc88ecfe2386d1225b23a0282a5bd9ddaa1f217d57413429abd9b0ebd0e63"
BASE_Y=-48
HULL=(0,16,-10)
ZONE=range(-17,18)
def point(x,y,z):
    return [x,BASE_Y+y,z]
def box(a,b,state,role):
    return {"min":point(*a),"max":point(*b),"state":state,"role":role}
def build(hull):
    if hashlib.sha256(json.dumps(hull,sort_keys=True,separators=(",",":")).encode()).hexdigest()!=HULL_PIN or hull.get("schema")!=CANDIDATE_SCHEMA or hull.get("metrics",{}).get("blocks")!=203:
        raise ValueError("unexpected hull reference")
    # Dry station shell and hub. All ranges inclusive; apply in listed order.
    static=[
      box((-17,0,-17),(17,0,17),"minecraft:stone","basin floor"),
      box((-17,1,-17),(-17,16,17),"minecraft:stone","west retaining wall"),
      box((17,1,-17),(17,16,17),"minecraft:stone","east retaining wall"),
      box((-16,1,-17),(16,16,-17),"minecraft:stone","north retaining wall and dock threshold"),
      box((-16,1,17),(16,16,17),"minecraft:stone","south retaining wall"),
      box((-4,16,-23),(4,16,-18),"minecraft:stone_bricks","boarding dock"),
      box((-1,16,-17),(1,16,-14),"minecraft:stone_bricks","walkway to hatch, exact landing alignment unverified"),
      box((-6,16,-31),(6,16,-24),"minecraft:stone_bricks","hub and real dry return"),
      box((-1,16,-24),(1,16,-23),"minecraft:stone_bricks","dock to hub path"),
      box((-17,17,-16),(-17,17,16),"minecraft:stone_brick_wall","west rim"),
      box((17,17,-16),(17,17,16),"minecraft:stone_brick_wall","east rim"),
      box((-16,17,17),(16,17,17),"minecraft:stone_brick_wall","south rim"),
      box((-16,17,-17),(-2,17,-17),"minecraft:stone_brick_wall","north rim west"),
      box((2,17,-17),(16,17,-17),"minecraft:stone_brick_wall","north rim east"),
    ]
    # Install solid backing BEFORE ladders, not a wall hitbox.
    static += [box((-17,17,0),(-17,17,0),"minecraft:stone","west ladder support"),
               box((17,17,0),(17,17,0),"minecraft:stone","east ladder support"),
               box((-16,1,0),(-16,17,0),"minecraft:ladder[facing=east,waterlogged=false]","west emergency access candidate"),
               box((16,1,0),(16,17,0),"minecraft:ladder[facing=west,waterlogged=false]","east emergency access candidate")]
    # Independent escape destination outside water and connected dry shore.
    static += [box((-22,16,-17),(-18,16,17),"minecraft:stone_bricks","west shore escape walkway"),
               box((18,16,-17),(22,16,17),"minecraft:stone_bricks","east shore escape walkway"),
               box((-22,16,-18),(-5,16,-18),"minecraft:stone_bricks","west return to dock"),
               box((5,16,-18),(22,16,-18),"minecraft:stone_bricks","east return to dock")]
    # No fluid is placed until native assembly and access gates.
    # Water pose only after the dry vessel is assembled and source positions clear.
    # Per-cell exclusion means no wall, walkway or ladder is overwritten by fluid.
    wet={"min":point(-16,1,-16),"max":point(16,16,16),"state":"minecraft:water[level=0]",
         "exclude_occupied_static":True,"waterlog_ladders_only_after_support_readback":True}
    placements=[{"at":point(HULL[0]+x,HULL[1]+y,HULL[2]+z),"state":row["state"],"role":row["role"]}
                for row in hull["placements"] for x,y,z in [row["at"]]]
    # These are board texts for an external sign supplier (vanilla blocks need exact native BE write).
    # Inert data; a sign cannot authorize or implement reset.
    signs=[
      {"at":point(-3,17,-27),"lines":["TLC / SOUS-MARIN","Profil LAB","Candidat LAB","Quai ->"]},
      {"at":point(-3,17,-20),"lines":["QUAI","Montez à sec","Fermez la porte","Arrêt initial"]},
      {"at":point(3,17,-20),"lines":["Écran : cible","Cible limitée","Leviers pompes","Propuls. arrêt"]},
      {"at":point(3,17,-27),"lines":["RETOUR / RESET","Sortie à sec","Reset : attente","Pas en plongée"]},
    ]
    return {"schema":"tlc-submarine415-station-v0.1","status":"source-only; no native, no player",
      "base_y":BASE_Y,"hull_source_at":point(*HULL),"static":static,"hull":placements,"water_phase":wet,
      "signs":signs,"hub_spawn":point(0,17,-28),"dock_foot":point(0,17,-14),
      "return_mode":"walk existing dry route, no teleport",
      "reset_mode":"future authenticated hub request, fresh lab save generation on stopped isolated server; no player inventory or old save overwritten",
      "reset_request":{"at":point(4,17,-28),"button_state":"minecraft:stone_button[face=floor,facing=north,powered=false]",
          "support":point(4,16,-28),"activated":False,
          "requires":"actual qualified player host reset receipt and launcher generation switch; inert until then"},
      "constraints":{"near_origin_max_abs_xz":128,"dry_setup":True,"water_only_after_safe_assembly":True,
      "maximum_player_trial_depth_from_surface":4,"maximum_initial_horizontal_trial_displacement":4,
      "automatic_player_access":False,"actual_dock_alignment_required":True,"no_gameplay_claim":True}}
def validate(plan):
    def cells(b):
        a,b=b["min"],b["max"]
        return ((x,y,z) for x in range(a[0],b[0]+1) for y in range(a[1],b[1]+1) for z in range(a[2],b[2]+1))
    stat={}
    for b in plan["static"]:
        for p in cells(b):stat[p]=b["state"]
    body={tuple(b["at"]) for b in plan["hull"]}
    signs={tuple(b["at"]) for b in plan["signs"]}
    reset=tuple(plan["reset_request"]["at"]);support=tuple(plan["reset_request"]["support"])
    if reset in stat or reset in body or reset in signs or stat.get(support)!="minecraft:stone_bricks":raise ValueError("reset station geometry")
    if len(body)!=203 or body.intersection(stat) or signs.intersection(stat) or signs.intersection(body):
        raise ValueError("overlapping source fixture")
    wet=set(cells(plan["water_phase"]))-set(stat)
    if len(wet)<16000 or len(wet)>18000 or len(signs)!=4:raise ValueError("water or signs count")
    for p in (plan["hub_spawn"],plan["dock_foot"],*[s["at"] for s in plan["signs"]]):
        x,y,z=p
        if stat.get((x,y-1,z))!="minecraft:stone_bricks":raise ValueError("unsupported route/sign")
        if (x,y,z) in stat or (x,y+1,z) in stat:raise ValueError("blocked route/sign")
    if any(max(abs(x),abs(z))>128 for x,y,z in set(stat)|body|wet|signs|{reset}):raise ValueError("not near origin")
    for y in range(BASE_Y+1,BASE_Y+17):
        for x in (-17,17):
            for z in range(-17,18):
                if (x,y,z) not in stat:raise ValueError("open retaining wall")
        for z in (-17,17):
            for x in range(-17,18):
                if (x,y,z) not in stat:raise ValueError("open retaining wall")
    return {"static":len(stat),"wet":len(wet),"source_hull":len(body),"signs":len(signs),"verified":"geometry only"}
if __name__=="__main__":
    raw=Path(__file__).with_name("submarine415-candidate.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=HULL_PIN:raise ValueError("hull input hash mismatch")
    hull=json.loads(raw)
    plan=build(hull);plan["metrics"]=validate(plan)
    print(json.dumps(plan,sort_keys=True,separators=(",",":")))
