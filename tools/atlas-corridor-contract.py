"""Public geometry planning contract (synthetic only), not generation or placement authorization."""
from dataclasses import dataclass
from math import isfinite
from typing import Sequence
@dataclass(frozen=True)
class Profile:
    heights: tuple[int,...]
    spacing: int
    max_grade: float
    def __post_init__(self):
        if not isinstance(self.heights,(tuple,list)) or not 2<=len(self.heights)<=129 or any(type(h)is not int or not -64<=h<=320 for h in self.heights):
            raise ValueError("height field")
        object.__setattr__(self,"heights",tuple(self.heights))
        if type(self.spacing)is not int or not 1<=self.spacing<=128 or type(self.max_grade)not in (int,float) or not isfinite(self.max_grade)or not 0<=self.max_grade<=1:
            raise ValueError("profile bounds")
        if any(abs(a-b)>self.spacing*self.max_grade+1e-10 for a,b in zip(self.heights,self.heights[1:])):
            raise ValueError("grade")
    @property
    def length(self):return self.spacing*(len(self.heights)-1)
    def elevation(self,distance):
        if not isfinite(distance)or not 0<=distance<=self.length:raise ValueError("distance")
        i=min(len(self.heights)-2,int(distance//self.spacing));t=(distance-i*self.spacing)/self.spacing
        return self.heights[i]*(1-t)+self.heights[i+1]*t
@dataclass(frozen=True)
class Band:
    profile:Profile
    core_width:float
    lateral_fade:float
    end_fade:float
    vertical_core:float
    vertical_fade:float
    def __post_init__(self):
        a=(self.core_width,self.lateral_fade,self.end_fade,self.vertical_core,self.vertical_fade)
        if not isinstance(self.profile,Profile)or any(type(x)not in (int,float)or not isfinite(x)or not 0<x<=128 for x in a)or self.end_fade*2>self.profile.length:
            raise ValueError("band bounds")
    def weight(self,distance,lateral,y):
        if any(type(x)not in(int,float)or not isfinite(x)for x in(distance,lateral,y)):raise ValueError("sample")
        if not 0<distance<self.profile.length or abs(lateral)>=self.core_width+self.lateral_fade:return 0.
        return smooth(min(distance,self.profile.length-distance)/self.end_fade)*smooth((self.core_width+self.lateral_fade-abs(lateral))/self.lateral_fade)*smooth((self.vertical_core+self.vertical_fade-abs(y-self.profile.elevation(distance)))/self.vertical_fade)
def smooth(t):
    t=max(0.,min(1.,t))
    return t*t*(3-2*t)
def reserve(classes:Sequence[str],hydrology_indices:Sequence[int],margin:int):
    """Pure partition of columns into candidate or held intervals. Never authorizes edits."""
    if not 1<=len(classes)<=100000 or type(margin)is not int or not 0<=margin<=128:raise ValueError("bounds")
    allowed={"ground-profile-candidate","span-review","cut-tunnel-review","mixed-structure-review","unknown"}
    if any(c not in allowed for c in classes)or any(type(i)is not int or not 0<=i<len(classes)for i in hydrology_indices):raise ValueError("input")
    held=set()
    for i in hydrology_indices:held.update(range(max(0,i-margin),min(len(classes),i+margin+1)))
    out=[];val=None;start=0
    for i,c in enumerate(classes):
        q="hydrology-hold" if i in held else c
        if q!=val:
            if val is not None:out.append((start,i,val))
            start=i;val=q
    out.append((start,len(classes),val))
    assert sum(b-a for a,b,_ in out)==len(classes)
    return tuple(out)
