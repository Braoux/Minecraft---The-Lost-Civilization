"""Offline audit of the published profile references. Never starts or builds a playable pack."""
import base64, hashlib, io, json, re, zipfile
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / 'lab/playable'
RUNTIME = {'minecraft': '1.21.1', 'neoforge': '21.1.268'}
EXACT = {
    'create': 'tests/train290-seed/player-docker/tlc-lab-core.mrpack.base64',
    'rail': 'tests/train290-seed/player-docker/tlc-lab-core.mrpack.base64',
    'ground': 'tests/train290-seed/player-docker/tlc-lab-core.mrpack.base64',
    'train': 'tests/train290-seed/player-docker/tlc-lab-core.mrpack.base64',
    'crew120': 'tests/crew120-train-seed/player-docker/tlc-lab-core.mrpack.base64',
    'naval': 'lab/playable/naval294/tlc-naval294.mrpack.base64',
    'sub415': 'lab/playable/submarine415/tlc-sub415.mrpack.base64',
    'adastra-stock': 'lab/playable/adastra-stock/tlc-ad-astra-stock.mrpack.base64',
}
CIVIL = 'tests/civilair-player-release/modrinth.index.json'
SODIUM = 'AANobbMI'


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def load_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def read_pack(path, expected):
    raw = base64.b64decode(b''.join(path.read_bytes().split()), validate=True)
    need(hashlib.sha256(raw).hexdigest() == expected, 'pack hash mismatch')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(z.namelist() == ['modrinth.index.json'], 'unexpected pack entries')
        need(z.infolist()[0].file_size <= 65536, 'oversize index')
        return json.loads(z.read('modrinth.index.json'))


def artifact(entry):
    need(set(entry) == {'path','fileSize','hashes','env','downloads'}, 'entry fields')
    path = entry['path']
    need(re.fullmatch(r'mods/[A-Za-z0-9._+\-]+\.jar',path), 'jar path')
    need(type(entry['fileSize']) is int and entry['fileSize'] > 0, 'size')
    need(set(entry['hashes']) == {'sha1','sha512'}, 'hash fields')
    for key,n in [('sha1',40),('sha512',128)]:
        need(re.fullmatch('[a-f0-9]{%d}' % n,entry['hashes'][key]), 'hash')
    need(set(entry['env']) == {'client','server'} and all(v in {'required','optional','unsupported'} for v in entry['env'].values()), 'side')
    need(len(entry['downloads']) == 1, 'download count')
    u = urlsplit(entry['downloads'][0]); m = re.fullmatch(r'/data/([A-Za-z0-9]{8})/versions/([A-Za-z0-9]{8})/([^/]+)',u.path)
    need(u.scheme=='https' and u.netloc=='cdn.modrinth.com' and not u.query and not u.fragment and m and unquote(m[3]) == path.split('/')[1], 'download source')
    return m[1]


def collect(indexes):
    by_project = {}
    by_path = {}
    for profile,index in sorted(indexes.items()):
        need(index['formatVersion']==1 and index['game']=='minecraft' and index['dependencies']==RUNTIME, 'runtime mismatch')
        need(len(index['files'])>0, 'empty index')
        seen=set()
        for entry in index['files']:
            project=artifact(entry)
            need(project not in seen, 'duplicate project in profile');seen.add(project)
            need(by_path.setdefault(entry['path'],project)==project,'path collision')
            record=by_project.setdefault(project,{'artifact':entry,'profiles':[]})
            need(record['artifact']==entry, 'conflicting versions or side rules: '+project)
            record['profiles'].append(profile)
    return by_project


def audit(root=ROOT):
    selector=load_json(root/'lab/playable/selector/profiles.json');profiles=selector['profiles']
    need(len(profiles)==len({p['id'] for p in profiles}), 'duplicate profile')
    need({p['id'] for p in profiles}==set(EXACT)|{'civilair'}, 'unreviewed profiles')
    indexes={}; evidence={}
    for profile in profiles:
        pid=profile['id']; expected=profile['files'][profile['mrpack']]['sha256']
        if pid in EXACT:
            indexes[pid]=read_pack(root/EXACT[pid],expected)
            evidence[pid]={'scope':'exact-pack-bytes','sha256':expected}
        else:
            indexes[pid]=load_json(root/CIVIL)
            # Cross-check source against the exact release input lock. Do not claim
            # mrpack bytes: only the source and artifact hashes are available here.
            lock=load_json(root/'lab/playable/civilair/CIVILAIR-INPUTS.json')['runtime']
            need(lock['client_core_mrpack_sha256']==expected,'civil release hash')
            entries=indexes[pid]['files'];need(len(entries)==1,'civil files')
            e=entries[0]; a=lock['core_artifacts'][e['path'].split('/')[1]]
            need(e['fileSize']==a['bytes'] and all(e['hashes'][k]==a[k] for k in ('sha1','sha512')),'civil lock mismatch')
            evidence[pid]={'scope':'source-and-release-artifact-lock-only','expected_pack_sha256':expected}
    mods=collect(indexes)
    need(SODIUM in mods and mods[SODIUM]['artifact']['env']=={'client':'required','server':'unsupported'},'Sodium review changed')
    return {'schema':1,'scope':'offline-inventory-not-a-modpack','release_allowed':False,'runtime':RUNTIME,
            'profiles':evidence,'projects':mods,
            'blockers':['Veil 4.3.2 and Sodium 0.6.13 client hold (#361/#3/#282); no automatic drop/update',
                        'Civilair exact delivered pack bytes not reconstructed; artifact lock matches source',
                        'Combined runtime, client, internal/Jar-in-Jar mod IDs, licenses and mixins not qualified',
                        'Independent fixture hosts must be adapted; do not merge saves or global game rules']}

if __name__=='__main__':
    print(json.dumps(audit(),ensure_ascii=False,indent=2,sort_keys=True))
