"""Read-only preflight for an isolated spacecraft candidate. No download, no execution."""
import argparse,hashlib,io,json,pathlib,tomllib,zipfile
HERE=pathlib.Path(__file__).parent

def require(ok, stage):
    if not ok: raise ValueError(stage)

def check(core, artifact):
    p=json.loads((HERE/'astronautics.lock.json').read_text()); c=core.read_bytes(); a=artifact.read_bytes(); f=p['artifact']
    require(hashlib.sha256(c).hexdigest()==p['core_sha256'],'core drift')
    require(len(a)==f['size'] and all(hashlib.new(h,a).hexdigest()==f[h] for h in ('sha1','sha256','sha512')),'artifact drift')
    require(p['status']=='isolated_spike_only' and all(v is False for k,v in p['evidence'].items() if k!='download_hash_verified'),'activation drift')
    with zipfile.ZipFile(io.BytesIO(a)) as z:
        d=tomllib.loads(z.read('META-INF/neoforge.mods.toml').decode()); require(d['dependencies']['astronautics']==p['dependencies'],'manifest drift')
        n=json.loads(z.read('META-INF/jarjar/metadata.json'))['jars']; require([j['path'] for j in n]==[j['path'] for j in p['nested']],'embedded roster drift')
        for j in p['nested']:
            b=z.read(j['path']); require(len(b)==j['size'] and hashlib.sha256(b).hexdigest()==j['sha256'],'embedded digest drift')
            with zipfile.ZipFile(io.BytesIO(b)) as nested:
                m=tomllib.loads(nested.read('META-INF/neoforge.mods.toml').decode())['mods'][0]
                require((m['modId'],m['version'])==(j['modId'],j['version']),'embedded mod drift')
        mix=json.loads(z.read('astronautics.mixins.json')); require((len(mix['mixins']),len(mix['client']))==(p['mixin_counts']['common'],p['mixin_counts']['client']),'mixin roster drift')
    return 'STATIC_REF_ONLY_PASS'

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--core',type=pathlib.Path,required=True); ap.add_argument('--artifact',type=pathlib.Path,required=True); args=ap.parse_args(); print(check(args.core,args.artifact))
