"""Finite exact native propulsion proof parser. No raw log export."""
import re
MAX_LOG=16<<20
BUILT=b'TLC_AIRSURV_BUILT branches=2 cells=22 gear_pairs=6 actors=0'
FUEL=b'TLC_AIRSURV_FUEL inserted=2 coal_native=1 actors=0'
RELEASE=b'TLC_AIRSURV_FORCED_RELEASED remaining=0'
PASS=b'TLC_AIRSURV_PASS native_transmission=1 fuel=1 actors=0 flight=0'
ROW=re.compile(rb'TLC_AIRSURV_PHASE stage=([a-z_]+) ticks=([1-9][0-9]{0,3}) a_rpm=(-?[0-9]{1,3}) b_rpm=(-?[0-9]{1,3}) a_burn=([0-9]{1,4}) b_burn=([0-9]{1,4}) a_cap=([0-9]{1,5}) b_cap=([0-9]{1,5}) a_load=([0-9]{1,5}) b_load=([0-9]{1,5}) a_active=([01]) b_active=([01]) actors=0')
RESULT=re.compile(rb'TLC_AIRSURV_RESULT branch_capacity=2048 branch_load=1024 target_rpm=256 independent=1 stop_a_ticks=([1-9][0-9]{0,2}) stop_both_ticks=([1-9][0-9]{0,2}) fuel_depleted=2 actors=0 flight=0')
REFUSED=re.compile(rb'TLC_AIRSURV_REFUSED stage=(loading|idle|warm|only_a|both|stop_a|resume|stop_both|fuel_run|fuel_out|final_brake) ticks=([0-9]{1,4})')
STAGES=(b'idle',b'warm',b'only_a',b'both',b'stop_a',b'resume',b'stop_both',b'fuel_run',b'fuel_out')
OPEN=((0,0),(0,0),(1,0),(1,1),(0,1),(1,1),(0,0),(1,0),(0,0))
LIMITS=(60,100,100,100,100,100,100,100,1750)
def need(ok):
    if not ok:raise ValueError('survival proof refused')
def parse(raw):
    need(type(raw) is bytes and 0<len(raw)<=MAX_LOG and b'TLC_AIRSURV_REFUSED' not in raw)
    lines=raw.splitlines();proof=[x for x in lines if x.startswith(b'TLC_AIRSURV_')]
    need(len(proof)==14 and all(proof.count(x)==1 for x in (BUILT,FUEL,RELEASE,PASS)))
    matches=[ROW.fullmatch(x) for x in proof if x.startswith(b'TLC_AIRSURV_PHASE')];need(len(matches)==9 and all(matches))
    res=[RESULT.fullmatch(x) for x in proof if x.startswith(b'TLC_AIRSURV_RESULT')];need(len(res)==1 and res[0] is not None)
    signed=[None,None];prev=None;stops={}
    for i,m in enumerate(matches):
        name=m[1];t,ar,br,ab,bb,ac,bc,al,bl,aa,ba=map(int,m.groups()[1:]);need(name==STAGES[i] and 1<=t<=LIMITS[i])
        if i not in (4,6,8):need(t>=20)
        need((aa,ba)==OPEN[i] and all(0<=v<=1600 for v in (ab,bb)) and all(0<=v<=10000 for v in (ac,bc,al,bl)))
        for j,(rpm,active) in enumerate(((ar,aa),(br,ba))):
            need(abs(rpm)==(256 if active else 0))
            if active:
                if signed[j] is None:signed[j]=rpm
                need(signed[j]==rpm)
        if i==0:need(ab==bb==0)
        elif i==8:need(ab==bb==0 and ar==br==0)
        else:
            need(ac==bc==2048 and (al,bl)==tuple(1024*x for x in OPEN[i]) and ab>0 and bb>0)
            if prev is not None:need(ab<prev[0] and bb<prev[1])
            prev=(ab,bb)
        if i in (4,6):stops[i]=t
    need(tuple(map(int,res[0].groups()))==(stops[4],stops[6]))
    expected=[BUILT,matches[0].group(),FUEL,*[x.group() for x in matches[1:]],res[0].group(),RELEASE,PASS]
    need(proof==expected)
    return proof
