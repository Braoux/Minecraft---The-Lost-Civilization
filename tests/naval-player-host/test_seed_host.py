#!/usr/bin/env python3
"""Synthetic marker, fixture geometry and scope checks only; no Minecraft."""
import hashlib,io,json,os,subprocess,sys,types
from pathlib import Path
import seed_and_cold as m
BASE=Path(__file__).resolve().parent
def namespace_shell_regression():
 # Execute only the exact existing namespace preflight with a synthetic ip
 # function. No real network command, namespace, process launch or game.
 prefix=m.NS.split('\ncd "$5"\n',1)[0]
 assert prefix.startswith("set -euo pipefail\n") and "exec " not in prefix
 fake=r'''ip() {
  case "$*" in
   "link set lo up") return 0 ;;
   "-o link show") printf '%s\n' "$MOCK_LINKS" ;;
   "-o -4 route show default") printf '%s' "$MOCK_V4" ;;
   "-o -6 route show default") printf '%s' "$MOCK_V6" ;;
   *) return 9 ;;
  esac
 }'''
 lo="1: lo: <LOOPBACK,UP> mtu 65536"
 extra="2: eth0: <BROADCAST,UP> mtu 1500"
 cases=((lo,"","",1001,True),(lo,"","",1234,True),
        (lo+"\n"+extra,"","",1001,False),(extra,"","",1001,False),
        (lo,"default via 10.0.0.1","",1001,False),
        (lo,"","default via fe80::1",1001,False))
 for links,v4,v6,gid,ok in cases:
  proc=subprocess.run(["/bin/bash","-c",fake+"\n"+prefix,"mock-namespace","1000",str(gid)],
      env={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8","MOCK_LINKS":links,"MOCK_V4":v4,"MOCK_V6":v6},
      stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=5)
  assert (proc.returncode==0)==ok
 return len(cases)
def exercise():
 nonce="0"*32;ident="12345678-1234-4234-8234-123456789abc"
 p=m.PREFIX;iso=p+"HOST_NAMESPACE_LOOPBACK_ONLY"
 seed=[iso,p+"HOST_ARMED mode=SEED tickets=16",p+"HOST_INSTALL guard=18060 solids=2319 waters=6003 hull=58",p+"HOST_ASSEMBLY hull=58 seats=3 engine=1 source_empty=58",p+"HOST_STOCK coal=8 cap=2 disabled=1",p+"SEED_PASS uuid="+ident+" hull=58 seats=3 signs=3 coal=8 cap=2 disabled=1 idle=20 players=0","Stopping server","All dimensions are saved"]
 cold=[iso,p+"HOST_ARMED mode=COLD tickets=16",p+"COLD_PASS uuid="+ident+" idle=20 players=0","Stopping server","All dimensions are saved"]
 n=namespace_shell_regression()
 def run(lines,mode,ok,rc=0):
  nonlocal n
  raw=("\n".join(lines)+"\n").encode()
  try:answer=m.parse(raw,rc,mode)
  except Exception:assert not ok
  else:assert ok and answer==ident
  n+=1
 for rows,mode in ((seed,'SEED'),(cold,'COLD')):
  run(rows,mode,True)
  run(rows[:-3]+['All dimensions are saved']+rows[-3:],mode,True)
  for i in range(len(rows)):
   run(rows[:i]+rows[i+1:],mode,False)
   run(rows[:i]+[rows[i]]+rows[i:],mode,False)
   if i+1<len(rows):run(rows[:i]+rows[i:i+2][::-1]+rows[i+2:],mode,False)
  run(rows,mode,False,rc=1);run(rows+[p+"HOST_REFUSED phase=WAIT"],mode,False)
  run(rows+["some player joined the game"],mode,False);run(rows+["some player logged in with entity id"],mode,False)
  q=rows.copy();q[-3]=q[-3].replace(ident,'00000000-0000-0000-0000-000000000000');run(q,mode,False)
 run(cold,'SEED',False);run(seed,'COLD',False);run(seed,'PLAYER',False)
 props=m.props()
 assert props['server-ip']=='127.0.0.1' and props['server-port']=='0' and props['online-mode']=='true' and props['max-players']=='1'
 assert props['enable-rcon']==props['enable-query']==props['enable-status']==props['enable-jmx-monitoring']=='false'
 assert props['gamemode']=='creative' and props['force-gamemode']=='true' and props['white-list']==props['enforce-whitelist']=='true'
 n+=3
 raw=(BASE.parent.parent/'lab/playable/candidates/naval294/naval-basin-v0.1-fixture-rle.json').read_bytes()
 assert hashlib.sha256(raw).hexdigest()=='fd59077972baf33f92255672dd3344219712a158f7d8afe26d3a7842ee92433f';n+=1
 plan=json.loads(raw)
 def expand(k):
  out={}
  for y,z,a,b,v in plan[k]:
   for x in range(a,b+1):
    assert (x,y,z) not in out;out[x,y,z]=v
  return out
 guard,solid,water,hull=[expand(k) for k in ('guard','solid_stage','water_stage','boat_stage')]
 assert list(map(len,(guard,solid,water,hull)))==[18060,2319,6003,58];n+=1
 after=guard|solid|water
 for x,y,z in hull:assert after.get((x,y,z))=='minecraft:air'
 n+=1
 for z in (-2,0,2):
  assert after[(-15,2,z)]=='minecraft:air' and after[(-15,1,z)]=='minecraft:spruce_planks';n+=1
 for x in range(-14,-9):
  assert after[(x,1,0)]=='minecraft:spruce_planks' and after[(x,2,0)]==after[(x,3,0)]=='minecraft:air';n+=1
 assert hull[(-9,3,0)]=='minecraft:spruce_planks' and (-9,4,0) not in hull;n+=1
 assert sum(v.startswith('create:white_seat') for v in hull.values())==3 and sum(v.startswith('create_high_seas:boat_engine') for v in hull.values())==1;n+=1
 src=(BASE/'Naval294SeedHost.java').read_text()
 assert 'GameTestHelper' not in src and 'ServerStartedEvent' in src and 'ServerTickEvent.Post' in src;n+=1
 assert 'setDriver(' not in src and 'setDriver"' not in src and 'acceptInput' not in src and 'teleport' not in src.replace('Never remove/teleport','');n+=1
 assert 'StandardOpenOption.CREATE_NEW' in src and 'ONE EXACT NAVAL294 INSTALL ATTEMPT' in src and 'mode==Mode.PLAYER' in src;n+=1
 assert src.index('scoped=true;')>src.index('exact(root.resolve(".naval-seed-arm")');n+=1
 assert 'RESET_REQUESTED' in src and 'q.getVehicle()==null' in src and 'q.onGround()' in src and 'solid.get(floor).is(Blocks.SPRUCE_PLANKS)' in src and 'resetSign.isWaxed()' in src;n+=1
 print(f"Naval294 ordinary host pure cases={n} passed; no runtime")
 return n
if __name__=="__main__":exercise()
