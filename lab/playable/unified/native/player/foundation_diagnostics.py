"""Finite build phases and fixed diagnostics; never disclose raw Docker output.
Material change from initial foundation: explicit observed local apt-fetch
failure may use exact reviewed dpkg order, only if package DB remains identical.
"""
import re
PREFIX='TLC_FOUNDATION_STAGE '
STAGES=('base_arch','base_java','base_ca','base_scratch','snapshot_keyring','noble_download','noble_hash','noble_signature',
'noble_updates_download','noble_updates_hash','noble_updates_signature','noble_security_download','noble_security_hash','noble_security_signature',
'deb_libpython3_stdlib','deb_libpython312_minimal','deb_libpython312_stdlib','deb_media_types','deb_netbase','deb_python3',
'deb_python3_minimal','deb_python312','deb_python312_minimal','inventory_before','apt_install',
'apt_fallback_guard','dpkg_phase1','dpkg_phase2','dpkg_phase3','inventory_after','python_version','javac_version','owner_group','owner_user','owner_dirs','owner_permissions','ready')
# BuildKit --progress=plain: "#7 0.123 <output>". Exact output only, not
# RUN command summaries or shell xtrace ("+ printf ...").
OUTPUT=re.compile(rb'^(?:#[0-9]{1,5} [0-9]+(?:\.[0-9]+)? )?(TLC_FOUNDATION_[A-Z_]+) ([a-z0-9_]{1,48})\r?$')
DERIVED_TAIL='# Hosted no-actor foundation only: no code, archive, credential, or Java host copied into image.\nUSER 10000:10000\nWORKDIR /opt/tlc\nENTRYPOINT ["java"]\n'
def mark(stage):
    assert stage in STAGES
    return "    && printf '%s\\n' '"+PREFIX+stage+"' \\\n"
def derive(original):
    """Deterministic derivation: exact original download/signature/SHA cmds,
    add only receipts and guarded no-download local dpkg fallback.
    """
    prefix=original.decode('ascii').split('COPY --chown=10000:10000 source /opt/tlc/source',1)[0]
    assert prefix.endswith('chown tlc:tlc /opt/tlc /data\n')
    s=prefix+DERIVED_TAIL
    targets=[
      ('base_arch','    && test "$(dpkg --print-architecture)"'),
      ('base_java','    && test "$JAVA_VERSION"'),
      ('base_ca','    && test "$(dpkg-query -W -f=\''),
      ('base_scratch','    && mkdir -m 0700 /tmp/tlc-foundation'),
      ('snapshot_keyring','    && test -r /usr/share/keyrings/ubuntu-archive-keyring.gpg'),
      ('noble_download','    && curl --fail --silent --show-error --location --proto "=https" --proto-redir "=https" --max-time 120 -o noble-InRelease'),
      ('noble_hash','    && printf "%s\\n" "cdb2f31d809f589719a53c6ad15f255b27569c4059542ada282aaa21b8e164b0  noble-InRelease"'),
      ('noble_signature','    && gpgv --keyring /usr/share/keyrings/ubuntu-archive-keyring.gpg noble-InRelease'),
      ('noble_updates_download','    && curl --fail --silent --show-error --location --proto "=https" --proto-redir "=https" --max-time 120 -o noble-updates-InRelease'),
      ('noble_updates_hash','    && printf "%s\\n" "94e614dbf7974b1e9826957011eddf84570f4dad681b1182dbaa4c3b31345d1f  noble-updates-InRelease"'),
      ('noble_updates_signature','    && gpgv --keyring /usr/share/keyrings/ubuntu-archive-keyring.gpg noble-updates-InRelease'),
      ('noble_security_download','    && curl --fail --silent --show-error --location --proto "=https" --proto-redir "=https" --max-time 120 -o noble-security-InRelease'),
      ('noble_security_hash','    && printf "%s\\n" "a25b6ce52452f729025a06045ecbe9a1641c966f8e0797ea9c0b8ae92e077790  noble-security-InRelease"'),
      ('noble_security_signature','    && gpgv --keyring /usr/share/keyrings/ubuntu-archive-keyring.gpg noble-security-InRelease')]
    for stage,file in zip(('deb_libpython3_stdlib','deb_libpython312_minimal','deb_libpython312_stdlib','deb_media_types','deb_netbase','deb_python3','deb_python3_minimal','deb_python312','deb_python312_minimal'),('libpython3-stdlib_','libpython3.12-minimal_','libpython3.12-stdlib_','media-types_','netbase_','python3_','python3-minimal_','python3.12_','python3.12-minimal_')):
        targets.append((stage,'    && curl --fail --silent --show-error --location --proto "=https" --proto-redir "=https" --max-time 120 -o '+file))
    for stage,target in targets:
        assert s.count(target)==1,(stage,s.count(target))
        s=s.replace(target,mark(stage)+target,1)
    before="    && dpkg-query -W -f='${db:Status-Abbrev}\\t${Package}=${Version}\\n' | awk '$1 == \"ii\" {print $2}' | LC_ALL=C sort > before \\\n"
    assert s.count(before)==1
    s=s.replace(before,mark('inventory_before')+before+
        "    && dpkg-query -W -f='${db:Status-Abbrev}\\t${binary:Package}=${Version}\\n' > before-all-raw \\\n"
        "    && LC_ALL=C sort before-all-raw > before-all \\\n"
        "    && test -s before-all \\\n"
        "    && dpkg --audit > before-audit \\\n"
        "    && test ! -s before-audit \\\n",1)
    apt='    && apt-get -o Dir::Etc::sourcelist=/dev/null -o Dir::Etc::sourceparts=- -y --no-install-recommends --no-download install /tmp/tlc-foundation/*.deb \\\n'
    assert s.count(apt)==1
    fallback=mark('apt_install')+"""    && if LC_ALL=C apt-get -o Dir::Etc::sourcelist=/dev/null -o Dir::Etc::sourceparts=- -y --no-install-recommends --no-download install /tmp/tlc-foundation/*.deb > apt-private.log 2>&1; then \\
         printf '%s\\n' 'TLC_FOUNDATION_APT_RESULT local_apt_ok'; \\
       else \\
         printf '%s\\n' 'TLC_FOUNDATION_STAGE apt_fallback_guard'; \\
         if ! grep -Eq '^E: Unable to fetch some archives(,.*)?$' apt-private.log; then \\
           printf '%s\\n' 'TLC_FOUNDATION_APT_RESULT unexpected_error'; exit 1; \\
         fi; \\
         grep '^E:' apt-private.log > apt-errors || exit 1; \\
         if grep -Ev '^E: (Unable to fetch some archives(,.*)?|Failed to fetch .*)$' apt-errors > other-errors; then \\
           printf '%s\\n' 'TLC_FOUNDATION_APT_RESULT unexpected_error'; exit 1; \\
         else test "$?" -eq 1 || exit 1; fi; \\
         dpkg-query -W -f='${db:Status-Abbrev}\\t${binary:Package}=${Version}\\n'  > failed-all-raw || exit 1; \\
         LC_ALL=C sort failed-all-raw > failed-all || exit 1; \\
         cmp before-all failed-all || exit 1; dpkg --audit > failed-audit || exit 1; test ! -s failed-audit || exit 1; \\
         printf '%s\\n' 'TLC_FOUNDATION_APT_RESULT fetch_refused_clean_db'; \\
         printf '%s\\n' 'TLC_FOUNDATION_STAGE dpkg_phase1'; \\
         dpkg -i libpython3.12-minimal_3.12.3-1ubuntu0.19_amd64.deb python3.12-minimal_3.12.3-1ubuntu0.19_amd64.deb || exit 1; \\
         printf '%s\\n' 'TLC_FOUNDATION_STAGE dpkg_phase2'; \\
         dpkg -i python3-minimal_3.12.3-0ubuntu2.1_amd64.deb media-types_10.1.0_all.deb netbase_6.4_all.deb libpython3.12-stdlib_3.12.3-1ubuntu0.19_amd64.deb python3.12_3.12.3-1ubuntu0.19_amd64.deb libpython3-stdlib_3.12.3-0ubuntu2.1_amd64.deb || exit 1; \\
         printf '%s\\n' 'TLC_FOUNDATION_STAGE dpkg_phase3'; \\
         dpkg -i python3_3.12.3-0ubuntu2.1_amd64.deb || exit 1; \\
         printf '%s\\n' 'TLC_FOUNDATION_APT_RESULT dpkg_fallback_ok'; \\
       fi \\
"""
    s=s.replace(apt,fallback,1)
    targets=[('inventory_after',"    && dpkg-query -W -f='${db:Status-Abbrev}\\t${Package}=${Version}\\n' | awk '$1 == \"ii\" {print $2}' | LC_ALL=C sort > after"),
      ('python_version','    && test "$(python3 --version)"'),
      ('javac_version','    && test "$(javac -version 2>&1)"'),
      ('owner_group','    && groupadd -g 10000 tlc'),
      ('owner_user','    && useradd -u 10000 -g 10000 -m tlc'),
      ('owner_dirs','    && mkdir -p /opt/tlc /data'),
      ('owner_permissions','    && chown tlc:tlc /opt/tlc /data')]
    for stage,target in targets:
        assert s.count(target)==1
        s=s.replace(target,mark(stage)+target,1)
    s=s.replace('    && chown tlc:tlc /opt/tlc /data\n','    && chown tlc:tlc /opt/tlc /data \\\n    && printf \'%s\\n\' \'TLC_FOUNDATION_STAGE ready\'\n')
    return s.encode('ascii')
def summarize(raw,cap=16<<20):
    if type(raw) is not bytes or len(raw)>cap:return ('log_bound','unknown','none')
    phases=[];apt=[]
    for line in raw.splitlines():
        m=OUTPUT.fullmatch(line)
        if not m:continue
        kind,value=m[1].decode('ascii'),m[2].decode('ascii')
        if kind=='TLC_FOUNDATION_STAGE' and value in STAGES:phases.append(value)
        if kind=='TLC_FOUNDATION_APT_RESULT' and value in ('local_apt_ok','unexpected_error','fetch_refused_clean_db','dpkg_fallback_ok'):apt.append(value)
    if phases and (len(phases)>len(STAGES) or len(set(phases))!=len(phases) or list(map(STAGES.index,phases))!=sorted(map(STAGES.index,phases))):
        return ('marker_order','unknown','none')
    phase=phases[-1] if phases else 'no_run_marker'
    result=apt[-1] if apt else 'none'
    # Fixed non-sensitive category only; not a diagnosis beyond observed text.
    low=raw.lower()
    cause='unknown'
    for needles,label in (
      ((b'manifest unknown',b'no matching manifest',b'failed to resolve source metadata'),'base_manifest'),
      ((b'tls handshake timeout',b'certificate verify failed',b'x509:'),'tls'),
      ((b'could not resolve host',b'no such host',b'temporary failure resolving'),'dns'),
      ((b'curl: (22)',b'http response code said error'),'http'),
      ((b'curl: (28)',b'operation timed out'),'download_timeout'),
      ((b'sha256sum: warning:',b'checksum did not match',b'failed open or read'),'checksum'),
      ((b'gpgv: bad signature',b'gpgv: can\'t check signature',b'gpgv: signature verification failed'),'signature'),
      ((b'gpgv: not found',b'curl: not found'),'tool_missing'),
      ((b'dpkg: error',b'errors were encountered while processing'),'dpkg'),
      ((b'failed to solve',b'non-zero code'),'build_exit')):
      if any(x in low for x in needles):cause=label;break
    return phase,cause,result
