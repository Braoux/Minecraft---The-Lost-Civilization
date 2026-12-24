#!/bin/sh
set -eux \
    && export LC_ALL=C \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE base_arch' \
    && test "$(dpkg --print-architecture)" = amd64 \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE base_java' \
    && test "$JAVA_VERSION" = jdk-21.0.13.1+2 \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE base_ca' \
    && test "$(dpkg-query -W -f='${Version}' ca-certificates)" = 20261130ubuntu0.24.04.1 \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE base_scratch' \
    && mkdir -m 0700 /tmp/tlc-foundation \
    && cd /tmp/tlc-foundation \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE snapshot_keyring' \
    && test -r /usr/share/keyrings/ubuntu-archive-keyring.gpg \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE noble_download' \
    && curl --fail --silent --show-error --location --proto "=https" --proto-redir "=https" --max-time 120 -o noble-InRelease https://snapshot.ubuntu.com/ubuntu/20261224T120000Z/dists/noble/InRelease \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE noble_hash' \
    && printf "%s\n" "cdb2f31d809f589719a53c6ad15f255b27569c4059542ada282aaa21b8e164b0  noble-InRelease" | sha256sum --strict -c - \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE noble_signature' \
    && gpgv --keyring /usr/share/keyrings/ubuntu-archive-keyring.gpg noble-InRelease \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE noble_updates_download' \
    && curl --fail --silent --show-error --location --proto "=https" --proto-redir "=https" --max-time 120 -o noble-updates-InRelease https://snapshot.ubuntu.com/ubuntu/20261224T120000Z/dists/noble-updates/InRelease \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE noble_updates_hash' \
    && printf "%s\n" "94e614dbf7974b1e9826957011eddf84570f4dad681b1182dbaa4c3b31345d1f  noble-updates-InRelease" | sha256sum --strict -c - \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE noble_updates_signature' \
    && gpgv --keyring /usr/share/keyrings/ubuntu-archive-keyring.gpg noble-updates-InRelease \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE noble_security_download' \
    && curl --fail --silent --show-error --location --proto "=https" --proto-redir "=https" --max-time 120 -o noble-security-InRelease https://snapshot.ubuntu.com/ubuntu/20261224T120000Z/dists/noble-security/InRelease \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE noble_security_hash' \
    && printf "%s\n" "a25b6ce52452f729025a06045ecbe9a1641c966f8e0797ea9c0b8ae92e077790  noble-security-InRelease" | sha256sum --strict -c - \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE noble_security_signature' \
    && gpgv --keyring /usr/share/keyrings/ubuntu-archive-keyring.gpg noble-security-InRelease \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE deb_libpython3_stdlib' \
    && curl --fail --silent --show-error --location --proto "=https" --proto-redir "=https" --max-time 120 -o libpython3-stdlib_3.12.3-0ubuntu2.1_amd64.deb https://snapshot.ubuntu.com/ubuntu/20261224T120000Z/pool/main/p/python3-defaults/libpython3-stdlib_3.12.3-0ubuntu2.1_amd64.deb \
    && printf "%s\n" "57ebb378c59d2f9ef479bee0abc933c560878cc10e2c3af8e05d6fdb2ed63da4  libpython3-stdlib_3.12.3-0ubuntu2.1_amd64.deb" | sha256sum --strict -c - \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE deb_libpython312_minimal' \
    && curl --fail --silent --show-error --location --proto "=https" --proto-redir "=https" --max-time 120 -o libpython3.12-minimal_3.12.3-1ubuntu0.19_amd64.deb https://snapshot.ubuntu.com/ubuntu/20261224T120000Z/pool/main/p/python3.12/libpython3.12-minimal_3.12.3-1ubuntu0.19_amd64.deb \
    && printf "%s\n" "f2dbc60ff8cbc3a6b956c0b2f5c43cc5138294e3859ad435dd926bb2064b0a2f  libpython3.12-minimal_3.12.3-1ubuntu0.19_amd64.deb" | sha256sum --strict -c - \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE deb_libpython312_stdlib' \
    && curl --fail --silent --show-error --location --proto "=https" --proto-redir "=https" --max-time 120 -o libpython3.12-stdlib_3.12.3-1ubuntu0.19_amd64.deb https://snapshot.ubuntu.com/ubuntu/20261224T120000Z/pool/main/p/python3.12/libpython3.12-stdlib_3.12.3-1ubuntu0.19_amd64.deb \
    && printf "%s\n" "0c5aba8692e8c0367f0a9fa3ac47715771f078e6c82e4da1e8813fa4968958f4  libpython3.12-stdlib_3.12.3-1ubuntu0.19_amd64.deb" | sha256sum --strict -c - \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE deb_media_types' \
    && curl --fail --silent --show-error --location --proto "=https" --proto-redir "=https" --max-time 120 -o media-types_10.1.0_all.deb https://snapshot.ubuntu.com/ubuntu/20261224T120000Z/pool/main/m/media-types/media-types_10.1.0_all.deb \
    && printf "%s\n" "31bfb7eec55ab6d34a50ba995150e1498d4cb897714085d8025e330d3b529747  media-types_10.1.0_all.deb" | sha256sum --strict -c - \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE deb_netbase' \
    && curl --fail --silent --show-error --location --proto "=https" --proto-redir "=https" --max-time 120 -o netbase_6.4_all.deb https://snapshot.ubuntu.com/ubuntu/20261224T120000Z/pool/main/n/netbase/netbase_6.4_all.deb \
    && printf "%s\n" "8cdbc9c3dca01e660759bf9d840f72e45ac72faf5d19ca1faecacaf6a60c1a87  netbase_6.4_all.deb" | sha256sum --strict -c - \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE deb_python3' \
    && curl --fail --silent --show-error --location --proto "=https" --proto-redir "=https" --max-time 120 -o python3_3.12.3-0ubuntu2.1_amd64.deb https://snapshot.ubuntu.com/ubuntu/20261224T120000Z/pool/main/p/python3-defaults/python3_3.12.3-0ubuntu2.1_amd64.deb \
    && printf "%s\n" "e691b9cc40841c41bbdc50bd794c876cb1b1801306ea27b06e9a1458180df1e9  python3_3.12.3-0ubuntu2.1_amd64.deb" | sha256sum --strict -c - \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE deb_python3_minimal' \
    && curl --fail --silent --show-error --location --proto "=https" --proto-redir "=https" --max-time 120 -o python3-minimal_3.12.3-0ubuntu2.1_amd64.deb https://snapshot.ubuntu.com/ubuntu/20261224T120000Z/pool/main/p/python3-defaults/python3-minimal_3.12.3-0ubuntu2.1_amd64.deb \
    && printf "%s\n" "9ba5dd55cdcf6121c147dc5cb87403169b5933e3a56da0de57774f2ce819cf06  python3-minimal_3.12.3-0ubuntu2.1_amd64.deb" | sha256sum --strict -c - \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE deb_python312' \
    && curl --fail --silent --show-error --location --proto "=https" --proto-redir "=https" --max-time 120 -o python3.12_3.12.3-1ubuntu0.19_amd64.deb https://snapshot.ubuntu.com/ubuntu/20261224T120000Z/pool/main/p/python3.12/python3.12_3.12.3-1ubuntu0.19_amd64.deb \
    && printf "%s\n" "c24a9c2ad1185acaaec0850920d8c99c15180bda1d61c7f70144c3533060e5a4  python3.12_3.12.3-1ubuntu0.19_amd64.deb" | sha256sum --strict -c - \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE deb_python312_minimal' \
    && curl --fail --silent --show-error --location --proto "=https" --proto-redir "=https" --max-time 120 -o python3.12-minimal_3.12.3-1ubuntu0.19_amd64.deb https://snapshot.ubuntu.com/ubuntu/20261224T120000Z/pool/main/p/python3.12/python3.12-minimal_3.12.3-1ubuntu0.19_amd64.deb \
    && printf "%s\n" "88a2a37ce8d1d0bbf3a55728ece8c93b79542b9cbcac267a5431d766075498cd  python3.12-minimal_3.12.3-1ubuntu0.19_amd64.deb" | sha256sum --strict -c - \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE inventory_before' \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE before_query' \
    && dpkg-query -W -f='${db:Status-Abbrev}\t${Package}=${Version}\n' | awk '$1 == "ii" {print $2}' | LC_ALL=C sort > before \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE before_full_query' \
    && dpkg-query -W -f='${db:Status-Abbrev}\t${Package}\t${Architecture}\t${Version}\n' > before-all-raw \
    && LC_ALL=C sort before-all-raw > before-all \
    && test -s before-all \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE before_audit' \
    && dpkg --audit > before-audit \
    && test ! -s before-audit \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE before_crosscheck' \
    && awk -F '\t' '$1 == "ii " {print $2 "=" $4}' before-all | LC_ALL=C sort > before-crosscheck \
    && cmp before before-crosscheck \
    && printf '%s\n' 'libpython3-stdlib' 'libpython3.12-minimal' 'libpython3.12-stdlib' 'media-types' 'netbase' 'python3' 'python3-minimal' 'python3.12' 'python3.12-minimal' | LC_ALL=C sort > expected-names \
    && cut -f2 before-all | LC_ALL=C sort -u > before-names \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE before_collision' \
    && LC_ALL=C comm -12 before-names expected-names > preexisting \
    && test ! -s preexisting \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE deb_metadata' \
    && test "$(wc -c < libpython3-stdlib_3.12.3-0ubuntu2.1_amd64.deb)" -eq 10080 \
    && test "$(dpkg-deb -f libpython3-stdlib_3.12.3-0ubuntu2.1_amd64.deb Package)" = "libpython3-stdlib" \
    && test "$(dpkg-deb -f libpython3-stdlib_3.12.3-0ubuntu2.1_amd64.deb Version)" = "3.12.3-0ubuntu2.1" \
    && test "$(dpkg-deb -f libpython3-stdlib_3.12.3-0ubuntu2.1_amd64.deb Architecture)" = "amd64" \
    && test "$(wc -c < libpython3.12-minimal_3.12.3-1ubuntu0.19_amd64.deb)" -eq 845298 \
    && test "$(dpkg-deb -f libpython3.12-minimal_3.12.3-1ubuntu0.19_amd64.deb Package)" = "libpython3.12-minimal" \
    && test "$(dpkg-deb -f libpython3.12-minimal_3.12.3-1ubuntu0.19_amd64.deb Version)" = "3.12.3-1ubuntu0.19" \
    && test "$(dpkg-deb -f libpython3.12-minimal_3.12.3-1ubuntu0.19_amd64.deb Architecture)" = "amd64" \
    && test "$(wc -c < libpython3.12-stdlib_3.12.3-1ubuntu0.19_amd64.deb)" -eq 2072858 \
    && test "$(dpkg-deb -f libpython3.12-stdlib_3.12.3-1ubuntu0.19_amd64.deb Package)" = "libpython3.12-stdlib" \
    && test "$(dpkg-deb -f libpython3.12-stdlib_3.12.3-1ubuntu0.19_amd64.deb Version)" = "3.12.3-1ubuntu0.19" \
    && test "$(dpkg-deb -f libpython3.12-stdlib_3.12.3-1ubuntu0.19_amd64.deb Architecture)" = "amd64" \
    && test "$(wc -c < media-types_10.1.0_all.deb)" -eq 27474 \
    && test "$(dpkg-deb -f media-types_10.1.0_all.deb Package)" = "media-types" \
    && test "$(dpkg-deb -f media-types_10.1.0_all.deb Version)" = "10.1.0" \
    && test "$(dpkg-deb -f media-types_10.1.0_all.deb Architecture)" = "all" \
    && test "$(wc -c < netbase_6.4_all.deb)" -eq 13112 \
    && test "$(dpkg-deb -f netbase_6.4_all.deb Package)" = "netbase" \
    && test "$(dpkg-deb -f netbase_6.4_all.deb Version)" = "6.4" \
    && test "$(dpkg-deb -f netbase_6.4_all.deb Architecture)" = "all" \
    && test "$(wc -c < python3_3.12.3-0ubuntu2.1_amd64.deb)" -eq 23004 \
    && test "$(dpkg-deb -f python3_3.12.3-0ubuntu2.1_amd64.deb Package)" = "python3" \
    && test "$(dpkg-deb -f python3_3.12.3-0ubuntu2.1_amd64.deb Version)" = "3.12.3-0ubuntu2.1" \
    && test "$(dpkg-deb -f python3_3.12.3-0ubuntu2.1_amd64.deb Architecture)" = "amd64" \
    && test "$(wc -c < python3-minimal_3.12.3-0ubuntu2.1_amd64.deb)" -eq 27442 \
    && test "$(dpkg-deb -f python3-minimal_3.12.3-0ubuntu2.1_amd64.deb Package)" = "python3-minimal" \
    && test "$(dpkg-deb -f python3-minimal_3.12.3-0ubuntu2.1_amd64.deb Version)" = "3.12.3-0ubuntu2.1" \
    && test "$(dpkg-deb -f python3-minimal_3.12.3-0ubuntu2.1_amd64.deb Architecture)" = "amd64" \
    && test "$(wc -c < python3.12_3.12.3-1ubuntu0.19_amd64.deb)" -eq 650714 \
    && test "$(dpkg-deb -f python3.12_3.12.3-1ubuntu0.19_amd64.deb Package)" = "python3.12" \
    && test "$(dpkg-deb -f python3.12_3.12.3-1ubuntu0.19_amd64.deb Version)" = "3.12.3-1ubuntu0.19" \
    && test "$(dpkg-deb -f python3.12_3.12.3-1ubuntu0.19_amd64.deb Architecture)" = "amd64" \
    && test "$(wc -c < python3.12-minimal_3.12.3-1ubuntu0.19_amd64.deb)" -eq 2333698 \
    && test "$(dpkg-deb -f python3.12-minimal_3.12.3-1ubuntu0.19_amd64.deb Package)" = "python3.12-minimal" \
    && test "$(dpkg-deb -f python3.12-minimal_3.12.3-1ubuntu0.19_amd64.deb Version)" = "3.12.3-1ubuntu0.19" \
    && test "$(dpkg-deb -f python3.12-minimal_3.12.3-1ubuntu0.19_amd64.deb Architecture)" = "amd64" \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE dpkg_phase1' \
    && dpkg -i libpython3.12-minimal_3.12.3-1ubuntu0.19_amd64.deb python3.12-minimal_3.12.3-1ubuntu0.19_amd64.deb \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE dpkg_phase2' \
    && dpkg -i python3-minimal_3.12.3-0ubuntu2.1_amd64.deb media-types_10.1.0_all.deb netbase_6.4_all.deb libpython3.12-stdlib_3.12.3-1ubuntu0.19_amd64.deb python3.12_3.12.3-1ubuntu0.19_amd64.deb libpython3-stdlib_3.12.3-0ubuntu2.1_amd64.deb \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE dpkg_phase3' \
    && dpkg -i python3_3.12.3-0ubuntu2.1_amd64.deb \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE inventory_after' \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE after_query' \
    && dpkg-query -W -f='${db:Status-Abbrev}\t${Package}=${Version}\n' | awk '$1 == "ii" {print $2}' | LC_ALL=C sort > after \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE after_installed_delta' \
    && LC_ALL=C comm -23 before after > removed \
    && test ! -s removed \
    && LC_ALL=C comm -13 before after > added \
    && printf '%s\n' 'libpython3-stdlib=3.12.3-0ubuntu2.1' 'libpython3.12-minimal=3.12.3-1ubuntu0.19' 'libpython3.12-stdlib=3.12.3-1ubuntu0.19' 'media-types=10.1.0' 'netbase=6.4' 'python3=3.12.3-0ubuntu2.1' 'python3-minimal=3.12.3-0ubuntu2.1' 'python3.12=3.12.3-1ubuntu0.19' 'python3.12-minimal=3.12.3-1ubuntu0.19' | LC_ALL=C sort > expected \
    && cmp added expected \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE after_audit' \
    && dpkg --audit > after-audit \
    && test ! -s after-audit \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE after_full_query' \
    && dpkg-query -W -f='${db:Status-Abbrev}\t${Package}\t${Architecture}\t${Version}\n' > after-all-raw \
    && LC_ALL=C sort after-all-raw > after-all \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE after_full_delta' \
    && LC_ALL=C comm -23 before-all after-all > removed-all \
    && test ! -s removed-all \
    && LC_ALL=C comm -13 before-all after-all > added-all \
    && printf '%b\n' 'ii \tlibpython3-stdlib\tamd64\t3.12.3-0ubuntu2.1' 'ii \tlibpython3.12-minimal\tamd64\t3.12.3-1ubuntu0.19' 'ii \tlibpython3.12-stdlib\tamd64\t3.12.3-1ubuntu0.19' 'ii \tmedia-types\tall\t10.1.0' 'ii \tnetbase\tall\t6.4' 'ii \tpython3\tamd64\t3.12.3-0ubuntu2.1' 'ii \tpython3-minimal\tamd64\t3.12.3-0ubuntu2.1' 'ii \tpython3.12\tamd64\t3.12.3-1ubuntu0.19' 'ii \tpython3.12-minimal\tamd64\t3.12.3-1ubuntu0.19' | LC_ALL=C sort > expected-all \
    && cmp added-all expected-all \
    && printf '%s\n' 'TLC_FOUNDATION_INSTALL_RESULT dpkg_exact_ok' \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE python_version' \
    && test "$(python3 --version)" = "Python 3.12.3" \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE javac_version' \
    && test "$(javac -version 2>&1)" = "javac 21.0.13.1" \
    && cd / \
    && rm -rf /tmp/tlc-foundation \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE owner_group' \
    && groupadd -g 10000 tlc \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE owner_user' \
    && useradd -u 10000 -g 10000 -m tlc \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE owner_dirs' \
    && mkdir -p /opt/tlc /data \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE owner_permissions' \
    && chown tlc:tlc /opt/tlc /data \
    && printf '%s\n' 'TLC_FOUNDATION_STAGE ready'
