"""Inert one-file pack extension candidate; no installer, event or launch."""
from pathlib import Path
import hashlib,json
KEY='data/tlc_unified/dimension/weather_test.json'
PIN='9552d630d4ad0a0dce2144ff9641a1114449d533950d7aa54f6af621330bb2a4'
def add_weather(existing,root=Path(__file__).resolve().parent):
    # All previously reviewed bytes remain exactly intact.
    if KEY in existing or 'pack.mcmeta' not in existing:raise ValueError('existing pack')
    src=root/KEY
    if not src.is_file() or src.is_symlink() or src.resolve()!=src or src.stat().st_nlink!=1:raise ValueError('dimension file')
    raw=src.read_bytes()
    if len(raw)>1024 or hashlib.sha256(raw).hexdigest()!=PIN:raise ValueError('dimension pin')
    result=dict(existing);result[KEY]=raw
    return result
