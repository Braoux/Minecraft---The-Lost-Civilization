"""Offline synthetic DSP reference only. No microphone, Opus, network, files.
A comparison model for future radio audio; not installed or heard in Minecraft.
"""
import math,random
RATE=16000
MAX_SAMPLES=RATE*3
def tone(hz,n,amplitude=.2):
 if type(n) is not int or not 0<=n<=MAX_SAMPLES or not 0<hz<RATE/2 or not 0<=amplitude<=1:raise ValueError("tone")
 return [amplitude*math.sin(2*math.pi*hz*i/RATE) for i in range(n)]
def rms(x):return math.sqrt(sum(v*v for v in x)/max(1,len(x)))
def reference(samples,level,seed=0):
 if not isinstance(samples,(tuple,list)) or not 0<len(samples)<=MAX_SAMPLES or type(level) not in (int,float) or not math.isfinite(level) or not 0<=level<=1:
  raise ValueError("shape")
 if any(type(x) not in (int,float) or not math.isfinite(x) or abs(x)>1 for x in samples):raise ValueError("sample")
 if level==0:return [0.0]*len(samples)
 dt=1/RATE
 hp=(1/(2*math.pi*400))/(1/(2*math.pi*400)+dt)
 lp=dt/(1/(2*math.pi*3200)+dt)
 oldx=oldh=oldy=0.;rng=random.Random(seed);out=[]
 for x in samples:
  high=hp*(oldh+x-oldx);oldx=x;oldh=high
  filtered=oldy+lp*(high-oldy);oldy=filtered
  noise=rng.uniform(-1,1)*.045*(1-level)
  value=math.tanh(2.0*filtered)*.65*level+noise
  out.append(max(-.85,min(.85,value)))
 return out
def cue(kind):
 if kind not in ("begin","end"):raise ValueError("cue")
 n=int(RATE*.035);f=1050 if kind=="begin" else 760
 return [v*min(1,i/32,(n-1-i)/32) for i,v in enumerate(tone(f,n,.16))]
