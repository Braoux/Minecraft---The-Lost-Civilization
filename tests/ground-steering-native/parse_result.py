"""Strict, bounded parser; outputs only native diagnostic classifications.
Synthetic unit tests are not server evidence. No raw UUIDs or coordinates."""
import math,re
STAGES=('oldp','oldn','old0','newp','newn','new0')
DONE='TLC_GROUND_STEERING_DONE body=1 rows=18 blocks=53 orientation_changes=2 actors=0 fuel=0 motion_claim=0'
MAX_LOG=16<<20
HEX=r'-?0x[0-9a-f]+\.[0-9a-f]+p[+-]?\d{1,3}'
V2=r'-?\d{1,2},-?\d{1,2}'
V4=V2+','+V2
ROW=re.compile(r'TLC_GROUND_STEERING_ROW stage=(oldp|oldn|old0|newp|newn|new0) sample=([0-2]) limit=(\d{2,3}) target=('+HEX+r') angle=('+HEX+r') analog=('+V2+r') comparator=('+V2+r') tx=('+V2+r') rx=('+V4+r') native=('+V2+r') cached=('+V2+r') brakes=(15,15,15,15)$')
def parse(raw,code):
    if code!=0 or not isinstance(raw,bytes) or len(raw)>MAX_LOG:return 'refused'
    rows=[];done=0
    for line in raw.decode('utf-8','replace').splitlines():
        p=line.find('TLC_GROUND_STEERING_')
        if p<0:continue
        mark=line[p:]
        if mark==DONE:
            if len(rows)!=18: return 'refused'
            done+=1;continue
        m=ROW.fullmatch(mark)
        if not m or done:return 'refused'
        g=m.groups()
        try:
            target,angle=float.fromhex(g[3]),float.fromhex(g[4])
            arrays=[tuple(map(int,t.split(','))) for t in g[5:]]
        except (ValueError,OverflowError):return 'refused'
        if not all(map(math.isfinite,(target,angle))) or not 45<=int(g[2])<=360:return 'refused'
        if any(not 0<=v<=15 for a in arrays[:4] for v in a):return 'refused'
        if any(not -15<=v<=15 for a in arrays[4:6] for v in a):return 'refused'
        rows.append((g[0],int(g[1]),int(g[2]),target,angle,*arrays))
    if done!=1 or len(rows)!=18:return 'refused'
    if [(r[0],r[1]) for r in rows]!=[(s,i) for s in STAGES for i in range(3)]:return 'refused'
    if len({r[2] for r in rows})!=1:return 'refused'
    zero2=(0,0);zero4=(0,0,0,0)
    full=True;receiver_delivery=True
    for stage,index,limit,target,angle,analog,comp,tx,rx,native,cached,brakes in rows:
        wanted={'p':limit/2,'n':-limit/2,'0':0}[stage[-1]]
        if target!=wanted or abs(angle-target)>=.99:return 'input_not_settled'
        expected_analog={'p':(0,8),'n':(8,0),'0':zero2}[stage[-1]]
        if analog!=expected_analog:return 'directional_analog_mismatch'
        if stage.startswith('old'):
            if (comp,tx,rx,native,cached)!=(zero2,zero2,zero4,zero2,zero2):
                return 'original_not_neutral'
        else:
            exp_rx={'p':(8,0,0,8),'n':(0,8,8,0),'0':zero4}[stage[-1]]
            exp_native={'p':(8,8),'n':(-8,-8),'0':zero2}[stage[-1]]
            if (comp,tx,rx,native)!=(expected_analog,expected_analog,exp_rx,exp_native):
                receiver_delivery=False;full=False
            if cached!=exp_native:full=False
    if full:return 'orientation_confirmed_native_cache'
    if receiver_delivery:return 'orientation_confirmed_receiver_delivery'
    # Never label as corrected if any post-fix propagation stage failed.
    return 'post_fix_chain_inconclusive'
