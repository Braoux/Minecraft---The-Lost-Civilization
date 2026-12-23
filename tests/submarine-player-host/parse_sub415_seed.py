#!/usr/bin/env python3
"""Strict #415 setup-only log verification, no native execution or raw log export."""
import re
MAX_LOG=8<<20
P="TLC_SUB415_"
ISOLATION=P+"HOST_NAMESPACE_LOOPBACK_ONLY"
MARKS=[ISOLATION,
  P+"HOST_ARMED tickets=16 players=0",
  P+"DRY_NO_MOTOR_PASS static=4117 hull=199 signs=4 pumps=2 tanks=2 target_zero=1",
  P+"DRY_MOTOR_STOP_PASS hull=203 motors=4 pump_rpm_zero=1 prop_thrust_zero=1",
  P+"ASSEMBLY_PASS cells=203 corners=1624 same_uuid=1",
  P+"WET_INSTALL_PASS water=17383 wet_ladders=32",
  P+"MAPPED_MOTORS_READY motors=4 generated_nonzero=1 network_nonzero=1 downstream_zero=1",
  P+"STATION_SETUP_ONLY_PASS samples=21 same_uuid=1 corners=1624 storage_water=17383 players=0 dive=0 player_ready=0 reset=0"]
COLD_MARKS=[ISOLATION,
  P+"COLD_ARMED tickets=16 players=0",
  P+"COLD_BODY_PASS cells=203 same_uuid=1 corners=1624 water=17383",
  P+"COLD_MOTORS_READY motors=4 generated_nonzero=1 network_nonzero=1 downstream_zero=1",
  P+"COLD_PASS samples=21 same_uuid=1 corners=1624 storage_water=17383 players=0 dive=0 player_ready=0 reset=0"]
LOGGER=re.compile(r"^\[[^\r\n\]]{1,100}\](?: \[[^\r\n\]]{1,240}\]){1,3}: (?:\[[^\r\n\]]{1,240}\]: )?(TLC_SUB415_[A-Za-z0-9_= -]+)$")
PLAYER=re.compile(r"joined the game|logged in with entity id",re.I)
STOP=re.compile(r"\bStopping server\b")
SAVE=re.compile(r"\bAll dimensions are saved\b")
REFUSED={"host_guard","chunk_wait","dry_preflight","dry_install","dry_static_write","dry_static_shape","dry_sign_write","dry_hull_write","dry_hull_shape","dry_panel_setup","dry_neighbor_notify","dry_no_motor","dry_motor_install","dry_motor_stop","assembly","wet_install","wet_motor_warm","wet_observation","cold_chunk_wait","cold_geometry","cold_motor_warm","cold_observation"}
FAMILIES={"none","stone","stone_bricks","wall","ladder","sign","iron","glass","door","lever","pipe","cog","clutch","gearshift","shaft","seat","motor","vent","pump","tank","prop","panel","oxygenator","barometer","water","other"}
OPS={"phase","pre_air","set","readback","canonical","notify","sign_be","sign_text","source_readback","motor_absent","fixed_readback","sign_readback","reset_absent","panel_author_target","pump_be","tank_be","pump_zero","tank_zero","tank_capacity","cog_zero","clutch_powered","lever_powered","prop_zero","shaft_zero","motor_rpm","motor_generated","motor_network","motor_network_warm","panel_target","panel_command","panel_rate","ring_air","ring_water","ring_lava","ring_other","ring_be","reset_air","reset_water","reset_lava","reset_other","reset_be","cold_wall_shape","cold_water_read","cold_water_air","cold_water_lava","cold_water_other","cold_source_water","cold_source_aircell_air","cold_source_aircell_water","cold_source_aircell_other","cold_source_aircell_lava","cold_source_aircell_be","mapped_identity","mapped_pose","mapped_cell","mapped_corner","mapped_count","storage_water_read","storage_water_air","storage_water_lava","storage_water_other","storage_water_projection","storage_water_sealed_identity","storage_water_count","cold_source_storage_air"}
def parse(raw,rc,cold=False):
    expected=COLD_MARKS if cold else MARKS
    if len(raw)>MAX_LOG:return False,"LOG_LIMIT",0
    try:lines=raw.decode("utf-8","strict").splitlines()
    except UnicodeError:return False,"LOG_ENCODING",0
    if any(PLAYER.search(l) for l in lines):return False,"PLAYER_INTERFERENCE",0
    seen=[];indices=[]
    for i,line in enumerate(lines):
        if line.startswith(P):mark=line
        elif m:=LOGGER.fullmatch(line):mark=m.group(1)
        elif P in line:return False,"MALFORMED_MARKER",len(seen)
        else:continue
        seen.append(mark);indices.append(i)
    count=0
    for a,b in zip(seen,expected):
        if a!=b:break
        count+=1
    if len(seen)==count+1 and seen[-1].startswith(P+"STATION_REFUSED stage="):
        m=re.fullmatch(P+r"STATION_REFUSED stage=([a-z_]+)(?: family=([a-z_]+) op=([a-z_]+) completed=(0|[1-9][0-9]{0,4}))?",seen[-1])
        if m and m[1] in REFUSED:
            if m[2] is None:return False,"REFUSED_"+m[1],count
            if m[2] in FAMILIES and m[3] in OPS and int(m[4])<=20000:
                return False,"REFUSED_"+m[1]+"_"+m[2]+"_"+m[3]+"_n"+m[4],count
    if rc!=0:return False,"NATIVE_EXIT",count
    if seen!=expected:return False,"STAGE_SEQUENCE",count
    stop=[i for i in range(indices[-1]+1,len(lines)) if STOP.search(lines[i])]
    if len(stop)!=1:return False,"STOP_COUNT",count
    saved=[i for i in range(stop[0]+1,len(lines)) if SAVE.search(lines[i])]
    if len(saved)!=1:return False,"SAVE_COUNT_OR_ORDER",count
    return True,"PASS",count
