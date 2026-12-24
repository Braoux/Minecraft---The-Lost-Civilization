"""Bounded private native log classifier. No raw fields, lines, or dependency names leave this function."""
import re
MAX_LOG=8<<20
PHASES=(
 ('namespace',rb'TLC_HABITAT_NAMESPACE_LOOPBACK_ONLY'),
 ('loader',rb'ModLauncher running|Loading Minecraft|Discovering mod files'),
 ('mixin',rb'SpongePowered MIXIN Subsystem|Preparing mixins'),
 ('server_boot',rb'Starting minecraft server version'),
 ('world_prepare',rb'Preparing level|Preparing start region'),
 ('native_scope',rb'TLC_HABITAT_SCOPE mode=(?:seed|cold) players=0'),
 ('native_evidence',rb'TLC_HABITAT_(?:SEED_PASS|COLD_PASS)'),
)
# Fixed error tokens only; classify evidence rather than claim causal diagnosis.
SIGNATURES=(
 ('mixin_target',rb'InvalidInjectionException|InjectionError|could not find any targets matching|Critical injection failure|InvalidMixinException|MixinApplyError|MixinTransformerError'),
 ('loader_dependency',rb'Missing or unsupported mandatory dependencies|ModLoadingException|ModLoadingIssue|DuplicateModsFoundException|MissingModsException|Mod resolution failed'),
 ('wrong_distribution',rb'Attempted to load class .* for invalid dist|Invalid dist|DIST_CLIENT'),
 ('linkage',rb'NoClassDefFoundError|ClassNotFoundException|NoSuchMethodError|NoSuchFieldError|IncompatibleClassChangeError|VerifyError|AbstractMethodError'),
 ('native_library',rb'UnsatisfiedLinkError|ServiceConfigurationError'),
 ('registry',rb'Failed to load registries|Registry loading errors|Failed to load datapacks|Unbound values in registry'),
 ('jvm',rb'UnsupportedClassVersionError|Could not create the Java Virtual Machine|Could not reserve enough space'),
 ('resources',rb'OutOfMemoryError|No space left on device|Disk quota exceeded'),
 ('native_guard',rb'TLC_HABITAT_REFUSED stage='),
)
def classify(raw,returncode):
    if len(raw)>MAX_LOG:return 'phase=unknown signature=log_limit'
    try:raw.decode('utf-8','strict')
    except UnicodeError:return 'phase=unknown signature=log_encoding'
    phase='unknown'
    for key,pattern in PHASES:
        if re.search(pattern,raw,re.I):phase=key
    sig=next((key for key,pattern in SIGNATURES if re.search(pattern,raw,re.I|re.M)),None)
    if sig is None:sig='protocol' if returncode==0 else 'unknown_failure'
    return 'phase='+phase+' signature='+sig
