"""Locked schema7 local image entrypoint; no runtime without reviewed package."""
import os
from pathlib import Path
import stock7_local_owner as owner
import owner_inputs as i
ENTRY_ACTIVE=False

def main():
    owner.need(ENTRY_ACTIVE and owner.LOCAL_ACTIVE)
    i.verify_prepared(i.PREP,i.RELEASE)
    java=Path(os.environ.get('JAVA_HOME','/opt/java/openjdk')).resolve()
    return owner.run_owner(Path('/data'),i.PREP,i.RELEASE,java,os.environ.get('TLC_SESSION_UUID',''),owner.names_input(os.environ.get('TLC_PLAYERS','')))

if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception:print('TLC_LOCAL_OWNER_REFUSED',flush=True);raise SystemExit(2)
