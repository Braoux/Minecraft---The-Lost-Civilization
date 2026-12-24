"""Finite private output only: native stock one-shot ascent; no pilot proof."""
import re
MAX_LOG=8<<20
P='TLC_SHIP_SYMMETRIC_'
LOGGER=re.compile(r'^\[[^\r\n\]]{1,100}\](?: \[[^\r\n\]]{1,240}\]){1,3}: (?:\[[^\r\n\]]{1,240}\]: )?(TLC_SHIP_SYMMETRIC_[A-Za-z0-9_= .-]+)$')
REFUSED=re.compile(r'REFUSED stage=(scope|world|assemble|kinetic|mass_center|mass_orientation|ignition|tick_scope|tick_budget|tick_entities|ascent_identity|ascent_engine|ascent_finite|ascent_vertical|ascent_lateral|ascent_fuel|ascent_ignition|ascent_gain|orbit_dimension|orbit_burn|orbit_altitude|orbit_fuel|orbit_cutoff|orbital_hold)')
DIAG=re.compile(r'DIAG failure=(guard|exception|linkage) engine=(unknown|ready|burning|no_nozzle|slow|no_fuel|no_signal|cutoff|emergency) fuel=(unknown|empty|full|spent) signal=(unknown|zero|partial|full) lever=(unknown|on|off|absent) motion=(unknown|orbit|below|near|above) burn=(none|some|sustained) mass=(unknown|centered|offset) orientation=(unknown|upright|tilted)')
N=P+'NAMESPACE_LOOPBACK_ONLY'
MASS=P+'MASS_PASS native_center=1 native_orientation=1'
SEED=P+'SEED_PASS same_uuid=1 blocks=48 native_fuel_spent=1 ascent=1 automatic_orbit=1 cutoff=1 players=0 pilot=0'
PHASES=(('namespace',rb'TLC_SHIP_SYMMETRIC_NAMESPACE_LOOPBACK_ONLY'),('loader',rb'ModLauncher running|Loading Minecraft|Discovering mod files'),('mixin',rb'SpongePowered MIXIN Subsystem|Preparing mixins'),('server_boot',rb'Starting minecraft server version'),('world_prepare',rb'Preparing level|Preparing start region'),('native_scope',rb'TLC_SHIP_SYMMETRIC_SCOPE mode=seed players=0'),('native_evidence',rb'TLC_SHIP_SYMMETRIC_SEED_PASS'))
SIGNATURES=(('mixin_target',rb'InvalidInjectionException|InjectionError|could not find any targets matching|Critical injection failure|InvalidMixinException|MixinApplyError|MixinTransformerError'),('loader_dependency',rb'Missing or unsupported mandatory dependencies|ModLoadingException|ModLoadingIssue|DuplicateModsFoundException|MissingModsException|Mod resolution failed'),('wrong_distribution',rb'Attempted to load class .* for invalid dist|Invalid dist|DIST_CLIENT'),('linkage',rb'NoClassDefFoundError|ClassNotFoundException|NoSuchMethodError|NoSuchFieldError|IncompatibleClassChangeError|VerifyError|AbstractMethodError'),('native_library',rb'UnsatisfiedLinkError|ServiceConfigurationError'),('registry',rb'Failed to load registries|Registry loading errors|Failed to load datapacks|Unbound values in registry'),('jvm',rb'UnsupportedClassVersionError|Could not create the Java Virtual Machine|Could not reserve enough space'),('resources',rb'OutOfMemoryError|No space left on device|Disk quota exceeded'),('native_guard',rb'TLC_SHIP_SYMMETRIC_REFUSED stage='))
def diagnostic(raw,rc):
    if len(raw)>MAX_LOG:return 'phase=unknown signature=log_limit'
    try:raw.decode('utf-8','strict')
    except UnicodeError:return 'phase=unknown signature=log_encoding'
    phase='unknown'
    for key,pattern in PHASES:
        if re.search(pattern,raw,re.I):phase=key
    scope=re.search(rb'TLC_SHIP_SYMMETRIC_SCOPE mode=seed players=0',raw)
    if scope:
        before=raw[:scope.start()];after=raw[scope.end():]
        pattern=next(p for k,p in SIGNATURES if k=='linkage')
        links=' linkage_before_scope='+str(int(bool(re.search(pattern,before,re.I|re.M))))+' linkage_after_scope='+str(int(bool(re.search(pattern,after,re.I|re.M))))
        # Native refusal outranks unrelated earlier optional-linkage warnings. Only our own
        # explicit bounded LinkageError category can identify an own caught linkage.
        try:lines=after.decode('utf-8','strict').splitlines()
        except UnicodeError:return 'phase=unknown signature=log_encoding'
        diagnostics=[];refused=[]
        for line in lines:
            if line.startswith(P):v=line
            elif m:=LOGGER.fullmatch(line):v=m[1]
            else:continue
            if m:=DIAG.fullmatch(v[len(P):]):diagnostics.append(m[1])
            if REFUSED.fullmatch(v[len(P):]):refused.append(v)
        if len(diagnostics)==1 and len(refused)==1:
            return 'phase='+phase+' signature='+{'guard':'native_guard','exception':'native_exception','linkage':'native_linkage'}[diagnostics[0]]+links
        sig=next((key for key,pattern in SIGNATURES if re.search(pattern,after,re.I|re.M)),None)
        return 'phase='+phase+' signature='+(sig or ('protocol' if rc==0 else 'unknown_failure'))+links
    sig=next((key for key,pattern in SIGNATURES if re.search(pattern,raw,re.I|re.M)),None)
    return 'phase='+phase+' signature='+(sig or ('protocol' if rc==0 else 'unknown_failure'))
def parse(raw,rc,mode):
    if len(raw)>MAX_LOG or mode!='seed':return False,[]
    try:lines=raw.decode('utf-8','strict').splitlines()
    except UnicodeError:return False,[]
    marks=[];indices=[];expect=[N,P+f'SCOPE mode={mode} players=0',MASS,SEED]
    for i,line in enumerate(lines):
        if re.search('joined the game|logged in with entity id',line,re.I):return False,[]
        if line.startswith(P):v=line
        elif m:=LOGGER.fullmatch(line):v=m[1]
        elif P in line:return False,[]
        else:continue
        if v not in expect and not REFUSED.fullmatch(v[len(P):]) and not DIAG.fullmatch(v[len(P):]):return False,[]
        marks.append(v);indices.append(i)
    if rc!=0 or marks!=expect:return False,marks
    stop=[i for i in range(indices[-1]+1,len(lines)) if re.search(r'\bStopping server\b',lines[i])]
    saved=[i for i in range(stop[0]+1,len(lines)) if re.search(r'\bAll dimensions are saved\b',lines[i])] if len(stop)==1 else []
    return len(saved)==1,marks
