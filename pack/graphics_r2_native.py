#!/usr/bin/env python3
"""Owner-triggered, isolated software-GL menu smoke; not a player/GPU proof."""
import hashlib
import os
from pathlib import Path
import re
import shutil
import sys
import tomllib
from urllib.parse import urlsplit

import build_graphics_r2 as graphic
sys.path.insert(0, str(graphic.ROOT / 'lab/playable/unified/client'))
import run_dev as dev
from union_profile import MODS

PROFILES = (*graphic.PROFILES, graphic.LAB)
BASE = {'minecraft':'1.21.1', 'neoforge':'21.1.268', 'create':'6.0.10',
        'sable':'2.0.6', 'aeronautics_bundled':'1.3.3', 'sodium':'0.8.12+mc1.21.1',
        'ferritecore':'7.0.3'}
NATURE = {'particular':'1.6.3', 'entity_texture_features':'7.2.11',
          'entity_model_features':'3.3.17', 'lambdynlights':'4.8.12+1.21.1'}
SKY = {'betterclouds':'1.13.11+1.21.1-neoforge',
       'yet_another_config_lib_v3':'3.8.2+1.21.1-neoforge'}
PACK = 'file/FreshAnimations_v1.11.3_1.20+.zip'
stage = 'gate'

def need(ok):
    if not ok: raise RuntimeError('refused')

def versions(profile):
    need(profile in PROFILES)
    result = dict(BASE)
    if profile != 'fluide': result.update(NATURE)
    if profile == graphic.LAB: result.update(MODS)
    if profile in ('immersion','qualite','panorama'): result['particlerain'] = '4.0.5'
    if profile in ('qualite','panorama'): result.update(SKY)
    if profile == 'panorama': result['distanthorizons'] = '3.3.2'
    return result

def marker(profile):
    return (f'TLC_GRAPHICS_R2_MENU_PASS profile={profile} frames=40 '
            f'resourcepack={int(profile != "fluide")} world=0 connection=0 account=0 gpu_qualified=0')

def java_source(source, profile):
    checks = 'boolean mods=' + '&&'.join(f'mod("{m}","{v}")' for m,v in versions(profile).items()) + ';'
    source,n = re.subn(r'boolean mods=.*?;', checks, source, count=1, flags=re.S)
    need(n==1 and source.count(dev.MARK.decode())==1)
    source = source.replace(dev.MARK.decode(), marker(profile))
    anchor = 'if(++frames==40){'
    need(source.count(anchor)==1)
    check = '' if profile=='fluide' else (
        f'if(!mc.getResourcePackRepository().getSelectedIds().contains("{PACK}"))'
        '{done=true;System.out.println("TLC_UNIFIED_CLIENT_REFUSED stage=resourcepack");mc.stop();return;}')
    return source.replace(anchor, anchor+check)

def gate(lab,profile):
    e=os.environ
    need(profile in PROFILES and e.get('TLC_GRAPHICS_R2_ARMED')=='yes'
         and e.get('GITHUB_ACTIONS')=='true' and e.get('RUNNER_ENVIRONMENT')=='github-hosted'
         and e.get('RUNNER_OS')=='Linux' and e.get('GITHUB_REPOSITORY')=='Braoux/Minecraft---The-Lost-Civilization'
         and e.get('GITHUB_ACTOR')=='Braoux' and e.get('GITHUB_TRIGGERING_ACTOR')=='Braoux'
         and e.get('GITHUB_RUN_ATTEMPT')=='1' and os.getuid()!=0)
    need((e.get('GITHUB_EVENT_NAME'),e.get('GITHUB_REF')) in {
        ('push','refs/heads/feat/graphics-r2-native'),('workflow_dispatch','refs/heads/main')})
    head=e.get('GITHUB_SHA','')
    need(re.fullmatch('[a-f0-9]{40}',head) and dev.c.git('rev-parse','HEAD')==head
         and not dev.c.git('status','--porcelain'))
    temp=Path(e['RUNNER_TEMP']).resolve()
    need(lab.is_absolute() and lab.resolve()==lab and lab.parent==temp and
         lab.name.startswith('tlc-graphics-r2.') and lab.is_dir() and not list(lab.iterdir()))

def verify(run,index):
    for folder in ('mods','resourcepacks'):
        expected={e['path'].split('/')[1]:e for e in index['files'] if e['path'].startswith(folder+'/')}
        path=run/folder
        need(path.resolve()==path and path.is_dir() and set(p.name for p in path.iterdir())==set(expected))
        for name,e in expected.items():
            p=path/name
            need(p.is_file() and p.resolve()==p and p.stat().st_nlink==1 and p.stat().st_size==e['fileSize'])
            raw=p.read_bytes()
            need(all(hashlib.new(a,raw).hexdigest()==v for a,v in e['hashes'].items()))

def fetch(run,index):
    for folder in ('mods','resourcepacks'): (run/folder).mkdir()
    for e in index['files']:
        url=e['downloads'][0];u=urlsplit(url)
        need(u.scheme=='https' and u.netloc=='cdn.modrinth.com' and not u.query and not u.fragment)
        raw=dev.r.fetch(url,'cdn.modrinth.com',64<<20)
        need(len(raw)==e['fileSize'] and all(hashlib.new(a,raw).hexdigest()==v for a,v in e['hashes'].items()))
        dev.r.exclusive(run/e['path'],raw)
    verify(run,index)

def check_configs(run,profile):
    if profile!='fluide':
        data=tomllib.loads((run/'config/lambdynlights.toml').read_text())
        need(data['mode']==('fancy' if profile in ('qualite','panorama') else 'fast')
             and data['light_sources']['water_sensitive_check'] is True)
    if profile=='panorama':
        data=tomllib.loads((run/'config/DistantHorizons.toml').read_text())
        need(data['common']['worldGenerator']['generatorPlan']=='DISABLED'
             and data['common']['worldGenerator']['chunkGeneratorMode']=='PRE_EXISTING_ONLY'
             and data['client']['advanced']['graphics']['quality']['lodChunkRenderDistanceRadius']==64
             and data['client']['advanced']['autoUpdater']['enableAutoUpdater'] is False
             and data['client']['advanced']['autoUpdater']['enableSilentUpdates'] is False)

def main(lab,profile):
    global stage
    gate(lab,profile);os.umask(0o077)
    stage='tools'
    java=Path(os.environ['JAVA_HOME_21_X64']).resolve()
    need((java/'bin/javac').is_file() and all(shutil.which(x) for x in ('curl','unzip','Xvfb','xauth','python3','sudo','unshare')))
    home=lab/'home';home.mkdir();gh=lab/'gradle-home';gh.mkdir()
    env={'HOME':str(home),'GRADLE_USER_HOME':str(gh),'JAVA_HOME':str(java),
         'PATH':f'{java}/bin:/usr/bin:/bin','LANG':'C.UTF-8'}
    stage='project';project=lab/'project';project.mkdir()
    for n in ('settings.gradle','build.gradle'):shutil.copyfile(dev.HERE/n,project/n)
    shutil.copytree(dev.HERE/'src',project/'src')
    src=next((project/'src').rglob('ClientMenuProof.java'))
    src.write_text(java_source(src.read_text(),profile))
    run=project/'run';run.mkdir()
    index=graphic.index_for(*graphic.load(),profile);fetch(run,index)
    for n,data in graphic.client_overrides(profile).items():
        p=run/n.removeprefix('client-overrides/');p.parent.mkdir(parents=True,exist_ok=True)
        if p.name=='options.txt':data+='fullscreen:false\nonboardAccessibility:true\n'
        dev.r.exclusive(p,data.encode())
    stage='gradle_download';z=lab/'gradle.zip'
    q,abort,raw=dev.bounded(['curl','-fsSL','--retry','2','--max-time','150',
                            'https://services.gradle.org/distributions/gradle-9.2.1-bin.zip','-o',str(z)],
                           lab,env,lab/'gradle-download.log',180)
    need(q==0 and abort is None and dev.r.sha(z)==dev.GRADLE_SHA)
    q,abort,raw=dev.bounded(['unzip','-q',str(z),'-d',str(lab)],lab,env,lab/'gradle-unzip.log',90)
    gradle=lab/'gradle-9.2.1/bin/gradle';need(q==0 and abort is None and gradle.is_file())
    stage='dev_prefetch'
    base=[str(gradle),'-p',str(project),'--no-daemon','--max-workers=2']
    for offline,seconds,log in (([],900,'prefetch.log'),(['--offline'],240,'offline.log')):
        q,abort,raw=dev.bounded(base+offline+['classes','prepareClientRun','tlcPrefetchRuntimeClasspath'],
                               project,env,lab/log,seconds)
        if q!=0 or abort:dev.diagnostics(raw);need(False)
    verify(run,index)
    stage='pre_render_scope'
    dev.run_root(run);dev.absent_paths(run,dev.SERVER_PATHS);dev.absent_paths(run,dev.ACCOUNT_PATHS)
    dev.saves_state(run,allow_empty=False)
    stage='render'
    cmd=['timeout','--kill-after=15s','360s','sudo','-n','unshare','--net','--pid','--fork',
         '--kill-child','--mount-proc','/bin/bash','-c',dev.NS,'tlc-dev-client',
         str(os.getuid()),str(os.getgid()),str(home),str(gh),str(java),str(gradle),str(project)]
    q,abort,raw=dev.bounded(cmd,project,env,lab/'render-private.log',390,24<<20)
    # Reuse the exact historical marker grammar only after substituting the
    # new unique marker in this process's captured output (never in a log).
    mark=marker(profile).encode()
    route=dev.render_markers(raw.replace(mark,dev.MARK)) if raw.count(mark)==1 and dev.MARK not in raw else None
    if q!=0 or abort or route is None:
        print(f'TLC_GRAPHICS_R2_NOT_PROVEN profile={profile} exit={q} reason={abort or "marker_or_exit"}',flush=True)
        dev.diagnostics(raw)
        latest=dev.private_diagnostic_log(run/'logs'/'latest.log')
        if latest:dev.report_fingerprints(latest,'latest')
        need(False)
    stage='post_render'
    verify(run,index);dev.run_root(run);dev.absent_paths(run,dev.SERVER_PATHS);dev.absent_paths(run,dev.ACCOUNT_PATHS)
    dev.saves_state(run,allow_empty=True);check_configs(run,profile)
    if 'pressure' in route:need(dev.pressure_config_ok(dev.private_diagnostic_log(run/'config/create_submarine-server.toml',65536)))
    print(marker(profile),flush=True)
    print(f'TLC_GRAPHICS_R2_DEV_COMPLETE profile={profile} exact_files={len(index["files"])} clean_exit=1 route={route} release=0',flush=True)

if __name__=='__main__':
    try:need(len(sys.argv)==3);main(Path(sys.argv[1]),sys.argv[2])
    except Exception as error:
        print(f'TLC_GRAPHICS_R2_NATIVE_REFUSED stage={stage} kind={dev.exception_kind(error)}',file=sys.stderr,flush=True)
        raise SystemExit(2)
