"""Derive isolated stock7 host and access source from locked stock64 parents.
No owner activation or execution. Only original ground/train target trial may
later be enabled with a fresh exact build, different volume and human proof.
"""
from pathlib import Path
import hashlib
import stock7_lineage as l

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[5]
STOCK64=HERE.parent/'stock64'
CREW=HERE.parents[1]/'crew_airship'
PINS={'UnifiedPlayerHost.java':'185481bd193a51b1ebd8dab3ab318781ba90e5a745e63ab033ed7b82ba5036b8',
      'StockPlayerAccess.java':'dd500be2126e8a68951b6e9ea404990a9dcfaad48f4d87b983fdd39f6ab310d0',
      'StockTransitWitness.java':'4d9255f00c51d260bb6a8e4b962333b7a475c65b33ff80773b03db96ccc20d29'}

def need(ok):
    if not ok:raise ValueError('stock7 owner source refused')
def sha(raw):return hashlib.sha256(raw).hexdigest()
def exact(path,pin):
    need(path.resolve()==path and path.is_file() and not path.is_symlink() and 0<path.stat().st_size<=262144)
    raw=path.read_bytes();need(sha(raw)==pin);return raw
def once(raw,old,new):
    need(raw.count(old)==1);return raw.replace(old,new,1)
def sources():
    host=exact(STOCK64/'UnifiedPlayerHost.java',PINS['UnifiedPlayerHost.java'])
    access=exact(STOCK64/'StockPlayerAccess.java',PINS['StockPlayerAccess.java'])
    transit=exact(CREW/'StockTransitWitness.java',PINS['StockTransitWitness.java'])
    # Different local provenance format, no fake hosted run, no schema5 seal.
    old=b'''        String schema=value("exportSchema"),source=value("exportSource"),run=value("exportRun"),proof=value("exportProof");
        must("5".equals(schema)&&source.matches("[a-f0-9]{40}")&&run.matches("[1-9][0-9]{0,13}")&&proof.matches("[a-f0-9]{64}"));
        if("5".equals(schema))must(source.equals(StockPlayerAccess.ROUTE_PROOF_SOURCE)
            &&run.equals(StockPlayerAccess.ROUTE_PROOF_RUN)&&proof.equals(StockPlayerAccess.ROUTE_PROOF_SHA));
        String text=new String(readBounded(marker,320),StandardCharsets.US_ASCII);String[] line=text.split(" ",-1);
        must(line.length==8&&line[0].equals("TLC_NATIVE_PLAYER_2")&&line[1].equals(worldId.toString())&&line[2].equals(PlayerPins.PROFILE)
            &&line[3].equals(schema)&&line[4].equals(source)&&line[5].equals(run)&&line[6].equals(proof)&&line[7].endsWith("\\n"));
        railId=v4(line[7].strip());must(text.equals("TLC_NATIVE_PLAYER_2 "+worldId+" "+PlayerPins.PROFILE+" "+schema+" "+source+" "+run+" "+proof+" "+railId+"\\n"));
'''
    new=b'''        String schema=value("exportSchema"),source=value("exportSource"),archive=value("exportArchive"),proof=value("exportProof"),provenance=value("exportProvenance");
        must("7".equals(schema)&&source.equals(StockPlayerAccess.ROUTE_PROOF_SOURCE)
            &&archive.equals(StockPlayerAccess.ROUTE_ARCHIVE_SHA)&&proof.equals(StockPlayerAccess.ROUTE_PROOF_SHA)
            &&provenance.equals(StockPlayerAccess.ROUTE_PROVENANCE_SHA));
        String text=new String(readBounded(marker,512),StandardCharsets.US_ASCII);String[] line=text.split(" ",-1);
        must(line.length==9&&line[0].equals("TLC_NATIVE_PLAYER_3")&&line[1].equals(worldId.toString())&&line[2].equals(PlayerPins.PROFILE)
            &&line[3].equals(schema)&&line[4].equals(source)&&line[5].equals(archive)&&line[6].equals(proof)&&line[7].equals(provenance)&&line[8].endsWith("\\n"));
        railId=v4(line[8].strip());must(!railId.equals(worldId)&&text.equals("TLC_NATIVE_PLAYER_3 "+worldId+" "+PlayerPins.PROFILE+" "+schema+" "+source+" "+archive+" "+proof+" "+provenance+" "+railId+"\\n"));
'''
    host=once(host,old,new)
    host=once(host,b'&&"5".equals(schema)',b'&&"7".equals(schema)')
    host=once(host,b'&&StockPlayerAccess.ROUTE_PROOF_RUN.equals(value("stockRouteProofRun"))',b'&&StockPlayerAccess.ROUTE_ARCHIVE_SHA.equals(value("stockRouteProofArchive"))\n                    &&StockPlayerAccess.ROUTE_PROVENANCE_SHA.equals(value("stockRouteProofProvenance"))')
    host=once(host,b'new StockReadback(level,raw,worldId,railId,proof)',b'new StockReadback(level,raw,worldId,railId,archive,proof,provenance,source)')
    host=once(host,b'!stockReadback.ready(StockTransitWitness.Station.TRAIN))return false;',b'!stockReadback.ready(StockTransitWitness.Station.TRAIN)||!stockReadback.crewAirshipReady())return false;')
    # The target trial guard is still ground/train; the new area is read-only
    # startup proof, not another player's route or permissions.
    host=once(host,b'                    trialFixtureObserved=true;',b'                    trialFixtureObserved=true;\n                    System.out.println("TLC_STOCK7_READBACK_WAITING bodies=4 crew_airship_parked=1 players=0 ready=0");')
    access=once(access,b'"9db30402e9539ae92463231c18591e5ab4d6893c"',b'"'+l.SOURCE.encode()+b'"')
    access=once(access,b'static final String ROUTE_PROOF_RUN="51605554455";',b'static final String ROUTE_ARCHIVE_SHA="'+l.ARCHIVE.encode()+b'";\n    static final String ROUTE_PROVENANCE_SHA="'+l.PROVENANCE.encode()+b'";')
    access=once(access,b'"317532bdbe473a2fd0d2762785aaee9c52d9968f4464ec03e9eb1dd894482ecd"',b'"'+l.PROOF.encode()+b'"')
    access=once(access,b'List.of(1760,1823,-1056,-993));}',b'List.of(1760,1823,-1056,-993),List.of(4598,4618,30,55));}')
    need(all(x.count(b'=false;')>0 for x in (host,access)))
    need(b'exportRun' not in host and b'TLC_NATIVE_PLAYER_2' not in host and b'ROUTE_PROOF_RUN' not in host+access)
    need(b'STOCK_ROUTES_ACTIVE=false;' in access and b'TARGET_TRIAL_ACTIVE=false;' in access and b'ACTIVATION=false;' in host)
    return {'UnifiedPlayerHost.java':host,'StockPlayerAccess.java':access,'StockTransitWitness.java':transit}
