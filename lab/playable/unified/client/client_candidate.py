"""Exact client candidate lock, dev menu proof only.
No account login, game server connection or redistribution."""
import hashlib,io,json,re,sys
from pathlib import Path
from urllib.parse import urlsplit,unquote
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'native'))
from union_profile import profile,verify_bytes,inspect,MODS
from closed_pack import ROOT,need

PROJECT='AANobbMI'
VERSION='S3DUMfBo'
FILENAME='sodium-neoforge-0.8.12+mc1.21.1.jar'
VERSION_NAME='mc1.21.1-0.8.12-neoforge'
# Exact public artifact metadata read back in 51540153283.
PUBLISHED_SIZE=1291418
PUBLISHED_HASHES={'sha1':'762251ab3d6825d5accfd89c3f02f1145376105e','sha512':'2a689e1b1e16acc790c011b42ec21958956207c3b49cb99cb5c006e639786adf1cc36559f9840e2c1d27485c00da9712d34020fa4279eb6810eaa54bf20b19b0'}
URL='https://cdn.modrinth.com/data/AANobbMI/versions/S3DUMfBo/sodium-neoforge-0.8.12%2Bmc1.21.1.jar'

def replacement(metadata):
    need(metadata['id']==VERSION and metadata['project_id']==PROJECT and metadata['version_type']=='release'
         and metadata['game_versions']==['1.21.1'] and 'neoforge' in metadata['loaders'],'published version identity')
    need(metadata['version_number']==VERSION_NAME,'version number')
    fs=[x for x in metadata['files'] if x['filename']==FILENAME and x['primary'] is True];need(len(fs)==1,'version file')
    f=fs[0];u=urlsplit(f['url'])
    need(u.scheme=='https' and u.netloc=='cdn.modrinth.com' and unquote(u.path)==unquote(urlsplit(URL).path) and not u.query and not u.fragment,'published URL')
    need(type(f['size']) is int and 0<f['size']<=4<<20,'size')
    hashes=f['hashes'];need(set(hashes)=={'sha1','sha512'} and re.fullmatch('[a-f0-9]{40}',hashes['sha1']) and re.fullmatch('[a-f0-9]{128}',hashes['sha512']),'metadata hashes')
    need(f['size']==PUBLISHED_SIZE and hashes==PUBLISHED_HASHES,'observed public artifact pin')
    return {'path':'mods/'+FILENAME,'fileSize':f['size'],'hashes':hashes,'env':{'client':'required','server':'unsupported'},'downloads':[URL]}
def lock(server,sodium):
    need(len(server)==9 and sodium['path']=='mods/'+FILENAME and sodium['env']=={'client':'required','server':'unsupported'},'candidate scope')
    files=[*server.values(),sodium];need(len({e['path'] for e in files})==10,'unique files')
    return {'formatVersion':1,'game':'minecraft','versionId':'tlc-unified-experimental-dev-0.1.0','name':'TLC Unified — candidat DEV NON JOUEUR','summary':'Exact client candidate. No release or gameplay qualification.',
            'files':sorted(files,key=lambda e:e['path']),'dependencies':{'minecraft':'1.21.1','neoforge':'21.1.268'}}
def prefetch(dest,fetch,root=ROOT):
    server,old=profile(root);dest.mkdir(parents=True)
    metadata=json.loads(fetch('https://api.modrinth.com/v2/version/'+VERSION,'api.modrinth.com',1<<20))
    sodium=replacement(metadata);need(old['path']!=sodium['path'],'historical sodium unchanged')
    index=lock(server,sodium);reports=[]
    for e in index['files']:
        name=e['path'].split('/')[1];raw=fetch(e['downloads'][0],'cdn.modrinth.com',64<<20)
        verify_bytes(name,e,raw);reports.append(inspect(name,raw))
        with (dest/name).open('xb') as f:f.write(raw)
    need(set(MODS)|{'sodium'}<={m for r in reports for m in r['mod_ids']},'declared identities')
    # Only public file metadata and hash, no bundled JARs.
    print('TLC_UNIFIED_CLIENT_CANDIDATE '+json.dumps(sodium,sort_keys=True,separators=(',',':')),flush=True)
    return index
def verify(dest,index):
    need({p.name for p in dest.iterdir()}=={e['path'].split('/')[1] for e in index['files']},'client membership')
    for e in index['files']:
        name=e['path'].split('/')[1];p=dest/name
        need(p.is_file() and p.resolve()==p and p.stat().st_nlink==1,'client input');verify_bytes(name,e,p.read_bytes())
def pack_bytes(index):
    buf=io.BytesIO()
    with ZipFile(buf,'w',compression=ZIP_DEFLATED) as z:
        z.writestr(ZipInfo('modrinth.index.json',(1980,1,1,0,0,0)),(json.dumps(index,sort_keys=True,separators=(',',':'))+'\n').encode(),compress_type=ZIP_DEFLATED)
    return buf.getvalue()
