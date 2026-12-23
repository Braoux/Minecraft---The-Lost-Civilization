"""Offline deterministic bundle materializer, not a downloader or launcher.

All inputs supplied in memory from authorized exact private ZIPs and a verified
release manifest. No filesystem writes, extraction, network or process launch.
Do NOT treat caller-supplied catalog or selector pins as trusted proof; caller
must verify the immutable release descriptor/source before invoking build.
"""
import hashlib,io,json,re,stat,zipfile
from pathlib import PurePosixPath

SELECTOR_FILES={"Ouvrir-Selecteur.cmd","README.md","profiles.json","selector.py","session_report.py","report_receipt.py","README-SESSION-REPORT.md"}
MAX_FILE=64<<20
MAX_TOTAL=96<<20
MAX_MEMBERS=512
class Refused(ValueError):pass
def need(test,reason):
    if not test:raise Refused(reason)
def sha(b):return hashlib.sha256(b).hexdigest()
def exact(data,meta):
    need(type(data) is bytes and type(meta) is dict and type(meta.get("bytes")) is int and 0<=meta["bytes"]<=MAX_FILE and len(data)==meta["bytes"] and re.fullmatch(r"[a-f0-9]{64}",meta.get("sha256","")) and sha(data)==meta["sha256"],"PIN")
def safe_name(n):
    need(type(n) is str and 0<len(n)<=240,"PATH")
    p=PurePosixPath(n)
    need(not p.is_absolute() and p.parts and n=="/".join(p.parts),"PATH")
    reserved={"con","prn","aux","nul",*["com"+str(i) for i in range(1,10)],*["lpt"+str(i) for i in range(1,10)]}
    need(all(re.fullmatch(r"[A-Za-z0-9._+-]+",x) and x not in (".","..") and not x.endswith(".") and x.split(".",1)[0].lower() not in reserved for x in p.parts),"PATH")
    return n
def no_alias_tree(names):
    paths={}
    file_set=set(names)
    need(len(file_set)==len(names),"DUP")
    for n in names:
        safe_name(n);p=PurePosixPath(n)
        for q in (p,*p.parents):
            if str(q)==".":continue
            k=str(q).casefold()
            need(k not in paths or paths[k]==str(q),"CASE_ALIAS")
            paths[k]=str(q)
        need(not any(str(q) in file_set for q in p.parents),"FILE_DIR_ALIAS")
def unpack_verified(raw,profile):
    exact(raw,profile["archive"])
    expected=profile["files"]
    need(type(expected) is dict and 0<len(expected)<=256,"MANIFEST")
    no_alias_tree(list(expected))
    out={}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos=z.infolist()
        need(len(infos)==len(expected) and set(i.filename for i in infos)==set(expected),"MEMBERS")
        no_alias_tree([i.filename for i in infos])
        total=0
        for i in infos:
            mode=(i.external_attr>>16)&0xFFFF
            need(i.orig_filename==i.filename and not i.is_dir() and stat.S_IFMT(mode) in (0,stat.S_IFREG) and not (i.external_attr & 0x10) and not (i.flag_bits & 1),"TYPE")
            m=expected[i.filename]
            need(type(m.get("bytes")) is int and 0<=i.file_size==m["bytes"]<=MAX_FILE and i.compress_size<=len(raw),"SIZE")
            total+=i.file_size;need(total<=MAX_TOTAL,"TOTAL")
            with z.open(i) as f:
                data=f.read(i.file_size+1)
                need(len(data)==i.file_size and not f.read(1),"SIZE")
            exact(data,m);out[i.filename]=data
        need(z.testzip() is None,"CRC")
    return out
def build(selector,selector_pins,lab_archives):
    """Return canonical ZIP bytes; caller independently authorizes input pins."""
    try:
        need(type(selector) is dict and set(selector)==SELECTOR_FILES and set(selector_pins)==SELECTOR_FILES,"SELECTOR")
        for n,b in selector.items():exact(b,selector_pins[n])
        cat=json.loads(selector["profiles.json"])
        need(set(cat)=={"schema","profiles"} and cat["schema"]==1 and type(cat["profiles"]) is list and 1<=len(cat["profiles"])<=16,"CATALOG")
        need(b'CATALOG_SHA="'+sha(selector["profiles.json"]).encode("ascii")+b'"' in selector["selector.py"],"CATALOG_PIN")
        for name,pin in (("session_report.py",b'REPORTER_SHA'),("report_receipt.py",b'RECEIPT_SHA')):
            need(pin+b'="'+sha(selector[name]).encode('ascii')+b'"' in selector['selector.py'],"REPORT_PIN")
        profiles=cat["profiles"];ids=[p["id"] for p in profiles]
        need(all(type(i) is str and re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,48}",i) for i in ids) and len(ids)==len(set(ids)),"IDS")
        need(type(lab_archives) is dict and set(lab_archives)==set(ids),"ARCHIVES")
        out=dict(selector);total=sum(len(b) for b in out.values())
        for p in profiles:
            pairs=unpack_verified(lab_archives[p["id"]],p)
            for name,b in pairs.items():
                dest="labs/"+p["id"]+"/"+name
                need(dest not in out,"DUP");out[dest]=b;total+=len(b)
                need(total<=MAX_TOTAL and len(out)<=MAX_MEMBERS,"TOTAL")
        no_alias_tree(list(out))
        target=io.BytesIO()
        with zipfile.ZipFile(target,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=9,allowZip64=False) as z:
            for n in sorted(out):
                i=zipfile.ZipInfo(n,date_time=(2026,1,1,0,0,0));i.create_system=3;i.external_attr=(stat.S_IFREG|0o644)<<16
                z.writestr(i,out[n],compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
        result=target.getvalue()
        with zipfile.ZipFile(io.BytesIO(result)) as z:
            need(z.namelist()==sorted(out) and z.testzip() is None,"SELF_VERIFY")
            for n,b in out.items():need(z.read(n)==b,"SELF_VERIFY")
        return result
    except (KeyError,TypeError,AttributeError,RuntimeError,zipfile.BadZipFile,UnicodeError,OSError) as exc:
        raise Refused("INPUT") from None
