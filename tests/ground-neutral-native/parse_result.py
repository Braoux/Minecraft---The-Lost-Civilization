"""Strict C trace parser; bounded natural observations, no player or motion claim."""
import math,re
STAGES=('newp','newn','direct0','ramp0')
DONE='TLC_GROUND_NEUTRAL_DONE body=1 rows=12 blocks=53 in_body_changes=0 actor=0 fuel=0 motion_claim=0'
NAMESPACE='TLC_GROUND_NEUTRAL_NAMESPACE_LOOPBACK_ONLY'
MAX_LOG=16<<20
HEX=r'-?0x[0-9a-f]+\.[0-9a-f]+p[+-]?\d{1,3}'
V2=r'-?\d{1,2},-?\d{1,2}'
V4=V2+','+V2
COUNT=r'\d{1,6}'
COUNTS=COUNT+','+COUNT
INUSE=r'-?\d{1,6},\d{1,6},\d{1,6}'
ROW=re.compile(r'TLC_GROUND_NEUTRAL_ROW stage=(newp|newn|direct0|ramp0) sample=([0-2]) limit=(\d{2,3}) target=('+HEX+r') angle=('+HEX+r') analog=('+V2+r') comparator=('+V2+r') tx=('+V2+r') rx=('+V4+r') native=('+V2+r') cached=('+V2+r') brakes=(15,15,15,15) held=([01]) target_internal=('+HEX+r') network_speed=('+HEX+r') logical_speed=('+HEX+r') generated_speed=('+HEX+r') elapsed=('+COUNT+r') tick_head=('+COUNT+r') tick_return=('+COUNT+r') update_head=('+COUNT+r') update_return=('+COUNT+r') zero_update=('+COUNT+r') front_calls=('+COUNTS+r') offthread_calls=('+COUNTS+r') inuse=('+INUSE+r') natural_last=('+V2+r') update_arg=('+HEX+r') update_internal=('+HEX+r') plot_tickable=([01]) ramp_inputs=([0-6])$')
def pairs(s):return tuple(map(int,s.split(',')))
def parse(raw,code):
    if code!=0 or not isinstance(raw,bytes) or len(raw)>MAX_LOG:return 'refused'
    rows=[];done=namespace=0
    for line in raw.decode('utf-8','replace').splitlines():
        p=line.find('TLC_GROUND_NEUTRAL_')
        if p<0:continue
        mark=line[p:]
        if mark==NAMESPACE:
            if namespace or rows or done:return 'refused'
            namespace=1;continue
        if not namespace:return 'refused'
        if mark==DONE:
            if len(rows)!=12:return 'refused'
            done+=1;continue
        m=ROW.fullmatch(mark)
        if not m or done:return 'refused'
        g=m.groups()
        try:
            target,angle=float.fromhex(g[3]),float.fromhex(g[4])
            arrays=[pairs(t) for t in g[5:12]]
            held=int(g[12]);intern,network,logical,generated=map(float.fromhex,g[13:17])
            elapsed,head,tail,uh,ut,zero=map(int,g[17:23])
            front,off,use,last=map(pairs,g[23:27]);arg,ui=map(float.fromhex,g[27:29])
            tickable,ramp=map(int,g[29:31])
        except (ValueError,OverflowError):return 'refused'
        if not all(map(math.isfinite,(target,angle,intern,network,logical,generated,arg,ui))) or not 45<=int(g[2])<=360:return 'refused'
        if any(not 0<=v<=15 for a in arrays[:4] for v in a):return 'refused'
        if any(not -15<=v<=15 for a in arrays[4:6] for v in a) or any(not -15<=v<=15 for v in last):return 'refused'
        if any(not 0<=v<=100000 for v in (elapsed,head,tail,uh,ut,zero,*front,*off,*use[1:])) or not -1<=use[0]<=100000:return 'refused'
        if head!=tail or uh!=ut or zero>uh:return 'refused'
        if use[0]!=-1 and use[0]>use[1]:return 'refused'
        rows.append(dict(stage=g[0],sample=int(g[1]),limit=int(g[2]),target=target,angle=angle,analog=arrays[0],comp=arrays[1],tx=arrays[2],rx=arrays[3],native=arrays[4],cached=arrays[5],held=held,internal=intern,speeds=(network,logical,generated),elapsed=elapsed,head=head,update=uh,zero=zero,front=front,off=off,use=use,last=last,arg=arg,update_internal=ui,tickable=tickable,ramp=ramp))
    if namespace!=1 or done!=1 or len(rows)!=12:return 'refused'
    if [(r['stage'],r['sample']) for r in rows]!=[(s,i) for s in STAGES for i in range(3)]:return 'refused'
    if len({r['limit'] for r in rows})!=1:return 'refused'
    for s in STAGES:
        rs=[r for r in rows if r['stage']==s]
        for x,y in zip(rs,rs[1:]):
            if any(y[k]<x[k] for k in ('elapsed','head','update','zero','ramp')):return 'refused'
            if any(b<a for k in ('front','off') for a,b in zip(x[k],y[k])):return 'refused'
        if s!='ramp0' and any(r['ramp'] for r in rs):return 'refused'
    for r in rows[:6]:
        positive=r['stage']=='newp'
        wanted=r['limit']/2*(1 if positive else -1)
        expected=(8,0) if positive else (0,8)
        rx=(0,8,8,0) if positive else (8,0,0,8)
        signed=(-8,-8) if positive else (8,8)
        if r['target']!=wanted or abs(r['angle']-wanted)>=.99 or r['held']!=1:return 'turn_not_settled'
        if (r['analog'],r['comp'],r['tx'],r['rx'],r['native'],r['cached'])!=(expected,expected,expected,rx,signed,signed):return 'turn_chain_not_reproduced'
        # Observers must actually see natural tick, update and front invocation
        # on each direction; off-thread observation alone is not a cache witness.
        if r['head']==0 or r['update']==0 or any(a+b==0 for a,b in zip(r['front'],r['off'])):return 'observer_not_proven'
    direct=neutral(rows[6:9],100)
    ramp=neutral(rows[9:12],240)
    if direct=='neutral_proven' and all(r['ramp']==0 for r in rows[9:12]):
        return 'direct_neutral_proven__ramp_skipped' if ramp in ('neutral_proven','front_not_recomputed') else 'direct_neutral_proven__ramp_'+ramp
    return 'direct_'+direct+'__ramp_'+ramp
def neutral(rs,end):
    if any(r['target']!=0 for r in rs):return 'target_nonzero'
    if any(r['elapsed']<end-3 for r in rs):return 'world_clock_not_advancing'
    if any(r['tickable']==0 for r in rs):return 'plot_not_tickable'
    if any(r['head']==0 for r in rs):return 'wheel_tick_absent'
    if any(r['zero']==0 for r in rs) and any(r['internal']!=0 for r in rs):return 'target_not_consumed'
    if any(r['internal']!=0 for r in rs):return 'native_target_mismatch'
    if any(abs(r['angle'])>=.99 or r['held']!=0 or any(r['speeds']) for r in rs):return 'kinetic_neutral_unsettled'
    if any((r['analog'],r['comp'],r['tx'],r['rx'],r['native'])!=((0,0),(0,0),(0,0),(0,0,0,0),(0,0)) for r in rs):return 'neutral_signal_nonzero'
    if any(any(c==0 for c in r['front']) for r in rs):return 'front_not_recomputed'
    if any(r['last']!=(0,0) or r['cached']!=(0,0) for r in rs):return 'front_cache_stale'
    return 'neutral_proven'
