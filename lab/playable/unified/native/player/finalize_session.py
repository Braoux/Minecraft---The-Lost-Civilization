#!/usr/bin/env python3
"""Export only the current native lab journal after its owner process has stopped.

No world/log/account access and no clean-save or player qualification claim.
The launcher must supply the independently owned session/world/profile binding.
"""
import json, os, re, stat, sys
from pathlib import Path
from uuid import UUID

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import session_report as report

LIMIT=report.LIMIT

def require(ok):
    if not ok: raise ValueError('invalid native report scope')

def uuid4(n):
    require(type(n) is str and str(UUID(n))==n and UUID(n).version==4)
    return n

def canonical_dir(p):
    require(p.is_absolute() and p.resolve()==p and stat.S_ISDIR(p.lstat().st_mode))
    return p

def stamp(st):
    return (st.st_dev,st.st_ino,st.st_mode,st.st_size,st.st_mtime_ns,st.st_ctime_ns,st.st_nlink)

def journal_bytes(p):
    before=p.lstat()
    require(p.resolve()==p and stat.S_ISREG(before.st_mode) and before.st_nlink==1 and 0<before.st_size<=LIMIT)
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
    try:
        require(stamp(os.fstat(fd))==stamp(before))
        with os.fdopen(fd,'rb',closefd=False) as f:raw=f.read(LIMIT+1)
        require(len(raw)==before.st_size and stamp(os.fstat(fd))==stamp(before) and stamp(p.lstat())==stamp(before))
    finally: os.close(fd)
    return raw

def parse(raw):
    def unique(pairs):
        out={}
        for k,v in pairs:
            require(k not in out);out[k]=v
        return out
    lines=raw.splitlines();require(1<=len(lines)<=report.MAX_EVENTS)
    return [json.loads(line,object_pairs_hook=unique) for line in lines]

def unavailable(session,world,profile,reason):
    return {'schema':1,'scope':'native_session_report_unavailable','session':session,'world':world,
            'profile_sha256':profile,'complete':False,'end_reason':reason,'release_ready':False,
            'stations':[{'station':n,'server_observation':{'status':'not_tested','checks':{}},
                         'player_feedback':{'status':'not_tested','checks':{}}} for n in report.station_ids()]}

def finalize(report_root,out_root,session,world,profile):
    uuid4(session);uuid4(world);require(session!=world and type(profile) is str and re.fullmatch(r'[0-9a-f]{64}',profile))
    # The owner stops/waits on its JVM before invoking this function. Do not
    # infer clean save from a journal terminal or a caller's string argument.
    root=canonical_dir(report_root);dest=canonical_dir(out_root)
    require(root!=dest and root not in dest.parents and dest not in root.parents)
    p=root/('session-'+session)/'events.ndjson'
    try:
        canonical_dir(p.parent);events=parse(journal_bytes(p));h=events[0]
        require(type(h) is dict and h.get('journal_kind')==report.NATIVE_KIND and
                h.get('session')==session and h.get('world')==world and h.get('profile_sha256')==profile)
        result=report.aggregate(events)
    except FileNotFoundError:
        result=unavailable(session,world,profile,'journal_missing')
    except (ValueError,TypeError,KeyError,OSError):
        result=unavailable(session,world,profile,'journal_invalid')
    # Never overwrite a prior result, even if the previous session failed.
    target=dest/('tlc-session-'+session+'.json');report.write_report(target,result)
    return target,result['scope']
