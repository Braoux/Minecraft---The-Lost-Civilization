"""Read-only exact artifact receipt download; no runtime, no secret output."""
import hashlib,io,os,re,ssl,stat,sys,urllib.error,urllib.parse,urllib.request,zipfile
from pathlib import Path
ARTIFACT_ID='17774884360'
EXPORT_SOURCE='9db30402e9539ae92463231c18591e5ab4d6893c'
EXPORT_RUN='51605554455'
OUTER_SIZE=2560089
OUTER_SHA='3e82faea7f631371d63e06df0f73832ec1fbedf0772277f2cdaf88e2623070d3'
MEMBERS={'proof.json':(1415,'317532bdbe473a2fd0d2762785aaee9c52d9968f4464ec03e9eb1dd894482ecd'),
'seed.tar.gz':(2558426,'af993b2c8a2cd8c7a2d05ae11ec18f69757cf56d7140c55ab77765198df741b3')}
APPROVED_EXPORT={'schema':5,'stations':11,'source_commit':EXPORT_SOURCE,'source_run':EXPORT_RUN,'proof_sha256':MEMBERS['proof.json'][1]}
BRANCH='refs/heads/ci/546-unified-ground64-stock-owner-waiting-target-trial-once-20261224'
class Refused(ValueError):pass
def need(test,gate):
    if not test:raise Refused(gate)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def decode(raw):
    need(type(raw) is bytes and len(raw)==OUTER_SIZE and sha(raw)==OUTER_SHA,'outer_pin')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        info=z.infolist();need(len(info)==2 and {i.filename for i in info}==set(MEMBERS),'zip_members')
        data={}
        for i in info:
            size,pin=MEMBERS[i.filename]
            need(i.file_size==i.compress_size==size and i.compress_type==zipfile.ZIP_STORED
              and stat.S_ISREG(i.external_attr>>16) and not i.flag_bits&1,'zip_member')
            with z.open(i) as f:b=f.read(size+1)
            need(len(b)==size and sha(b)==pin,'member_pin');data[i.filename]=b
        need(z.testzip() is None,'zip_integrity')
    return data
def write_exact(dest,raw):
    need(dest.is_absolute() and dest.resolve()==dest and dest.parent.is_dir() and not dest.exists() and not dest.is_symlink(),'download_root')
    data=decode(raw);dest.mkdir(mode=0o700)
    for n,b in data.items():
        with os.fdopen(os.open(dest/n,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'wb') as f:f.write(b)
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):return None
def storage_target(url):
    p=urllib.parse.urlsplit(url);h=p.hostname or ''
    need(p.scheme=='https' and p.port in (None,443) and p.username is None and p.password is None and not p.fragment
       and any(h.endswith(suffix) for suffix in ('.blob.core.windows.net','.actions.githubusercontent.com','.githubusercontent.com'))
       and 0<len(url)<=8192,'redirect_scope')
    return url
def download(token):
    need(type(token) is str and 0<len(token)<=4096 and '\n' not in token and '\r' not in token,'read_capability')
    # No proxy inherited and no cross-host Authorization header, no redirects.
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect(),urllib.request.HTTPSHandler(context=ssl.create_default_context()))
    url='https://api.github.com/repos/Braoux/Minecraft---The-Lost-Civilization/actions/artifacts/'+ARTIFACT_ID+'/zip'
    request=urllib.request.Request(url,headers={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','User-Agent':'TLC-exact-seed-read'})
    try:
        with opener.open(request,timeout=30):raise Refused('artifact_redirect')
    except urllib.error.HTTPError as error:
        need(error.code==302,'artifact_redirect')
        location=storage_target(error.headers.get('Location',''))
        error.close()
    # The signed location is private and never printed; this request has no token.
    with opener.open(urllib.request.Request(location,headers={'User-Agent':'TLC-exact-seed-read'}),timeout=120) as response:
        need(response.status==200,'artifact_fetch');return response.read(OUTER_SIZE+1)
def main(dest):
    env=os.environ
    need(env.get('GITHUB_ACTIONS')=='true' and env.get('GITHUB_REPOSITORY')=='Braoux/Minecraft---The-Lost-Civilization'
      and env.get('GITHUB_ACTOR')=='Braoux' and env.get('GITHUB_TRIGGERING_ACTOR')=='Braoux' and env.get('GITHUB_RUN_ATTEMPT')=='1'
      and env.get('RUNNER_ENVIRONMENT')=='github-hosted' and env.get('GITHUB_EVENT_NAME')=='push' and env.get('GITHUB_REF')==BRANCH,'owned_runner')
    token=env.pop('TLC_ACTIONS_READ_TOKEN','')
    try:write_exact(dest,download(token))
    finally:token=None
    print('TLC_NATIVE_WAITING_EXACT_GROUND64_ARTIFACT_READ',flush=True)
if __name__=='__main__':
    try:need(len(sys.argv)==2,'arguments');main(Path(sys.argv[1]))
    except Exception:print('TLC_NATIVE_WAITING_ARTIFACT_REFUSED',file=sys.stderr);raise SystemExit(2)
