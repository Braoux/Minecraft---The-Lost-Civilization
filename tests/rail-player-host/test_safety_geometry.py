import hashlib, collections
from pathlib import Path
s=Path(__file__).with_name("RailStationPlayerHost.java").read_text(encoding="utf-8")
assert hashlib.sha256(s.encode()).hexdigest()=="5ab4ed74cb7fbc18579ffc4b6010518c317eb276e2947b8670d12ea2c22101a3"
print(hashlib.sha256(s.encode()).hexdigest(),len(s.encode()))
halo={(x,y,z) for x in range(198,227) for y in range(69,75) for z in range(-5,6)}
owned={(x,y,z) for x in range(197,228) for y in range(68,73) for z in range(-6,7) if y==68 or x in (197,227) or z in (-6,6)}
assert len(owned)==739 and not (owned&halo)
platform={(x,z) for x in range(200,225) for z in range(-3,4)}
interior={(x,z) for x in range(198,227) for z in range(-5,6)}
ring=interior-platform-{(198,-5)}
q=collections.deque([(198,0)]);seen={(198,0)}
while q:
 x,z=q.popleft()
 for n in ((x+1,z),(x-1,z),(x,z+1),(x,z-1)):
  if n in ring and n not in seen:seen.add(n);q.append(n)
assert seen==ring and len(ring)==143
drops={n for x,z in platform for n in ((x+1,z),(x-1,z),(x,z+1),(x,z-1)) if n not in platform}
assert drops<=seen
assert all((x,68,z) in owned for x,z in ring)
assert all((x,y,z) in owned for x in (197,227) for y in range(69,73) for z in range(-6,7))
assert all((x,y,z) in owned for z in (-6,6) for y in range(69,73) for x in range(197,228))
assert 'if(!scoped||failed||!ready||resetter!=null){p.connection.disconnect' in s
assert 'if(!destinationFree(HUB_ARRIVAL,p)){p.connection.disconnect' in s
assert 'try{guard();must(liveChunks());if(!auth(p))' in s
assert 'hub(false);safety(false);teleport(p,HUB_ARRIVAL)' in s
assert s.index('journal(".safety-pending"')< s.index('level.setBlockAndUpdate(p,safetyExpected(p))')
assert s.index('safety(!exists(".safety-ready"))')<s.index('ready=true')
assert 'boolean parkedReady=parked(c)&&!on&&c.getPassengers().isEmpty()' in s
assert 'must(startPowered()==on&&level.hasNeighborSignal(START)==on)' in s
assert 'safety(false);hub(false);teleport(p,HUB_ARRIVAL)' in s
assert 'new AABB(198,69,0,199,71,1)' in s
assert s.index('journal(".reset-pending"')<s.index('if(on)toggle(false)')<s.index('c.setPos(BERTH.x')
print('PASS geometry: 739 disjoint safety cells, 143 connected standing catch cells,',len(drops),'edge-adjacent drops have recovery path; P1 static source order/authority checks PASS')

# Independent finite-body / support geometry model (not native collision execution).
import math
HUB=(0,71,0,1,73,1)
STATION=(204,71,2,205,73,3)
def translate(body,src,dst):
 d=[b-a for a,b in zip(src,dst)]
 return tuple(v+d[i%3] for i,v in enumerate(body))
def geometry(body,zone,dst,support,loaded,collision=False,foreign=False):
 if not all(math.isfinite(v) for v in body):return False
 if not all(zone[i]<=body[i] and body[i+3]<=zone[i+3] and body[i]<body[i+3] for i in range(3)):return False
 if abs(body[1]-dst[1])>1e-6:return False
 x0=math.floor(body[0]);x1=math.floor(math.nextafter(body[3],-math.inf))
 z0=math.floor(body[2]);z1=math.floor(math.nextafter(body[5],-math.inf))
 y=math.floor(body[1]-.01)
 chunks={(x,z) for x in range((x0-1)>>4,((x1+1)>>4)+1) for z in range((z0-1)>>4,((z1+1)>>4)+1)}
 cells={(x,y,z) for x in range(x0,x1+1) for z in range(z0,z1+1)}
 return chunks<=loaded and cells<=support and not collision and not foreign
src=(100.5,70,100.5);dst=(.5,71,.5);dest2=(204.5,71,2.5)
body=(100.2,70,100.2,100.8,71.8,100.8)
box=translate(body,src,dst)
chunks={(-1,-1),(-1,0),(0,-1),(0,0)}
assert geometry(box,HUB,dst,{(0,70,0)},chunks)
assert geometry(translate(body,src,dest2),STATION,dest2,{(204,70,2)},{(12,0)})
assert geometry(translate((100.2,70,100.2,100.8,71.5,100.8),src,dst),HUB,dst,{(0,70,0)},chunks)
assert geometry((0,71,0,1,73,1),HUB,dst,{(0,70,0)},chunks)
assert not geometry(translate((99.9,70,100.2,101.1,71.8,100.8),src,dst),HUB,dst,{(0,70,0)},chunks)
assert not geometry(translate((100.2,70,100.2,100.8,72.1,100.8),src,dst),HUB,dst,{(0,70,0)},chunks)
assert not geometry((.2,71.01,.2,.8,72.81,.8),HUB,dst,{(0,70,0)},chunks)
assert not geometry(box,HUB,dst,set(),chunks)
assert not geometry(box,HUB,dst,{(0,70,0)},chunks-{(-1,0)})
assert not geometry(box,HUB,dst,{(0,70,0)},chunks,collision=True)
assert not geometry(box,HUB,dst,{(0,70,0)},chunks,foreign=True)
assert not geometry((.2,71,.2,math.nan,72.8,.8),HUB,dst,{(0,70,0)},chunks)
assert 'p.getBoundingBox().move(delta.x,delta.y,delta.z)' in s
assert 'level.noCollision(p,body)' in s and 'level.getEntities((Entity)null,body).stream().allMatch(e->e==p)' in s
assert 'state.equals(Blocks.SMOOTH_STONE.defaultBlockState())' in s and 'state.isFaceSturdy(level,floor,Direction.UP)' in s
assert 'getChunkNow(cx,cz)==null||!level.getChunkSource().isPositionTicking(chunk.toLong())' in s
assert s.index('if(level.getChunkSource().getChunkNow(cx,cz)')<s.index('var state=level.getBlockState(floor)')
assert 'if(!(p.position().distanceToSqr(pos)<=1e-12)||!safeDestination(pos,p,p.getBoundingBox()))' in s
assert 'p.connection.disconnect(Component.literal("Transfert non vérifié, laboratoire arrêté."))' in s
assert 'if(zone==null||!inside(zone,body)' in s
print("PASS 12 independent body/footprint/margin refusal models and exact native API call/ordering checks; native collision/player behavior not executed")

# Independent closed-vs-player admission matrix (not a real authenticated client).
def gate(smoke,port,ip,wl,players,maxplayers,seal,other=False,old=False,complete=False,ops=0,status=False,jmx=False,auth=True,enforced=True):
 if not auth or not enforced or ops or other or complete:return False
 if smoke:
  return (port,ip,wl,players,maxplayers,seal,old,status,jmx)==(0,"127.0.0.1",0,0,1,"SMOKE",False,False,False)
 return port==25565 and ip=="0.0.0.0" and 1<=wl<=4 and maxplayers==4 and seal=="PLAYER"
assert gate(True,0,"127.0.0.1",0,0,1,"SMOKE")
assert gate(False,25565,"0.0.0.0",1,1,4,"PLAYER")
assert gate(False,25565,"0.0.0.0",4,0,4,"PLAYER",old=True)
assert not gate(True,0,"127.0.0.1",1,0,1,"SMOKE")
assert not gate(True,0,"127.0.0.1",0,1,1,"SMOKE")
assert not gate(True,25565,"127.0.0.1",0,0,1,"SMOKE")
assert not gate(True,0,"0.0.0.0",0,0,1,"SMOKE")
assert not gate(True,0,"127.0.0.1",0,0,4,"SMOKE")
assert not gate(True,0,"127.0.0.1",0,0,1,"PLAYER")
assert not gate(True,0,"127.0.0.1",0,0,1,"SMOKE",other=True)
assert not gate(True,0,"127.0.0.1",0,0,1,"SMOKE",old=True)
assert not gate(True,0,"127.0.0.1",0,0,1,"SMOKE",complete=True)
assert not gate(True,0,"127.0.0.1",0,0,1,"SMOKE",ops=1)
assert not gate(True,0,"127.0.0.1",0,0,1,"SMOKE",status=True)
assert not gate(True,0,"127.0.0.1",0,0,1,"SMOKE",jmx=True)
assert not gate(True,0,"127.0.0.1",0,0,1,"SMOKE",auth=False)
assert not gate(True,0,"127.0.0.1",0,0,1,"SMOKE",enforced=False)
assert not gate(False,25565,"0.0.0.0",0,0,4,"PLAYER")
assert not gate(False,25565,"0.0.0.0",1,0,4,"SMOKE")
assert 'private final boolean smoke=Boolean.getBoolean(P+"smoke")' in s
assert 'props.serverPort==(smoke?0:25565)' in s and 'expectedIp=smoke?"127.0.0.1":"0.0.0.0"' in s
assert 'smoke?!props.enableStatus&&!props.enableJmxMonitoring&&players.getWhiteListNames().length==0&&players.getPlayerCount()==0&&level.players().isEmpty()' in s
assert 'String seal=smoke?".rail-player-host-smoke-seal":".rail-player-host-seal"' in s
assert 'must(!exists(smoke?".rail-player-host-seal":".rail-player-host-smoke-seal")&&!exists(".smoke-complete"))' in s
assert 'if(smoke)must(!exists(".hub-ready")&&!exists(".safety-ready"))' in s
assert 'if(smoke){p.connection.disconnect(Component.literal("Smoke fermé sans joueurs."));if(scoped)disable();return;}' in s
assert 'if(smoke){e.setCanceled(true);e.setCancellationResult(InteractionResult.SUCCESS)' in s
assert 'if(smoke)System.out.printf("TLC_RAIL_PLAYER_HOST_SMOKE_READY' in s
assert 'else System.out.println("TLC_RAIL_PLAYER_HOST_READY")' in s
assert 'must(smokeSamples==0||fresh);safety(false);hub(false)' in s
assert s.index('save();journal(".smoke-complete"')<s.index('TLC_RAIL_PLAYER_HOST_SMOKE_PASS')
print("PASS 19 closed/player mode matrix cases and source gating/order checks (not native runtime)")
