"""One fixed read-only check in exact owned container namespace.
No Docker, network mutation, listener, identities or raw output.
The owner independently reobserves transport before classifying a clean stop.
"""
from pathlib import Path
import re
CAP=1<<20
def inspect_table(raw,ipv6=False):
    if type(raw) is not bytes or not 0<len(raw)<=CAP:return None
    rows=raw.splitlines();remote=b'remote_address' if ipv6 else b'rem_address'
    if not rows or rows[0].split()[:4]!=[b'sl',b'local_address',remote,b'st']:return None
    listeners=[]
    for row in rows[1:]:
        f=row.split()
        if len(f)<4 or re.fullmatch(rb'[0-9]+:',f[0]) is None or re.fullmatch(rb'[0-9A-F]{2}',f[3]) is None:return None
        pattern=rb'[0-9A-F]{'+(b'32' if ipv6 else b'8')+rb'}:[0-9A-F]{4}'
        if not all(re.fullmatch(pattern,addr) for addr in f[1:3]):return None
        a,b=(int(addr.rsplit(b':',1)[1],16) for addr in f[1:3])
        if a not in (25565,25566) and b not in (25565,25566):continue
        state=f[3]
        if state==b'0A' and a==25565:listeners.append((ipv6,f[1],f[2]));continue
        if state not in (b'06',b'07'):return None
    return listeners
def closed(tcp,tcp6):
    v4=inspect_table(tcp);v6=inspect_table(tcp6,True)
    return v4 is not None and v6 is not None and v4+v6==[(False,b'0100007F:63DD',b'00000000:0000')]
def read(path):
    with path.open('rb') as f:return f.read(CAP+1)
def main():
    try:
        if closed(read(Path('/proc/net/tcp')),read(Path('/proc/net/tcp6'))):
            print('TLC_STOCK7_TRANSPORT_CLOSED',flush=True);return 0
    except (OSError,ValueError):pass
    return 2
if __name__=='__main__':raise SystemExit(main())
