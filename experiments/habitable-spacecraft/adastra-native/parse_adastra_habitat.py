"""Finite private log parser. No raw fields, lines, or exception messages exported."""
import re
MAX_LOG=8<<20
P='TLC_ADASTRA_HABITAT_'
LOGGER=re.compile(r'^\[[^\r\n\]]{1,100}\](?: \[[^\r\n\]]{1,240}\]){1,3}: (?:\[[^\r\n\]]{1,240}\]: )?(TLC_ADASTRA_HABITAT_[A-Za-z0-9_= .-]+)$')
REFUSED=re.compile(r'REFUSED stage=(scope|world|fixture|cold_supply|oxygen|sas_isolation|reoxygenation)')
N=P+'NAMESPACE_LOOPBACK_ONLY'
SEED=P+'SEED_PASS rooms=2 native_o2=1 water_used=1 coal_used=1 native_energy=1 sas_isolated=1 reoxygenated=1 players=0'
COLD=P+'COLD_PASS rooms=2 supply_retained=1 native_o2=1 native_consumption=1 players=0'
PHASES=(('namespace',rb'TLC_ADASTRA_HABITAT_NAMESPACE_LOOPBACK_ONLY'),('loader',rb'ModLauncher running|Loading Minecraft|Discovering mod files'),('mixin',rb'SpongePowered MIXIN Subsystem|Preparing mixins'),('server_boot',rb'Starting minecraft server version'),('world_prepare',rb'Preparing level|Preparing start region'),('native_scope',rb'TLC_ADASTRA_HABITAT_SCOPE mode=(?:seed|cold) players=0'),('native_evidence',rb'TLC_ADASTRA_HABITAT_(?:SEED_PASS|COLD_PASS)'))
SIGNATURES=(('mixin_target',rb'InvalidInjectionException|InjectionError|could not find any targets matching|Critical injection failure|InvalidMixinException|MixinApplyError|MixinTransformerError'),('loader_dependency',rb'Missing or unsupported mandatory dependencies|ModLoadingException|ModLoadingIssue|DuplicateModsFoundException|MissingModsException|Mod resolution failed'),('wrong_distribution',rb'Attempted to load class .* for invalid dist|Invalid dist|DIST_CLIENT'),('linkage',rb'NoClassDefFoundError|ClassNotFoundException|NoSuchMethodError|NoSuchFieldError|IncompatibleClassChangeError|VerifyError|AbstractMethodError'),('native_library',rb'UnsatisfiedLinkError|ServiceConfigurationError'),('registry',rb'Failed to load registries|Registry loading errors|Failed to load datapacks|Unbound values in registry'),('jvm',rb'UnsupportedClassVersionError|Could not create the Java Virtual Machine|Could not reserve enough space'),('resources',rb'OutOfMemoryError|No space left on device|Disk quota exceeded'),('native_guard',rb'TLC_ADASTRA_HABITAT_REFUSED stage='))
def diagnostic(raw,rc):
    if len(raw)>MAX_LOG:return 'phase=unknown signature=log_limit'
    try:raw.decode('utf-8','strict')
    except UnicodeError:return 'phase=unknown signature=log_encoding'
    phase='unknown'
    for key,pattern in PHASES:
        if re.search(pattern,raw,re.I):phase=key
    sig=next((key for key,pattern in SIGNATURES if re.search(pattern,raw,re.I|re.M)),None)
    return 'phase='+phase+' signature='+(sig or ('protocol' if rc==0 else 'unknown_failure'))
def parse(raw,rc,mode):
    if len(raw)>MAX_LOG or mode not in ('seed','cold'):return False,[]
    try:lines=raw.decode('utf-8','strict').splitlines()
    except UnicodeError:return False,[]
    marks=[];indices=[];expect=[N,P+f'SCOPE mode={mode} players=0',SEED if mode=='seed' else COLD]
    for i,line in enumerate(lines):
        if re.search('joined the game|logged in with entity id',line,re.I):return False,[]
        if line.startswith(P):v=line
        elif m:=LOGGER.fullmatch(line):v=m[1]
        elif P in line:return False,[]
        else:continue
        if v not in expect and not REFUSED.fullmatch(v[len(P):]):return False,[]
        marks.append(v);indices.append(i)
    if rc!=0 or marks!=expect:return False,marks
    stop=[i for i in range(indices[-1]+1,len(lines)) if re.search(r'\bStopping server\b',lines[i])]
    saved=[i for i in range(stop[0]+1,len(lines)) if re.search(r'\bAll dimensions are saved\b',lines[i])] if len(stop)==1 else []
    return len(saved)==1,marks
