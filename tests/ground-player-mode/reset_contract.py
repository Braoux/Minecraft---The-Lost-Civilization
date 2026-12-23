"""Fixed launcher handshake, no clone, deletion, or process start in this candidate."""
import hashlib,re,uuid,stat
from pathlib import Path
ACTIVATION_REVIEWED=False
def need(v):
    if not v:raise ValueError("reset refused")
def canonical(p):
    p=Path(p);need(p.is_absolute() and p.resolve()==p and p.is_dir())
    return p
def read_pin(p,h):
    need(re.fullmatch(r'[0-9a-f]{64}',h) and p.resolve()==p and p.is_file())
    st=p.lstat();need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size<=512)
    with p.open('rb') as f:b=f.read(513)
    need(len(b)<=512 and hashlib.sha256(b).hexdigest()==h)
    return b
def plan_reset(*,old_world,control,new_root,new_id,archive_sha,body_uuid,request_sha,stop_sha):
    old=canonical(old_world);ctl=canonical(control);dest=canonical(new_root)
    paths=(old,ctl,dest)
    need(all(a!=b and not a.is_relative_to(b) and not b.is_relative_to(a) for i,a in enumerate(paths) for b in paths[i+1:]))
    need(re.fullmatch(r'[a-z0-9]{16,48}',new_id) and re.fullmatch(r'[a-f0-9]{64}',archive_sha))
    need(str(uuid.UUID(body_uuid))==body_uuid)
    new=dest/('ground-'+new_id)
    need(not new.exists() and not new.is_symlink())
    common=f'schema=1\narchive_sha256={archive_sha}\nuuid={body_uuid}\n'
    need(read_pin(ctl/'reset.request',request_sha)==common.encode('ascii'))
    # This receipt MUST be generated only by the independent launcher after
    # actual clean shutdown + owned process-group disappearance. It is not
    # the in-game request and does not prove a stop without trusted provenance.
    need(read_pin(ctl/'clean-stop.txt',stop_sha)==(common+'clean_stop=1\nowned_group_absent=1\n').encode('ascii'))
    return {'status':'review-required','old_world':old,'new_world':new,'archive_sha256':archive_sha}
def materialize_reset(**kwargs):
    # No runtime or clone in this unreviewed candidate. Future adapter must
    # verify exact full archive and extract to exclusive fresh root, retain old.
    need(ACTIVATION_REVIEWED)
    raise NotImplementedError('reviewed clone adapter required')
