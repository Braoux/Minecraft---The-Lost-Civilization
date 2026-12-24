"""Finite build phases and fixed diagnostics; never disclose raw Docker output.
Material change after observed apt resolver refusal: install the nine exact
verified packages in the reviewed dpkg dependency order. No apt or fallback.
"""
import re
PREFIX='TLC_FOUNDATION_STAGE '
STAGES=('base_arch','base_java','base_ca','base_scratch','snapshot_keyring','noble_download','noble_hash','noble_signature',
'noble_updates_download','noble_updates_hash','noble_updates_signature','noble_security_download','noble_security_hash','noble_security_signature',
'deb_libpython3_stdlib','deb_libpython312_minimal','deb_libpython312_stdlib','deb_media_types','deb_netbase','deb_python3',
'deb_python3_minimal','deb_python312','deb_python312_minimal','inventory_before','before_query','before_full_query','before_audit','before_crosscheck','before_collision','deb_metadata','dpkg_phase1','dpkg_phase2','dpkg_phase3','inventory_after','after_query','after_installed_delta','after_audit','after_full_query','after_full_delta','python_version','javac_version','owner_group','owner_user','owner_dirs','owner_permissions','ready')
# BuildKit --progress=plain: "#7 0.123 <output>". Exact output only, not
# RUN command summaries or shell xtrace ("+ printf ...").
OUTPUT=re.compile(rb'^(?:#[0-9]{1,5} [0-9]+(?:\.[0-9]+)? )?(TLC_FOUNDATION_[A-Z_]+) ([a-z0-9_]{1,48})\r?$')
DERIVED_TAIL='# Hosted no-actor foundation only: no code, archive, credential, or Java host copied into image.\nUSER 10000:10000\nWORKDIR /opt/tlc\nENTRYPOINT ["java"]\n'
def mark(stage):
    assert stage in STAGES
    return "    && printf '%s\\n' '"+PREFIX+stage+"' \\\n"
def derive(original):
    """Deterministic derivation: exact original download/signature/SHA cmds,
    add receipts and exact deterministic local dpkg install.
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
    s=s.replace(before,mark('inventory_before')+before+'    && dpkg-query -W -f=\'${db:Status-Abbrev}\\t${Package}\\t${Architecture}\\t${Version}\\n\' > before-all-raw \\\n    && LC_ALL=C sort before-all-raw > before-all \\\n    && test -s before-all \\\n    && dpkg --audit > before-audit \\\n    && test ! -s before-audit \\\n    && awk -F \'\\t\' \'$1 == "ii " {print $2 "=" $4}\' before-all | LC_ALL=C sort > before-crosscheck \\\n    && cmp before before-crosscheck \\\n    && printf \'%s\\n\' \'libpython3-stdlib\' \'libpython3.12-minimal\' \'libpython3.12-stdlib\' \'media-types\' \'netbase\' \'python3\' \'python3-minimal\' \'python3.12\' \'python3.12-minimal\' | LC_ALL=C sort > expected-names \\\n    && cut -f2 before-all | LC_ALL=C sort -u > before-names \\\n    && comm -12 before-names expected-names > preexisting \\\n    && test ! -s preexisting \\\n',1)
    apt='    && apt-get -o Dir::Etc::sourcelist=/dev/null -o Dir::Etc::sourceparts=- -y --no-install-recommends --no-download install /tmp/tlc-foundation/*.deb \\\n'
    assert s.count(apt)==1
    direct=mark('deb_metadata')+'    && test "$(wc -c < libpython3-stdlib_3.12.3-0ubuntu2.1_amd64.deb)" -eq 10080 \\\n    && test "$(dpkg-deb -f libpython3-stdlib_3.12.3-0ubuntu2.1_amd64.deb Package)" = "libpython3-stdlib" \\\n    && test "$(dpkg-deb -f libpython3-stdlib_3.12.3-0ubuntu2.1_amd64.deb Version)" = "3.12.3-0ubuntu2.1" \\\n    && test "$(dpkg-deb -f libpython3-stdlib_3.12.3-0ubuntu2.1_amd64.deb Architecture)" = "amd64" \\\n    && test "$(wc -c < libpython3.12-minimal_3.12.3-1ubuntu0.19_amd64.deb)" -eq 845298 \\\n    && test "$(dpkg-deb -f libpython3.12-minimal_3.12.3-1ubuntu0.19_amd64.deb Package)" = "libpython3.12-minimal" \\\n    && test "$(dpkg-deb -f libpython3.12-minimal_3.12.3-1ubuntu0.19_amd64.deb Version)" = "3.12.3-1ubuntu0.19" \\\n    && test "$(dpkg-deb -f libpython3.12-minimal_3.12.3-1ubuntu0.19_amd64.deb Architecture)" = "amd64" \\\n    && test "$(wc -c < libpython3.12-stdlib_3.12.3-1ubuntu0.19_amd64.deb)" -eq 2072858 \\\n    && test "$(dpkg-deb -f libpython3.12-stdlib_3.12.3-1ubuntu0.19_amd64.deb Package)" = "libpython3.12-stdlib" \\\n    && test "$(dpkg-deb -f libpython3.12-stdlib_3.12.3-1ubuntu0.19_amd64.deb Version)" = "3.12.3-1ubuntu0.19" \\\n    && test "$(dpkg-deb -f libpython3.12-stdlib_3.12.3-1ubuntu0.19_amd64.deb Architecture)" = "amd64" \\\n    && test "$(wc -c < media-types_10.1.0_all.deb)" -eq 27474 \\\n    && test "$(dpkg-deb -f media-types_10.1.0_all.deb Package)" = "media-types" \\\n    && test "$(dpkg-deb -f media-types_10.1.0_all.deb Version)" = "10.1.0" \\\n    && test "$(dpkg-deb -f media-types_10.1.0_all.deb Architecture)" = "all" \\\n    && test "$(wc -c < netbase_6.4_all.deb)" -eq 13112 \\\n    && test "$(dpkg-deb -f netbase_6.4_all.deb Package)" = "netbase" \\\n    && test "$(dpkg-deb -f netbase_6.4_all.deb Version)" = "6.4" \\\n    && test "$(dpkg-deb -f netbase_6.4_all.deb Architecture)" = "all" \\\n    && test "$(wc -c < python3_3.12.3-0ubuntu2.1_amd64.deb)" -eq 23004 \\\n    && test "$(dpkg-deb -f python3_3.12.3-0ubuntu2.1_amd64.deb Package)" = "python3" \\\n    && test "$(dpkg-deb -f python3_3.12.3-0ubuntu2.1_amd64.deb Version)" = "3.12.3-0ubuntu2.1" \\\n    && test "$(dpkg-deb -f python3_3.12.3-0ubuntu2.1_amd64.deb Architecture)" = "amd64" \\\n    && test "$(wc -c < python3-minimal_3.12.3-0ubuntu2.1_amd64.deb)" -eq 27442 \\\n    && test "$(dpkg-deb -f python3-minimal_3.12.3-0ubuntu2.1_amd64.deb Package)" = "python3-minimal" \\\n    && test "$(dpkg-deb -f python3-minimal_3.12.3-0ubuntu2.1_amd64.deb Version)" = "3.12.3-0ubuntu2.1" \\\n    && test "$(dpkg-deb -f python3-minimal_3.12.3-0ubuntu2.1_amd64.deb Architecture)" = "amd64" \\\n    && test "$(wc -c < python3.12_3.12.3-1ubuntu0.19_amd64.deb)" -eq 650714 \\\n    && test "$(dpkg-deb -f python3.12_3.12.3-1ubuntu0.19_amd64.deb Package)" = "python3.12" \\\n    && test "$(dpkg-deb -f python3.12_3.12.3-1ubuntu0.19_amd64.deb Version)" = "3.12.3-1ubuntu0.19" \\\n    && test "$(dpkg-deb -f python3.12_3.12.3-1ubuntu0.19_amd64.deb Architecture)" = "amd64" \\\n    && test "$(wc -c < python3.12-minimal_3.12.3-1ubuntu0.19_amd64.deb)" -eq 2333698 \\\n    && test "$(dpkg-deb -f python3.12-minimal_3.12.3-1ubuntu0.19_amd64.deb Package)" = "python3.12-minimal" \\\n    && test "$(dpkg-deb -f python3.12-minimal_3.12.3-1ubuntu0.19_amd64.deb Version)" = "3.12.3-1ubuntu0.19" \\\n    && test "$(dpkg-deb -f python3.12-minimal_3.12.3-1ubuntu0.19_amd64.deb Architecture)" = "amd64" \\\n'
    direct+=mark('dpkg_phase1')+'    && dpkg -i libpython3.12-minimal_3.12.3-1ubuntu0.19_amd64.deb python3.12-minimal_3.12.3-1ubuntu0.19_amd64.deb \\\n'
    direct+=mark('dpkg_phase2')+'    && dpkg -i python3-minimal_3.12.3-0ubuntu2.1_amd64.deb media-types_10.1.0_all.deb netbase_6.4_all.deb libpython3.12-stdlib_3.12.3-1ubuntu0.19_amd64.deb python3.12_3.12.3-1ubuntu0.19_amd64.deb libpython3-stdlib_3.12.3-0ubuntu2.1_amd64.deb \\\n'
    direct+=mark('dpkg_phase3')+'    && dpkg -i python3_3.12.3-0ubuntu2.1_amd64.deb \\\n'
    s=s.replace(apt,direct,1)
    after='    && cmp added expected \\\n'
    assert s.count(after)==1
    s=s.replace(after,after+"    && dpkg --audit > after-audit \\\n    && test ! -s after-audit \\\n    && dpkg-query -W -f='${db:Status-Abbrev}\\t${Package}\\t${Architecture}\\t${Version}\\n' > after-all-raw \\\n    && LC_ALL=C sort after-all-raw > after-all \\\n    && comm -23 before-all after-all > removed-all \\\n    && test ! -s removed-all \\\n    && comm -13 before-all after-all > added-all \\\n    && printf '%b\\n' 'ii \\tlibpython3-stdlib\\tamd64\\t3.12.3-0ubuntu2.1' 'ii \\tlibpython3.12-minimal\\tamd64\\t3.12.3-1ubuntu0.19' 'ii \\tlibpython3.12-stdlib\\tamd64\\t3.12.3-1ubuntu0.19' 'ii \\tmedia-types\\tall\\t10.1.0' 'ii \\tnetbase\\tall\\t6.4' 'ii \\tpython3\\tamd64\\t3.12.3-0ubuntu2.1' 'ii \\tpython3-minimal\\tamd64\\t3.12.3-0ubuntu2.1' 'ii \\tpython3.12\\tamd64\\t3.12.3-1ubuntu0.19' 'ii \\tpython3.12-minimal\\tamd64\\t3.12.3-1ubuntu0.19' | LC_ALL=C sort > expected-all \\\n    && cmp added-all expected-all \\\n    && printf '%s\\n' 'TLC_FOUNDATION_INSTALL_RESULT dpkg_exact_ok' \\\n",1)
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
    # C-sorted inventories and comm must use the SAME locale.
    run_header='RUN set -eux \\\n'
    assert s.count(run_header)==1
    s=s.replace(run_header,run_header+'    && export LC_ALL=C \\\n',1)
    assert s.count('    && comm -')==5
    s=s.replace('    && comm -','    && LC_ALL=C comm -')
    targets=[('before_query', '    && dpkg-query -W -f=\'${db:Status-Abbrev}\\t${Package}=${Version}\\n\' | awk \'$1 == "ii" {print $2}\' | LC_ALL=C sort > before'), ('before_full_query', "    && dpkg-query -W -f='${db:Status-Abbrev}\\t${Package}\\t${Architecture}\\t${Version}\\n' > before-all-raw"), ('before_audit', '    && dpkg --audit > before-audit'), ('before_crosscheck', '    && awk -F \'\\t\' \'$1 == "ii " {print $2 "=" $4}\' before-all | LC_ALL=C sort > before-crosscheck'), ('before_collision', '    && LC_ALL=C comm -12 before-names expected-names > preexisting'), ('after_query', '    && dpkg-query -W -f=\'${db:Status-Abbrev}\\t${Package}=${Version}\\n\' | awk \'$1 == "ii" {print $2}\' | LC_ALL=C sort > after'), ('after_installed_delta', '    && LC_ALL=C comm -23 before after > removed'), ('after_audit', '    && dpkg --audit > after-audit'), ('after_full_query', "    && dpkg-query -W -f='${db:Status-Abbrev}\\t${Package}\\t${Architecture}\\t${Version}\\n' > after-all-raw"), ('after_full_delta', '    && LC_ALL=C comm -23 before-all after-all > removed-all')]
    for stage,target in targets:
        assert s.count(target)==1,(stage,s.count(target))
        s=s.replace(target,mark(stage)+target,1)
    return s.encode('ascii')
def summarize(raw,cap=16<<20):
    if type(raw) is not bytes or len(raw)>cap:return ('log_bound','unknown','none')
    phases=[];install=[]
    for line in raw.splitlines():
        m=OUTPUT.fullmatch(line)
        if not m:continue
        kind,value=m[1].decode('ascii'),m[2].decode('ascii')
        if kind=='TLC_FOUNDATION_STAGE' and value in STAGES:phases.append(value)
        if kind=='TLC_FOUNDATION_INSTALL_RESULT' and value=='dpkg_exact_ok':install.append(value)
    if phases and (len(phases)>len(STAGES) or len(set(phases))!=len(phases) or list(map(STAGES.index,phases))!=sorted(map(STAGES.index,phases))):
        return ('marker_order','unknown','none')
    phase=phases[-1] if phases else 'no_run_marker'
    result=install[0] if len(install)==1 else 'none'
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
