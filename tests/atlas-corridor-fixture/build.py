"""Generate two noncanonical atlas presets from an explicitly pinned local vanilla resources JAR.
No Mojang resources are retained in the repository. No server starts, no world is read or written.
"""
import argparse,copy,hashlib,io,json,pathlib,re,zipfile
NS='tlc_atlas:public_corridor_fixture/'
BASE='data/tlc_atlas/worldgen/'
def need(v,m):
 if not v:raise ValueError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def raw(v):return (json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
def fn(t,a,b):return {'type':'minecraft:'+t,'argument1':a,'argument2':b}
def add(a,b):return fn('add',a,b)
def mul(a,b):return fn('mul',a,b)
def cache(arg):return {'type':'minecraft:cache_2d','argument':arg}
def rewrite(x,changes):
 if isinstance(x,str):return changes.get(x,x)
 if isinstance(x,list):return [rewrite(y,changes)for y in x]
 if isinstance(x,dict):return {k:rewrite(y,changes)for k,y in x.items()}
 return x
def build(source,expected_sha,dest):
 need(re.fullmatch(r'[0-9a-f]{64}',expected_sha),'resource checksum format')
 need(source.is_file()and not source.is_symlink(),'ordinary resource file')
 with source.open('rb') as f:resource=f.read(128*1024*1024+1)
 need(0<len(resource)<=128*1024*1024 and sha(resource)==expected_sha,'resource checksum and size')
 need(not dest.exists(),'fresh destination')
 # Entirely fictional field: no author map, no campaign conditions; profile rises gently on an arbitrary axis.
 size=33;spacing=32;lo=-512;fade=128
 heights=[80+max(0,min(8,(x-16)//2)) for z in range(size)for x in range(size)]
 field={'type':'tlc_atlas:heightfield_v1','min_x':lo,'min_z':lo,'size':size,'spacing':spacing,'fade':fade,'heights':heights}
 out={'pack.mcmeta':{'pack':{'pack_format':48,'description':'TLC synthetic corridor fixture, not a campaign'}}}
 def put(sub,value):out[BASE+sub+'.json']=value
 def den(name,value):put('density_function/public_corridor_fixture/'+name,value)
 def mix(a,b):return cache(add(mul(NS+'weight',a),mul(add(1.,mul(-1.,NS+'weight')),b)))
 for key in ('offset','weight','continents'):den(key,field|{'mode':key})
 den('blended_offset',mix(NS+'offset','minecraft:overworld/offset'));den('blended_continents',mix(NS+'continents','minecraft:overworld/continents'));den('blended_factor',mix(6.,'minecraft:overworld/factor'));den('blended_jaggedness',mix(0.,'minecraft:overworld/jaggedness'))
 with zipfile.ZipFile(io.BytesIO(resource))as z:
  def v(p):
   name='data/minecraft/worldgen/'+p+'.json';need(z.getinfo(name).file_size<2_000_000,'resource limit')
   return json.loads(z.read(name))
  den('depth',rewrite(v('density_function/overworld/depth'),{'minecraft:overworld/offset':NS+'blended_offset'}))
  changes={'minecraft:overworld/depth':NS+'depth','minecraft:overworld/factor':NS+'blended_factor','minecraft:overworld/jaggedness':NS+'blended_jaggedness'}
  sloped=rewrite(v('density_function/overworld/sloped_cheese'),changes)
  need(sloped.get('argument2')=='minecraft:overworld/base_3d_noise','source density shape')
  den('sloped_cheese',sloped)
  old=v('noise_settings/overworld');base=copy.deepcopy(old)
  changes|={'minecraft:overworld/sloped_cheese':NS+'sloped_cheese','minecraft:overworld/continents':NS+'blended_continents'}
  base['noise_router']=rewrite(old['noise_router'],changes)
  need(sorted(k for k in old['noise_router']if old['noise_router'][k]!=base['noise_router'][k])==['continents','depth','final_density','initial_density_without_jaggedness'],'source noise keys')
  need(all(base[k]==old[k]for k in old if k!='noise_router'),'source scope')
  put('noise_settings/public_corridor_control',base)
  w={'type':'tlc_atlas:corridor_weight_v1','start_x':64,'axis_z':64,'heights':[81,81,82,82,82,83,83,84,84]}
  den('corridor_weight',w)
  changed=copy.deepcopy(sloped);changed['argument2']=mul('minecraft:overworld/base_3d_noise',add(1.,mul(-1.,NS+'corridor_weight')))
  den('sloped_cheese_candidate',changed)
  candidate=copy.deepcopy(base);candidate['noise_router']=rewrite(base['noise_router'],{NS+'sloped_cheese':NS+'sloped_cheese_candidate'})
  need(rewrite(candidate,{NS+'sloped_cheese_candidate':NS+'sloped_cheese'})==base,'one density branch')
  put('noise_settings/public_corridor_candidate',candidate)
  control=v('world_preset/normal');candidate_preset=copy.deepcopy(control)
  for obj,name in [(control,'control'),(candidate_preset,'candidate')]:
   obj['dimensions']['minecraft:overworld']['generator']['settings']='tlc_atlas:public_corridor_'+name
   put('world_preset/public_corridor_'+name,obj)
 with zipfile.ZipFile(dest,'x',zipfile.ZIP_DEFLATED)as z:
  for name,value in sorted(out.items()):
   i=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,raw(value))
 with zipfile.ZipFile(dest)as z:need(z.testzip()is None and set(z.namelist())==set(out),'archive')
 return {'schema':1,'kind':'public noncanonical synthetic A/B pack, unlaunched','sourceSHA256':expected_sha,'packSHA256':sha(dest.read_bytes()),'entryCount':len(out),'presets':['tlc_atlas:public_corridor_control','tlc_atlas:public_corridor_candidate'],'limits':'No actual native generation or movement. The resource checksum only pins caller-approved local bytes, not Minecraft compatibility.'}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--resources',type=pathlib.Path,required=True);p.add_argument('--sha256',required=True);p.add_argument('--output',type=pathlib.Path,required=True);a=p.parse_args();print(json.dumps(build(a.resources,a.sha256,a.output),indent=2))
