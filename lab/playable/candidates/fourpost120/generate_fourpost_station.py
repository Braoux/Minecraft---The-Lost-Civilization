#!/usr/bin/env python3
"""Original #190 material exercise, standalone station candidate. No automatic activation."""
import hashlib,io,json,zipfile
from pathlib import Path
import argparse
ORIGIN=(20,-61,0)
NS="tlc_fourpost_lab"
def xyz(p):return " ".join(str(a+b) for a,b in zip(ORIGIN,p))
def b(x):return "minecraft:"+x
AIR=b("air"); STONE=b("stone")
# Exact old #190 exercise positions, independent seats outside the tested rays.
SW=(5,1,1); LINE=(5,1,2); GAP=(5,1,3); PIST=(5,1,4); REST=(5,1,5); SCREEN=(5,1,6)
A=[(1,1,4),(1,1,3),(1,1,2),(1,1,1),(1,1,0),(2,1,0),(3,1,0)]
B=[(1,1,4),(1,1,5),(1,1,6),(2,1,6),(3,1,6)]
RES=(0,1,8); SAMPLE=(2,1,8); KEEP=(4,1,8)
RESET_BUTTON=(13,1,10)
SLOTS={RES:(0,"redstone"),SAMPLE:(0,"paper"),KEEP:(1,"dirt")}
SEATS=[(x,1,10) for x in (0,3,6,9)]
SIGNS={
 (0,1,11):["PILOTAGE","Levier au nord","Observe l ecran","Coupe avant retour"],
 (3,1,11):["SYSTEMES","Prends la poudre","Pose dans le trou","Recupere-la apres"],
 (6,1,11):["NAVIGATION","Repere A ou B","Retour chemin libre","B peut etre masque"],
 (9,1,11):["OPERATIONS","Choisis ou refuse","Papier vers constat","Retourne pour reset"],
 (12,1,10):["REMISE EN ETAT","Poudre et papier","Levier eteint","Puis clic bouton"],
 (0,1,9):["RESERVE","Une poudre","Slot du debut","Ne rien ajouter"],
 (2,1,9):["ECHANTILLON","Une feuille","Slot du debut","Retour ici"],
 (4,1,9):["CONSTAT","Papier slot 1","Terre slot 2","Terre intouchable"],
 (3,1,0):["APPROCHE A","Visible a droite","",""],
 (3,1,6):["APPROCHE B","Regarde a droite","",""],
}
# Preserve old actual ray endpoints: route end cells themselves remain air.
SIGNS.pop((3,1,0));SIGNS.pop((3,1,6))
SIGNS[(2,1,10)]=["A BLANC","B NOIR","Deux approches","Choisir librement"]
STATES={
 SW:b("lever[face=floor,facing=north,powered=false]"),
 RESET_BUTTON:b("stone_button[face=floor,facing=north,powered=false]"),
 LINE:b("redstone_wire"),PIST:b("sticky_piston[facing=south,extended=false]"),
 REST:STONE,(9,1,0):b("white_wool"),(9,1,6):b("black_wool"),(9,1,4):b("bricks"),
 **{p:b("barrel[facing=up,open=false]") for p in SLOTS},
 **{p:"create:white_seat" for p in SEATS},
 **{p:b("oak_sign[rotation=0,waterlogged=false]") for p in SIGNS},
}
def sign(lines):
    assert len(lines)==4 and all(len(x)<=23 for x in lines)
    # SNBT single-quoted strings hold JSON chat text; no apostrophe/escape characters allowed.
    msgs=[json.dumps({"text":s},ensure_ascii=True,separators=(",",":")) for s in lines]
    assert all("'" not in t and "\\" not in t for t in msgs)
    return "{front_text:{messages:["+ ",".join("'"+t+"'" for t in msgs)+"]}}"
def stop_unless(test):return "execute unless "+test+" run return fail"
def stop_if(test):return "execute if "+test+" run return fail"
def item_nbt(slot,item):return '{Slot:'+str(slot)+'b,id:"'+b(item)+'",count:1}'
def storage(k):return "storage "+NS+":state "+k
def loaded():
    return [stop_unless("dimension minecraft:overworld")]+[stop_unless("loaded "+xyz((x,1,z))) for x,z in [(0,0),(14,0),(0,12),(14,12)]]
def preflight():
    # Entire untouched sky footprint must be air before the one-shot dry floor.
    out=loaded()
    out += [stop_unless("block "+xyz((x,0,z))+" "+AIR) for x in range(15) for z in range(13)]
    out += [stop_unless("block "+xyz((x,y,z))+" "+AIR) for x in range(15) for z in range(13) for y in range(1,5)]
    out += [stop_if("entity @a"),stop_if("entity @e[x=20,y=-61,z=0,dx=14,dy=5,dz=12,limit=1]")]
    return out
def inventory_checks():
    out=[]
    for p,(slot,item) in SLOTS.items():
        w=xyz(p)
        out += [stop_if("data block "+w+" LootTable"),
                stop_unless("data block "+w+" Items["+item_nbt(slot,item)+"]"),
                stop_if("data block "+w+" Items[1]"),
                stop_if("data block "+w+" Items[0].components")]
    return out
def installed_checks():
    # Read-only reset affirmation. No mutation if the user has not returned the exact issued objects.
    out=loaded()+[stop_unless("block "+xyz((x,0,z))+" "+STONE) for x in range(15) for z in range(13)]
    out += [stop_unless("block "+xyz((x,y,z))+" "+(b("redstone_wire[power=0]") if (x,y,z)==LINE else b("stone_button[face=floor,facing=north]") if (x,y,z)==RESET_BUTTON else STATES.get((x,y,z),AIR)))
            for x in range(15) for z in range(13) for y in range(1,5)]
    out += inventory_checks()
    return out
def generate():
    install=[stop_if("data "+storage("phase"))]+preflight()+["data modify "+storage("phase")+' set value "pending"']
    for x in range(15):
        for z in range(13):
            w=xyz((x,0,z));install+=["setblock "+w+" "+STONE+" keep",stop_unless("block "+w+" "+STONE)]
    for p,s in sorted(STATES.items()):
        nbt=sign(SIGNS[p]) if p in SIGNS else ""
        install += ["setblock "+xyz(p)+" "+s+nbt+" keep",stop_unless("block "+xyz(p)+" "+s)]
    for p,(slot,item) in SLOTS.items():
        install += ["item replace block "+xyz(p)+" container."+str(slot)+" with "+b(item)+" 1"]
    install += installed_checks()+["data modify "+storage("phase")+' set value "installed"',"say TLC_FOURPOST_STATION_SEED_PASS","return 1"]
    reset=[stop_unless('data storage '+NS+':state {phase:"installed"}')]+installed_checks()+["return 1"]
    button=xyz(RESET_BUTTON);near="@a[x=33,y=-60,z=10,distance=..5,gamemode=survival]"
    exact=b("stone_button[face=floor,facing=north,powered=true]")
    # Informational feedback only. The first rising button state is handled
    # once; a dropped/held signal never modifies blocks/items or grants credit.
    tick=[stop_unless('data storage '+NS+':state {phase:"installed"}')]+loaded()+[
        "execute unless block "+button+" "+exact+" run data remove "+storage("pressed"),
        "execute unless block "+button+" "+exact+" run return 0",
        "execute if data "+storage("pressed")+" run return 0",
        "data modify "+storage("pressed")+" set value 1b",
        "execute unless entity "+near+" run return 0",
        "execute if function "+NS+":check_reset run tellraw "+near+" "+json.dumps({"text":"Reset confirme : le banc est revenu au depart.","color":"green"},separators=(",",":")),
        "execute unless function "+NS+":check_reset run tellraw "+near+" "+json.dumps({"text":"Reset incomplet : eteindre, remettre la poudre et la feuille, conserver la terre.","color":"yellow"},separators=(",",":")),
        "return 1"]
    entries={"pack.mcmeta":json.dumps({"pack":{"pack_format":48,"description":"TLC four-post original practice candidate"}},sort_keys=True,separators=(",",":"))+"\n",
        "data/"+NS+"/function/install.mcfunction":"\n".join(install)+"\n",
        "data/"+NS+"/function/check_reset.mcfunction":"\n".join(reset)+"\n",
        "data/"+NS+"/function/reset_feedback.mcfunction":"\n".join(tick)+"\n",
        "data/minecraft/tags/function/tick.json":json.dumps({"values":[NS+":reset_feedback"]},sort_keys=True,separators=(",",":"))+"\n"}
    return {k:v.encode() for k,v in entries.items()}
def archive(entries):
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,"w") as z:
        for name,raw in sorted(entries.items()):
            i=zipfile.ZipInfo(name);i.create_system=3;i.external_attr=0o600<<16;z.writestr(i,raw)
    return buf.getvalue()
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path);a=p.parse_args()
    raw=archive(generate())
    if a.out:
        with a.out.open("xb") as f:f.write(raw)
    print(hashlib.sha256(raw).hexdigest(),len(raw))
