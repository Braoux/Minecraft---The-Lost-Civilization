"""Add three true stock roof trim weights to exact prior twin-bearing hull."""
import collections,hashlib,json,math,sys
from pathlib import Path
BASE_SHA='28a227856f0c923cf66f7b6f55419523e8ee6dbc01638de063edb56d64e0b3ee'
# Actual V3 measured rounded COM/mass; estimate explicitly not native evidence.
V3_MASS=244.;V3_COM=(.504,5.319,.544);STONE_MASS=2.
TRIM=tuple((x,12,0) for x in (-1,0,1));STATE='minecraft:stone'
def build(path):
 raw=Path(path).read_bytes();assert hashlib.sha256(raw).hexdigest()==BASE_SHA
 data=json.loads(raw);old={(r['x'],r['y'],r['z']):r['state'] for r in data['cells']};assert len(old)==737
 cells=dict(old)
 for p in TRIM:
  x,y,z=p;assert p not in cells and cells[x,y-1,z]=='aeronautics:white_envelope';cells[p]=STATE
 assert len(cells)==740 and all(cells[p]==v for p,v in old.items())
 assert all(y>11 for x,y,z in TRIM) and data['closed_envelope_cells']==455 and data['clear_deck_cells']==51 and len(data['stations'])==4
 rotors={tuple(p) for r in data['rotor_cells'] for p in r};assert len(rotors)==26 and not set(TRIM)&rotors
 # New weights are at z0 above the hull and outside z=-2 swept rotor disks.
 assert all(z!= -2 for x,y,z in TRIM)
 total=V3_MASS+STONE_MASS*len(TRIM);com=[(V3_MASS*V3_COM[i]+STONE_MASS*sum(p[i]+.5 for p in TRIM))/total for i in range(3)];arm=math.hypot(com[0]-.5,com[1]-5.5);assert arm<.05
 def model_trim(label):
  base=data[label];m=base['mass_estimate'];v=base['com_estimate'];new=m+STONE_MASS*len(TRIM);c=[(m*v[i]+STONE_MASS*sum(p[i]+.5 for p in TRIM))/new for i in range(3)];return {'mass_estimate':new,'com_estimate':[round(x,6) for x in c],'arm_estimate':round(math.hypot(c[0]-.5,c[1]-5.5),6)}
 return {**data,'balance_before_rotor_assembly':model_trim('balance_before_rotor_assembly'),'balance_after_rotor_assembly':model_trim('balance_after_rotor_assembly'),'prior_balance_before_rotor_assembly':data['balance_before_rotor_assembly'],'prior_balance_after_rotor_assembly':data['balance_after_rotor_assembly'],'schema':2,'status':'twin-bearing-roof-trim-geometry-no-runtime','prior_twin_sha256':BASE_SHA,'blocks':len(cells),'fixed_parent_cells_after_native_rotor_assembly':len(cells)-len(rotors),'trim_cells':[list(p) for p in TRIM],'trim_state':STATE,'native_arm_gate':.05,'v3_observed_mass_reference':V3_MASS,'v3_observed_com_reference':list(V3_COM),'predicted_trim_mass':total,'predicted_trim_com':[round(v,6) for v in com],'predicted_trim_arm':round(arm,6),'counts':dict(sorted(collections.Counter(s.split('[')[0] for s in cells.values()).items())),'cells':[{'x':x,'y':y,'z':z,'state':cells[x,y,z]} for x,y,z in sorted(cells)]}
if __name__=='__main__':assert len(sys.argv)==2;print(json.dumps(build(sys.argv[1]),sort_keys=True,indent=2))
