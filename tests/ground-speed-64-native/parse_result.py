"""Bounded native trajectory rows and exact vanilla forced-chunk cleanup."""
import gzip,io,math,re,struct
from pathlib import Path
STAGES=('fuel','release','straight','left','right','neutral','brake')
LENGTH={'fuel':40,'release':20,'straight':40,'left':60,'right':60,'neutral':60,'brake':40}
NAMESPACE='TLC_GROUND_SPEED_F_NAMESPACE_LOOPBACK_ONLY'
TICKETS='TLC_GROUND_SPEED_F_TICKETS before=0 added=32 actors=0'
REMOVED='TLC_GROUND_SPEED_F_TICKETS_REMOVED count=32 residual=0'
REASONS='completed|safety_brake|drive_lost|engine_not_ready|brake_release_unsettled|straight_unsettled'
DONE=re.compile(r'TLC_GROUND_SPEED_F_DONE body=1 blocks=53 actor=0 fuel_inserted=1 result=('+REASONS+r')$')
HEX=r'-?0x[0-9a-f]+\.[0-9a-f]+p[+-]?\d{1,3}'
V2=r'-?\d{1,2},-?\d{1,2}'
R4=(','.join([HEX]*4))
ROW=re.compile(r'TLC_GROUND_SPEED_F_ROW stage=('+('|'.join(STAGES))+r') tick=(\d{1,2}) qualified=([01]) step=('+HEX+r') yaw=('+HEX+r') forward=('+HEX+r') lateral=('+HEX+r') speed=('+HEX+r') fuel=(\d{1,4}) lit=([01]) steady=([0-3]) generated=('+HEX+r') engine=('+HEX+r') input=('+HEX+r') axle=('+HEX+r') stress_enabled=([01]) capacity=('+HEX+r') stress=('+HEX+r') overstress=([01]) rpm=('+R4+r') limit=(\d{2,3}) brake15=(\d{1,2}) brake0=(\d{1,2}) target=('+HEX+r') internal=('+HEX+r') angle=('+HEX+r') held=([01]) native=('+V2+r') cached=('+V2+r') eligible=1$')
MAX_LOG=16<<20
def parse(raw,code):
    if code!=0 or not isinstance(raw,bytes) or len(raw)>MAX_LOG:return 'refused',{}
    rows=[];namespace=added=removed=0;done=None
    for line in raw.decode('utf-8','replace').splitlines():
        p=line.find('TLC_GROUND_SPEED_F_')
        if p<0:continue
        mark=line[p:]
        if mark==NAMESPACE:
            if namespace or rows or done:return 'refused',{}
            namespace=1;continue
        if not namespace:return 'refused',{}
        if mark==TICKETS:
            if added or rows or done:return 'refused',{}
            added=1;continue
        if mark==REMOVED:
            if removed or not added or not rows or done:return 'refused',{}
            removed=1;continue
        m=DONE.fullmatch(mark)
        if m:
            if done or not removed: return 'refused',{}
            done=m.group(1);continue
        m=ROW.fullmatch(mark)
        if not m or done or not added or removed:return 'refused',{}
        g=m.groups()
        try:
            step,yaw,fwd,lat,speed=map(float.fromhex,g[3:8])
            fuel,lit,steady=map(int,g[8:11]);gen,engine,inp,axle=map(float.fromhex,g[11:15])
            stress_enabled=int(g[15]);capacity,stress=map(float.fromhex,g[16:18]);overstress=int(g[18])
            rpm=tuple(map(float.fromhex,g[19].split(',')))
            limit,b15,b0=map(int,g[20:23]);target,internal,angle=map(float.fromhex,g[23:26]);held=int(g[26])
            native=tuple(map(int,g[27].split(',')));cached=tuple(map(int,g[28].split(',')))
        except (ValueError,OverflowError):return 'refused',{}
        if not all(map(math.isfinite,(step,yaw,fwd,lat,speed,gen,engine,inp,axle,capacity,stress,*rpm,target,internal,angle))):return 'refused',{}
        if not 0<=step<=.60 or abs(yaw)>math.pi or abs(speed-step*20)>1e-8 or abs(fwd*fwd+lat*lat-step*step)>1e-7:return 'refused',{}
        if not(0<=fuel<=1600 and 45<=limit<=360 and 0<=b15<=15 and 0<=b0<=15 and b15&b0==0):return 'refused',{}
        if any(not -15<=n<=15 for n in native+cached) or capacity<0 or stress<0:return 'refused',{}
        if (lit and fuel==0) or (gen!=0 and not lit):return 'refused',{}
        rows.append(dict(stage=g[0],tick=int(g[1]),q=int(g[2]),step=step,yaw=yaw,fwd=fwd,lat=lat,speed=speed,fuel=fuel,lit=lit,steady=steady,gen=gen,engine=engine,inp=inp,axle=axle,stress_enabled=stress_enabled,capacity=capacity,stress=stress,overstress=overstress,rpm=rpm,limit=limit,b15=b15,b0=b0,target=target,internal=internal,angle=angle,held=held,native=native,cached=cached))
        if len(rows)>320:return 'refused',{}
    if namespace!=1 or added!=1 or removed!=1 or not done:return 'refused',{}
    text=raw.decode('utf-8','replace')
    if 'Stopping server' not in text or 'All dimensions are saved' not in text:return 'refused',{}
    groups={};order=[]
    for r in rows:
        stage=r['stage']
        if stage not in groups:groups[stage]=[];order.append(stage)
        if stage!=order[-1] or r['tick']!=len(groups[stage])+1 or r['tick']>LENGTH[stage]:return 'refused',{}
        groups[stage].append(r)
    if not order or order[0]!='fuel' or order[-1]!='brake' or order[:-1]!=list(STAGES[:len(order)-1]):return 'refused',{}
    if len(groups['brake'])!=40 or len({r['limit'] for r in rows})!=1:return 'refused',{}
    metrics={}
    for s in order:
        rs=groups[s]
        # Report actual path, peak speed and signed heading delta from native
        # relative per-tick measurements, even if diagnostic didn't qualify.
        tail=rs[-20:] if s in ('straight','left','right','neutral') else rs
        metrics[s]={'ticks':len(rs),'path':sum(x['step'] for x in tail),'avg_bps':sum(x['speed'] for x in tail)/len(tail),
                    'peak_bps':max(x['speed'] for x in tail),'yaw_deg':math.degrees(sum(x['yaw'] for x in tail)),
                    'capacity':max(x['capacity'] for x in tail),'stress':max(x['stress'] for x in tail),
                    'overstress':max(x['overstress'] for x in tail)}
    # Relative real pose-speed time series, beginning with pre-toggle release row1.
    # Baseline E exact sparse samples supplied with immutable actual run evidence.
    if 'release' in groups and 'straight' in groups and groups['straight']:
        series=groups['release']+groups['straight']
        speeds=[r['speed'] for r in series]
        cross=next((i/20 for i,v in enumerate(speeds) if v>=2.0),None)
        peak_accel=max(((speeds[i]-speeds[i-5])*4 for i in range(5,len(speeds))),default=0)
        data={'time_to_2_blocks_s':cross,'peak_mean_accel_5tick':peak_accel,
              'baseline_sample20_bps':float.fromhex('0x1.f7169a0a3a6edp0'),
              'baseline_sample40_bps':float.fromhex('0x1.29d6465bae292p1'),
              'baseline_avg_accel_to_straight10':(float.fromhex('0x1.66aacd2e0d5b1p0')-float.fromhex('0x1.e364dbc8702eap-8'))/.6,
              'candidate_sample20_bps':None,'candidate_sample40_bps':None,'candidate_avg_accel_to_straight10':None}
        if len(groups['straight'])>=10:
            secs=(len(groups['release'])+9)/20
            data['candidate_avg_accel_to_straight10']=(groups['straight'][9]['speed']-speeds[0])/secs
        if len(groups['straight'])>=20:data['candidate_sample20_bps']=groups['straight'][19]['speed']
        if len(groups['straight'])>=40:data['candidate_sample40_bps']=groups['straight'][39]['speed']
        metrics['acceleration']=data
    stopped=all(r['q']==1 and r['b15']==15 and r['step']<=.01 and abs(r['yaw'])<=.015 for r in groups['brake'][-10:])
    if done!='completed':
        if done=='engine_not_ready' and any(r['overstress'] or r['stress']>r['capacity'] for r in groups['fuel'][-3:]):
            done='native_stress_limit'
        return 'diagnostic_'+done+('_brake_stopped' if stopped else '_brake_unsettled'),metrics
    if order!=list(STAGES) or any(len(groups[s])!=LENGTH[s] for s in STAGES[2:]):return 'refused',{}
    if not stopped:return 'native_brake_unsettled',metrics
    # Native fuel acquisition first, then three consecutive same-sign 32 RPM
    # samples while braked. Fuel alone is not evidence that the engine started.
    fuel_rows=groups['fuel']
    if len(fuel_rows)<3 or fuel_rows[0]['fuel']!=0 or fuel_rows[0]['lit']!=0 or fuel_rows[0]['steady']!=0:return 'engine_startup_unproven',metrics
    sign=0;count=0
    for r in fuel_rows:
        valid=r['fuel']>0 and r['lit']==1 and abs(r['gen'])==32 and r['gen']==r['engine']==r['inp'] and r['axle']==-2*r['inp'] and r['rpm']==(0,0,r['axle'],r['axle']) and r['stress_enabled']==1 and r['overstress']==0 and 0<r['stress']<=r['capacity'] and r['b15']==15
        if valid:
            count=count+1 if sign==r['gen'] else 1;sign=r['gen']
        else:count=0;sign=0
        if r['steady']!=count:return 'engine_startup_unproven',metrics
    if count!=3:return 'engine_startup_unproven',metrics
    last_fuel=None
    for r in rows:
        if r['stage'] in ('straight','left','right','neutral'):
            if not (r['fuel']>0 and r['lit']==1 and r['steady']==3 and r['gen']==sign and abs(r['gen'])==32 and r['gen']==r['engine']==r['inp'] and r['axle']==-2*r['inp'] and r['rpm']==(0,0,r['axle'],r['axle']) and r['stress_enabled']==1 and r['overstress']==0 and 0<r['stress']<=r['capacity'] and r['b0']==15):return 'drive_not_proven',metrics
            if last_fuel is not None and r['fuel']>=last_fuel:return 'native_engine_ticks_not_proven',metrics
            last_fuel=r['fuel']
    for s in ('straight','left','right','neutral'):
        rs=groups[s][-20:]
        signed=-4 if s=='left' else 4 if s=='right' else 0
        target=rs[0]['limit']/4*(1 if s=='left' else -1) if s in ('left','right') else 0
        if any(r['q']!=1 or r['target']!=target or r['internal']!=target or abs(r['angle']-target)>=.99 or r['native']!=(signed,signed) or r['cached']!=(signed,signed) or (s=='neutral' and r['held']!=0) for r in rs):return 'steering_window_unsettled_'+s,metrics
        if metrics[s]['path']<.25:return 'translation_not_proven_'+s,metrics
    a,b=metrics['left']['yaw_deg'],metrics['right']['yaw_deg']
    if abs(metrics['straight']['yaw_deg'])>6 or abs(metrics['neutral']['yaw_deg'])>6:return 'straight_or_neutral_heading_unsettled',metrics
    if abs(a)<2 or abs(b)<2 or a*b>=0:return 'opposite_trajectory_not_proven',metrics
    gain=metrics['straight']['avg_bps']/2.2019
    metrics['acceleration']['baseline_straight_avg_bps']=2.2019
    metrics['acceleration']['straight_gain_factor']=gain
    if gain>=1.5:return 'native_64_trajectory_proven_gain_at_least_1p5',metrics
    return 'native_64_trajectory_proven_gain_below_target',metrics

def persisted_forced_empty(path):
    """Vanilla SavedData.save compressed NBT: root DataVersion + data.Forced.
    Exact bounded parse; no accepting absent or unknown data after own tickets."""
    p=Path(path)
    if not p.is_file() or p.is_symlink() or p.resolve()!=p or p.stat().st_nlink!=1 or not 0<p.stat().st_size<=65536:return False
    try:
        with gzip.open(p,'rb') as f:raw=f.read(65537)
        if len(raw)>65536:return False
        stream=io.BytesIO(raw)
        def take(n):
            x=stream.read(n)
            if len(x)!=n:raise ValueError('truncated')
            return x
        def name():
            n=struct.unpack('>H',take(2))[0];return take(n).decode('utf-8')
        def compound(depth):
            if depth>2:raise ValueError('depth')
            out={}
            while True:
                tag=take(1)[0]
                if tag==0:return out
                k=name()
                if k in out:raise ValueError('dup')
                if tag==3:out[k]=struct.unpack('>i',take(4))[0]
                elif tag==10:out[k]=compound(depth+1)
                elif tag==12:
                    n=struct.unpack('>i',take(4))[0]
                    if n<0 or n>32:raise ValueError('array')
                    out[k]=tuple(struct.unpack('>q',take(8))[0] for _ in range(n))
                else:raise ValueError('type')
        if take(1)!=b'\x0a' or name()!='':return False
        data=compound(0)
        return not stream.read(1) and set(data)=={'data','DataVersion'} and type(data['DataVersion']) is int and data['data']=={'Forced':()}
    except (OSError,ValueError,UnicodeError,struct.error,EOFError):return False
