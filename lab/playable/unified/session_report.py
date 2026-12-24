#!/usr/bin/env python3
"""Aggregate one lab session journal. No game/world access or readiness promotion.

The future native player host must emit this journal; this command only
aggregates supplied observations and manual feedback, not runtime proof.
"""
import argparse
import datetime as dt
import json
import os
import re
from pathlib import Path
from uuid import UUID

HERE=Path(__file__).resolve().parent
LIMIT=2<<20
MAX_EVENTS=4096
OUTCOMES={'pass','fail','blocked','skipped'}
SOURCES={'player_feedback','server_observation'}
REASONS={'completed','user_stop','server_stop','error'}
NATIVE_KIND='unified_native_player_host'
# Keep the schema-1 native kind and legacy rows unchanged. New stock
# station checks describe transit only, not a station or player qualification.
# The plan's 'space' ID refers here to the surface fixture, never spaceflight.
STOCK_TRANSIT_IDS=('ground','train','crew120','naval','sub415','civilair','space','discovery','camp')
NATIVE_CHECKS={'create':{'enter','return','reset'},'rail':{'enter','return','reset'},
               **{station:{'enter','return'} for station in STOCK_TRANSIT_IDS}}
NATIVE_OUTCOMES={'pass','fail','blocked'}
NATIVE_END_REASONS={'server_stop','error'}
ID=re.compile(r'[a-z][a-z0-9_-]{0,63}')
SHA=re.compile(r'[a-f0-9]{64}')

def need(value,message):
    if not value:raise ValueError(message)

def fields(record,expected):
    need(type(record) is dict and set(record)==set(expected),'invalid event fields')

def uuid(value):
    need(type(value) is str and str(UUID(value))==value,'invalid session/world identifier')

def stamp(value):
    need(type(value) is str and re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z',value),'invalid UTC time')
    return dt.datetime.fromisoformat(value.replace('Z','+00:00'))

def station_ids():
    return [s['id'] for s in json.loads((HERE/'plan.json').read_text())['stations']]

def read_journal(path):
    need(path.is_file() and not path.is_symlink() and path.stat().st_size<=LIMIT,'invalid journal')
    with path.open('rb') as f:raw=f.read(LIMIT+1)
    need(0<len(raw)<=LIMIT,'journal size')
    lines=raw.splitlines()
    need(1<=len(lines)<=MAX_EVENTS,'event count')
    def unique(pairs):
        obj={}
        for key,value in pairs:
            need(key not in obj,'duplicate key')
            obj[key]=value
        return obj
    return [json.loads(line,object_pairs_hook=unique) for line in lines]

def aggregate(events):
    need(type(events) is list and 1<=len(events)<=MAX_EVENTS,'event count')
    header=events[0]
    # Legacy supplied journals retain their original contract; native kind has
    # only a finite server-observation vocabulary, never arbitrary player text.
    native=type(header) is dict and 'journal_kind' in header
    fields(header,('event','session','world','profile_sha256','utc','journal_kind') if native else ('event','session','world','profile_sha256','utc'))
    if native:need(header['journal_kind']==NATIVE_KIND,'invalid journal kind')
    need(header['event']=='session_start','missing session start')
    uuid(header['session']);uuid(header['world'])
    if native:need(UUID(header['session']).version==4 and UUID(header['world']).version==4 and header['session']!=header['world'],'invalid synthetic binding')
    need(type(header['profile_sha256']) is str and SHA.fullmatch(header['profile_sha256']),'invalid profile hash')
    start=last=stamp(header['utc'])
    ids=station_ids()
    stations={k:{'station':k,'player_feedback':{},'server_observation':{}} for k in ids}
    reason='interrupted';end=None
    for i,record in enumerate(events[1:],1):
        need(type(record) is dict,'invalid event')
        event=record.get('event')
        if event=='session_end':
            fields(record,('event','utc','reason'))
            need(i==len(events)-1 and record['reason'] in (NATIVE_END_REASONS if native else REASONS),'invalid session end')
            end=stamp(record['utc']);need(end>=last,'event time reversed')
            reason=record['reason'];last=end
            continue
        fields(record,('event','utc','station','source','check','outcome'))
        need(event=='station_result' and record['station'] in stations and record['source'] in SOURCES,'invalid station result')
        check=record['check'];outcome=record['outcome']
        need(type(check) is str and bool(ID.fullmatch(check)) and outcome in OUTCOMES,'invalid check/outcome')
        if native:need(record['source']=='server_observation' and check in NATIVE_CHECKS.get(record['station'],()) and outcome in NATIVE_OUTCOMES,'invalid native observation')
        now=stamp(record['utc']);need(now>=last,'event time reversed');last=now
        previous=stations[record['station']][record['source']].setdefault(check,[])
        previous.append({'utc':record['utc'],'outcome':outcome})
    def state(checks):
        if not checks:return 'not_tested'
        # Preserve retries and failures; summaries describe observations, do not
        # declare an entire station qualified from an arbitrary subset of checks.
        outcomes={attempts[-1]['outcome'] for attempts in checks.values()}
        if 'fail' in outcomes:return 'failed'
        if 'blocked' in outcomes:return 'blocked'
        if outcomes=={'skipped'}:return 'skipped'
        if outcomes=={'pass'}:return 'observed_pass'
        return 'partial'
    rows=[]
    for station in stations.values():
        for source in sorted(SOURCES):
            checks=station[source]
            station[source]={'status':state(checks),'checks':checks}
        rows.append(station)
    report={'schema':1,'scope':'supplied_session_observations_not_release_qualification',
            'session':header['session'],'world':header['world'],'profile_sha256':header['profile_sha256'],
            'started_utc':header['utc'],'ended_utc':events[-1]['utc'] if end else None,
            'last_event_utc':last.strftime('%Y-%m-%dT%H:%M:%SZ'),
            'duration_seconds':int((last-start).total_seconds()),'complete':end is not None,
            'end_reason':reason,'stations':rows,'release_ready':False}
    if native:report['journal_kind']=NATIVE_KIND
    return report

def write_report(dest,report):
    # Exclusive publication: refuse to overwrite a previous session or follow a
    # symlink. Write a private exclusive temporary file then link atomically.
    temp=dest.with_name('.'+dest.name+'.pending')
    fd=os.open(temp,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:
            json.dump(report,f,ensure_ascii=False,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
        os.link(temp,dest,follow_symlinks=False)
    finally:
        temp.unlink()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--journal',required=True,type=Path)
    parser.add_argument('--out',required=True,type=Path)
    args=parser.parse_args()
    try:
        report=aggregate(read_journal(args.journal))
        write_report(args.out,report)
    except (ValueError,TypeError,KeyError,OSError) as exc:
        parser.exit(2,'session report refused: invalid journal or output unavailable\n')
if __name__=='__main__':main()
