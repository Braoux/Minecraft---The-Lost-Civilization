"""Bounded marker-only validation; raw logs and private gas values never leave runner."""
import re
MAX_LOG=8<<20
P='TLC_HABITAT_'
LOGGER=re.compile(r'^\[[^\r\n\]]{1,100}\](?: \[[^\r\n\]]{1,240}\]){1,3}: (?:\[[^\r\n\]]{1,240}\]: )?(TLC_HABITAT_[A-Za-z0-9_= .-]+)$')
REFUSED=re.compile(r'REFUSED stage=(scope|world|fixture|cold_atmosphere|oxygen_fill|co2_breathing|scrubber_power|seed_seal)')
N=P+'NAMESPACE_LOOPBACK_ONLY'
SEED=P+'SEED_PASS two_sealed_rooms=1 native_o2=1 native_co2=1 powered_scrubber=1 scrub_removal_unproven=1 actors=0'
COLD=P+'COLD_PASS rooms=2 gas_restored=1 machines_powered=3 actors=0'

def parse(raw,rc,mode):
    if len(raw)>MAX_LOG or mode not in ('seed','cold'):return False,[]
    try:lines=raw.decode('utf-8','strict').splitlines()
    except UnicodeError:return False,[]
    marks=[];indices=[]
    expect=[N,P+f'SCOPE mode={mode} players=0',SEED if mode=='seed' else COLD]
    for i,line in enumerate(lines):
        if re.search('joined the game|logged in with entity id',line,re.I):return False,[]
        if line.startswith(P):v=line
        elif m:=LOGGER.fullmatch(line):v=m[1]
        elif P in line:return False,[]
        else:continue
        if v not in expect and not REFUSED.fullmatch(v[len(P):]):return False,[]
        marks.append(v);indices.append(i)
    if rc!=0 or marks!=expect:return False,marks
    stop=[i for i in range(indices[-1]+1,len(lines)) if re.search(r'\bStopping server\b',lines[i])]
    saved=[i for i in range(stop[0]+1,len(lines)) if re.search(r'\bAll dimensions are saved\b',lines[i])] if len(stop)==1 else []
    return len(saved)==1,marks
