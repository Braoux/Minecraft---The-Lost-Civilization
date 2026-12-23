#!/usr/bin/env python3
"""Convenience launcher for a qualified lab release; no game/world mutations itself."""
import argparse, re, subprocess, sys
from pathlib import Path

HERE=Path(__file__).resolve().parent

def main():
    parser=argparse.ArgumentParser(description="Lancement du laboratoire TLC dédié.")
    parser.add_argument("action",nargs="?",choices=("start","stop","status"),default="start")
    args=parser.parse_args()
    call=[sys.executable,str(HERE/"lab.py"),args.action]
    if args.action=="start" and not (HERE/".env").exists():
        print("Premier lancement uniquement : pseudos Minecraft Java autorisés (1 à 4), séparés par des virgules.")
        raw=input("Pseudos : ").strip()
        names=raw.split(",")
        if not (1<=len(names)<=4 and all(re.fullmatch(r"[A-Za-z0-9_]{3,16}",x) for x in names) and len({x.lower() for x in names})==len(names)):
            print("Pseudos invalides. Rien n'a été lancé.",file=sys.stderr)
            return 2
        call.extend(["--whitelist",raw])
    return subprocess.run(call,cwd=HERE.parent.parent,check=False).returncode

if __name__=="__main__":
    try:raise SystemExit(main())
    except (OSError, EOFError, KeyboardInterrupt):
        print("Lancement interrompu. Consultez l'état du laboratoire avant de réessayer.",file=sys.stderr)
        raise SystemExit(2)
