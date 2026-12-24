"""Fresh B only; compare with immutable actual A 51594032757.
All row data is native server observation after bounded synthetic target injection."""
import math,re
STAGES=('newp','newn','new0')
DONE='TLC_GROUND_STEERING_B_DONE body=1 rows=9 blocks=53 preassembly_facing_changes=2 in_body_changes=0 actors=0 fuel=0 motion_claim=0'
NAMESPACE="TLC_GROUND_STEERING_B_NAMESPACE_LOOPBACK_ONLY"
MAX_LOG=16<<20
HEX=r'-?0x[0-9a-f]+\.[0-9a-f]+p[+-]?\d{1,3}'
V2=r'-?\d{1,2},-?\d{1,2}'
V4=V2+','+V2
ROW=re.compile(r'TLC_GROUND_STEERING_B_ROW stage=(newp|newn|new0) sample=([0-2]) limit=(\d{2,3}) target=('+HEX+r') angle=('+HEX+r') analog=('+V2+r') comparator=('+V2+r') tx=('+V2+r') rx=('+V4+r') native=('+V2+r') cached=('+V2+r') brakes=(15,15,15,15) held=([01]) target_internal=('+HEX+r') network_speed=('+HEX+r') logical_speed=('+HEX+r') generated_speed=('+HEX+r')$')
def parse(raw,code):
    if code!=0 or not isinstance(raw,bytes) or len(raw)>MAX_LOG:return 'refused'
    rows=[];done=0;namespace=0
    for line in raw.decode('utf-8','replace').splitlines():
        p=line.find('TLC_GROUND_STEERING_B_')
        if p<0:continue
        mark=line[p:]
        if mark==NAMESPACE:
            if namespace or rows or done:return 'refused'
            namespace=1;continue
        if not namespace:return 'refused'
        if mark==DONE:
            if len(rows)!=9:return 'refused'
            done+=1;continue
        m=ROW.fullmatch(mark)
        if not m or done:return 'refused'
        g=m.groups()
        try:
            target,angle=float.fromhex(g[3]),float.fromhex(g[4])
            arrays=[tuple(map(int,t.split(','))) for t in g[5:12]]
            held=int(g[12]);intern,network,logical,generated=map(float.fromhex,g[13:17])
        except (ValueError,OverflowError):return 'refused'
        if not all(map(math.isfinite,(target,angle,intern,network,logical,generated))) or not 45<=int(g[2])<=360:return 'refused'
        if any(not 0<=v<=15 for a in arrays[:4] for v in a):return 'refused'
        if any(not -15<=v<=15 for a in arrays[4:6] for v in a):return 'refused'
        rows.append((g[0],int(g[1]),int(g[2]),target,angle,*arrays,held,intern,network,logical,generated))
    if namespace!=1 or done!=1 or len(rows)!=9:return 'refused'
    if [(r[0],r[1]) for r in rows]!=[(s,i) for s in STAGES for i in range(3)]:return 'refused'
    if len({r[2] for r in rows})!=1:return 'refused'
    neutral=True;cache=True
    for stage,index,limit,target,angle,analog,comp,tx,rx,native,cached,brakes,held,intern,network,logical,generated in rows:
        wanted={'p':limit/2,'n':-limit/2,'0':0}[stage[-1]]
        if target!=wanted:return 'target_mismatch'
        if stage[-1]!='0':
            if abs(angle-target)>=.99 or held!=1:return 'turn_input_not_settled'
        elif abs(angle)>=.99 or held!=0 or network!=0 or logical!=0 or generated!=0:
            neutral=False
        # These actual analog side values were observed in all 9 A rows.
        expected={'p':(8,0),'n':(0,8),'0':(0,0)}[stage[-1]]
        rx_expected={'p':(0,8,8,0),'n':(8,0,0,8),'0':(0,0,0,0)}[stage[-1]]
        signed={'p':(-8,-8),'n':(8,8),'0':(0,0)}[stage[-1]]
        if analog!=expected:return 'directional_analog_mismatch'
        if comp!=expected:return 'comparator_delivery_inconclusive'
        if tx!=expected:return 'transmitter_delivery_inconclusive'
        if rx!=rx_expected:return 'receiver_delivery_inconclusive'
        if native!=signed:return 'adjacent_native_input_inconclusive'
        if cached!=signed:cache=False
    if cache:return 'corrected_native_neutral' if neutral else 'corrected_native_physical_neutral_unsettled'
    return 'corrected_receiver_neutral' if neutral else 'corrected_receiver_physical_neutral_unsettled'
