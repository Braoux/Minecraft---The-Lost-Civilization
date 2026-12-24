"""Bounded marker-only validation; no raw logs or false server claims."""
import re
MAX_LOG=8<<20
P='TLC_CREWAIR_'
LOGGER=re.compile(r'^\[[^\r\n\]]{1,100}\](?: \[[^\r\n\]]{1,240}\]){1,3}: (?:\[[^\r\n\]]{1,240}\]: )?(TLC_CREWAIR_[A-Za-z0-9_= .-]+)$')
TELEMETRY=re.compile(r'(IDLE|FILL|LIFT|HOVER|CRUISE|TRANSLATION|STOP|LANDED|ROTOR_SPIN|ROTOR_COAST) tick=(\d{1,6}) capacity=(\d{1,6}) gas=(-?\d{1,6}\.\d{2}) fill=(-?\d{1,6}\.\d{2}) lift=(-?\d{1,6}\.\d{2}) up=(-?\d{1,2}\.\d{3}) rpm_left=(-?\d{1,6}\.\d{2}) rpm_right=(-?\d{1,6}\.\d{2}) thrust_left=(-?\d{1,8}\.\d{3}) thrust_right=(-?\d{1,8}\.\d{3}) pressure=(\d{1,3}\.\d{4})')
HOVER_OBS=re.compile(r'HOVER_OBS tick=(\d{1,6}) delta_y=(-?\d{1,6}\.\d{3}) drift=(\d{1,6}\.\d{3}) vy=(-?\d{1,6}\.\d{3}) up=(-?\d{1,2}\.\d{3}) angular=(\d{1,6}\.\d{3}) gas=(\d{1,6}\.\d{2}) fill=(\d{1,6}\.\d{2}) neutral=(\d{1,6}\.\d{2}) target=(\d{1,4}) stable=(\d{1,3})')
MOTION_OBS=re.compile(r'(CRUISE_OBS|STOP_OBS|ROTOR_OBS) tick=(\d{1,6}) delta_y=(-?\d{1,6}\.\d{3}) up=(-?\d{1,2}\.\d{3}) angular=(\d{1,6}\.\d{3}) forward=(-?\d{1,6}\.\d{3}) speed=(-?\d{1,6}\.\d{3}) motor_left=(-?\d{1,6}\.\d{2}) motor_right=(-?\d{1,6}\.\d{2}) rpm_left=(-?\d{1,6}\.\d{2}) rpm_right=(-?\d{1,6}\.\d{2}) raw_left=(-?\d{1,8}\.\d{3}) raw_right=(-?\d{1,8}\.\d{3}) thrust_left=(-?\d{1,8}\.\d{3}) thrust_right=(-?\d{1,8}\.\d{3}) airflow_left=(-?\d{1,8}\.\d{3}) airflow_right=(-?\d{1,8}\.\d{3}) scale_left=(\d{1,2}\.\d{3}) scale_right=(\d{1,2}\.\d{3})')
LAND_OBS=re.compile(r'LAND_(APPROACH|SETTLE)_OBS tick=(\d{1,6}) delta_y=(-?\d{1,6}\.\d{3}) vy=(-?\d{1,6}\.\d{3}) speed=(\d{1,6}\.\d{3}) up=(-?\d{1,2}\.\d{3}) angular=(\d{1,6}\.\d{3}) gas=(\d{1,6}\.\d{2}) fill=(\d{1,6}\.\d{2}) target_y=(-?\d{1,6}\.\d{3}) contact=([01]) stable=(\d{1,3})')
HULL_FLOOR=re.compile(r'(LAND|ROTOR)_HULL_FLOOR coarse=(-?\d{1,6}\.\d{3}) occupied=(-?\d{1,6}\.\d{3})')
SIMPLE={
 'NAMESPACE_LOOPBACK_ONLY','LAND_NEAR_FLOOR stable=20','FORCED_HELD owned=1 actors=0','FORCED_RELEASED remaining=0','CONTAINER_BOUND owner=overworld exact_server=1','SETUP_MOTORS knob=16 generated=-16 count=2','SETUP_MOTORS knob=128 generated=-128 count=2','ROTORS_ASSEMBLED children=2 sails_each=12 cells_each=13 fixed=714','ROTORS_RESTORED cells=26 children=0 fixed=740','SCOPE mode=seed actors=0','SCOPE mode=cold actors=0','ASSEMBLED cells=740 parent=1 workstations=4',
 'SEED parent=1 cells=740 rotors_restored=26 actors=0','COLD parent=1 cells=740 rotors_restored=26 actors=0','PASS mode=seed','PASS mode=cold'}
CONTAINER_STAGES={'setup_container_classes','setup_container_abi','setup_container_get','setup_container_null','setup_container_type','setup_container_owner'}
CONTAINER_DIAG=re.compile(r'CONTAINER_DIAG step=('+"|".join(sorted(CONTAINER_STAGES))+r') kind=(class_missing|method_missing|access|method_type|type_cast|invocation|linkage|guard|other)')
SETUP_STAGES=CONTAINER_STAGES|{'setup_container','setup_empty','setup_preflight_actors','setup_preflight_air','setup_floor','setup_motor_type','setup_motor_facing','setup_motor_knob','setup_motor_signed','setup_area','setup_assemble','setup_identity','setup_source_clear','setup_convention'}|{f'setup_{prefix}_{kind}' for prefix in ('place','state') for kind in ('heat_control','prop_control','burner','envelope','propeller','motor','clutch','hull','workstation','sail')}|{'setup_support_heat_control','setup_support_prop_control'}
SAMPLE_STAGES={f'{phase}_{gate}' for phase in ('idle','fill','hover','cruise','stop','land','land_approach','land_settle','cold','rotor_pre','rotor_spin','rotor_coast','rotor_restore') for gate in ('body','cells','pose','hull','hull_outer','hull_floor','actors','handle','burner','balloon','clutch','motor','prop','prop_read','pressure')}|{'hover_trim','hover_timeout','cruise_trim','stop_trim','forced_acquire','forced_release','cruise_tilt','cruise_altitude','cruise_angular','cruise_rpm','cruise_raw','cruise_thrust','cruise_distance','cruise_speed','safe_journey_distance','safe_journey_speed','cruise_direction','cruise_balance','balance_com_abi','balance_com_value','balance_com_line','stop_rpm','stop_tilt','stop_altitude','stop_stationary','stop_force','land_approach_stability','land_approach_trim','land_approach_near','land_settle_stability','land_settle_contact','land_settle_final','rotor_configure','rotor_assemble','rotor_spin','rotor_spin_pose','rotor_spin_rpm','rotor_spin_thrust','rotor_stress','rotor_force_balance','rotor_coast','rotor_restore','rotor_slowdown','cruise_stress','rotor_pre','rotor_child_identity','rotor_child_owner','rotor_child_sail','rotor_child_map','rotor_stress_abi','rotor_stress_type','rotor_stress_network','rotor_stress_members','rotor_stress_values','land_approach_clearance','land_approach_speed'}
REFUSED=re.compile(r'REFUSED stage=(scope|fixture|actor|chunks|cold|setup|idle|fill|hover|cruise|stop|land|'+"|".join(sorted(SETUP_STAGES|SAMPLE_STAGES))+r') phase=(?:[0-9]|1[0-2])')
BALANCE=re.compile(r'(PRE_BALANCE|BALANCE) mass=(\d{1,6}\.\d{3}) com_x=(-?\d{1,2}\.\d{3}) com_y=(\d{1,2}\.\d{3}) com_z=(-?\d{1,2}\.\d{3}) arm=(\d{1,2}\.\d{3})')
FORCE_BALANCE=re.compile(r'FORCE_BALANCE tick=(\d{1,6}) line_x=(-?\d{1,2}\.\d{3}) arm=(\d{1,2}\.\d{3})')
STRESS=re.compile(r'ROTOR_STRESS capacity=(\d{1,9}\.\d{2}) stress=(\d{1,9}\.\d{2}) bearing=(\d{1,9}\.\d{2})')
NETWORK=re.compile(r'ROTOR_NETWORK side=(left|right) members=(\d{1,2}) sources=(\d{1,2}) exact=([01]) roles=([01])')
SOURCE_ROLE=re.compile(r'ROTOR_SOURCE side=(left|right) role=(motor|bearing|clutch) cached=([01]) generator=([01]) generated=(-?\d{1,6}\.\d{2}) capacity=(\d{1,9}\.\d{2})')
NETWORK_FINAL=re.compile(r'ROTOR_NETWORK_FINAL side=(left|right) members=3 sources=([12]) generators=1 capacity=(\d{1,9}\.\d{2}) stress=(\d{1,9}\.\d{2}) bearing=(\d{1,9}\.\d{2})')
SPEED=re.compile(r'SPEED_RESULT forward=(\d{1,3}\.\d{3}) span_ticks=160 mean=(\d{1,2}\.\d{3}) alignment=(\d{1,2}\.\d{3})')
FINAL_TRIM=re.compile(r'LAND_FINAL_TRIM tick=(\d{1,6}) clearance=(\d{1,2}\.\d{3}) vy=(-?\d{1,2}\.\d{3}) neutral=(\d{1,6}\.\d{2}) target=(\d{1,4})')
OTHER=re.compile(r'(?:MASS mass=\d{1,6}\.\d{3}|TRIM neutral_gas=\d{1,6}\.\d{3} strength=\d{1,6}\.\d{3})')

def parse(raw,rc,mode):
    if len(raw)>MAX_LOG or mode not in ('seed','cold'):return False,[]
    try:lines=raw.decode('utf-8','strict').splitlines()
    except UnicodeError:return False,[]
    marks=[];indices=[];names=[];balance_ok=True;stress_ok=True;speed_ok=True;land_ok=True;touchdown_seen=False;network_final=[];roles=[];network=[];network_values=[]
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
        elif m:=BALANCE.fullmatch(marker):name=m[1];balance_ok=balance_ok and float(m[6])<=.05
        elif m:=FORCE_BALANCE.fullmatch(marker):name='FORCE_BALANCE';balance_ok=balance_ok and float(m[3])<=.05
        elif m:=NETWORK.fullmatch(marker):name='ROTOR_NETWORK';stress_ok=stress_ok and m[2]=='3' and m[3] in ('1','2') and m[4]=='1' and m[5]=='1';network.append((m[1],int(m[3])))
        elif m:=SOURCE_ROLE.fullmatch(marker):
            name='ROTOR_SOURCE';side,role,cached,generator,gen,cap=m.groups();gen,cap=float(gen),float(cap)
            if role=='motor':stress_ok=stress_ok and cached=='1' and generator=='1' and gen in (-16,-128) and cap>0
            elif role=='bearing':stress_ok=stress_ok and generator=='0' and gen==0 and cap==0
            else:stress_ok=stress_ok and cached=='0' and generator=='0' and gen==0 and cap==0
            roles.append((side,role,int(cached),gen,cap))
        elif m:=NETWORK_FINAL.fullmatch(marker):
            name='ROTOR_NETWORK_FINAL';cap,load,bearing=map(float,m.groups()[2:]);stress_ok=stress_ok and 0<bearing<=load<=cap;network_final.append(m[1]);network_values.append((int(m[2]),cap,load,bearing))
        elif m:=STRESS.fullmatch(marker):
            name='ROTOR_STRESS';capacity,stress,bearing=map(float,m.groups());stress_ok=stress_ok and 0<bearing<=stress<=capacity and len(network_values)>=2 and all(abs(v-sum(r[j] for r in network_values[-2:]))<=.021 for j,v in enumerate((capacity,stress,bearing),1))
        elif m:=SPEED.fullmatch(marker):name='SPEED_RESULT';forward,mean,aligned=map(float,m.groups());speed_ok=speed_ok and forward>=48 and mean>=6 and .9<=aligned<=1.001 and abs(mean-forward/8)<=.001
        elif m:=FINAL_TRIM.fullmatch(marker):name='LAND_FINAL_TRIM';land_ok=land_ok and .199<=float(m[2])<=.651 and abs(float(m[3]))<=.201 and 0<int(m[5])<float(m[4])
        elif m:=LAND_OBS.fullmatch(marker):name='LAND_'+m[1]+'_OBS';touchdown_seen=touchdown_seen or (m[1]=='SETTLE' and m[11]=='1' and int(m[12])>=80)
        elif m:=HULL_FLOOR.fullmatch(marker):name=m[1]+'_HULL_FLOOR';land_ok=land_ok and float(m[3])>=-.06
        else:return False,marks
        marks.append(v);indices.append(i);names.append(name)
    if rc!=0 or not marks or not balance_ok or not stress_ok or not speed_ok or not land_ok or any(n in ('REFUSED','CONTAINER_DIAG') for n in names):return False,marks
    if mode=='cold':
        expect=['NAMESPACE_LOOPBACK_ONLY','SCOPE','FORCED_HELD','CONTAINER_BOUND','COLD','FORCED_RELEASED','PASS'];valid=[n for n in names if n!='LAND_HULL_FLOOR']==expect and names.count('LAND_HULL_FLOOR')<=1
    else:
        pattern=r'NAMESPACE_LOOPBACK_ONLY SCOPE FORCED_HELD CONTAINER_BOUND SETUP_MOTORS ASSEMBLED PRE_BALANCE ROTORS_ASSEMBLED BALANCE ROTOR_OBS ROTOR_STRESS FORCE_BALANCE ROTOR_SPIN ROTOR_COAST SETUP_MOTORS BALANCE MASS IDLE TRIM(?: FILL)+ LIFT(?: HOVER_OBS){5,} HOVER(?: CRUISE_OBS ROTOR_STRESS FORCE_BALANCE CRUISE){8,} SPEED_RESULT TRANSLATION(?: STOP_OBS){6,} STOP(?: LAND_APPROACH_OBS| LAND_FINAL_TRIM| LAND_HULL_FLOOR)+ LAND_NEAR_FLOOR(?: LAND_SETTLE_OBS| LAND_HULL_FLOOR)+ LANDED ROTORS_RESTORED SEED FORCED_RELEASED PASS'
        valid=re.fullmatch(pattern,' '.join(n for n in names if n not in ('ROTOR_HULL_FLOOR','ROTOR_NETWORK','ROTOR_NETWORK_FINAL','ROTOR_SOURCE'))) is not None and touchdown_seen and network_final==[side for _ in range(names.count('ROTOR_STRESS')) for side in ('left','right')] and len(network)==len(network_final) and len(roles)==3*len(network_final) and all(network[i]==(side,network_values[i][0]) and [(r[0],r[1]) for r in roles[3*i:3*i+3]]==[(side,'motor'),(side,'bearing'),(side,'clutch')] and roles[3*i][3]==(-16 if i<2 else -128) and roles[3*i][4]==network_values[i][1] and 1+roles[3*i+1][2]==network_values[i][0] for i,side in enumerate(network_final)) and [m for m in marks if m.startswith(P+'SETUP_MOTORS')]==[P+'SETUP_MOTORS knob=16 generated=-16 count=2',P+'SETUP_MOTORS knob=128 generated=-128 count=2']
    if not valid or marks[1]!=P+f'SCOPE mode={mode} actors=0' or marks[-1]!=P+f'PASS mode={mode}':return False,marks
    stop=[i for i in range(indices[-1]+1,len(lines)) if re.search(r'\bStopping server\b',lines[i])]
    saved=[i for i in range(stop[0]+1,len(lines)) if re.search(r'\bAll dimensions are saved\b',lines[i])] if len(stop)==1 else []
    return len(saved)==1,marks
