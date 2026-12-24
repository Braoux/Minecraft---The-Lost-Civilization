"""Exact union candidate for server proof; experimental client alternative is not a release.
No downloads at import, no modifications to old packs, no redistribution."""
import hashlib,io,json,re,tomllib
from pathlib import Path
from zipfile import ZipFile
from urllib.parse import urlsplit
from closed_pack import ROOT,need
from audit import audit,SODIUM

# Verified independent bank oracles; nested high seas is included in Deep Seas.
MODS={'create':'6.0.10','sable':'2.0.6','aeronautics_bundled':'1.3.3','create_submarine':'3.4.8',
      'create_high_seas':'0.1.2','immersive_aircraft':'1.7.0+1.21.1','ad_astra':'1.16.26',
      'resourcefullib':'3.0.12','resourcefulconfig':'3.0.11','common_storage_lib':'0.0.10'}
CORE_NAMES={'create-1.21.1-6.0.10.jar','sable-neoforge-1.21.1-2.0.6.jar','create-aeronautics-bundled-1.21.1-1.3.3.jar'}
def profile(root=ROOT):
    data=audit(root);projects=data['projects'];need(len(projects)==10 and SODIUM in projects,'candidate membership')
    server={}
    for project,record in sorted(projects.items()):
        entry=record['artifact'];name=entry['path'].split('/')[1]
        if project==SODIUM:
            need(entry['env']=={'client':'required','server':'unsupported'},'Sodium side');continue
        need(entry['env']=={'client':'required','server':'required'},'new side rules')
        need(name not in server,'duplicate jar');server[name]=entry
    need(len(server)==9 and CORE_NAMES<=set(server),'exact server union')
    return server,projects[SODIUM]['artifact']
def verify_bytes(name,entry,raw):
    need(name==entry['path'].split('/')[1] and len(raw)==entry['fileSize'] and len(raw)<=64<<20,'artifact size')
    for key in ('sha1','sha512'):need(hashlib.new(key,raw).hexdigest()==entry['hashes'][key],'artifact digest')
def inspect(name,raw):
    # Bound metadata and embedded archive inspection, never extract or run code.
    ids=set();required_sodium=set();sodium_edges=[];count=0;total=0
    def jar(data,depth):
        nonlocal count,total
        count+=1;total+=len(data);need(depth<=4 and count<=128 and total<=256<<20,'nested budget')
        with ZipFile(io.BytesIO(data)) as z:
            infos=z.infolist();need(len(infos)<=50000 and len({i.filename for i in infos})==len(infos),'zip members')
            names={i.filename:i for i in infos}
            def read(n,cap):
                need(n in names and 0<names[n].file_size<=cap,'metadata member')
                return z.read(n)
            for meta in ('META-INF/neoforge.mods.toml','META-INF/mods.toml'):
                if meta not in names:continue
                doc=tomllib.loads(read(meta,1<<20).decode('utf-8'))
                for mod in doc.get('mods',[]):
                    mid=mod.get('modId');need(isinstance(mid,str) and re.fullmatch(r'[a-z0-9_]{2,64}',mid),'mod id');ids.add(mid)
                for owner,entries in doc.get('dependencies',{}).items():
                    for e in entries:
                        if e.get('modId')!='sodium':continue
                        typ=e.get('type','required' if e.get('mandatory',True) else 'optional')
                        side=e.get('side','BOTH');need(typ in {'required','optional','incompatible','discouraged'} and side in {'CLIENT','SERVER','BOTH'},'sodium edge')
                        if typ=='required' and side in {'CLIENT','BOTH'}:required_sodium.add(owner)
                        sodium_edges.append({'owner':owner,'type':typ,'side':side,'range':e.get('versionRange','')})
            nested=[n for n in names if n.startswith('META-INF/jarjar/') and n.endswith('.jar')]
            need(len(nested)<=64,'nested count')
            for n in sorted(nested):jar(read(n,64<<20),depth+1)
    jar(raw,0)
    need(ids,'jar without declared mod id')
    return {'name':name,'mod_ids':sorted(ids),'nested_jars':count-1,'client_requires_sodium':sorted(required_sodium),'sodium_edges':sodium_edges}
def prefetch(extra,r,mods,root=ROOT):
    server,hold=profile(root);reports=[]
    for name,e in server.items():
        p=mods/name
        if name in CORE_NAMES:
            raw=p.read_bytes()
        else:
            url=e['downloads'][0];need(urlsplit(url).netloc=='cdn.modrinth.com','host')
            raw=r.fetch(url,'cdn.modrinth.com',64<<20)
        verify_bytes(name,e,raw)
        if name not in CORE_NAMES:r.exclusive(p,raw)
        reports.append(inspect(name,raw))
    need({p.name for p in mods.iterdir()}==set(server),'server files')
    need(set(MODS)<={mid for report in reports for mid in report['mod_ids']},'required declared mods absent')
    # Retrieve Sodium metadata only in an independent scratch location. It is
    # never put on server or client candidate; no automatic removal from history.
    name=hold['path'].split('/')[1];raw=r.fetch(hold['downloads'][0],'cdn.modrinth.com',64<<20);verify_bytes(name,hold,raw)
    extra.mkdir();r.exclusive(extra/name,raw)
    held=inspect(name,raw);need('sodium' in held['mod_ids'],'hold metadata')
    requires=sorted({x for report in reports for x in report['client_requires_sodium']})
    status={'server_jars':len(server),'expected_loaded_mods':len(MODS),'declared_mod_ids':len({mid for r in reports for mid in r['mod_ids']}),
       'client_sodium_dependency_count':len(requires),'sodium_edges':[x for report in reports for x in report['sodium_edges']],
       'client_candidate_without_sodium':'metadata-only-unqualified' if not requires else 'refused-required-sodium'}
    # Report only bounded metadata, not jars or sensitive values.
    print('TLC_UNIFIED_UNION_METADATA '+json.dumps(status,sort_keys=True,separators=(',',':')),flush=True)
    return server,status
def check(mods,server):
    need({p.name for p in mods.iterdir()}==set(server),'server membership')
    for name,e in server.items():
        p=mods/name;need(p.is_file() and p.resolve()==p and p.stat().st_nlink==1,'jar scope')
        verify_bytes(name,e,p.read_bytes())
