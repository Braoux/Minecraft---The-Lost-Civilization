#!/usr/bin/env python3
"""Build a reference-only Playlab 0.1.1 ZIP from the exact frozen 0.1.0 payload plus reviewed fixes."""
import argparse,hashlib,io,json,runpy,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OLD=ROOT/"tools/reproduce-playlab-010.py"
LAB_SHA="b599390431479ff8f2e77ec21a75c9bd5987f6afd6c3ce3e6e4444640ea124bf"
README_SHA="c77f2aeecdc718c424ce2349e2eb91e113a5b472e0651641c53067c6f151e799"
BASE_SOURCE="47f1ccef41931ca5ce7697ba2ba58a13bafc2396"
def sha(b):return hashlib.sha256(b).hexdigest()
def need(v): 
 if not v:raise ValueError("release payload mismatch")
def build(source):
 # Existing independently reviewed builder verifies pinned original descriptor/files.
 old=runpy.run_path(str(OLD));d,files=old["contents"](source)
 need(d["source_commit"]==BASE_SOURCE and len(files)==30)
 lab=old["read_exact"](ROOT,"lab/playable/lab.py");need(sha(lab)==LAB_SHA)
 readme=old["read_exact"](ROOT,"lab/playable/releases/core-0.1.1-prequalification/LIRE-MOI.txt")
 need(sha(readme)==README_SHA)
 files["lab/playable/lab.py"]=lab;files["LIRE-MOI.txt"]=readme
 # Preserve exact all other old payloads; replace historical embedded manifest with new revision.
 summary={k:v for k,v in d.items() if k not in {"human_result","zip_entries","zip_bytes","zip_sha256","files","version","status"}}
 summary.update(version="0.1.1-prequalification",status="historical-server-prequalified-windows-config-fix-player-trial-pending",base_zip_sha256=d["zip_sha256"],fix_issue=406,files={n:sha(v) for n,v in sorted(files.items()) if n!="LAB-RELEASE.json"})
 files["LAB-RELEASE.json"]=(json.dumps(summary,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode()
 need(len(files)==30 and len(summary["files"])==29)
 blob=old["archive_bytes"](files);old["verify_zip"](blob,files)
 need(blob==old["archive_bytes"](files))  # same runtime reproducibility, not cross-zlib claim
 return blob
def main():
 p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--out",type=Path);a=p.parse_args()
 blob=build(a.source.resolve())
 if a.out:
  with a.out.open("xb") as f:f.write(blob)
 print(json.dumps({"version":"0.1.1-prequalification","bytes":len(blob),"sha256":sha(blob),"entries":30,"runtime_tested":False},sort_keys=True))
if __name__=="__main__":main()
