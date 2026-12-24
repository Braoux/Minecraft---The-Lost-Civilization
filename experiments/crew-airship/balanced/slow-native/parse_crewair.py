"""Bounded marker-only validation; no raw logs or false server claims."""
import re
MAX_LOG=8<<20
P='TLC_CREWAIR_'
LOGGER=re.compile(r'^\[[^\r\n\]]{1,100}\](?: \[[^\r\n\]]{1,240}\]){1,3}: (?:\[[^\r\n\]]{1,240}\]: )?(TLC_CREWAIR_[A-Za-z0-9_= .-]+)$')
TELEMETRY=re.compile(r'(IDLE|FILL|LIFT|HOVER|CRUISE|SAFE_JOURNEY|STOP|LANDED) tick=(\d{1,6}) capacity=(\d{1,6}) gas=(-?\d{1,6}\.\d{2}) fill=(-?\d{1,6}\.\d{2}) lift=(-?\d{1,6}\.\d{2}) up=(-?\d{1,2}\.\d{3}) rpm_left=(-?\d{1,6}\.\d{2}) rpm_right=(-?\d{1,6}\.\d{2}) thrust_left=(-?\d{1,8}\.\d{3}) thrust_right=(-?\d{1,8}\.\d{3}) pressure=(\d{1,3}\.\d{4})')
HOVER_OBS=re.compile(r'HOVER_OBS tick=(\d{1,6}) delta_y=(-?\d{1,6}\.\d{3}) drift=(\d{1,6}\.\d{3}) vy=(-?\d{1,6}\.\d{3}) up=(-?\d{1,2}\.\d{3}) angular=(\d{1,6}\.\d{3}) gas=(\d{1,6}\.\d{2}) fill=(\d{1,6}\.\d{2}) neutral=(\d{1,6}\.\d{2}) target=(\d{1,4}) stable=(\d{1,3})')
MOTION_OBS=re.compile(r'(CRUISE_OBS|STOP_OBS) tick=(\d{1,6}) delta_y=(-?\d{1,6}\.\d{3}) up=(-?\d{1,2}\.\d{3}) angular=(\d{1,6}\.\d{3}) forward=(-?\d{1,6}\.\d{3}) speed=(-?\d{1,6}\.\d{3}) motor_left=(-?\d{1,6}\.\d{2}) motor_right=(-?\d{1,6}\.\d{2}) rpm_left=(-?\d{1,6}\.\d{2}) rpm_right=(-?\d{1,6}\.\d{2}) raw_left=(-?\d{1,8}\.\d{3}) raw_right=(-?\d{1,8}\.\d{3}) thrust_left=(-?\d{1,8}\.\d{3}) thrust_right=(-?\d{1,8}\.\d{3}) airflow_left=(-?\d{1,8}\.\d{3}) airflow_right=(-?\d{1,8}\.\d{3}) scale_left=(\d{1,2}\.\d{3}) scale_right=(\d{1,2}\.\d{3})')
LAND_OBS=re.compile(r'LAND_(APPROACH|SETTLE)_OBS tick=(\d{1,6}) delta_y=(-?\d{1,6}\.\d{3}) vy=(-?\d{1,6}\.\d{3}) speed=(\d{1,6}\.\d{3}) up=(-?\d{1,2}\.\d{3}) angular=(\d{1,6}\.\d{3}) gas=(\d{1,6}\.\d{2}) fill=(\d{1,6}\.\d{2}) target_y=(-?\d{1,6}\.\d{3}) contact=([01]) stable=(\d{1,3})')
LAND_HULL=re.compile(r'LAND_HULL_FLOOR coarse=(-?\d{1,6}\.\d{3}) occupied=(-?\d{1,6}\.\d{3})')
FINAL_TRIM=re.compile(r'LAND_FINAL_TRIM tick=(\d{1,6}) clearance=(\d{1,2}\.\d{3}) vy=(-?\d{1,2}\.\d{3}) neutral=(\d{1,6}\.\d{2}) target=(\d{1,4})')
SIMPLE={
 'NAMESPACE_LOOPBACK_ONLY','LAND_NEAR_FLOOR stable=20','FORCED_HELD owned=1 actors=0','FORCED_RELEASED remaining=0','CONTAINER_BOUND owner=overworld exact_server=1','SETUP_MOTORS knob=256 generated=-256 count=2','SCOPE mode=seed actors=0','SCOPE mode=cold actors=0','ASSEMBLED cells=687 parent=1 workstations=4',
 'SEED parent=1 cells=687 actors=0 speed_requirement_open=6.0','COLD parent=1 cells=687 actors=0 speed_requirement_open=6.0','PASS mode=seed','PASS mode=cold'}
CONTAINER_STAGES={'setup_container_classes','setup_container_abi','setup_container_get','setup_container_null','setup_container_type','setup_container_owner'}
CONTAINER_DIAG=re.compile(r'CONTAINER_DIAG step=('+"|".join(sorted(CONTAINER_STAGES))+r') kind=(class_missing|method_missing|access|method_type|type_cast|invocation|linkage|guard|other)')
SETUP_STAGES=CONTAINER_STAGES|{'setup_container','setup_empty','setup_preflight_actors','setup_preflight_air','setup_floor','setup_motor_type','setup_motor_facing','setup_motor_knob','setup_motor_signed','setup_area','setup_assemble','setup_identity','setup_source_clear','setup_convention'}|{f'setup_{prefix}_{kind}' for prefix in ('place','state') for kind in ('heat_control','prop_control','burner','envelope','propeller','motor','clutch','hull','workstation')}|{'setup_support_heat_control','setup_support_prop_control'}
SAMPLE_STAGES={f'{phase}_{gate}' for phase in ('idle','fill','hover','cruise','stop','land','land_approach','land_settle','cold') for gate in ('body','cells','pose','hull','hull_outer','hull_floor','actors','handle','burner','balloon','clutch','motor','prop','prop_read','pressure')}|{'hover_trim','hover_timeout','cruise_trim','stop_trim','forced_acquire','forced_release','cruise_tilt','cruise_altitude','cruise_angular','cruise_rpm','cruise_raw','cruise_thrust','cruise_distance','cruise_speed','safe_journey_distance','safe_journey_speed','cruise_direction','cruise_balance','balance_com_abi','balance_com_value','balance_com_line','stop_rpm','stop_tilt','stop_altitude','stop_stationary','stop_force','land_approach_stability','land_approach_clearance','land_approach_speed','land_approach_trim','land_approach_near','land_settle_stability','land_settle_contact','land_settle_final'}
REFUSED=re.compile(r'REFUSED stage=(scope|fixture|actor|chunks|cold|setup|idle|fill|hover|cruise|stop|land|'+"|".join(sorted(SETUP_STAGES|SAMPLE_STAGES))+r') phase=[0-7]')
BALANCE=re.compile(r'BALANCE mass=(\d{1,6}\.\d{3}) com_x=(-?\d{1,2}\.\d{3}) com_y=(\d{1,2}\.\d{3}) com_z=(-?\d{1,2}\.\d{3}) arm=(\d{1,2}\.\d{3})')
FORCE_BALANCE=re.compile(r'FORCE_BALANCE tick=(\d{1,6}) line_x=(-?\d{1,2}\.\d{3}) arm=(\d{1,2}\.\d{3})')
JOURNEY=re.compile(r'SAFE_JOURNEY_RESULT forward=(\d{1,2}\.\d{3}) span_ticks=160 mean=(\d{1,2}\.\d{3}) alignment=(\d{1,2}\.\d{3}) speed_requirement_open=6\.0')
OTHER=re.compile(r'(?:MASS mass=\d{1,6}\.\d{3}|TRIM neutral_gas=\d{1,6}\.\d{3} strength=\d{1,6}\.\d{3})')

def parse(raw,rc,mode):
    if len(raw)>MAX_LOG or mode not in ('seed','cold'):return False,[]
    try:lines=raw.decode('utf-8','strict').splitlines()
    except UnicodeError:return False,[]
    marks=[];indices=[];names=[];balance_ok=True;journey_ok=True;land_ok=True;touchdown_seen=False
    for i,line in enumerate(lines):
        if re.search('joined the game|logged in with entity id',line,re.I):return False,marks
        if line.startswith(P):v=line
        elif m:=LOGGER.fullmatch(line):v=m[1]
        elif P in line:return False,marks
        else:continue
        marker=v[len(P):]
        if marker in SIMPLE or REFUSED.fullmatch(marker) or OTHER.fullmatch(marker) or CONTAINER_DIAG.fullmatch(marker):name=marker.split()[0]
        elif m:=TELEMETRY.fullmatch(marker):name=m[1]
        elif HOVER_OBS.fullmatch(marker):name='HOVER_OBS'
        elif m:=MOTION_OBS.fullmatch(marker):name=m[1]
        elif m:=BALANCE.fullmatch(marker):name='BALANCE';balance_ok=balance_ok and float(m[5])<=.5
        elif m:=FORCE_BALANCE.fullmatch(marker):name='FORCE_BALANCE';balance_ok=balance_ok and float(m[3])<=.5
        elif m:=JOURNEY.fullmatch(marker):name='SAFE_JOURNEY_RESULT';forward,mean,aligned=map(float,m.groups());journey_ok=journey_ok and 16<=forward<=32 and 2<=mean<=4 and .9<=aligned<=1.001 and abs(mean-forward/8)<=.001
        elif m:=LAND_OBS.fullmatch(marker):name='LAND_'+m[1]+'_OBS';touchdown_seen=touchdown_seen or (m[1]=='SETTLE' and m[11]=='1' and int(m[12])>=80)
        elif m:=LAND_HULL.fullmatch(marker):name='LAND_HULL_FLOOR';land_ok=land_ok and float(m[2])>=-.06
        elif m:=FINAL_TRIM.fullmatch(marker):name='LAND_FINAL_TRIM';land_ok=land_ok and .199<=float(m[2])<=.651 and abs(float(m[3]))<=.201 and 0<int(m[5])<float(m[4])
        else:return False,marks
        marks.append(v);indices.append(i);names.append(name)
    if rc!=0 or not marks or not balance_ok or not journey_ok or not land_ok or any(n in ('REFUSED','CONTAINER_DIAG') for n in names):return False,marks
    if mode=='cold':
        expect=['NAMESPACE_LOOPBACK_ONLY','SCOPE','FORCED_HELD','CONTAINER_BOUND','COLD','FORCED_RELEASED','PASS'];valid=[n for n in names if n!='LAND_HULL_FLOOR']==expect and names.count('LAND_HULL_FLOOR')<=1
    else:
        pattern=r'NAMESPACE_LOOPBACK_ONLY SCOPE FORCED_HELD CONTAINER_BOUND SETUP_MOTORS ASSEMBLED BALANCE MASS IDLE TRIM(?: FILL)+ LIFT(?: HOVER_OBS){5,} HOVER(?: CRUISE_OBS FORCE_BALANCE CRUISE){8,} SAFE_JOURNEY_RESULT SAFE_JOURNEY(?: STOP_OBS){6,} STOP(?: LAND_APPROACH_OBS| LAND_FINAL_TRIM| LAND_HULL_FLOOR)+ LAND_NEAR_FLOOR(?: LAND_SETTLE_OBS| LAND_HULL_FLOOR)+ LANDED SEED FORCED_RELEASED PASS'
        valid=re.fullmatch(pattern,' '.join(names)) is not None and touchdown_seen
    if not valid or marks[1]!=P+f'SCOPE mode={mode} actors=0' or marks[-1]!=P+f'PASS mode={mode}':return False,marks
    stop=[i for i in range(indices[-1]+1,len(lines)) if re.search(r'\bStopping server\b',lines[i])]
    saved=[i for i in range(stop[0]+1,len(lines)) if re.search(r'\bAll dimensions are saved\b',lines[i])] if len(stop)==1 else []
    return len(saved)==1,marks
